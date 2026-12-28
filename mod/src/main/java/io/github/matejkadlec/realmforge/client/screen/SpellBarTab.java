package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.client.hud.SpellBarHud;
import io.github.matejkadlec.realmforge.client.hud.SpellSlots;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.spell.Passives;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import io.github.matejkadlec.realmforge.spell.SpellBarView;
import io.github.matejkadlec.realmforge.spell.SpellText;
import io.github.matejkadlec.realmforge.spell.SpellTooltip;
import io.github.matejkadlec.realmforge.spell.Spellbook;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.net.SetSpellBarSlotPayload;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;

/**
 * The spellbook's Spell Bar tab (C3b, RLM-25; Matěj's drawing of 2026-12-27, RLM-700): the spells the player knows on the
 * left page, by name, and the spell bar on the right one, two rows of four slots with their keys under them and the
 * racial slot below.
 *
 * <p>A click on a known spell, then on a slot, puts it there ({@link SetSpellBarSlotPayload}); a click on a slot's spell
 * picks it up to move it, and dropping it on another spell swaps them; a right click empties a slot. The racial slot is
 * the race's (C4), so it only shows. A passive spell (RLM-541) is listed but never goes onto the bar. More spells than
 * the page shows scroll with the wheel and with the scrollbar beside them ({@link ScrollBar}, RLM-542), whose thumb can
 * be dragged and whose track takes a click.
 */
final class SpellBarTab implements SpellbookTab {
    private static final int SCROLLBAR_WIDTH = 4;
    /** Where a row's texts start, and the room they keep to the scrollbar. */
    private static final int NAME_X = 35;
    private static final int NAME_GAP = 3;
    /** The most room a key has under its slot: the slots' distance less a gap. */
    private static final int KEY_WIDTH = 38;

    /** A spell the player knows. */
    private record Known(ResourceKey<Spell> key, Spell spell, int rank) {
    }

    private final Minecraft minecraft;
    /** The spell picked up to put on the bar, if any. */
    @Nullable
    private ResourceKey<Spell> selected;
    private int scroll;
    /** Where on the thumb the mouse holds it while it drags it, from the thumb's top; null while none does. */
    @Nullable
    private Double grab;

    SpellBarTab(Minecraft minecraft) {
        this.minecraft = minecraft;
    }

    @Override
    public void draw(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y) {
        drawKnown(graphics, lettering, player, x, y);
        SpellbookPage.title(graphics, lettering, SpellbookLayout.RIGHT,
                Component.translatable(GeneratedTexts.GUI_SPELL_BAR));
        SpellBarView bar = SpellBarHud.view(player);
        for (int slot = 0; slot < Spellbook.SLOT_COUNT; slot++) {
            drawSlot(graphics, lettering, bar.slots().get(slot), slot, x, y);
        }
        SpellbookPage.ornament(graphics, SpellbookLayout.RIGHT + 26, SpellbookLayout.SLOTS_RULE, 108);
        double line = SpellbookLayout.HINT;
        for (FormattedCharSequence part : lettering.lines(Face.SMALL,
                Component.translatable(GeneratedTexts.GUI_SPELLBOOK_HINT), SpellbookLayout.PAGE)) {
            double width = lettering.font().getSplitter().stringWidth(part);
            lettering.line(graphics, part, SpellbookLayout.RIGHT + (SpellbookLayout.PAGE - width) / 2, line,
                    SpellbookPage.FAINT);
            line += Lettering.SMALL_LINE;
        }
    }

    private void drawKnown(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double mouseX,
            double mouseY) {
        SpellbookPage.title(graphics, lettering, SpellbookLayout.LEFT,
                Component.translatable(GeneratedTexts.GUI_KNOWN_SPELLS));
        List<Known> known = known(player);
        if (known.isEmpty()) {
            lettering.centered(graphics, Face.TEXT, Component.translatable(GeneratedTexts.GUI_NO_KNOWN_SPELLS),
                    SpellbookLayout.LEFT + SpellbookLayout.PAGE / 2.0, 62, SpellbookPage.FAINT);
            return;
        }
        ScrollBar bar = scrollBar(known.size());
        scroll = Math.clamp(scroll, 0, bar.maxScroll());
        for (int row = 0; row < SpellbookLayout.KNOWN_ROWS && scroll + row < known.size(); row++) {
            drawRow(graphics, lettering, player, known.get(scroll + row), SpellbookLayout.known(row), bar.shown(),
                    mouseX, mouseY);
        }
        if (bar.shown()) {
            Area track = track();
            graphics.fill(track.x(), bar.top(), track.right(), bar.top() + bar.height(), SpellbookPage.TRACK);
            int thumb = bar.thumbTop(scroll);
            boolean held = grab != null || track.contains(mouseX, mouseY) && bar.onThumb(mouseY, scroll);
            graphics.fill(track.x(), thumb, track.right(), thumb + bar.thumbHeight(),
                    held ? SpellbookPage.THUMB_HELD : SpellbookPage.THUMB);
        }
    }

