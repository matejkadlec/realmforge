package io.github.matejkadlec.realmforge.mob;

import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.custom.CasterMob;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.mob.merchant.Merchants;
import io.github.matejkadlec.realmforge.spell.CastEndedEvent;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.RegisterSpawnPlacementsEvent;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.entity.living.LivingConversionEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.MobSplitEvent;

/** Mob levels and scaling, the AI goal library, custom mobs, merchants (architecture 14.1, 14.2, 14.4). */
public final class MobFeature {
    private MobFeature() {
    }

    /** Registers the feature's registries and event listeners. Called once from {@code Realmforge}. */
    public static void register(IEventBus modBus) {
        MobAttachments.register(modBus);
        // Custom mobs generated from content/mobs/ (mod/src/generated, never edit by hand), architecture 14.2.
        GeneratedMobs.register(modBus);
        modBus.addListener(EntityAttributeCreationEvent.class, GeneratedMobs::createAttributes);
        modBus.addListener(RegisterSpawnPlacementsEvent.class, MobFeature::registerSpawnPlacements);
        NeoForge.EVENT_BUS.addListener(CastEndedEvent.class, CasterMob::onCastEnded);
        NeoForge.EVENT_BUS.addListener(CastEndedEvent.class, MeleeMob::onCastEnded);
        // Merchants generated from content/merchants/: villager professions with fixed trades (architecture 14.4).
        Merchants.register(modBus);

        // The first source, so it wins over a dungeon run's: a summon is as strong as whoever summoned it (RLM-818).
        MobLevels.addSource((level, mob, x, y, z) -> MobLevels.ownersLevel(mob));
        NeoForge.EVENT_BUS.addListener(FinalizeSpawnEvent.class, MobLevels::onFinalizeSpawn);
        NeoForge.EVENT_BUS.addListener(EntityJoinLevelEvent.class, MobLevels::onJoinLevel);
        NeoForge.EVENT_BUS.addListener(MobSplitEvent.class, MobLevels::onMobSplit);
        // After NeoForge's own listener has copied the old mob's attachments, the level among them.
        NeoForge.EVENT_BUS.addListener(EventPriority.LOW, LivingConversionEvent.Post.class, MobLevels::onConversion);
        // Before the combat pipeline, so its steps (the raised weapon's check against the hurt cooldown window
        // above all) see the hit the level scaled; every other step of the pipeline scales with the amount.
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, LivingIncomingDamageEvent.class,
                MobLevels::onIncomingDamage);
    }

    /**
     * Custom mobs spawn where vanilla's Zombies do (RLM-618): on the ground, in the dark, never on Peaceful. Without a
     * placement of their own, a biome that lists them would spawn them in mid-air. Which biomes do is data: a biome's
     * {@code spawners} ({@code content/worldgen/biome/}).
     */
    private static void registerSpawnPlacements(RegisterSpawnPlacementsEvent event) {
        GeneratedMobs.ALL.forEach(mob -> registerSpawnPlacement(event, mob.get()));
        GeneratedMobs.SLIMES.forEach(slime -> registerSpawnPlacement(event, slime.get()));
    }

    private static <T extends Mob> void registerSpawnPlacement(RegisterSpawnPlacementsEvent event,
            EntityType<T> type) {
        event.register(type, SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                MobFeature::canSpawn, RegisterSpawnPlacementsEvent.Operation.REPLACE);
    }

    /** As vanilla's monsters, but light does not hold back a spawner of ours: it works in a torchlit dungeon room. */
    private static boolean canSpawn(EntityType<? extends Mob> type, ServerLevelAccessor level,
            EntitySpawnReason reason, BlockPos pos, RandomSource random) {
        return EntitySpawnReason.isSpawner(reason)
                ? level.getDifficulty() != Difficulty.PEACEFUL
                        && Mob.checkMobSpawnRules(type, level, reason, pos, random)
                : Monster.checkMonsterSpawnRules(type, level, reason, pos, random);
    }
}
