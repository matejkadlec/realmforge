package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.level.gamerules.GameRules;

/**
 * The Vaultwood blocks (RLM-905, RLM-906, RLM-907) behave as their oak counterparts, twice as hard, except that nothing burns
 * them, as the Nether's wood (Matěj, 2026-12-31). {@link ContentBlockGameTests} checks every block's name, resistance,
 * tags and drop.
 */
public final class VaultwoodGameTests {
    /** Each block and its oak counterpart. */
    static final Map<String, Block> OAK = Map.ofEntries(
            Map.entry("vaultwood_log", Blocks.OAK_LOG),
            Map.entry("vaultwood", Blocks.OAK_WOOD),
            Map.entry("stripped_vaultwood_log", Blocks.STRIPPED_OAK_LOG),
            Map.entry("stripped_vaultwood", Blocks.STRIPPED_OAK_WOOD),
            Map.entry("vaultwood_planks", Blocks.OAK_PLANKS),
            Map.entry("vaultwood_slab", Blocks.OAK_SLAB),
            Map.entry("vaultwood_stairs", Blocks.OAK_STAIRS),
            Map.entry("vaultwood_fence", Blocks.OAK_FENCE),
            Map.entry("vaultwood_fence_gate", Blocks.OAK_FENCE_GATE),
            Map.entry("vaultwood_door", Blocks.OAK_DOOR),
            Map.entry("vaultwood_trapdoor", Blocks.OAK_TRAPDOOR),
            Map.entry("vaultwood_button", Blocks.OAK_BUTTON),
            Map.entry("vaultwood_pressure_plate", Blocks.OAK_PRESSURE_PLATE),
            Map.entry("vaultwood_sign", Blocks.OAK_SIGN),
            Map.entry("vaultwood_wall_sign", Blocks.OAK_WALL_SIGN),
            Map.entry("vaultwood_hanging_sign", Blocks.OAK_HANGING_SIGN),
            Map.entry("vaultwood_wall_hanging_sign", Blocks.OAK_WALL_HANGING_SIGN),
            Map.entry("vaultwood_shelf", Blocks.OAK_SHELF));
    /** What fire leaves alone in oak too, so burning oak beside it proves nothing. */
    private static final Set<String> OAK_FIRE_LEAVES = Set.of("vaultwood_door", "vaultwood_trapdoor", "vaultwood_button",
            "vaultwood_pressure_plate", "vaultwood_sign", "vaultwood_wall_sign", "vaultwood_hanging_sign",
            "vaultwood_wall_hanging_sign");
    private static final Map<String, String> STRIPPED =
            Map.of("vaultwood_log", "stripped_vaultwood_log", "vaultwood", "stripped_vaultwood");
    /** Enough fire ticks that oak beside the fire burns away for certain: 1 in 15 a tick. */
    private static final int FIRE_TICKS = 400;

    private VaultwoodGameTests() {
    }

    @QaGameTest
    public static void everyBlockIsItsOakCounterpartTwiceAsHard(GameTestHelper helper) {
        OAK.forEach((id, oak) -> {
            Block block = block(id);
            helper.assertValueEqual(block.getClass(), oak.getClass(), id + ": vanilla's class");
            helper.assertValueEqual(block.defaultDestroyTime(), 2 * oak.defaultDestroyTime(), id + " hardness");
            helper.assertValueEqual(block.getExplosionResistance(), oak.getExplosionResistance(), id + " resistance");
            BlockState state = block.defaultBlockState();
            helper.assertValueEqual(state.getSoundType(), oak.defaultBlockState().getSoundType(), id + " sound");
            helper.assertValueEqual(state.instrument(), oak.defaultBlockState().instrument(), id + " instrument");
            BlockState oakState = oak.defaultBlockState();
            helper.assertValueEqual(state.getPistonPushReaction(), oakState.getPistonPushReaction(), id + " and a piston");
            helper.assertValueEqual(state.canOcclude(), oakState.canOcclude(), id + " hides what is behind it");
            helper.assertValueEqual(state.getCollisionShape(helper.getLevel(), BlockPos.ZERO).toAabbs(),
                    oakState.getCollisionShape(helper.getLevel(), BlockPos.ZERO).toAabbs(), id + " collision");
            helper.assertValueEqual(new ItemStack(block).getMaxStackSize(), new ItemStack(oak).getMaxStackSize(),
                    id + " stack size");
            helper.assertTrue(new ItemStack(Items.IRON_AXE).getDestroySpeed(state) > 1, id + ": an axe is its tool");
        });
        helper.succeed();
    }

