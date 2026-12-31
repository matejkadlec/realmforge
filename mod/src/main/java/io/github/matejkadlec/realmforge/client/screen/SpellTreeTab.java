package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.character.SpellPlan;
import io.github.matejkadlec.realmforge.character.SpellTreeView;
import io.github.matejkadlec.realmforge.character.SpellTreeView.Cell;
import io.github.matejkadlec.realmforge.character.SpellTreeView.State;
import io.github.matejkadlec.realmforge.character.SpellTreeView.Tree;
import io.github.matejkadlec.realmforge.character.SpellTrees;
import io.github.matejkadlec.realmforge.character.net.PickSpecializationPayload;
import io.github.matejkadlec.realmforge.character.net.SpendSpellPointsPayload;
import io.github.matejkadlec.realmforge.client.hud.SpellSlots;
import io.github.matejkadlec.realmforge.client.screen.Lettering.Face;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.spell.Passives;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import io.github.matejkadlec.realmforge.spell.SpellBarView;
import io.github.matejkadlec.realmforge.spell.SpellText;
import io.github.matejkadlec.realmforge.spell.SpellTooltip;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.ARGB;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Util;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;

/**
 * The spellbook's Spell Tree tab (C5, RLM-333; Matěj's drawing of 2026-12-27, RLM-700). The left page names the class,
 * lists its specializations and, below them, tells of the spell under the mouse; the right page is the tree of the
 * specialization picked on the left, from top to bottom as in WoW's talent window but with spells only.
 *
 * <p>Before a pick a playable tree has a Choose button, which glows ({@link ButtonGlow}). Afterwards a left click on a
 * spell plans its next rank and a right click takes the last planned one back ({@link SpellPlan}, RLM-699): the tree
 * shows the plan at once, its ranks in green, and the Confirm button, there only while something is planned, sends it
 * whole. The plan lives as long as this tab's window; nothing is spent without Confirm. The window only asks: {@link
 * PickSpecializationPayload} and {@link SpendSpellPointsPayload} go to the server, which checks them again, and the tab
 * redraws from the synced state ({@link SpellTreeView}).
 *
 * <p>A spell's square is as big as the bar's and holds its rank in the bottom right corner, and its shade says what it is
 * ({@link SpellShade}; Matěj's playtest of 2026-11-04). Its tooltip has all of its lines and says what a click does
 * ({@link SpellTooltips}).
 */
final class SpellTreeTab implements SpellbookTab {
    /** How long the confirmed ranks stay on the page without an answer from the server. */
    private static final long ANSWER_MILLIS = 2000;
    /** A cell's initials, up and left of its middle, clear of the rank. */
    private static final int INITIALS_X = -3;
    private static final int INITIALS_Y = -4;

    /** An arrow in ink once its spell is known, in the palette's wood 8 before. */
    private static final int ARROW = SpellbookPage.INK;
    private static final int ARROW_LOCKED = 0xFFBC9868;
    /** What stands on a spell's dark square: its rank in white, gold at the highest, green with planned ranks in it. */
    private static final int RANK = 0xFFFFFFFF;
    private static final int RANK_MAX = 0xFFFFC94A;
    private static final int RANK_PLANNED = 0xFF8CF06E;
    private static final int RANK_OUTLINE = 0xFF100C0C;
    private static final int HOVER = 0x30FFFFFF;
    /** Over the icon of a specialization that comes later. */
    private static final int LATER = 0xB8000000;

    /** The details of the spell under the mouse: their width, and how many lines of each size a description takes. */
    private static final int DETAILS_WIDTH = SpellbookLayout.PAGE - 4;
    private static final int TEXT_LINES = 3;
    private static final int SMALL_LINES = 4;
    private static final int FACTS_GAP = 10;

    private final Minecraft minecraft;
    /** The points planned and not confirmed, and the rules they were last checked against. */
    private SpellPlan plan = SpellPlan.EMPTY;
    private Optional<SpellPlan.Tree> rules = Optional.empty();
    /** The ranks a confirmed plan leads to, until the server's answer shows them, and when it was sent. */
    private Map<ResourceKey<Spell>, Integer> confirmed = Map.of();
    private long confirmedAt;
    /** The specialization picked on the left page; none: the player's own, or the first playable one. */
    @Nullable
    private String selected;

    SpellTreeTab(Minecraft minecraft) {
        this.minecraft = minecraft;
    }

