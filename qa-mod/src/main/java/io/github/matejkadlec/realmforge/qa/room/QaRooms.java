package io.github.matejkadlec.realmforge.qa.room;

import io.github.matejkadlec.realmforge.dungeon.instance.ChestFacing;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotGrid;
import io.github.matejkadlec.realmforge.dungeon.instance.RoomPlacement;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Shows the hand-designed rooms of {@code art/rooms/} in the game and saves one that was changed there (RLM-781). A
 * room stands in the instance dimension, in the void as a dungeon's rooms do, far outside the grid of the plots
 * ({@link PlotGrid}), one at a time: showing a room takes the last one away.
 *
 * <p>The cells a dungeon fills later hold a stand-in, so the room looks as it will be played: a chest for the
 * {@code chest} and {@code reward} markers, turned as in a run ({@link ChestFacing}), the Gatewright Altar for the
 * {@code altar}, the Dungeon Exit for the {@code exit}, and nothing for the others. A template shown by
 * itself ({@code art/rooms/templates/}) holds a marker on every spot it
 * keeps for a dungeon, which shows as what may stand there: a chest, a barrel, a spawner that spawns nothing, or a pot
 * for a prop (RLM-816). A room with chance tables of its own for its chests and barrels shows one draw of them, another
 * each time (RLM-1052). Saving puts the markers, the doorway's jigsaw and the dropped containers back first.
 */
public final class QaRooms {
    /** Where a shown room's lowest corner lies. */
    public static final BlockPos ORIGIN = new BlockPos(-4096, PlotGrid.BASE_Y, -4096);
    /** The largest room, a structure block's box; what a room leaves behind is cleared this wide. */
    private static final int MAX_SIZE = 48;
    /** Chunks from the one in the largest room's middle to its edges, with the layer round it that is cleared too. */
    private static final int ROOM_CHUNKS = 2;
    /** Places blocks as they are: no neighbour updates, no drops, nothing spilled from a container taken away. */
    private static final int QUIET = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_SUPPRESS_DROPS
            | Block.UPDATE_SKIP_BLOCK_ENTITY_SIDEEFFECTS;
    private static final BlockState AIR = Blocks.AIR.defaultBlockState();
    private static final Map<String, Identifier> STAND_INS = Map.of(
            "chest", Identifier.withDefaultNamespace("chest"),
            "reward", Identifier.withDefaultNamespace("chest"),
            "altar", Identifier.fromNamespaceAndPath("realmforge", "gatewright_altar"),
            "exit", Identifier.fromNamespaceAndPath("realmforge", "dungeon_exit"),
            "spot_chest", Identifier.withDefaultNamespace("chest"),
            "spot_barrel", Identifier.withDefaultNamespace("barrel"),
            // Without an entity type it stays an empty cage (BaseSpawner#serverTick).
            "spot_spawner", Identifier.withDefaultNamespace("spawner"),
            "spot_prop", Identifier.withDefaultNamespace("decorated_pot"));

    /** How a room is shown. */
    public enum Mode {
        /** As it will be played: a stand-in for every marker. */
        PLAYED,
        /** As its template is: structure blocks and the jigsaw, to move a marker. */
        MARKERS,
        /** As played, without its ceiling, for the view from above. */
        OPEN
    }

    /**
     * The room a server shows, and how.
     *
     * @param rebuilt whether {@code room} is not the one that was placed: after a restart it is read from its file, which
     *                was built anew since. Its markers and its size say nothing about what stands there then.
     * @param dropped the chests and barrels the room is shown without, each with the block in its place
     */
    public record Shown(QaRoom room, Mode mode, boolean rebuilt, List<RoomPlacement.Swap> dropped) {
    }

    /** Where a player was before they looked at rooms. */
    private record Before(ServerLevel level, Vec3 pos, float yaw, float pitch, GameType gameMode) {
    }

    private static final Map<ServerPlayer, Before> BEFORE = new WeakHashMap<>();

    private QaRooms() {
    }

    /** The room that stands where rooms are shown, also since before the last restart. */
    public static Optional<Shown> shown(ServerLevel level) {
        return Optional.ofNullable(level.getDataStorage().get(ShownRoom.TYPE)).flatMap(ShownRoom::shown);
    }

    /** {@link #show(ServerLevel, QaRoom, Mode, RandomSource)} with another draw each time. */
    public static void show(ServerLevel level, QaRoom room, Mode mode) {
        show(level, room, mode, level.getRandom());
    }

