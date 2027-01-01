package io.github.matejkadlec.realmforge.world.compass;

import java.util.List;
import java.util.Optional;
import java.util.PriorityQueue;

/**
 * Walks through the chunks several structure placements may start a structure in, nearest first, one small step at a time,
 * so a search can spread over ticks (architecture 15.7). Every source is searched ring by ring outward; the rings and
 * the chunks they hold wait in one queue by distance, a ring by the least distance its chunks can have, so a chunk is
 * only given out once no unopened ring of any source can hold a nearer one. That makes the first chunk that turns out to
 * hold a structure the nearest one, whatever the placements' spacings. Pure arithmetic: JUnit compares it with trying
 * every chunk.
 *
 * @param <T> what the caller wants to know of a chunk's source
 */
public final class NearestScan<T> {
    /** Takes the chunks of a ring. */
    @FunctionalInterface
    public interface Chunks {
        void add(int x, int z);
    }

    /** Where one placement may start a structure. */
    public interface Source {
        /** The least distance in chunks, along the farther axis, of ring {@code ring}'s chunks from the middle; -1 past
         *  the last ring. Never less than the ring before. */
        int distance(int ring);

        /** Gives every chunk of ring {@code ring} to {@code chunks}. */
        void open(int ring, Chunks chunks);
    }

    /** A chunk a structure of {@code tag} may start in. */
    public record Candidate<T>(T tag, int x, int z) {
    }

    /** A placement and what the caller calls it. */
    public record Tagged<T>(T tag, Source source) {
    }

    private record Entry<T>(long distance, long order, Tagged<T> tagged, int ring, int x, int z)
            implements Comparable<Entry<T>> {
        private static final int NO_RING = -1;

        @Override
        public int compareTo(Entry<T> other) {
            int byDistance = Long.compare(distance, other.distance);
            return byDistance != 0 ? byDistance : Long.compare(order, other.order);
        }
    }

    private final int middleX;
    private final int middleZ;
    private final long farthest;
    private final PriorityQueue<Entry<T>> queue = new PriorityQueue<>();
    private long order;

    /** Scans {@code sources} round the chunk at {@code middleX}, {@code middleZ}, up to {@code radius} chunks away. */
    public NearestScan(int middleX, int middleZ, int radius, List<Tagged<T>> sources) {
        this.middleX = middleX;
        this.middleZ = middleZ;
        this.farthest = square(radius);
        sources.forEach(source -> addRing(source, 0));
    }

    /** Whether every chunk within the radius was given out. */
    public boolean finished() {
        return queue.isEmpty();
    }

    /** One step: the next nearest chunk, or empty when the step opened a ring instead, or there is nothing left. */
    public Optional<Candidate<T>> step() {
        Entry<T> next = queue.poll();
        if (next == null) {
            return Optional.empty();
        }
        if (next.ring() == Entry.NO_RING) {
            return Optional.of(new Candidate<>(next.tagged().tag(), next.x(), next.z()));
        }
        next.tagged().source().open(next.ring(), (x, z) ->
                add(new Entry<>(square((long) x - middleX) + square((long) z - middleZ), order++, next.tagged(),
                        Entry.NO_RING, x, z)));
        addRing(next.tagged(), next.ring() + 1);
        return Optional.empty();
    }

    private void addRing(Tagged<T> tagged, int ring) {
        int distance = tagged.source().distance(ring);
        if (distance >= 0) {
            add(new Entry<>(square(distance), order++, tagged, ring, 0, 0));
        }
    }

    private void add(Entry<T> entry) {
        if (entry.distance() <= farthest) {
            queue.add(entry);
        }
    }

    private static long square(long value) {
        return value * value;
    }
}
