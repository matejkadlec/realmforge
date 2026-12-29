package io.github.matejkadlec.realmforge.client.particle;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.junit.jupiter.api.Test;

class ParticleTurnTest {
    private static final float CLOSE = 1e-4F;
    private static final Quaternionf CAMERA = new Quaternionf().rotationYXZ(0.7F, -0.4F, 0);

    @Test
    void aStreakLiesAlongItsFlightAndFacesTheCamera() {
        // A flight in the screen's plane, half a right angle up from the camera's own x axis.
        Vector3f flight = CAMERA.transform(new Vector3f(1, 1, 0).normalize());
        ParticleTurn turn = ParticleTurn.along(flight, CAMERA);
        assertClose(flight, turn.rotation().transform(new Vector3f(1, 0, 0)));
        assertClose(CAMERA.transform(new Vector3f(0, 0, 1)), turn.rotation().transform(new Vector3f(0, 0, 1)));
        assertEquals(1, turn.share(), CLOSE);
    }

    @Test
    void aStreakThatPointsPartlyAtTheCameraIsShorter() {
        Vector3f flight = CAMERA.transform(new Vector3f(0.6F, 0, 0.8F));
        assertEquals(0.6F, ParticleTurn.along(flight, CAMERA).share(), CLOSE);
    }

    @Test
    void aStreakStraightAtTheCameraIsASpeck() {
        Vector3f flight = CAMERA.transform(new Vector3f(0, 0, 1));
        ParticleTurn turn = ParticleTurn.along(flight, CAMERA);
        assertEquals(ParticleTurn.SMALLEST_SHARE, turn.share(), CLOSE);
        assertClose(flight, turn.rotation().transform(new Vector3f(0, 0, 1)));
    }

    private static void assertClose(Vector3f expected, Vector3f actual) {
        assertEquals(0, expected.distance(actual), CLOSE, () -> expected + " but was " + actual);
    }
}
