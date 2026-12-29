package io.github.matejkadlec.realmforge.client.animation;

import net.minecraft.util.Mth;
import org.joml.Matrix3f;
import org.joml.Vector3f;
import org.joml.Vector3fc;

/**
 * Where a held weapon or shield is while an arm swings it (RLM-444, architecture 11.6), as plain math, so JUnit covers
 * it ({@code HeldToolTest}): the swing's trail streaks behind these points, and the free hand of a two-handed weapon
 * reaches for its handle.
 *
 * <p>Model space is {@link CastArms}'s: pixels, y down, the front at -z. Vanilla draws a held item in the hand's own
 * space ({@code ItemInHandLayer#submitArmWithItem}): it turns the arm's space by -90 degrees about x and by 180
 * degrees about y and moves to the grip, and Player Animation Library then turns the item by its bone
 * ({@code right_item}, {@code left_item}). There a sword's blade points along +y ({@code item/handheld}'s
 * third-person display, a tenth of a turn off).
 */
final class HeldTool {
    /** The grip in the arm's space, for the right arm; the left arm's is mirrored. */
    private static final Vector3fc GRIP = new Vector3f(-1, 10, -2);
    /** The middle of a sword-like item's blade and its tip, in the right hand's space; the left's is mirrored. */
    static final Vector3fc BLADE_MIDDLE = new Vector3f(0, 8, -0.2F);
    static final Vector3fc BLADE_TIP = new Vector3f(0, 13.4F, -1.1F);
    /** A shield's two upper corners as it is held upright ({@code item/shield}'s third-person display, its plate). */
    static final Vector3fc SHIELD_NEAR = new Vector3f(3.5F, 9, -2);
    static final Vector3fc SHIELD_FAR = new Vector3f(3.5F, 9, 10);
    /** The end of the handle, which the free hand of a two-handed weapon holds. */
    static final Vector3fc POMMEL = new Vector3f(0, -4, 1.9F);

    private HeldTool() {
    }

    /**
     * Where the point {@code held} of the hand's space, given for the right hand, is in model space.
     *
     * @param right whether the right arm holds the item
     * @param shoulder the arm's pivot in model space
     * @param arm the arm's rotation, a ModelPart's angles
     * @param itemPitch the rotation about x of the item's bone, as Player Animation Library gives it
     */
    static Vector3f point(boolean right, Vector3fc shoulder, Vector3fc arm, float itemPitch, Vector3fc held) {
        Vector3f point = new Matrix3f().rotationX(-Mth.HALF_PI).rotateY(Mth.PI).rotateX(-itemPitch)
                .transform(new Vector3f(right ? held.x() : -held.x(), held.y(), held.z()));
        point.add(right ? GRIP.x() : -GRIP.x(), GRIP.y(), GRIP.z());
        return new Matrix3f().rotateZYX(arm.z(), arm.y(), arm.x()).transform(point).add(shoulder);
    }

    /**
     * The rotation of an arm that hangs from {@code shoulder} and points at {@code target}, both in model space: no
     * roll, the angle nearest to straight ahead.
     */
    static Vector3f reach(Vector3fc shoulder, Vector3fc target) {
        Vector3f to = new Vector3f(target).sub(shoulder);
        if (to.lengthSquared() < 1e-4F) {
            return new Vector3f(-Mth.HALF_PI, 0, 0);
        }
        to.normalize();
        // Ry(yaw) * Rx(pitch) turns the hanging arm (0, 1, 0) into (sin pitch sin yaw, cos pitch, sin pitch cos yaw).
        float pitch = -(float) Math.acos(Mth.clamp(to.y, -1.0F, 1.0F));
        float yaw = to.x == 0 && to.z == 0 ? 0 : (float) Math.atan2(-to.x, -to.z);
        return new Vector3f(pitch, yaw, 0);
    }
}
