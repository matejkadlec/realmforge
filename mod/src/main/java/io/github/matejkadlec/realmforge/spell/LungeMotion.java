package io.github.matejkadlec.realmforge.spell;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * How a lunge moves its caster ({@link LungeEffect}, RLM-932), one velocity before each of the caster's ticks, as
 * {@link ChargeMotion} does for a mob. Every tick it heads for the fixed end of its line, so a push on the way bends it
 * back instead of off it.
 *
 * <ul>
 *   <li><b>A rush</b> leaves the fall to gravity, so it follows a floor down and climbs what the caster can step up.</li>
 *   <li><b>A leap</b> goes along a parabola over its time: up by its lift at half of it and back at the height it began
 *   at the line's end. Over lower ground it falls on from there, and it ends once it touches the ground.</li>
 * </ul>
 * Either stops at a block that it gains nothing against, or that turns it off its line: it never slides along a wall.
 */
final class LungeMotion {
    /** How near the end of its line the caster has arrived, in blocks. */
    private static final double ARRIVED = 0.02;
    /** The least a tick against a wall must gain, in blocks, or the lunge stops there. */
    private static final double MIN_PROGRESS = 0.01;
    /** How far beside its line, in blocks, a caster against a wall may be before the lunge stops there. */
    private static final double MAX_ASIDE = 0.2;
    /** The shortest time a leap takes, however near it goes: it has to rise and come down. */
    private static final int MIN_LEAP_TICKS = 4;
    /** What the last step of a leap goes down beyond where it began, so that it touches level ground at once. */
    private static final double TOUCHDOWN = 0.08;

    enum State {
        /** On its way, or a leap that is over but still in the air. */
        MOVING,
        /** At the end of its line. */
        ARRIVED,
        /** Stopped short by a block. */
        BLOCKED
    }

    private final LungeLine line;
    private final Vec3 end;
    private final double perTick;
    private final double lift;
    /** The ticks a leap takes, 0 for a rush. */
    private final int leapTicks;
    private int tick;
    private double lastLeft = Double.MAX_VALUE;
    /** How a leap ended that has not come down yet; null before. */
    private State ending;

    LungeMotion(LungeLine line, double perTick, double lift) {
        this.line = line;
        this.end = line.end();
        this.perTick = perTick;
        this.lift = lift;
        this.leapTicks = lift > 0 ? Math.max(MIN_LEAP_TICKS, (int) Math.ceil(line.length() / perTick - 1e-6)) : 0;
    }

    /** Sets {@code caster}'s velocity for the coming tick; an ended lunge leaves it without horizontal speed. */
    State tick(LivingEntity caster) {
        if (ending != null) {
            return end(caster, ending);
        }
        Vec3 toEnd = new Vec3(end.x - caster.getX(), 0, end.z - caster.getZ());
        double left = toEnd.length();
        if (left <= ARRIVED && tick >= leapTicks) {
            return end(caster, State.ARRIVED);
        }
        if (caster.horizontalCollision
                && (left > lastLeft - MIN_PROGRESS || line.aside(caster.position()) > MAX_ASIDE)) {
            return end(caster, State.BLOCKED);
        }
        lastLeft = left;
        double step = Math.min(perTick, tick < leapTicks ? left / (leapTicks - tick) : left);
        Vec3 motion = toEnd.normalize().scale(step);
        caster.setDeltaMovement(motion.x, rise(caster), motion.z);
        tick++;
        return State.MOVING;
    }

    /** The coming tick's vertical speed: a leap's step along its parabola, else what gravity makes of it. */
    private double rise(LivingEntity caster) {
        if (tick >= leapTicks) {
            return caster.getDeltaMovement().y;
        }
        double step = height(tick + 1) - height(tick);
        return tick + 1 == leapTicks ? step - TOUCHDOWN : step;
    }

    /** How high above its start a leap is after {@code ticks}, in blocks. */
    private double height(int ticks) {
        double share = (double) ticks / leapTicks;
        return 4 * lift * share * (1 - share);
    }

    /** Ends it as {@code state}, a leap only once it has come down. */
    private State end(LivingEntity caster, State state) {
        stop(caster);
        if (leapTicks == 0 || caster.onGround() || caster.isInLiquid()) {
            return state;
        }
        ending = state;
        return State.MOVING;
    }

    /** Takes {@code caster}'s horizontal speed away. */
    static void stop(LivingEntity caster) {
        caster.setDeltaMovement(0, caster.getDeltaMovement().y, 0);
    }
}
