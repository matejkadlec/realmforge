package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import io.github.matejkadlec.realmforge.mob.custom.CustomMobSpec;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import java.util.Optional;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForgeMod;

/**
 * RLM-934: a mob that lurks ({@code idle: lurk}), with the test boulder: it wakes for a player within 5 blocks, takes
 * 1 second for it, and sleeps again after 10 seconds without a target. It lies in the middle of the largest platform,
 * out of the wake range of other tests' players, and sees no farther than its own platform once it is awake.
 */
public final class LurkGameTests {
    private static final Vec3 MIDDLE = new Vec3(8.5, 1, 8.5);
    private static final Vec3 FAR = new Vec3(16.5, 1, 8.5);
    private static final Vec3 NEAR = new Vec3(13.5, 1, 8.5);
    private static final int WAKE_TICKS = 20;
    private static final int SLEEP_AFTER_TICKS = 200;
    private static final double STILL = 1e-6;

    private LurkGameTests() {
    }

    /** However it spawns, it sleeps; it neither moves nor turns, and keeps quiet. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void aLurkerSpawnsAsleepAndLiesStill(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        for (EntitySpawnReason reason : List.of(EntitySpawnReason.NATURAL, EntitySpawnReason.SPAWNER,
                EntitySpawnReason.SPAWN_ITEM_USE)) {
            MeleeMob spawned = helper.spawn(GeneratedMobs.TEST_BOULDER.get(), new Vec3(2.5, 1, 2.5), reason);
            helper.assertTrue(spawned.isAsleep(), "it sleeps when spawned by " + reason);
            spawned.discard();
        }
        CommandSourceStack source = level.getServer().createCommandSourceStack().withLevel(level)
                .withPosition(helper.absoluteVec(new Vec3(2.5, 1, 2.5))).withSuppressedOutput();
        level.getServer().getCommands().performPrefixedCommand(source, "summon realmforge:test_boulder ~ ~ ~");
        List<MeleeMob> summoned = level.getEntities(GeneratedMobs.TEST_BOULDER.get(),
                helper.getBounds(), mob -> true);
        helper.assertValueEqual(summoned.size(), 1, "boulders summoned");
        helper.assertTrue(summoned.getFirst().isAsleep(), "it sleeps when summoned");
        summoned.getFirst().discard();

        MeleeMob mob = boulder(helper);
        // Vanilla's natural spawner leaves the head turned aside, which the body would follow.
        mob.setYHeadRot(mob.getYRot() + 60);
        Vec3 start = mob.position();
        float yaw = mob.getYRot();
        helper.onEachTick(() -> {
            helper.assertTrue(mob.isAsleep(), "it sleeps on");
            helper.assertTrue(mob.getTarget() == null, "it has no target: " + mob.getTarget());
        });
        helper.runAfterDelay(200, () -> {
            helper.assertTrue(mob.position().distanceTo(start) < STILL, "it has not moved: " + mob.position());
            helper.assertTrue(mob.getYRot() == yaw && mob.yBodyRot == yaw && mob.getYHeadRot() == yaw,
                    "it has not turned from " + yaw + ": " + mob.getYRot() + ", " + mob.yBodyRot + ", "
                            + mob.getYHeadRot());
            helper.succeed();
        });
    }

    /** Nothing that bumps into it or strikes it slides it, until it is awake. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aSleepingLurkerIsNotPushed(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        helper.runAfterDelay(5, () -> {
            assertPlanted(helper, mob, true, "asleep");
            mob.wakeUp();
            assertPlanted(helper, mob, true, "waking");
        });
        helper.runAfterDelay(5 + WAKE_TICKS + 5, () -> {
            assertPlanted(helper, mob, false, "awake");
            helper.succeed();
        });
    }

    /**
     * Vanilla ages a mob towards despawning in the AI step that a sleeping one skips. It ages all the same, or sleeping
     * ones far from every player would fill the monster cap.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSleepingLurkerStillAgesTowardsDespawning(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        int asleep = aged(mob);
        mob.setAsleep(false);
        int awake = aged(mob);
        helper.assertTrue(awake > 0, "an awake one ages by " + awake);
        helper.assertValueEqual(asleep, awake, "ticks a sleeping one ages by");
        helper.succeed();
    }

    /** 8 blocks away a player is safe; 5 blocks away it wakes, and its first hit or cast takes a second at least. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void aPlayerWhoComesNearWakesIt(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        ServerPlayer player = player(helper, "qa-lurk-near", FAR, GameType.SURVIVAL);
        Vec3 start = mob.position();
        long[] woke = {0};
        helper.runAfterDelay(60, () -> {
            helper.assertTrue(mob.isAsleep() && mob.getTarget() == null, "it ignores a player 8 blocks away");
            QaPlayers.onPlatform(helper, player, NEAR);
        });
        helper.onEachTick(() -> {
            long now = helper.getTick();
            if (woke[0] == 0 && !mob.isAsleep()) {
                helper.assertTrue(now >= 60, "it woke before the player came near, at " + now);
                woke[0] = now;
            }
            if (woke[0] == 0 || now < woke[0] + WAKE_TICKS) {
                helper.assertTrue(mob.position().distanceTo(start) < STILL, "it waits where it lies");
                helper.assertFalse(attacks(mob, player), "it attacks at " + now + ", having woken at " + woke[0]);
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(woke[0] > 0 && attacks(mob, player), "it woke and attacks the player");
            helper.assertTrue(mob.getTarget() == player, "the player is its target");
            logout(player);
        });
    }

    /** A player in creative mode does not wake it, however near; in adventure mode the same player does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aPlayerInCreativeModeDoesNotWakeIt(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        ServerPlayer player = player(helper, "qa-lurk-creative", new Vec3(11, 1, 8.5), GameType.CREATIVE);
        helper.runAfterDelay(60, () -> {
            helper.assertTrue(mob.isAsleep(), "a player in creative mode leaves it asleep");
            player.setGameMode(GameType.ADVENTURE);
        });
        helper.runAfterDelay(65, () -> {
            helper.assertFalse(mob.isAsleep(), "a player in adventure mode wakes it");
            logout(player);
            helper.succeed();
        });
    }

    /** It takes damage as any mob does, and a hit wakes it, from however far away. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void damageWakesIt(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        MeleeMob mob = boulder(helper);
        helper.runAfterDelay(20, () -> {
            helper.assertTrue(mob.isAsleep(), "it sleeps before the hit");
            float before = mob.getHealth();
            helper.assertTrue(mob.hurtServer(level, level.damageSources().generic(), 2), "the hit counts");
            helper.assertTrue(mob.getHealth() < before, "it takes the damage");
            helper.assertFalse(mob.isAsleep(), "the hit wakes it");
            helper.succeed();
        });
    }

    /** 10 seconds after its target is gone, and not before, it lies down where it stands. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 500)
    public static void itSleepsAgainOnceItsTargetIsGone(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        // Nearer than its roll's least range, or it would roll off towards other tests' players.
        ServerPlayer player = player(helper, "qa-lurk-gone", new Vec3(12, 1, 8.5), GameType.SURVIVAL);
        long[] gone = {0};
        helper.onEachTick(() -> {
            if (gone[0] == 0 && mob.getTarget() == player) {
                logout(player);
                gone[0] = helper.getTick();
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(gone[0] > 0, "the player became its target");
            helper.assertTrue(mob.isAsleep(), "it sleeps again");
            long after = helper.getTick() - gone[0];
            helper.assertTrue(after >= SLEEP_AFTER_TICKS && after <= SLEEP_AFTER_TICKS + 10,
                    "it slept again after " + after + " ticks, at " + helper.relativeVec(mob.position()));
            assertPlanted(helper, mob, true, "asleep again");
        });
    }

    /** A player behind a wall wakes it but is no target: it stays awake instead of falling asleep and waking again. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 400)
    public static void itStaysAwakeWhileAPlayerBehindAWallIsNear(GameTestHelper helper) {
        for (int z = 0; z < 17; z++) {
            for (int y = 1; y <= 4; y++) {
                helper.setBlock(new BlockPos(11, y, z), Blocks.STONE);
            }
        }
        MeleeMob mob = boulder(helper);
        ServerPlayer player = player(helper, "qa-lurk-wall", new Vec3(12.8, 1, 8.5), GameType.SURVIVAL);
        helper.onEachTick(() -> {
            helper.assertTrue(helper.getTick() < WAKE_TICKS || !mob.isAsleep(),
                    "it stays awake at " + helper.getTick());
            helper.assertTrue(mob.getTarget() == null, "it does not see the player");
        });
        helper.runAfterDelay(WAKE_TICKS + SLEEP_AFTER_TICKS + 60, () -> {
            logout(player);
            helper.succeed();
        });
    }

    /** Whether it sleeps is saved with it, and a loaded sleeper is as planted as before. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void sleepSurvivesSavingAndLoading(GameTestHelper helper) {
        MeleeMob mob = boulder(helper);
        MeleeMob asleep = reloaded(helper, mob);
        helper.assertTrue(asleep.isAsleep(), "a sleeping one loads asleep");
        helper.assertValueEqual(asleep.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 1.0,
                "its knockback resistance");
        mob.setAsleep(false);
        MeleeMob awake = reloaded(helper, mob);
        helper.assertFalse(awake.isAsleep(), "an awake one loads awake");
        helper.assertValueEqual(awake.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0.0,
                "its knockback resistance");
        helper.succeed();
    }

    /** With a {@code wake_sound} it plays it once, as it starts to wake; no mob of the content has one yet. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void itsWakeSoundPlaysOnce(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        SoundEvent sound = SoundEvents.DEEPSLATE_BREAK;
        CustomMobSpec spec = boulder(helper).spec();
        CustomMobSpec.Lurk rule = spec.lurk().orElseThrow();
        MeleeMob mob = new MeleeMob(GeneratedMobs.TEST_BOULDER.get(), level, new CustomMobSpec(spec.idle(),
                Optional.of(new CustomMobSpec.Lurk(rule.wakeRange(), rule.wakeTicks(), rule.sleepAfterTicks(),
                        Optional.of(BuiltInRegistries.SOUND_EVENT.getKey(sound)))),
                spec.sounds(), spec.deathParticles(), spec.melee(), spec.ranged(), spec.spells(), spec.kiting(),
                spec.variants(), spec.enrage(), spec.hands(), spec.rig()));
        mob.setPersistenceRequired();
        mob.snapTo(helper.absoluteVec(new Vec3(3.5, 1, 3.5)), 0, 0);
        level.addFreshEntity(mob);
        var played = BuiltInRegistries.SOUND_EVENT.wrapAsHolder(sound);
        helper.runAfterDelay(10, () -> {
            helper.assertValueEqual(SoundLog.count(level, mob.position(), 1, played), 0L, "wake sounds asleep");
            mob.wakeUp();
            mob.wakeUp();
        });
        helper.runAfterDelay(10 + WAKE_TICKS + 5, () -> {
            helper.assertValueEqual(SoundLog.count(level, mob.position(), 1, played), 1L, "wake sounds");
            helper.succeed();
        });
    }

    /** A test boulder in the middle of the platform that notices nobody beyond it. */
    private static MeleeMob boulder(GameTestHelper helper) {
        MeleeMob mob = helper.spawn(GeneratedMobs.TEST_BOULDER.get(), MIDDLE);
        mob.getAttribute(Attributes.FOLLOW_RANGE).setBaseValue(8);
        return mob;
    }

