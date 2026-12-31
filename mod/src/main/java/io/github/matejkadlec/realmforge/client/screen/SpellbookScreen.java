package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.client.ClientConfig;
import io.github.matejkadlec.realmforge.client.ClientConfig.TabNames;
import io.github.matejkadlec.realmforge.client.input.SpellKeys;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import org.lwjgl.glfw.GLFW;

/**
 * The spellbook (C3b, RLM-25), opened and closed by its key (P by default): an open book ({@link SpellbookPage}; Matěj,
 * 2026-12-27, RLM-700) with two tabs (C5, RLM-333), the Spell Tree ({@link SpellTreeTab}), where points are spent, and
 * the Spell Bar ({@link SpellBarTab}). The tabs hang under the book ({@link TabBar}, RLM-694), with the gear in a bar of
 * its own at the right end, which opens the Realmforge config screen ({@link RealmforgeConfigScreen}). A click on a tab,
 * the number keys, Tab or the arrow keys switch them, as on the character sheet, and the window remembers the last one.
 *
 * <p>Its texts are in our typeface ({@link Lettering}). Where the book does not fit the screen it is drawn smaller
 * ({@link WindowPlace}); everything in it stands at the book's own positions ({@link SpellbookLayout}). The tabs live as
 * long as the window, through a resize or a visit to the options, so points planned in the tree stay planned until it
 * closes (RLM-699).
 */
public final class SpellbookScreen extends Screen {
    private static final int TAB_TREE = 0;
    private static final int TAB_COUNT = 2;
    /** A tab's width with icons, and the gear's (Matěj, 2026-12-27). */
    private static final int TAB_WIDTH = 42;
    private static final int GEAR_WIDTH = 24;
    private static final TabBar TABS = new TabBar(List.of(
            new TabBar.Tab(Component.translatable(GeneratedTexts.GUI_SPELL_TREE), Realmforge.id("tab/spell_tree"), 22,
                    16),
            new TabBar.Tab(Component.translatable(GeneratedTexts.GUI_SPELL_BAR), Realmforge.id("tab/spell_bar"), 22,
                    16)), TAB_WIDTH, false);
    /** The gear, a sprite drawn in {@code generate/gui_icons.py}. */
    private static final TabBar GEAR = new TabBar(List.of(new TabBar.Tab(
            Component.translatable(GeneratedTexts.GUI_SPELL_OPTIONS), Realmforge.id("icon/gear"), 12, 12)), GEAR_WIDTH,
            true);

    /** The tab the window shows, kept between openings as the character sheet's is. */
    private static int selectedTab = TAB_TREE;

    private final List<SpellbookTab> tabs = List.of(new SpellTreeTab(minecraft), new SpellBarTab(minecraft));

    public SpellbookScreen() {
        super(Component.translatable(GeneratedTexts.GUI_SPELLBOOK));
    }

    /** The window on its Spell Tree tab: what its key opens for a character without a specialization. */
    public static SpellbookScreen onSpellTree() {
        selectedTab = TAB_TREE;
        return new SpellbookScreen();
    }

    /** Where the book stands on the screen. */
    public WindowPlace place() {
        return WindowPlace.of(width, height, minecraft.getWindow().getGuiScale(), SpellbookLayout.BOOK_WIDTH,
                SpellbookLayout.HEIGHT);
    }

    /** Where the tabs stand in the book. */
    public List<Area> tabAreas() {
        return TABS.areas(lettering(), SpellbookLayout.TABS_LEFT, SpellbookLayout.BARS_TOP, names());
    }

    private Lettering lettering() {
        return new Lettering(font, place().pixels());
    }

    private static TabNames names() {
        return ClientConfig.TAB_DISPLAY_NAMES.get();
    }

    private SpellbookTab tab() {
        return tabs.get(selectedTab);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if (SpellKeys.SPELLBOOK.get().matches(event)) {
            onClose();
            return true;
        }
        int key = event.key();
        if (key >= GLFW.GLFW_KEY_1 && key < GLFW.GLFW_KEY_1 + TAB_COUNT) {
            select(key - GLFW.GLFW_KEY_1);
            return true;
        }
        if (key == GLFW.GLFW_KEY_TAB || key == GLFW.GLFW_KEY_RIGHT) {
            select((selectedTab + 1) % TAB_COUNT);
            return true;
        }
        if (key == GLFW.GLFW_KEY_LEFT) {
            select((selectedTab + TAB_COUNT - 1) % TAB_COUNT);
            return true;
        }
        return super.keyPressed(event);
    }

