package io.github.matejkadlec.realmforge.client.screen.layout;

import java.util.function.IntFunction;

/**
 * The wrap width that gives a tooltip of wrapped text its shape (RLM-626): long text in a narrow tooltip makes a tower,
 * in a wide one a strip. It only counts, so a unit test covers it; the caller wraps the text and measures it.
 */
public final class TooltipWidth {
    /** Matěj's shape for the race and class tooltip (RLM-626): about 4 wide to 3 high. */
    public static final double FOUR_TO_THREE = 4.0 / 3;
    private static final int STEP = 5;

    private TooltipWidth() {
    }

    /** What a text measures once wrapped. */
    public record Size(int width, int height) {
        double ratio() {
            return (double) width / Math.max(1, height);
        }
    }

    /**
     * The width between {@code min} and {@code max} at which the text {@code wrapped} measures is closest to
     * {@code ratio}, width to height; of equally close ones the narrowest. {@code min} when the range is empty.
     */
    public static int closest(double ratio, int min, int max, IntFunction<Size> wrapped) {
        int best = min;
        double least = Double.POSITIVE_INFINITY;
        for (int width = min; width <= max; width += STEP) {
            // Compared as factors: twice too wide is as wrong as twice too high.
            double off = Math.abs(Math.log(wrapped.apply(width).ratio() / ratio));
            if (off < least) {
                least = off;
                best = width;
            }
        }
        return best;
    }
}
