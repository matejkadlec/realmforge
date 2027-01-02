package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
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
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.AABB;

/**
 * The ground and the plants of Undervault's groves (RLM-908): the Vaultgrass Block and Vaultdirt are to each other what
 * vanilla's grass and dirt are, in any light and never mixed with vanilla's, and the plants stand on those two alone.
 */
public final class GroveGameTests {
    private static final List<String> PLANTS = List.of("stone_grass", "tall_stone_grass", "stone_bush");
    /** What grows out of the soil: the plants, and the sapling of the groves' trees ({@link VaulttreeGameTests}). */
    private static final List<String> GROWTH = List.of("stone_grass", "tall_stone_grass", "stone_bush",
            "vaulttree_sapling");
    private static final List<String> SOILS = List.of("vaultgrass_block", "vaultdirt");
    /** Enough random ticks, or broken bushes, that every outcome comes up; the ticks draw from a fixed seed. */
    private static final int DRAWS = 200;
    private static final long SEED = 908;
    /** Long enough for the light engine to follow the blocks a test placed. */
    private static final int LIGHT_TICKS = 20;

    private GroveGameTests() {
    }

    @QaGameTest
    public static void aHoeAndAShovelLeaveTheSoilAlone(GameTestHelper helper) {
        BlockPos pos = new BlockPos(2, 1, 2);
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        Map<Item, Block> tools = Map.of(Items.IRON_HOE, Blocks.FARMLAND, Items.IRON_SHOVEL, Blocks.DIRT_PATH);
        tools.forEach((tool, made) -> {
            // The same click works on vanilla's grass.
            useOn(helper, player, tool, pos, Blocks.GRASS_BLOCK);
            helper.assertBlockPresent(made, pos);
            for (String soil : SOILS) {
                useOn(helper, player, tool, pos, block(soil));
                helper.assertBlockPresent(block(soil), pos);
            }
        });
        helper.succeed();
    }

    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void boneMealGrowsOnlyTheTwoGrasses(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos middle = new BlockPos(4, 1, 4);
        List<BlockPos> field = BlockPos.betweenClosedStream(1, 1, 1, 7, 1, 7).map(BlockPos::immutable).toList();
        field.forEach(pos -> helper.setBlock(pos, block("vaultgrass_block")));

        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        // A single bone meal may find no place to grow at; ten never all do. Each needs air above the block it is used on.
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BONE_MEAL, 11));
        for (int i = 0; i < 10; i++) {
            helper.setBlock(middle.above(), Blocks.AIR);
            helper.useBlock(middle, player);
        }
        helper.assertValueEqual(player.getMainHandItem().getCount(), 1, "bone meal left after ten uses");
        helper.assertTrue(field.stream().anyMatch(pos -> !helper.getBlockState(pos.above()).isAir()),
                "bone meal from the hand grew something");

        BlockPos absolute = helper.absolutePos(middle);
        RandomSource random = RandomSource.create(SEED);
        for (int i = 0; i < 20; i++) {
            BlockState state = level.getBlockState(absolute);
            ((BonemealableBlock) state.getBlock()).performBonemeal(level, random, absolute, state);
        }
        Set<Block> grown = new HashSet<>();
        for (BlockPos pos : field) {
            helper.assertBlockPresent(block("vaultgrass_block"), pos);
            BlockState above = helper.getBlockState(pos.above());
            BlockState higher = helper.getBlockState(pos.above(2));
            grown.add(above.getBlock());
            if (above.is(block("tall_stone_grass"))) {
                helper.assertValueEqual(above.getValue(DoublePlantBlock.HALF), DoubleBlockHalf.LOWER, "its lower half");
                helper.assertTrue(higher.is(block("tall_stone_grass")), "a tall grass has its upper half");
            } else {
                helper.assertTrue(higher.isAir(), "nothing above " + above);
            }
        }
        grown.remove(Blocks.AIR);
        helper.assertValueEqual(grown, Set.of(block("stone_grass"), block("tall_stone_grass")), "what bone meal grew");
        helper.succeed();
    }

    /** Under a ceiling with one block of air, bone meal grows only the short grass. */
    @QaGameTest
    public static void tallGrassNeedsTwoBlocksOfAir(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos pos = new BlockPos(2, 1, 2);
        helper.setBlock(pos, block("vaultgrass_block"));
        helper.setBlock(pos.above(2), Blocks.GLASS);
        RandomSource random = RandomSource.create(SEED);
        BlockPos absolute = helper.absolutePos(pos);
        int grown = 0;
        for (int i = 0; i < DRAWS; i++) {
            BlockState state = level.getBlockState(absolute);
            ((BonemealableBlock) state.getBlock()).performBonemeal(level, random, absolute, state);
            BlockState above = helper.getBlockState(pos.above());
            helper.assertTrue(above.isAir() || above.is(block("stone_grass")), "no " + above + " under a ceiling");
            grown += above.isAir() ? 0 : 1;
            helper.setBlock(pos.above(), Blocks.AIR);
            helper.assertBlockPresent(Blocks.GLASS, pos.above(2));
        }
        // Enough grasses that one in six would have been tall many times.
        helper.assertTrue(grown > 20, "bone meal grew grass " + grown + " times");
        helper.succeed();
    }

    @QaGameTest
    public static void thePlantsStandOnlyOnTheGrovesSoil(GameTestHelper helper) {
        BlockPos soil = new BlockPos(2, 1, 2);
        BlockPos at = soil.above();
        ServerPlayer miner = ApotheosisGameTests.player(helper, "qa-grove-digger");
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        for (String plant : GROWTH) {
            for (Block ground : List.of(Blocks.STONE, Blocks.DIRT, Blocks.GRASS_BLOCK, Blocks.SAND,
                    block("vaultstone"))) {
                helper.setBlock(soil, ground);
                place(helper, player, plant, at);
                helper.assertTrue(helper.getBlockState(at).isAir(), plant + " does not stand on " + ground);
            }
            for (String ground : SOILS) {
                helper.setBlock(soil, block(ground));
                place(helper, player, plant, at);
                helper.assertBlockPresent(block(plant), at);
                helper.assertValueEqual(helper.getBlockState(at.above()).is(block(plant)),
                        plant.equals("tall_stone_grass"), plant + " is two blocks tall");
                miner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
                helper.assertTrue(miner.gameMode.destroyBlock(helper.absolutePos(soil)), "the soil was mined");
                helper.assertTrue(helper.getBlockState(at).isAir() && helper.getBlockState(at.above()).isAir(),
                        plant + " breaks with the " + ground + " under it");
            }
        }
        // And no plant of vanilla's stands on the soil.
        for (String ground : SOILS) {
            helper.setBlock(soil, block(ground));
            for (Block vanilla : List.of(Blocks.SHORT_GRASS, Blocks.DANDELION, Blocks.OAK_SAPLING, Blocks.DEAD_BUSH)) {
                helper.assertFalse(vanilla.defaultBlockState().canSurvive(helper.getLevel(), helper.absolutePos(at)),
                        vanilla + " does not stand on " + ground);
            }
        }
        ApotheosisGameTests.logout(miner);
        helper.succeed();
    }

    @QaGameTest
    public static void thePlantsAreWalkedThroughAndBuiltOver(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos soil = new BlockPos(2, 1, 2);
        BlockPos at = soil.above();
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        helper.setBlock(soil, block("vaultgrass_block"));
        for (String plant : PLANTS) {
            place(helper, player, plant, at);
            BlockState state = helper.getBlockState(at);
            helper.assertTrue(state.is(block(plant)), plant + " was placed");
            helper.assertTrue(level.noCollision(new AABB(helper.absolutePos(at)).expandTowards(0, 1, 0)),
                    plant + " stops nobody");
            player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            helper.assertTrue(state.getDestroyProgress(player, level, helper.absolutePos(at)) >= 1,
                    plant + " breaks instantly by hand");
            place(helper, player, "vaultdirt", at);
            helper.assertBlockPresent(block("vaultdirt"), at);
            helper.assertTrue(helper.getBlockState(at.above()).isAir(), "nothing is left of " + plant);
            helper.setBlock(at, Blocks.AIR);
        }
        helper.succeed();
    }

    @QaGameTest
    public static void shearsGetThePlantsAndAHandDoesNot(GameTestHelper helper) {
        ServerPlayer player = ApotheosisGameTests.player(helper, "qa-grove-shearer");
        BlockPos soil = new BlockPos(2, 1, 2);
        BlockPos at = soil.above();
        helper.setBlock(soil, block("vaultgrass_block"));
        ItemStack shears = new ItemStack(Items.SHEARS);

        helper.assertValueEqual(mine(helper, player, "stone_grass", at, at, shears), "1 realmforge:stone_grass",
                "shears on Stone Grass");
        helper.assertValueEqual(mine(helper, player, "stone_bush", at, at, shears), "1 realmforge:stone_bush",
                "shears on a Stone Bush");
        helper.assertValueEqual(mine(helper, player, "stone_grass", at, at, ItemStack.EMPTY), "", "a hand on Stone Grass");
        for (BlockPos half : List.of(at, at.above())) {
            helper.assertValueEqual(mine(helper, player, "tall_stone_grass", at, half, shears),
                    "2 realmforge:stone_grass", "shears on Tall Stone Grass at " + half);
            helper.assertTrue(helper.getBlockState(at).isAir() && helper.getBlockState(at.above()).isAir(),
                    "breaking either half breaks both");
            helper.assertValueEqual(mine(helper, player, "tall_stone_grass", at, half, ItemStack.EMPTY), "",
                    "a hand on Tall Stone Grass at " + half);
        }
        Set<String> byHand = new HashSet<>();
        for (int i = 0; i < DRAWS; i++) {
            byHand.add(mine(helper, player, "stone_bush", at, at, ItemStack.EMPTY));
        }
        helper.assertValueEqual(byHand, Set.of("", "1 minecraft:stick", "2 minecraft:stick"), "a hand on a Stone Bush");
        ApotheosisGameTests.logout(player);
        helper.succeed();
    }

    @QaGameTest
    public static void vaultgrassDropsVaultdirtAndItselfForSilkTouch(GameTestHelper helper) {
        ServerPlayer player = ApotheosisGameTests.player(helper, "qa-grove-miner");
        BlockPos pos = new BlockPos(2, 1, 2);
        ItemStack shovel = new ItemStack(Items.IRON_SHOVEL);
        ItemStack silkTouch = shovel.copy();
        silkTouch.enchant(helper.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT)
                .getOrThrow(Enchantments.SILK_TOUCH), 1);
        for (ItemStack tool : List.of(shovel, ItemStack.EMPTY)) {
            helper.assertValueEqual(mine(helper, player, "vaultgrass_block", pos, pos, tool), "1 realmforge:vaultdirt",
                    "Vaultgrass for " + tool);
        }
        helper.assertValueEqual(mine(helper, player, "vaultgrass_block", pos, pos, silkTouch),
                "1 realmforge:vaultgrass_block", "Vaultgrass for Silk Touch");
        helper.assertTrue(shovel.getDestroySpeed(block("vaultgrass_block").defaultBlockState()) > 1
                && shovel.getDestroySpeed(block("vaultdirt").defaultBlockState()) > 1, "a shovel is the soil's tool");
        ApotheosisGameTests.logout(player);
        helper.succeed();
    }

    @QaGameTest
    public static void vaultgrassSpreadsInTheDarkToVaultdirtAlone(GameTestHelper helper) {
        BlockPos grass = new BlockPos(2, 1, 2);
        // A closed room of stone, two blocks high inside.
        BlockPos.betweenClosedStream(0, 1, 0, 4, 4, 4).forEach(pos -> {
            boolean inside = pos.getX() % 4 != 0 && pos.getZ() % 4 != 0 && pos.getY() < 4;
            if (!inside) {
                helper.setBlock(pos, Blocks.STONE);
            }
        });
        BlockPos.betweenClosedStream(1, 1, 1, 3, 1, 3).forEach(pos -> helper.setBlock(pos, block("vaultdirt")));
        helper.setBlock(grass, block("vaultgrass_block"));
        helper.setBlock(grass.north(), Blocks.DIRT);
        // Covered Vaultdirt stays what it is.
        helper.setBlock(grass.south().above(), Blocks.STONE);
        helper.runAfterDelay(LIGHT_TICKS, () -> {
            ServerLevel level = helper.getLevel();
            helper.assertValueEqual(level.getMaxLocalRawBrightness(helper.absolutePos(grass.above())), 0,
                    "light above the grass");
            randomTicks(helper, grass);
            BlockPos.betweenClosedStream(1, 1, 1, 3, 1, 3).forEach(pos -> {
                Block expected = pos.equals(grass.north()) ? Blocks.DIRT
                        : block(pos.equals(grass.south()) ? "vaultdirt" : "vaultgrass_block");
                helper.assertBlockPresent(expected, pos);
            });
            helper.succeed();
        });
    }

    @QaGameTest
    public static void vaultgrassDiesUnderASolidBlock(GameTestHelper helper) {
        BlockPos pos = new BlockPos(2, 1, 2);
        Map<Block, String> covers = Map.of(Blocks.STONE, "vaultdirt", Blocks.WATER, "vaultdirt",
                Blocks.GLASS, "vaultgrass_block", block("stone_grass"), "vaultgrass_block", Blocks.AIR,
                "vaultgrass_block");
        covers.forEach((cover, left) -> {
            helper.setBlock(pos.above(), Blocks.AIR);
            helper.setBlock(pos, block("vaultgrass_block"));
            helper.setBlock(pos.above(), cover);
            helper.randomTick(pos);
            helper.assertBlockPresent(block(left), pos);
        });
        helper.setBlock(pos.above(), Blocks.AIR);
        helper.succeed();
    }

    /** In the light vanilla's grass needs, it takes the dirt beside it and leaves the Vaultdirt. */
    @QaGameTest
    public static void vanillasGrassLeavesVaultdirtAlone(GameTestHelper helper) {
        BlockPos grass = new BlockPos(2, 1, 2);
        helper.setBlock(grass, Blocks.GRASS_BLOCK);
        helper.setBlock(grass.east(), block("vaultdirt"));
        helper.setBlock(grass.west(), Blocks.DIRT);
        helper.setBlock(grass.north(), Blocks.GLOWSTONE);
        helper.setBlock(grass.north().above(), Blocks.GLOWSTONE);
        helper.runAfterDelay(LIGHT_TICKS, () -> {
            randomTicks(helper, grass);
            helper.assertBlockPresent(Blocks.GRASS_BLOCK, grass.west());
            helper.assertBlockPresent(block("vaultdirt"), grass.east());
            helper.succeed();
        });
    }

    private static void randomTicks(GameTestHelper helper, BlockPos pos) {
        ServerLevel level = helper.getLevel();
        BlockPos absolute = helper.absolutePos(pos);
        RandomSource random = RandomSource.create(SEED);
        for (int i = 0; i < DRAWS; i++) {
            level.getBlockState(absolute).randomTick(level, absolute, random);
        }
    }

    private static void useOn(GameTestHelper helper, Player player, Item tool, BlockPos pos, Block block) {
        helper.setBlock(pos, block);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(tool));
        helper.useBlock(pos, player);
    }

    /** The player places the block at {@code pos} as a click on the block under it does. */
    private static void place(GameTestHelper helper, Player player, String id, BlockPos pos) {
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(block(id)));
        helper.placeAt(player, player.getMainHandItem(), pos.below(), Direction.UP);
    }

    /** What falls when the player breaks the block {@code id}, placed at {@code pos}, at {@code target}: "2 mod:item". */
    private static String mine(GameTestHelper helper, ServerPlayer player, String id, BlockPos pos, BlockPos target,
            ItemStack tool) {
        ServerLevel level = helper.getLevel();
        BlockState state = block(id).defaultBlockState();
        if (state.hasProperty(DoublePlantBlock.HALF)) {
            DoublePlantBlock.placeAt(level, state, helper.absolutePos(pos), Block.UPDATE_ALL);
        } else {
            helper.setBlock(pos, state);
        }
        player.setItemInHand(InteractionHand.MAIN_HAND, tool.copy());
        helper.assertTrue(player.gameMode.destroyBlock(helper.absolutePos(target)), "the player broke " + id);
        List<ItemEntity> items =
                level.getEntitiesOfClass(ItemEntity.class, new AABB(helper.absolutePos(target)).inflate(2));
        String dropped = String.join(", ", items.stream().map(entity -> entity.getItem().getCount() + " "
                + BuiltInRegistries.ITEM.getKey(entity.getItem().getItem())).sorted().toList());
        items.forEach(ItemEntity::discard);
        return dropped;
    }

    private static Block block(String id) {
        return BuiltInRegistries.BLOCK.getValue(Realmforge.id(id));
    }
}