    private void drawRow(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, Known known, Area row,
            boolean scrolls, double mouseX, double mouseY) {
        int right = scrolls ? track().x() - NAME_GAP : row.right();
        if (row.contains(mouseX, mouseY) && mouseX < right) {
            graphics.fill(row.x(), row.y(), right, row.bottom(), SpellbookPage.HOVER);
        }
        Area square = new Area(row.x() + 4, row.y() + 1, SpellbookLayout.CELL, SpellbookLayout.CELL);
        SpellbookPage.shadow(graphics, square, Optional.of(known.spell()));
        SpellSlots.draw(graphics, lettering.font(), square.x(), square.y(), square.width(), new SpellBarView.Slot(
                Optional.of(known.key()), Optional.of(known.spell()), known.rank(), 0, 0, true, false),
                Optional.empty());
        if (known.key().equals(selected)) {
            outline(graphics, square);
        }
        Component name = Component.translatable(known.spell().name());
        int nameX = row.x() + NAME_X;
        lettering.clipped(graphics, lettering.fitting(name, right - nameX, Face.HEADING, Face.TEXT), name, nameX,
                row.y() + 12, right - nameX, SpellbookPage.INK);
        lettering.clipped(graphics, Face.SMALL, kind(player, known), nameX, row.y() + 22, right - nameX,
                SpellbookPage.FAINT);
    }

    /** The line under a known spell's name: "Rank 2", "Rank 2, Passive", "Racial". */
    private static Component kind(LocalPlayer player, Known known) {
        Component rank = player.getData(SpellAttachments.SPELLBOOK).slot(Spellbook.RACIAL_SLOT)
                .filter(known.key()::equals).isPresent()
                ? Component.translatable(GeneratedTexts.GUI_SPELL_RACIAL)
                : Component.translatable(GeneratedTexts.GUI_SPELL_RANK, known.rank());
        if (known.spell().isPassive()) {
            return Component.translatable(GeneratedTexts.GUI_SPELL_RANK_AND_KIND, rank,
                    Component.translatable(GeneratedTexts.SPELL_TOOLTIP_PASSIVE));
        }
        // RLM-595: an aura goes onto the bar like an active spell; "Aura" tells it from one.
        return known.spell().isAura() ? Component.translatable(GeneratedTexts.GUI_SPELL_RANK_AND_KIND, rank,
                Component.translatable(GeneratedTexts.SPELL_TOOLTIP_AURA)) : rank;
    }

    private void drawSlot(GuiGraphicsExtractor graphics, Lettering lettering, SpellBarView.Slot view, int slot,
            double mouseX, double mouseY) {
        Area area = SpellbookLayout.slot(slot);
        SpellbookPage.shadow(graphics, area, view.spell());
        if (view.key().isPresent()) {
            SpellSlots.draw(graphics, lettering.font(), area.x(), area.y(), area.width(), view, Optional.empty());
        } else {
            SpellbookPage.emptySlot(graphics, area);
        }
        if (area.contains(mouseX, mouseY) && slot != Spellbook.RACIAL_SLOT) {
            SpellSlots.overlay(graphics, area.x(), area.y(), area.width(), view.spell(), 0x30FFFFFF);
        }
        if (selected != null && view.key().filter(selected::equals).isPresent()) {
            outline(graphics, area);
        }
        SpellBarHud.keyLabel(slot).ifPresent(key -> {
            Face face = lettering.fitting(key, KEY_WIDTH, Face.HEADING, Face.TEXT, Face.SMALL);
            double width = Math.min(KEY_WIDTH, lettering.width(face, key));
            lettering.clipped(graphics, face, key, area.x() + (area.width() - width) / 2,
                    area.y() + SpellbookLayout.KEY, KEY_WIDTH, SpellbookPage.INK);
        });
    }

    private static void outline(GuiGraphicsExtractor graphics, Area square) {
        graphics.outline(square.x() - 1, square.y() - 1, square.width() + 2, square.height() + 2, SpellbookPage.MARK);
    }

    @Override
    public void tooltip(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y,
            int mouseX, int mouseY) {
        int slot = slotAt(x, y);
        if (slot < 0) {
            spellAt(player, x, y).ifPresent(known -> show(graphics, lettering, player, known.key(), known.spell(),
                    known.rank(), mouseX, mouseY));
            return;
        }
        SpellBarView.Slot view = SpellBarHud.view(player).slots().get(slot);
        if (view.key().isEmpty()) {
            graphics.setTooltipForNextFrame(lettering.font(), lettering.in(Face.TEXT, Component.translatable(
                    slot == Spellbook.RACIAL_SLOT ? GeneratedTexts.SPELL_TOOLTIP_RACIAL_EMPTY
                            : GeneratedTexts.SPELL_TOOLTIP_EMPTY_SLOT)), mouseX, mouseY);
            return;
        }
        view.spell().ifPresent(spell -> show(graphics, lettering, player, view.key().get(), spell,
                Math.max(1, view.level()), mouseX, mouseY));
    }

