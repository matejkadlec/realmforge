package io.github.matejkadlec.realmforge.world.compass;

import net.minecraft.world.level.ChunkPos;

/**
 * A {@link NearestScan.Source} for a placement that tries one chunk in every square cell of a grid: ring 0 is the cell
 * the middle lies in, ring 1 the eight round it, and so on.
 */
public final class GridSource implements NearestScan.Source {
    /** The one chunk of a cell a structure may start in. */
    @FunctionalInterface
    public interface ChunkOfCell {
        /** That chunk, for the cell whose first chunk is at {@code x}, {@code z}. */
        ChunkPos at(int x, int z);
    }

    /** Whether a structure may start in a chunk. */
    @FunctionalInterface
    public interface Test {
        boolean test(int x, int z);
    }

    private final int cellX;
    private final int cellZ;
    private final int spacing;
    private final ChunkOfCell chunkOfCell;
    private final Test test;

    /** A grid of cells {@code spacing} chunks wide, scanned round the chunk at {@code middleX}, {@code middleZ}. */
    public GridSource(int middleX, int middleZ, int spacing, ChunkOfCell chunkOfCell, Test test) {
        this.cellX = Math.floorDiv(middleX, spacing);
        this.cellZ = Math.floorDiv(middleZ, spacing);
        this.spacing = spacing;
        this.chunkOfCell = chunkOfCell;
        this.test = test;
    }

    /** Every chunk is a cell of its own: for a placement that says nothing of its grid. */
    public static GridSource everyChunk(int middleX, int middleZ, Test test) {
        return new GridSource(middleX, middleZ, 1, ChunkPos::new, test);
    }

    @Override
    public int distance(int ring) {
        return ring == 0 ? 0 : (ring - 1) * spacing + 1;
    }

    @Override
    public void open(int ring, NearestScan.Chunks chunks) {
        for (int dx = -ring; dx <= ring; dx++) {
            boolean side = Math.abs(dx) == ring;
            for (int dz = -ring; dz <= ring; dz += side || ring == 0 ? 1 : 2 * ring) {
                ChunkPos chunk = chunkOfCell.at((cellX + dx) * spacing, (cellZ + dz) * spacing);
                if (test.test(chunk.x(), chunk.z())) {
                    chunks.add(chunk.x(), chunk.z());
                }
            }
        }
    }
}
