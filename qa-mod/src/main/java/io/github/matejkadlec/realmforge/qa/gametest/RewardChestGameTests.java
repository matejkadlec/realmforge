package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.dungeon.instance.DataMarker;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.Plot;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotState;
import io.github.matejkadlec.realmforge.dungeon.instance.PortalLink;
import io.github.matejkadlec.realmforge.dungeon.instance.PortalTimer;
import io.github.matejkadlec.realmforge.dungeon.plan.DungeonPlan;
import io.github.matejkadlec.realmforge.dungeon.plan.DungeonRoom;
import io.github.matejkadlec.realmforge.dungeon.plan.PlannedRoom;
import io.github.matejkadlec.realmforge.dungeon.plan.Slot;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.TaskSample;
import java.util.List;
import java.util.Optional;
import java.util.OptionalLong;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-744 (architecture 15.5): a run that ends in a treasury is completed when a player of its party opens a container
 * there, and the chest at that room's {@code reward} marker holds the dungeon type's reward for every player. No
 * dungeon type has a reward yet, so the plan is made here, of generated treasure rooms: one where players arrive, one
 * at the end of a branch and one that ends the run.
 */
public final class RewardChestGameTests {
    private static final int TIMEOUT = 1200;
    private static final int BRANCH = 1;
    private static final int ENDING = 2;
    /** The rooms keep this many of their five chests ({@link ChestMarkerGameTests#vault}). */
    private static final int KEPT = 3;
    private static final ResourceKey<LootTable> TREASURE =
            ResourceKey.create(Registries.LOOT_TABLE, Realmforge.id("containers/treasure"));
    /** A {@code realmforge:test_item} and the treasure table's loot, as {@code rf gen} writes a reward's table. */
    private static final ResourceKey<LootTable> REWARD =
            ResourceKey.create(Registries.LOOT_TABLE, RealmforgeQa.id("test/dungeon_reward"));

