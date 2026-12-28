package io.github.matejkadlec.realmforge.client.screen;

/**
 * Where a window of a fixed size stands on the screen (RLM-700): in the middle at its own size, or drawn smaller where
 * the screen has no room for it, as the character sheet is. A smaller window shrinks to a number of screen pixels per
 * GUI pixel that our letters are sharp at ({@link Lettering#sharp}). Pure arithmetic: JUnit covers it.
 *
 * @param left   the window's left edge on the screen, in GUI pixels
 * @param top    its top edge
 * @param scale  its scale, at most 1
 * @param pixels the screen pixels a pixel of the window covers
 */
public record WindowPlace(double left, double top, double scale, double pixels) {
    /** The room a window keeps to the screen's edge. */
    private static final int MARGIN = 1;

    /** The place of a window {@code width} by {@code height} on a screen of {@code guiWidth} by {@code guiHeight}. */
    public static WindowPlace of(int guiWidth, int guiHeight, int guiScale, int width, int height) {
        double fit = Math.min((guiWidth - 2.0 * MARGIN) / width, (guiHeight - 2.0 * MARGIN) / height);
        double pixels = fit >= 1 ? guiScale : Lettering.sharp(guiScale * Math.max(fit, 0.1));
        double scale = pixels / guiScale;
        return new WindowPlace(Math.floor((guiWidth - width * scale) / 2), Math.floor((guiHeight - height * scale) / 2),
                scale, pixels);
    }

    /** A screen position's x in the window. */
    public double windowX(double screenX) {
        return (screenX - left) / scale;
    }

    /** A screen position's y in the window. */
    public double windowY(double screenY) {
        return (screenY - top) / scale;
    }

    /** The screen position of the window's {@code x}. */
    public double screenX(double x) {
        return left + x * scale;
    }

    /** The screen position of the window's {@code y}. */
    public double screenY(double y) {
        return top + y * scale;
    }
}
