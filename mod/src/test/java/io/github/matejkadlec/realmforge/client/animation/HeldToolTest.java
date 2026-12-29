package io.github.matejkadlec.realmforge.client.animation;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3f;
import org.joml.Vector3f;
import org.joml.Vector3fc;
import org.junit.jupiter.api.Test;

class HeldToolTest {
    private static final float CLOSE = 1e-3F;
    private static final Vector3f HANGING = new Vector3f();
    private static final Vector3f FORWARD = new Vector3f(-Mth.HALF_PI, 0, 0);

    @Test
    void aHangingArmHoldsASwordForward() {
        Vector3f grip = held(true, HANGING, 0, new Vector3f());
        Vector3f tip = held(true, HANGING, 0, HeldTool.BLADE_TIP);
        // The hand is 10 pixels below the shoulder, and the blade points ahead of it (the front is at -z).
        assertClose(new Vector3f(-6, 12, -2), grip);
        assertTrue(tip.z < grip.z - 12, tip::toString);
        assertEquals(grip.x, tip.x, CLOSE);
    }

    @Test
    void anArmHeldForwardPointsTheBladeUpUntilTheItemTurnsAlongIt() {
        Vector3f grip = held(true, FORWARD, 0, new Vector3f());
        Vector3f up = held(true, FORWARD, 0, HeldTool.BLADE_TIP);
        assertTrue(up.y < grip.y - 12, up::toString);
        // Turned by a quarter, the blade lies along the arm: forward.
        Vector3f along = held(true, FORWARD, Mth.HALF_PI, HeldTool.BLADE_TIP);
        assertTrue(along.z < grip.z - 12, along::toString);
        assertEquals(grip.y, along.y, 1.5F);
    }

    @Test
    void aShieldIsOutsideAHangingArmAndFacesAheadOnceTheArmCrossesTheBody() {
        // The left hand's: outside is +x.
        Vector3f near = held(false, HANGING, 0, HeldTool.SHIELD_NEAR);
        Vector3f far = held(false, HANGING, 0, HeldTool.SHIELD_FAR);
        assertTrue(near.x > 5 + 4 && far.x > 5 + 4, near::toString);
        // The arm across the body: the plate is ahead of the hand (-z), its corners a shield's width apart.
        Vector3f across = new Vector3f(-Mth.HALF_PI, Mth.HALF_PI, 0);
        near = held(false, across, 0, HeldTool.SHIELD_NEAR);
        far = held(false, across, 0, HeldTool.SHIELD_FAR);
        assertEquals(near.z, far.z, CLOSE);
        assertTrue(near.z < -4, near::toString);
        assertEquals(12, Math.abs(near.x - far.x), CLOSE);
    }

    @Test
    void shieldBashsBlowHoldsTheShieldUprightWithItsUpperCornersLevel() {
        // The pose of player_animations/shield_bash.json on its hit tick; the item's bone comes negated.
        Vector3f blow = new Vector3f(-0.95F, 1.12F, 0);
        Vector3f near = held(false, blow, -0.6F, HeldTool.SHIELD_NEAR);
        Vector3f far = held(false, blow, -0.6F, HeldTool.SHIELD_FAR);
        assertEquals(near.y, far.y, 0.5F);
        assertTrue(near.y < held(false, blow, -0.6F, new Vector3f()).y - 8, near::toString);
    }

    @Test
    void theLeftHandHoldsItsMirrorImage() {
        Vector3f arm = new Vector3f(-1.4F, 0.5F, 0.2F);
        Vector3f right = held(true, arm, 0.8F, HeldTool.BLADE_TIP);
        Vector3f left = held(false, new Vector3f(arm.x, -arm.y, -arm.z), 0.8F, HeldTool.BLADE_TIP);
        assertClose(new Vector3f(-right.x, right.y, right.z), left);
    }

    @Test
    void aReachingArmPointsAtItsTarget() {
        Vector3f shoulder = new Vector3f(CastArms.LEFT_SHOULDER);
        for (Vector3f target : new Vector3f[] {new Vector3f(-4, 4, -11), new Vector3f(8, 10, -6),
                new Vector3f(5, 14, 0), new Vector3f(-9, -3, -8)}) {
            Vector3f angles = HeldTool.reach(shoulder, target);
            Vector3f hand = new Matrix3f().rotateZYX(angles.z, angles.y, angles.x).transform(new Vector3f(0, 1, 0));
            assertClose(new Vector3f(target).sub(shoulder).normalize(), hand);
            assertTrue(angles.x <= 0 && Math.abs(angles.y) <= Mth.HALF_PI + CLOSE, angles::toString);
        }
    }

    @Test
    void aPointOfTheModelComesBackInTheWorldAsItIsDrawn() {
        Vec3 feet = new Vec3(10, 64, -3);
        // Facing south (+z, yaw 0), a pixel ahead of the model's origin lies south of the player, the right arm west.
        Vec3 ahead = CastArms.inWorld(new Vector3f(0, 0, -16), feet, 0, 1);
        assertEquals(0, new Vec3(10, 64 + 1.501 * 0.9375, -3 + 0.9375).distanceTo(ahead), CLOSE, ahead::toString);
        Vec3 right = CastArms.inWorld(new Vector3f(-16, 0, 0), feet, 0, 1);
        assertEquals(10 - 0.9375, right.x, CLOSE);
        // Facing west (+90 degrees), ahead is -x, and a player twice the size reaches twice as far.
        Vec3 west = CastArms.inWorld(new Vector3f(0, 0, -16), feet, 90, 2);
        assertEquals(10 - 2 * 0.9375, west.x, CLOSE);
        assertEquals(-3, west.z, CLOSE);
    }

    private static Vector3f held(boolean right, Vector3f arm, float itemPitch, Vector3fc point) {
        return HeldTool.point(right, right ? CastArms.RIGHT_SHOULDER : CastArms.LEFT_SHOULDER, arm, itemPitch, point);
    }

    private static void assertClose(Vector3f expected, Vector3f actual) {
        assertEquals(0, expected.distance(actual), CLOSE, () -> expected + " but was " + actual);
    }
}
