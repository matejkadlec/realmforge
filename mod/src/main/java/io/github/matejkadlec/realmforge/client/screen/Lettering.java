package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedTypeface;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FontDescription;
import net.minecraft.network.chat.FormattedText;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;

/**
 * How our windows write (RLM-694; Matěj, 2026-12-27, ADR 0084): in Philosopher Bold, in one of four sizes
 * ({@link Face}), instead of the game's own font. The game draws a TrueType font without smoothing, so letters are only
 * sharp when they were rasterised for exactly the screen pixels a GUI pixel covers. The pipeline therefore writes each
 * face once per such number ({@code generate/fonts.py}, {@link GeneratedTypeface#STEPS}), and a window's lettering takes
 * the one for its size on the screen. Characters the typeface lacks come from the game's own letters
 * ({@code realmforge:fallback}).
 *
 * <p>Texts are placed by their baseline, as a drawing places them, and on whole screen pixels. They have no shadow of the
 * game's, which lies a whole GUI pixel away and smears letters as fine as these; a light text on something dark gets a
 * closer one ({@link #shaded}), and one on a spell's icon an outline ({@link #outlined}).
 *
 * @param font   the game's font renderer
 * @param pixels the screen pixels a pixel of the window covers: the GUI scale, times the window's own scale
 */
public record Lettering(Font font, double pixels) {
    /** The sizes, in GUI pixels: a window's title 14, headings and names 11, running text 9, small print 8. */
    public enum Face {
        TITLE,
        HEADING,
        TEXT,
        SMALL;

        /** The font of this face for {@code pixels} screen pixels per GUI pixel. */
        Identifier font(double pixels) {
            return Realmforge.id(name().toLowerCase(Locale.ROOT) + "/" + STEP_NAMES.get(stepFor(pixels)));
        }
    }

    /** A line of running text's height, and the small print's. */
    public static final int TEXT_LINE = 10;
    public static final int SMALL_LINE = 9;
    /** The game draws a text at its top: the baseline lies this far below it, whatever the font. */
    private static final int ASCENT = 7;
    private static final List<String> STEP_NAMES = GeneratedTypeface.STEPS;
    private static final double[] STEPS = STEP_NAMES.stream().mapToDouble(Double::parseDouble).toArray();
    private static final double CLOSE = 1e-6;

    /** The index of the step to write with at {@code pixels}: that one, else the next larger, else the largest. */
    private static int stepFor(double pixels) {
        for (int step = 0; step < STEPS.length; step++) {
            if (STEPS[step] >= pixels - CLOSE) {
                return step;
            }
        }
        return STEPS.length - 1;
    }

    /** The largest number of screen pixels up to {@code pixels} that letters are sharp at, or itself below the first. */
    static double sharp(double pixels) {
        double sharp = pixels;
        for (double step : STEPS) {
            if (step <= pixels + CLOSE) {
                sharp = step;
            }
        }
        return sharp;
    }

    /** {@code text} in {@code face}: for what draws a component itself, such as a tooltip. */
    public MutableComponent in(Face face, Component text) {
        return Component.empty().withStyle(style(face)).append(text);
    }

    private Style style(Face face) {
        return Style.EMPTY.withFont(new FontDescription.Resource(face.font(pixels))).withoutShadow();
    }

    public double width(Face face, Component text) {
        return font.getSplitter().stringWidth(in(face, text));
    }

    /** {@code text} broken into lines at most {@code width} wide. */
    public List<FormattedCharSequence> lines(Face face, Component text, int width) {
        return font.split(in(face, text), width);
    }

    /** The first of {@code faces} in which {@code text} is at most {@code width} wide, else the last. */
    public Face fitting(Component text, double width, Face... faces) {
        for (Face face : faces) {
            if (width(face, text) <= width) {
                return face;
            }
        }
        return faces[faces.length - 1];
    }

    /** Writes {@code text} from {@code x}, cut short with "..." where it would be wider than {@code width}. */
    public void clipped(GuiGraphicsExtractor graphics, Face face, Component text, double x, double baseline, int width,
            int color) {
        if (width(face, text) <= width) {
            left(graphics, face, text, x, baseline, color);
            return;
        }
        Component dots = in(face, CommonComponents.ELLIPSIS);
        FormattedText head = font.substrByWidth(in(face, text), width - font.width(dots));
        line(graphics, Language.getInstance().getVisualOrder(FormattedText.composite(head, dots)), x, baseline, color);
    }

    /** Writes {@code text} from {@code x} on. */
    public void left(GuiGraphicsExtractor graphics, Face face, Component text, double x, double baseline, int color) {
        line(graphics, in(face, text).getVisualOrderText(), x, baseline, color);
    }

    /** Writes {@code text} with its middle at {@code center}. */
    public void centered(GuiGraphicsExtractor graphics, Face face, Component text, double center, double baseline,
            int color) {
        left(graphics, face, text, center - width(face, text) / 2, baseline, color);
    }

    /** Writes {@code text} so that it ends at {@code right}. */
    public void right(GuiGraphicsExtractor graphics, Face face, Component text, double right, double baseline,
            int color) {
        left(graphics, face, text, right - width(face, text), baseline, color);
    }

    /**
     * Writes {@code text} from {@code x} on with {@code outline} half a GUI pixel all round it, so it reads on whatever
     * part of a picture lies under it, as {@link io.github.matejkadlec.realmforge.client.hud.SpellSlots#label} does in
     * the game's font: a spell's icon fills its slot and is bright in places (RLM-701).
     */
    public void outlined(GuiGraphicsExtractor graphics, Face face, Component text, double x, double baseline, int color,
            int outline) {
        double offset = closely();
        double left = onPixel(x);
        double line = onPixel(baseline - ASCENT) + ASCENT;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dy = -1; dy <= 1; dy++) {
                if (dx != 0 || dy != 0) {
                    left(graphics, face, text, left + dx * offset, line + dy * offset, outline);
                }
            }
        }
        left(graphics, face, text, left, line, color);
    }

    /** Writes {@code text} from {@code x} on over its shadow, half a GUI pixel right and down. */
    public void shaded(GuiGraphicsExtractor graphics, Face face, Component text, double x, double baseline, int color,
            int shadow) {
        double offset = closely();
        double left = onPixel(x);
        double line = onPixel(baseline - ASCENT) + ASCENT;
        left(graphics, face, text, left + offset, line + offset, shadow);
        left(graphics, face, text, left, line, color);
    }

    /** Writes a line of {@link #lines} from {@code x} on. */
    public void line(GuiGraphicsExtractor graphics, FormattedCharSequence line, double x, double baseline, int color) {
        graphics.pose().pushMatrix();
        graphics.pose().translate((float) onPixel(x), (float) onPixel(baseline - ASCENT));
        graphics.text(font, line, 0, 0, color, false);
        graphics.pose().popMatrix();
    }

    /** Half a GUI pixel, in whole screen pixels and at least one. */
    private double closely() {
        return Math.max(1, Math.round(pixels / 2)) / pixels;
    }

    /** {@code coordinate} moved to the nearest whole screen pixel. */
    private double onPixel(double coordinate) {
        return Math.round(coordinate * pixels) / pixels;
    }
}
