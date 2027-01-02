package io.github.matejkadlec.realmforge.world;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.util.InclusiveRange;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.DensityFunctions;
import net.minecraft.world.level.levelgen.XoroshiroRandomSource;
import net.minecraft.world.level.levelgen.synth.NormalNoise;
import org.junit.jupiter.api.Test;

/** The shape of {@code realmforge:free_pillars} (RLM-899), cell by cell; the realm's own numbers are a GameTest's. */
class FreePillarsTest {
    private static final int SPACING = 64;
    private static final int CELLS = 12;
    private static final double WALL = 3.5;

    private static FreePillars pillars(long seed, double hollowChance, DensityFunction clearOf) {
        NormalNoise.NoiseParameters parameters = new NormalNoise.NoiseParameters(-4, List.of(1.0, 0.5));
        NormalNoise noise = NormalNoise.create(new XoroshiroRandomSource(seed), parameters);
        return new FreePillars(new FreePillars.Settings(new DensityFunction.NoiseHolder(Holder.direct(parameters), noise),
                SPACING, new InclusiveRange<>(5.0, 9.0), 1, hollowChance, WALL, 8, clearOf));
    }

    private static boolean rock(FreePillars pillars, int x, int z) {
        return pillars.compute(new DensityFunction.SinglePointContext(x, 64, z)) > 0;
    }

    /** The columns of a cell that are open floor, reached from the cell's corner. */
    private static Set<BlockPos> outside(FreePillars pillars, int fromX, int fromZ) {
        Set<BlockPos> seen = new HashSet<>(Set.of(new BlockPos(fromX, 0, fromZ)));
        Deque<BlockPos> queue = new ArrayDeque<>(seen);
        while (!queue.isEmpty()) {
            BlockPos at = queue.poll();
            for (Direction direction : Direction.Plane.HORIZONTAL) {
                BlockPos next = at.relative(direction);
                if (next.getX() >= fromX && next.getX() < fromX + SPACING && next.getZ() >= fromZ
                        && next.getZ() < fromZ + SPACING && !rock(pillars, next.getX(), next.getZ()) && seen.add(next)) {
                    queue.add(next);
                }
            }
        }
        return seen;
    }

    @Test
    void everyPillarIsEightToTwentyBlocksAcrossAndKeepsItsDistance() {
        FreePillars pillars = pillars(1, 0.25, DensityFunctions.constant(-1));
        for (int cell = 0; cell < CELLS * CELLS; cell++) {
            int fromX = (cell / CELLS - CELLS / 2) * SPACING;
            int fromZ = (cell % CELLS - CELLS / 2) * SPACING;
            int minX = Integer.MAX_VALUE;
            int maxX = Integer.MIN_VALUE;
            int minZ = Integer.MAX_VALUE;
            int maxZ = Integer.MIN_VALUE;
            for (int x = fromX; x < fromX + SPACING; x++) {
                for (int z = fromZ; z < fromZ + SPACING; z++) {
                    if (rock(pillars, x, z)) {
                        minX = Math.min(minX, x);
                        maxX = Math.max(maxX, x);
                        minZ = Math.min(minZ, z);
                        maxZ = Math.max(maxZ, z);
                    }
                }
            }
            int sizeX = maxX - minX + 1;
            int sizeZ = maxZ - minZ + 1;
            assertTrue(sizeX >= 8 && sizeX <= 20 && sizeZ >= 8 && sizeZ <= 20, "a pillar of " + sizeX + " by " + sizeZ);
            // Half the clearance on this side of the cell's border, the other half beyond it.
            assertTrue(minX - fromX >= 4 && fromX + SPACING - 1 - maxX >= 4 && minZ - fromZ >= 4
                    && fromZ + SPACING - 1 - maxZ >= 4, "a pillar near its cell's border at " + minX + " " + minZ);
        }
    }

