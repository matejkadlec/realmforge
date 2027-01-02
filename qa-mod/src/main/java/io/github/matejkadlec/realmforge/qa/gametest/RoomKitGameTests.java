package io.github.matejkadlec.realmforge.qa.gametest;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.authlib.GameProfile;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotGrid;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.room.QaRoom;
import io.github.matejkadlec.realmforge.qa.room.QaRooms;
import io.github.matejkadlec.realmforge.qa.room.ShownRoom;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.util.ProblemReporter;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Marker;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.entity.SpawnerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * The hand-designed rooms of {@code art/rooms/} in the game (RLM-781). The room kit works out in Python how stairs,
 * walls, fences and panes join, and nothing in the game corrects a template, so the game's own answer is asked here.
 */
public final class RoomKitGameTests {
    /** Where the rooms are placed, one after another: beside the ones {@code /qa room} shows. */
    private static final BlockPos ORIGIN = QaRooms.ORIGIN.west(256);
    /** The rooms whose chests draw their own places (RLM-1052), with how many a run may keep. */
    private static final Map<String, Set<Integer>> SHELF_CHESTS = Map.of("cat_bend_ossuary", Set.of(1, 2),
            "cat_side_embalmers_room", Set.of(1));
    /** What joins its neighbours beside data markers ({@code generate/gametest.py}). */
    private static final String BESIDE_MARKERS = "kit/beside_markers";
    /** Mistakes one failure names. */
    private static final int SHOWN = 5;

    /** The rooms of {@code generate/gametest.py}: one zombie spawner in the middle of a lit room. */
    private static final String LIT_SPAWNER = "spawner/any_light";
    private static final String LIT_SPAWNER_WITHOUT_RULES = "spawner/no_rules";
    private static final BlockPos SPAWNER = new BlockPos(4, 1, 4);
    /** What {@code first_wave} says about that room ({@code tests/test_room_spawners.py}). */
    private static final double LIT_FIRST_WAVE = 2.33;
    /**
     * Waves a measured mean is taken from, and the shares of the kit's number it may lie between. The kit counts each
     * mob's place alone, but the mobs of a wave stand in each other's way: up to a tenth of the zombies is lost to
     * that, and a fifth of the broad Hewn Sentinels.
     */
    private static final int WAVES = 400;
    private static final double LEAST_SHARE = 0.7;
    private static final double MOST_SHARE = 1.1;

    /** How long a room's chunks may take to open to its mobs, in real time: an end for a wait that never comes true. */
    private static final long OPEN_WAIT_NANOS = 30_000_000_000L;

    private RoomKitGameTests() {
    }

