package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.client.hud.SpellSlots;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import io.github.matejkadlec.realmforge.spell.Spell;
import java.util.Optional;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/**
 * What the spellbook's pages are drawn with (RLM-609, RLM-700; Matěj, 2026-12-27: a real open book with two pages): the
 * book, one picture that Matěj approved as it is, the inks its texts are written in, and the ornaments, the button and
 * the empty slot in the picture's style. The pages are light, so the texts are dark and have no shadow; only what stands
 * on something dark (a rank in a spell's square, a button) is light and has one. Positions are the book's own
 * ({@link SpellbookLayout}).
 */
final class SpellbookPage {
    private static final Identifier BOOK = Realmforge.id("spellbook/book");

    /** The ink of names and numbers: the palette's wood 2. */
    static final int INK = 0xFF2F2115;
    /** A heading's ink, the red of a manuscript's rubric: the palette's blood 3. */
    static final int RUBRIC = 0xFF7C1D1D;
    /** What is marked or chosen, a brighter red: the palette's blood 4. */
    static final int MARK = 0xFFA32924;
    /** A hint, or what is not available: the palette's wood 5. */
    static final int FAINT = 0xFF6D5132;
    /** What a plan adds, on the page: a dark green. */
    static final int PLANNED = 0xFF3A6E2E;
    /** The ground of a chosen row, and the light shade under the mouse. */
    static final int CHOSEN = 0x298C3700;
    static final int HOVER = 0x182F2115;
    /** The scrollbar's track and thumb, and the thumb under the mouse. */
    static final int TRACK = 0x502F2115;
    static final int THUMB = 0xFF856540;
    static final int THUMB_HELD = INK;

    /** The ornament's lines, its small diamonds, and the bright middle of the large one. */
    private static final int LINE = 0xFF8C6038;
    private static final int LINE_LIGHT = 0xFFBA9462;
    private static final int RUBY_LIGHT = 0xFFE27A60;
    private static final int RUBY = 0xFF7C1D1D;
    /** The shadow a square or a button throws on the page. */
    private static final int SHADOW = 0x47000000;
    /** An empty slot, and a specialization's icon that comes later: a wooden frame. */
    static final int WOOD_FRAME = 0xFF785C3C;
    private static final int SLOT_GROUND = 0xFF3C2E20;
    private static final int SLOT_SHADE = 0xFF281D13;
    /** The button: leather in a gold frame. */
    private static final int BUTTON_OUTLINE = 0xFF1A0F09;
    private static final int BUTTON_GOLD = 0xFFBC8830;
    private static final int BUTTON_GOLD_LIGHT = 0xFFFAE096;
    private static final int BUTTON_GOLD_DARK = 0xFF6C4618;
    private static final int BUTTON_LEATHER = 0xFF57341E;
    private static final int BUTTON_LEATHER_HOVERED = 0xFF744A2C;
    private static final int BUTTON_LEATHER_TOP = 0xFF382012;
    private static final int BUTTON_LEATHER_BOTTOM = 0xFF6C4428;
    private static final int BUTTON_GEM = 0xFFE4B654;
    private static final int BUTTON_TEXT = 0xFFFFF0CE;
    private static final int BUTTON_TEXT_SHADOW = 0xFF1E1208;

    private SpellbookPage() {
    }

