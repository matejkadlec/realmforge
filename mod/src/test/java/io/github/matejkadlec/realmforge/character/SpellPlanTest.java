package io.github.matejkadlec.realmforge.character;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.net.SpendSpellPointsPayload;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellRegistries;
import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.resources.ResourceKey;
import org.junit.jupiter.api.Test;

/**
 * Planned spell points (RLM-699): planning ranks, rows and arrows a plan opens, taking a rank back with what rested on
 * it, and what the server makes of a whole plan.
 */
class SpellPlanTest {
    private static final ResourceKey<Spell> FIRST = spell("frostbolt");
    private static final ResourceKey<Spell> OTHER = spell("cone_of_cold");
    private static final ResourceKey<Spell> ROW_TWO = spell("frost_nova");
    private static final ResourceKey<Spell> BESIDE = spell("shatter");
    private static final ResourceKey<Spell> ROW_THREE = spell("ice_lance");
    private static final ResourceKey<Spell> OUTSIDE = spell("will_to_survive");
    private static final List<SpellPoints.Place> PLACES = List.of(
            new SpellPoints.Place(FIRST, 1, List.of(), 5),
            new SpellPoints.Place(OTHER, 1, List.of(), 3),
            new SpellPoints.Place(ROW_TWO, 2, List.of(), 3),
            new SpellPoints.Place(BESIDE, 2, List.of(ROW_TWO), 2),
            new SpellPoints.Place(ROW_THREE, 3, List.of(), 5));
    /** A level 18 Mage who has just picked Frost: Frostbolt at its free rank and 17 points. */
    private static final SpellPlan.Tree FRESH = tree(Map.of(FIRST, 1), 17);

    private static ResourceKey<Spell> spell(String path) {
        return ResourceKey.create(SpellRegistries.SPELL, Realmforge.id(path));
    }

    private static SpellPlan.Tree tree(Map<ResourceKey<Spell>, Integer> known, int unspent) {
        return new SpellPlan.Tree(known, PLACES, Optional.of(FIRST), unspent);
    }

    /** The plan with {@code times} more ranks of {@code spell}, each of which the rules must take. */
    private static SpellPlan plan(SpellPlan plan, SpellPlan.Tree tree, ResourceKey<Spell> spell, int times) {
        SpellPlan planned = plan;
        for (int n = 0; n < times; n++) {
            assertEquals(SpellPoints.Result.SPENT, planned.check(tree, spell), spell + ", point " + (n + 1));
            planned = planned.add(tree, spell);
        }
        return planned;
    }

    @Test
    void whatIsMissingBetweenTwoStatesIsAPlan() {
        // The window shows the confirmed ranks until the server's answer holds them (RLM-699).
        Map<ResourceKey<Spell>, Integer> wanted = Map.of(FIRST, 3, OTHER, 2);
        assertEquals(Map.of(FIRST, 2, OTHER, 2), SpellPlan.between(Map.of(FIRST, 1), wanted).ranks());
        assertEquals(Map.of(OTHER, 1), SpellPlan.between(Map.of(FIRST, 3, OTHER, 1), wanted).ranks());
        assertTrue(SpellPlan.between(Map.of(FIRST, 3, OTHER, 3, ROW_TWO, 1), wanted).isEmpty());
    }

    @Test
    void severalRanksGoIntoOneSpellUpToItsHighest() {
        SpellPlan plan = plan(SpellPlan.EMPTY, FRESH, FIRST, 4);
        assertEquals(4, plan.ranks(FIRST), "ranks 2 to 5");
        assertEquals(4, plan.points());
        assertEquals(Map.of(FIRST, 5), plan.onto(FRESH.known()));
        assertEquals(SpellPoints.Result.MAX_RANK, plan.check(FRESH, FIRST));
        assertSame(plan, plan.add(FRESH, FIRST), "a refused point leaves the plan");
        assertEquals(SpellPoints.Result.SPENT, plan.check(FRESH), "the server takes it");
    }

    @Test
    void aPlanTakesNoMorePointsThanThereAre() {
        SpellPlan.Tree two = tree(Map.of(FIRST, 1), 2);
        SpellPlan plan = plan(SpellPlan.EMPTY, two, OTHER, 2);
        assertEquals(SpellPoints.Result.NO_POINTS, plan.check(two, OTHER));
        assertEquals(SpellPoints.Result.NO_POINTS, plan.check(two, FIRST));
    }

    /** Five planned points open row 2, and a planned Frost Nova opens Shatter, whose arrow needs it. */
    @Test
    void aPlanOpensTheNextRowAndAnArrow() {
        SpellPlan four = plan(SpellPlan.EMPTY, FRESH, FIRST, 4);
        assertEquals(SpellPoints.Result.ROW_CLOSED, four.check(FRESH, ROW_TWO), "4 planned points open nothing");
        SpellPlan five = plan(four, FRESH, OTHER, 1);
        assertEquals(SpellPoints.Result.SPENT, five.check(FRESH, ROW_TWO), "the fifth opens row 2");
        assertEquals(SpellPoints.Result.NEEDS_SPELL, five.check(FRESH, BESIDE), "Shatter waits for Frost Nova");
        SpellPlan both = plan(plan(five, FRESH, ROW_TWO, 1), FRESH, BESIDE, 1);
        assertEquals(SpellPoints.Result.SPENT, both.check(FRESH));
    }

