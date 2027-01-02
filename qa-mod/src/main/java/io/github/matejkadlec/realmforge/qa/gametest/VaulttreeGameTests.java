package io.github.matejkadlec.realmforge.qa.gametest;

import static io.github.matejkadlec.realmforge.qa.gametest.VaultwoodGameTests.block;
import static io.github.matejkadlec.realmforge.qa.gametest.VaultwoodGameTests.item;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BonemealableBlock;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The Vaulttree of Undervault's groves (RLM-909): its sapling grows in the dark, by itself and with bone meal, into a
 * straight trunk of 5 to 7 logs with oak's crown, and its leaves decay, drop and shear as vanilla's.
 */
public final class VaulttreeGameTests {
    private static final long SEED = 909;
    /** Long enough for the light engine, and for leaves to learn how far their log is. */
    private static final int SETTLE_TICKS = 20;
    /** The soil in the middle of the dark room, and the sapling's place on it. */
    private static final BlockPos SOIL = new BlockPos(4, 1, 4);
    private static final BlockPos SAPLING = SOIL.above();
    /** The dark room's ceiling: a tree of 7 logs and the leaf on top end 3 blocks under it. */
    private static final int CEILING = 13;
    private static final int SHORTEST = 5;
    private static final int TALLEST = 7;
    /** How far the crown reaches from the trunk. */
    private static final int CROWN = 2;
    /** Enough trees that each of the three heights comes up. */
    private static final int TREES = 30;
    /** Enough broken leaves that a sapling (5 %) and sticks (2 %) fall for certain. */
    private static final int BROKEN_LEAVES = 2000;

    private VaulttreeGameTests() {
    }

