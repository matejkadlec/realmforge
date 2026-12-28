package io.github.matejkadlec.realmforge.qa.gametest;

import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.CENTRE;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.assertCast;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.husk;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.learn;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.logout;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.mage;
import static io.github.matejkadlec.realmforge.qa.gametest.SwingAndSplashGameTests.warrior;

import io.github.matejkadlec.realmforge.combat.CombatConfig;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.qa.combat.CastLog;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.spell.CastEnd;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.Casting;
import io.github.matejkadlec.realmforge.spell.CombatState;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import java.util.List;
import java.util.Optional;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-445 and RLM-621: our spells and mobs make their sounds at the moments their visuals and moves happen, as the
 * server plays them ({@link SoundLog}): a cast's sound as it begins, a channel's at each tick, an instant spell's push,
 * a swing's whoosh and its hit's sound only when it strikes, a projectile's impact, the interrupt when a stun or another
 * cast cuts a cast, and a melee mob's attack sound as it swings. The content's own spells and mobs are cast and spawned, so these
 * also check the wiring of {@code content/spells/}, {@code content/mobs/} and {@code content/sounds/}.
 */
public final class SpellSoundGameTests {
    private static final Identifier FROSTBOLT_FORM = sound("spell.frostbolt.form");
    private static final Identifier FROSTBOLT_IMPACT = sound("spell.frostbolt.impact");
    private static final Identifier MISSILE_LAUNCH = sound("spell.arcane_missiles.launch");
    private static final Identifier MISSILE_IMPACT = sound("spell.arcane_missiles.impact");
    private static final Identifier INSTANT = sound("spell.cast.instant");
    private static final Identifier INTERRUPT = sound("spell.cast.interrupt");
    private static final Identifier SLAM_SWING = sound("spell.slam.swing");
    private static final Identifier SLAM_HIT = sound("spell.slam.hit");
    private static final Identifier SENTINEL_ATTACK = sound("entity.hewn_sentinel.attack");

    private SpellSoundGameTests() {
    }

