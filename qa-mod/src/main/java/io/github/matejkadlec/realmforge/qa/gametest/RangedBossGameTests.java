package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.spell.Targets;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-821 (architecture 14.3): a boss that fights from a distance, on the test boss {@code realmforge:test_oracle}
 * ({@code content/bosses/test_oracle.yaml}): it stands within 10 blocks of its target, bolts it every 2 s and, below half
 * health, blinks. Its arena has a radius of 12. Its target goals are gone, so a player of another test never draws it
 * into a fight; the tests give it its target.
 */
public final class RangedBossGameTests {
    private static final double REACH = 10;
    /** The ticks it gets to turn to a target, wherever that stands. */
    private static final int TURN = 10;

    private RangedBossGameTests() {
    }

    /** With its target right beside it, it stands where it is, faces it and casts, and never hits it in melee. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aRangedBossNeverHitsInMelee(GameTestHelper helper) {
        BossMob oracle = oracle(helper, new Vec3(8.5, 1, 8.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 9.7));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> oracle.setTarget(husk))
                .thenIdle(TURN)
                .thenExecuteFor(100, () -> {
                    DamageSource hurt = husk.getLastDamageSource();
                    helper.assertFalse(hurt != null && hurt.is(DamageTypes.MOB_ATTACK), "a melee hit: " + hurt);
                    helper.assertFalse(oracle.swinging, "it swings no arm");
                    assertStandsFacing(helper, oracle, new Vec3(8.5, 1, 8.5), husk);
                })
                .thenExecute(() -> helper.assertTrue(husk.getHealth() < husk.getMaxHealth(), "its bolts hit"))
                .thenSucceed();
    }

    /** It stands and faces a target in sight and within its reach, however the target moves there. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aRangedBossStandsWithinItsReach(GameTestHelper helper) {
        Vec3 start = new Vec3(8.5, 1, 2.5);
        BossMob oracle = oracle(helper, start);
        Husk husk = husk(helper, new Vec3(8.5, 1, 11.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> oracle.setTarget(husk))
                .thenIdle(TURN)
                .thenExecuteFor(40, () -> assertStandsFacing(helper, oracle, start, husk))
                .thenExecute(() -> place(helper, husk, new Vec3(2.5, 1, 6.5)))
                .thenIdle(TURN)
                .thenExecuteFor(40, () -> assertStandsFacing(helper, oracle, start, husk))
                .thenSucceed();
    }

    /** It walks towards a target beyond its reach until that is well within it, and then stands. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aRangedBossClosesInOnAFarTarget(GameTestHelper helper) {
        BossMob oracle = oracle(helper, new Vec3(8.5, 1, 2.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 14));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    helper.assertTrue(Targets.distance(oracle, husk) > REACH, "the husk is out of reach");
                    oracle.setTarget(husk);
                })
                .thenWaitUntil(() -> helper.assertTrue(Targets.distance(oracle, husk) <= REACH * 0.8,
                        "it closed in: " + Targets.distance(oracle, husk)))
                .thenExecuteAfter(10, () -> helper.assertTrue(Targets.distance(oracle, husk) > REACH * 0.6,
                        "and stood there: " + Targets.distance(oracle, husk)))
                .thenSucceed();
    }

    /** A target that goes behind a wall within its reach: it walks round the wall until it sees it again. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void aRangedBossGoesAfterATargetOutOfSight(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(4, 1, 8, 12, 4, 8)) {
            helper.setBlock(pos, Blocks.STONE);
        }
        Vec3 start = new Vec3(8.5, 1, 4.5);
        BossMob oracle = oracle(helper, start);
        Husk husk = husk(helper, new Vec3(2.5, 1, 4.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> oracle.setTarget(husk))
                .thenIdle(TURN)
                .thenExecuteFor(20, () -> assertStandsFacing(helper, oracle, start, husk))
                .thenExecute(() -> {
                    place(helper, husk, new Vec3(8.5, 1, 11.5));
                    helper.assertFalse(oracle.hasLineOfSight(husk), "the wall hides the husk");
                })
                .thenWaitUntil(() -> helper.assertTrue(oracle.hasLineOfSight(husk), "it sees the husk again"))
                .thenSucceed();
    }

    /**
     * The only way to a target it does not see leads round a wall that ends outside its arena (radius 12, its home at
     * x = 2.5): it walks as far as the arena goes and stays there, so it never resets.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 400)
    public static void aRangedBossNeverWalksOutOfItsArena(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(0, 1, 8, 14, 4, 8)) {
            helper.setBlock(pos, Blocks.STONE);
        }
        BossMob oracle = oracle(helper, new Vec3(2.5, 1, 6.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 10.5));
        double[] farthest = new double[1];
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    oracle.setTarget(husk);
                    oracle.setHealth(oracle.getMaxHealth() * 0.9F);
                })
                .thenExecuteFor(200, () -> {
                    helper.assertTrue(oracle.inArena(oracle), "inside the arena: "
                            + helper.relativeVec(oracle.position()));
                    helper.assertTrue(oracle.getHealth() < oracle.getMaxHealth(), "it never reset");
                    farthest[0] = Math.max(farthest[0], oracle.position().distanceTo(oracle.middle().orElseThrow()));
                })
                .thenExecute(() -> {
                    double at = oracle.position().distanceTo(oracle.middle().orElseThrow());
                    helper.assertTrue(farthest[0] > REACH && at > REACH, "it went to the arena's edge: " + farthest[0]
                            + ", now " + at);
                })
                .thenSucceed();
    }

    /** Below half health its second phase begins, whose first ability is a blink. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aRangedBossBlinksAsAnAbility(GameTestHelper helper) {
        BossMob oracle = oracle(helper, new Vec3(8.5, 1, 8.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 4.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    oracle.setTarget(husk);
                    oracle.setHealth(oracle.getMaxHealth() * 0.4F);
                })
                .thenWaitUntil(() -> helper.assertTrue(
                        oracle.position().distanceTo(oracle.middle().orElseThrow()) >= 1, "it blinked"))
                .thenExecute(() -> {
                    helper.assertValueEqual(oracle.phaseIndex(), 1, "its phase");
                    helper.assertTrue(oracle.getHealth() < oracle.getMaxHealth(), "it did not reset");
                })
                .thenSucceed();
    }

    private static void assertStandsFacing(GameTestHelper helper, BossMob boss, Vec3 where, LivingEntity target) {
        helper.assertTrue(helper.relativeVec(boss.position()).distanceTo(where) < 0.1,
                "it stands: " + helper.relativeVec(boss.position()));
        Vec3 to = target.position().subtract(boss.position());
        float yaw = (float) (Mth.atan2(to.z, to.x) * Mth.RAD_TO_DEG) - 90;
        helper.assertTrue(Math.abs(Mth.wrapDegrees(boss.getYRot() - yaw)) < 5, "it faces its target: "
                + boss.getYRot() + ", not " + yaw);
    }

    private static void place(GameTestHelper helper, Husk husk, Vec3 where) {
        Vec3 at = helper.absoluteVec(where);
        husk.snapTo(at.x, at.y, at.z, 0, 0);
    }

    /** A husk that stands still and outlives the oracle's bolts. */
    private static Husk husk(GameTestHelper helper, Vec3 where) {
        Husk husk = helper.spawn(EntityType.HUSK, where);
        husk.setNoAi(true);
        husk.getAttribute(Attributes.MAX_HEALTH).setBaseValue(1000);
        husk.setHealth(husk.getMaxHealth());
        return husk;
    }

    private static BossMob oracle(GameTestHelper helper, Vec3 where) {
        BossMob oracle = (BossMob) helper.spawn(GeneratedMobs.TEST_ORACLE.get(), where);
        oracle.targetSelector.removeAllGoals(goal -> true);
        return oracle;
    }
}
