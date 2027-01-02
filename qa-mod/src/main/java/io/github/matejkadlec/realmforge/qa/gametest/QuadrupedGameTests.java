package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.CustomMobSpec;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCast;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.EnumSet;
import java.util.Set;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-933: mobs on four legs ({@code model.rig: quadruped}), with the test hound and the test boulder. They fight as any
 * melee mob does, and take their rig's poses for the spells they cast: the hound crouches for Test Lunge Leap, which
 * names no animation, and the boulder curls up for Test Roll. How the poses look is {@code QaMobShots}' part.
 */
public final class QuadrupedGameTests {
    private static final Vec3 START = new Vec3(4.5, 1, 8.5);
    /** Nearer than their abilities' least range, so they walk up to it and hit. */
    private static final Vec3 NEAR = new Vec3(8, 1, 8.5);
    private static final Vec3 AIM = new Vec3(9.5, 1, 8.5);

    private QuadrupedGameTests() {
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aHoundWalksToItsTargetAndBitesIt(GameTestHelper helper) {
        walksAndHits(helper, GeneratedMobs.TEST_HOUND.get(), "qa-hound-bites");
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aBoulderWalksToItsTargetAndButtsIt(GameTestHelper helper) {
        walksAndHits(helper, GeneratedMobs.TEST_BOULDER.get(), "qa-boulder-butts");
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aHoundCrouchesForASpellWithoutAnAnimationAndLeaps(GameTestHelper helper) {
        castsAndLunges(helper, GeneratedMobs.TEST_HOUND.get(), GeneratedSpells.TEST_LUNGE_LEAP,
                SpellCast.Animation.CROUCH);
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aBoulderCurlsUpAndRolls(GameTestHelper helper) {
        castsAndLunges(helper, GeneratedMobs.TEST_BOULDER.get(), GeneratedSpells.TEST_ROLL,
                SpellCast.Animation.CURL);
    }

    /** A rig shows its own casts alone: for another's, its usual one. */
    @QaGameTest
    public static void aRigShowsOnlyItsOwnCastAnimations(GameTestHelper helper) {
        for (SpellCast.Animation animation : SpellCast.Animation.values()) {
            helper.assertValueEqual(CustomMobSpec.Rig.BIPED.shown(animation),
                    animation == SpellCast.Animation.SLAM ? SpellCast.Animation.SLAM : SpellCast.Animation.RAISE,
                    "a biped's for " + animation);
            helper.assertValueEqual(CustomMobSpec.Rig.QUADRUPED.shown(animation),
                    animation == SpellCast.Animation.CURL ? SpellCast.Animation.CURL : SpellCast.Animation.CROUCH,
                    "a quadruped's for " + animation);
        }
        helper.succeed();
    }

    private static void walksAndHits(GameTestHelper helper, EntityType<MeleeMob> type, String name) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, NEAR);
        player.setGameMode(GameType.SURVIVAL);
        // A fake player's client never reports that it loaded, which keeps the player invulnerable.
        player.connection.markClientLoaded();
        MeleeMob mob = helper.spawn(type, START);
        mob.setAsleep(false);
        mob.targetSelector.removeAllGoals(goal -> true);
        mob.setTarget(player);
        Vec3 from = mob.position();
        helper.succeedWhen(() -> {
            helper.assertTrue(mob.getLastHurtMob() == player && player.getHealth() < player.getMaxHealth(),
                    "it hits its target");
            helper.assertTrue(mob.position().subtract(from).horizontalDistance() > 0.5, "it walked up to it");
            player.level().getServer().getPlayerList().remove(player);
        });
    }

    private static void castsAndLunges(GameTestHelper helper, EntityType<MeleeMob> type, ResourceKey<Spell> spell,
            SpellCast.Animation expected) {
        MeleeMob mob = helper.spawn(type, START);
        // The boulder lurks (LurkGameTests).
        mob.setAsleep(false);
        mob.targetSelector.removeAllGoals(goal -> true);
        mob.goalSelector.removeAllGoals(goal -> true);
        Set<SpellCast.Animation> shown = EnumSet.noneOf(SpellCast.Animation.class);
        boolean[] lunged = {false};
        helper.onEachTick(() -> {
            mob.castAnimation().ifPresent(shown::add);
            lunged[0] |= mob.isLunging();
        });
        helper.runAfterDelay(5, () -> SpellCaster.cast(mob,
                Spells.get(mob.registryAccess(), spell).orElseThrow(), 1, SpellAim.at(helper.absoluteVec(AIM))));
        helper.succeedWhen(() -> {
            helper.assertTrue(lunged[0] && !mob.isLunging(), "it lunged and is done");
            helper.assertValueEqual(shown, Set.of(expected), "the poses of its cast");
            helper.assertTrue(mob.castAnimation().isEmpty(), "its pose ends with its cast");
            double x = helper.relativeVec(mob.position()).x;
            helper.assertTrue(x > AIM.x - 1, "it came to where it aimed, at " + x);
        });
    }
}
