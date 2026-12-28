package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.github.matejkadlec.realmforge.spell.Spellbook;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

/** The spellbook's two pages (RLM-700): nothing lies in the fold, nothing covers anything else. */
class SpellbookLayoutTest {
    private static final Area LEFT = page(SpellbookLayout.LEFT);
    private static final Area RIGHT = page(SpellbookLayout.RIGHT);

    private static Area page(int left) {
        return new Area(left, SpellbookLayout.PAGE_TOP, SpellbookLayout.PAGE,
                SpellbookLayout.PAGE_BOTTOM - SpellbookLayout.PAGE_TOP);
    }

    private static void assertOn(Area page, List<Area> areas) {
        for (Area area : areas) {
            assertTrue(area.x() >= page.x() && area.right() <= page.right() && area.y() >= page.y()
                    && area.bottom() <= page.bottom(), area + " leaves " + page);
        }
        for (int one = 0; one < areas.size(); one++) {
            for (int other = one + 1; other < areas.size(); other++) {
                Area a = areas.get(one);
                Area b = areas.get(other);
                assertFalse(a.x() < b.right() && b.x() < a.right() && a.y() < b.bottom() && b.y() < a.bottom(),
                        a + " covers " + b);
            }
        }
    }

    @Test
    void theSpellTreeTabKeepsToItsPages() {
        List<Area> left = new ArrayList<>();
        for (int index = 0; index < 3; index++) {
            left.add(SpellbookLayout.specialization(index));
        }
        left.add(new Area(SpellbookLayout.LEFT, SpellbookLayout.DETAILS_NAME - 8, SpellbookLayout.PAGE,
                SpellbookLayout.TEXT_BOTTOM - SpellbookLayout.DETAILS_NAME + 8));
        assertOn(LEFT, left);
        List<Area> right = new ArrayList<>(List.of(SpellbookLayout.BUTTON,
                new Area(SpellbookLayout.RIGHT, SpellbookLayout.POINTS - 7, SpellbookLayout.PAGE, 9)));
        for (int row = 0; row < 4; row++) {
            for (int column = 0; column < 3; column++) {
                right.add(SpellbookLayout.cell(row, column));
            }
        }
        assertOn(RIGHT, right);
    }

    @Test
    void theSpellBarTabKeepsToItsPages() {
        List<Area> left = new ArrayList<>();
        for (int row = 0; row < SpellbookLayout.KNOWN_ROWS; row++) {
            left.add(SpellbookLayout.known(row));
        }
        assertOn(LEFT, left);
        List<Area> right = new ArrayList<>(List.of(new Area(SpellbookLayout.RIGHT, SpellbookLayout.HINT - 6,
                SpellbookLayout.PAGE, 2 * Lettering.SMALL_LINE)));
        for (int slot = 0; slot < Spellbook.SLOT_COUNT; slot++) {
            // The slot and its key below it.
            Area area = SpellbookLayout.slot(slot);
            right.add(new Area(area.x(), area.y(), area.width(), SpellbookLayout.KEY + 2));
        }
        assertOn(RIGHT, right);
        assertTrue(SpellbookLayout.HINT + Lettering.SMALL_LINE + 2 <= SpellbookLayout.TEXT_BOTTOM,
                "the hint's second line stays above the page's frame");
    }
}
