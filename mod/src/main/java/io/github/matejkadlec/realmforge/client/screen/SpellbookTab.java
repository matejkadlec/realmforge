package io.github.matejkadlec.realmforge.client.screen;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;

/** What the spellbook's two pages show on one of its tabs. Positions are the book's own ({@link SpellbookLayout}). */
interface SpellbookTab {
    /** Draws both pages, the mouse at x, y. */
    void draw(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y);

    /**
     * Shows the tooltip of what is at x, y in the book. It is drawn over the window at the screen's own scale:
     * {@code lettering} is that scale's, and the mouse is at mouseX, mouseY on the screen.
     */
    void tooltip(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y, int mouseX,
            int mouseY);

    /** A click with {@code button} at x, y; whether something there took it. */
    boolean click(LocalPlayer player, double x, double y, int button);

    /** The wheel turned by {@code amount} rows. */
    default void scroll(LocalPlayer player, int amount) {
    }

    /** The mouse moved to {@code y} with the left button held; whether something follows it. */
    default boolean drag(LocalPlayer player, double y) {
        return false;
    }

    /** Lets go of what the mouse held or picked up. */
    default void release(boolean leaving) {
    }
}