    /**
     * Every state of every room is the one the game gives the block among its neighbours: a stair's corner, a wall's
     * arms and post, a lantern that hangs from something. The markers and the jigsaws are gone by then, as in a run. And the game knows every property the kit wrote.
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
            takePlaceholders(level, room.size());
            for (Map.Entry<BlockPos, BlockState> cell : room.blocks().entrySet()) {
                if (isPlaceholder(cell.getValue())) {
                    continue;
                }
                BlockPos pos = ORIGIN.offset(cell.getKey());
                BlockState placed = level.getBlockState(pos);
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

    /** Nothing of the kit reaches into a data marker's cell, which a run leaves empty: no room has a wall there yet. */
    @QaGameTest
    public static void nothingJoinsAMarker(GameTestHelper helper) {
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        StructureTemplate template = level.getStructureManager()
                .get(Identifier.fromNamespaceAndPath(RealmforgeQa.MOD_ID, BESIDE_MARKERS)).orElseThrow();
        QaRooms.clear(level, ORIGIN);
        template.placeInWorld(level, ORIGIN, ORIGIN, new StructurePlaceSettings().setKnownShape(true),
                level.getRandom(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        helper.assertValueEqual(takePlaceholders(level, template.getSize()), 2, "markers in the room");
        List<String> wrong = new ArrayList<>();
        for (BlockPos pos : BlockPos.betweenClosed(ORIGIN, ORIGIN.offset(template.getSize()).offset(-1, -1, -1))) {
            BlockState placed = level.getBlockState(pos);
            BlockState joined = Block.updateFromNeighbourShapes(placed, level, pos);
            if (joined != placed) {
                wrong.add("the kit wrote " + placed + ", the game makes it " + joined);
            }
        }
        QaRooms.clear(level, ORIGIN);
        helper.assertTrue(wrong.isEmpty(), String.join("; ", wrong));
        helper.succeed();
    }

    private static boolean isPlaceholder(BlockState state) {
        return state.is(Blocks.JIGSAW) || state.is(Blocks.STRUCTURE_BLOCK);
    }

    /** Empties the markers' and the jigsaws' cells of the room at {@link #ORIGIN}; how many there were. */
    private static int takePlaceholders(ServerLevel level, Vec3i size) {
        int taken = 0;
        for (BlockPos pos : BlockPos.betweenClosed(ORIGIN, ORIGIN.offset(size).offset(-1, -1, -1))) {
            if (isPlaceholder(level.getBlockState(pos))) {
                level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                taken++;
            }
        }
        return taken;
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
     * The chests of a shown room face its middle, from a side a player can open them from, and none the wall behind it
     * (RLM-789). The treasury's are named: the niches of both aisles look across the room, and the three before the
     * founder look down the path. Its middle lies further across the room than along the wall for every niche, so the
     * wall behind a chest decides none of them: {@link ChestMarkerGameTests#aChestTurnsItsBackToItsWall} covers that.
     * Only a chest that opens from one side alone may look away from the middle, as in the nook on stair_turning's
     * balcony.
     */
    @QaGameTest(timeoutTicks = 1200)
    public static void chestsFaceTheMiddleOfTheirRoom(GameTestHelper helper) {
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        Map<BlockPos, Direction> treasury = new HashMap<>();
        QaRoom.files().forEach((name, file) -> {
            QaRoom room = QaRoom.read(file);
            QaRooms.place(level, room, ORIGIN);
            QaRooms.putStandIns(level, room, ORIGIN);
            room.blocks().forEach((pos, state) -> {
                BlockPos at = ORIGIN.offset(pos);
                BlockState chest = level.getBlockState(at);
                if (!state.is(Blocks.STRUCTURE_BLOCK) || !chest.is(Blocks.CHEST)) {
                    return;
                }
                Direction facing = chest.getValue(ChestBlock.FACING);
                BlockPos front = at.relative(facing);
                String where = name + "'s chest at " + pos.toShortString() + ", facing " + facing;
                helper.assertTrue(isOpen(level, front), where + ", looks at " + level.getBlockState(front));
                boolean onlySide = Direction.Plane.HORIZONTAL.stream()
                        .noneMatch(side -> side != facing && isOpen(level, at.relative(side)));
                helper.assertTrue(onlySide || facing.getStepX() * (room.size().getX() - 1 - 2 * pos.getX())
                        + facing.getStepZ() * (room.size().getZ() - 1 - 2 * pos.getZ()) > 0,
                        where + ", looks away from the middle");
                if (name.equals("treasure_treasury")) {
                    treasury.put(pos, facing);
                }
            });
            QaRooms.clear(level, ORIGIN);
        });
        helper.assertValueEqual(treasury.size(), 7, "chests in the treasury");
        treasury.forEach((pos, facing) -> helper.assertValueEqual(facing,
                pos.getX() == 1 ? Direction.EAST : pos.getX() == 23 ? Direction.WEST : Direction.SOUTH,
                "the side of the treasury's chest at " + pos.toShortString()));
        helper.succeed();
    }

    private static boolean isOpen(ServerLevel level, BlockPos pos) {
        return level.getBlockState(pos).getCollisionShape(level, pos).isEmpty();
    }

    /**
     * A room shown for a look and saved keeps its markers and its doorway, and what was changed; shown for a look, it
     * holds none of them. A decoration is saved too when nobody stands in the room, as after a restart, and a room
     * shown in its place does not get it: the level loads its entities later than its blocks. A room whose file was
     * built anew since is not saved (RLM-785): the new file's markers may lie elsewhere. Only one room is shown at a
     * time and this test waits with its own over many ticks, so no other test may show one: what else needs a shown
     * room is a step of this test, like the draws of the rooms' chests.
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
        helper.assertTrue(!shown.rebuilt(), "the room's own file counts as built anew");
        refusesARebuiltRoom(helper, level, (CompoundTag) data, saved);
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
                    showsAndSavesDraws(helper, level);
                    QaRooms.clear(level, QaRooms.ORIGIN);
                })
                .thenSucceed();
    }

    /**
     * The founder's face is a trapdoor that stands upright (RLM-1051): it still does, and the crystal on his signet still
     * grows, when the blocks round them change, as no redstone is near.
     */
    @QaGameTest
    public static void theFoundersFaceStaysUp(GameTestHelper helper) {
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        BlockPos face = ORIGIN.offset(8, 6, 10);
        BlockPos spark = ORIGIN.offset(9, 7, 10);
        for (String name : List.of("cat_crossing_statue", "arena_crossing_statue")) {
            QaRooms.place(level, QaRoom.read(QaRoom.files().get(name)), ORIGIN);
            for (BlockPos pos : List.of(face, spark)) {
                for (Direction side : Direction.values()) {
                    if (level.getBlockState(pos.relative(side)).isAir()) {
                        level.setBlock(pos.relative(side), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
                        level.setBlock(pos.relative(side), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                    }
                }
                level.updateNeighborsAt(pos, Blocks.STONE);
                level.neighborChanged(pos, Blocks.STONE, null);
            }
            BlockState state = level.getBlockState(face);
            helper.assertTrue(state.is(Blocks.IRON_TRAPDOOR) && state.getValue(TrapDoorBlock.OPEN)
                    && !state.getValue(TrapDoorBlock.POWERED), "the founder's face in " + name + " is " + state);
            helper.assertTrue(level.getBlockState(spark).is(Blocks.AMETHYST_CLUSTER),
                    "on his signet in " + name + " is " + level.getBlockState(spark));
            QaRooms.clear(level, ORIGIN);
        }
        helper.succeed();
    }

    /**
     * The chests of the two rooms that draw their own places (RLM-1052): the ossuary has one or two on its shelves and
     * none on the floor, the embalmers' room one; the same seed gives the same places, and each place comes up.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void chestsOnShelvesChangePlacesWithTheSeed(GameTestHelper helper) {
        SHELF_CHESTS.forEach((name, allowed) -> {
            QaRoom room = QaRoom.read(QaRoom.files().get(name));
            Set<BlockPos> places = new HashSet<>();
            Set<Integer> seen = new HashSet<>();
            for (long seed = 0; seed < 500; seed++) {
                Set<BlockPos> chests = drawnChests(room, seed);
                helper.assertTrue(allowed.contains(chests.size()), name + " keeps " + chests + " with seed " + seed);
                helper.assertValueEqual(drawnChests(room, seed), chests, name + "'s chests, seed " + seed + " again");
                places.addAll(chests);
                seen.add(chests.size());
            }
            helper.assertValueEqual(seen, allowed, "how many chests " + name + " keeps over the seeds");
            helper.assertValueEqual(places.size(), room.containers().spots().size(), "places used in " + name);
            if (name.equals("cat_bend_ossuary")) {
                helper.assertTrue(places.stream().allMatch(pos -> pos.getY() > 1), "a chest on the floor: " + places);
            }
        });
        helper.succeed();
    }

    /** Shown, a room holds the chests its seed draws; saved, it holds every place again, also the ones left empty. */
    private static void showsAndSavesDraws(GameTestHelper helper, ServerLevel level) {
        for (String name : SHELF_CHESTS.keySet()) {
            QaRoom room = QaRoom.read(QaRoom.files().get(name));
            for (long seed = 0; seed < 5; seed++) {
                QaRooms.show(level, room, QaRooms.Mode.PLAYED, RandomSource.create(seed));
                Set<BlockPos> shown = new HashSet<>();
                room.blocks().keySet().stream()
                        .filter(pos -> level.getBlockState(QaRooms.ORIGIN.offset(pos)).is(Blocks.CHEST))
                        .forEach(shown::add);
                helper.assertValueEqual(shown, drawnChests(room, seed), name + "'s chests as shown");
            }
            QaRooms.Shown last = QaRooms.shown(level).orElseThrow();
            helper.assertTrue(QaRooms.save(level, last), "nothing was saved");
            Map<BlockPos, BlockState> saved = QaRoom.read(level.getServer().getWorldPath(LevelResource.GENERATED_DIR)
                    .resolve("realmforge_qa/structure/room/" + name + ".nbt")).blocks();
            room.containers().spots().forEach(spot -> helper.assertValueEqual(saved.get(spot.pos()),
                    room.blocks().get(spot.pos()), "what " + name + " saves at " + spot.pos().toShortString()));
            last.dropped().forEach(swap -> helper.assertValueEqual(
                    level.getBlockState(QaRooms.ORIGIN.offset(swap.pos())), swap.state(), "what stays after the save"));
        }
    }

    /** Where a room's chests stand once the draw with this seed has dropped the others. */
    private static Set<BlockPos> drawnChests(QaRoom room, long seed) {
        Set<BlockPos> kept = new HashSet<>();
        room.blocks().forEach((pos, state) -> {
            if (state.is(Blocks.CHEST)) {
                kept.add(pos);
            }
        });
        room.containers().draw(RandomSource.create(seed)).forEach(swap -> kept.remove(swap.pos()));
        return kept;
    }

    /** {@code /qa room save} after a restart, with the room's file as it was and with another one in its place. */
    private static void refusesARebuiltRoom(GameTestHelper helper, ServerLevel level, CompoundTag data, Path saved) {
        CommandSourceStack source = level.getServer().createCommandSourceStack()
                .withPermission(PermissionSet.ALL_PERMISSIONS).withSuppressedOutput();
        CommandDispatcher<CommandSourceStack> commands = level.getServer().getCommands().getDispatcher();
        CompoundTag other = data.copy();
        other.putString("digest", "of another file");
        CompoundTag old = data.copy();
        old.remove("digest");
        try {
            Files.delete(saved);
            restart(level, other);
            try {
                commands.execute("qa room save", source);
                helper.fail("a room whose file was built anew is saved");
            } catch (CommandSyntaxException refused) {
                helper.assertTrue(refused.getMessage().contains("built anew"), refused.getMessage());
            }
            helper.assertTrue(!Files.exists(saved), "the refused save wrote a file");
            restart(level, old);
            commands.execute("qa room save", source);
            helper.assertTrue(Files.exists(saved), "a room shown before the digests is not saved");
            Files.delete(saved);
            restart(level, data);
            commands.execute("qa room save", source);
            helper.assertTrue(Files.exists(saved), "a room with its own file is not saved");
        } catch (CommandSyntaxException e) {
            helper.fail("/qa room save: " + e.getMessage());
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    /** What a restart leaves of the shown room: its saved data, without the room that was placed. */
    private static void restart(ServerLevel level, CompoundTag data) {
        level.getDataStorage().set(ShownRoom.TYPE, ShownRoom.CODEC.parse(NbtOps.INSTANCE, data).getOrThrow());
    }

    /** How many entities a saved room holds. */
    private static int entities(Path file) {
        try {
            return NbtIo.readCompressed(file, NbtAccounter.unlimitedHeap()).getListOrEmpty("entities").size();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    /**
     * A spawner as the kit writes it works in a lit room: with a player near it, two zombies or more stand there after
     * 60 ticks. Its waves come every 20 ticks and each brings at least one, so two waves are enough.
     */
    @QaGameTest(template = LIT_SPAWNER, timeoutTicks = 120)
    public static void aKitSpawnerWorksInALitRoom(GameTestHelper helper) {
        ServerPlayer player = playerBeside(helper);
        helper.runAfterDelay(60, () -> {
            int zombies = zombies(helper);
            logOut(player);
            RealmforgeQa.LOGGER.info("[spawner] lit room, custom spawn rules: {} zombies after 60 ticks", zombies);
            helper.assertTrue(zombies >= 2, zombies + " zombies after 60 ticks, not two or more");
            helper.succeed();
        });
    }

    /**
     * The same spawner without {@code custom_spawn_rules} brings nothing in that room, however often it tries: a
     * monster then asks for the dark (RLM-705). So the light is what emptied the first waves, and the rules are what
     * the kit must write.
     */
    @QaGameTest(template = LIT_SPAWNER_WITHOUT_RULES, timeoutTicks = 120)
    public static void aSpawnerWithoutLightRulesStaysEmptyInALitRoom(GameTestHelper helper) {
        ServerPlayer player = playerBeside(helper);
        helper.runAfterDelay(60, () -> {
            int zombies = zombies(helper);
            double mean = meanWave(helper.getLevel(), helper.absolutePos(SPAWNER), helper.getBounds());
            logOut(player);
            RealmforgeQa.LOGGER.info("[spawner] lit room, no rules: {} zombies after 60 ticks, {} a wave in {} waves",
                    zombies, mean, WAVES);
            helper.assertValueEqual(zombies, 0, "zombies after 60 ticks");
            helper.assertTrue(mean == 0, "a wave brings " + mean + " zombies without the rules");
            helper.succeed();
        });
    }

    /** A wave in the lit room brings on average what the kit says: about two zombies of the four tries. */
    @QaGameTest(template = LIT_SPAWNER, timeoutTicks = 200)
    public static void aFirstWaveIsWhatTheKitSays(GameTestHelper helper) {
        ServerPlayer player = playerBeside(helper);
        double mean = meanWave(helper.getLevel(), helper.absolutePos(SPAWNER), helper.getBounds());
        logOut(player);
        RealmforgeQa.LOGGER.info("[spawner] lit room, custom spawn rules: {} a wave in {} waves, the kit says {}", mean,
                WAVES, LIT_FIRST_WAVE);
        helper.assertTrue(asTheKitSays(mean, LIT_FIRST_WAVE),
                "a wave brings " + mean + " zombies on average, the kit says " + LIT_FIRST_WAVE);
        helper.succeed();
    }

    /** So does a wave of every spawner in the rooms of {@code art/rooms/}, by the number in the room's file. */
    @QaGameTest(timeoutTicks = 1200)
    public static void firstWavesInTheRoomsAreWhatTheKitSays(GameTestHelper helper) {
        ServerLevel level = QaRooms.level(helper.getLevel()).orElseThrow();
        List<String> wrong = new ArrayList<>();
        QaRoom.files().forEach((name, file) -> {
            List<JsonObject> spawners = spawnersOf(file);
            if (spawners.isEmpty()) {
                return;
            }
            QaRoom room = QaRoom.read(file);
            QaRooms.place(level, room, ORIGIN);
            // Logged in elsewhere first: the instance dimension sends out whoever logs in there without a run.
            ServerPlayer player = QaPlayers.login(level.getServer(),
                    new GameProfile(UUID.randomUUID(), "SpawnerRooms"));
            player.setGameMode(GameType.CREATIVE);
            for (JsonObject said : spawners) {
                JsonArray at = said.getAsJsonArray("at");
                BlockPos pos = ORIGIN.offset(at.get(0).getAsInt(), at.get(1).getAsInt(), at.get(2).getAsInt());
                // On top of the room, near enough and in no mob's way.
                Vec3 above = Vec3.atBottomCenterOf(pos.above(room.size().getY()));
                player.teleportTo(level, above.x, above.y, above.z, Set.of(), 0, 0, true);
                helper.assertTrue(waitUntilOpen(level, ORIGIN, room.size()), "the chunks of " + name
                        + " did not open to its mobs within " + OPEN_WAIT_NANOS / 1_000_000_000L + " s");
                double mean = meanWave(level, pos, new AABB(Vec3.atLowerCornerOf(ORIGIN),
                        Vec3.atLowerCornerOf(ORIGIN.offset(room.size()))));
                double expected = said.get("first_wave").getAsDouble();
                String measured = name + " at " + at + ", " + said.get("mob").getAsString() + ": " + mean
                        + " a wave in " + WAVES + " waves, the kit says " + expected;
                RealmforgeQa.LOGGER.info("[spawner] {}", measured);
                if (!asTheKitSays(mean, expected)) {
                    wrong.add(measured);
                }
            }
            logOut(player);
            QaRooms.clear(level, ORIGIN);
        });
        helper.assertTrue(wrong.isEmpty(), String.join("; ", wrong));
        helper.succeed();
    }

    /**
     * Waits until every chunk of a room finds a marker put into it, and says whether they all do. A chunk that was just
     * loaded or taken back hides its entities from every search until its queued tasks have run, and this test runs
     * within one tick, where nothing else runs them: the waves then counted as 0.0 on a busy machine (RLM-779).
     */
    private static boolean waitUntilOpen(ServerLevel level, BlockPos origin, Vec3i size) {
        AABB room = new AABB(Vec3.atLowerCornerOf(origin), Vec3.atLowerCornerOf(origin.offset(size)));
        List<Marker> probes = ChunkPos.rangeClosed(ChunkPos.containing(origin),
                ChunkPos.containing(origin.offset(size).offset(-1, -1, -1))).map(chunk -> {
                    Marker probe = EntityType.MARKER.create(level, EntitySpawnReason.COMMAND);
                    probe.setPos(Math.max(chunk.getMinBlockX(), origin.getX()) + 0.5, origin.getY() + 1,
                            Math.max(chunk.getMinBlockZ(), origin.getZ()) + 0.5);
                    level.addFreshEntity(probe);
                    return probe;
                }).toList();
        BooleanSupplier open = () -> level.getEntitiesOfClass(Marker.class, room).containsAll(probes);
        long deadline = System.nanoTime() + OPEN_WAIT_NANOS;
        level.getServer().managedBlock(() -> {
            // The server itself runs a chunk source's tasks only while its tick has time left.
            while (!open.getAsBoolean() && level.getChunkSource().pollTask()) {
                // Each call runs one task.
            }
            return open.getAsBoolean() || System.nanoTime() >= deadline;
        });
        boolean opened = open.getAsBoolean();
        probes.forEach(Entity::discard);
        return opened;
    }

    private static boolean asTheKitSays(double mean, double expected) {
        return mean >= LEAST_SHARE * expected && mean <= MOST_SHARE * expected;
    }

    /** The spawners a room's {@code .json} names, with what each one's first wave brings. */
    private static List<JsonObject> spawnersOf(Path file) {
        Path json = file.resolveSibling(file.getFileName().toString().replace(".nbt", ".json"));
        List<JsonObject> found = new ArrayList<>();
        try {
            JsonObject data = JsonParser.parseString(Files.readString(json)).getAsJsonObject();
            if (data.has("spawners")) {
                data.getAsJsonArray("spawners").forEach(spawner -> found.add(spawner.getAsJsonObject()));
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return found;
    }

    /** A creative player in a corner of the lit room: a spawner asks for a player near it, and only skips spectators. */
    private static ServerPlayer playerBeside(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "Spawner", new Vec3(1.5, 1, 1.5));
        player.setGameMode(GameType.CREATIVE);
        return player;
    }

    private static void logOut(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }

    private static int zombies(GameTestHelper helper) {
        return helper.getLevel().getEntitiesOfClass(Zombie.class, helper.getBounds()).size();
    }

    /**
     * How many mobs one wave of the spawner at {@code pos} leaves inside {@code room}, on average over {@link #WAVES}
     * waves, each a first one: its mobs are gone before the next. The waves run one after another within this tick, so
     * no mob moves in between.
     */
    private static double meanWave(ServerLevel level, BlockPos pos, AABB room) {
        SpawnerBlockEntity spawner = (SpawnerBlockEntity) level.getBlockEntity(pos);
        CompoundTag ready = spawner.saveCustomOnly(level.registryAccess());
        ready.putShort("Delay", (short) 0);
        int spawned = 0;
        discardMobs(level, pos);
        for (int wave = 0; wave < WAVES; wave++) {
            try (ProblemReporter.ScopedCollector problems = new ProblemReporter.ScopedCollector(RealmforgeQa.LOGGER)) {
                spawner.loadCustomOnly(TagValueInput.create(problems, level.registryAccess(), ready));
            }
            spawner.getSpawner().serverTick(level, pos);
            spawned += level.getEntitiesOfClass(Mob.class, room).size();
            discardMobs(level, pos);
        }
        return (double) spawned / WAVES;
    }

    private static void discardMobs(ServerLevel level, BlockPos pos) {
        level.getEntitiesOfClass(Mob.class, new AABB(pos).inflate(8)).forEach(Entity::discard);
    }
}
