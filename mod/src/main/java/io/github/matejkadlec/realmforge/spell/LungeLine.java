package io.github.matejkadlec.realmforge.spell;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.phys.Vec3;

/**
 * The line a lunge goes along ({@link LungeEffect}, RLM-932): from where the caster stands, straight across the ground
 * at the aimed point and {@code overshoot} blocks beyond it, at most {@value #MAX_LENGTH} blocks. The caster's mob marks
 * it while the cast runs ({@code mob/custom/CustomMob}) and {@link Lunges} moves the caster along it, so what a player
 * sees is where it goes.
 *
 * @param start where the caster stands
 * @param direction the unit vector along the ground from it toward the aimed point
 * @param length how long it is across the ground, in blocks
 * @param aimDistance how far along it the aimed point lies, in blocks
 * @param aimHeight the y of the aimed point
 */
public record LungeLine(Vec3 start, Vec3 direction, double length, double aimDistance, double aimHeight) {
    /** The longest a lunge goes, in blocks. */
    public static final double MAX_LENGTH = 24;
    /** The space between two points of a marked line, in blocks. */
    public static final double POINT_SPACING = 0.5;

    /**
     * The line from {@code start} at {@code aim} and {@code overshoot} blocks beyond it. {@code facing} is the unit
     * vector along the ground it takes when the two are one above the other.
     */
    public static LungeLine of(Vec3 start, Vec3 aim, double overshoot, Vec3 facing) {
        Vec3 toward = new Vec3(aim.x - start.x, 0, aim.z - start.z);
        double distance = toward.length();
        Vec3 direction = distance < 1e-4 ? facing : toward.scale(1 / distance);
        return new LungeLine(start, direction, Math.min(MAX_LENGTH, distance + overshoot), distance, aim.y);
    }

    /**
     * The point {@code distance} blocks along it. Its height goes evenly from the start's to the aimed point's, and
     * stays at that beyond it.
     */
    public Vec3 at(double distance) {
        double share = distance >= aimDistance ? 1 : distance / aimDistance;
        return new Vec3(start.x + direction.x * distance, start.y + (aimHeight - start.y) * share,
                start.z + direction.z * distance);
    }

    /** Where it ends. */
    public Vec3 end() {
        return at(length);
    }

    /** How far beside it {@code position} lies across the ground, in blocks. */
    public double aside(Vec3 position) {
        return Math.abs((position.x - start.x) * direction.z - (position.z - start.z) * direction.x);
    }

    /** The points that mark it: one each {@value #POINT_SPACING} blocks from its start on, and its end. */
    public List<Vec3> points() {
        List<Vec3> points = new ArrayList<>();
        for (int i = 0; i * POINT_SPACING < length - 1e-6; i++) {
            points.add(at(i * POINT_SPACING));
        }
        points.add(end());
        return List.copyOf(points);
    }
}
