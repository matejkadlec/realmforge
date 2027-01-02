package io.github.matejkadlec.realmforge.qa.gametest;

import static io.github.matejkadlec.realmforge.qa.gametest.CastGameTests.caster;
import static io.github.matejkadlec.realmforge.qa.gametest.CastGameTests.husk;
import static io.github.matejkadlec.realmforge.qa.gametest.CastGameTests.learn;
import static io.github.matejkadlec.realmforge.qa.gametest.CastGameTests.logout;

import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.spell.CastFailure;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.Casting;
import io.github.matejkadlec.realmforge.spell.ResourceTypes;
import io.github.matejkadlec.realmforge.spell.Resources;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellRequirement;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-805: what a ranged class's spells need. {@code test_ranged_shot} is cast only with a bow or crossbow in the main
 * hand and wears it by one; a cast time or a channel stops a drawn bow and keeps it from being drawn until the cast
 * ends, while an instant spell and a swing leave the draw alone; {@code test_leap_back} throws its caster back against
 * its look, farther at rank 2. What a real client does with a refused draw no GameTest shows.
 */
public final class RangedWeaponGameTests {
    private RangedWeaponGameTests() {
    }

    /** A sword, a trident, an empty hand and a bow in the off hand are refused; a bow and a crossbow shoot. */
    @QaGameTest
    public static void aRangedSpellNeedsABowOrCrossbowInTheMainHand(GameTestHelper helper) {
        ServerPlayer player = caster(helper, "qa-ranged-requires");
        learn(helper, player, GeneratedSpells.TEST_RANGED_SHOT);
        for (ItemStack none : List.of(ItemStack.EMPTY, new ItemStack(Items.IRON_SWORD), new ItemStack(Items.TRIDENT))) {
            player.setItemInHand(InteractionHand.MAIN_HAND, none);
            assertRefused(helper, player);
        }
        ItemStack offhand = new ItemStack(Items.BOW);
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        player.setItemInHand(InteractionHand.OFF_HAND, offhand);
        assertRefused(helper, player);
        helper.assertValueEqual(offhand.getDamageValue(), 0, "a refused cast wears nothing");
        player.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);

