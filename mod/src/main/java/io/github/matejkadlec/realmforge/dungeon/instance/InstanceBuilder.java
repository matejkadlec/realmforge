package io.github.matejkadlec.realmforge.dungeon.instance;

import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import io.github.matejkadlec.realmforge.loot.LootContainers;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.StructureMode;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.BlockIgnoreProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.JigsawReplacementProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.AABB;
import org.slf4j.Logger;

/**
 * Runs single {@link PlotWork.Unit}s against the instance level: placing room slices and clearing old blocks. It also
 * reads a room's data markers, which it never places.
 */
final class InstanceBuilder {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** Structure blocks and world generation place templates with the same flag. */
    private static final int PLACE_FLAGS = Block.UPDATE_CLIENTS;
    /**
     * Clearing removes everything nearby anyway, so neighbours get no shape updates (no popping torches), and block
     * entities go without their removal side effects: a container vanishes with its items instead of dropping them.
     */
    private static final int CLEAR_FLAGS =
            Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_SKIP_BLOCK_ENTITY_SIDEEFFECTS;

    private InstanceBuilder() {
    }

    /** Runs one unit of work on the plot and returns how many blocks it cleared. */
    static long run(ServerLevel level, Plot plot, PlotWork.Unit unit) {
        return switch (unit) {
            case PlotWork.DiscardEntities discard -> {
                discardEntities(level, discard.area());
                yield 0;
            }
            case PlotWork.Clear clear -> clear(level, clear.slice());
            case PlotWork.Place place -> {
                place(level, plot, place);
                yield 0;
            }
        };
    }

    /**
     * Whether every chunk the unit touches is loaded, and, for placing or removing entities, their entities too. Work
     * waits for chunks that are still loading, after a restart for example, instead of loading them on the main
     * thread. A chunk's blocks load before the entity manager makes its entity sections accessible, so a room placed
     * in between would add its item frames hidden, out of every entity query, until the chunk's status catches up
     * (RLM-483); placing waits for the entities as removing does. A plot holds a chunk only once both have loaded
     * ({@code InstanceManager#holdChunks}), so this waits only for chunks that a restart is loading again.
     */
    static boolean ready(ServerLevel level, PlotWork.Unit unit) {
        BoundingBox box = switch (unit) {
            case PlotWork.DiscardEntities discard -> discard.area();
            case PlotWork.Clear clear -> clear.slice();
            case PlotWork.Place place -> place.slice();
        };
        for (long chunk : PlotWork.chunks(List.of(box))) {
            if (level.getChunkSource().getChunkNow(ChunkPos.getX(chunk), ChunkPos.getZ(chunk)) == null) {
                return false;
            }
            if (!(unit instanceof PlotWork.Clear) && !level.areEntitiesLoaded(chunk)) {
                return false;
            }
        }
        return true;
    }

    /**
     * The settings a room is placed with; its box and its markers come from the same settings. Its jigsaw blocks
     * (connectors) become their final state, as in vanilla's jigsaw structures, and its data markers are left out, as
     * vanilla's pool elements leave them out. Its entities (the paintings and item frames an import keeps, such as the
     * framed flowers a combination lock's comparators read) come with it: each slice places those whose block lies
     * in it, so each once (RLM-362), with the block it hangs at moved along ({@link AttachedEntityProcessor}). The
     * plot's chunks do not tick entities while it is built, so a frame placed before the wall it hangs on stays. The
     * containers its dungeon's chance tables dropped become the blocks they leave behind (RLM-365), and those that
     * stay become loot containers with the room's loot table (RLM-290).
     */
    static StructurePlaceSettings settings(RoomPlacement room) {
        // Rooms are built with correct block shapes, so placing skips the neighbour shape pass.
        StructurePlaceSettings settings = new StructurePlaceSettings().setRotation(room.rotation())
                .setIgnoreEntities(false).setKnownShape(true).addProcessor(BlockIgnoreProcessor.STRUCTURE_BLOCK)
                .addProcessor(JigsawReplacementProcessor.INSTANCE).addProcessor(AttachedEntityProcessor.INSTANCE);
        if (!room.swaps().isEmpty()) {
            settings.addProcessor(new BlockSwapProcessor(room.swaps()));
        }
        room.containerLoot().ifPresent(table -> settings.addProcessor(new LootContainerProcessor(table)));
        return settings;
    }

