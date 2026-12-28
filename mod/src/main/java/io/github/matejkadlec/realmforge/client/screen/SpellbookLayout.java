package io.github.matejkadlec.realmforge.client.screen;

/**
 * Where everything stands in the spellbook (RLM-700), in the book's own pixels from its top left corner, as Matěj
 * approved the drawing: an open book with two pages, whose texts keep to the pages and out of the fold between them, and
 * the bars of tabs that hang under it. Pure, so JUnit covers it; the QA mod's screenshot tool clicks by it.
 */
public final class SpellbookLayout {
    /** The book with its ribbon, {@code realmforge:spellbook/book}. */
    public static final int BOOK_WIDTH = 452;
    public static final int BOOK_HEIGHT = 262;
    /** The tab bars' top: they hang over the book's bottom edge. */
    public static final int BARS_TOP = 241;
    public static final int TABS_LEFT = 50;
    public static final int GEAR_LEFT = 390;
    /** The window: the book and the bars under it. */
    public static final int HEIGHT = BARS_TOP + TabBar.ICON_HEIGHT;
    /** A page's width, and where the texts of the left and the right one start. */
    public static final int PAGE = 160;
    public static final int LEFT = 37;
    public static final int RIGHT = 256;
    /** The first and the last row of pixels the pages use, and the last one of a text, above the page's drawn frame. */
    public static final int PAGE_TOP = 20;
    public static final int PAGE_BOTTOM = 218;
    static final int TEXT_BOTTOM = 211;
    /** A page's title, its baseline, and the ornament under it. */
    static final int TITLE = 32;
    static final int TITLE_RULE = 40;
    static final int RULE_INSET = 6;
    /** A spell's square, on both tabs. */
    public static final int CELL = 24;

    /** The specializations' rows on the left page. */
    private static final int SPECIALIZATIONS_TOP = 45;
    private static final int SPECIALIZATION_HEIGHT = 30;
    /** The ornament under them, and the baseline of the name of the spell under the mouse. */
    static final int DETAILS_RULE = 141;
    static final int DETAILS_NAME = 158;
    /** The tree's columns and rows on the right page. */
    private static final int TREE_LEFT = 274;
    private static final int TREE_COLUMN = 50;
    private static final int TREE_TOP = 49;
    private static final int TREE_ROW = 37;
    /** The line of the unspent points, its baseline, and the button under it. */
    static final int POINTS = 196;
    public static final Area BUTTON = new Area(290, 201, 92, 17);

    /** The known spells on the left page: how many show at once, and a row's height. */
    public static final int KNOWN_ROWS = 6;
    private static final int KNOWN_TOP = 45;
    private static final int KNOWN_HEIGHT = 27;
    /** The bar's slots on the right page: two rows of four, and the racial slot below an ornament. */
    private static final int SLOTS_IN_ROW = 4;
    private static final int SLOTS_LEFT = 264;
    private static final int SLOTS_TOP = 50;
    private static final int SLOT_COLUMN = 40;
    private static final int SLOT_ROW = 46;
    private static final Area RACIAL_SLOT = new Area(324, 152, CELL, CELL);
    static final int SLOTS_RULE = 144;
    /** A key's baseline under its slot's top, and the hint's first one. */
    static final int KEY = 35;
    static final int HINT = 199;

    private SpellbookLayout() {
    }

    /** The row of the class's specialization {@code index}, from 0: what a click on it selects. */
    public static Area specialization(int index) {
        return new Area(LEFT, SPECIALIZATIONS_TOP + index * SPECIALIZATION_HEIGHT, PAGE, SPECIALIZATION_HEIGHT);
    }

    /** The square of the tree's spell in {@code row} and {@code column}, from 0. */
    public static Area cell(int row, int column) {
        return new Area(TREE_LEFT + column * TREE_COLUMN, TREE_TOP + row * TREE_ROW, CELL, CELL);
    }

    /** The {@code row}th visible row of the known spells, from 0. */
    public static Area known(int row) {
        return new Area(LEFT, KNOWN_TOP + row * KNOWN_HEIGHT, PAGE, KNOWN_HEIGHT);
    }

    /** The bar's slot {@code slot}, from 0; the one after the eight is the racial slot. */
    public static Area slot(int slot) {
        return slot == 2 * SLOTS_IN_ROW ? RACIAL_SLOT : new Area(SLOTS_LEFT + slot % SLOTS_IN_ROW * SLOT_COLUMN,
                SLOTS_TOP + slot / SLOTS_IN_ROW * SLOT_ROW, CELL, CELL);
    }
}
