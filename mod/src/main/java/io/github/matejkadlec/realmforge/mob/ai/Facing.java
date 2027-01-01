package io.github.matejkadlec.realmforge.mob.ai;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.Vec3;

/** Turning a mob that stands to face what it acts on: a caster at its cast's target, a boss while it casts. */
public final class Facing {
    private Facing() {
    }

    /** Turns {@code mob}'s body, head and eyes to {@code target} at once, as it stands. */
    public static void face(Mob mob, Entity target) {
        turn(mob, target.getX() - mob.getX(), target.getZ() - mob.getZ());
        mob.getLookControl().setLookAt(target, 90.0F, 90.0F);
    }

    /** Turns {@code mob}'s body, head and eyes to {@code spot} at once, as it stands. */
    public static void face(Mob mob, Vec3 spot) {
        turn(mob, spot.x - mob.getX(), spot.z - mob.getZ());
        mob.getLookControl().setLookAt(spot.x, spot.y, spot.z, 90.0F, 90.0F);
    }

    private static void turn(Mob mob, double dx, double dz) {
        if (dx * dx + dz * dz > 1e-6) {
            float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90.0F;
            mob.setYRot(yaw);
            mob.setYBodyRot(yaw);
            mob.setYHeadRot(yaw);
        }
    }
}
