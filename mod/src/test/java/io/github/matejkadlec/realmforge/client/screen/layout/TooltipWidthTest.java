package io.github.matejkadlec.realmforge.client.screen.layout;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.github.matejkadlec.realmforge.client.screen.layout.TooltipWidth.Size;
import org.junit.jupiter.api.Test;

/** RLM-626: the wrap width that brings a tooltip of long text close to 4:3. */
class TooltipWidthTest {
    /** 1,200 pixels of prose and 11 short lines of at most 190 pixels, 10 pixels a line. */
    private static Size text(int width) {
        return new Size(Math.max(Math.min(1200, width), 190), (11 + Math.ceilDiv(1200, width)) * 10);
    }

    @Test
    void longTextTakesTheWidthClosestToFourToThree() {
        int width = TooltipWidth.closest(TooltipWidth.FOUR_TO_THREE, 110, 320, TooltipWidthTest::text);
        double ratio = text(width).ratio();
        assertTrue(ratio > 1.2 && ratio < 1.47, "about 4:3 at " + width + ": " + ratio);
    }

    @Test
    void theRangeHolds() {
        assertEquals(150, TooltipWidth.closest(TooltipWidth.FOUR_TO_THREE, 110, 150, TooltipWidthTest::text),
                "a small screen: as wide as it may be");
        assertEquals(110, TooltipWidth.closest(TooltipWidth.FOUR_TO_THREE, 110, 100, TooltipWidthTest::text),
                "no room at all");
        assertEquals(110, TooltipWidth.closest(TooltipWidth.FOUR_TO_THREE, 110, 320, width -> new Size(50, 10)),
                "short text: the narrowest of equals");
    }
}
