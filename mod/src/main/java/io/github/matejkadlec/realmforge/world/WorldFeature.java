package io.github.matejkadlec.realmforge.world;

import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassSearches;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import io.github.matejkadlec.realmforge.world.grove.GroveBlocks;
import io.github.matejkadlec.realmforge.world.realm.RealmAccess;
import io.github.matejkadlec.realmforge.world.realm.RealmArrivals;
import io.github.matejkadlec.realmforge.world.realm.RealmPortalBlocks;
import io.github.matejkadlec.realmforge.world.realm.RealmPortals;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityMobGriefingEvent;
import net.neoforged.neoforge.event.entity.EntityTravelToDimensionEvent;
import net.neoforged.neoforge.event.entity.living.LivingDestroyBlockEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.entity.living.MobSpawnEvent;
import net.neoforged.neoforge.event.entity.living.SpawnClusterSizeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.entity.player.PlayerRespawnPositionEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.level.block.BreakBlockEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.registries.DataPackRegistryEvent;

/**
 * Dimension rules, access and monster caps, realms and the realm portal, world defaults, Night Vision, griefing
 * protection, the Wayfarer's Compass, our worldgen types, and the blocks of {@code content/blocks/} (architecture 15.1,
 * 19.1).
 */
public final class WorldFeature {
    private WorldFeature() {
    }

    /** Registers the feature's registries and event listeners. Called once from {@code Realmforge}. */
    public static void register(IEventBus modBus) {
        WorldAttachments.register(modBus);
        CompassComponents.register(modBus);
        RealmPortalBlocks.register(modBus);
        GroveBlocks.register();
        PebblesBlock.register();
        GeneratedBlocks.register(modBus);
        WorldgenTypes.register(modBus);
        modBus.addListener(DataPackRegistryEvent.NewRegistry.class, WorldRegistries::registerDataPackRegistries);

        // Realms (realm portal spec): the refusal first, the shoulder entities last, once nothing refused the trip.
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, EntityTravelToDimensionEvent.class, RealmAccess::onTravel);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, EntityTravelToDimensionEvent.class,
                RealmAccess::onTravelAllowed);
        NeoForge.EVENT_BUS.addListener(PlayerRespawnPositionEvent.class, RealmAccess::onRespawnPosition);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerChangedDimensionEvent.class, RealmArrivals::onChangedDimension);
        // The realm portal: the sneak gesture whatever the off hand holds, and the marks of an incomplete frame.
        NeoForge.EVENT_BUS.addListener(PlayerInteractEvent.RightClickBlock.class, RealmPortals::onRightClickBlock);
        NeoForge.EVENT_BUS.addListener(LevelTickEvent.Post.class, RealmPortals::onLevelTick);

        // The Wayfarer's Compass (RLM-319): its window, and the searches, a few milliseconds of every tick.
        NeoForge.EVENT_BUS.addListener(PlayerInteractEvent.RightClickItem.class, WayfarersCompass::onRightClickItem);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerChangedDimensionEvent.class,
                WayfarersCompass::onChangedDimension);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerRespawnEvent.class, WayfarersCompass::onRespawn);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerLoggedOutEvent.class, WayfarersCompass::onLoggedOut);
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, CompassSearches::onServerTick);
        NeoForge.EVENT_BUS.addListener(ServerStoppedEvent.class, CompassSearches::onServerStopped);

        // A realm's own monster cap (RLM-937) and its largest pack (RLM-1055).
        NeoForge.EVENT_BUS.addListener(MobSpawnEvent.SpawnPlacementCheck.class, MonsterCap::onSpawnPlacementCheck);
        NeoForge.EVENT_BUS.addListener(SpawnClusterSizeEvent.class, MonsterCap::onSpawnClusterSize);

        // Vanilla's Nether portals never light (RLM-773).
        NeoForge.EVENT_BUS.addListener(BlockEvent.PortalSpawnEvent.class, NetherPortals::onPortalSpawn);

        // Also when another mod cancelled it to place the spawn itself: the world is new either way.
        NeoForge.EVENT_BUS.addListener(EventPriority.NORMAL, true, LevelEvent.CreateSpawnPosition.class,
                WorldDefaults::onCreateSpawnPosition);

        NeoForge.EVENT_BUS.addListener(ExplosionEvent.Detonate.class, GriefingProtection::onDetonate);
        NeoForge.EVENT_BUS.addListener(EntityMobGriefingEvent.class, GriefingProtection::onMobGriefing);
        NeoForge.EVENT_BUS.addListener(LivingDestroyBlockEvent.class, GriefingProtection::onDestroyBlock);
        NeoForge.EVENT_BUS.addListener(BlockEvent.FarmlandTrampleEvent.class, GriefingProtection::onFarmlandTrample);
        // Every block a player breaks, an area tool's extra ones included, passes spawn protection and the border.
        NeoForge.EVENT_BUS.addListener(BreakBlockEvent.class, BlockBreakGuard::onBreakBlock);

        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerLoggedInEvent.class, NightVision::onLoggedIn);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerRespawnEvent.class, NightVision::onRespawn);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Remove.class, NightVision::onEffectRemove);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Applicable.class, NightVision::onEffectApplicable);
    }
}
