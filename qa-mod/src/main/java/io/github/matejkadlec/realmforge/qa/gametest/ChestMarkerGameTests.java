package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.dungeon.instance.ChestFacing;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceLayout;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.Plot;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotState;
import io.github.matejkadlec.realmforge.dungeon.instance.RoomPlacement;
import io.github.matejkadlec.realmforge.dungeon.plan.DungeonPlan;
import io.github.matejkadlec.realmforge.dungeon.plan.DungeonRoom;
import io.github.matejkadlec.realmforge.dungeon.plan.PlannedRoom;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomContainers;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomContents;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomOpenings;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomRole;
import io.github.matejkadlec.realmforge.dungeon.plan.Slot;
import io.github.matejkadlec.realmforge.loot.LootContainers;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.storage.loot.LootTable;

/**
 * RLM-736 (architecture 15.5): a room's {@code chest} markers are chest spots, and so is its {@code reward} marker
 * unless the room ends the run ({@link RewardChestGameTests}). A run keeps as many as its dungeon's
 * chance table draws; a kept one becomes a loot container with the room's table that faces the room's middle, a dropped
 * one air, and no structure block is left. The rooms are the generated treasure rooms, which mark five spots each and
 * stand in no pool yet, so the plan is made here.
 */
public final class ChestMarkerGameTests {
    private static final int TIMEOUT = 1200;
    /** The kept seeds of {@code content/room_specs/treasure_vault.yaml}. */
    private static final List<String> VAULTS = List.of("seed_1", "seed_2", "seed_3");
    private static final int SPOTS = 5;
    private static final int KEPT = 3;
    private static final ResourceKey<LootTable> TREASURE =
            ResourceKey.create(Registries.LOOT_TABLE, Realmforge.id("containers/treasure"));
    private static final long SEED = 20261230L;

    private ChestMarkerGameTests() {
    }