    @QaGameTest
    public static void anAxeStripsALogAndItKeepsLyingAsItWas(GameTestHelper helper) {
        BlockPos pos = new BlockPos(2, 1, 2);
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        STRIPPED.forEach((id, stripped) -> {
            for (Direction.Axis axis : Direction.Axis.values()) {
                helper.setBlock(pos, block(id).defaultBlockState().setValue(RotatedPillarBlock.AXIS, axis));
                player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_AXE));
                helper.useBlock(pos, player);
                helper.assertValueEqual(helper.getBlockState(pos),
                        block(stripped).defaultBlockState().setValue(RotatedPillarBlock.AXIS, axis),
                        "what an axe makes of " + id);
                helper.useBlock(pos, player);
                helper.assertTrue(helper.getBlockState(pos).is(block(stripped)), stripped + " strips no further");
            }
        });
        helper.succeed();
    }

    @QaGameTest
    public static void aLogLiesAlongTheFaceItIsPlacedOn(GameTestHelper helper) {
        // A real click on each face (GameTestHelper#placeBlock always clicks the bottom one), in the air above the floor.
        BlockPos pos = new BlockPos(2, 2, 2);
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        for (String id : List.of("vaultwood_log", "vaultwood", "stripped_vaultwood_log", "stripped_vaultwood")) {
            for (Direction face : Direction.values()) {
                BlockPos placed = pos.relative(face);
                // NeoForge places what the player holds.
                player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item(id)));
                helper.placeAt(player, player.getMainHandItem(), pos, face);
                helper.assertBlockPresent(block(id), placed);
                helper.assertValueEqual(helper.getBlockState(placed).getValue(RotatedPillarBlock.AXIS), face.getAxis(),
                        "axis of " + id + " placed on the " + face + " face");
                helper.setBlock(placed, Blocks.AIR);
            }
        }
        helper.succeed();
    }

    @QaGameTest
    public static void aDoubleSlabDropsTwo(GameTestHelper helper) {
        BlockState slab = block("vaultwood_slab").defaultBlockState();
        for (SlabType type : SlabType.values()) {
            int dropped = Block.getDrops(slab.setValue(SlabBlock.TYPE, type), helper.getLevel(),
                    helper.absolutePos(BlockPos.ZERO), null, null, ItemStack.EMPTY)
                    .stream().filter(stack -> stack.is(item("vaultwood_slab"))).mapToInt(ItemStack::getCount).sum();
            helper.assertValueEqual(dropped, type == SlabType.DOUBLE ? 2 : 1, "slabs a " + type + " slab drops");
        }
        helper.succeed();
    }

    @QaGameTest
    public static void theFenceJoinsWoodenFencesAndTheGateOpens(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos pos = new BlockPos(2, 1, 2);
        BlockState gateAcross = block("vaultwood_fence_gate").defaultBlockState()
                .setValue(FenceGateBlock.FACING, Direction.NORTH);
        Map<BlockState, Boolean> neighbours = Map.of(
                Blocks.OAK_FENCE.defaultBlockState(), true,
                block("vaultwood_fence").defaultBlockState(), true,
                gateAcross, true,
                Blocks.NETHER_BRICK_FENCE.defaultBlockState(), false);
        neighbours.forEach((neighbour, joins) -> {
            BlockState fence = block("vaultwood_fence").defaultBlockState().updateShape(level, level,
                    helper.absolutePos(pos), Direction.EAST, helper.absolutePos(pos.east()), neighbour, level.getRandom());
            helper.assertValueEqual(fence.getValue(FenceBlock.EAST), joins, "the fence joins " + neighbour);
        });
        helper.assertTrue(gateAcross.is(BlockTags.FENCE_GATES), "the gate is in minecraft:fence_gates");

        helper.setBlock(pos, gateAcross);
        helper.useBlock(pos, helper.makeMockPlayer(GameType.SURVIVAL));
        helper.assertTrue(helper.getBlockState(pos).getValue(FenceGateBlock.OPEN), "a hand opens the gate");
        helper.succeed();
    }

    @QaGameTest
    public static void everyRecipeOfOakWorks(GameTestHelper helper) {
        Item planks = item("vaultwood_planks");
        Item stick = Items.STICK;
        for (String log : List.of("vaultwood_log", "vaultwood", "stripped_vaultwood_log", "stripped_vaultwood")) {
            assertCrafted(helper, 1, planks, 4, item(log));
        }
        Item log = item("vaultwood_log");
        assertCrafted(helper, 2, item("vaultwood"), 3, log, log, log, log);
        Item stripped = item("stripped_vaultwood_log");
        assertCrafted(helper, 2, item("stripped_vaultwood"), 3, stripped, stripped, stripped, stripped);
        assertCrafted(helper, 3, item("vaultwood_slab"), 6, planks, planks, planks);
        assertCrafted(helper, 3, item("vaultwood_stairs"), 4,
                planks, null, null, planks, planks, null, planks, planks, planks);
        assertCrafted(helper, 3, item("vaultwood_fence"), 3, planks, stick, planks, planks, stick, planks);
        assertCrafted(helper, 3, item("vaultwood_fence_gate"), 1, stick, planks, stick, stick, planks, stick);

        // Vanilla's own recipes for any planks.
        assertCrafted(helper, 1, stick, 4, planks, planks);
        assertCrafted(helper, 2, Items.CRAFTING_TABLE, 1, planks, planks, planks, planks);
        assertCrafted(helper, 3, Items.CHEST, 1, planks, planks, planks, planks, null, planks, planks, planks, planks);
        helper.succeed();
    }

    @QaGameTest
    public static void noVaultwoodIsFuel(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        OAK.forEach((id, oak) -> {
            ItemStack stack = new ItemStack(block(id));
            helper.assertValueEqual(stack.getBurnTime(RecipeType.SMELTING, level.fuelValues()), 0, id + " burn time");
            helper.assertFalse(stack.is(ItemTags.LOGS_THAT_BURN), id + " makes no charcoal");
            helper.assertTrue(new ItemStack(oak).getBurnTime(RecipeType.SMELTING, level.fuelValues()) > 0,
                    oak + " is fuel, so the check means something");
        });
        for (String id : List.of("vaultwood_leaves", "vaulttree_sapling")) {
            helper.assertValueEqual(new ItemStack(block(id)).getBurnTime(RecipeType.SMELTING, level.fuelValues()), 0,
                    id + " burn time");
        }
        helper.assertTrue(new ItemStack(Blocks.OAK_SAPLING).getBurnTime(RecipeType.SMELTING, level.fuelValues()) > 0,
                "an oak sapling is fuel");
        helper.succeed();
    }

    /** A fire that never goes out, with Vaultwood on four sides and above it, leaves all of it; oak burns. */
    @QaGameTest
    public static void fireAndLavaLeaveVaultwoodAlone(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        OAK.forEach((id, oak) -> {
            BlockState state = block(id).defaultBlockState();
            helper.assertFalse(state.ignitedByLava(level, BlockPos.ZERO, Direction.UP), "lava lights no " + id);
        });
        helper.assertFalse(block("vaultwood_leaves").defaultBlockState().ignitedByLava(level, BlockPos.ZERO, Direction.UP),
                "lava lights no Vaultwood Leaves");
        GameRules rules = level.getGameRules();
        int radius = rules.get(GameRules.FIRE_SPREAD_RADIUS_AROUND_PLAYER);
        // Without a player near, fire does nothing unless the rule lets it burn everywhere.
        rules.set(GameRules.FIRE_SPREAD_RADIUS_AROUND_PLAYER, -1, level.getServer());
        try {
            OAK.forEach((id, oak) -> {
                if (OAK_FIRE_LEAVES.contains(id)) {
                    return;
                }
                helper.assertTrue(survivesFire(helper, block(id)), "fire leaves " + id + " alone");
                helper.assertFalse(survivesFire(helper, oak), "the same fire burns " + oak);
            });
            helper.assertTrue(survivesFire(helper, block("vaultwood_leaves")), "fire leaves Vaultwood Leaves alone");
            helper.assertFalse(survivesFire(helper, Blocks.OAK_LEAVES), "the same fire burns oak leaves");
        } finally {
            rules.set(GameRules.FIRE_SPREAD_RADIUS_AROUND_PLAYER, radius, level.getServer());
        }
        helper.succeed();
    }

    private static boolean survivesFire(GameTestHelper helper, Block block) {
        ServerLevel level = helper.getLevel();
        BlockPos fire = helper.absolutePos(new BlockPos(2, 2, 2));
        List<BlockPos> around = new ArrayList<>(Direction.Plane.HORIZONTAL.stream().map(fire::relative).toList());
        around.add(fire.above());
        level.setBlock(fire.below(), Blocks.NETHERRACK.defaultBlockState(), Block.UPDATE_CLIENTS);
        around.forEach(pos -> level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_CLIENTS));
        level.setBlock(fire, Blocks.FIRE.defaultBlockState(), Block.UPDATE_CLIENTS);
        for (int tick = 0; tick < FIRE_TICKS; tick++) {
            level.getBlockState(fire).tick(level, fire, level.getRandom());
        }
        boolean burning = level.getBlockState(fire).is(Blocks.FIRE);
        boolean survived = around.stream().allMatch(pos -> level.getBlockState(pos).is(block));
        // Everywhere the fire can have spread to.
        BlockPos.betweenClosed(fire.offset(-1, -1, -1), fire.offset(1, 4, 1))
                .forEach(pos -> level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS));
        helper.assertTrue(burning, "the fire beside " + block + " burns on");
        return survived;
    }

    static void assertCrafted(GameTestHelper helper, int width, Item made, int count, Item... grid) {
        BrickFamilyGameTests.assertMade(helper, BrickFamilyGameTests.crafted(helper, width, grid), made, count);
    }

    static Item item(String id) {
        return BuiltInRegistries.ITEM.getOptional(Realmforge.id(id)).orElseThrow();
    }

    static Block block(String id) {
        return BuiltInRegistries.BLOCK.getOptional(Realmforge.id(id)).orElseThrow();
    }
}