    @Test
    void everyHollowPillarIsAClosedWallThreeToFourBlocksThick() {
        FreePillars pillars = pillars(2, 1, DensityFunctions.constant(-1));
        for (int cell = 0; cell < CELLS * CELLS; cell++) {
            int fromX = (cell / CELLS - CELLS / 2) * SPACING;
            int fromZ = (cell % CELLS - CELLS / 2) * SPACING;
            Set<BlockPos> outside = outside(pillars, fromX, fromZ);
            Set<BlockPos> inside = new HashSet<>();
            for (int x = fromX; x < fromX + SPACING; x++) {
                for (int z = fromZ; z < fromZ + SPACING; z++) {
                    BlockPos pos = new BlockPos(x, 0, z);
                    if (!rock(pillars, x, z) && !outside.contains(pos)) {
                        inside.add(pos);
                    }
                }
            }
            int width = inside.stream().mapToInt(BlockPos::getX).max().orElseThrow()
                    - inside.stream().mapToInt(BlockPos::getX).min().orElseThrow() + 1;
            assertTrue(width >= 4 && width <= 13, "an inside " + width + " blocks across");
            double thinnest = inside.stream().mapToDouble(pos -> outside.stream().mapToDouble(other ->
                    Math.sqrt(other.distSqr(pos))).min().orElseThrow()).min().orElseThrow();
            assertTrue(thinnest >= 3, "the inside comes within " + thinnest + " blocks of the open floor");
            BlockPos middle = new BlockPos((int) Math.round(inside.stream().mapToInt(BlockPos::getX).average().orElseThrow()),
                    0, (int) Math.round(inside.stream().mapToInt(BlockPos::getZ).average().orElseThrow()));
            for (Direction direction : Direction.Plane.HORIZONTAL) {
                int wall = 0;
                for (BlockPos pos = middle; !outside.contains(pos); pos = pos.relative(direction)) {
                    wall += rock(pillars, pos.getX(), pos.getZ()) ? 1 : 0;
                }
                assertTrue(wall >= 3 && wall <= 4, "a wall of " + wall + " blocks " + direction + " of " + middle);
            }
        }
    }

    @Test
    void aboutAsManyPillarsAreHollowAsTheChanceSays() {
        FreePillars pillars = pillars(3, 0.25, DensityFunctions.constant(-1));
        int hollow = 0;
        int cells = 400;
        for (int cell = 0; cell < cells; cell++) {
            int fromX = (cell / 20) * SPACING;
            int fromZ = (cell % 20) * SPACING;
            int open = outside(pillars, fromX, fromZ).size();
            int rock = 0;
            for (int i = 0; i < SPACING * SPACING; i++) {
                rock += rock(pillars, fromX + i / SPACING, fromZ + i % SPACING) ? 1 : 0;
            }
            hollow += open + rock < SPACING * SPACING ? 1 : 0;
        }
        assertEquals(0.25, hollow / (double) cells, 0.07);
    }

    @Test
    void noPillarStandsWhereItWouldTouchWhatItIsClearOf() {
        // Everything east of x 32 is taken: no pillar with its 8 blocks of floor round it reaches over that line.
        DensityFunction east = new DensityFunction.SimpleFunction() {
            @Override
            public double compute(DensityFunction.FunctionContext context) {
                return context.blockX() >= 32 ? 1 : -1;
            }

            @Override
            public double minValue() {
                return -1;
            }

            @Override
            public double maxValue() {
                return 1;
            }

            @Override
            public net.minecraft.util.KeyDispatchDataCodec<? extends DensityFunction> codec() {
                throw new UnsupportedOperationException();
            }
        };
        FreePillars pillars = pillars(4, 0.25, east);
        int rock = 0;
        for (int x = -256; x < 256; x++) {
            for (int z = -256; z < 256; z++) {
                if (rock(pillars, x, z)) {
                    rock++;
                    assertTrue(x < 32 - 7, "rock at x " + x);
                }
            }
        }
        assertTrue(rock > 0, "pillars west of the line");
    }

    @Test
    void theNoiseSeedsThePillars() {
        FreePillars one = pillars(5, 0.25, DensityFunctions.constant(-1));
        FreePillars same = pillars(5, 0.25, DensityFunctions.constant(-1));
        FreePillars other = pillars(6, 0.25, DensityFunctions.constant(-1));
        boolean differs = false;
        for (int x = 0; x < 128; x++) {
            for (int z = 0; z < 128; z++) {
                assertEquals(rock(one, x, z), rock(same, x, z));
                differs |= rock(one, x, z) != rock(other, x, z);
            }
        }
        assertTrue(differs, "another seed has other pillars");
        assertFalse(rock(one, 0, 0), "a cell's corner is open floor");
    }
}