    /** Every vault in every rotation, built twice from one seed: the kept spots, the dropped ones, and their sameness. */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void chestMarkersBecomeTheRunsLootContainers(GameTestHelper helper) {
        InstanceManager manager = InstanceManager.get(helper.getLevel().getServer());
        helper.assertTrue(manager != null, "the GameTest world has no realmforge:instances dimension");
        ServerLevel instances = InstanceDimension.level(helper.getLevel().getServer());
        DungeonPlan plan = vaults(helper);
        InstanceLayout layout = plan.toInstanceLayout();
        Plot plot = manager.open(layout, List.of());
        Plot again = manager.open(vaults(helper).toInstanceLayout(), List.of());

        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(plot.state() == PlotState.READY
                        && again.state() == PlotState.READY, "plots are " + plot.state() + ", " + again.state()))
                .thenExecute(() -> {
                    for (int i = 0; i < plan.rooms().size(); i++) {
                        checkRoom(helper, instances, plot, plan.rooms().get(i), layout.rooms().get(i), i);
                    }
                    helper.assertValueEqual(chests(instances, again), chests(instances, plot),
                            "the chests of a second run of the same seed");
                    manager.release(plot);
                    manager.release(again);
                })
                .thenWaitUntil(() -> helper.assertTrue(plot.state() == PlotState.FREE
                        && again.state() == PlotState.FREE, "plots are " + plot.state() + ", " + again.state()))
                .thenSucceed();
    }

    /**
     * A chest turns its back to the wall it stands against (RLM-789): the middle of this long, narrow room lies a little
     * east and far south of the chest, but the wall is in the west, so it faces east; without the wall, south.
     */
    @QaGameTest
    public static void aChestTurnsItsBackToItsWall(GameTestHelper helper) {
        BlockPos chest = helper.absolutePos(new BlockPos(2, 1, 2));
        BoundingBox room = new BoundingBox(chest.getX() - 1, chest.getY() - 1, chest.getZ() - 1, chest.getX() + 2,
                chest.getY() + 3, chest.getZ() + 12);
        helper.assertValueEqual(ChestFacing.towardsMiddle(helper.getLevel(), chest, room), Direction.SOUTH,
                "the side of a chest that stands free");
        helper.setBlock(new BlockPos(1, 1, 2), Blocks.STONE_BRICKS);
        helper.assertValueEqual(ChestFacing.towardsMiddle(helper.getLevel(), chest, room), Direction.EAST,
                "the side of a chest with a wall in the west");
        helper.succeed();
    }

    private static void checkRoom(GameTestHelper helper, ServerLevel level, Plot plot, PlannedRoom planned,
            RoomPlacement placed, int index) {
        String room = planned.room().template().getPath() + " turned " + planned.rotation();
        List<BlockPos> dropped = placed.swaps().stream().map(RoomPlacement.Swap::pos).toList();
        helper.assertValueEqual(dropped.size(), SPOTS - KEPT, "dropped spots of " + room);
        for (RoomContainers.Spot spot : planned.room().containers().spots()) {
            BlockPos at = plot.origin().offset(planned.offset())
                    .offset(StructureTemplate.transform(spot.pos(), Mirror.NONE, planned.rotation(), BlockPos.ZERO));
            String where = room + ", spot " + spot.pos().toShortString();
            BlockState state = level.getBlockState(at);
            if (dropped.contains(spot.pos())) {
                helper.assertTrue(state.isAir(), where + " was dropped, but holds " + state);
                continue;
            }
            helper.assertTrue(state.is(LootContainers.perPlayer(Blocks.CHEST.defaultBlockState()).getBlock())
                    && LootContainers.isPerPlayer(state), where + " holds no chest of Lootr's but " + state);
            helper.assertTrue(level.getBlockEntity(at) instanceof RandomizableContainer container
                    && TREASURE.equals(container.getLootTable()), where + " has not the room's loot table");
            // The vault is 9 x 9 with its doorway in the south, and its spots line its other three walls.
            Direction side = spot.pos().getX() == 1 ? Direction.EAST
                    : spot.pos().getX() == 7 ? Direction.WEST : Direction.SOUTH;
            helper.assertValueEqual(state.getValue(BlockStateProperties.HORIZONTAL_FACING),
                    planned.rotation().rotate(side), "the side of " + where);
        }
        for (BlockPos pos : cells(plot.rooms().get(index))) {
            helper.assertFalse(level.getBlockState(pos).is(Blocks.STRUCTURE_BLOCK),
                    "a structure block is left in " + room + " at " + pos.toShortString());
        }
    }

    /** Every chest of a built plot by its cell relative to the origin, with its state. */
    private static Map<BlockPos, BlockState> chests(ServerLevel level, Plot plot) {
        Map<BlockPos, BlockState> found = new TreeMap<>();
        for (BoundingBox room : plot.rooms()) {
            for (BlockPos pos : cells(room)) {
                if (LootContainers.isPerPlayer(level.getBlockState(pos))) {
                    found.put(pos.subtract(plot.origin()), level.getBlockState(pos));
                }
            }
        }
        return found;
    }

    private static List<BlockPos> cells(BoundingBox box) {
        return BlockPos.betweenClosedStream(box).map(BlockPos::immutable).toList();
    }

    /** A plan of every vault in every rotation, side by side, each keeping three of its five spots. */
    private static DungeonPlan vaults(GameTestHelper helper) {
        List<PlannedRoom> rooms = new ArrayList<>();
        for (int i = 0; i < VAULTS.size(); i++) {
            DungeonRoom vault = vault(helper, Realmforge.id("rooms/generated/treasure_vault/" + VAULTS.get(i)));
            for (Rotation rotation : Rotation.values()) {
                BlockPos offset = new BlockPos(20 * rotation.ordinal() - 30, 0, 20 * i - 20);
                rooms.add(new PlannedRoom(vault, rooms.isEmpty() ? Slot.ENTRANCE : Slot.BRANCH_END, offset, rotation,
                        vault.box(offset, rotation)));
            }
        }
        return new DungeonPlan(SEED, 1, rooms, List.of());
    }

    /** The room as {@code rf gen} writes it for a dungeon type that keeps three chests of a treasure room. */
    static DungeonRoom vault(GameTestHelper helper, Identifier id) {
        StructureTemplate template = helper.getLevel().getStructureManager().get(id).orElse(null);
        helper.assertTrue(template != null, id + " is not in the jar");
        List<RoomContainers.Spot> spots = template
                .filterBlocks(BlockPos.ZERO, new StructurePlaceSettings(), Blocks.STRUCTURE_BLOCK).stream()
                .filter(info -> info.nbt() != null
                        && List.of("chest", "reward").contains(info.nbt().getStringOr("metadata", "")))
                .map(info -> new RoomContainers.Spot(info.pos(), RoomContainers.Kind.CHEST,
                        Blocks.AIR.defaultBlockState(), info.nbt().getStringOr("metadata", "").equals("reward")))
                .collect(Collectors.toList());
        helper.assertValueEqual(spots.size(), SPOTS, "chest spots of " + id);
        helper.assertValueEqual(spots.stream().filter(RoomContainers.Spot::reward).count(), 1L,
                "reward markers of " + id);
        return new DungeonRoom(id, template.getSize(), RoomRole.TREASURE, 1, List.of(), Optional.empty(), false,
                List.of(), Optional.empty(), new RoomContents(0, SPOTS, false),
                new RoomContainers(spots, List.of(0, 0, 0, 100), List.of()), RoomOpenings.NONE, Optional.of(TREASURE),
                List.of());
    }
}
