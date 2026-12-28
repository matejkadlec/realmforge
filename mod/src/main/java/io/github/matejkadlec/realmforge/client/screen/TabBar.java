package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.client.ClientConfig.TabNames;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/**
 * The bar of tabs that hangs under a window's bottom edge (RLM-694; Matěj, 2026-12-27): dark in a thin gold frame, gold
 * lines between the tabs, the open tab lighter with a bright line under it. A tab shows its icon, or its name where the
 * player set Tab Display Names to Text; with icons the name is the window's to show as a tooltip. Any of our windows can
 * have one, with tabs of its own width, and a second one beside it for a button that is always an icon (the spellbook's
 * gear), which only takes the other bar's height.
 *
 * @param tabs       the tabs, left to right
 * @param tabWidth   how wide each tab is with icons; with names a tab is as wide as its name needs
 * @param alwaysIcon whether the bar shows icons whatever the player set
 */
public record TabBar(List<Tab> tabs, int tabWidth, boolean alwaysIcon) {
    /** No tab is open: a bar that only holds a button. */
    public static final int NONE = -1;
    /** The bar's height with icons, and with names. */
    public static final int ICON_HEIGHT = 24;
    public static final int NAME_HEIGHT = 20;
    /** The frame on each side: the outline and the gold line. */
    private static final int FRAME = 2;
    /** The room round a name in its tab, both sides together. */
    private static final int NAME_ROOM = 18;
    private static final double NAME_BASELINE = 12;

    private static final int OUTLINE = 0xFF120A06;
    private static final int GOLD = 0xFFB0802C;
    private static final int GROUND = 0xFF26180F;
    private static final int GROUND_HOVERED = 0xFF3F2A19;
    /** The top two rows with icons, in the window's shadow. */
    private static final int SHADE = 0x80080402;
    private static final int OPEN_ICON = 0xFF684622;
    private static final int OPEN_NAME = 0xFF5C3E1E;
    private static final int LINE_ICON = 0xFFFAD678;
    private static final int LINE_ICON_ABOVE = 0xFF966830;
    private static final int LINE_NAME = 0xFFECBE54;
    private static final int NAME = 0xFFFFD100;
    private static final int NAME_OPEN = 0xFFFFFFFF;
    private static final int NAME_SHADOW = 0xFF100804;
    /** How bright an icon is drawn: the open tab's in full, the one under the mouse nearly, the others at 60 %. */
    private static final int ICON_OPEN = 0xFFFFFFFF;
    private static final int ICON_HOVERED = 0xFFDCDCDC;
    private static final int ICON_CLOSED = 0xFF999999;

    /** A tab: its name, and its icon, a GUI sprite of the given size. */
    public record Tab(Component name, Identifier icon, int iconWidth, int iconHeight) {
    }

    public TabBar {
        tabs = List.copyOf(tabs);
    }

    /** Where each tab of the bar stands when its top left corner is at x, y: whole tabs, which take the clicks. */
    public List<Area> areas(Lettering lettering, int x, int y, TabNames names) {
        return areas(x, y, names == TabNames.ICON ? ICON_HEIGHT : NAME_HEIGHT, tabs.stream()
                .map(tab -> showsIcons(names) ? tabWidth
                        : (int) Math.ceil(lettering.width(Face.HEADING, tab.name())) + NAME_ROOM).toList());
    }

    boolean showsIcons(TabNames names) {
        return alwaysIcon || names == TabNames.ICON;
    }

    /** Tabs of these {@code widths} side by side, a line of 1 pixel between each two, inside the frame. */
    static List<Area> areas(int x, int y, int height, List<Integer> widths) {
        List<Area> areas = new ArrayList<>();
        int left = x + FRAME;
        for (int width : widths) {
            areas.add(new Area(left, y, width, height));
            left += width + 1;
        }
        return areas;
    }

    /** The tab under the position, or {@link #NONE}. */
    static int tabAt(List<Area> areas, double x, double y) {
        for (int tab = 0; tab < areas.size(); tab++) {
            if (areas.get(tab).contains(x, y)) {
                return tab;
            }
        }
        return NONE;
    }

    /** Draws the bar over the window's edge, with the tab {@code open} open and the one at the position lit. */
    void draw(GuiGraphicsExtractor graphics, Lettering lettering, int x, int y, int open, double mouseX, double mouseY,
            TabNames names) {
        List<Area> areas = areas(lettering, x, y, names);
        boolean icons = showsIcons(names);
        int height = areas.getFirst().height();
        int right = areas.getLast().right() + FRAME;
        // Open to the window above: the frame runs down the sides and along the bottom, whose corners are cut.
        graphics.fill(x, y, right, y + height - 2, OUTLINE);
        graphics.fill(x + 1, y + height - 2, right - 1, y + height - 1, OUTLINE);
        graphics.fill(x + 2, y + height - 1, right - 2, y + height, OUTLINE);
        graphics.fill(x + 1, y, right - 1, y + height - 3, GOLD);
        graphics.fill(x + 2, y + height - 3, right - 2, y + height - 2, GOLD);
        graphics.fill(x + 2, y, right - 2, y + height - 4, GROUND);
        int hovered = tabAt(areas, mouseX, mouseY);
        for (int tab = 0; tab < areas.size(); tab++) {
            Area area = areas.get(tab);
            if (tab == open) {
                graphics.fill(area.x(), y, area.right(), y + height - 4, icons ? OPEN_ICON : OPEN_NAME);
                graphics.fill(area.x(), y + height - 4, area.right(), y + height - 3, icons ? LINE_ICON : LINE_NAME);
                if (icons) {
                    graphics.fill(area.x() + 1, y + height - 5, area.right() - 1, y + height - 4, LINE_ICON_ABOVE);
                }
            } else if (tab == hovered) {
                graphics.fill(area.x(), y, area.right(), y + height - 4, GROUND_HOVERED);
            }
            if (tab > 0) {
                graphics.fill(area.x() - 1, y + 3, area.x(), y + height - 4, GOLD);
            }
        }
        if (icons) {
            graphics.fill(x + 2, y, right - 2, y + 2, SHADE);
        }
        for (int tab = 0; tab < areas.size(); tab++) {
            Area area = areas.get(tab);
            Tab shown = tabs.get(tab);
            if (icons) {
                graphics.blitSprite(RenderPipelines.GUI_TEXTURED, shown.icon(),
                        area.x() + (area.width() - shown.iconWidth() + 1) / 2,
                        y + 2 + (height - 8 - shown.iconHeight()) / 2, shown.iconWidth(), shown.iconHeight(),
                        tab == open ? ICON_OPEN : tab == hovered ? ICON_HOVERED : ICON_CLOSED);
            } else {
                lettering.shaded(graphics, Face.HEADING, shown.name(),
                        area.x() + (area.width() - lettering.width(Face.HEADING, shown.name())) / 2, y + NAME_BASELINE,
                        tab == open || tab == hovered ? NAME_OPEN : NAME, NAME_SHADOW);
            }
        }
    }
}
