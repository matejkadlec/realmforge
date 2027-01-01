package io.github.matejkadlec.realmforge.dungeon;

import io.github.matejkadlec.realmforge.dungeon.instance.BlockSwapProcessor;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceMobLevels;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceRules;
import io.github.matejkadlec.realmforge.dungeon.instance.LootContainerProcessor;
import io.github.matejkadlec.realmforge.dungeon.portal.DungeonBlocks;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import java.util.function.BiConsumer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.entity.player.PlayerRespawnPositionEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.registries.DataPackRegistryEvent;

/** Dungeon types, planner, layout, builder, instances and the dungeon portal (architecture 15). */
public final class DungeonFeature {
    private DungeonFeature() {
    }

    /** Registers the feature's registries and event listeners. Called once from {@code Realmforge}. */
    public static void register(IEventBus modBus) {
        DungeonAttachments.register(modBus);
        modBus.addListener(DataPackRegistryEvent.NewRegistry.class, DungeonRegistries::registerDataPackRegistries);
        InstanceManager.register(modBus);
        BlockSwapProcessor.register(modBus);
        LootContainerProcessor.register(modBus);
        InstanceRules.register();
        DungeonBlocks.register(modBus);
        // A mob in a run's plot takes the run's level, which the instance dimension's missing rule would not give it.
        MobLevels.addSource(InstanceMobLevels::levelFor);

        // Inside the level tick, so the builder's time counts in the server's tick time (and /tick query, spark).
        NeoForge.EVENT_BUS.addListener(LevelTickEvent.Post.class, event -> {
            if (event.getLevel() instanceof ServerLevel level && InstanceDimension.isInstance(level)) {
                InstanceManager manager = InstanceManager.get(level.getServer());
                if (manager != null) {
                    manager.tick();
                }
            }
        });
        // Room templates load before any run needs them; a reload empties the structure manager's cache after its sync
        // event (no player: a reload, not a login), so the templates load again once the reload has finished.
        NeoForge.EVENT_BUS.addListener(ServerStartedEvent.class,
                event -> InstanceManager.preloadTemplates(event.getServer()));
        NeoForge.EVENT_BUS.addListener(OnDatapackSyncEvent.class, event -> {
            if (event.getPlayer() == null) {
                InstanceManager.preloadAfterReload(event.getPlayerList().getServer());
            }
        });
        // Before the container opens: opening one in the treasury that ends a run completes it (RLM-744).
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, PlayerInteractEvent.RightClickBlock.class, event -> {
            Player user = event.getEntity();
            // As ServerPlayerGameMode#useItemOn: sneaking with something in hand uses the item, not the block.
            boolean usesItem = user.isSecondaryUseActive()
                    && !(user.getMainHandItem().isEmpty() && user.getOffhandItem().isEmpty());
            if (InstanceDimension.isInstance(event.getLevel()) && !usesItem && !event.getUseBlock().isFalse()) {
                withManager(user, (manager, player) -> manager.useContainer(player, event.getPos()));
            }
        });
        // Last, when nothing has saved it: the death of the boss whose lair ends a run completes it (RLM-741).
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, LivingDeathEvent.class, event -> {
            if (event.getEntity().level() instanceof ServerLevel level && InstanceDimension.isInstance(level)) {
                InstanceManager manager = InstanceManager.get(level.getServer());
                if (manager != null) {
                    manager.bossDied(event.getEntity());
                }
            }
        });
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerLoggedInEvent.class,
                event -> withManager(event.getEntity(), InstanceManager::onLogin));
        // Before the respawn: a death inside a run respawns at its entrance (architecture 15.5).
        NeoForge.EVENT_BUS.addListener(PlayerRespawnPositionEvent.class, event -> {
            if (!event.isFromEndFight()) {
                withManager(event.getEntity(), (manager, player) ->
                        manager.respawnPoint(player).ifPresent(event::setTeleportTransition));
            }
        });
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerRespawnEvent.class,
                event -> withManager(event.getEntity(), InstanceManager::onLeftDimension));
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerChangedDimensionEvent.class,
                event -> withManager(event.getEntity(), InstanceManager::onLeftDimension));
    }

    private static void withManager(Player player, BiConsumer<InstanceManager, ServerPlayer> action) {
        if (player instanceof ServerPlayer serverPlayer) {
            InstanceManager manager = InstanceManager.get(serverPlayer.level().getServer());
            if (manager != null) {
                action.accept(manager, serverPlayer);
            }
        }
    }
}