    @Override
    public void draw(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y) {
        SpellTreeView view = view(player);
        Optional<Tree> shown = shown(view);
        if (shown.isEmpty()) {
            return;
        }
        Characters.mainClass(player).ifPresent(playerClass -> SpellbookPage.title(graphics, lettering,
                SpellbookLayout.LEFT, Component.translatable(playerClass.value().name())));
        for (int index = 0; index < view.trees().size(); index++) {
            drawSpecialization(graphics, lettering, view, index, view.trees().get(index) == shown.get(), x, y);
        }
        SpellbookPage.ornament(graphics, SpellbookLayout.LEFT + SpellbookLayout.RULE_INSET,
                SpellbookLayout.DETAILS_RULE, SpellbookLayout.PAGE - 2 * SpellbookLayout.RULE_INSET);
        cellAt(shown.get(), x, y).ifPresentOrElse(cell -> drawSpellDetails(graphics, lettering, player, cell),
                () -> drawTreeDetails(graphics, lettering, view, shown.get()));
        drawTree(graphics, lettering, view, shown.get(), x, y);
    }

    /** The view with the plan in it, and with what was confirmed until the server has answered. */
    private SpellTreeView view(LocalPlayer player) {
        Optional<SpellPlan.Tree> now = SpellTrees.rules(player);
        if (!now.equals(rules)) {
            // Something else changed the player's points or ranks (a level, a command): only what still holds stays.
            rules = now;
            plan = now.map(plan::fitting).orElse(SpellPlan.EMPTY);
        }
        return SpellTreeView.of(player, awaited(player).orElse(plan));
    }

    /** The confirmed ranks the server has not answered with yet, while the window waits for them. */
    private Optional<SpellPlan> awaited(LocalPlayer player) {
        if (confirmed.isEmpty()) {
            return Optional.empty();
        }
        SpellPlan missing = SpellPlan.between(player.getData(SpellAttachments.SPELLBOOK).spells(), confirmed);
        if (missing.isEmpty() || Util.getMillis() - confirmedAt > ANSWER_MILLIS) {
            confirmed = Map.of();
            return Optional.empty();
        }
        return Optional.of(missing);
    }

    private Optional<Tree> shown(SpellTreeView view) {
        return view.trees().stream().filter(tree -> tree.specialization().id().equals(selected)).findFirst()
                .or(() -> view.trees().stream().filter(Tree::chosen).findFirst())
                .or(() -> view.trees().stream().filter(tree -> tree.specialization().playable()).findFirst())
                .or(() -> view.trees().stream().findFirst());
    }

    private void drawSpecialization(GuiGraphicsExtractor graphics, Lettering lettering, SpellTreeView view, int index,
            boolean shown, double mouseX, double mouseY) {
        Tree tree = view.trees().get(index);
        boolean playable = tree.specialization().playable();
        Area row = SpellbookLayout.specialization(index);
        if (shown) {
            SpellbookPage.chosenRow(graphics, row);
        } else if (row.contains(mouseX, mouseY)) {
            graphics.fill(row.x(), row.y(), row.right(), row.bottom(), SpellbookPage.HOVER);
        }
        Area square = new Area(row.x() + 4, row.y() + 3, SpellbookLayout.CELL, SpellbookLayout.CELL);
        Holder<Spell> icon = tree.specialization().icon();
        SpellbookPage.shadow(graphics, square, Optional.of(icon.value()));
        drawSpell(graphics, lettering, square, icon, 1);
        if (!playable) {
            SpellSlots.overlay(graphics, square.x(), square.y(), square.width(), Optional.of(icon.value()), LATER);
            graphics.outline(square.x(), square.y(), square.width(), square.height(), SpellbookPage.WOOD_FRAME);
        }
        int nameX = row.x() + 34;
        boolean open = tree.chosen() || playable && !view.picked();
        lettering.clipped(graphics, Face.HEADING, Component.translatable(tree.specialization().name()), nameX,
                row.y() + 13, row.right() - 28 - nameX, open ? SpellbookPage.RUBRIC : SpellbookPage.FAINT);
        Component summary = Component.translatable(tree.specialization().summary()
                .orElse(GeneratedTexts.GUI_SPELL_TREE_LATER));
        lettering.clipped(graphics, Face.SMALL, summary, nameX, row.y() + 24, row.right() - 2 - nameX,
                playable ? SpellbookPage.INK : SpellbookPage.FAINT);
        if (playable) {
            lettering.right(graphics, Face.HEADING, Component.literal(Integer.toString(tree.spent())), row.right() - 5,
                    row.y() + 13, tree.chosen() ? SpellbookPage.RUBRIC : SpellbookPage.FAINT);
        }
    }

