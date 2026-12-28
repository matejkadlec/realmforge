package io.github.matejkadlec.realmforge.character;

import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.stream.IntStream;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.player.Player;

/**
 * What the spellbook's Spell Tree tab shows (C5, RLM-333, RLM-631, architecture 18), from synced data and free of
 * client code, so GameTests can read the same states the window draws. The points the player has planned there but not
 * confirmed ({@link SpellPlan}, RLM-699) count as spent: they raise ranks, leave fewer points and open rows and arrows.
 *
 * @param unspent the player's points left, less the planned ones
 * @param picked  whether the player has picked a specialization
 * @param trees   the class's specializations in its order, with those that come later
 */
public record SpellTreeView(int unspent, boolean picked, List<Tree> trees) {
    /** What a click on a tree's spell would do, or why it would do nothing. */
    public enum State {
        LEARNABLE,
        MAX_RANK,
        /** Too few points are spent in the tree to open the spell's row. */
        ROW_CLOSED,
        NEEDS_SPELL,
        NO_POINTS,
        /** No specialization picked yet: picking this tree would make the spell learnable. */
        NEEDS_PICK,
        /** No specialization picked yet: picking this tree teaches this spell free. */
        FIRST_FREE,
        /** The player picked another specialization. */
        OTHER_TREE
    }

    /**
     * A spell in the window.
     *
     * @param spell     the spell
     * @param row       its row, from 0
     * @param column    its column, from 0
     * @param rowPoints the points that must be spent in the tree to open its row
     * @param rank      the rank the window shows: the one the player knows it at, 0 when they do not, and the planned ones
     * @param planned   how many of those ranks are only planned
     * @param state     what a click would do
     * @param requires  the spells its arrows need
     * @param missing   those of them the player neither knows nor plans yet
     */
    public record Cell(Holder<Spell> spell, int row, int column, int rowPoints, int rank, int planned, State state,
            List<Holder<Spell>> requires, List<Holder<Spell>> missing) {
        /** The rank the player knows it at, without the planned ones: 0 when they do not. */
        public int known() {
            return rank - planned;
        }
    }

    /**
     * A specialization in the window.
     *
     * @param specialization its data
     * @param chosen         whether the player picked it
     * @param spent          the points spent and planned in it, the first spell's free rank aside; 0 unless chosen
     * @param rowPoints      the points that open each row, top to bottom: 0, 5, 10, ...
     * @param cells          its spells
     */
    public record Tree(Specialization specialization, boolean chosen, int spent, List<Integer> rowPoints,
            List<Cell> cells) {
    }

    /** The view for {@code player} with nothing planned: no trees without a character. */
    public static SpellTreeView of(Player player) {
        return of(player, SpellPlan.EMPTY);
    }

    /** The view for {@code player} with {@code plan} on top of what they know. */
    public static SpellTreeView of(Player player, SpellPlan plan) {
        Optional<String> picked = Characters.data(player).specialization();
        List<Specialization> specializations = Characters.mainClass(player)
                .map(playerClass -> playerClass.value().specializations()).orElse(List.of());
        Optional<SpellPlan.Tree> rules = SpellTrees.rules(player);
        Map<ResourceKey<Spell>, Integer> known = plan.onto(player.getData(SpellAttachments.SPELLBOOK).spells());
        List<Tree> trees = new ArrayList<>();
        for (Specialization specialization : specializations) {
            boolean chosen = picked.filter(specialization.id()::equals).isPresent();
            int rows = specialization.spells().stream().mapToInt(TreeSpell::row).max().orElse(0);
            List<Integer> rowPoints = IntStream.rangeClosed(1, rows).map(SpellPoints::rowPoints).boxed().toList();
            List<Cell> cells = new ArrayList<>();
            for (TreeSpell taught : specialization.spells()) {
                List<Holder<Spell>> missing = taught.requires().stream()
                        .filter(required -> !known.containsKey(required.unwrapKey().orElseThrow())).toList();
                cells.add(new Cell(taught.spell(), taught.row() - 1, taught.column() - 1,
                        SpellPoints.rowPoints(taught.row()), known.getOrDefault(taught.key(), 0),
                        plan.ranks(taught.key()), state(rules.filter(tree -> chosen), plan, picked.isPresent(),
                        specialization, taught), taught.requires(), missing));
            }
            int spent = chosen ? SpellTrees.spent(specialization, known) : 0;
            trees.add(new Tree(specialization, chosen, spent, rowPoints, List.copyOf(cells)));
        }
        return new SpellTreeView(Math.max(0, SpellTrees.unspent(player) - plan.points()), picked.isPresent(),
                List.copyOf(trees));
    }

    /** A spell's state: {@code rules} are the picked tree's when this is that tree. */
    private static State state(Optional<SpellPlan.Tree> rules, SpellPlan plan, boolean picked,
            Specialization specialization, TreeSpell taught) {
        if (!picked) {
            return specialization.firstSpellKey().filter(taught.key()::equals).isPresent() ? State.FIRST_FREE
                    : State.NEEDS_PICK;
        }
        if (rules.isEmpty()) {
            return State.OTHER_TREE;
        }
        return switch (plan.check(rules.get(), taught.key())) {
            case SPENT -> State.LEARNABLE;
            case MAX_RANK -> State.MAX_RANK;
            case ROW_CLOSED -> State.ROW_CLOSED;
            case NEEDS_SPELL -> State.NEEDS_SPELL;
            case NO_POINTS -> State.NO_POINTS;
            case NO_SPECIALIZATION, NOT_IN_TREE -> State.OTHER_TREE;
        };
    }
}
