package io.github.matejkadlec.realmforge.world.compass;

import java.util.ArrayDeque;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.SectionPos;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerChunkCache;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.ScatteredFeaturePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheckResult;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.structures.BuriedTreasurePieces;
import net.minecraft.world.level.levelgen.structure.structures.IglooPieces;
import net.minecraft.world.level.levelgen.structure.structures.OceanRuinPieces;
import net.minecraft.world.level.levelgen.structure.structures.ShipwreckPieces;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The searches the Wayfarer's Compasses run, a few milliseconds of each server tick (architecture 15.7): looking for a
 * rare structure takes many chunks' structure starts, which vanilla's {@code /locate} works out in one tick while the
 * whole server waits. Every player has one search at a time, and the running ones take turns.
 */
public final class CompassSearches {
    /** How far a search looks, in blocks: a little over what a player flies or rides in ten minutes. */
    static final int RADIUS_BLOCKS = 10_000;
    private static final int RADIUS = SectionPos.blockToSectionCoord(RADIUS_BLOCKS);
    /** The time all searches together take of a tick's 50 ms; one step may run over it. */
    private static final long BUDGET_NANOS = TimeUnit.MILLISECONDS.toNanos(5);

    /** A structure found: the place it stands for, the chunk it starts in, and where it is. */
    record Found(Identifier place, ChunkPos chunk, BlockPos position) {
    }

    /** What happens when a search ends: with what it found, or with nothing within the radius. */
    @FunctionalInterface
    interface Ending {
        void accept(ServerPlayer player, Optional<Found> found);
    }

    private record Search(UUID player, ResourceKey<Level> dimension, NearestScan<CompassPlaces.Wanted> scan,
            Set<Long> passedOver, Ending ending) {
    }

    private static final ArrayDeque<Search> SEARCHES = new ArrayDeque<>();

    private CompassSearches() {
    }

    /**
     * Searches {@code player}'s dimension for the nearest of {@code wanted}, in place of the search they had.
     *
     * @param passedOver the chunks whose structures do not count, packed
     */
    static void start(ServerPlayer player, Map<Holder<Structure>, Identifier> wanted, Set<Long> passedOver,
            Ending ending) {
        stop(player);
        ServerLevel level = player.level();
        SEARCHES.addLast(new Search(player.getUUID(), level.dimension(),
                CompassPlaces.scan(level, wanted, player.chunkPosition(), RADIUS), Set.copyOf(passedOver), ending));
    }

    /** Ends {@code player}'s search without a result. */
    static void stop(ServerPlayer player) {
        SEARCHES.removeIf(search -> search.player().equals(player.getUUID()));
    }

    static boolean isSearching(ServerPlayer player) {
        return SEARCHES.stream().anyMatch(search -> search.player().equals(player.getUUID()));
    }

    public static void onServerTick(ServerTickEvent.Post event) {
        long end = System.nanoTime() + BUDGET_NANOS;
        while (!SEARCHES.isEmpty() && System.nanoTime() < end) {
            Search search = SEARCHES.pollFirst();
            ServerPlayer player = event.getServer().getPlayerList().getPlayer(search.player());
            // Whoever left the server or the dimension ends the search with it (WayfarersCompass tells their client).
            if (player == null || !player.level().dimension().equals(search.dimension())) {
                continue;
            }
            Found found = search.scan().step().map(candidate -> check(player.level(), search, candidate)).orElse(null);
            if (found != null || search.scan().finished()) {
                search.ending().accept(player, Optional.ofNullable(found));
            } else {
                SEARCHES.addLast(search);
            }
        }
    }

    public static void onServerStopped(ServerStoppedEvent event) {
        SEARCHES.clear();
    }

    /** The wanted structure that really starts in the chunk, or null. */
    @Nullable
    private static Found check(ServerLevel level, Search search,
            NearestScan.Candidate<CompassPlaces.Wanted> candidate) {
        ChunkPos chunk = new ChunkPos(candidate.x(), candidate.z());
        if (search.passedOver().contains(chunk.pack()) || !level.getWorldBorder().isWithinBounds(chunk)) {
            return null;
        }
        StructureManager structures = level.structureManager();
        for (Map.Entry<Holder<Structure>, Identifier> wanted : candidate.tag().places().entrySet()) {
            Structure structure = wanted.getKey().value();
            if (structures.checkStructurePresence(chunk, structure, candidate.tag().placement(), false)
                    == StructureCheckResult.START_NOT_PRESENT) {
                continue;
            }
            ChunkAccess access = level.getChunk(chunk.x(), chunk.z(), ChunkStatus.STRUCTURE_STARTS);
            StructureStart start = structures.getStartForStructure(SectionPos.bottomOf(access), structure, access);
            if (start != null && start.isValid()) {
                // The first piece is the one the structure grows from: its entrance hall, its well, its meeting point.
                return new Found(wanted.getValue(), chunk, middle(level, start.getPieces().getFirst()));
            }
        }
        return null;
    }

    /**
     * The middle of a piece, at the ground's height for vanilla's pieces that are set onto the ground only as their blocks
     * are placed: until then a shipwreck or an igloo says that it is at y 90.
     */
    private static BlockPos middle(ServerLevel level, StructurePiece piece) {
        BlockPos middle = piece.getBoundingBox().getCenter();
        if (piece instanceof ScatteredFeaturePiece || piece instanceof ShipwreckPieces.ShipwreckPiece
                || piece instanceof OceanRuinPieces.OceanRuinPiece || piece instanceof IglooPieces.IglooPiece
                || piece instanceof BuriedTreasurePieces.BuriedTreasurePiece) {
            ServerChunkCache chunks = level.getChunkSource();
            return middle.atY(chunks.getGenerator().getFirstOccupiedHeight(middle.getX(), middle.getZ(),
                    Heightmap.Types.OCEAN_FLOOR_WG, level, chunks.randomState()));
        }
        return middle;
    }
}
