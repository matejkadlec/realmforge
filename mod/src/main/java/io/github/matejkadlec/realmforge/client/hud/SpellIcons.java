package io.github.matejkadlec.realmforge.client.hud;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedSpellIcons;
import io.github.matejkadlec.realmforge.spell.Spell;
import java.util.Optional;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.ARGB;

/**
 * A spell's icon (A1, RLM-642): the GUI sprite {@code realmforge:spell/<path>}, which the pipeline writes from the
 * spell's approved art ({@code art/textures/spell/}, {@code generate/spells.py}). A drawn icon is a picture of 22
 * pixels square that fills a slot of 24 inside its frame (RLM-701); an older one is a sprite of 16 on the slot's
 * ground. A spell without art has none ({@link GeneratedSpellIcons}): a test spell, a mob's spell, a spell another data
 * pack adds. Its slot shows its initials instead, as every slot did before the icons.
 */
public final class SpellIcons {
    /**
     * An icon's width and height in the GUI where a picture that fills its slot has no room for its own size: the spell
     * list, a tooltip and the cast bar draw it scaled down to this.
     */
    public static final int SIZE = 16;
    /** The width and height of an icon that fills its slot, a texture's pixel for a pixel of the GUI. */
    public static final int FULL_SIZE = 22;
    private static final String SPRITE_PREFIX = "spell/";

    private SpellIcons() {
    }

    /** The sprite of {@code spell}'s icon, if it has one. */
    public static Optional<Identifier> sprite(ResourceKey<Spell> spell) {
        Identifier id = spell.identifier();
        return Realmforge.MOD_ID.equals(id.getNamespace()) && GeneratedSpellIcons.SPELLS.contains(id.getPath())
                ? Optional.of(id.withPrefix(SPRITE_PREFIX)) : Optional.empty();
    }

    /** The sprite of the icon of the spell {@code key} names, if it names one that has an icon. */
    public static Optional<Identifier> sprite(Optional<ResourceKey<Spell>> key) {
        return key.flatMap(SpellIcons::sprite);
    }

    /** How wide the icon of {@code spell} is drawn where it has {@code room} pixels: inside a slot's frame. */
    public static int size(ResourceKey<Spell> spell, int room) {
        return size(GeneratedSpellIcons.FULL_SLOT.contains(spell.identifier().getPath()), room);
    }

    static int size(boolean fullSlot, int room) {
        return fullSlot && room >= FULL_SIZE ? FULL_SIZE : SIZE;
    }

    /** Draws {@code sprite} with its top left corner at x, y, at {@code alpha} (0 to 255). */
    public static void draw(GuiGraphicsExtractor graphics, Identifier sprite, int x, int y, int alpha) {
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, x, y, SIZE, SIZE, ARGB.white(alpha));
    }

    /**
     * Draws the rows {@code top} to {@code bottom} (exclusive) of {@code sprite}, {@code size} pixels square with its
     * top left corner at x, y, without the first and the last {@code cut} pixels of each.
     */
    static void drawRows(GuiGraphicsExtractor graphics, Identifier sprite, int x, int y, int size, int top, int bottom,
            int cut) {
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, size, size, cut, top, x + cut, y + top,
                size - 2 * cut, bottom - top, ARGB.white(255));
    }
}
