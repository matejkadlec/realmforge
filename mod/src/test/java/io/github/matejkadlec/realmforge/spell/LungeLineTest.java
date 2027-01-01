package io.github.matejkadlec.realmforge.spell;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import net.minecraft.world.phys.Vec3;
import org.junit.jupiter.api.Test;

/** The line a lunge goes along and the points that mark it (RLM-932). */
class LungeLineTest {
    private static final double CLOSE = 1e-9;
    private static final Vec3 EAST = new Vec3(1, 0, 0);

    private static void assertPoint(double x, double y, double z, Vec3 point) {
        assertEquals(x, point.x, CLOSE, "x of " + point);
        assertEquals(y, point.y, CLOSE, "y of " + point);
        assertEquals(z, point.z, CLOSE, "z of " + point);
    }

    @Test
    void itIsMarkedEveryHalfBlockThroughTheAimedPointToTheEndOfTheOvershoot() {
        LungeLine line = LungeLine.of(new Vec3(1, 64, 2), new Vec3(1, 64, 5), 1, EAST);
        assertEquals(4, line.length(), CLOSE);
        List<Vec3> points = line.points();
        assertEquals(9, points.size());
        for (int i = 0; i < points.size(); i++) {
            assertPoint(1, 64, 2 + i * 0.5, points.get(i));
        }
    }

    @Test
    void aLineThatIsNoWholeNumberOfHalfBlocksStillEndsInAPoint() {
        List<Vec3> points = LungeLine.of(Vec3.ZERO, new Vec3(1.2, 0, 0), 0, EAST).points();
        assertEquals(4, points.size());
        assertPoint(1, 0, 0, points.get(2));
        assertPoint(1.2, 0, 0, points.get(3));
    }

    @Test
    void itsLengthIsMeasuredAcrossTheGround() {
        LungeLine line = LungeLine.of(new Vec3(0, 64, 0), new Vec3(3, 60, 4), 5, EAST);
        assertEquals(10, line.length(), CLOSE);
        assertPoint(6, 60, 8, line.end());
    }

    @Test
    void itsHeightGoesEvenlyToTheAimedPointsAndStaysThereBeyondIt() {
        LungeLine line = LungeLine.of(new Vec3(0, 64, 0), new Vec3(4, 62, 0), 4, EAST);
        assertPoint(2, 63, 0, line.at(2));
        assertPoint(4, 62, 0, line.at(4));
        assertPoint(7, 62, 0, line.at(7));
    }

    @Test
    void itIsAtMost24BlocksLong() {
        LungeLine line = LungeLine.of(Vec3.ZERO, new Vec3(0, 0, 22), 4, EAST);
        assertEquals(24, line.length(), CLOSE);
        assertPoint(0, 0, 24, line.end());
        assertPoint(0, 0, 24, LungeLine.of(Vec3.ZERO, new Vec3(0, 0, 40), 4, EAST).end());
    }

    @Test
    void aimedAtTheCastersOwnSpotItGoesWhereTheCasterFaces() {
        LungeLine line = LungeLine.of(new Vec3(1, 64, 1), new Vec3(1, 64, 1), 2, EAST);
        assertPoint(3, 64, 1, line.end());
        assertEquals(1, LungeLine.of(Vec3.ZERO, Vec3.ZERO, 0, EAST).points().size());
    }

    @Test
    void theNearestPointOfAStepLiesBetweenItsEnds() {
        Vec3 from = new Vec3(0, 64, 0);
        Vec3 to = new Vec3(3, 64, 0);
        assertPoint(1, 64, 0, Lunges.nearest(from, to, new Vec3(1, 70, 5)));
        assertPoint(0, 64, 0, Lunges.nearest(from, to, new Vec3(-2, 64, 1)));
        assertPoint(3, 64, 0, Lunges.nearest(from, to, new Vec3(9, 64, 1)));
        assertPoint(0, 64, 0, Lunges.nearest(from, from, new Vec3(1, 64, 0)));
    }

    @Test
    void aPointBesideTheLineIsAsFarAsItsPerpendicular() {
        LungeLine line = LungeLine.of(Vec3.ZERO, new Vec3(3, 0, 4), 0, new Vec3(1, 0, 0));
        assertEquals(0, line.aside(new Vec3(1.5, 7, 2)), 1e-9);
        assertEquals(2, line.aside(new Vec3(1.5 - 1.6, 0, 2 + 1.2)), 1e-9);
        assertEquals(2, line.aside(new Vec3(1.5 + 1.6, 0, 2 - 1.2)), 1e-9);
    }
}