        for (Item item : List.of(Items.BOW, Items.CROSSBOW)) {
            ItemStack weapon = new ItemStack(item);
            helper.assertTrue(weapon.is(SpellRequirement.RANGED_WEAPONS), item + " is a ranged weapon");
            player.setItemInHand(InteractionHand.MAIN_HAND, weapon);
            shoot(helper, player);
            helper.assertValueEqual(weapon.getDamageValue(), 1, "a cast wears " + item + " by one");
            shoot(helper, player);
            helper.assertValueEqual(weapon.getDamageValue(), 2, "and the next by one more");
        }
        logout(player);
        helper.succeed();
    }

    /** A creative player's bow never wears, and a spell that needs no bow does not wear the one in hand. */
    @QaGameTest
    public static void onlyASpellThatNeedsTheBowWearsIt(GameTestHelper helper) {
        ServerPlayer player = caster(helper, "qa-ranged-wear");
        learn(helper, player, GeneratedSpells.TEST_RANGED_SHOT);
        learn(helper, player, GeneratedSpells.TEST_FORWARD_MISSILE);
        ItemStack bow = new ItemStack(Items.BOW);
        player.setItemInHand(InteractionHand.MAIN_HAND, bow);
        CastResult other = SpellCaster.cast(player, GeneratedSpells.TEST_FORWARD_MISSILE, SpellAim.NONE);
        helper.assertTrue(other.success(), "test_forward_missile was refused: " + other.failure());
        helper.assertValueEqual(bow.getDamageValue(), 0, "a spell that needs no bow leaves it alone");
        player.setGameMode(GameType.CREATIVE);
        shoot(helper, player);
        helper.assertValueEqual(bow.getDamageValue(), 0, "a creative player's bow does not wear");
        logout(player);
        helper.succeed();
    }

    /**
     * A cast time and a channel stop a drawn bow and a loading crossbow without a shot and refuse a new draw, and the
     * draw starts again once the cast ended.
     */
    @QaGameTest
    public static void aCastStopsTheDrawUntilItEnds(GameTestHelper helper) {
        ServerPlayer player = caster(helper, "qa-ranged-draw");
        Husk target = husk(helper, new BlockPos(2, 1, 3));
        for (Item item : List.of(Items.BOW, Items.CROSSBOW)) {
            for (ResourceKey<Spell> spell : List.of(GeneratedSpells.TEST_SLOW_BOLT, GeneratedSpells.TEST_DRAIN)) {
                String what = item + " and " + spell.identifier();
                learn(helper, player, spell);
                Resources.set(player, ResourceTypes.MANA, 100);
                Spells.resetCooldowns(player);
                player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item));
                player.startUsingItem(InteractionHand.MAIN_HAND);
                helper.assertTrue(player.isUsingItem(), what + ": drawn before the cast");
                CastResult result = SpellCaster.cast(player, spell, target);
                helper.assertTrue(result.begun(), what + ": the cast did not begin: " + result);
                helper.assertFalse(player.isUsingItem(), what + ": the cast stopped the draw");
                player.startUsingItem(InteractionHand.MAIN_HAND);
                helper.assertFalse(player.isUsingItem(), what + ": no draw during the cast");
                Spells.cancelCast(player);
                player.startUsingItem(InteractionHand.MAIN_HAND);
                helper.assertTrue(player.isUsingItem(), what + ": drawn again once the cast ended");
                player.stopUsingItem();
            }
        }
        logout(player);
        helper.succeed();
    }

    /** The draw is refused for the whole cast time and allowed once the cast completed by itself. */
    @QaGameTest
    public static void theDrawIsFreeOnceTheCastCompletes(GameTestHelper helper) {
        ServerPlayer player = caster(helper, "qa-ranged-complete");
        Husk target = husk(helper, new BlockPos(2, 1, 3));
        learn(helper, player, GeneratedSpells.TEST_SLOW_BOLT);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BOW));
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.TEST_SLOW_BOLT, target).begun(), "the cast began");
        // test_slow_bolt casts for 40 ticks.
        helper.runAfterDelay(30, () -> {
            helper.assertTrue(Casting.isCasting(player), "the cast still runs");
            player.startUsingItem(InteractionHand.MAIN_HAND);
            helper.assertFalse(player.isUsingItem(), "no draw late in the cast");
        });
        helper.runAfterDelay(45, () -> {
            helper.assertFalse(Casting.isCasting(player), "the cast completed");
            player.startUsingItem(InteractionHand.MAIN_HAND);
            helper.assertTrue(player.isUsingItem(), "the bow is drawn after it");
            logout(player);
            helper.succeed();
        });
    }

    /** An instant spell, its animation's window and a swing leave the draw alone; food is eaten through a cast. */
    @QaGameTest
    public static void instantSpellsAndOtherItemsKeepTheirUse(GameTestHelper helper) {
        ServerPlayer player = caster(helper, "qa-ranged-instant");
        Husk target = husk(helper, new BlockPos(2, 1, 3));
        learn(helper, player, GeneratedSpells.TEST_RANGED_SHOT);
        learn(helper, player, GeneratedSpells.TEST_SLOW_BOLT);
        learn(helper, player, GeneratedSpells.SLAM);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BOW));
        player.startUsingItem(InteractionHand.MAIN_HAND);
        shoot(helper, player);
        helper.assertTrue(player.isUsingItem(), "an instant spell leaves the bow drawn");
        player.stopUsingItem();
        helper.assertTrue(Casting.meleeBlocked(player), "the instant animation's window is open");
        player.startUsingItem(InteractionHand.MAIN_HAND);
        helper.assertTrue(player.isUsingItem(), "and a draw starts within it");
        player.stopUsingItem();

        Spells.resetCooldowns(player);
        Resources.set(player, ResourceTypes.RAGE, 100);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_SWORD));
        player.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.BOW));
        player.startUsingItem(InteractionHand.OFF_HAND);
        CastResult swing = SpellCaster.cast(player, GeneratedSpells.SLAM, SpellAim.NONE);
        helper.assertTrue(swing.begun(), "Slam did not begin its swing: " + swing);
        helper.assertTrue(player.isUsingItem(), "a swing leaves the bow in the off hand drawn");
        player.stopUsingItem();
        Spells.cancelCast(player);

        Spells.resetCooldowns(player);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BREAD));
        player.startUsingItem(InteractionHand.MAIN_HAND);
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.TEST_SLOW_BOLT, target).begun(), "the cast began");
        helper.assertTrue(player.isUsingItem(), "a cast time leaves other items in use");
        logout(player);
        helper.succeed();
    }

    /**
     * A backward dash throws its caster 5 to 7 blocks against its look on flat ground at rank 1, straight down or not,
     * and farther at rank 2. Husks cast it, since the server moves mobs, not players.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aLeapBackGoesAgainstTheLookAndFartherByRank(GameTestHelper helper) {
        // They look south, so they leap north.
        Husk level = leaper(helper, 3, 0);
        Husk down = leaper(helper, 8, 90);
        Husk second = leaper(helper, 13, 0);
        List<Vec3> starts = List.of(level.position(), down.position(), second.position());
        helper.runAfterDelay(5, () -> {
            leap(helper, level, 1);
            leap(helper, down, 1);
            leap(helper, second, 2);
        });
        helper.runAfterDelay(50, () -> {
            double first = leapt(helper, level, starts.get(0));
            double straightDown = leapt(helper, down, starts.get(1));
            double farther = leapt(helper, second, starts.get(2));
            helper.assertTrue(first >= 5 && first <= 7, "rank 1 leaps 5 to 7 blocks back, not " + first);
            helper.assertTrue(Math.abs(straightDown - first) < 0.01,
                    "looking straight down leaps as far, " + first + ", not " + straightDown);
            helper.assertTrue(farther > first + 1, "rank 2 leaps farther than " + first + ": " + farther);
            helper.succeed();
        });
    }

    /** A husk at the south end of the platform that faces south and looks down by {@code pitch} degrees. */
    private static Husk leaper(GameTestHelper helper, int x, float pitch) {
        Husk husk = SpellEffectGameTests.freeHusk(helper, new BlockPos(x, 1, 15));
        husk.snapTo(helper.absoluteVec(new Vec3(x + 0.5, 1, 15.5)), 0, pitch);
        return husk;
    }

    private static void leap(GameTestHelper helper, LivingEntity caster, int level) {
        // The idle AI may have turned it since.
        caster.setYRot(0);
        Holder.Reference<Spell> spell = Spells.get(helper.getLevel().registryAccess(), GeneratedSpells.TEST_LEAP_BACK)
                .orElseThrow();
        CastResult result = SpellCaster.cast(caster, spell, level, SpellAim.NONE);
        helper.assertTrue(result.success(), "test_leap_back was refused: " + result.failure());
    }

    /** How far north {@code caster} came from {@code start}; it landed and went nowhere else. */
    private static double leapt(GameTestHelper helper, LivingEntity caster, Vec3 start) {
        Vec3 moved = caster.position().subtract(start);
        helper.assertTrue(caster.onGround() && Math.abs(moved.x) < 0.1 && Math.abs(moved.y) < 0.01,
                "it landed straight behind its start: " + moved);
        return -moved.z;
    }

    private static void shoot(GameTestHelper helper, ServerPlayer player) {
        Spells.resetCooldowns(player);
        CastResult result = SpellCaster.cast(player, GeneratedSpells.TEST_RANGED_SHOT, SpellAim.NONE);
        helper.assertTrue(result.success(), "test_ranged_shot was refused: " + result.failure());
    }

    private static void assertRefused(GameTestHelper helper, ServerPlayer player) {
        CastResult result = SpellCaster.cast(player, GeneratedSpells.TEST_RANGED_SHOT, SpellAim.NONE);
        helper.assertValueEqual(result.failure(), Optional.of(CastFailure.NO_RANGED_WEAPON),
                "why " + player.getMainHandItem() + " in the main hand does not shoot");
    }
}