    private static boolean attacks(MeleeMob mob, ServerPlayer player) {
        return Spells.currentCast(mob).isPresent() || mob.isLunging() || player.getHealth() < player.getMaxHealth();
    }

    private static void assertPlanted(GameTestHelper helper, MeleeMob mob, boolean planted, String when) {
        helper.assertValueEqual(mob.isPushable(), !planted, when + ", whether others push it");
        helper.assertValueEqual(mob.isPushedByFluid(NeoForgeMod.WATER_TYPE.value()), !planted, when + ", whether water pushes it");
        mob.setDeltaMovement(Vec3.ZERO);
        mob.knockback(1, 1, 0);
        double speed = mob.getDeltaMovement().horizontalDistance();
        mob.setDeltaMovement(Vec3.ZERO);
        helper.assertValueEqual(speed < STILL, planted, when + ", whether knockback leaves it, at " + speed);
    }

    /** By how many ticks one AI step ages {@code mob}. */
    private static int aged(MeleeMob mob) {
        mob.setNoActionTime(0);
        mob.aiStep();
        return mob.getNoActionTime();
    }

    /** A copy of {@code mob} as its save holds it, not in the level. */
    private static MeleeMob reloaded(GameTestHelper helper, CustomMob mob) {
        ServerLevel level = helper.getLevel();
        try (ProblemReporter.ScopedCollector problems = new ProblemReporter.ScopedCollector(LogUtils.getLogger())) {
            TagValueOutput output = TagValueOutput.createWithContext(problems, level.registryAccess());
            mob.saveWithoutId(output);
            MeleeMob loaded = GeneratedMobs.TEST_BOULDER.get().create(level, EntitySpawnReason.LOAD);
            loaded.load(TagValueInput.create(problems, level.registryAccess(), output.buildResult()));
            return loaded;
        }
    }

    private static ServerPlayer player(GameTestHelper helper, String name, Vec3 where, GameType mode) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, where);
        player.setGameMode(mode);
        // A fake player's client never reports that it loaded, which keeps the player invulnerable.
        player.connection.markClientLoaded();
        return player;
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
