package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.atomic.LongAdder;
import java.util.function.IntPredicate;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.RandomState;
import org.slf4j.Logger;

/**
 * The caves under Undervault's floor (RLM-894; Matěj, 2026-10-20: "we add underground caves to Undervault, so it's not
 * all just solid blocks … but there are caves, just like in overworld"; "caves can be exposed on the floor, with like
 * cave entrance"): how much of the rock they take, where they open onto the floor, and that a player walks down into
 * one.
 *
 * <p>A cave entrance is a column of the open cave whose first solid block going down lies below
 * {@link RealmGameTests#ENTRANCE_BELOW}.
 */
public final class RealmCaveGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** The sample: 2,048 by 2,048 blocks around the origin, one column every 4 blocks. */
    private static final int FROM = -1024;
    private static final int STEP = 4;
    private static final int SIZE = 2048 / STEP;
    /** The heights the caves' share is measured over. */
    private static final int CAVES_FROM_Y = 10;
    private static final int CAVES_TO_Y = 40;
    /** Nothing is carved at or below this height, so the bedrock floor stays whole. */
    private static final int SOLID_TO_Y = 8;
    /** Outside an entrance's place no cave reaches this height. */
    private static final int ROOF_Y = 43;
    /** The narrowest hole that counts as one a player walks into, in blocks along x and along z. */
    private static final int ENTRANCE_WIDTH = 4;
    /** How far a walk into a cave may lead from its entrance, in blocks: the chunks the test generates. */
    private static final int WALK_RADIUS = 40;

    private RealmCaveGameTests() {
    }

    /**
     * The terrain's density function over the sample, every 2 blocks in y, without generating the chunks: caves are
     * 10 % to 25 % of the blocks between y 10 and 40, none lies at or below y 8, none reaches above y 42 outside an
     * entrance's place, and 0.3 % to 3 % of the open columns are entrances, in holes a player can walk into. Logs the
     * shares.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void cavesRunUnderTheFloorAndSomeOpenOntoIt(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        DensityFunction density = density(realm);
        DensityFunction entrancePlaces = inRealm(realm, "undervault_cave_entrance");
        LongAdder rock = new LongAdder();
        LongAdder caves = new LongAdder();
        LongAdder carvedTooLow = new LongAdder();
        LongAdder open = new LongAdder();
        LongAdder entrances = new LongAdder();
        LongAdder wideEntrances = new LongAdder();
        LongAdder cavesTooHigh = new LongAdder();
        // In parallel: the noises are immutable, and 10 million samples take one thread half a minute.
        IntStream.range(0, SIZE * SIZE).parallel().forEach(i -> {
            int x = FROM + STEP * (i / SIZE);
            int z = FROM + STEP * (i % SIZE);
            IntPredicate solid = RealmGameTests.solid(density, x, z);
            for (int y = CAVES_FROM_Y; y <= CAVES_TO_Y; y += 2) {
                (solid.test(y) ? rock : caves).increment();
            }
            for (int y = 2; y <= SOLID_TO_Y; y += 2) {
                if (!solid.test(y)) {
                    carvedTooLow.increment();
                }
            }
            int floor = RealmGameTests.floorBelow(solid);
            if (floor < 0 || RealmGameTests.ceilingAbove(solid) - floor <= RealmGameTests.OPEN_HEIGHT) {
                return;
            }
            open.increment();
            if (floor < RealmGameTests.ENTRANCE_BELOW) {
                entrances.increment();
                if (isInWideEntrance(density, x, z)) {
                    wideEntrances.increment();
                }
            } else if (entrancePlaces.compute(new DensityFunction.SinglePointContext(x, 0, z)) <= 0
                    && IntStream.range(ROOF_Y, floor).anyMatch(y -> !solid.test(y))) {
                cavesTooHigh.increment();
            }
        });
        double caveShare = caves.sum() / (double) (caves.sum() + rock.sum());
        double entranceShare = entrances.sum() / (double) open.sum();
        double wideShare = wideEntrances.sum() / (double) entrances.sum();
        String measured = String.format(Locale.ROOT, "%.1f %% of the blocks at y %d to %d are cave, %.2f %% of the open "
                        + "columns are entrances, %.0f %% of those in holes at least %d blocks wide, %d of %d open columns "
                        + "have air between y %d and the floor outside an entrance's place", 100 * caveShare, CAVES_FROM_Y,
                CAVES_TO_Y, 100 * entranceShare, 100 * wideShare, ENTRANCE_WIDTH, cavesTooHigh.sum(), open.sum(), ROOF_Y);
        LOGGER.info("Undervault's caves over 2,048 blocks: {}", measured);
        helper.assertTrue(caveShare >= 0.10 && caveShare <= 0.25, "10 % to 25 % cave under the floor: " + measured);
        helper.assertValueEqual(carvedTooLow.sum(), 0L, "blocks carved at or below y " + SOLID_TO_Y);
        helper.assertTrue(entranceShare >= 0.003 && entranceShare <= 0.03, "0.3 % to 3 % entrances: " + measured);
        helper.assertTrue(wideShare >= 0.95, "entrances are holes to walk into, no shafts: " + measured);
        // Not none: where two of a wall's tunnels lie above each other, the wall's rock between them reads as a floor.
        helper.assertTrue(cavesTooHigh.sum() * 1000 <= open.sum(), "no cave near the floor but an entrance: " + measured);
        helper.succeed();
    }

    /**
     * Generated chunks hold what the density function says: the entrance nearest to the realm's origin is open from the
     * cave above the floor down to the cave below it, and a player walks from the floor through one of the nearest
     * entrances down into the caves, and back, in steps of one block. Logs where: a seed's first stop for a playtest.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void anEntranceLeadsFromTheFloorIntoTheCaves(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        List<BlockPos> entrances = entrancesNear(density(realm), BlockPos.ZERO, 400).limit(3).toList();
        helper.assertValueEqual(entrances.size(), 3, "entrances within 400 blocks of the origin");
        boolean walked = false;
        for (BlockPos entrance : entrances) {
            ChunkPos.rangeClosed(ChunkPos.containing(entrance), WALK_RADIUS / 16 + 1)
                    .forEach(chunk -> realm.getChunk(chunk.x(), chunk.z()));
            for (int y = RealmGameTests.HIGHEST_FLOOR; y >= RealmGameTests.ENTRANCE_BELOW - 1; y--) {
                helper.assertTrue(realm.getBlockState(entrance.atY(y)).isAir(),
                        "the entrance at " + entrance + " is open at y " + y);
            }
            Optional<BlockPos> start = walkDown(realm, entrance);
            LOGGER.info("The cave entrance at {} {}: {}", entrance.getX(), entrance.getZ(),
                    start.map(pos -> "a player walks down from the floor at " + pos.toShortString())
                            .orElse("no way down on foot"));
            walked |= start.isPresent();
        }
        helper.assertTrue(walked, "a player walks down into one of the entrances " + entrances);
        helper.succeed();
    }

    /** {@code /qa realm enter} over a cave entrance lands on the realm's floor beside it, not in the cave. */
    @QaGameTest(timeoutTicks = 200)
    public static void qaRealmEnterLandsOnTheFloorBesideAnEntrance(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        List<BlockPos> entrances = entrancesNear(density(realm), BlockPos.ZERO, 400).limit(3).toList();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-entrance");
        try {
            RealmGameTests.unlock(helper, player, RealmGameTests.stone());
            for (BlockPos entrance : entrances) {
                helper.getLevel().getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack()
                                .withPermission(PermissionSet.ALL_PERMISSIONS),
                        "qa realm enter realmforge:stone " + entrance.getX() + " " + entrance.getZ());
                BlockPos at = player.blockPosition();
                helper.assertTrue(player.level() == realm && at.getY() > RealmGameTests.LOWEST_FLOOR
                                && at.distSqr(entrance.atY(at.getY())) <= 2 * 16 * 16
                                && realm.getBlockState(at.below()).isFaceSturdy(realm, at.below(), Direction.UP),
                        "the player stands on the floor beside the entrance at " + entrance + ", not at " + at);
            }
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    static DensityFunction density(ServerLevel realm) {
        return realm.getChunkSource().randomState().router().finalDensity();
    }

    /**
     * The entrances {@link #ENTRANCE_WIDTH} blocks wide and more within {@code radius} blocks of {@code centre}, the
     * nearest first and at least 64 blocks apart, at y 0. Their x and z are multiples of 4, the corners of the noise
     * cells, where the generated terrain has the density function's own values.
     */
    static Stream<BlockPos> entrancesNear(DensityFunction density, BlockPos centre, int radius) {
        Set<BlockPos> found = new HashSet<>();
        int cells = radius / STEP;
        int middleX = Math.floorDiv(centre.getX(), STEP);
        int middleZ = Math.floorDiv(centre.getZ(), STEP);
        return IntStream.rangeClosed(-cells, cells).boxed()
                .flatMap(x -> IntStream.rangeClosed(-cells, cells)
                        .mapToObj(z -> new BlockPos(STEP * (middleX + x), 0, STEP * (middleZ + z))))
                .sorted(Comparator.comparingDouble(pos -> pos.distSqr(centre.atY(0))))
                .filter(pos -> found.stream().noneMatch(other -> other.distSqr(pos) < 64 * 64)
                        && isEntrance(density, pos.getX(), pos.getZ())
                        && isWideEntrance(density, pos.getX(), pos.getZ()))
                .peek(found::add);
    }

    private static boolean isEntrance(DensityFunction density, int x, int z) {
        IntPredicate solid = RealmGameTests.solid(density, x, z);
        for (int y = RealmGameTests.OPEN_Y; y >= RealmGameTests.ENTRANCE_BELOW; y--) {
            if (solid.test(y)) {
                return false;
            }
        }
        return true;
    }

    /** Whether the hole around the entrance column is at least {@link #ENTRANCE_WIDTH} blocks wide along x and z. */
    private static boolean isWideEntrance(DensityFunction density, int x, int z) {
        return widthAlong(density, x, z, 1, 0) >= ENTRANCE_WIDTH && widthAlong(density, x, z, 0, 1) >= ENTRANCE_WIDTH;
    }

    /** Whether the entrance column belongs to a wide hole: it lies in it, or on its rounded rim within 4 blocks. */
    private static boolean isInWideEntrance(DensityFunction density, int x, int z) {
        if (isWideEntrance(density, x, z)) {
            return true;
        }
        for (int dx = -4; dx <= 4; dx += 2) {
            for (int dz = -4; dz <= 4; dz += 2) {
                if (isEntrance(density, x + dx, z + dz) && isWideEntrance(density, x + dx, z + dz)) {
                    return true;
                }
            }
        }
        return false;
    }

    private static int widthAlong(DensityFunction density, int x, int z, int stepX, int stepZ) {
        int width = 1;
        for (int sign : new int[] {1, -1}) {
            for (int i = 1; width < ENTRANCE_WIDTH && isEntrance(density, x + sign * i * stepX, z + sign * i * stepZ);
                    i++) {
                width++;
            }
        }
        return width;
    }

    /**
     * One of the content's own density functions, with the realm's noises: {@code undervault_cave_entrance} is above 0
     * in an entrance's place, {@code undervault_columns} in a pillar's rock.
     */
    static DensityFunction inRealm(ServerLevel realm, String path) {
        RandomState random = realm.getChunkSource().randomState();
        return realm.registryAccess().lookupOrThrow(Registries.DENSITY_FUNCTION)
                .getValueOrThrow(ResourceKey.create(Registries.DENSITY_FUNCTION, Realmforge.id(path)))
                .mapAll(new DensityFunction.Visitor() {
                    @Override
                    public DensityFunction apply(DensityFunction input) {
                        return input;
                    }

                    @Override
                    public DensityFunction.NoiseHolder visitNoise(DensityFunction.NoiseHolder noise) {
                        return new DensityFunction.NoiseHolder(noise.noiseData(),
                                random.getOrCreateNoise(noise.noiseData().unwrapKey().orElseThrow()));
                    }
                });
    }

    /**
     * Where on the realm's floor a walk begins that leads through {@code entrance} down into the cave below it, in steps
     * of one block up or down with room for a player, so the way back works too; empty when none does within
     * {@link #WALK_RADIUS} blocks. Searched upwards, from the cave's ground below the entrance.
     */
    private static Optional<BlockPos> walkDown(ServerLevel realm, BlockPos entrance) {
        BlockPos.MutableBlockPos ground = entrance.atY(RealmGameTests.ENTRANCE_BELOW).mutable();
        while (!stands(realm, ground) && ground.getY() > SOLID_TO_Y) {
            ground.move(Direction.DOWN);
        }
        Deque<BlockPos> queue = new ArrayDeque<>(List.of(ground.immutable()));
        Set<BlockPos> seen = new HashSet<>(queue);
        while (!queue.isEmpty()) {
            BlockPos at = queue.poll();
            if (at.getY() > RealmGameTests.LOWEST_FLOOR + 2) {
                return Optional.of(at);
            }
            for (Direction direction : Direction.Plane.HORIZONTAL) {
                for (int up = -1; up <= 1; up++) {
                    BlockPos next = at.relative(direction).above(up);
                    // A step up needs room above the head where it starts, a step down where it ends.
                    BlockPos head = up > 0 ? at.above(2) : up < 0 ? next.above(2) : next;
                    if (next.atY(0).closerThan(entrance, WALK_RADIUS) && stands(realm, next)
                            && realm.getBlockState(head).isAir() && seen.add(next)) {
                        queue.add(next);
                    }
                }
            }
        }
        return Optional.empty();
    }

    /** Whether a player can stand with their feet at {@code pos}. */
    private static boolean stands(ServerLevel realm, BlockPos pos) {
        return RealmGameTests.isOpen(realm.getBlockState(pos)) && realm.getBlockState(pos.above()).isAir()
                && realm.getBlockState(pos.below()).isFaceSturdy(realm, pos.below(), Direction.UP);
    }
}
