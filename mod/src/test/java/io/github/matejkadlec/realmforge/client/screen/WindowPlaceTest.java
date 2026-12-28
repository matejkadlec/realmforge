package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** Where a window stands on the screen, and how small it gets (RLM-700). */
class WindowPlaceTest {
    private static WindowPlace spellbook(int screenWidth, int screenHeight, int guiScale) {
        return WindowPlace.of((screenWidth + guiScale - 1) / guiScale, (screenHeight + guiScale - 1) / guiScale,
                guiScale, SpellbookLayout.BOOK_WIDTH, SpellbookLayout.HEIGHT);
    }

    @Test
    void theSpellbookFitsA1080pScreenAtItsOwnSizeUpToGuiScaleFour() {
        for (int guiScale = 1; guiScale <= 4; guiScale++) {
            WindowPlace place = spellbook(1920, 1080, guiScale);
            assertEquals(1, place.scale(), "GUI scale " + guiScale);
            assertEquals(guiScale, place.pixels());
            assertTrue(place.left() >= 0 && place.top() >= 0);
            assertTrue(place.screenY(SpellbookLayout.HEIGHT) <= 1080.0 / guiScale, "the tabs stay on the screen");
        }
    }

    @Test
    void aSmallScreenShrinksItToASizeTheLettersAreSharpAt() {
        // 1280 x 720 at GUI scale 3 is 427 x 240 GUI pixels: 2.69 screen pixels each would fit, so 2.5.
        WindowPlace place = spellbook(1280, 720, 3);
        assertEquals(2.5, place.pixels());
        assertEquals(2.5 / 3, place.scale());
        assertTrue(place.screenX(SpellbookLayout.BOOK_WIDTH) <= 427);
        assertTrue(place.screenY(SpellbookLayout.HEIGHT) <= 240);
    }

    @Test
    void aTinyScreenStillShowsAllOfIt() {
        WindowPlace place = spellbook(320, 240, 1);
        assertTrue(place.pixels() < 1);
        assertTrue(place.screenX(SpellbookLayout.BOOK_WIDTH) <= 320);
    }

    @Test
    void screenAndWindowPositionsAreEachOthersInverse() {
        WindowPlace place = spellbook(1280, 720, 3);
        assertEquals(100, place.windowX(place.screenX(100)), 1e-9);
        assertEquals(241, place.windowY(place.screenY(241)), 1e-9);
    }
}
