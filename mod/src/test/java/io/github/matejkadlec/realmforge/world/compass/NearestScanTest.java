package io.github.matejkadlec.realmforge.world.compass;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.github.matejkadlec.realmforge.world.compass.NearestScan.Candidate;
import io.github.matejkadlec.realmforge.world.compass.NearestScan.Tagged;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;
import net.minecraft.world.level.ChunkPos;
import org.junit.jupiter.api.Test;

/** RLM-319: the Wayfarer's Compass tries the chunks structures may start in, nearest first. */
class NearestScanTest {
    private static final int RADIUS = 60;

    /** One chunk per cell, anywhere in it, as a random spread's. */
    private static ChunkPos inCell(int x, int z, int spacing, long seed) {
        Random random = new Random(seed * 31 + x * 341873128712L + z * 132897987541L);
        return new ChunkPos(x + random.nextInt(spacing), z + random.nextInt(spacing));
    }

    private static List<Candidate<String>> all(NearestScan<String> scan) {
        List<Candidate<String>> found = new ArrayList<>();
        while (!scan.finished()) {
            scan.step().ifPresent(found::add);
        }
        return found;
    }

    private static double distance(Candidate<String> candidate, int x, int z) {
        return Math.hypot(candidate.x() - x, candidate.z() - z);
    }

    /** Three grids of unlike spacings from several middles: every chunk of theirs in the radius, each once, in order. */
    @Test
    void itGivesEveryChunkWithinTheRadiusNearestFirst() {
        for (int[] middle : new int[][] {{0, 0}, {-1, 17}, {1003, -2047}, {-33, -34}}) {
            List<Tagged<String>> sources = new ArrayList<>();
            Set<Candidate<String>> expected = new HashSet<>();
            for (int spacing : new int[] {1, 7, 34}) {
                String tag = "every " + spacing;
                GridSource.Test test = (x, z) -> spacing > 1 || Math.floorMod(x * 7 + z * 13, 29) == 0;
                sources.add(new Tagged<>(tag, new GridSource(middle[0], middle[1], spacing,
                        (x, z) -> inCell(x, z, spacing, spacing), test)));
                for (int x = middle[0] - 2 * RADIUS; x <= middle[0] + 2 * RADIUS; x++) {
                    for (int z = middle[1] - 2 * RADIUS; z <= middle[1] + 2 * RADIUS; z++) {
                        ChunkPos chunk = inCell(Math.floorDiv(x, spacing) * spacing,
                                Math.floorDiv(z, spacing) * spacing, spacing, spacing);
                        Candidate<String> candidate = new Candidate<>(tag, x, z);
                        if (chunk.x() == x && chunk.z() == z && test.test(x, z)
                                && distance(candidate, middle[0], middle[1]) <= RADIUS) {
                            expected.add(candidate);
                        }
                    }
                }
            }
            List<Candidate<String>> found = all(new NearestScan<>(middle[0], middle[1], RADIUS, sources));
            assertEquals(expected.size(), found.size(), "each chunk once");
            assertEquals(expected, new HashSet<>(found));
            for (int i = 1; i < found.size(); i++) {
                assertTrue(distance(found.get(i - 1), middle[0], middle[1])
                        <= distance(found.get(i), middle[0], middle[1]), "nearest first, at " + i);
            }
        }
    }

    @Test
    void withoutASourceItIsFinishedAtOnce() {
        NearestScan<String> scan = new NearestScan<>(0, 0, RADIUS, List.of());
        assertTrue(scan.finished());
        assertTrue(scan.step().isEmpty());
    }
}
