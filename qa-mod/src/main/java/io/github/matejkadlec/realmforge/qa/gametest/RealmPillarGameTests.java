package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.world.realm.PortalSpots;
import io.github.matejkadlec.realmforge.world.realm.RealmPortalLinker;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;
import java.util.function.Predicate;
import java.util.function.ToIntFunction;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.DensityFunction;
import org.slf4j.Logger;

/**
 * Undervault's free-standing pillars (RLM-899; Matěj, 2026-10-19: "a big pillar wall, that is like open space from each
 * sides"; 2026-12-31, on solid rock or a hollow ring: "both A and B, with A being more present, like 3:1"): how many
 * there are and how they stand, and that nobody is put into a hollow one, which has no way out.
 *
 * <p>A wall column holds no air between {@link #WALL_FROM_Y} and {@link #WALL_TO_Y}, above the floor's highest and below
 * the ceiling's lowest. Positions are columns, at y 0.
 */
public final class RealmPillarGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** The sample: 2,048 by 2,048 blocks around the origin, one column every 4 blocks. */
    private static final int FROM = -1024;
    private static final int STEP = 4;
    private static final int SIZE = 2048 / STEP;
    private static final int WALL_FROM_Y = 62;
    private static final int WALL_TO_Y = 84;
    /** The widest box of a pillar, the narrowest, and the open floor round it, in blocks. */
    private static final int WIDEST = 24;
    private static final int NARROWEST = 6;
    private static final int OPEN_ROUND = 8;

    private RealmPillarGameTests() {
    }

    /**
     * A wall that stands alone: its box and the columns inside it that are no rock, which the open floor does not reach.
     *
     * @param round whether it is one of {@code undervault_columns}, not a piece of a wall
     * @param middleOpen whether the middle of the box is no rock, so a round pillar is a ring, closed or not
     */
    record Pillar(int minX, int minZ, int maxX, int maxZ, boolean round, boolean middleOpen, Set<BlockPos> inside) {
        int widthX() {
            return maxX - minX + 1;
        }

        int widthZ() {
            return maxZ - minZ + 1;
        }

        boolean isHollow() {
            return !inside.isEmpty();
        }

        BlockPos middle() {
            return new BlockPos((minX + maxX) / 2, 0, (minZ + maxZ) / 2);
        }
    }

    /**
     * The terrain's density function over the sample, without generating the chunks: at least 20 pillars stand alone, 2
     * to 4.5 solid ones for each hollow one, every ring is closed with an inside at least 4 blocks wide, and the pillars
     * take 1 % to 3 % of the columns. Logs the numbers and the nearest of each kind.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void pillarsStandAloneAndOneInFourIsHollow(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        List<Pillar> pillars = pillars(realm, FROM, FROM, SIZE);
        DensityFunction columns = RealmCaveGameTests.inRealm(realm, "undervault_columns");
        double share = IntStream.range(0, SIZE * SIZE).parallel()
                .filter(i -> columns.compute(new DensityFunction.SinglePointContext(FROM + STEP * (i / SIZE), 64,
                        FROM + STEP * (i % SIZE))) > 0).count() / (double) (SIZE * SIZE);
        long hollow = pillars.stream().filter(Pillar::isHollow).count();
        long solid = pillars.size() - hollow;
        String measured = String.format(Locale.ROOT, "%d solid and %d hollow (%.1f to 1), %d to %d blocks across, "
                        + "%.2f %% of the columns", solid, hollow, solid / (double) hollow,
                pillars.stream().mapToInt(pillar -> Math.min(pillar.widthX(), pillar.widthZ())).min().orElse(0),
                pillars.stream().mapToInt(pillar -> Math.max(pillar.widthX(), pillar.widthZ())).max().orElse(0),
                100 * share);
        LOGGER.info("Undervault's pillars that stand alone over 2,048 blocks: {}; {} are pieces of walls", measured,
                pillars.stream().filter(pillar -> !pillar.round()).count());
        for (boolean ring : new boolean[] {false, true}) {
            LOGGER.info("The nearest {} pillars: {}", ring ? "hollow" : "solid", nearest(pillars, ring).limit(3)
                    .map(pillar -> pillar.middle().getX() + " " + pillar.middle().getZ() + " (" + pillar.widthX() + " by "
                            + pillar.widthZ() + ")").toList());
        }
        helper.assertTrue(pillars.size() >= 20, "at least 20 pillars stand alone: " + measured);
        helper.assertTrue(solid >= 2 * hollow && solid <= 4.5 * hollow, "2 to 4.5 solid for each hollow: " + measured);
        helper.assertTrue(share >= 0.01 && share <= 0.03, "1 % to 3 % of the columns: " + measured);
        for (Pillar pillar : pillars) {
            // What is left of a wall where its tunnels cut it can stand alone too, and is as wide as it is.
            helper.assertTrue(!pillar.round() || pillar.widthX() >= 8 && pillar.widthX() <= 20 && pillar.widthZ() >= 8
                    && pillar.widthZ() <= 20, "8 to 20 blocks across: " + pillar);
            helper.assertTrue(!pillar.round() || pillar.isHollow() == pillar.middleOpen(), "a ring is closed: " + pillar);
            if (pillar.isHollow()) {
                helper.assertTrue(width(pillar.inside(), BlockPos::getX) >= 4
                        && width(pillar.inside(), BlockPos::getZ) >= 4, "an inside at least 4 blocks wide: " + pillar);
            }
        }
        helper.succeed();
    }

    /**
     * In the generated chunks too the nearest hollow pillars are closed from the floor to the ceiling, the nearest solid
     * ones are rock in the middle, and {@code /qa realm enter} into either lands on the open floor.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void qaRealmEnterNeverLandsInAHollowPillar(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        List<Pillar> pillars = pillars(realm, -512, -512, 1024 / STEP);
        PortalSpots.Terrain terrain = RealmPortalLinker.terrain(realm);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-pillar");
        try {
            RealmGameTests.unlock(helper, player, RealmGameTests.stone());
            for (Pillar pillar : Stream.concat(nearest(pillars, true).limit(3), nearest(pillars, false).limit(1)).toList()) {
                BlockPos middle = pillar.middle();
                ChunkPos.rangeClosed(ChunkPos.containing(middle), 2).forEach(chunk -> realm.getChunk(chunk.x(), chunk.z()));
                for (int y = WALL_FROM_Y; y <= WALL_TO_Y; y++) {
                    helper.assertValueEqual(terrain.free(middle.atY(y)), pillar.isHollow(), "air in the middle of " + pillar);
                    helper.assertTrue(!pillar.isHollow() || PortalSpots.isInShaft(terrain, middle.atY(y)),
                            "no way out at y " + y + " of " + pillar);
                }
                helper.getLevel().getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack()
                                .withPermission(PermissionSet.ALL_PERMISSIONS),
                        "qa realm enter realmforge:stone " + middle.getX() + " " + middle.getZ());
                BlockPos at = player.blockPosition();
                helper.assertTrue(player.level() == realm && at.distSqr(middle.atY(at.getY())) <= 2 * 16 * 16
                        && !PortalSpots.isInShaft(terrain, at), "the player stands outside " + pillar + ", not at " + at);
            }
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** The hollow or the solid ones of {@code pillars}, the nearest to the realm's origin first. */
    static Stream<Pillar> nearest(Collection<Pillar> pillars, boolean hollow) {
        return pillars.stream().filter(pillar -> pillar.isHollow() == hollow)
                .sorted(Comparator.comparingDouble(pillar -> pillar.middle().distSqr(BlockPos.ZERO)));
    }

    /**
     * The pillars that stand alone in a square of {@code size} by {@code size} samples, {@link #STEP} blocks apart: the
     * connected groups of wall columns that fit into a box {@link #WIDEST} blocks wide, are at least {@link #NARROWEST}
     * blocks across and have no wall column within {@link #OPEN_ROUND} blocks of their box, measured block by block.
     */
    static List<Pillar> pillars(ServerLevel realm, int fromX, int fromZ, int size) {
        DensityFunction density = RealmCaveGameTests.density(realm);
        DensityFunction columns = RealmCaveGameTests.inRealm(realm, "undervault_columns");
        // In parallel: the noises are immutable, and the pillars' cells are the same whichever thread fills them.
        Set<BlockPos> samples = IntStream.range(0, size * size).parallel()
                .mapToObj(i -> new BlockPos(fromX + STEP * (i / size), 0, fromZ + STEP * (i % size)))
                .filter(column -> isWall(density, column)).collect(Collectors.toSet());
        List<BlockPos> starts = new ArrayList<>();
        Set<BlockPos> seen = new HashSet<>();
        for (BlockPos sample : samples) {
            if (!seen.contains(sample)) {
                Set<BlockPos> group = group(sample, STEP, samples::contains);
                seen.addAll(group);
                if (width(group, BlockPos::getX) <= WIDEST && width(group, BlockPos::getZ) <= WIDEST) {
                    starts.add(sample);
                }
            }
        }
        return starts.parallelStream().map(start -> pillar(density, columns, start)).filter(Objects::nonNull).distinct().toList();
    }

    /** The pillar of the wall column {@code start}, or null when what stands there is none or does not stand alone. */
    private static Pillar pillar(DensityFunction density, DensityFunction columns, BlockPos start) {
        int reach = WIDEST + OPEN_ROUND + 1;
        Set<BlockPos> walls = BlockPos.betweenClosedStream(start.offset(-reach, 0, -reach), start.offset(reach, 0, reach))
                .map(BlockPos::immutable).filter(column -> isWall(density, column)).collect(Collectors.toSet());
        Set<BlockPos> rock = group(start, 1, walls::contains);
        int widthX = width(rock, BlockPos::getX);
        int widthZ = width(rock, BlockPos::getZ);
        if (Math.max(widthX, widthZ) > WIDEST || Math.min(widthX, widthZ) < NARROWEST) {
            return null;
        }
        int minX = rock.stream().mapToInt(BlockPos::getX).min().orElseThrow();
        int minZ = rock.stream().mapToInt(BlockPos::getZ).min().orElseThrow();
        int maxX = minX + widthX - 1;
        int maxZ = minZ + widthZ - 1;
        if (walls.stream().anyMatch(column -> !rock.contains(column) && column.getX() >= minX - OPEN_ROUND
                && column.getX() <= maxX + OPEN_ROUND && column.getZ() >= minZ - OPEN_ROUND
                && column.getZ() <= maxZ + OPEN_ROUND)) {
            return null;
        }
        // Everything in the box and one column round it that the open floor does not reach is inside.
        Set<BlockPos> box = BlockPos.betweenClosedStream(minX - 1, 0, minZ - 1, maxX + 1, 0, maxZ + 1)
                .map(BlockPos::immutable).filter(column -> !rock.contains(column)).collect(Collectors.toSet());
        Deque<BlockPos> queue = new ArrayDeque<>(List.of(new BlockPos(minX - 1, 0, minZ - 1)));
        box.remove(queue.peek());
        while (!queue.isEmpty()) {
            BlockPos at = queue.poll();
            for (Direction direction : Direction.Plane.HORIZONTAL) {
                if (box.remove(at.relative(direction))) {
                    queue.add(at.relative(direction));
                }
            }
        }
        return new Pillar(minX, minZ, maxX, maxZ, isWall(columns, start),
                !rock.contains(new BlockPos((minX + maxX) / 2, 0, (minZ + maxZ) / 2)), Set.copyOf(box));
    }

    /** The columns connected to {@code start}, over corners too, in steps of {@code step} blocks. */
    private static Set<BlockPos> group(BlockPos start, int step, Predicate<BlockPos> member) {
        Set<BlockPos> group = new HashSet<>(Set.of(start));
        Deque<BlockPos> queue = new ArrayDeque<>(group);
        while (!queue.isEmpty()) {
            BlockPos at = queue.poll();
            for (int dx = -step; dx <= step; dx += step) {
                for (int dz = -step; dz <= step; dz += step) {
                    BlockPos next = at.offset(dx, 0, dz);
                    if (!group.contains(next) && member.test(next)) {
                        group.add(next);
                        queue.add(next);
                    }
                }
            }
        }
        return group;
    }

    private static int width(Collection<BlockPos> columns, ToIntFunction<BlockPos> axis) {
        return columns.stream().mapToInt(axis).max().orElseThrow() - columns.stream().mapToInt(axis).min().orElseThrow() + 1;
    }

    private static boolean isWall(DensityFunction density, BlockPos column) {
        for (int y = WALL_FROM_Y; y <= WALL_TO_Y; y += 2) {
            if (density.compute(new DensityFunction.SinglePointContext(column.getX(), y, column.getZ())) <= 0) {
                return false;
            }
        }
        return true;
    }
}
