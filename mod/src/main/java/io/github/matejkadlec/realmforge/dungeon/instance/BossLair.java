package io.github.matejkadlec.realmforge.dungeon.instance;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.boss.Boss;
import io.github.matejkadlec.realmforge.boss.BossRegistries;
import io.github.matejkadlec.realmforge.dungeon.portal.BossAltarBlock;
import io.github.matejkadlec.realmforge.dungeon.portal.DungeonBlocks;
import io.github.matejkadlec.realmforge.generated.GeneratedSounds;
import io.github.matejkadlec.realmforge.world.BlockKinds;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;
import org.slf4j.Logger;

/**
 * What a run puts into the boss's lair that ends it (RLM-741, architecture 15.5): the altar at the lair's {@code altar}
 * marker when a player calls the boss, and the boss at its {@code boss} marker. {@link InstanceManager} decides when.
 */
final class BossLair {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** The dust of the floor the called boss breaks out of. */
    private static final int BURST_PARTICLES = 160;

    private BossLair() {
    }

    /** The boss of the plot's run, if a boss's lair ends it. */
    static Optional<LairBoss> boss(Plot plot) {
        return plot.layout().flatMap(InstanceLayout::ending).flatMap(InstanceLayout.Ending::boss);
    }

    /** Where the run's altar stands, in world coordinates, when its boss is called there. */
    static Optional<BlockPos> altar(Plot plot) {
        return boss(plot).flatMap(LairBoss::summon).flatMap(summon -> marker(plot, DataMarker.Kind.ALTAR));
    }

    /** Puts the altar into the built lair, with the builder's {@code flags}. A boss nobody calls needs none. */
    static void placeAltar(ServerLevel level, Plot plot, int flags) {
        altar(plot).ifPresent(pos -> BlockKinds.blocks(DungeonBlocks.ALTAR_KIND).stream().findFirst()
                .ifPresent(altar -> level.setBlock(pos, altar.defaultBlockState(), flags)));
    }

    /** The altar has called its boss: it stays dark until the run ends (Matěj, 2026-12-28). */
    static void darken(ServerLevel level, BlockPos altar) {
        BlockState state = level.getBlockState(altar);
        if (state.hasProperty(BossAltarBlock.LIT)) {
            level.setBlock(altar, state.setValue(BossAltarBlock.LIT, false), Block.UPDATE_ALL);
        }
    }

    /**
     * Puts the boss of the plot's run on its marker, at the run's level ({@link InstanceMobLevels}), looking at the
     * altar, or at the room's middle in a lair without one. It never despawns ({@code BossMob}). Empty when it cannot
     * stand there: peaceful difficulty would remove it at once.
     */
    static Optional<UUID> spawn(ServerLevel level, Plot plot, LairBoss lair) {
        Boss boss = level.registryAccess().lookupOrThrow(BossRegistries.BOSS).getValue(lair.boss());
        Optional<BlockPos> spot = marker(plot, DataMarker.Kind.BOSS);
        if (boss == null || spot.isEmpty()) {
            LOGGER.error("Instance plot {}: its lair has {}, so nothing completes the run", plot.id(),
                    boss == null ? "an unknown boss " + lair.boss().identifier() : "no boss marker");
            return Optional.empty();
        }
        if (level.getDifficulty() == Difficulty.PEACEFUL && !boss.entity().isAllowedInPeaceful()) {
            return Optional.empty();
        }
        if (!(boss.entity().create(level, EntitySpawnReason.MOB_SUMMONED) instanceof Mob mob)) {
            return Optional.empty();
        }
        Vec3 feet = Vec3.atBottomCenterOf(spot.get());
        Vec3 ahead = Vec3.atBottomCenterOf(marker(plot, DataMarker.Kind.ALTAR)
                .orElseGet(() -> plot.endingRoom().orElseThrow().getCenter()));
        float yaw = yaw(feet, ahead);
        mob.snapTo(feet.x, feet.y, feet.z, yaw, 0.0F);
        mob.setYHeadRot(yaw);
        mob.setYBodyRot(yaw);
        EventHooks.finalizeMobSpawn(mob, level, level.getCurrentDifficultyAt(spot.get()),
                EntitySpawnReason.MOB_SUMMONED, null);
        return level.addFreshEntity(mob) ? Optional.of(mob.getUUID()) : Optional.empty();
    }

    /** The floor bursts where a called boss appears, and the ground rumbles. */
    static void burst(ServerLevel level, Plot plot) {
        marker(plot, DataMarker.Kind.BOSS).ifPresent(spot -> {
            Vec3 feet = Vec3.atBottomCenterOf(spot);
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, level.getBlockState(spot.below())),
                    feet.x, feet.y + 1.0, feet.z, BURST_PARTICLES, 1.0, 1.0, 1.0, 0.2);
            level.playSound(null, spot, GeneratedSounds.SPELL_ASTONE_QUAKE_RUMBLE.get(), SoundSource.HOSTILE, 1.5F,
                    0.8F);
        });
    }

    private static Optional<BlockPos> marker(Plot plot, DataMarker.Kind kind) {
        return plot.layout().flatMap(InstanceLayout::ending)
                .flatMap(ending -> plot.marker(kind, ending.room()))
                .map(marker -> plot.origin().offset(marker.pos()));
    }

    /** The yaw of someone at {@code from} who looks at {@code to}; 0 (south) when it is straight above or below. */
    private static float yaw(Vec3 from, Vec3 to) {
        double dx = to.x - from.x;
        double dz = to.z - from.z;
        return dx == 0 && dz == 0 ? 0.0F : (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90.0F;
    }
}
