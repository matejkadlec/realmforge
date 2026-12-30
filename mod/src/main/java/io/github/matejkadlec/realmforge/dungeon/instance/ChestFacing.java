package io.github.matejkadlec.realmforge.dungeon.instance;

import java.util.Comparator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

/**
 * Which way a chest at a room's {@code chest} or {@code reward} marker faces: towards the middle of its room (RLM-789).
 * A marker names a cell only, so the direction comes from what stands round it. A run's chests turn by it
 * ({@link InstanceBuilder#placeChests}), and the QA mod's stand-ins in a room shown for a look.
 */
public final class ChestFacing {
    private ChestFacing() {
    }

    /**
     * The side of {@code pos} that leads most towards the middle of {@code room}, among those a player can open the
     * chest from. A chest with a wall behind it turns its back to that wall, so one in a niche looks out of the niche
     * even when the middle lies further along the wall. The same cells always give the same side.
     *
     * @param level the blocks round the chest, already in place
     * @param pos the chest's cell
     * @param room the box of the chest's room, in the same coordinates
     */
    public static Direction towardsMiddle(BlockGetter level, BlockPos pos, BoundingBox room) {
        return Direction.Plane.HORIZONTAL.stream().max(Comparator
                .comparing((Direction side) -> isOpen(level, pos.relative(side)))
                .thenComparing(side -> towards(side, pos, room) > 0 && hasWallBehind(level, pos, side))
                .thenComparingInt(side -> towards(side, pos, room))).orElseThrow();
    }

    /** How far the room's middle lies from a cell in a direction, in half blocks; negative when it lies behind. */
    private static int towards(Direction side, BlockPos pos, BoundingBox room) {
        return side.getStepX() * (room.minX() + room.maxX() - 2 * pos.getX())
                + side.getStepZ() * (room.minZ() + room.maxZ() - 2 * pos.getZ());
    }

    private static boolean isOpen(BlockGetter level, BlockPos pos) {
        return level.getBlockState(pos).getCollisionShape(level, pos).isEmpty();
    }

    private static boolean hasWallBehind(BlockGetter level, BlockPos pos, Direction side) {
        BlockPos behind = pos.relative(side.getOpposite());
        return level.getBlockState(behind).isFaceSturdy(level, behind, side);
    }
}