    /**
     * The settings a set piece is placed with (RLM-282): mirrored and turned as the run drew it, with its entities
     * (item frames and the like, as for a room), the variants the run drew as swaps, and its chests and barrels as
     * loot containers. A piece keeps the block shapes it was saved with, like a room: a neighbour shape pass on a
     * piece cut by a chunk border would pop what hangs on the half not placed yet.
     */
    static StructurePlaceSettings settings(PiecePlacement piece) {
        StructurePlaceSettings settings = new StructurePlaceSettings().setRotation(piece.rotation())
                .setMirror(piece.mirror()).setIgnoreEntities(false).setKnownShape(true)
                .addProcessor(BlockIgnoreProcessor.STRUCTURE_BLOCK).addProcessor(AttachedEntityProcessor.INSTANCE);
        if (!piece.swaps().isEmpty()) {
            settings.addProcessor(new BlockSwapProcessor(piece.swaps()));
        }
        piece.containerLoot().ifPresent(table -> settings.addProcessor(new LootContainerProcessor(table)));
        return settings;
    }

    /**
     * The data markers of room {@code index} as it is placed, positions relative to the plot's origin: its structure
     * blocks in data mode, read the way vanilla's {@code SinglePoolElement#getDataMarkers} reads them. A marker whose
     * name is unknown is logged and left out; content validation refuses those. So is a {@code chest} or {@code reward}
     * marker among the room's swaps: a spot the run dropped (RLM-736), which stays air.
     */
    static List<DataMarker> markers(StructureTemplate template, int index, RoomPlacement room) {
        List<DataMarker> markers = new ArrayList<>();
        Set<BlockPos> swapped = room.swaps().stream().map(swap -> StructureTemplate
                .transform(swap.pos(), Mirror.NONE, room.rotation(), BlockPos.ZERO).offset(room.offset()))
                .collect(Collectors.toSet());
        // Deprecated, but vanilla's StructureBlockEntity writes and reads "mode" with it, and StructureMode has no other.
        @SuppressWarnings("deprecation")
        Codec<StructureMode> modeCodec = StructureMode.LEGACY_CODEC;
        for (StructureTemplate.StructureBlockInfo info
                : template.filterBlocks(room.offset(), settings(room), Blocks.STRUCTURE_BLOCK)) {
            CompoundTag data = info.nbt();
            if (data == null || data.read("mode", modeCodec).orElse(null) != StructureMode.DATA) {
                continue;
            }
            String name = data.getStringOr("metadata", "");
            Optional<DataMarker.Kind> kind = DataMarker.Kind.byName(name);
            if (kind.isPresent()) {
                if (kind.get().isChest() && swapped.contains(info.pos())) {
                    continue;
                }
                markers.add(new DataMarker(kind.get(), index, info.pos()));
            } else {
                LOGGER.warn("Room {} has a data marker named '{}' at {}, which is no marker; ignoring it",
                        room.template(), name, info.pos().toShortString());
            }
        }
        return markers;
    }