    /** What the left page says of the spell under the mouse: its name, rank, description, cost and cooldown. */
    private static void drawSpellDetails(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player,
            Cell cell) {
        Spell spell = cell.spell().value();
        int left = SpellbookLayout.LEFT + 2;
        int right = left + DETAILS_WIDTH;
        Component rank = Component.translatable(GeneratedTexts.SPELL_TOOLTIP_RANK, cell.rank(), spell.maxLevel());
        lettering.right(graphics, Face.TEXT, rank, right, SpellbookLayout.DETAILS_NAME,
                cell.planned() > 0 ? SpellbookPage.PLANNED : SpellbookPage.FAINT);
        Component name = Component.translatable(spell.name());
        int nameWidth = (int) (DETAILS_WIDTH - lettering.width(Face.TEXT, rank)) - 4;
        lettering.clipped(graphics, lettering.fitting(name, nameWidth, Face.HEADING, Face.TEXT, Face.SMALL), name, left,
                SpellbookLayout.DETAILS_NAME, nameWidth, SpellbookPage.INK);
        SpellTooltip.Brief brief = SpellTooltip.brief(spell, shownRank(cell), SpellText.statsOf(player),
                SpellText.schoolsOf(player.registryAccess()), Passives.damageBonus(player, cell.spell().getKey()));
        double facts = paragraph(graphics, lettering, brief.description(), SpellbookPage.INK);
        Component all = Component.empty();
        for (Component fact : brief.facts()) {
            all = all.copy().append(fact);
        }
        Face face = lettering.fitting(all, DETAILS_WIDTH - FACTS_GAP * (brief.facts().size() - 1), Face.TEXT,
                Face.SMALL);
        double factX = left;
        for (int index = 0; index < brief.facts().size(); index++) {
            Component fact = brief.facts().get(index);
            lettering.clipped(graphics, face, fact, factX, facts, (int) (right - factX),
                    index == 0 ? SpellbookPage.RUBRIC : SpellbookPage.FAINT);
            factX += lettering.width(face, fact) + FACTS_GAP;
        }
    }

    /** What it says while no spell is under the mouse: how the shown specialization plays, and what to do there. */
    private static void drawTreeDetails(GuiGraphicsExtractor graphics, Lettering lettering, SpellTreeView view,
            Tree tree) {
        int left = SpellbookLayout.LEFT + 2;
        lettering.clipped(graphics, Face.HEADING, Component.translatable(tree.specialization().name()), left,
                SpellbookLayout.DETAILS_NAME, DETAILS_WIDTH, SpellbookPage.INK);
        double below = paragraph(graphics, lettering, Component.translatable(tree.specialization().description()),
                SpellbookPage.INK);
        Optional<String> hint = tree.chosen() ? Optional.of(GeneratedTexts.GUI_SPELL_TREE_HINT)
                : !view.picked() && tree.specialization().playable() ? Optional.of(GeneratedTexts.GUI_SPELL_TREE_PICK)
                : Optional.empty();
        if (hint.isPresent()) {
            double line = below - Lettering.TEXT_LINE + 6;
            for (FormattedCharSequence part : lettering.lines(Face.SMALL, Component.translatable(hint.get()),
                    DETAILS_WIDTH)) {
                line += Lettering.SMALL_LINE;
                lettering.line(graphics, part, left, line, SpellbookPage.FAINT);
            }
        }
    }

