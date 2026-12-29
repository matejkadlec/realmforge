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

    private SwingPath() {
    }

    /**
     * The points {@code count} particles of one tick appear at: evenly along the part of the way from {@code from} to
     * {@code to} that belongs to the strike, by turns behind the tool's outer and its inner end. None when the tool
     * was not drawn again since {@code from}, when the animation started anew, or in the wind-up and the ease back.
     *
     * @param hitTick the swing's hit moment, in ticks from its start
     */
    static List<Vec3> points(SwungTool from, SwungTool to, int hitTick, int count) {
        float length = to.ticks() - from.ticks();
        if (length <= 0 || count <= 0) {
            return List.of();
        }
        float start = Math.max(0, (hitTick * WIND_UP - from.ticks()) / length);
        float end = Math.min(1, (hitTick + FOLLOW_THROUGH_TICKS - from.ticks()) / length);
        if (start >= end) {
            return List.of();
        }
        int perLine = (count + LINES - 1) / LINES;
        List<Vec3> points = new ArrayList<>(count);
        for (int n = 0; n < count; n++) {
            // The last of a line is where the tool is now: the streaks touch it, and the next tick goes on from there.
            double at = start + (end - start) * (n / LINES + 1) / perLine;
            points.add(n % LINES == 0 ? from.outer().lerp(to.outer(), at) : from.inner().lerp(to.inner(), at));
        }
        return points;
    }
}