    /**
     * Places a room anew where rooms are shown, in place of the last one and of whatever was changed in it. Of the chests
     * and barrels a room draws from by its own chance tables, it keeps what {@code random} draws, as a run does; with its
     * markers it shows them all.
     */
    public static void show(ServerLevel level, QaRoom room, Mode mode, RandomSource random) {
        clear(level, ORIGIN);
        place(level, room, ORIGIN);
        List<RoomPlacement.Swap> dropped = mode == Mode.MARKERS ? List.of() : room.containers().draw(random);
        if (mode != Mode.MARKERS) {
            putStandIns(level, room, ORIGIN);
            drop(level, dropped);
        }
        if (mode == Mode.OPEN) {
            for (BlockPos pos : BlockPos.betweenClosed(ORIGIN.above(room.openFrom()),
                    ORIGIN.offset(room.size()).offset(-1, -1, -1))) {
                level.setBlock(pos, AIR, QUIET);
            }
        }
        // Nobody steps out of a doorway into the void.
        room.doors().forEach(door -> door.cells().forEach(pos ->
                level.setBlock(ORIGIN.offset(pos).relative(door.side()), Blocks.BARRIER.defaultBlockState(), QUIET)));
        level.getDataStorage().set(ShownRoom.TYPE, new ShownRoom(new Shown(room, mode, false, dropped)));
    }

    private static void drop(ServerLevel level, List<RoomPlacement.Swap> dropped) {
        dropped.forEach(swap -> level.setBlock(ORIGIN.offset(swap.pos()), swap.state(), QUIET));
    }

    /** Places a room's template as it is, its markers and jigsaws included. */
    public static void place(ServerLevel level, QaRoom room, BlockPos origin) {
        // The states are placed as the kit wrote them: GameTests hold them to what the game itself would join.
        room.template().placeInWorld(level, origin, origin, new StructurePlaceSettings().setKnownShape(true),
                level.getRandom(), QUIET);
    }

    /**
     * Loads the chunks of a room at {@code origin} with their entities. Asking for a block loads its chunk at once, but
     * its entities join the level later, so a room nobody stands in would be saved or cleared without them.
     */
    private static void load(ServerLevel level, BlockPos origin) {
        ChunkPos middle = ChunkPos.containing(origin.offset(MAX_SIZE / 2, 0, MAX_SIZE / 2));
        ChunkPos.rangeClosed(middle, ROOM_CHUNKS).forEach(chunk -> level.getChunk(chunk.x(), chunk.z()));
        level.waitForEntities(middle, ROOM_CHUNKS);
    }