    /**
     * Writes a text under the details' name, in small print where it would take too many lines, cut short where even that
     * has no room for it. Returns the baseline of the line after it.
     */
    private static double paragraph(GuiGraphicsExtractor graphics, Lettering lettering, Component text, int color) {
        List<FormattedCharSequence> lines = lettering.lines(Face.TEXT, text, DETAILS_WIDTH);
        double height = Lettering.TEXT_LINE + 0.5;
        double after = Lettering.TEXT_LINE + 2;
        int most = TEXT_LINES;
        if (lines.size() > TEXT_LINES) {
            lines = lettering.lines(Face.SMALL, text, DETAILS_WIDTH);
            height = Lettering.SMALL_LINE;
            after = Lettering.TEXT_LINE;
            most = SMALL_LINES;
        }
        double line = SpellbookLayout.DETAILS_NAME + 1.5;
        for (int index = 0; index < Math.min(most, lines.size()); index++) {
            line += height;
            FormattedCharSequence shown = index == most - 1 && lines.size() > most
                    ? FormattedCharSequence.composite(lines.get(index), lettering.in(Face.SMALL,
                    CommonComponents.ELLIPSIS).getVisualOrderText()) : lines.get(index);
            lettering.line(graphics, shown, SpellbookLayout.LEFT + 2, line, color);
        }
        return line + after;
    }

    private void drawTree(GuiGraphicsExtractor graphics, Lettering lettering, SpellTreeView view, Tree tree,
            double mouseX, double mouseY) {
        SpellbookPage.title(graphics, lettering, SpellbookLayout.RIGHT,
                Component.translatable(tree.specialization().name()));
        double middle = SpellbookLayout.RIGHT + SpellbookLayout.PAGE / 2.0;
        if (!tree.specialization().playable()) {
            lettering.centered(graphics, Face.HEADING, Component.translatable(GeneratedTexts.GUI_SPELL_TREE_LATER),
                    middle, 110, SpellbookPage.FAINT);
        }
        tree.cells().forEach(cell -> SpellbookPage.shadow(graphics, area(cell), Optional.of(cell.spell().value())));
        tree.cells().forEach(cell -> drawArrows(graphics, tree, cell));
        tree.cells().forEach(cell -> drawCell(graphics, lettering, cell, mouseX, mouseY));
        lettering.centered(graphics, Face.TEXT, Component.translatable(GeneratedTexts.GUI_SPELL_POINTS,
                view.unspent()), middle, SpellbookLayout.POINTS,
                view.unspent() > 0 ? SpellbookPage.RUBRIC : SpellbookPage.INK);
        button(view, tree).ifPresent(label -> {
            boolean hovered = SpellbookLayout.BUTTON.contains(mouseX, mouseY);
            // Choose glows until the mouse is on it: a new player has to find it (Matěj, 2026-12-31).
            boolean glows = !view.picked() && !hovered;
            long now = Util.getMillis();
            if (glows) {
                SpellbookPage.buttonGlow(graphics, SpellbookLayout.BUTTON, now);
            }
            SpellbookPage.button(graphics, lettering, SpellbookLayout.BUTTON, Component.translatable(label), hovered);
            if (glows) {
                Area face = SpellbookLayout.BUTTON;
                graphics.fill(face.x() + 1, face.y() + 1, face.right() - 1, face.bottom() - 1, ButtonGlow.face(now));
            }
        });
    }

    /** The button under the tree: Choose before the pick, Confirm while something is planned, else none. */
    private Optional<String> button(SpellTreeView view, Tree tree) {
        if (!view.picked()) {
            return tree.specialization().playable() ? Optional.of(GeneratedTexts.GUI_SPELL_TREE_CHOOSE)
                    : Optional.empty();
        }
        return plan.isEmpty() ? Optional.empty() : Optional.of(GeneratedTexts.GUI_SPELL_TREE_CONFIRM);
    }

    private void drawCell(GuiGraphicsExtractor graphics, Lettering lettering, Cell cell, double mouseX,
            double mouseY) {
        Area area = area(cell);
        drawSpell(graphics, lettering, area, cell.spell(), shownRank(cell));
        // In the slot's own shape, so a passive spell's cut corners stay the page's.
        Optional<Spell> spell = Optional.of(cell.spell().value());
        int shade = SpellShade.of(cell.rank(), cell.state()).overlayAlpha(Util.getMillis());
        if (shade > 0) {
            SpellSlots.overlay(graphics, area.x(), area.y(), area.width(), spell, ARGB.color(shade, 0));
        }
        if (area.contains(mouseX, mouseY)) {
            SpellSlots.overlay(graphics, area.x(), area.y(), area.width(), spell, HOVER);
        }
        // The rank in the bottom right corner, over the shade.
        Component rank = Component.literal(cell.rank() + "/" + cell.spell().value().maxLevel());
        lettering.outlined(graphics, Face.SMALL, rank, area.right() - 1.5 - lettering.width(Face.SMALL, rank),
                area.bottom() - 2, cell.planned() > 0 ? RANK_PLANNED : cell.state() == State.MAX_RANK ? RANK_MAX : RANK,
                RANK_OUTLINE);
    }