    @Override
    public boolean mouseScrolled(double x, double y, double scrollX, double scrollY) {
        if (minecraft.player == null) {
            return false;
        }
        tab().scroll(minecraft.player, -(int) Math.signum(scrollY));
        return true;
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        return minecraft.player != null && tab().drag(minecraft.player, place().windowY(event.y()))
                || super.mouseDragged(event, dx, dy);
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent event) {
        if (event.button() == GLFW.GLFW_MOUSE_BUTTON_LEFT) {
            tab().release(false);
        }
        return super.mouseReleased(event);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        LocalPlayer player = minecraft.player;
        if (player == null) {
            return super.mouseClicked(event, doubleClick);
        }
        double x = place().windowX(event.x());
        double y = place().windowY(event.y());
        if (event.button() == GLFW.GLFW_MOUSE_BUTTON_LEFT) {
            int tab = TabBar.tabAt(tabAreas(), x, y);
            if (tab != TabBar.NONE) {
                select(tab);
                click();
                return true;
            }
            if (onGear(x, y)) {
                click();
                minecraft.setScreen(new RealmforgeConfigScreen(this));
                return true;
            }
        }
        return tab().click(player, x, y, event.button()) || super.mouseClicked(event, doubleClick);
    }

    /** The book, as the screen's background: under whatever else the screen shows. */
    @Override
    public void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float a) {
        super.extractBackground(graphics, mouseX, mouseY, a);
        inBook(graphics, () -> SpellbookPage.book(graphics));
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float a) {
        super.extractRenderState(graphics, mouseX, mouseY, a);
        LocalPlayer player = minecraft.player;
        if (player == null) {
            return;
        }
        double x = place().windowX(mouseX);
        double y = place().windowY(mouseY);
        inBook(graphics, () -> {
            tab().draw(graphics, lettering(), player, x, y);
            TABS.draw(graphics, lettering(), SpellbookLayout.TABS_LEFT, SpellbookLayout.BARS_TOP, selectedTab, x, y,
                    names());
            GEAR.draw(graphics, lettering(), SpellbookLayout.GEAR_LEFT, SpellbookLayout.BARS_TOP, TabBar.NONE, x, y,
                    names());
        });
        // Tooltips keep the screen's own scale, whatever the book's is.
        Lettering tooltips = new Lettering(font, minecraft.getWindow().getGuiScale());
        int hovered = TabBar.tabAt(tabAreas(), x, y);
        if (hovered != TabBar.NONE) {
            if (TABS.showsIcons(names())) {
                name(graphics, tooltips, TABS.tabs().get(hovered), mouseX, mouseY);
            }
        } else if (onGear(x, y)) {
            name(graphics, tooltips, GEAR.tabs().getFirst(), mouseX, mouseY);
        } else {
            tab().tooltip(graphics, tooltips, player, x, y, mouseX, mouseY);
        }
    }

    private void name(GuiGraphicsExtractor graphics, Lettering lettering, TabBar.Tab tab, int mouseX, int mouseY) {
        graphics.setTooltipForNextFrame(font, lettering.in(Face.TEXT, tab.name()), mouseX, mouseY);
    }

    /** Runs {@code drawing} in the book's own pixels. */
    private void inBook(GuiGraphicsExtractor graphics, Runnable drawing) {
        WindowPlace place = place();
        graphics.pose().pushMatrix();
        graphics.pose().translate((float) place.left(), (float) place.top());
        graphics.pose().scale((float) place.scale(), (float) place.scale());
        drawing.run();
        graphics.pose().popMatrix();
    }

    private boolean onGear(double x, double y) {
        return TabBar.tabAt(GEAR.areas(lettering(), SpellbookLayout.GEAR_LEFT, SpellbookLayout.BARS_TOP, names()), x, y)
                != TabBar.NONE;
    }

    private void click() {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
    }

    /** Shows {@code tab}. */
    private void select(int tab) {
        tab().release(true);
        selectedTab = tab;
    }
}
