package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import net.minecraft.util.ARGB;
import org.junit.jupiter.api.Test;

/** The glow round the spellbook's Choose button (RLM-718). */
class ButtonGlowTest {
    @Test
    void itSwellsAndFadesInALoopAndNeverGoesOut() {
        double faint = ButtonGlow.strength(0);
        double bright = ButtonGlow.strength(ButtonGlow.PULSE_MILLIS);
        assertTrue(faint > 0 && faint < bright, "faint, not dark");
        assertEquals(1, bright, 1e-9);
        assertEquals(faint, ButtonGlow.strength(2L * ButtonGlow.PULSE_MILLIS), 1e-9);
        assertEquals(ButtonGlow.strength(ButtonGlow.PULSE_MILLIS / 3), ButtonGlow.strength(
                2L * ButtonGlow.PULSE_MILLIS - ButtonGlow.PULSE_MILLIS / 3), 1e-9, "the same way back");
    }

    @Test
    void itFadesOutwards() {
        for (int distance = 2; distance <= ButtonGlow.REACH; distance++) {
            assertTrue(ARGB.alpha(ButtonGlow.rim(distance, 0)) < ARGB.alpha(ButtonGlow.rim(distance - 1, 0)));
        }
        assertTrue(ARGB.alpha(ButtonGlow.rim(ButtonGlow.REACH, 0)) > 0);
    }
}