    private static void show(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player,
            ResourceKey<Spell> key, Spell spell, int rank, int mouseX, int mouseY) {
        SpellTooltips.show(graphics, lettering, key, spell, SpellTooltip.lines(spell, Math.min(rank, spell.maxLevel()),
                SpellText.statsOf(player), SpellText.schoolsOf(player.registryAccess()),
                Passives.damageBonus(player, key)), mouseX, mouseY);
    }

    @Override
    public boolean click(LocalPlayer player, double x, double y, int button) {
        boolean left = button == GLFW.GLFW_MOUSE_BUTTON_LEFT;
        if (left && clickScrollBar(player, x, y)) {
            return true;
        }
        int slot = slotAt(x, y);
        if (slot >= 0 && slot < Spellbook.BAR_SLOTS) {
            if (button == GLFW.GLFW_MOUSE_BUTTON_RIGHT) {
                send(slot, Optional.empty());
                selected = null;
            } else if (selected != null) {
                send(slot, Optional.of(selected));
                selected = null;
            } else {
                selected = player.getData(SpellAttachments.SPELLBOOK).slot(slot).orElse(null);
            }
            return true;
        }
        Optional<Known> known = left ? spellAt(player, x, y) : Optional.empty();
        // A passive spell (RLM-541) is never cast, so it never goes onto the bar.
        known.filter(spell -> !spell.spell().isPassive()).ifPresent(spell -> {
            selected = spell.key().equals(selected) ? null : spell.key();
            click();
        });
        return known.isPresent();
    }

    /**
     * A left click on the scrollbar: on the thumb it takes hold of it, on the track it moves the thumb's middle there and
     * takes hold of it. Whether the click was the scrollbar's.
     */
    private boolean clickScrollBar(LocalPlayer player, double x, double y) {
        ScrollBar bar = scrollBar(known(player).size());
        if (!bar.shown() || !track().contains(x, y)) {
            return false;
        }
        if (!bar.onThumb(y, scroll)) {
            scroll = bar.scrollFor(y - bar.thumbHeight() / 2.0);
        }
        grab = y - bar.thumbTop(scroll);
        return true;
    }

    @Override
    public void scroll(LocalPlayer player, int amount) {
        scroll = Math.clamp(scroll + amount, 0, scrollBar(known(player).size()).maxScroll());
    }

    @Override
    public boolean drag(LocalPlayer player, double y) {
        if (grab == null) {
            return false;
        }
        scroll = scrollBar(known(player).size()).scrollFor(y - grab);
        return true;
    }

    @Override
    public void release(boolean leaving) {
        grab = null;
        if (leaving) {
            selected = null;
        }
    }

    /** The known spells, by name; a mob's spell a command taught is none of the player's. */
    private static List<Known> known(LocalPlayer player) {
        return player.getData(SpellAttachments.SPELLBOOK).spells().entrySet().stream()
                .flatMap(entry -> Spells.get(player.registryAccess(), entry.getKey())
                        .filter(holder -> !holder.value().npcOnly())
                        .map(holder -> new Known(entry.getKey(), holder.value(), entry.getValue())).stream())
                .sorted(Comparator.comparing(known -> Language.getInstance().getOrDefault(known.spell().name())))
                .toList();
    }

    /** The spell whose row is at the position. */
    private Optional<Known> spellAt(LocalPlayer player, double x, double y) {
        List<Known> known = known(player);
        int right = scrollBar(known.size()).shown() ? track().x() - NAME_GAP : SpellbookLayout.known(0).right();
        for (int row = 0; row < SpellbookLayout.KNOWN_ROWS && scroll + row < known.size(); row++) {
            if (x < right && SpellbookLayout.known(row).contains(x, y)) {
                return Optional.of(known.get(scroll + row));
            }
        }
        return Optional.empty();
    }

    /** The bar's slot at the position, the racial one included, or -1. */
    private static int slotAt(double x, double y) {
        for (int slot = 0; slot < Spellbook.SLOT_COUNT; slot++) {
            if (SpellbookLayout.slot(slot).contains(x, y)) {
                return slot;
            }
        }
        return -1;
    }

    /** Where the scrollbar runs: beside the rows, at the left page's inner edge. */
    private static Area track() {
        Area first = SpellbookLayout.known(0);
        return new Area(first.right() - SCROLLBAR_WIDTH, first.y(), SCROLLBAR_WIDTH,
                SpellbookLayout.KNOWN_ROWS * first.height());
    }

    private static ScrollBar scrollBar(int spells) {
        return new ScrollBar(track().y(), track().height(), spells, SpellbookLayout.KNOWN_ROWS);
    }

    private void send(int slot, Optional<ResourceKey<Spell>> spell) {
        if (minecraft.getConnection() != null && minecraft.getConnection().hasChannel(SetSpellBarSlotPayload.TYPE)) {
            ClientPacketDistributor.sendToServer(new SetSpellBarSlotPayload(slot, spell));
            click();
        }
    }

    private void click() {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
    }
}