    private static void drawSpell(GuiGraphicsExtractor graphics, Lettering lettering, Area square, Holder<Spell> spell,
            int rank) {
        SpellSlots.draw(graphics, lettering.font(), square.x(), square.y(), square.width(), new SpellBarView.Slot(
                spell.unwrapKey(), Optional.of(spell.value()), rank, 0, 0, true, false), Optional.empty(), INITIALS_X,
                INITIALS_Y);
    }

    /**
     * An arrow from each spell it needs (RLM-631: a spell may need several). From a row above: from under that spell,
     * across if the columns differ, down to this spell, with its head on top of it. From beside it in the same row:
     * straight across the gap between the two, its head at this spell's side. Lit once the player knows or plans the
     * spell it comes from.
     */
    private static void drawArrows(GuiGraphicsExtractor graphics, Tree tree, Cell cell) {
        Area to = area(cell);
        for (Holder<Spell> required : cell.requires()) {
            tree.cells().stream().filter(other -> other.spell().is(required.unwrapKey().orElseThrow())).findFirst()
                    .ifPresent(from -> {
                        int color = from.rank() > 0 ? ARROW : ARROW_LOCKED;
                        if (from.row() == cell.row()) {
                            drawSideArrow(graphics, area(from), to, color);
                        } else {
                            drawDownArrow(graphics, area(from), to, color);
                        }
                    });
        }
    }

    private static void drawDownArrow(GuiGraphicsExtractor graphics, Area from, Area to, int color) {
        int fromX = from.centerX();
        int toX = to.centerX();
        int bend = from.bottom() + 3;
        int end = to.y();
        graphics.fill(fromX, from.bottom(), fromX + 1, bend, color);
        graphics.fill(Math.min(fromX, toX), bend, Math.max(fromX, toX) + 1, bend + 1, color);
        graphics.fill(toX, bend + 1, toX + 1, end - 1, color);
        for (int row = 0; row < 3; row++) {
            graphics.fill(toX - 2 + row, end - 4 + row, toX + 3 - row, end - 3 + row, color);
        }
    }

    /** Across the gap between two spells of a row. */
    private static void drawSideArrow(GuiGraphicsExtractor graphics, Area from, Area to, int color) {
        boolean right = to.x() > from.x();
        int y = from.y() + from.height() / 2;
        int start = right ? from.right() : to.right() + 1;
        int end = right ? to.x() - 1 : from.x();
        graphics.fill(start, y, end, y + 1, color);
        for (int column = 0; column < 3; column++) {
            int x = right ? to.x() - 4 + column : to.right() + 3 - column;
            graphics.fill(x, y - 2 + column, x + 1, y + 3 - column, color);
        }
    }

    @Override
    public void tooltip(GuiGraphicsExtractor graphics, Lettering lettering, LocalPlayer player, double x, double y,
            int mouseX, int mouseY) {
        SpellTreeView view = view(player);
        shown(view).ifPresent(tree -> cellAt(tree, x, y).ifPresent(cell -> {
            Spell spell = cell.spell().value();
            ResourceKey<Spell> key = cell.spell().unwrapKey().orElseThrow();
            List<Component> lines = new ArrayList<>(SpellTooltip.lines(spell, shownRank(cell),
                    SpellText.statsOf(player), SpellText.schoolsOf(player.registryAccess()),
                    Passives.damageBonus(player, key)));
            lines.add(stateLine(tree, cell));
            if (cell.planned() > 0) {
                lines.add(Component.translatable(GeneratedTexts.GUI_SPELL_TREE_TAKE_BACK)
                        .withStyle(ChatFormatting.GREEN));
            }
            SpellTooltips.show(graphics, lettering, key, spell, lines, mouseX, mouseY);
        }));
    }

    /** The rank whose numbers a cell's texts show: the known and planned one, the first for a spell not known yet. */
    private static int shownRank(Cell cell) {
        return Math.clamp(cell.rank(), 1, cell.spell().value().maxLevel());
    }