    /** Takes away whatever a room left at {@code origin}. */
    public static void clear(ServerLevel level, BlockPos origin) {
        load(level, origin);
        for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-1, -1, -1),
                origin.offset(MAX_SIZE, MAX_SIZE, MAX_SIZE))) {
            if (!level.getBlockState(pos).isAir()) {
                level.setBlock(pos, AIR, QUIET);
            }
        }
        for (Entity entity : level.getEntitiesOfClass(Entity.class, AABB.encapsulatingFullBlocks(origin,
                origin.offset(MAX_SIZE, MAX_SIZE, MAX_SIZE)), entity -> !(entity instanceof Player))) {
            entity.discard();
        }
    }

    private static List<StructureTemplate.StructureBlockInfo> placeholders(QaRoom room, BlockPos origin) {
        List<StructureTemplate.StructureBlockInfo> found = new ArrayList<>();
        for (Block block : List.of(Blocks.STRUCTURE_BLOCK, Blocks.JIGSAW)) {
            found.addAll(room.template().filterBlocks(origin, new StructurePlaceSettings(), block));
        }
        return found;
    }

    /** Puts a stand-in into every marker's cell of a room placed at {@code origin}, and air into its jigsaws'. */
    public static void putStandIns(ServerLevel level, QaRoom room, BlockPos origin) {
        BoundingBox box = BoundingBox.fromCorners(origin, origin.offset(room.size()).offset(-1, -1, -1));
        List<BlockPos> chests = new ArrayList<>();
        for (StructureTemplate.StructureBlockInfo info : placeholders(room, origin)) {
            String marker = info.nbt() == null ? "" : info.nbt().getStringOr("metadata", "");
            Identifier block = STAND_INS.get(marker);
            BlockState state = block == null ? AIR : BuiltInRegistries.BLOCK.getValue(block).defaultBlockState();
            level.setBlock(info.pos(), state, QUIET);
            if (state.is(Blocks.CHEST)) {
                chests.add(info.pos());
            }
        }
        // Once every stand-in is in place: a marker still standing beside a chest would look like a wall to it.
        for (BlockPos pos : chests) {
            level.setBlock(pos, level.getBlockState(pos).setValue(ChestBlock.FACING,
                    ChestFacing.towardsMiddle(level, pos, box)), QUIET);
        }
    }

    /**
     * Saves the shown room as it stands to {@code <world>/generated/realmforge_qa/structure/room/<name>.nbt}, where
     * {@code rf rooms adopt} takes it from. A room shown with stand-ins gets its markers and its jigsaw back for the
     * save, each in the cell the script gave it, and every dropped chest and barrel whose place is as the draw left it; so a room whose file was built anew since ({@link Shown#rebuilt}) must
     * not be saved.
     */
    public static boolean save(ServerLevel level, Shown shown) {
        QaRoom room = shown.room();
        load(level, ORIGIN);
        // Where somebody built in the place of a dropped one, what they built counts.
        List<RoomPlacement.Swap> dropped = shown.dropped().stream()
                .filter(swap -> level.getBlockState(ORIGIN.offset(swap.pos())) == swap.state()).toList();
        if (shown.mode() == Mode.PLAYED) {
            List<BlockPos> cells = new ArrayList<>();
            placeholders(room, ORIGIN).forEach(info -> cells.add(info.pos()));
            dropped.forEach(swap -> cells.add(ORIGIN.offset(swap.pos())));
            StructurePlaceSettings settings = new StructurePlaceSettings().setKnownShape(true).setIgnoreEntities(true);
            for (BlockPos cell : cells) {
                room.template().placeInWorld(level, ORIGIN, ORIGIN, settings.copy()
                        .setBoundingBox(new BoundingBox(cell)),
                        level.getRandom(), QUIET);
            }
        }
        // What the room's spawners brought is no part of it.
        level.getEntitiesOfClass(Mob.class, AABB.encapsulatingFullBlocks(ORIGIN, ORIGIN.offset(room.size())))
                .forEach(Entity::discard);
        Identifier id = Identifier.fromNamespaceAndPath(RealmforgeQa.MOD_ID, "room/" + room.name());
        var manager = level.getServer().getStructureManager();
        StructureTemplate template = manager.getOrCreate(id);
        template.fillFromWorld(level, ORIGIN, room.size(), true, List.of());
        boolean saved = manager.save(id);
        if (shown.mode() == Mode.PLAYED) {
            putStandIns(level, room, ORIGIN);
            drop(level, dropped);
        }
        return saved;
    }

    /** Puts a player into the doorway of the shown room in creative mode, looking in. */
    public static void enter(ServerPlayer player, ServerLevel level, QaRoom room) {
        if (player.level() != level) {
            BEFORE.put(player, new Before(player.level(), player.position(), player.getYRot(), player.getXRot(),
                    player.gameMode()));
        }
        Vec3 feet = room.door().map(door -> Vec3.atBottomCenterOf(ORIGIN.offset(door.pos()))).orElseGet(
                () -> Vec3.atBottomCenterOf(ORIGIN.offset(room.size().getX() / 2, 1, room.size().getZ() / 2)));
        float yaw = room.door().map(door -> door.side().getOpposite().toYRot()).orElse(180f);
        player.setGameMode(GameType.CREATIVE);
        player.teleportTo(level, feet.x, feet.y, feet.z, Set.of(), yaw, 0, true);
    }

    /** Sends a player back to where they were before they looked at rooms, or to the world's spawn. */
    public static void leave(ServerPlayer player) {
        Before before = BEFORE.remove(player);
        if (before == null) {
            ServerLevel overworld = player.level().getServer().overworld();
            Vec3 spawn = Vec3.atBottomCenterOf(overworld.getRespawnData().pos());
            player.teleportTo(overworld, spawn.x, spawn.y, spawn.z, Set.of(), 0, 0, true);
            return;
        }
        player.teleportTo(before.level(), before.pos().x, before.pos().y, before.pos().z, Set.of(), before.yaw(),
                before.pitch(), true);
        player.setGameMode(before.gameMode());
    }

    /** The level rooms are shown in. */
    public static Optional<ServerLevel> level(Level any) {
        MinecraftServer server = any.getServer();
        return server == null ? Optional.empty() : Optional.ofNullable(InstanceDimension.level(server));
    }
}
