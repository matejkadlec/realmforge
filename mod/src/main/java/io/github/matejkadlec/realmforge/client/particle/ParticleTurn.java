package io.github.matejkadlec.realmforge.client.particle;

import org.joml.Quaternionf;
import org.joml.Quaternionfc;
import org.joml.Vector3f;
import org.joml.Vector3fc;

/**
 * How a particle that lies along its flight is drawn (RLM-444), as plain math, so JUnit covers it ({@code
 * ParticleTurnTest}): a quad that faces the camera, turned in the screen's plane until its frame's rows lie along the
 * flight as it is seen.
 *
 * @param rotation the quad's rotation: its x axis is the frame's rows, its z axis points at the camera
 * @param share how long it is drawn, as a share of its size: less the more the flight points at the camera or away
 */
record ParticleTurn(Quaternionf rotation, float share) {
    /** A flight straight at the camera still shows as a speck this size. */
    static final float SMALLEST_SHARE = 0.35F;

    /**
     * @param flight the way the particle flies, of length 1
     * @param camera the camera's rotation, which a quad that faces it takes as its own
     */
    static ParticleTurn along(Vector3fc flight, Quaternionfc camera) {
        Vector3f seen = new Quaternionf(camera).conjugate().transform(new Vector3f(flight));
        float length = (float) Math.hypot(seen.x, seen.y);
        Quaternionf rotation = new Quaternionf(camera);
        if (length > 1e-3F) {
            rotation.rotateZ((float) Math.atan2(seen.y, seen.x));
        }
        return new ParticleTurn(rotation, Math.max(SMALLEST_SHARE, Math.min(1, length)));
    }
}
