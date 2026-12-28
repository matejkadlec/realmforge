package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;

/** The bar of tabs under a window (RLM-694): the whole tab takes the click, and nothing beside it. */
class TabBarTest {
    @Test
    void tabsStandSideBySideWithALineBetweenThem() {
        List<Area> tabs = TabBar.areas(50, 241, TabBar.ICON_HEIGHT, List.of(42, 42));
        assertEquals(List.of(new Area(52, 241, 42, 24), new Area(95, 241, 42, 24)), tabs);
    }

    @Test
    void theWholeTabTakesTheClick() {
        List<Area> tabs = TabBar.areas(50, 241, TabBar.ICON_HEIGHT, List.of(42, 42));
        assertEquals(0, TabBar.tabAt(tabs, 52, 241));
        assertEquals(0, TabBar.tabAt(tabs, 93.9, 264.9));
        assertEquals(1, TabBar.tabAt(tabs, 95, 250));
        assertEquals(1, TabBar.tabAt(tabs, 136.9, 250));
        assertEquals(TabBar.NONE, TabBar.tabAt(tabs, 94.5, 250));
        assertEquals(TabBar.NONE, TabBar.tabAt(tabs, 137, 250));
        assertEquals(TabBar.NONE, TabBar.tabAt(tabs, 60, 265));
        assertEquals(TabBar.NONE, TabBar.tabAt(tabs, 60, 240.9));
    }

    @Test
    void theSpellbooksTwoBarsStandApartUnderTheBook() {
        List<Area> tabs = TabBar.areas(SpellbookLayout.TABS_LEFT, SpellbookLayout.BARS_TOP, TabBar.ICON_HEIGHT,
                List.of(42, 42));
        Area gear = TabBar.areas(SpellbookLayout.GEAR_LEFT, SpellbookLayout.BARS_TOP, TabBar.ICON_HEIGHT,
                List.of(24)).getFirst();
        assertTrue(tabs.getLast().right() < gear.x());
        assertTrue(gear.right() < SpellbookLayout.BOOK_WIDTH);
        assertEquals(SpellbookLayout.HEIGHT, gear.bottom());
    }
}
