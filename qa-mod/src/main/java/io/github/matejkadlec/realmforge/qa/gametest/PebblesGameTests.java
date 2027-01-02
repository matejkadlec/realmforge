package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import io.github.matejkadlec.realmforge.world.PebblesBlock;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.AABB;
import org.slf4j.Logger;

/**
 * The pebbles on Undervault's floor (RLM-900; Matěj, 2026-10-19: "add some kind of stones to spawn on the floor … same
 * color as the stone it spawns on"): how the two blocks behave, and where generated chunks have them.
 */
public final class PebblesGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final BlockPos FLOOR = new BlockPos(2, 1, 2);
    private static final BlockPos AT = FLOOR.above();
    /** The sample of generated chunks, where no other test builds: its first chunk along x and z, and its size. */
    private static final int FROM_X = 40;
    private static final int FROM_Z = -80;
    private static final int SIZE = 8;

    private PebblesGameTests() {
    }

    /** Each pebbles block with the stone it lies on in the realm. */
    private static Map<Block, Block> stones() {
        return Map.of(GeneratedBlocks.VAULTSTONE_PEBBLES.get(), GeneratedBlocks.VAULTSTONE.get(),
                GeneratedBlocks.MOTTLESTONE_PEBBLES.get(), GeneratedBlocks.MOTTLESTONE.get());
    }

    @QaGameTest
    public static void pebblesAreWalkedThroughAndBuiltOver(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        stones().forEach((pebbles, stone) -> {
            helper.setBlock(FLOOR, stone);
            place(helper, player, pebbles, AT);
            helper.assertBlockPresent(pebbles, AT);
            BlockState state = helper.getBlockState(AT);
            BlockPos at = helper.absolutePos(AT);
            helper.assertTrue(level.noCollision(new AABB(at)), pebbles + " stop nobody");
            helper.assertValueEqual(state.getShape(level, at).bounds(), new AABB(0, 0, 0, 1, 1 / 16.0, 1),
                    "the outline of " + pebbles);
            helper.assertValueEqual(state.getPistonPushReaction(), PushReaction.DESTROY, "a piston on " + pebbles);
            place(helper, player, GeneratedBlocks.VAULTSTONE_BRICKS.get(), AT);
            helper.assertBlockPresent(GeneratedBlocks.VAULTSTONE_BRICKS.get(), AT);
            helper.setBlock(AT, Blocks.AIR);
        });
        helper.succeed();
    }

    @QaGameTest
    public static void aBareHandBreaksPebblesAtOnceAndGetsThem(GameTestHelper helper) {
        ServerPlayer player = ApotheosisGameTests.player(helper, "qa-pebbles-hand");
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        stones().forEach((pebbles, stone) -> {
            helper.setBlock(FLOOR, stone);
            helper.setBlock(AT, pebbles);
            BlockPos at = helper.absolutePos(AT);
            helper.assertTrue(helper.getBlockState(AT).getDestroyProgress(player, helper.getLevel(), at) >= 1,
                    pebbles + " break at once by hand");
            helper.assertTrue(player.gameMode.destroyBlock(at), "the player broke " + pebbles);
            assertDropped(helper, pebbles);
        });
        ApotheosisGameTests.logout(player);
        helper.succeed();
    }

    @QaGameTest
    public static void pebblesBreakWithTheBlockUnderThem(GameTestHelper helper) {
        ServerPlayer player = ApotheosisGameTests.player(helper, "qa-pebbles-miner");
        stones().forEach((pebbles, stone) -> {
            helper.setBlock(FLOOR, stone);
            helper.setBlock(AT, pebbles);
            player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            helper.assertTrue(player.gameMode.destroyBlock(helper.absolutePos(FLOOR)), "the stone was mined");
            helper.assertBlockPresent(Blocks.AIR, AT);
            assertDropped(helper, pebbles);
        });
        ApotheosisGameTests.logout(player);
        helper.succeed();
    }

    /** They need a whole top below them: no air, no other pebbles, no fence; any full block will do. */
    @QaGameTest
    public static void pebblesLieOnlyOnAWholeTop(GameTestHelper helper) {
        Player player = helper.makeMockPlayer(GameType.SURVIVAL);
        for (Block pebbles : stones().keySet()) {
            helper.setBlock(FLOOR, Blocks.STONE);
            place(helper, player, pebbles, AT);
            helper.assertBlockPresent(pebbles, AT);
            place(helper, player, pebbles, AT.above());
            helper.assertBlockPresent(Blocks.AIR, AT.above());
            for (Block below : List.of(Blocks.AIR, Blocks.OAK_FENCE, GeneratedBlocks.VAULTSTONE_PEBBLES.get(),
                    GeneratedBlocks.MOTTLESTONE_PEBBLES.get())) {
                helper.setBlock(AT, below);
                helper.assertFalse(pebbles.defaultBlockState().canSurvive(helper.getLevel(),
                        helper.absolutePos(AT.above())), pebbles + " do not lie on " + below);
            }
            helper.setBlock(AT, Blocks.AIR);
        }
        helper.succeed();
    }

    /** An outcrop that reaches into a chunk with pebbles takes their place, without a hole where they lay. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void anOutcropCoversPebbles(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos middle = new BlockPos(8, 0, 8);
        // Nothing above the floor but pebbles, so the outcrop has its room.
        BlockPos.betweenClosed(0, 0, 0, 16, 8, 16).forEach(pos -> helper.setBlock(pos,
                pos.getY() == 0 ? GeneratedBlocks.VAULTSTONE.get()
                        : pos.getY() == 1 ? GeneratedBlocks.VAULTSTONE_PEBBLES.get() : Blocks.AIR));
        helper.assertTrue(level.registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE)
                .getValueOrThrow(ResourceKey.create(Registries.CONFIGURED_FEATURE,
                        Realmforge.id("floor_outcrop")))
                .place(level, level.getChunkSource().getGenerator(), RandomSource.create(1), helper.absolutePos(middle)),
                "an outcrop among pebbles");
        for (BlockPos pos : BlockPos.betweenClosed(middle.offset(-1, 1, -1), middle.offset(1, 2, 1))) {
            helper.assertBlockPresent(GeneratedBlocks.VAULTSTONE.get(), pos);
        }
        helper.succeed();
    }

    /**
     * Over 64 generated chunks each of the two lies on 3 % to 7 % of the open floor's blocks of its stone, and on
     * nothing else, near a chunk's border too, where a neighbour's ores and blobs change the floor later. Logs the
     * shares.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void undervaultsFloorHasPebblesOfItsStone(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        for (int x = FROM_X - 1; x <= FROM_X + SIZE; x++) {
            for (int z = FROM_Z - 1; z <= FROM_Z + SIZE; z++) {
                realm.getChunk(x, z);
            }
        }
        Map<Block, Integer> floors = new HashMap<>();
        Map<Block, Integer> lying = new HashMap<>();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int chunkX = FROM_X; chunkX < FROM_X + SIZE; chunkX++) {
            for (int chunkZ = FROM_Z; chunkZ < FROM_Z + SIZE; chunkZ++) {
                ChunkAccess chunk = realm.getChunk(chunkX, chunkZ);
                for (int column = 0; column < 256; column++) {
                    int x = chunk.getPos().getMinBlockX() + column / 16;
                    int z = chunk.getPos().getMinBlockZ() + column % 16;
                    int floor = RealmGameTests.floorBelow(
                            y -> !RealmGameTests.isOpen(chunk.getBlockState(pos.set(x, y, z))));
                    if (floor < 0) {
                        continue;
                    }
                    Block ground = chunk.getBlockState(pos.set(x, floor, z)).getBlock();
                    floors.merge(ground, 1, Integer::sum);
                    Block above = chunk.getBlockState(pos.set(x, floor + 1, z)).getBlock();
                    if (above instanceof PebblesBlock) {
                        helper.assertValueEqual(ground, stones().get(above), "the ground under " + above + " at "
                                + pos.toShortString());
                        lying.merge(above, 1, Integer::sum);
                    }
                }
            }
        }
        stones().forEach((pebbles, stone) -> {
            double share = lying.getOrDefault(pebbles, 0) / (double) floors.getOrDefault(stone, 1);
            String measured = String.format(Locale.ROOT, "%s on %.1f %% of %d blocks of %s", pebbles, 100 * share,
                    floors.getOrDefault(stone, 0), stone);
            LOGGER.info("Undervault's floor over {} chunks: {}", SIZE * SIZE, measured);
            helper.assertTrue(share >= 0.03 && share <= 0.07, "3 % to 7 % of the floor: " + measured);
        });
        helper.succeed();
    }

    private static void place(GameTestHelper helper, Player player, Block block, BlockPos pos) {
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(block));
        helper.placeAt(player, player.getMainHandItem(), pos.below(), Direction.UP);
    }

    private static void assertDropped(GameTestHelper helper, Block pebbles) {
        List<ItemEntity> items = helper.getLevel().getEntitiesOfClass(ItemEntity.class,
                new AABB(helper.absolutePos(AT)).inflate(2));
        helper.assertValueEqual(items.stream().filter(item -> item.getItem().is(pebbles.asItem()))
                .mapToInt(item -> item.getItem().getCount()).sum(), 1, "dropped " + pebbles);
        items.forEach(ItemEntity::discard);
    }
}