    /** Points already spent count with the planned ones. */
    @Test
    void aPlanStandsOnTheKnownRanks() {
        SpellPlan.Tree four = tree(Map.of(FIRST, 5), 3);
        SpellPlan plan = plan(plan(SpellPlan.EMPTY, four, OTHER, 1), four, ROW_TWO, 2);
        assertEquals(3, plan.points());
        assertEquals(SpellPoints.Result.NO_POINTS, plan.check(four, ROW_TWO));
    }

    /** Without the fifth point row 2 closes, so Frost Nova goes too, and Shatter, whose arrow needs it. */
    @Test
    void takingBackARankTakesWhatRestedOnIt() {
        SpellPlan five = plan(plan(SpellPlan.EMPTY, FRESH, FIRST, 4), FRESH, OTHER, 1);
        SpellPlan all = plan(plan(five, FRESH, ROW_TWO, 2), FRESH, BESIDE, 1);
        assertEquals(new SpellPlan(Map.of(FIRST, 4)), all.takeBack(FRESH, OTHER));
        assertEquals(new SpellPlan(Map.of(FIRST, 4, OTHER, 1, ROW_TWO, 1, BESIDE, 1)), all.takeBack(FRESH, ROW_TWO),
                "Frost Nova's last rank alone: rank 1 still holds Shatter");
        assertEquals(new SpellPlan(Map.of(FIRST, 4, OTHER, 1)),
                all.takeBack(FRESH, ROW_TWO).takeBack(FRESH, ROW_TWO), "without Frost Nova no Shatter");
        SpellPlan spare = plan(all, FRESH, OTHER, 1);
        assertEquals(all, spare.takeBack(FRESH, OTHER), "a sixth point in row 1 holds nothing up");
    }

    @Test
    void aKnownRankIsNotTakenBack() {
        SpellPlan plan = plan(SpellPlan.EMPTY, FRESH, OTHER, 1);
        assertSame(plan, plan.takeBack(FRESH, FIRST), "Frostbolt's rank 1 is known, not planned");
        assertTrue(plan.takeBack(FRESH, OTHER).isEmpty());
    }

    /** The order a plan arrives in means nothing: the server finds one that works, over a row and an arrow. */
    @Test
    void theServerFindsAnOrderThatWorks() {
        Map<ResourceKey<Spell>, Integer> backwards = new LinkedHashMap<>();
        backwards.put(ROW_THREE, 2);
        backwards.put(BESIDE, 2);
        backwards.put(ROW_TWO, 3);
        backwards.put(OTHER, 2);
        backwards.put(FIRST, 4);
        assertEquals(SpellPoints.Result.SPENT, new SpellPlan(backwards).check(FRESH));
        assertEquals(new SpellPlan(backwards), new SpellPlan(backwards).fitting(FRESH));
    }

    /** One rank the rules refuse refuses the plan, with the reason of that rank. */
    @Test
    void theServerRefusesAPlanTheRulesDoNotAllow() {
        assertEquals(SpellPoints.Result.ROW_CLOSED, new SpellPlan(Map.of(FIRST, 4, ROW_TWO, 1)).check(FRESH));
        assertEquals(SpellPoints.Result.NEEDS_SPELL,
                new SpellPlan(Map.of(FIRST, 4, OTHER, 1, BESIDE, 1)).check(FRESH));
        assertEquals(SpellPoints.Result.MAX_RANK, new SpellPlan(Map.of(FIRST, 5)).check(FRESH));
        assertEquals(SpellPoints.Result.NO_POINTS, new SpellPlan(Map.of(OTHER, 2)).check(tree(Map.of(FIRST, 1), 1)));
        assertEquals(SpellPoints.Result.NOT_IN_TREE, SpellPlan.of(OUTSIDE).check(FRESH));
        // A client may claim anything: huge ranks neither overflow into points nor hold the server up.
        assertEquals(SpellPoints.Result.MAX_RANK,
                new SpellPlan(Map.of(FIRST, Integer.MAX_VALUE, OTHER, Integer.MAX_VALUE)).check(FRESH));
    }

    @Test
    void aPlanHoldsWholeRanks() {
        assertThrows(IllegalArgumentException.class, () -> new SpellPlan(Map.of(FIRST, 0)));
        assertThrows(IllegalArgumentException.class, () -> new SpellPlan(Map.of(FIRST, -1)));
    }

    @Test
    void thePayloadCarriesTheWholePlan() {
        SpellPlan plan = plan(plan(SpellPlan.EMPTY, FRESH, FIRST, 4), FRESH, OTHER, 1);
        ByteBuf buffer = Unpooled.buffer();
        SpendSpellPointsPayload.STREAM_CODEC.encode(buffer, new SpendSpellPointsPayload(plan));
        assertEquals(plan, SpendSpellPointsPayload.STREAM_CODEC.decode(buffer).plan());
        assertEquals(0, buffer.readableBytes());
    }
}
