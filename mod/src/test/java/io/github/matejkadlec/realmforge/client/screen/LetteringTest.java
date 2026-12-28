package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import io.github.matejkadlec.realmforge.generated.GeneratedTypeface;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.Test;

/** Our windows' typeface (RLM-694): the font for the screen's own pixels, and that every font exists. */
class LetteringTest {
    @Test
    void aFaceIsWrittenForTheScreensPixels() {
        assertEquals(Realmforge.id("text/2"), Face.TEXT.font(2));
        assertEquals(Realmforge.id("title/4"), Face.TITLE.font(4));
        assertEquals(Realmforge.id("small/2.5"), Face.SMALL.font(2.5));
        // Between two steps the larger one, and past the last one the last.
        assertEquals(Realmforge.id("heading/1.5"), Face.HEADING.font(1.2));
        assertEquals(Realmforge.id("text/1"), Face.TEXT.font(0.7));
        assertEquals(Realmforge.id("text/8"), Face.TEXT.font(12));
    }

    @Test
    void aSmallerWindowShrinksToAStep() {
        assertEquals(2.5, Lettering.sharp(2.7));
        assertEquals(3, Lettering.sharp(3));
        assertEquals(3, Lettering.sharp(3.99));
        assertEquals(0.7, Lettering.sharp(0.7));
    }

    @Test
    void everyFontIsInTheJar() {
        for (Face face : Face.values()) {
            for (String step : GeneratedTypeface.STEPS) {
                Identifier font = face.font(Double.parseDouble(step));
                String file = "/assets/" + font.getNamespace() + "/font/" + font.getPath() + ".json";
                assertNotNull(getClass().getResource(file), file);
            }
        }
        assertNotNull(getClass().getResource("/assets/realmforge/font/philosopher.ttf"));
    }
}
