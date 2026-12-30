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
    void aTicksStreaksLieEndToEndInTwoLinesUpToWhereTheToolIsNow() {
        List<SwingPath.Streak> streaks = SwingPath.streaks(at(4), at(5), HIT_TICK, 6);
        assertEquals(6, streaks.size());
        for (int n = 0; n < 6; n++) {
            assertClose(new Vec3(4 + (n / 2 + 0.5) / 3, n % 2 == 0 ? 2 : 1, 0), streaks.get(n).at());
            assertClose(new Vec3(1, 0, 0), streaks.get(n).along());
        }
    }

    @Test
    void anOddCountGivesTheOuterLineOneMore() {
        List<SwingPath.Streak> streaks = SwingPath.streaks(at(4), at(5), HIT_TICK, 3);
        assertEquals(3, streaks.size());
        assertClose(new Vec3(4.25, 2, 0), streaks.get(0).at());
        assertClose(new Vec3(4.25, 1, 0), streaks.get(1).at());
        assertClose(new Vec3(4.75, 2, 0), streaks.get(2).at());
    }

    @Test
    void theWindUpAndTheEaseBackLeaveNoTrail() {
        assertTrue(SwingPath.streaks(at(0.5F), at(1.5F), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.streaks(at(7), at(8), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.streaks(at(8.5F), at(9.5F), HIT_TICK, 6).isEmpty());
    }

    @Test
    void aTickAcrossTheStrikesStartOrEndKeepsItsPartInside() {
        SwingPath.streaks(at(1.5F), at(2.5F), HIT_TICK, 6).forEach(
                streak -> assertTrue(streak.at().x > 2, streak::toString));
        SwingPath.streaks(at(6.5F), at(7.5F), HIT_TICK, 6).forEach(
                streak -> assertTrue(streak.at().x < 7.01, streak::toString));
        assertEquals(6, SwingPath.streaks(at(6.5F), at(7.5F), HIT_TICK, 6).size());
    }

    @Test
    void aSwingThatDidNotGoOnOrStartedAnewLeavesNoTrail() {
        assertTrue(SwingPath.streaks(at(4), at(4), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.streaks(at(6), at(3), HIT_TICK, 6).isEmpty());
        assertTrue(SwingPath.streaks(at(4), at(5), HIT_TICK, 0).isEmpty());
    }

    @Test
    void aToolThatHoldsStillLeavesNoStreaks() {
        SwungTool held = new SwungTool(5, new Vec3(4.05, 1, 0), new Vec3(5, 2, 0));
        List<SwingPath.Streak> streaks = SwingPath.streaks(at(4), held, HIT_TICK, 6);
        // Its inner end barely moved, its outer end went a block.
        assertEquals(3, streaks.size());
        streaks.forEach(streak -> assertEquals(2, streak.at().y, 1e-5));
    }

    /** A tool that moves one block along x per tick, its inner end at y 1 and its outer end at y 2. */
    private static SwungTool at(float ticks) {
        return new SwungTool(ticks, new Vec3(ticks, 1, 0), new Vec3(ticks, 2, 0));
    }

    private static void assertClose(Vec3 expected, Vec3 actual) {
        assertEquals(0, expected.distanceTo(actual), 1e-5, () -> expected + " but was " + actual);
    }
}