    /** Draws the open book. */
    static void book(GuiGraphicsExtractor graphics) {
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, BOOK, 0, 0, SpellbookLayout.BOOK_WIDTH,
                SpellbookLayout.BOOK_HEIGHT);
    }

    /** The title of the page that starts at {@code left}, with its ornament. */
    static void title(GuiGraphicsExtractor graphics, Lettering lettering, int left, Component title) {
        lettering.centered(graphics, Face.TITLE, title, left + SpellbookLayout.PAGE / 2.0, SpellbookLayout.TITLE, INK);
        ornament(graphics, left + SpellbookLayout.RULE_INSET, SpellbookLayout.TITLE_RULE,
                SpellbookLayout.PAGE - 2 * SpellbookLayout.RULE_INSET);
    }

    /** A line across {@code width} with a ruby in its middle. */
    static void ornament(GuiGraphicsExtractor graphics, int x, int y, int width) {
        int middle = x + width / 2;
        int reach = width / 2;
        diamond(graphics, middle, y, 2, RUBY);
        graphics.fill(middle, y, middle + 1, y + 1, RUBY_LIGHT);
        for (int side = -1; side <= 1; side += 2) {
            diamond(graphics, middle + side * 9, y, 1, LINE);
            line(graphics, middle, side, 13, reach - 6, y, LINE);
            line(graphics, middle, side, 18, reach - 22, y + 1, LINE_LIGHT);
            diamond(graphics, middle + side * (reach - 4), y, 1, LINE);
        }
    }

    private static void line(GuiGraphicsExtractor graphics, int middle, int side, int from, int to, int y, int color) {
        int start = middle + side * from;
        int end = middle + side * to;
        graphics.fill(Math.min(start, end), y, Math.max(start, end) + 1, y + 1, color);
    }

    private static void diamond(GuiGraphicsExtractor graphics, int x, int y, int radius, int color) {
        for (int row = -radius; row <= radius; row++) {
            int half = radius - Math.abs(row);
            graphics.fill(x - half, y + row, x + half + 1, y + row + 1, color);
        }
    }

    /** The shadow of the square of {@code spell} (a passive spell's has cut corners), under the square. */
    static void shadow(GuiGraphicsExtractor graphics, Area square, Optional<Spell> spell) {
        SpellSlots.overlay(graphics, square.x() + 2, square.y() + 2, square.width(), spell, SHADOW);
    }

    /** A slot of the bar with nothing in it. */
    static void emptySlot(GuiGraphicsExtractor graphics, Area slot) {
        graphics.fill(slot.x(), slot.y(), slot.right(), slot.bottom(), WOOD_FRAME);
        graphics.fill(slot.x() + 1, slot.y() + 1, slot.right() - 1, slot.bottom() - 1, SLOT_GROUND);
        graphics.fill(slot.x() + 1, slot.y() + 1, slot.right() - 1, slot.y() + 3, SLOT_SHADE);
    }

    /** A row's thin red frame with cut corners, on its ground: the specialization the right page shows. */
    static void chosenRow(GuiGraphicsExtractor graphics, Area row) {
        graphics.fill(row.x(), row.y(), row.right(), row.bottom(), CHOSEN);
        graphics.fill(row.x() + 1, row.y(), row.right() - 1, row.y() + 1, MARK);
        graphics.fill(row.x() + 1, row.bottom() - 1, row.right() - 1, row.bottom(), MARK);
        graphics.fill(row.x(), row.y() + 1, row.x() + 1, row.bottom() - 1, MARK);
        graphics.fill(row.right() - 1, row.y() + 1, row.right(), row.bottom() - 1, MARK);
        for (int x : new int[] {row.x() + 2, row.right() - 3}) {
            graphics.fill(x, row.y() + 2, x + 1, row.y() + 3, MARK);
            graphics.fill(x, row.bottom() - 3, x + 1, row.bottom() - 2, MARK);
        }
    }

    /** The glow round a {@link #button} at this moment ({@link ButtonGlow}), drawn before it. */
    static void buttonGlow(GuiGraphicsExtractor graphics, Area button, long millis) {
        for (int distance = 1; distance <= ButtonGlow.REACH; distance++) {
            int color = ButtonGlow.rim(distance, millis);
            int left = button.x() - distance;
            int top = button.y() - distance;
            int right = button.right() + distance;
            int bottom = button.bottom() + distance;
            // Each side without its corners, which rounds the glow.
            graphics.fill(left + distance, top, right - distance, top + 1, color);
            graphics.fill(left + distance, bottom - 1, right - distance, bottom, color);
            graphics.fill(left, top + distance, left + 1, bottom - distance, color);
            graphics.fill(right - 1, top + distance, right, bottom - distance, color);
        }
    }

    /** A leather button with {@code label}, lighter under the mouse. */
    static void button(GuiGraphicsExtractor graphics, Lettering lettering, Area button, Component label,
            boolean hovered) {
        int left = button.x();
        int top = button.y();
        int right = button.right();
        int bottom = button.bottom();
        graphics.fill(left + 1, top + 2, right + 2, bottom + 2, SHADOW);
        graphics.fill(left + 1, top, right - 1, bottom, BUTTON_OUTLINE);
        graphics.fill(left, top + 1, right, bottom - 1, BUTTON_OUTLINE);
        graphics.fill(left + 1, top + 1, right - 1, bottom - 1, BUTTON_GOLD);
        graphics.fill(left + 1, top + 1, right - 1, top + 2, BUTTON_GOLD_LIGHT);
        graphics.fill(left + 1, bottom - 2, right - 1, bottom - 1, BUTTON_GOLD_DARK);
        graphics.fill(left + 2, top + 2, right - 2, bottom - 2, hovered ? BUTTON_LEATHER_HOVERED : BUTTON_LEATHER);
        graphics.fill(left + 2, top + 2, right - 2, top + 3, BUTTON_LEATHER_TOP);
        graphics.fill(left + 2, bottom - 4, right - 2, bottom - 2, BUTTON_LEATHER_BOTTOM);
        int middle = top + button.height() / 2;
        diamond(graphics, left + 7, middle, 1, BUTTON_GEM);
        diamond(graphics, right - 8, middle, 1, BUTTON_GEM);
        lettering.shaded(graphics, Face.HEADING, label,
                left + (button.width() - lettering.width(Face.HEADING, label)) / 2, top + 12, BUTTON_TEXT,
                BUTTON_TEXT_SHADOW);
    }
}
