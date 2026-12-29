package io.github.matejkadlec.realmforge.client.render;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.github.matejkadlec.realmforge.client.animation.SwungTool;
import java.util.List;
import net.minecraft.world.phys.Vec3;
import org.junit.jupiter.api.Test;

class SwingPathTest {
    /** A swing that hits on tick 5 strikes from tick 2 to tick 7. */
    private static final int HIT_TICK = 5;

    @Test
    void aTicksParticlesLieInTwoLinesUpToWhereTheToolIsNow() {
        List<Vec3> points = SwingPath.points(at(4), at(5), HIT_TICK, 6);
        assertEquals(6, points.size());
        for (int n = 0; n < 6; n++) {
            assertClose(new Vec3(4 + (n / 2 + 1) / 3.0, n % 2 == 0 ? 2 : 1, 0), points.get(n));
        }
    }

    @Test
    void anOddCountStillEndsAtTheTool() {
        List<Vec3> points = SwingPath.points(at(4), at(5), HIT_TICK, 3);
        assertEquals(3, points.size());
        assertClose(new Vec3(4.5, 2, 0), points.get(0));
        assertClose(new Vec3(4.5, 1, 0), points.get(1));
        assertClose(new Vec3(5, 2, 0), points.get(2));
    }

    @Test
    void theWindUpAndTheEaseBackLeaveNoTrail() {
        assertTrue(SwingPath.points(at(0.5F), at(1.5F), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.points(at(7), at(8), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.points(at(8.5F), at(9.5F), HIT_TICK, 6).isEmpty());
    }

    @Test
    void aTickAcrossTheStrikesStartOrEndKeepsItsPartInside() {
        SwingPath.points(at(1.5F), at(2.5F), HIT_TICK, 6).forEach(point -> assertTrue(point.x > 2, point::toString));
        SwingPath.points(at(6.5F), at(7.5F), HIT_TICK, 6).forEach(point -> assertTrue(point.x < 7.01, point::toString));
        assertEquals(6, SwingPath.points(at(6.5F), at(7.5F), HIT_TICK, 6).size());
    }

    @Test
    void aToolNotDrawnAgainOrStartedAnewLeavesNoTrail() {
        assertTrue(SwingPath.points(at(4), at(4), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.points(at(6), at(3), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.points(at(4), at(5), HIT_TICK, 0).isEmpty());
    }

    /** A tool that moves one block along x per tick, its inner end at y 1 and its outer end at y 2. */
    private static SwungTool at(float ticks) {
        return new SwungTool(ticks, new Vec3(ticks, 1, 0), new Vec3(ticks, 2, 0));
    }

    private static void assertClose(Vec3 expected, Vec3 actual) {
        assertEquals(0, expected.distanceTo(actual), 1e-5, () -> expected + " but was " + actual);
    }
}