    /**
     * Puts a chest at every {@code chest} and {@code reward} marker the run kept (RLM-736): a loot container with its
     * room's loot table, as the chests of the room's template become, but the one at the {@code reward} marker of the
     * room that ends the run with the dungeon type's reward table, if it has one (RLM-744). They are turned towards
     * the room's middle ({@link ChestFacing}). It runs once the plot's blocks are in place, and turns the chests once
     * all of them are, since a chest's side beside another one cannot be opened. A room without a loot table gets
     * none: no container in a dungeon is empty (ADR 0041), and validation refuses a dungeon type with such a room.
     */
    static void placeChests(ServerLevel level, Plot plot) {
        InstanceLayout layout = plot.layout().orElseThrow();
        Map<BlockPos, BoundingBox> chests = new LinkedHashMap<>();
        for (DataMarker marker : plot.markers()) {
            Optional<ResourceKey<LootTable>> table = layout.ending()
                    .filter(ending -> marker.kind() == DataMarker.Kind.REWARD && ending.room() == marker.room())
                    .flatMap(InstanceLayout.Ending::reward)
                    .or(() -> layout.rooms().get(marker.room()).containerLoot());
            if (marker.kind().isChest() && table.isPresent()) {
                BlockPos pos = plot.origin().offset(marker.pos());
                LootContainers.place(level, pos, Blocks.CHEST.defaultBlockState(), table.get(), 0L);
                chests.put(pos, plot.rooms().get(marker.room()));
            }
        }
        chests.forEach((pos, room) -> level.setBlock(pos, level.getBlockState(pos).setValue(
                BlockStateProperties.HORIZONTAL_FACING, ChestFacing.towardsMiddle(level, pos, room)), PLACE_FLAGS));
    }

    /** Puts the altar that calls the run's boss into its lair, if a player calls it (RLM-741, {@link BossLair}). */
    static void placeAltar(ServerLevel level, Plot plot) {
        BossLair.placeAltar(level, plot, PLACE_FLAGS);
    }

    static StructureTemplate template(ServerLevel level, RoomPlacement room) {
        return level.getStructureManager().get(room.template())
                .orElseThrow(() -> new IllegalArgumentException("unknown room template " + room.template()));
    }

    static StructureTemplate template(ServerLevel level, PiecePlacement piece) {
        return level.getStructureManager().get(piece.template())
                .orElseThrow(() -> new IllegalArgumentException("unknown set piece template " + piece.template()));
    }

    /**
     * Places the part of a room inside the unit's slice, then the part of each of the room's set pieces inside it: a
     * piece stands in its room's box, so every block of it lies in one slice of the room and is placed once, over the
     * air the room left for it.
     */
    private static void place(ServerLevel level, Plot plot, PlotWork.Place unit) {
        RoomPlacement room = plot.layout().orElseThrow().rooms().get(unit.room());
        BlockPos pos = plot.origin().offset(room.offset());
        StructurePlaceSettings settings = settings(room).setBoundingBox(unit.slice());
        RandomSource random = RandomSource.create((long) plot.id() << 16 ^ unit.room());
        template(level, room).placeInWorld(level, pos, pos, settings, random, PLACE_FLAGS);
        for (PiecePlacement piece : room.pieces()) {
            BlockPos at = plot.origin().offset(piece.offset());
            template(level, piece).placeInWorld(level, at, at, settings(piece).setBoundingBox(unit.slice()), random,
                    PLACE_FLAGS);
        }
    }

    private static long clear(ServerLevel level, BoundingBox slice) {
        long cleared = 0;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        BlockState air = Blocks.AIR.defaultBlockState();
        for (int y = slice.maxY(); y >= slice.minY(); y--) {
            for (int z = slice.minZ(); z <= slice.maxZ(); z++) {
                for (int x = slice.minX(); x <= slice.maxX(); x++) {
                    pos.set(x, y, z);
                    BlockState state = level.getBlockState(pos);
                    if (state.isAir()) {
                        continue;
                    }
                    level.setBlock(pos, air, CLEAR_FLAGS);
                    cleared++;
                }
            }
        }
        return cleared;
    }

    private static void discardEntities(ServerLevel level, BoundingBox area) {
        for (Entity entity : level.getEntities((Entity) null, AABB.of(area), entity -> !(entity instanceof Player))) {
            entity.discard();
        }
    }
}