    private RewardChestGameTests() {
    }

    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void openingAContainerInTheTreasuryThatEndsARunCompletesIt(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        InstanceManager manager = InstanceManager.get(server);
        helper.assertTrue(manager != null, "the GameTest world has no realmforge:instances dimension");
        ServerLevel instances = InstanceDimension.level(server);
        ServerPlayer first = StatPointsGameTests.loginWithCharacter(helper, "qa-reward-1");
        ServerPlayer second = StatPointsGameTests.loginWithCharacter(helper, "qa-reward-2");
        ServerPlayer outsider = StatPointsGameTests.loginWithCharacter(helper, "qa-reward-out");
        TaskSample sample = QuestGameTests.sample(helper, "dungeon", true);
        AdvancementHolder task = QuestGameTests.advancement(helper, sample);
        PortalLink link = new PortalLink(Identifier.parse(sample.target()),
                GlobalPos.of(helper.getLevel().dimension(), helper.absolutePos(new BlockPos(2, 1, 2))));
        Plot plot = manager.open(plan(helper).toInstanceLayout(), List.of(first.getUUID(), second.getUUID()), link,
                20L * TIMEOUT);

        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(plot.state() == PlotState.READY, "plot is " + plot.state()))
                .thenExecute(() -> {
                    List<BlockPos> branch = containers(helper, instances, plot, BRANCH);
                    List<BlockPos> ending = containers(helper, instances, plot, ENDING);
                    BlockPos reward = plot.origin().offset(
                            plot.marker(DataMarker.Kind.REWARD, ENDING).orElseThrow().pos());
                    helper.assertTrue(ending.contains(reward), "no chest at the reward marker of the last room");
                    for (BlockPos pos : branch) {
                        helper.assertValueEqual(DungeonLootContainerGameTests.lootTable(instances, pos), TREASURE,
                                "the loot table of a branch's chest");
                    }
                    for (BlockPos pos : ending) {
                        helper.assertValueEqual(DungeonLootContainerGameTests.lootTable(instances, pos),
                                pos.equals(reward) ? REWARD : TREASURE, "the loot table of a chest of the last room");
                    }
                    BlockPos other = ending.stream().filter(pos -> !pos.equals(reward)).findFirst().orElseThrow();

                    helper.assertTrue(manager.enter(first, plot) && manager.enter(second, plot), "the party entered");
                    DungeonLootContainerGameTests.open(helper, instances, first, branch.getFirst());
                    first.closeContainer();
                    helper.assertTrue(plot.state() == PlotState.ACTIVE, "a branch's treasure room completed the run");
                    DungeonLootContainerGameTests.open(helper, instances, outsider, other);
                    outsider.closeContainer();
                    helper.assertTrue(plot.state() == PlotState.ACTIVE, "a stranger completed the run");
                    server.getCommands().performPrefixedCommand(first.createCommandSourceStack()
                            .withPermission(PermissionSet.ALL_PERMISSIONS), "qa dungeon ending");
                    helper.assertTrue(plot.endingRoom().orElseThrow().isInside(first.blockPosition()),
                            "/qa dungeon ending moved to " + first.blockPosition().toShortString());
                    sneakWithAnItem(instances, first, reward);
                    helper.assertTrue(plot.state() == PlotState.ACTIVE, "a chest that did not open completed the run");
                    helper.assertFalse(manager.useContainer(first, reward.above()), "air completes no run");

                    long now = helper.getLevel().getGameTime();
                    assertRewarded(helper, instances, first, reward);
                    helper.assertTrue(plot.state() == PlotState.COMPLETED, "the run is " + plot.state());
                    helper.assertValueEqual(plot.closesAt(), OptionalLong.of(now + PortalTimer.COMPLETED_TICKS),
                            "when the run closes");
                    assertRewarded(helper, instances, second, reward);
                    DungeonLootContainerGameTests.open(helper, instances, second, other);
                    second.closeContainer();
                    for (ServerPlayer player : List.of(first, second)) {
                        helper.assertValueEqual(QuestGameTests.completed(player), 1, "the run counts once");
                        helper.assertTrue(QuestGameTests.isDone(player, task), "the dungeon's quest task is done");
                    }
                    helper.assertValueEqual(QuestGameTests.completed(outsider), 0, "it counts for the party alone");
                    outsider.teleportTo(helper.getLevel(), 0, 100, 0, java.util.Set.of(), 0.0F, 0.0F, true);
                    manager.release(plot);
                })
                .thenWaitUntil(() -> helper.assertTrue(plot.state() == PlotState.FREE, "plot is " + plot.state()))
                .thenExecute(() -> List.of(first, second, outsider).forEach(CastGameTests::logout))
                .thenSucceed();
    }

    /** Opens the reward chest: the player's own reward item and treasure loot, whoever opened it before. */
    private static void assertRewarded(GameTestHelper helper, ServerLevel level, ServerPlayer player, BlockPos pos) {
        Container loot = DungeonLootContainerGameTests.open(helper, level, player, pos);
        helper.assertValueEqual(loot.countItem(GeneratedItems.TEST_ITEM.get()), 1,
                "the reward of " + player.getPlainTextName());
        int others = 0;
        for (int slot = 0; slot < loot.getContainerSize(); slot++) {
            ItemStack stack = loot.getItem(slot);
            others += stack.isEmpty() || stack.is(GeneratedItems.TEST_ITEM.get()) ? 0 : 1;
        }
        helper.assertTrue(others > 0, "the reward chest holds no treasure for " + player.getPlainTextName());
        loot.clearContent();
        player.closeContainer();
    }

    /** Sneaking with something in hand uses the item, so the chest stays closed. */
    private static void sneakWithAnItem(ServerLevel level, ServerPlayer player, BlockPos pos) {
        ItemStack stick = new ItemStack(Items.STICK);
        player.setItemInHand(InteractionHand.MAIN_HAND, stick);
        player.setShiftKeyDown(true);
        player.gameMode.useItemOn(player, level, stick, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(pos), Direction.UP, pos, false));
        player.setShiftKeyDown(false);
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
    }

    private static List<BlockPos> containers(GameTestHelper helper, ServerLevel level, Plot plot, int room) {
        List<BlockPos> found = DungeonLootContainerGameTests.containers(level, plot.rooms().get(room), helper);
        helper.assertValueEqual(found.size(), KEPT, "chests of room " + room);
        return found;
    }

    private static DungeonPlan plan(GameTestHelper helper) {
        DungeonRoom vault = ChestMarkerGameTests.vault(helper,
                Realmforge.id("rooms/generated/treasure_vault/seed_1"));
        List<Slot> slots = List.of(Slot.ENTRANCE, Slot.BRANCH_END, Slot.ENDING);
        List<PlannedRoom> rooms = new java.util.ArrayList<>();
        for (int i = 0; i < slots.size(); i++) {
            BlockPos offset = new BlockPos(20 * i - 20, 0, 0);
            Rotation rotation = Rotation.values()[i];
            rooms.add(new PlannedRoom(vault, slots.get(i), offset, rotation, vault.box(offset, rotation)));
        }
        return new DungeonPlan(20261231L, 1, rooms, List.of()).withReward(Optional.of(REWARD));
    }
}
