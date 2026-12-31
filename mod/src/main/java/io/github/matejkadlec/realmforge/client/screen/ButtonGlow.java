package io.github.matejkadlec.realmforge.client.screen;

import net.minecraft.util.ARGB;

/**
 * The glow round a button the player should notice, swelling and fading in a loop (Matěj, 2026-12-31, RLM-718): the
 * spellbook's Choose button, which a new player has to find by themselves. A soft gold rim that never quite goes out,
 * a little faster than a learnable spell's pulse ({@link SpellShade}). Pure: JUnit covers it.
 */
final class ButtonGlow {
    /** One way of the pulse, faint to bright or back. */
    static final int PULSE_MILLIS = 750;
    /** How many pixels the glow reaches past the button. */
    static final int REACH = 4;
    private static final int COLOR = 0xE8930C;
    /** The light over the button's own face, much weaker than the rim, so its label stays readable. */
    private static final int FACE_COLOR = 0xFFD070;
    private static final int FACE_ALPHA = 0x38;
    private static final int RIM_ALPHA = 0xB0;
    private static final double FAINTEST = 0.25;

    private ButtonGlow() {
    }

    /** How bright the glow is at this moment, from {@link #FAINTEST} to 1, slowing down at both ends. */
    static double strength(long millis) {
        double wave = 0.5 - 0.5 * Math.cos(Math.PI * (millis % (2L * PULSE_MILLIS)) / PULSE_MILLIS);
        return FAINTEST + (1 - FAINTEST) * wave;
    }

    /** The rim's colour {@code distance} pixels from the button, 1 to {@link #REACH}: fainter the further out. */
    static int rim(int distance, long millis) {
        double share = (REACH + 1.0 - distance) / REACH;
        return ARGB.color((int) (RIM_ALPHA * share * strength(millis)), COLOR);
    }

    /** The light over the button's face. */
    static int face(long millis) {
        return ARGB.color((int) (FACE_ALPHA * strength(millis)), FACE_COLOR);
    }
}