    /** Frostbolt forms with its sound as its cast begins, shatters with its own where it hits, and never fizzles. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 120)
    public static void frostboltFormsAndShattersWhereItHits(GameTestHelper helper) {
        ServerPlayer player = mage(helper, "qa-sound-frostbolt");
        Husk target = husk(helper, new Vec3(4.5, 1, 5.5));
        learn(helper, player, GeneratedSpells.FROSTBOLT);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.FROSTBOLT, target);
        helper.assertTrue(near(helper, player, since).contains(FROSTBOLT_FORM), "Frostbolt formed without its sound: "
                + near(helper, player, since));
        helper.runAfterDelay(60, () -> {
            helper.assertTrue(near(helper, target, since).contains(FROSTBOLT_IMPACT),
                    "Frostbolt hit without its sound: " + near(helper, target, since));
            helper.assertFalse(near(helper, player, since).contains(INTERRUPT), "a completed cast fizzled");
            logout(player);
            helper.succeed();
        });
    }

    /** Each of Arcane Missiles' three crystals launches with its sound, one at each tick, and bursts with its own. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 120)
    public static void eachArcaneMissileLaunchesWithItsSound(GameTestHelper helper) {
        ServerPlayer player = mage(helper, "qa-sound-missiles");
        Husk target = husk(helper, new Vec3(4.5, 1, 5.5));
        learn(helper, player, GeneratedSpells.ARCANE_MISSILES);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.ARCANE_MISSILES, target);
        helper.runAfterDelay(60, () -> {
            helper.assertValueEqual(count(near(helper, player, since), MISSILE_LAUNCH), 3L, "launch sounds");
            helper.assertTrue(near(helper, target, since).contains(MISSILE_IMPACT),
                    "the missiles burst without their sound: " + near(helper, target, since));
            logout(player);
            helper.succeed();
        });
    }

    /** A stun cuts a cast: the interrupt sound plays where the caster stands (RLM-463: what gathered fades). */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 100)
    public static void aStunnedCastFizzlesWithTheInterruptSound(GameTestHelper helper) {
        ServerPlayer player = mage(helper, "qa-sound-interrupt");
        Husk target = husk(helper, new Vec3(4.5, 1, 5.5));
        learn(helper, player, GeneratedSpells.FROSTBOLT);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.FROSTBOLT, target);
        helper.runAfterDelay(5, () -> player.addEffect(new MobEffectInstance(GeneratedEffects.STUNNED, 40)));
        helper.runAfterDelay(10, () -> {
            helper.assertValueEqual(count(near(helper, player, since), INTERRUPT), 1L, "interrupt sounds");
            logout(player);
            helper.succeed();
        });
    }

    /** Another cast cuts Frostbolt with more than a quarter of a second left: the interrupt sound plays once (RLM-670). */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 100)
    public static void aCastCutByAnotherCastFizzlesWithTheInterruptSound(GameTestHelper helper) {
        ServerPlayer player = mage(helper, "qa-sound-cut-cast");
        Husk target = husk(helper, new Vec3(4.5, 1, 5.5));
        learn(helper, player, GeneratedSpells.FROSTBOLT);
        learn(helper, player, GeneratedSpells.ICE_BARRIER);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.FROSTBOLT, target);
        CombatState.Cast frostbolt = Casting.current(player).orElseThrow();
        helper.runAfterDelay(Spell.DEFAULT_GLOBAL_COOLDOWN_TICKS + 1, () -> {
            long left = frostbolt.endGameTime() - helper.getLevel().getGameTime();
            helper.assertTrue(left > CombatConfig.finishCastTicks(), "Frostbolt would finish first: " + left + " ticks");
            cutWith(helper, player, GeneratedSpells.ICE_BARRIER);
            assertCut(helper, player, GeneratedSpells.FROSTBOLT);
        });
        helper.runAfterDelay(Spell.DEFAULT_GLOBAL_COOLDOWN_TICKS + 5, () -> {
            helper.assertValueEqual(count(near(helper, player, since), INTERRUPT), 1L, "interrupt sounds");
            logout(player);
            helper.succeed();
        });
    }

    /**
     * A second swing cuts Slam's: nothing had gathered, so no interrupt sound plays (RLM-670). The global cooldown lasts
     * as long as Slam's swing, so the test clears it to cut the swing in its middle.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 100)
    public static void aSwingCutByAnotherSwingMakesNoInterruptSound(GameTestHelper helper) {
        ServerPlayer player = warrior(helper, "qa-sound-cut-swing", CENTRE);
        learn(helper, player, GeneratedSpells.SLAM);
        learn(helper, player, GeneratedSpells.RECKLESS_STRIKE);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.SLAM, null);
        helper.runAfterDelay(3, () -> {
            player.getData(SpellAttachments.COMBAT).clearCooldowns();
            cutWith(helper, player, GeneratedSpells.RECKLESS_STRIKE);
            assertCut(helper, player, GeneratedSpells.SLAM);
        });
        helper.runAfterDelay(20, () -> {
            helper.assertTrue(near(helper, player, since).contains(SLAM_SWING), "Slam never swung: "
                    + near(helper, player, since));
            helper.assertValueEqual(count(near(helper, player, since), INTERRUPT), 0L, "interrupt sounds");
            logout(player);
            helper.succeed();
        });
    }

    /** An instant spell's push of the hands (Ice Barrier) makes the short cast sound at once. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void anInstantSpellsPushMakesItsSound(GameTestHelper helper) {
        ServerPlayer player = mage(helper, "qa-sound-instant");
        learn(helper, player, GeneratedSpells.ICE_BARRIER);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, player, GeneratedSpells.ICE_BARRIER, null);
        helper.assertValueEqual(count(near(helper, player, since), INSTANT), 1L, "instant cast sounds");
        logout(player);
        helper.succeed();
    }

    /**
     * Slam whooshes as its swing begins and lands its hit's sound where the husk it strikes stands; a Slam that strikes
     * nothing makes no hit sound.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void slamWhooshesAndSoundsItsHitOnlyWhenItStrikes(GameTestHelper helper) {
        ServerPlayer striker = warrior(helper, "qa-sound-slam", CENTRE);
        ServerPlayer misser = warrior(helper, "qa-sound-slam-miss", new Vec3(1.5, 1, 7.5));
        Husk ahead = husk(helper, new Vec3(4.5, 1, 3.5));
        learn(helper, striker, GeneratedSpells.SLAM);
        learn(helper, misser, GeneratedSpells.SLAM);
        long since = helper.getLevel().getGameTime();
        assertCast(helper, striker, GeneratedSpells.SLAM, null);
        assertCast(helper, misser, GeneratedSpells.SLAM, null);
        helper.assertTrue(near(helper, striker, since).contains(SLAM_SWING), "Slam swung without its whoosh: "
                + near(helper, striker, since));
        helper.runAfterDelay(9, () -> {
            helper.assertTrue(ahead.getHealth() < SpellGameTests.HEALTH, "Slam missed the husk ahead");
            helper.assertValueEqual(count(near(helper, ahead, since), SLAM_HIT), 1L, "hit sounds at the husk");
            helper.assertValueEqual(count(near(helper, misser, since), SLAM_HIT), 0L,
                    "hit sounds of the Slam that struck nothing");
            logout(striker);
            logout(misser);
            helper.succeed();
        });
    }

    /** The Hewn Sentinel's swing makes its attack sound (RLM-621), the moment its arms swing for a hit. */
    @QaGameTest
    public static void theSentinelsSwingMakesItsAttackSound(GameTestHelper helper) {
        MeleeMob sentinel = helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), new Vec3(2.5, 1, 2.5));
        long since = helper.getLevel().getGameTime();
        sentinel.swing(InteractionHand.MAIN_HAND);
        helper.assertValueEqual(count(near(helper, sentinel, since), SENTINEL_ATTACK), 1L, "attack sounds");
        helper.succeed();
    }

    /** {@code player} casts {@code spell} at once, over the cast in progress, as from the spell bar. */
    private static void cutWith(GameTestHelper helper, ServerPlayer player, ResourceKey<Spell> spell) {
        CastResult result = SpellCaster.cast(player, spell, SpellAim.NONE, true);
        helper.assertTrue(result.success() && !result.queued(), spell.identifier() + " did not cut the cast: " + result);
    }

    /** Asserts that {@code player}'s last cast to end was {@code spell}'s, cancelled by another. */
    private static void assertCut(GameTestHelper helper, ServerPlayer player, ResourceKey<Spell> spell) {
        helper.assertValueEqual(CastLog.last(player), Optional.of(new CastLog.Ended(spell, CastEnd.CANCELLED)),
                "the cast that ended");
    }

    private static Identifier sound(String path) {
        return Identifier.fromNamespaceAndPath("realmforge", path);
    }

    /** The sounds played within 2 blocks of the middle of {@code entity}'s hitbox: a hit lands on its surface. */
    private static List<Identifier> near(GameTestHelper helper, LivingEntity entity, long since) {
        return SoundLog.near(helper.getLevel(), entity.getBoundingBox().getCenter(), 2, since);
    }

    private static long count(List<Identifier> sounds, Identifier sound) {
        return sounds.stream().filter(sound::equals).count();
    }
}
