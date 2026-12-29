package io.github.matejkadlec.realmforge.client.render;

import io.github.matejkadlec.realmforge.client.animation.SwungTool;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.phys.Vec3;

/**
 * Where a swing's trail appears (RLM-444, architecture 11.6), as plain math, so JUnit covers it ({@code
 * SwingPathTest}): along the way the tool took since the last tick, in two lines, one behind each end of
 * {@link SwungTool}, so that a tick's few particles read as streaks rather than as a cloud.
 */
final class SwingPath {
    /** The strike starts at this share of the time to the hit moment; before it the arm winds up. */
    private static final float WIND_UP = 0.4F;
    /** The strike follows through for this many ticks after the hit moment; then the arm eases back. */
    private static final float FOLLOW_THROUGH_TICKS = 2;
    private static final int LINES = 2;
    /** An end of the tool that went less than this in the tick, in blocks, leaves no streak: it holds still. */
    private static final double SMALLEST_WAY = 0.1;

    private SwingPath() {
    }

    /**
     * A particle of the trail.
     *
     * @param at where it appears
     * @param along the way the tool went there, of length 1
     */
    record Streak(Vec3 at, Vec3 along) {
    }

    /**
     * The {@code count} particles of one tick: evenly along the part of the way from {@code from} to {@code to} that
     * belongs to the strike, by turns behind the tool's outer and its inner end, a held one leaving none. None when the
     * animation did not go on since {@code from} or started anew, in the wind-up and in the ease back.
     *
     * @param hitTick the swing's hit moment, in ticks from its start
     */
    static List<Streak> streaks(SwungTool from, SwungTool to, int hitTick, int count) {
        float length = to.ticks() - from.ticks();
        if (length <= 0 || count <= 0) {
            return List.of();
        }
        float start = Math.max(0, (hitTick * WIND_UP - from.ticks()) / length);
        float end = Math.min(1, (hitTick + FOLLOW_THROUGH_TICKS - from.ticks()) / length);
        if (start >= end) {
            return List.of();
        }
        List<Streak> streaks = new ArrayList<>(count);
        int perLine = (count + LINES - 1) / LINES;
        for (int n = 0; n < count; n++) {
            Vec3 then = n % LINES == 0 ? from.outer() : from.inner();
            Vec3 now = n % LINES == 0 ? to.outer() : to.inner();
            if (then.distanceTo(now) >= SMALLEST_WAY) {
                // In the middle of its part of the way, so the streaks lie end to end and stop at the tool.
                double at = start + (end - start) * (n / LINES + 0.5) / perLine;
                streaks.add(new Streak(then.lerp(now, at), now.subtract(then).normalize()));
            }
        }
        return streaks;
    }
}
