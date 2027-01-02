package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.NoiseColumn;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.XoroshiroRandomSource;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.level.levelgen.placement.PlacementContext;
import net.minecraft.world.level.levelgen.placement.PlacementModifier;
import org.slf4j.Logger;

/**
 * The low outcrops on Undervault's floor, {@code realmforge:floor_outcrop} (RLM-899; Matěj, 2026-10-19: "3 blocks tall
 * platform of random horizontal shape, 7x8 in the longest axes; could be a bit bigger, a bit smaller, a bit taller, Y
 * can be higher towards the center of that structure, and 2 blocks minimum on the edges").
 */
public final class FloorOutcropGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final List<Integer> SEEDS = List.of(1, 2, 3, 4, 5);
    /** The middle of the 17 by 17 platform's floor. */
    private static final BlockPos MIDDLE = new BlockPos(8, 0, 8);
    private static final int REACH = 8;
    /** The chunks searched for generated outcrops: a square of this many chunks from the realm's origin. */
    private static final int CHUNKS = 10;

    private FloorOutcropGameTests() {
    }

    /** An outcrop is 5 to 11 blocks wide and 2 to 4 high, highest in its middle, of the stone it stands on. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void anOutcropIsALowPlatformOfTheFloorsStone(GameTestHelper helper) {
        for (Block stone : List.of(GeneratedBlocks.VAULTSTONE.get(), GeneratedBlocks.MOTTLESTONE.get())) {
            Set<Set<BlockPos>> footprints = new HashSet<>();
            for (int seed : SEEDS) {
                String which = stone + " with the seed " + seed;
                floor(helper, stone);
                helper.assertTrue(place(helper, seed), which + " places an outcrop");
                Map<BlockPos, Integer> heights = heights(helper, stone, which);
                int minX = heights.keySet().stream().mapToInt(BlockPos::getX).min().orElseThrow();
                int maxX = heights.keySet().stream().mapToInt(BlockPos::getX).max().orElseThrow();
                int minZ = heights.keySet().stream().mapToInt(BlockPos::getZ).min().orElseThrow();
                int maxZ = heights.keySet().stream().mapToInt(BlockPos::getZ).max().orElseThrow();
                int widthX = maxX - minX + 1;
                int widthZ = maxZ - minZ + 1;
                helper.assertTrue(widthX >= 5 && widthX <= 11 && widthZ >= 5 && widthZ <= 11,
                        which + ": 5 to 11 blocks wide, not " + widthX + " by " + widthZ);
                int peak = heights.values().stream().mapToInt(Integer::intValue).max().orElseThrow();
                helper.assertTrue(peak >= 3 && peak <= 4 && heights.values().stream().allMatch(height -> height >= 2),
                        which + ": 2 to 4 blocks high, not " + heights);
                heights.forEach((column, height) -> helper.assertTrue(height < peak
                                || column.getX() >= minX + widthX / 4 && column.getX() <= maxX - widthX / 4
                                && column.getZ() >= minZ + widthZ / 4 && column.getZ() <= maxZ - widthZ / 4,
                        which + ": its highest column " + column + " lies in the inner half of " + heights));
                footprints.add(Set.copyOf(heights.keySet()));
            }
            helper.assertTrue(footprints.size() >= 2, "different shapes of " + stone);
        }
        helper.succeed();
    }

    /** On gravel, and on anything else that is not one of its stones, nothing is placed. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void noOutcropStandsOnGravel(GameTestHelper helper) {
        floor(helper, Blocks.GRAVEL);
        for (int seed : SEEDS) {
            helper.assertFalse(place(helper, seed), "an outcrop on gravel with the seed " + seed);
        }
        helper.assertTrue(heights(helper, Blocks.GRAVEL, "gravel").isEmpty(), "nothing stands on the gravel");
        helper.succeed();
    }

    /** A column over a hole deeper than a step, and one under a low roof, stays as it is. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void anOutcropLeavesHolesAndLowPassagesOpen(GameTestHelper helper) {
        floor(helper, GeneratedBlocks.VAULTSTONE.get());
        BlockPos hole = MIDDLE.east(2);
        BlockPos roof = MIDDLE.west(2).above(4);
        helper.setBlock(hole, Blocks.AIR);
        helper.setBlock(hole.below(), Blocks.AIR);
        helper.setBlock(hole.below(2), Blocks.AIR);
        helper.setBlock(roof, Blocks.STONE);
        helper.assertTrue(place(helper, 1), "an outcrop round the hole");
        for (int up = -2; up <= 4; up++) {
            helper.assertBlockPresent(Blocks.AIR, hole.above(up));
        }
        for (int up = 1; up < 4; up++) {
            helper.assertBlockPresent(Blocks.AIR, roof.atY(up));
        }
        helper.succeed();
    }

    /**
     * Undervault's chunks have them: where the placed feature's own draw puts one, rock of the floor's stone stands 3 or
     * 4 blocks above the floor the terrain's noise gives. Logs where the first ones stand.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void undervaultsFloorHasOutcrops(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        PlacedFeature feature = realm.registryAccess().lookupOrThrow(Registries.PLACED_FEATURE)
                .getValueOrThrow(ResourceKey.create(Registries.PLACED_FEATURE, Realmforge.id("floor_outcrop")));
        int drawn = 0;
        Set<BlockPos> standing = new HashSet<>();
        for (int chunk = 0; chunk < CHUNKS * CHUNKS; chunk++) {
            ChunkPos at = new ChunkPos(chunk / CHUNKS, chunk % CHUNKS);
            ChunkPos.rangeClosed(at, 1).forEach(near -> realm.getChunk(near.x(), near.z()));
            Optional<BlockPos> top = drawnPlace(realm, feature, at);
            if (top.isPresent()) {
                drawn++;
                NoiseColumn terrain = realm.getChunkSource().getGenerator().getBaseColumn(top.get().getX(),
                        top.get().getZ(), realm, realm.getChunkSource().randomState());
                int floor = RealmGameTests.floorBelow(y -> !terrain.getBlock(y).isAir());
                int height = top.get().getY() - floor;
                BlockState stone = realm.getBlockState(top.get());
                if (height >= 3 && height <= 4 && stone.equals(realm.getBlockState(top.get().atY(floor)))) {
                    standing.add(top.get());
                }
            }
        }
        LOGGER.info("Undervault's outcrops in {} chunks: {} drawn, {} stand, the nearest at {}", CHUNKS * CHUNKS, drawn,
                standing.size(), standing.stream().sorted(Comparator.comparingDouble(
                        pos -> pos.distSqr(BlockPos.ZERO))).limit(4).map(BlockPos::toShortString).toList());
        helper.assertTrue(!standing.isEmpty(), "an outcrop in " + CHUNKS * CHUNKS + " chunks, of " + drawn + " drawn");
        helper.succeed();
    }

    /**
     * Where the chunk's decoration puts the feature, as {@code ChunkGenerator#applyBiomeDecoration} draws it: it is the
     * only feature of its step. In the generated chunk the scan down from the cave finds the outcrop's top.
     */
    private static Optional<BlockPos> drawnPlace(ServerLevel realm, PlacedFeature feature, ChunkPos chunk) {
        BlockPos origin = new BlockPos(chunk.getMinBlockX(), realm.getMinY(), chunk.getMinBlockZ());
        WorldgenRandom random = new WorldgenRandom(new XoroshiroRandomSource(0));
        random.setFeatureSeed(random.setDecorationSeed(realm.getSeed(), origin.getX(), origin.getZ()), 0,
                GenerationStep.Decoration.LOCAL_MODIFICATIONS.ordinal());
        PlacementContext context = new PlacementContext(realm, realm.getChunkSource().getGenerator(), Optional.of(feature));
        Stream<BlockPos> places = Stream.of(origin);
        for (PlacementModifier modifier : feature.placement()) {
            places = places.flatMap(pos -> modifier.getPositions(context, random, pos));
        }
        return places.findFirst();
    }

    private static boolean place(GameTestHelper helper, int seed) {
        ServerLevel level = helper.getLevel();
        return level.registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE)
                .getValueOrThrow(ResourceKey.create(Registries.CONFIGURED_FEATURE, Realmforge.id("floor_outcrop")))
                .place(level, level.getChunkSource().getGenerator(), RandomSource.create(seed), helper.absolutePos(MIDDLE));
    }

    /** A floor of {@code stone}, three blocks thick, with nothing above it. */
    private static void floor(GameTestHelper helper, Block stone) {
        for (BlockPos pos : BlockPos.betweenClosed(MIDDLE.offset(-REACH, -2, -REACH), MIDDLE.offset(REACH, 8, REACH))) {
            helper.setBlock(pos, pos.getY() <= 0 ? stone : Blocks.AIR);
        }
    }

    /** The columns something stands on, with their heights; all of it is {@code stone}, without a gap. */
    private static Map<BlockPos, Integer> heights(GameTestHelper helper, Block stone, String which) {
        Map<BlockPos, Integer> heights = new HashMap<>();
        for (BlockPos pos : BlockPos.betweenClosed(MIDDLE.offset(-REACH, 1, -REACH), MIDDLE.offset(REACH, 8, REACH))) {
            BlockState state = helper.getBlockState(pos);
            if (!state.isAir()) {
                helper.assertTrue(state.is(stone), which + ": all of " + stone + ", not " + state);
                helper.assertFalse(helper.getBlockState(pos.below()).isAir(), which + ": nothing hangs at " + pos);
                heights.merge(pos.atY(0), pos.getY(), Math::max);
            }
        }
        return heights;
    }
}
