package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.net.RealmRefusedPayload;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DispenserBlock;
import net.minecraft.world.level.block.NetherPortalBlock;
import net.minecraft.world.level.block.entity.DispenserBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.portal.PortalShape;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Vanilla's Nether portals are dead (RLM-773, architecture 15.1): fire in an obsidian frame lights nothing, whoever or
 * whatever lights it, and a portal that already stands in an old world starts no trip. That our realm portals still
 * open and carry is {@link RealmPortalGameTests}'.
 */
public final class NetherPortalGameTests {
    private static final List<RealmRefusedPayload> REFUSAL = List.of(
            new RealmRefusedPayload(Component.translatable(GeneratedTexts.MESSAGE_NETHER_GONE), Component.empty()));
    /** The frame's lower left inner block: the opening is 2 wide (x) and 3 tall. */
    private static final BlockPos INNER = new BlockPos(4, 2, 4);

    private NetherPortalGameTests() {
    }

    /** Flint and steel in a player's hand, the usual way: fire, no portal, and one line that says why. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void flintAndSteelLightsNoFrame(GameTestHelper helper) {
        buildFrame(helper);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-nether-flint", new Vec3(4.5, 1, 2.5));
        ServerPlayer far = QaPlayers.loginOnPlatform(helper, "qa-nether-far", new Vec3(4.5, 21, 2.5));
        try {
            QaPlayers.sentPayloads(player, RealmRefusedPayload.class);
            QaPlayers.sentPayloads(far, RealmRefusedPayload.class);
            BlockPos below = helper.absolutePos(INNER.below());
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.FLINT_AND_STEEL));
            player.gameMode.useItemOn(player, helper.getLevel(), player.getMainHandItem(), InteractionHand.MAIN_HAND,
                    new BlockHitResult(Vec3.atCenterOf(below).add(0, 0.5, 0), Direction.UP, below, false));
            helper.assertBlockPresent(Blocks.FIRE, INNER);
            assertDark(helper);
            helper.assertValueEqual(QaPlayers.sentPayloads(player, RealmRefusedPayload.class), REFUSAL,
                    "the player reads why");
            helper.assertValueEqual(QaPlayers.sentPayloads(far, RealmRefusedPayload.class), List.of(),
                    "a player who is not near reads nothing");
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
            helper.getLevel().getServer().getPlayerList().remove(far);
        }
        helper.succeed();
    }

    /** A dispenser with flint and steel, with no player near. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void aDispenserLightsNoFrame(GameTestHelper helper) {
        buildFrame(helper);
        BlockPos dispenser = INNER.north();
        helper.setBlock(dispenser,
                Blocks.DISPENSER.defaultBlockState().setValue(DispenserBlock.FACING, Direction.SOUTH));
        helper.getBlockEntity(dispenser, DispenserBlockEntity.class).setItem(0, new ItemStack(Items.FLINT_AND_STEEL));
        helper.setBlock(dispenser.north(), Blocks.REDSTONE_BLOCK);
        helper.succeedWhen(() -> {
            helper.assertBlockPresent(Blocks.FIRE, INNER);
            assertDark(helper);
        });
    }

    /** Fire that no item placed, as lightning, lava and a fire charge leave it, also in the frame's upper blocks. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void fireByItselfLightsNoFrame(GameTestHelper helper) {
        buildFrame(helper);
        for (BlockPos pos : List.of(INNER, INNER.east(), INNER.above(2))) {
            helper.setBlock(pos, Blocks.FIRE);
            assertDark(helper);
            helper.setBlock(pos, Blocks.AIR);
        }
        helper.succeed();
    }

    /** A portal from an old world: neither a player nor a mob starts a trip, and the player reads why. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void aStandingPortalLetsNothingThrough(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        buildFrame(helper);
        BlockState portal = Blocks.NETHER_PORTAL.defaultBlockState().setValue(NetherPortalBlock.AXIS, axis(helper));
        for (int x = 0; x < 2; x++) {
            for (int y = 0; y < 3; y++) {
                level.setBlock(helper.absolutePos(INNER.offset(x, y, 0)), portal, Block.UPDATE_CLIENTS);
            }
        }
        BlockPos entry = helper.absolutePos(INNER);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-nether-old", Vec3.atBottomCenterOf(INNER));
        try {
            QaPlayers.sentPayloads(player, RealmRefusedPayload.class);
            Entity cow = helper.spawn(EntityType.COW, INNER);
            for (Entity entity : List.of(player, cow)) {
                helper.assertTrue(entity.canUsePortal(false), "vanilla would let it through: " + entity);
                level.getBlockState(entry).entityInside(level, entry, entity, InsideBlockEffectApplier.NOOP, true);
                helper.assertTrue(entity.portalProcess == null, "no trip starts for " + entity);
            }
            helper.assertTrue(level.getBlockState(entry).is(Blocks.NETHER_PORTAL), "the old portal stays");
            helper.assertValueEqual(QaPlayers.sentPayloads(player, RealmRefusedPayload.class), REFUSAL,
                    "the player reads why");
        } finally {
            level.getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** A complete obsidian frame, 4 wide and 5 tall, that vanilla would light. */
    private static void buildFrame(GameTestHelper helper) {
        for (int x = -1; x <= 2; x++) {
            for (int y = -1; y <= 3; y++) {
                if (x == -1 || x == 2 || y == -1 || y == 3) {
                    helper.setBlock(INNER.offset(x, y, 0), Blocks.OBSIDIAN);
                }
            }
        }
        ServerLevel level = helper.getLevel();
        helper.assertTrue(level.dimension() == Level.OVERWORLD, "the test runs where vanilla lights portals");
        helper.assertTrue(PortalShape.findEmptyPortalShape(level, helper.absolutePos(INNER), Direction.Axis.X)
                .isPresent(), "the frame is complete");
    }

    private static void assertDark(GameTestHelper helper) {
        for (int x = 0; x < 2; x++) {
            for (int y = 0; y < 3; y++) {
                helper.assertBlockNotPresent(Blocks.NETHER_PORTAL, INNER.offset(x, y, 0));
            }
        }
    }

    /** The frame's horizontal axis in the world, whichever way the test is turned. */
    private static Direction.Axis axis(GameTestHelper helper) {
        BlockPos step = helper.absolutePos(INNER.east()).subtract(helper.absolutePos(INNER));
        return step.getX() != 0 ? Direction.Axis.X : Direction.Axis.Z;
    }
}
