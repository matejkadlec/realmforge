package io.github.matejkadlec.realmforge.spell;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.util.Util;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** Where a creature can stand, for the effects that put one down: {@link SummonEffect} and {@link BlinkEffect}. */
final class StandingSpots {
    /** How far above or below the feet a search starts from a spot may lie, in blocks. */
    static final int MAX_HEIGHT_OFFSET = 3;

    private StandingSpots() {
    }

    /**
     * The middles of the blocks within {@code radius} of {@code around}, measured across the ground, with a solid floor
     * for {@code type}, at most {@value #MAX_HEIGHT_OFFSET} blocks above or below {@code feet}: the columns in random
     * order, and in each the heights nearest {@code feet} first. Found one by one, as the stream asks for them.
     */
    static Stream<Vec3> floors(ServerLevel level, EntityType<?> type, Vec3 around, double radius, double feet,
            RandomSource random) {
        List<Integer> heights = IntStream.rangeClosed(Mth.ceil(feet - MAX_HEIGHT_OFFSET),
                Mth.floor(feet + MAX_HEIGHT_OFFSET)).boxed()
                .sorted(Comparator.comparingDouble(y -> Math.abs(y - feet))).toList();
        List<BlockPos> columns = new ArrayList<>();
        for (int x = Mth.floor(around.x - radius); x <= Mth.floor(around.x + radius); x++) {
            for (int z = Mth.floor(around.z - radius); z <= Mth.floor(around.z + radius); z++) {
                if (Mth.lengthSquared(x + 0.5 - around.x, z + 0.5 - around.z) <= radius * radius) {
                    columns.add(new BlockPos(x, 0, z));
                }
            }
        }
        Util.shuffle(columns, random);
        return columns.stream().flatMap(column -> heights.stream().map(column::atY))
                .filter(pos -> level.isLoaded(pos) && isFloor(level, type, pos)).map(Vec3::atBottomCenterOf);
    }

    /** Whether {@code type} can stand in {@code pos}: a solid floor below, nothing in it that blocks or hurts it. */
    private static boolean isFloor(ServerLevel level, EntityType<?> type, BlockPos pos) {
        BlockPos below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP)
                && NaturalSpawner.isValidEmptySpawnBlock(level, pos, level.getBlockState(pos),
                        level.getFluidState(pos), type);
    }

    /** Whether {@code body}, at its own size, fits at {@code spot}: no block, no liquid, no other living creature. */
    static boolean hasRoom(ServerLevel level, LivingEntity body, Vec3 spot) {
        AABB box = body.getDimensions(body.getPose()).makeBoundingBox(spot);
        return level.noCollision(body, box) && !level.containsAnyLiquid(box)
                && level.getEntitiesOfClass(LivingEntity.class, box, other -> other != body && other.isAlive())
                        .isEmpty();
    }

    /** Where {@code caster} sees a spot from: its eyes, and where they would be in the middle of its bounds. */
    static List<Vec3> eyes(LivingEntity caster) {
        List<Vec3> eyes = new ArrayList<>();
        if (caster instanceof CasterBounds bounds) {
            bounds.middle().ifPresent(spot -> eyes.add(spot.add(0, caster.getEyeHeight(), 0)));
        }
        eyes.add(caster.getEyePosition());
        return eyes;
    }

    /** Whether no block lies between one of {@code eyes} and the eyes of {@code body} at {@code spot}. */
    static boolean isSeen(ServerLevel level, List<Vec3> eyes, LivingEntity body, Vec3 spot) {
        Vec3 point = spot.add(0, body.getEyeHeight(), 0);
        return eyes.stream().anyMatch(from -> level.clip(new ClipContext(from, point, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, body)).getType() == HitResult.Type.MISS);
    }
}
