package io.github.matejkadlec.realmforge.qa.gametest;

import static io.github.matejkadlec.realmforge.qa.gametest.VaultwoodGameTests.assertCrafted;
import static io.github.matejkadlec.realmforge.qa.gametest.VaultwoodGameTests.block;
import static io.github.matejkadlec.realmforge.qa.gametest.VaultwoodGameTests.item;

import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.arrow.Arrow;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ButtonBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.PressurePlateBlock;
import net.minecraft.world.level.block.ShelfBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ShelfBlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What a hand, redstone and an arrow do to the Vaultwood door, trapdoor, button and pressure plate (RLM-906), and what
 * the signs and the shelf keep (RLM-907). {@link VaultwoodGameTests} compares every Vaultwood block with its oak
 * counterpart.
 */
public final class VaultwoodPiecesGameTests {
    private static final BlockPos POS = new BlockPos(2, 1, 2);
    /** How long vanilla's wooden buttons stay pressed. */
    private static final int BUTTON_TICKS = 30;

    private VaultwoodPiecesGameTests() {
    }

    @QaGameTest
    public static void aHandAndRedstoneOpenTheDoor(GameTestHelper helper) {
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item("vaultwood_door")));
        helper.placeAt(player, player.getMainHandItem(), POS.below(), Direction.UP);
        helper.assertValueEqual(helper.getBlockState(POS.above()).getValue(DoorBlock.HALF), DoubleBlockHalf.UPPER,
                "the block above the placed door");
        assertOpensAndCloses(helper, DoorBlock.OPEN);
        helper.assertValueEqual(helper.getBlockState(POS.above()).getValue(DoorBlock.OPEN), false, "the upper half, open");
        helper.succeed();
    }

    @QaGameTest
    public static void aHandAndRedstoneOpenTheTrapdoor(GameTestHelper helper) {
        helper.setBlock(POS, block("vaultwood_trapdoor"));
        assertOpensAndCloses(helper, TrapDoorBlock.OPEN);
        helper.succeed();
    }

    private static void assertOpensAndCloses(GameTestHelper helper, BooleanProperty open) {
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        for (boolean opened : List.of(true, false)) {
            helper.useBlock(POS, player);
            helper.assertValueEqual(helper.getBlockState(POS).getValue(open), opened, "open after a hand's click");
        }
        for (boolean powered : List.of(true, false)) {
            helper.setBlock(POS.north(), powered ? Blocks.REDSTONE_BLOCK : Blocks.AIR);
            helper.assertValueEqual(helper.getBlockState(POS).getValue(open), powered, "open with redstone " + powered);
        }
    }

    @QaGameTest
    public static void aHandPressesTheButtonForAsLongAsOaks(GameTestHelper helper) {
        helper.setBlock(POS, button());
        helper.useBlock(POS, helper.makeMockPlayer(GameType.SURVIVAL));
        assertPressed(helper, ButtonBlock.POWERED, true);
        helper.runAfterDelay(BUTTON_TICKS - 1, () -> assertPressed(helper, ButtonBlock.POWERED, true));
        helper.runAfterDelay(BUTTON_TICKS + 1, () -> {
            assertPressed(helper, ButtonBlock.POWERED, false);
            helper.succeed();
        });
    }

    @QaGameTest
    public static void anArrowPressesTheButton(GameTestHelper helper) {
        helper.setBlock(POS, button());
        Arrow arrow = helper.spawn(EntityType.ARROW, Vec3.atBottomCenterOf(POS).add(0, 1, 0));
        arrow.setDeltaMovement(0, -1, 0);
        helper.succeedWhen(() -> assertPressed(helper, ButtonBlock.POWERED, true));
    }

    @QaGameTest
    public static void anItemPressesThePressurePlate(GameTestHelper helper) {
        helper.setBlock(POS, block("vaultwood_pressure_plate"));
        assertPressed(helper, PressurePlateBlock.POWERED, false);
        helper.spawnItem(Items.STICK, Vec3.atBottomCenterOf(POS).add(0, 0.1, 0));
        helper.succeedWhen(() -> assertPressed(helper, PressurePlateBlock.POWERED, true));
    }

    private static BlockState button() {
        return block("vaultwood_button").defaultBlockState().setValue(ButtonBlock.FACE, AttachFace.FLOOR);
    }

    private static void assertPressed(GameTestHelper helper, BooleanProperty powered, boolean pressed) {
        helper.assertValueEqual(helper.getBlockState(POS).getValue(powered), pressed, "pressed");
        helper.assertRedstoneSignal(POS, Direction.NORTH, signal -> signal == (pressed ? 15 : 0),
                () -> Component.literal("its signal, pressed: " + pressed));
    }

    @QaGameTest
    public static void everyPieceDropsItselfOnce(GameTestHelper helper) {
        BlockState door = block("vaultwood_door").defaultBlockState();
        assertDrops(helper, door.setValue(DoorBlock.HALF, DoubleBlockHalf.LOWER), "vaultwood_door", 1);
        assertDrops(helper, door.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER), "vaultwood_door", 0);
        for (String id : List.of("vaultwood_trapdoor", "vaultwood_button", "vaultwood_pressure_plate", "vaultwood_sign",
                "vaultwood_hanging_sign", "vaultwood_shelf")) {
            assertDrops(helper, block(id).defaultBlockState(), id, 1);
        }
        // A sign's block on a wall drops and is called what its one item is.
        Map.of("vaultwood_wall_sign", "vaultwood_sign", "vaultwood_wall_hanging_sign", "vaultwood_hanging_sign")
                .forEach((onWall, sign) -> {
                    assertDrops(helper, block(onWall).defaultBlockState(), sign, 1);
                    helper.assertValueEqual(block(onWall).getDescriptionId(), block(sign).getDescriptionId(),
                            "the name of " + onWall);
                });
        helper.succeed();
    }

    private static void assertDrops(GameTestHelper helper, BlockState state, String id, int count) {
        List<ItemStack> drops = Block.getDrops(state, helper.getLevel(), helper.absolutePos(BlockPos.ZERO), null, null,
                ItemStack.EMPTY);
        helper.assertTrue(drops.stream().allMatch(stack -> stack.is(item(id))), state + " drops only " + id);
        helper.assertValueEqual(drops.stream().mapToInt(ItemStack::getCount).sum(), count, "items " + state + " drops");
    }

    @QaGameTest
    public static void theSignStandsOrHangsOnAWallAndKeepsItsText(GameTestHelper helper) {
        helper.setBlock(POS, Blocks.STONE);
        assertPlacedSignKeepsItsText(helper, "vaultwood_sign", Direction.UP, "vaultwood_sign");
        assertPlacedSignKeepsItsText(helper, "vaultwood_sign", Direction.EAST, "vaultwood_wall_sign");
        helper.setBlock(POS, Blocks.AIR);
        helper.setBlock(POS.above(2), Blocks.STONE);
        BlockPos up = POS.above(2);
        assertPlacedSignKeepsItsText(helper, up, "vaultwood_hanging_sign", Direction.DOWN, "vaultwood_hanging_sign");
        assertPlacedSignKeepsItsText(helper, up, "vaultwood_hanging_sign", Direction.EAST, "vaultwood_wall_hanging_sign");
        helper.succeed();
    }

    private static void assertPlacedSignKeepsItsText(GameTestHelper helper, String id, Direction face, String placed) {
        assertPlacedSignKeepsItsText(helper, POS, id, face, placed);
    }

    /** Places the sign on the face of the block there, writes on it, and reads it again after a save and a load. */
    private static void assertPlacedSignKeepsItsText(GameTestHelper helper, BlockPos on, String id, Direction face,
            String placed) {
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item(id)));
        BlockPos pos = on.relative(face);
        helper.placeAt(player, player.getMainHandItem(), on, face);
        helper.assertBlockPresent(block(placed), pos);
        SignBlockEntity sign = helper.getBlockEntity(pos, SignBlockEntity.class);
        Component line = Component.literal("The Undervault");
        helper.assertTrue(sign.updateText(text -> text.setMessage(1, line), true), "one can write on " + placed);
        helper.assertValueEqual(((SignBlockEntity) reloaded(helper, sign)).getFrontText().getMessage(1, false), line,
                "the second line of " + placed + " after a reload");
        helper.setBlock(pos, Blocks.AIR);
    }

    private static BlockEntity reloaded(GameTestHelper helper, BlockEntity saved) {
        ServerLevel level = helper.getLevel();
        CompoundTag tag = saved.saveWithFullMetadata(level.registryAccess());
        BlockEntity loaded = BlockEntity.loadStatic(saved.getBlockPos(), saved.getBlockState(), tag, level.registryAccess());
        helper.assertTrue(loaded != null, saved.getBlockState() + " loads again");
        return loaded;
    }

    @QaGameTest
    public static void theShelfTakesAnItemKeepsItAndGivesItBack(GameTestHelper helper) {
        helper.setBlock(POS, block("vaultwood_shelf").defaultBlockState().setValue(ShelfBlock.FACING, Direction.NORTH));
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND));
        BlockPos pos = helper.absolutePos(POS);
        // The middle of its front, which is its second slot.
        BlockHitResult front = new BlockHitResult(Vec3.atCenterOf(pos).relative(Direction.NORTH, 0.5), Direction.NORTH,
                pos, false);
        helper.useBlock(POS, player, front);
        helper.assertTrue(player.getMainHandItem().isEmpty(), "the shelf took the diamond");
        ShelfBlockEntity shelf = helper.getBlockEntity(POS, ShelfBlockEntity.class);
        helper.assertTrue(((ShelfBlockEntity) reloaded(helper, shelf)).getItems().get(1).is(Items.DIAMOND),
                "the diamond lies in the middle after a reload");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.STICK));
        helper.useBlock(POS, player, front);
        helper.assertTrue(player.getMainHandItem().is(Items.DIAMOND), "the shelf swaps the stick for the diamond");
        helper.assertTrue(shelf.getItems().get(1).is(Items.STICK), "the stick lies in the middle");
        helper.succeed();
    }

    @QaGameTest
    public static void everyPieceIsMadeAsOaks(GameTestHelper helper) {
        Item planks = item("vaultwood_planks");
        Item log = item("stripped_vaultwood_log");
        Item chain = Items.IRON_CHAIN;
        assertCrafted(helper, 2, item("vaultwood_door"), 3, planks, planks, planks, planks, planks, planks);
        assertCrafted(helper, 3, item("vaultwood_trapdoor"), 2, planks, planks, planks, planks, planks, planks);
        assertCrafted(helper, 1, item("vaultwood_button"), 1, planks);
        assertCrafted(helper, 2, item("vaultwood_pressure_plate"), 1, planks, planks);
        assertCrafted(helper, 3, item("vaultwood_sign"), 3,
                planks, planks, planks, planks, planks, planks, null, Items.STICK, null);
        assertCrafted(helper, 3, item("vaultwood_hanging_sign"), 6, chain, null, chain, log, log, log, log, log, log);
        assertCrafted(helper, 3, item("vaultwood_shelf"), 6, log, log, log, null, null, null, log, log, log);
        helper.succeed();
    }

    @QaGameTest
    public static void everyPieceIsInTheTagOfItsKind(GameTestHelper helper) {
        Map<String, TagKey<Block>> blocks = Map.of(
                "vaultwood_door", BlockTags.WOODEN_DOORS,
                "vaultwood_trapdoor", BlockTags.WOODEN_TRAPDOORS,
                "vaultwood_button", BlockTags.WOODEN_BUTTONS,
                "vaultwood_pressure_plate", BlockTags.WOODEN_PRESSURE_PLATES,
                "vaultwood_sign", BlockTags.STANDING_SIGNS,
                "vaultwood_wall_sign", BlockTags.WALL_SIGNS,
                "vaultwood_hanging_sign", BlockTags.CEILING_HANGING_SIGNS,
                "vaultwood_wall_hanging_sign", BlockTags.WALL_HANGING_SIGNS,
                "vaultwood_shelf", BlockTags.WOODEN_SHELVES);
        blocks.forEach((id, tag) ->
                helper.assertTrue(block(id).defaultBlockState().is(tag), id + " is in " + tag.location()));
        Map<String, TagKey<Item>> items = Map.of(
                "vaultwood_door", ItemTags.WOODEN_DOORS,
                "vaultwood_trapdoor", ItemTags.WOODEN_TRAPDOORS,
                "vaultwood_button", ItemTags.WOODEN_BUTTONS,
                "vaultwood_pressure_plate", ItemTags.WOODEN_PRESSURE_PLATES,
                "vaultwood_sign", ItemTags.SIGNS,
                "vaultwood_hanging_sign", ItemTags.HANGING_SIGNS,
                "vaultwood_shelf", ItemTags.WOODEN_SHELVES);
        items.forEach((id, tag) -> {
            helper.assertTrue(new ItemStack(item(id)).is(tag), id + "'s item is in " + tag.location());
            helper.assertTrue(new ItemStack(item(id)).is(ItemTags.NON_FLAMMABLE_WOOD), id + " does not burn");
        });
        helper.succeed();
    }
}