    /** The tooltip's line on what a click does, or why it does nothing. */
    private static Component stateLine(Tree tree, Cell cell) {
        return switch (cell.state()) {
            case LEARNABLE -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_PLAN)
                    .withStyle(ChatFormatting.GREEN);
            case MAX_RANK -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_MAX_RANK)
                    .withStyle(ChatFormatting.GOLD);
            case ROW_CLOSED -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_NEEDS_POINTS, cell.rowPoints(),
                    Component.translatable(tree.specialization().name()), tree.spent())
                    .withStyle(ChatFormatting.RED);
            case NEEDS_SPELL -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_NEEDS_SPELL, names(cell.missing()))
                    .withStyle(ChatFormatting.RED);
            case NO_POINTS -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_NO_POINTS)
                    .withStyle(ChatFormatting.GRAY);
            case NEEDS_PICK -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_NEEDS_PICK)
                    .withStyle(ChatFormatting.GRAY);
            case FIRST_FREE -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_FIRST_FREE)
                    .withStyle(ChatFormatting.GREEN);
            case OTHER_TREE -> Component.translatable(GeneratedTexts.GUI_SPELL_TREE_OTHER_TREE)
                    .withStyle(ChatFormatting.GRAY);
        };
    }

    /** The spells' names as one: "Rend", "Rend and Overpower", "Charge and Rend and Overpower". */
    private static Component names(List<Holder<Spell>> spells) {
        Component joined = Component.empty();
        for (int index = 0; index < spells.size(); index++) {
            Component name = Component.translatable(spells.get(index).value().name());
            joined = index == 0 ? name : Component.translatable(GeneratedTexts.GUI_SPELL_TREE_AND, joined, name);
        }
        return joined;
    }

    /**
     * A left click selects a specialization, presses the button or plans a point; a right click takes a planned point
     * back. While the server has not answered a Confirm, the tree waits.
     */
    @Override
    public boolean click(LocalPlayer player, double x, double y, int button) {
        SpellTreeView view = view(player);
        Optional<Tree> shown = shown(view);
        if (shown.isEmpty()) {
            return false;
        }
        Optional<Cell> cell = cellAt(shown.get(), x, y);
        if (cell.isPresent()) {
            if (awaited(player).isEmpty()) {
                plan(cell.get(), button);
            }
            return true;
        }
        if (button != GLFW.GLFW_MOUSE_BUTTON_LEFT) {
            return false;
        }
        for (int index = 0; index < view.trees().size(); index++) {
            if (SpellbookLayout.specialization(index).contains(x, y)) {
                selected = view.trees().get(index).specialization().id();
                click();
                return true;
            }
        }
        if (button(view, shown.get()).isPresent() && SpellbookLayout.BUTTON.contains(x, y)) {
            if (view.picked()) {
                confirm(player);
            } else {
                send(new PickSpecializationPayload(shown.get().specialization().id()), PickSpecializationPayload.TYPE);
            }
            return true;
        }
        return false;
    }

    private void plan(Cell cell, int button) {
        if (rules.isEmpty()) {
            return;
        }
        ResourceKey<Spell> spell = cell.spell().unwrapKey().orElseThrow();
        SpellPlan changed = button == GLFW.GLFW_MOUSE_BUTTON_LEFT ? plan.add(rules.get(), spell)
                : button == GLFW.GLFW_MOUSE_BUTTON_RIGHT ? plan.takeBack(rules.get(), spell) : plan;
        if (!changed.equals(plan)) {
            plan = changed;
            click();
        }
    }

    private void confirm(LocalPlayer player) {
        if (send(new SpendSpellPointsPayload(plan), SpendSpellPointsPayload.TYPE)) {
            confirmed = plan.onto(player.getData(SpellAttachments.SPELLBOOK).spells());
            confirmedAt = Util.getMillis();
            plan = SpellPlan.EMPTY;
        }
    }

    private static Optional<Cell> cellAt(Tree tree, double x, double y) {
        return tree.cells().stream().filter(cell -> area(cell).contains(x, y)).findFirst();
    }

    private static Area area(Cell cell) {
        return SpellbookLayout.cell(cell.row(), cell.column());
    }

    private <T extends CustomPacketPayload> boolean send(T payload, CustomPacketPayload.Type<T> type) {
        if (minecraft.getConnection() == null || !minecraft.getConnection().hasChannel(type)) {
            return false;
        }
        ClientPacketDistributor.sendToServer(payload);
        click();
        return true;
    }

    private void click() {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
    }
}