    @QaGameTest(template = QaGameTests.PLATFORM_9X9_TALL)
    public static void boneMealGrowsAVaulttreeInTheDark(GameTestHelper helper) {
        darkRoom(helper);
        helper.runAfterDelay(SETTLE_TICKS, () -> {
            assertDark(helper);
            Player player = helper.makeMockPlayer(GameType.SURVIVAL);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BONE_MEAL, 50));
            plant(helper);
            while (isSapling(helper) && !player.getMainHandItem().isEmpty()) {
                helper.useBlock(SAPLING, player);
            }
            assertTree(helper);

            // Every height comes up, and the plants of the grove beside the sapling are in no tree's way.
            ServerLevel level = helper.getLevel();
            BlockPos sapling = helper.absolutePos(SAPLING);
            RandomSource random = RandomSource.create(SEED);
            Set<Integer> heights = new HashSet<>();
            for (int tree = 0; tree < TREES; tree++) {
                plant(helper);
                DoublePlantBlock.placeAt(level, block("tall_stone_grass").defaultBlockState(), sapling.east(),
                        Block.UPDATE_ALL);
                helper.setBlock(SAPLING.west(), block("stone_bush"));
                for (int step = 0; step < 2; step++) {
                    BlockState state = level.getBlockState(sapling);
                    ((BonemealableBlock) state.getBlock()).performBonemeal(level, random, sapling, state);
                }
                heights.add(assertTree(helper));
            }
            helper.assertValueEqual(heights, Set.of(5, 6, 7), "how many logs the trunks have");
            helper.succeed();
        });
    }

    @QaGameTest(template = QaGameTests.PLATFORM_9X9_TALL)
    public static void aSaplingLeftAloneGrowsInTheDark(GameTestHelper helper) {
        darkRoom(helper);
        helper.runAfterDelay(SETTLE_TICKS, () -> {
            assertDark(helper);
            ServerLevel level = helper.getLevel();
            BlockPos sapling = helper.absolutePos(SAPLING);
            // Vanilla's sapling waits for light, so the room is as dark as Undervault's floor.
            helper.setBlock(SOIL, Blocks.DIRT);
            helper.setBlock(SAPLING, Blocks.OAK_SAPLING);
            RandomSource random = RandomSource.create(SEED);
            for (int tick = 0; tick < 200; tick++) {
                level.getBlockState(sapling).randomTick(level, sapling, random);
            }
            helper.assertBlockPresent(Blocks.OAK_SAPLING, SAPLING);

            plant(helper);
            int ticks = 0;
            while (isSapling(helper) && ticks < 200) {
                level.getBlockState(sapling).randomTick(level, sapling, random);
                ticks++;
            }
            assertTree(helper);
            helper.assertTrue(ticks >= 2, "the sapling took its time: " + ticks + " random ticks");
            helper.succeed();
        });
    }

    /** As oak's trunk turns grass into dirt, this one turns Vaultgrass into Vaultdirt, and no other block. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9_TALL)
    public static void onlyVaultgrassBecomesVaultdirtUnderATrunk(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        var tree = level.registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE)
                .getOrThrow(ResourceKey.create(Registries.CONFIGURED_FEATURE, Realmforge.id("vaulttree"))).value();
        RandomSource random = RandomSource.create(SEED);
        for (Block ground : List.of(Blocks.STONE, Blocks.DIRT, Blocks.GRASS_BLOCK, block("vaultstone"),
                block("vaultdirt"), block("vaultgrass_block"))) {
            clear(helper);
            helper.setBlock(SOIL, ground);
            helper.assertTrue(tree.place(level, level.getChunkSource().getGenerator(), random,
                    helper.absolutePos(SAPLING)), "a tree grew on " + ground);
            helper.assertBlockPresent(ground == block("vaultgrass_block") ? block("vaultdirt") : ground, SOIL);
        }
        clear(helper);
        helper.succeed();
    }

    /** The placed feature the groves use (RLM-914) plants a tree only where its sapling stands. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9_TALL)
    public static void theCheckedTreeNeedsTheGrovesSoil(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        var tree = level.registryAccess().lookupOrThrow(Registries.PLACED_FEATURE)
                .getOrThrow(ResourceKey.create(Registries.PLACED_FEATURE, Realmforge.id("vaulttree_checked"))).value();
        RandomSource random = RandomSource.create(SEED);
        for (Block ground : List.of(Blocks.STONE, Blocks.DIRT, Blocks.GRASS_BLOCK, block("vaultstone"),
                block("vaultdirt"), block("vaultgrass_block"))) {
            clear(helper);
            helper.setBlock(SOIL, ground);
            boolean soil = ground == block("vaultdirt") || ground == block("vaultgrass_block");
            helper.assertValueEqual(tree.place(level, level.getChunkSource().getGenerator(), random,
                    helper.absolutePos(SAPLING)), soil, "a tree on " + ground);
            helper.assertValueEqual(helper.getBlockState(SAPLING).is(block("vaultwood_log")), soil, "a trunk on " + ground);
        }
        clear(helper);
        helper.succeed();
    }

    @QaGameTest
    public static void leavesDecayOnlyOutOfReachOfALog(GameTestHelper helper) {
        BlockPos alone = new BlockPos(0, 1, 0);
        BlockPos placed = new BlockPos(0, 1, 2);
        BlockPos log = new BlockPos(0, 1, 4);
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        helper.setBlock(alone, block("vaultwood_leaves"));
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(block("vaultwood_leaves")));
        helper.placeAt(player, player.getMainHandItem(), placed.below(), Direction.UP);
        helper.setBlock(log, block("vaultwood_log"));
        for (int distance = 1; distance <= 4; distance++) {
            helper.setBlock(log.east(distance), block("vaultwood_leaves"));
        }
        helper.runAfterDelay(SETTLE_TICKS, () -> {
            for (int distance = 1; distance <= 4; distance++) {
                BlockPos leaf = log.east(distance);
                helper.assertBlockPresent(block("vaultwood_leaves"), leaf);
                helper.assertValueEqual(helper.getBlockState(leaf).getValue(LeavesBlock.DISTANCE), distance,
                        "how far the log is");
                helper.randomTick(leaf);
                helper.assertBlockPresent(block("vaultwood_leaves"), leaf);
            }
            helper.assertBlockPresent(block("vaultwood_leaves"), placed);
            helper.assertTrue(helper.getBlockState(placed).getValue(LeavesBlock.PERSISTENT), "a player's leaves stay");
            helper.randomTick(placed);
            helper.assertBlockPresent(block("vaultwood_leaves"), placed);
            // The world's own random ticks may have taken them already.
            if (!helper.getBlockState(alone).isAir()) {
                helper.randomTick(alone);
            }
            helper.assertBlockPresent(Blocks.AIR, alone);
            helper.succeed();
        });
    }

    @QaGameTest
    public static void shearsAndSilkTouchGetTheLeavesAndAHandNowAndThenASapling(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockState leaves = block("vaultwood_leaves").defaultBlockState();
        ItemStack silkTouch = new ItemStack(Items.IRON_HOE);
        silkTouch.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT)
                .getOrThrow(Enchantments.SILK_TOUCH), 1);
        for (ItemStack tool : List.of(new ItemStack(Items.SHEARS), silkTouch)) {
            for (int i = 0; i < 100; i++) {
                List<ItemStack> drops = drops(helper, leaves, tool);
                helper.assertTrue(drops.size() == 1 && drops.getFirst().is(item("vaultwood_leaves"))
                        && drops.getFirst().getCount() == 1, tool + " gets the leaves alone, not " + drops);
            }
        }
        int saplings = 0;
        int withSticks = 0;
        for (int i = 0; i < BROKEN_LEAVES; i++) {
            for (ItemStack drop : drops(helper, leaves, ItemStack.EMPTY)) {
                Item dropped = drop.getItem();
                if (dropped == item("vaulttree_sapling")) {
                    helper.assertValueEqual(drop.getCount(), 1, "saplings at once");
                    saplings++;
                } else {
                    helper.assertTrue(dropped == Items.STICK && drop.getCount() <= 2, "leaves dropped " + drop);
                    withSticks++;
                }
            }
        }
        // 5 % and 2 %, each more than five standard deviations from these limits.
        helper.assertTrue(saplings > 50 && saplings < 150, saplings + " saplings from " + BROKEN_LEAVES + " leaves");
        helper.assertTrue(withSticks > 5 && withSticks < 75, "sticks " + withSticks + " times");
        helper.assertTrue(new ItemStack(Items.SHEARS).getDestroySpeed(leaves)
                == new ItemStack(Items.SHEARS).getDestroySpeed(Blocks.OAK_LEAVES.defaultBlockState()),
                "shears cut them as fast as oak's");
        helper.succeed();
    }

    private static List<ItemStack> drops(GameTestHelper helper, BlockState state, ItemStack tool) {
        return Block.getDrops(state, helper.getLevel(), helper.absolutePos(new BlockPos(2, 1, 2)), null, null, tool);
    }

    /** A closed room of stone over the whole template, with a field of Vaultgrass for its floor. */
    private static void darkRoom(GameTestHelper helper) {
        BlockPos.betweenClosedStream(0, 1, 0, 8, CEILING, 8).forEach(pos -> {
            boolean inside = pos.getX() % 8 != 0 && pos.getZ() % 8 != 0 && pos.getY() < CEILING;
            if (!inside) {
                helper.setBlock(pos, Blocks.STONE);
            }
        });
        clear(helper);
    }

    private static void assertDark(GameTestHelper helper) {
        helper.assertValueEqual(helper.getLevel().getMaxLocalRawBrightness(helper.absolutePos(SAPLING.above())), 0,
                "light above the sapling");
    }

    /** Air over a fresh field of Vaultgrass. */
    private static void clear(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos.betweenClosedStream(1, 1, 1, 7, CEILING - 1, 7).forEach(pos -> level.setBlock(helper.absolutePos(pos),
                pos.getY() == 1 ? block("vaultgrass_block").defaultBlockState() : Blocks.AIR.defaultBlockState(),
                Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE));
    }

    private static void plant(GameTestHelper helper) {
        clear(helper);
        helper.setBlock(SAPLING, block("vaulttree_sapling"));
    }

    private static boolean isSapling(GameTestHelper helper) {
        return helper.getBlockState(SAPLING).is(block("vaulttree_sapling"));
    }

    /** A whole Vaulttree stands where the sapling was, and nothing else of wood; returns how many logs its trunk has. */
    private static int assertTree(GameTestHelper helper) {
        int height = 0;
        while (helper.getBlockState(SAPLING.above(height)).is(block("vaultwood_log"))) {
            helper.assertValueEqual(helper.getBlockState(SAPLING.above(height)).getValue(RotatedPillarBlock.AXIS),
                    Direction.Axis.Y, "the trunk stands");
            height++;
        }
        helper.assertTrue(height >= SHORTEST && height <= TALLEST, "a trunk of " + height + " logs");
        helper.assertBlockPresent(block("vaultdirt"), SOIL);
        int top = SAPLING.getY() + height - 1;
        int leaves = 0;
        for (BlockPos pos : BlockPos.betweenClosed(1, 1, 1, 7, CEILING - 1, 7)) {
            BlockState state = helper.getBlockState(pos);
            int away = Math.max(Math.abs(pos.getX() - SOIL.getX()), Math.abs(pos.getZ() - SOIL.getZ()));
            if (pos.getY() == SOIL.getY() && away > 0) {
                helper.assertTrue(state.is(block("vaultgrass_block")), "the soil beside the trunk stays");
            }
            helper.assertFalse(state.is(block("vaultwood_log")) && away > 0, "no branches");
            if (state.is(block("vaultwood_leaves"))) {
                leaves++;
                helper.assertTrue(away <= CROWN && pos.getY() >= top - 2 && pos.getY() <= top + 1, "a leaf at " + pos);
                helper.assertTrue(state.getValue(LeavesBlock.DISTANCE) < LeavesBlock.DECAY_DISTANCE
                        && !state.getValue(LeavesBlock.PERSISTENT), "a leaf within reach of the trunk");
            }
        }
        helper.assertBlockPresent(block("vaultwood_leaves"), new BlockPos(SOIL.getX(), top + 1, SOIL.getZ()));
        for (Direction side : Direction.Plane.HORIZONTAL) {
            helper.assertBlockPresent(block("vaultwood_leaves"),
                    new BlockPos(SOIL.getX(), top, SOIL.getZ()).relative(side));
        }
        helper.assertTrue(leaves > 30, "a crown of " + leaves + " leaves");
        return height;
    }
}
