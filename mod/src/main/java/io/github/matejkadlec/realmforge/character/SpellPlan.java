package io.github.matejkadlec.realmforge.character;

import io.github.matejkadlec.realmforge.spell.Spell;
import java.util.Collection;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.resources.ResourceKey;

/**
 * Spell points a player has planned but not spent (RLM-699; Matěj, 2026-12-27: a click no longer spends a point, a
 * Confirm button spends them all): ranks on top of the ones they know, by spell. The spellbook's Spell Tree tab holds
 * one while the window is open ({@link SpellTreeView#of(net.minecraft.world.entity.player.Player, SpellPlan)} shows it),
 * and Confirm sends it whole to {@link SpellTrees}, which takes all of it or nothing. The rules are those of a single
 * point ({@link SpellPoints#check}), asked on top of the plan so far, so a planned point opens rows and arrows for the
 * next one. Pure, so JUnit can walk them.
 *
 * @param ranks the planned ranks by spell, each at least 1, in the order the spells were first planned
 */
public record SpellPlan(Map<ResourceKey<Spell>, Integer> ranks) {
    public static final SpellPlan EMPTY = new SpellPlan(Map.of());
    /** The most spells a plan from the network may name: more than any tree holds. */
    public static final int MAX_SPELLS = 64;

    /**
     * What the rules read of a player's tree.
     *
     * @param known   the ranks they know, by spell
     * @param places  the tree's spells
     * @param first   the tree's first spell, whose first rank is free
     * @param unspent the points they have left before the plan
     */
    public record Tree(Map<ResourceKey<Spell>, Integer> known, Collection<SpellPoints.Place> places,
            Optional<ResourceKey<Spell>> first, int unspent) {
        private Optional<SpellPoints.Place> place(ResourceKey<Spell> spell) {
            return places.stream().filter(place -> place.spell().equals(spell)).findFirst();
        }
    }

    public SpellPlan {
        for (int planned : ranks.values()) {
            if (planned < 1) {
                throw new IllegalArgumentException("A plan holds whole ranks: " + ranks);
            }
        }
        ranks = Collections.unmodifiableMap(new LinkedHashMap<>(ranks));
    }

    /** One planned rank of {@code spell}. */
    public static SpellPlan of(ResourceKey<Spell> spell) {
        return new SpellPlan(Map.of(spell, 1));
    }

    /** The plan that leads from {@code known} to {@code wanted}: the ranks of {@code wanted} that are missing. */
    public static SpellPlan between(Map<ResourceKey<Spell>, Integer> known, Map<ResourceKey<Spell>, Integer> wanted) {
        Map<ResourceKey<Spell>, Integer> missing = new LinkedHashMap<>();
        wanted.forEach((spell, rank) -> {
            int ranks = rank - known.getOrDefault(spell, 0);
            if (ranks > 0) {
                missing.put(spell, ranks);
            }
        });
        return new SpellPlan(missing);
    }

    public boolean isEmpty() {
        return ranks.isEmpty();
    }

    /** How many points the plan takes: one per rank. */
    public int points() {
        return ranks.values().stream().mapToInt(Integer::intValue).sum();
    }

    /** The planned ranks of {@code spell}, 0 without one. */
    public int ranks(ResourceKey<Spell> spell) {
        return ranks.getOrDefault(spell, 0);
    }

    /** The ranks a player who knows {@code known} would know with the plan spent. */
    public Map<ResourceKey<Spell>, Integer> onto(Map<ResourceKey<Spell>, Integer> known) {
        Map<ResourceKey<Spell>, Integer> all = new LinkedHashMap<>(known);
        ranks.forEach((spell, planned) -> all.merge(spell, planned, Integer::sum));
        return all;
    }

    /** What one more point for {@code spell} would lead to with the plan spent, by the rules of a single point. */
    public SpellPoints.Result check(Tree tree, ResourceKey<Spell> spell) {
        Optional<SpellPoints.Place> place = tree.place(spell);
        if (place.isEmpty()) {
            return SpellPoints.Result.NOT_IN_TREE;
        }
        Map<ResourceKey<Spell>, Integer> known = onto(tree.known());
        List<ResourceKey<Spell>> spells = tree.places().stream().map(SpellPoints.Place::spell).toList();
        return SpellPoints.check(SpellPoints.spent(known, spells, tree.first()), tree.unspent() - points(),
                known.getOrDefault(spell, 0), place.get().maxRank(), place.get().row(),
                SpellPoints.requirementsMet(known, place.get()));
    }

    /** The plan with one more rank of {@code spell}, or unchanged when the rules refuse the point. */
    public SpellPlan add(Tree tree, ResourceKey<Spell> spell) {
        return check(tree, spell) == SpellPoints.Result.SPENT ? with(spell, ranks(spell) + 1) : this;
    }

    /**
     * The plan without the last planned rank of {@code spell}, and without the planned ranks that rested on it and no
     * longer hold: a spell in a row the points left no longer open, or whose arrow's spell is unknown again. A rank the
     * player knows is not in the plan, so it stays.
     */
    public SpellPlan takeBack(Tree tree, ResourceKey<Spell> spell) {
        return ranks.containsKey(spell) ? with(spell, ranks(spell) - 1).fitting(tree) : this;
    }

    /**
     * What spending the whole plan would lead to: {@code SPENT} when its points go through one by one in some order,
     * else why the first of the points left over is refused.
     */
    public SpellPoints.Result check(Tree tree) {
        SpellPlan fits = fitting(tree);
        return ranks.keySet().stream().filter(spell -> fits.ranks(spell) < ranks(spell)).findFirst()
                .map(spell -> fits.check(tree, spell)).orElse(SpellPoints.Result.SPENT);
    }

    /**
     * The planned ranks the rules allow, spent one by one. Trying them in any order until none goes through finds them
     * all: a point only opens rows and arrows, it never closes one.
     */
    public SpellPlan fitting(Tree tree) {
        SpellPlan fits = EMPTY;
        SpellPlan before;
        do {
            before = fits;
            for (ResourceKey<Spell> spell : ranks.keySet()) {
                while (fits.ranks(spell) < ranks(spell) && fits.check(tree, spell) == SpellPoints.Result.SPENT) {
                    fits = fits.with(spell, fits.ranks(spell) + 1);
                }
            }
        } while (!fits.equals(before));
        return fits;
    }

    private SpellPlan with(ResourceKey<Spell> spell, int planned) {
        Map<ResourceKey<Spell>, Integer> changed = new LinkedHashMap<>(ranks);
        if (planned > 0) {
            changed.put(spell, planned);
        } else {
            changed.remove(spell);
        }
        return new SpellPlan(changed);
    }
}
