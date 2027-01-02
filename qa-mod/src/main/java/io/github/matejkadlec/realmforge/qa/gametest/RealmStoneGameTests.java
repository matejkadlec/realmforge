package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;
import net.minecraft.world.level.levelgen.feature.configurations.OreConfiguration;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import org.slf4j.Logger;

/**
 * What lies under Undervault's floor (RLM-895; Matěj, 2026-10-19: "add Gravel and Tuff both to spawn on the floor level
 * and below the floor level"; "add another kind of stone to spawn below the floor"): siltstone with about half as much
 * vaultstone in it, blobs of gravel and tuff that also show on the floor, and the ancient debris; and the amount of our
 * ores, which lie in vaultstone alone at every height (RLM-897), with the gem ores' small veins (RLM-898).
 *
 * <p>Measured in 64 generated chunks away from the realm's origin, where no other test builds.
 */
public final class RealmStoneGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** The sample's first chunk along x and z, and its size in chunks. */
    private static final int FROM_X = -80;
    private static final int FROM_Z = 40;
    private static final int SIZE = 8;
    private static final int CHUNKS = SIZE * SIZE;
    /** The rock under the floor: siltstone and vaultstone are compared below this height. */
    private static final int ROCK_BELOW_Y = 40;
    /** The heights the share of gravel and tuff is measured over. */
    private static final int BLOBS_FROM_Y = 10;
    private static final int BLOBS_TO_Y = 40;
    /** Ancient debris lies at or below this height. */
    private static final int DEBRIS_TO_Y = 46;
    /** Ancient debris per chunk before RLM-895, the mean over 384 chunks; Matěj's ore table (RLM-449) fixes the amount. */
    private static final double OLD_DEBRIS_PER_CHUNK = 3.72;
    /**
     * Vanilla's iron, gold and emerald ore per chunk before RLM-897, when they replaced every stone of the realm, the
     * mean over 576 chunks; the amount is Matěj's (RLM-449).
     */
    private static final double OLD_IRON_PER_CHUNK = 63.5;
    private static final double OLD_GOLD_PER_CHUNK = 39.8;
    private static final double OLD_EMERALD_PER_CHUNK = 39.2;
    /** The most blocks of one gem's vein (Matěj, 2026-10-15), and how many veins the test draws of each gem. */
    private static final int GEM_VEIN = 3;
    private static final int VEINS = 400;
    /** The gem ores lie below and above these heights too: under the floor's lowest and above its highest. */
    private static final int UNDER_THE_FLOOR_Y = 40;
    private static final int ABOVE_THE_FLOOR_Y = 62;

    private RealmStoneGameTests() {
    }

    /**
     * Below y 40 siltstone is the most common block and vaultstone 28 % to 38 % of the two; gravel and tuff are 3 % to
     * 8 % of the solid blocks at y 10 to 40, and each 0.5 % to 4 % of the floor's surface. Ancient debris keeps its old
     * amount (0.9 to 1.3 times), lies nowhere above y 46 and touches no air. Logs the shares.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void theRockUnderTheFloorIsAMixOfStones(GameTestHelper helper) {
        ServerLevel realm = generate(helper);
        Map<Block, Integer> rock = new HashMap<>();
        Map<Block, Integer> blobs = new HashMap<>();
        Map<Block, Integer> surface = new HashMap<>();
        int debris = 0;
        int debrisTooHigh = 0;
        int debrisInAir = 0;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (ChunkAccess chunk : chunks(realm)) {
            for (int column = 0; column < 256; column++) {
                int x = chunk.getPos().getMinBlockX() + column / 16;
                int z = chunk.getPos().getMinBlockZ() + column % 16;
                for (int y = 1; y < 127; y++) {
                    BlockState state = chunk.getBlockState(pos.set(x, y, z));
                    if (state.isAir()) {
                        continue;
                    }
                    if (y < ROCK_BELOW_Y) {
                        rock.merge(state.getBlock(), 1, Integer::sum);
                    }
                    if (y >= BLOBS_FROM_Y && y <= BLOBS_TO_Y) {
                        blobs.merge(state.getBlock(), 1, Integer::sum);
                    }
                    if (state.is(Blocks.ANCIENT_DEBRIS)) {
                        debris++;
                        debrisTooHigh += y > DEBRIS_TO_Y ? 1 : 0;
                        debrisInAir += touchesAir(realm, pos) ? 1 : 0;
                    }
                }
                int floor = RealmGameTests.floorBelow(y -> !RealmGameTests.isOpen(chunk.getBlockState(pos.set(x, y, z))));
                if (floor >= 0) {
                    surface.merge(chunk.getBlockState(pos.set(x, floor, z)).getBlock(), 1, Integer::sum);
                }
            }
        }
        double siltstone = share(rock, GeneratedBlocks.SILTSTONE.get());
        double vaultstone = share(rock, GeneratedBlocks.VAULTSTONE.get());
        double vaultstoneOfBoth = vaultstone / (siltstone + vaultstone);
        double gravelAndTuff = share(blobs, Blocks.GRAVEL) + share(blobs, Blocks.TUFF);
        double debrisPerChunk = debris / (double) CHUNKS;
        String measured = String.format(Locale.ROOT, "below y %d %.1f %% siltstone and %.1f %% vaultstone (%.1f %% of the "
                        + "two), at y %d to %d %.1f %% gravel and %.1f %% tuff, on the floor %.1f %% gravel and %.1f %% tuff, "
                        + "%.2f ancient debris per chunk", ROCK_BELOW_Y, 100 * siltstone, 100 * vaultstone,
                100 * vaultstoneOfBoth, BLOBS_FROM_Y, BLOBS_TO_Y, 100 * share(blobs, Blocks.GRAVEL),
                100 * share(blobs, Blocks.TUFF), 100 * share(surface, Blocks.GRAVEL), 100 * share(surface, Blocks.TUFF),
                debrisPerChunk);
        LOGGER.info("Undervault's rock under the floor over {} chunks: {}", CHUNKS, measured);
        Block mostCommon = rock.entrySet().stream().max(Map.Entry.comparingByValue()).orElseThrow().getKey();
        helper.assertValueEqual(mostCommon, GeneratedBlocks.SILTSTONE.get(), "the most common block under the floor");
        helper.assertTrue(vaultstoneOfBoth >= 0.28 && vaultstoneOfBoth <= 0.38,
                "siltstone about twice as common as vaultstone: " + measured);
        helper.assertTrue(rock.containsKey(Blocks.GRAVEL) && rock.containsKey(Blocks.TUFF)
                && gravelAndTuff >= 0.03 && gravelAndTuff <= 0.08, "3 % to 8 % gravel and tuff: " + measured);
        for (Block block : List.of(Blocks.GRAVEL, Blocks.TUFF)) {
            double onTheFloor = share(surface, block);
            helper.assertTrue(onTheFloor >= 0.005 && onTheFloor <= 0.04,
                    "0.5 % to 4 % of the floor is " + block + ": " + measured);
        }
        helper.assertTrue(debrisPerChunk >= 0.9 * OLD_DEBRIS_PER_CHUNK && debrisPerChunk <= 1.3 * OLD_DEBRIS_PER_CHUNK,
                "as much ancient debris as before: " + measured);
        helper.assertValueEqual(debrisTooHigh, 0, "ancient debris above y " + DEBRIS_TO_Y);
        helper.assertValueEqual(debrisInAir, 0, "ancient debris touching air");
        helper.succeed();
    }

    /** Our ores keep the amount vanilla's had in the realm, 0.9 to 1.2 times it each. Logs the amounts. */
    @QaGameTest(timeoutTicks = 400)
    public static void theOresKeepTheirAmount(GameTestHelper helper) {
        ServerLevel realm = generate(helper);
        Map<Block, Integer> ores = new HashMap<>();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (ChunkAccess chunk : chunks(realm)) {
            for (int column = 0; column < 256; column++) {
                int x = chunk.getPos().getMinBlockX() + column / 16;
                int z = chunk.getPos().getMinBlockZ() + column % 16;
                for (int y = 1; y < 127; y++) {
                    ores.merge(chunk.getBlockState(pos.set(x, y, z)).getBlock(), 1, Integer::sum);
                }
            }
        }
        Map<Block, Double> before = Map.of(GeneratedBlocks.VAULTSTONE_IRON_ORE.get(), OLD_IRON_PER_CHUNK,
                GeneratedBlocks.VAULTSTONE_GOLD_ORE.get(), OLD_GOLD_PER_CHUNK,
                GeneratedBlocks.VAULTSTONE_EMERALD_ORE.get(), OLD_EMERALD_PER_CHUNK);
        before.forEach((ore, old) -> {
            double perChunk = ores.getOrDefault(ore, 0) / (double) CHUNKS;
            String measured = String.format(Locale.ROOT, "%s: %.1f per chunk over %d chunks, %.1f before", ore, perChunk,
                    CHUNKS, old);
            LOGGER.info("Undervault's {}", measured);
            helper.assertTrue(perChunk >= 0.9 * old && perChunk <= 1.2 * old, "as much ore as before: " + measured);
        });
        helper.succeed();
    }

    /**
     * Iron, gold, emerald and the gem ores replace vaultstone alone (Matěj, 2026-12-31: ores "only for Vaultstone now"), and no
     * feature that places an ore replaces gravel or tuff. Checked on the features, not on the blocks around an ore: a
     * neighbouring chunk's gravel may close in on an ore afterwards.
     */
    @QaGameTest
    public static void oresReplaceOnlyTheirStones(GameTestHelper helper) {
        Biome biome = helper.getLevel().registryAccess().lookupOrThrow(Registries.BIOME)
                .getValueOrThrow(ResourceKey.create(Registries.BIOME, Realmforge.id("undervault")));
        Set<Block> stones = Set.of(GeneratedBlocks.VAULTSTONE.get(), GeneratedBlocks.MOTTLESTONE.get(), Blocks.GRAVEL,
                Blocks.TUFF);
        Set<Block> ours = Set.of(GeneratedBlocks.VAULTSTONE_IRON_ORE.get(), GeneratedBlocks.VAULTSTONE_GOLD_ORE.get(),
                GeneratedBlocks.VAULTSTONE_EMERALD_ORE.get(), GeneratedBlocks.VAULTSTONE_RUBY_ORE.get(),
                GeneratedBlocks.VAULTSTONE_SAPPHIRE_ORE.get(), GeneratedBlocks.VAULTSTONE_TOPAZ_ORE.get());
        List<Block> otherStones = List.of(GeneratedBlocks.MOTTLESTONE.get(), GeneratedBlocks.SILTSTONE.get(),
                GeneratedBlocks.CORESLATE.get());
        RandomSource random = RandomSource.create(0);
        Set<Block> ores = new HashSet<>();
        for (HolderSet<PlacedFeature> step : biome.getGenerationSettings().features()) {
            for (Holder<PlacedFeature> feature : step) {
                if (!(feature.value().feature().value().config() instanceof OreConfiguration config)) {
                    continue;
                }
                for (OreConfiguration.TargetBlockState target : config.targetStates) {
                    if (stones.contains(target.state.getBlock())) {
                        continue;
                    }
                    ores.add(target.state.getBlock());
                    for (Block block : List.of(Blocks.GRAVEL, Blocks.TUFF)) {
                        helper.assertFalse(target.target.test(block.defaultBlockState(), random),
                                feature.getRegisteredName() + " replaces " + block);
                    }
                    if (ours.contains(target.state.getBlock())) {
                        for (Block block : otherStones) {
                            helper.assertFalse(target.target.test(block.defaultBlockState(), random),
                                    feature.getRegisteredName() + " replaces " + block);
                        }
                    }
                }
            }
        }
        Set<Block> expected = new HashSet<>(ours);
        expected.addAll(List.of(Blocks.ANCIENT_DEBRIS, Blocks.GLOWSTONE)); // the ceiling's glowstone comes in ore veins too
        helper.assertValueEqual(ores, expected, "what the biome's ore features place beside its rocks");
        helper.succeed();
    }

    /**
     * The gems generate anywhere (Matěj, 2026-10-25, RLM-449), "medium to low": 2 to 8 blocks of each per chunk, far
     * fewer than iron, gold and emerald, in the rock under the floor and above it. Logs the amounts and how many of them
     * touch air.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void theGemOresLieAnywhereButRarely(GameTestHelper helper) {
        ServerLevel realm = generate(helper);
        Map<Block, int[]> gems = new LinkedHashMap<>(); // blocks, those touching air, under the floor, above it
        gems(helper).keySet().forEach(ore -> gems.put(ore, new int[4]));
        Map<Block, BlockPos> seen = new HashMap<>(); // one near the floor, for a player to go and look at
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (ChunkAccess chunk : chunks(realm)) {
            for (int column = 0; column < 256; column++) {
                int x = chunk.getPos().getMinBlockX() + column / 16;
                int z = chunk.getPos().getMinBlockZ() + column % 16;
                for (int y = 1; y < 127; y++) {
                    int[] count = gems.get(chunk.getBlockState(pos.set(x, y, z)).getBlock());
                    if (count != null) {
                        count[0]++;
                        if (touchesAir(realm, pos)) {
                            count[1]++;
                            if (y >= RealmGameTests.LOWEST_FLOOR && y <= RealmGameTests.OPEN_Y) {
                                seen.putIfAbsent(chunk.getBlockState(pos).getBlock(), pos.immutable());
                            }
                        }
                        count[2] += y < UNDER_THE_FLOOR_Y ? 1 : 0;
                        count[3] += y > ABOVE_THE_FLOOR_Y ? 1 : 0;
                    }
                }
            }
        }
        gems.forEach((ore, count) -> {
            double perChunk = count[0] / (double) CHUNKS;
            String measured = String.format(Locale.ROOT, "%s: %.2f per chunk over %d chunks, %.2f touching air, %.2f below "
                            + "y %d, %.2f above y %d, one in sight at %s", ore, perChunk, CHUNKS, count[1] / (double) CHUNKS,
                    count[2] / (double) CHUNKS, UNDER_THE_FLOOR_Y, count[3] / (double) CHUNKS, ABOVE_THE_FLOOR_Y,
                    seen.get(ore));
            LOGGER.info("Undervault's {}", measured);
            helper.assertTrue(perChunk >= 2 && perChunk <= 8, "2 to 8 blocks per chunk: " + measured);
            helper.assertTrue(count[1] > 0, "some where a player sees them: " + measured);
            helper.assertTrue(count[2] > 0 && count[3] > 0, "under the floor and above it: " + measured);
        });
        helper.succeed();
    }

    /**
     * A gem's vein alone in vaultstone is 1 to 3 touching blocks, and every length comes up. In another stone nothing
     * generates, and a single block of vaultstone in it becomes a vein of one.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void aGemVeinIsAtMostThreeTouchingBlocks(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos start = helper.absolutePos(new BlockPos(4, 4, 4));
        gems(helper).forEach((ore, vein) -> {
            Set<Integer> lengths = new HashSet<>();
            for (int seed = 0; seed < VEINS; seed++) {
                fill(level, start, GeneratedBlocks.VAULTSTONE.get());
                helper.assertTrue(place(level, vein, seed, start), ore + " with the seed " + seed + " places a vein");
                List<BlockPos> blocks = around(start).filter(pos -> level.getBlockState(pos).is(ore)).toList();
                helper.assertTrue(blocks.contains(start) && blocks.size() <= GEM_VEIN,
                        ore + " with the seed " + seed + ": at most " + GEM_VEIN + " blocks, not " + blocks);
                for (BlockPos block : blocks) {
                    helper.assertTrue(blocks.size() == 1 || blocks.stream().anyMatch(other -> other.distManhattan(block) == 1),
                            ore + " with the seed " + seed + ": touching blocks, not " + blocks);
                }
                lengths.add(blocks.size());
            }
            helper.assertValueEqual(lengths, Set.of(1, 2, GEM_VEIN), ore + ": the lengths of its veins");

            fill(level, start, GeneratedBlocks.SILTSTONE.get());
            helper.assertFalse(place(level, vein, 0, start), ore + " places nothing in siltstone");
            helper.assertTrue(around(start).noneMatch(pos -> level.getBlockState(pos).is(ore)), ore + " in siltstone");
            for (int seed = 0; seed < 10; seed++) {
                level.setBlock(start, GeneratedBlocks.VAULTSTONE.get().defaultBlockState(), Block.UPDATE_CLIENTS);
                helper.assertTrue(place(level, vein, seed, start), ore + " replaces the one block of vaultstone");
                helper.assertValueEqual(around(start).filter(pos -> level.getBlockState(pos).is(ore)).count(), 1L,
                        ore + " in one block of vaultstone");
            }
        });
        helper.succeed();
    }

    /** No other biome generates a gem ore: Overworld has none, whatever else a mod adds to it. */
    @QaGameTest
    public static void gemOresGenerateInUndervaultAlone(GameTestHelper helper) {
        Set<Block> gems = gems(helper).keySet();
        helper.getLevel().registryAccess().lookupOrThrow(Registries.BIOME).listElements()
                .filter(biome -> !biome.key().identifier().equals(Realmforge.id("undervault")))
                .forEach(biome -> {
                    for (HolderSet<PlacedFeature> step : biome.value().getGenerationSettings().features()) {
                        for (Holder<PlacedFeature> feature : step) {
                            boolean placesGems = feature.value().feature().value().config() instanceof OreConfiguration config
                                    && config.targetStates.stream().anyMatch(t -> gems.contains(t.state.getBlock()));
                            helper.assertFalse(placesGems, feature.getRegisteredName() + " in " + biome.key().identifier());
                        }
                    }
                });
        helper.succeed();
    }

    /** Gravel that worldgen leaves hanging over a cave stays there in a ticking chunk until something disturbs it. */
    @QaGameTest(timeoutTicks = 400)
    public static void hangingGravelStaysUntilDisturbed(GameTestHelper helper) {
        ServerLevel realm = generate(helper);
        List<BlockPos> hanging = new ArrayList<>();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (ChunkAccess chunk : chunks(realm)) {
            for (int column = 0; column < 256 && hanging.isEmpty(); column++) {
                int x = chunk.getPos().getMinBlockX() + column / 16;
                int z = chunk.getPos().getMinBlockZ() + column % 16;
                for (int y = BLOBS_FROM_Y; y <= RealmGameTests.HIGHEST_FLOOR; y++) {
                    if (chunk.getBlockState(pos.set(x, y, z)).is(Blocks.GRAVEL)
                            && chunk.getBlockState(pos.move(Direction.DOWN)).isAir()) {
                        hanging.add(new BlockPos(x, y, z));
                    }
                }
            }
        }
        helper.assertFalse(hanging.isEmpty(), "gravel hangs over a cave somewhere in the sample");
        BlockPos gravel = hanging.getFirst();
        ChunkPos at = ChunkPos.containing(gravel);
        realm.setChunkForced(at.x(), at.z(), true);
        helper.runAfterDelay(60, () -> {
            boolean ticks = realm.shouldTickBlocksAt(gravel);
            boolean stayed = realm.getBlockState(gravel).is(Blocks.GRAVEL);
            realm.setChunkForced(at.x(), at.z(), false);
            helper.assertTrue(ticks, "the chunk at " + gravel + " ticks");
            helper.assertTrue(stayed, "the gravel at " + gravel + " still hangs");
            helper.succeed();
        });
    }

    /** The gem ores, each with the feature that generates its veins. */
    private static Map<Block, ConfiguredFeature<?, ?>> gems(GameTestHelper helper) {
        Registry<ConfiguredFeature<?, ?>> features =
                helper.getLevel().registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE);
        Map<Block, ConfiguredFeature<?, ?>> gems = new LinkedHashMap<>();
        gems.put(GeneratedBlocks.VAULTSTONE_RUBY_ORE.get(),
                features.getValueOrThrow(key("ore_ruby_undervault")));
        gems.put(GeneratedBlocks.VAULTSTONE_SAPPHIRE_ORE.get(),
                features.getValueOrThrow(key("ore_sapphire_undervault")));
        gems.put(GeneratedBlocks.VAULTSTONE_TOPAZ_ORE.get(),
                features.getValueOrThrow(key("ore_topaz_undervault")));
        return gems;
    }

    private static ResourceKey<ConfiguredFeature<?, ?>> key(String feature) {
        return ResourceKey.create(Registries.CONFIGURED_FEATURE, Realmforge.id(feature));
    }

    private static boolean place(ServerLevel level, ConfiguredFeature<?, ?> vein, int seed, BlockPos start) {
        return vein.place(level, level.getChunkSource().getGenerator(), RandomSource.create(seed), start);
    }

    /** The blocks a vein of three that starts here can reach, and one more block on every side. */
    private static Stream<BlockPos> around(BlockPos start) {
        return BlockPos.betweenClosedStream(start.offset(-3, -3, -3), start.offset(3, 3, 3)).map(BlockPos::immutable);
    }

    private static void fill(ServerLevel level, BlockPos start, Block block) {
        around(start).forEach(pos -> level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_CLIENTS));
    }

    /** The realm with the whole sample generated, so every chunk has its neighbours' blobs too. */
    private static ServerLevel generate(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        for (int x = FROM_X - 1; x <= FROM_X + SIZE; x++) {
            for (int z = FROM_Z - 1; z <= FROM_Z + SIZE; z++) {
                realm.getChunk(x, z);
            }
        }
        return realm;
    }

    private static List<ChunkAccess> chunks(ServerLevel realm) {
        List<ChunkAccess> chunks = new ArrayList<>();
        for (int x = FROM_X; x < FROM_X + SIZE; x++) {
            for (int z = FROM_Z; z < FROM_Z + SIZE; z++) {
                chunks.add(realm.getChunk(x, z));
            }
        }
        return chunks;
    }

    private static double share(Map<Block, Integer> counts, Block block) {
        return counts.getOrDefault(block, 0) / (double) counts.values().stream().mapToInt(Integer::intValue).sum();
    }

    private static boolean touchesAir(ServerLevel realm, BlockPos pos) {
        for (Direction direction : Direction.values()) {
            if (realm.getBlockState(pos.relative(direction)).isAir()) {
                return true;
            }
        }
        return false;
    }
}
