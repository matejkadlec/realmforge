package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.dungeon.instance.PlotGrid;
import io.github.matejkadlec.realmforge.qa.room.QaRoom;
import io.github.matejkadlec.realmforge.qa.room.QaRooms;
import io.github.matejkadlec.realmforge.qa.room.ShownRoom;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.Vec3;

/**
 * The hand-designed rooms of {@code art/rooms/} in the game (RLM-781). The room kit works out in Python how stairs,
 * walls, fences and panes join, and nothing in the game corrects a template, so the game's own answer is asked here.
 */
public final class RoomKitGameTests {
    /** Where the rooms are placed, one after another: beside the ones {@code /qa room} shows. */
    private static final BlockPos ORIGIN = QaRooms.ORIGIN.west(256);
    /** Mistakes one failure names. */
    private static final int SHOWN = 5;

    private RoomKitGameTests() {
    }

    /**
     * Every state of every room is the one the game gives the block among its neighbours: a stair's corner, a wall's
     * arms and post, a lantern that hangs from something. And the game knows every property the kit wrote.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void kitStatesMatchTheGame(GameTestHelper helper) {
        Map<String, Path> files = QaRoom.files();
        helper.assertTrue(!files.isEmpty(), "no rooms found in " + System.getProperty(QaRoom.FOLDER_PROPERTY));
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        List<String> wrong = new ArrayList<>();
        files.forEach((name, file) -> {
            unknownProperties(file).forEach(state -> wrong.add(name + ": the game reads " + state));
            QaRoom room = QaRoom.read(file);
            QaRooms.place(level, room, ORIGIN);
            for (Map.Entry<BlockPos, BlockState> cell : room.blocks().entrySet()) {
                BlockPos pos = ORIGIN.offset(cell.getKey());
                BlockState placed = level.getBlockState(pos);
                if (placed.is(Blocks.JIGSAW) || placed.is(Blocks.STRUCTURE_BLOCK)) {
                    continue;
                }
                BlockState joined = Block.updateFromNeighbourShapes(placed, level, pos);
                if (placed != cell.getValue() || joined != placed) {
                    wrong.add(name + " at " + cell.getKey().toShortString() + ": the kit wrote " + cell.getValue()
                            + ", the game makes it " + joined);
                }
            }
            QaRooms.clear(level, ORIGIN);
        });
        helper.assertTrue(wrong.isEmpty(), wrong.size() + " wrong state(s): "
                + String.join("; ", wrong.subList(0, Math.min(SHOWN, wrong.size()))));
        helper.succeed();
    }

    /** What the game reads for each palette entry whose name or properties it does not know. */
    private static List<String> unknownProperties(Path file) {
        List<String> unknown = new ArrayList<>();
        try {
            CompoundTag tag = NbtIo.readCompressed(file, NbtAccounter.unlimitedHeap());
            tag.getListOrEmpty("palette").compoundStream().forEach(written -> {
                CompoundTag read = NbtUtils.writeBlockState(
                        NbtUtils.readBlockState(BuiltInRegistries.BLOCK, written));
                CompoundTag known = read.getCompoundOrEmpty("Properties");
                CompoundTag properties = written.getCompoundOrEmpty("Properties");
                boolean same = written.getStringOr("Name", "").equals(read.getStringOr("Name", ""));
                for (String key : properties.keySet()) {
                    Tag value = known.get(key);
                    same &= value != null && value.equals(properties.get(key));
                }
                if (!same) {
                    unknown.add(written + " as " + read);
                }
            });
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return unknown;
    }

    /** A shown room keeps out of the dungeon runs' way: no plot of the grid holds it. */
    @QaGameTest
    public static void roomsAreShownOutsideThePlots(GameTestHelper helper) {
        helper.assertValueEqual(PlotGrid.plotAt(QaRooms.ORIGIN.getX(), QaRooms.ORIGIN.getZ()), -1, "the plot there");
        helper.assertValueEqual(PlotGrid.plotAt(ORIGIN.getX(), ORIGIN.getZ()), -1, "the plot of the test's rooms");
        helper.succeed();
    }

    /**
     * A room shown for a look and saved keeps its markers and its doorway, and what was changed; shown for a look, it
     * holds none of them. A decoration is saved too when nobody stands in the room, as after a restart, and a room
     * shown in its place does not get it: the level loads its entities later than its blocks.
     */
    @QaGameTest(timeoutTicks = 1200)
    public static void aShownRoomIsSavedWithItsMarkers(GameTestHelper helper) {
        Path file = QaRoom.files().get("kit_sample");
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        QaRoom room = QaRoom.read(file);
        QaRooms.show(level, room, QaRooms.Mode.PLAYED);
        room.blocks().forEach((pos, state) -> {
            if (state.is(Blocks.JIGSAW) || state.is(Blocks.STRUCTURE_BLOCK)) {
                BlockState shown = level.getBlockState(QaRooms.ORIGIN.offset(pos));
                helper.assertTrue(shown.isAir() || shown.is(Blocks.CHEST), "shows " + shown + " at " + pos);
            }
        });
        BlockPos changed = new BlockPos(1, 1, 1);
        level.setBlock(QaRooms.ORIGIN.offset(changed), Blocks.GOLD_BLOCK.defaultBlockState(), Block.UPDATE_CLIENTS);
        Entity decoration = EntityType.BLOCK_DISPLAY.create(level, EntitySpawnReason.COMMAND);
        decoration.setPos(Vec3.atCenterOf(QaRooms.ORIGIN.offset(8, 3, 12)));
        level.addFreshEntity(decoration);
        // As after a restart: the changed blocks are the level's, and which room they belong to comes from its data.
        Tag data = ShownRoom.CODEC.encodeStart(NbtOps.INSTANCE,
                level.getDataStorage().get(ShownRoom.TYPE)).getOrThrow();
        QaRooms.Shown shown = ShownRoom.CODEC.parse(NbtOps.INSTANCE, data).getOrThrow().shown().orElseThrow();
        helper.assertValueEqual(shown.mode(), QaRooms.Mode.PLAYED, "how the room is shown");
        helper.assertTrue(QaRooms.save(level, shown), "nothing was saved");
        Path saved = level.getServer().getWorldPath(LevelResource.GENERATED_DIR)
                .resolve("realmforge_qa/structure/room/kit_sample.nbt");
        Map<BlockPos, BlockState> kept = QaRoom.read(saved).blocks();
        room.blocks().forEach((pos, state) -> helper.assertTrue(
                kept.get(pos) == (pos.equals(changed) ? Blocks.GOLD_BLOCK.defaultBlockState() : state),
                "saved " + kept.get(pos) + " at " + pos.toShortString() + ", not " + state));
        helper.assertValueEqual(entities(saved), 1, "decorations saved from inside");
        // The chunk itself, too: right after it loaded, its entities are not there yet either.
        ChunkPos chunk = ChunkPos.containing(QaRooms.ORIGIN.offset(8, 3, 12));
        Runnable unloaded = () -> helper.assertTrue(level.getChunkSource().getChunkNow(chunk.x(), chunk.z()) == null
                && !level.areEntitiesLoaded(chunk.pack()), "the room is still loaded");
        helper.startSequence()
                .thenWaitUntil(unloaded)
                .thenExecute(() -> {
                    helper.assertTrue(QaRooms.save(level, shown), "nothing was saved");
                    helper.assertValueEqual(entities(saved), 1, "decorations saved while nobody is there");
                })
                .thenWaitUntil(unloaded)
                .thenExecute(() -> {
                    QaRooms.show(level, room, QaRooms.Mode.PLAYED);
                    helper.assertTrue(QaRooms.save(level, shown), "nothing was saved");
                    helper.assertValueEqual(entities(saved), 0, "decorations of the room before");
                    QaRooms.clear(level, QaRooms.ORIGIN);
                })
                .thenSucceed();
    }

    /** How many entities a saved room holds. */
    private static int entities(Path file) {
        try {
            return NbtIo.readCompressed(file, NbtAccounter.unlimitedHeap()).getListOrEmpty("entities").size();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
