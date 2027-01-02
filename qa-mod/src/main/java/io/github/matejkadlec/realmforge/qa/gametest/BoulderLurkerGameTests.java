package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.combat.CombatEvent;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.spell.SpellCast;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import org.slf4j.Logger;

/**
 * RLM-936: the Boulder Lurker, Undervault's ambusher. It sleeps like a rock until a player is within 5 blocks, and with
 * its target at most 12 blocks away it curls up for 1 s and rolls through the spot the target stood on and 4 blocks beyond
 * ({@code lurker_roll}), again and again, every 4 s at most (RLM-1054); then it lies stunned. Its numbers, sounds, tag, loot and levels are {@link
 * ContentMobGameTests}' and {@link CustomMobGameTests}', where it spawns {@link RealmSpawnGameTests}', and the rules of
 * lurking, abilities and lunges {@link LurkGameTests}', {@link MeleeAbilityGameTests}' and {@link LungeGameTests}'.
 */
public final class BoulderLurkerGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final int WAKE = 20;
    private static final int CURL = 20;
    private static final int COOLDOWN = 80;
    /** How long it lies stunned after a roll, and after one that a wall stopped, in ticks. */
    private static final int END_STUN = 30;
    private static final int BLOCKED_STUN = 50;
    private static final double OVERSHOOT = 4;
    /** 30 s, the length of a whole fight. */
    private static final int LONG_FIGHT = 600;
    /** A roll's damage, its slam's being 1. */
    private static final double ROLL_DAMAGE = 1.5;
    /** What a player who stood still took in {@link #LONG_FIGHT} before RLM-1054, measured by the same fight. */
    private static final double DAMAGE_BEFORE = 14.5;
    private static final Vec3 START = new Vec3(2.5, 1, 8.5);
    /** 8 blocks from {@link #START}, inside its roll's range. */
    private static final Vec3 SPOT = new Vec3(10.5, 1, 8.5);

    private BoulderLurkerGameTests() {
    }

    /** A summoned one sleeps; a player 5 blocks away wakes it with a crack, and it does nothing for a second. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aPlayerWithinFiveBlocksWakesIt(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Vec3 middle = new Vec3(8.5, 1, 8.5);
        CommandSourceStack source = level.getServer().createCommandSourceStack().withLevel(level)
                .withPosition(helper.absoluteVec(middle)).withSuppressedOutput();
        level.getServer().getCommands().performPrefixedCommand(source, "summon realmforge:boulder_lurker ~ ~ ~");
        List<MeleeMob> summoned = level.getEntities(GeneratedMobs.BOULDER_LURKER.get(), helper.getBounds(), mob -> true);
        helper.assertValueEqual(summoned.size(), 1, "Lurkers summoned");
        MeleeMob lurker = summoned.getFirst();
        // It notices nobody beyond its own platform.
        lurker.getAttribute(Attributes.FOLLOW_RANGE).setBaseValue(8);
        long start = level.getGameTime();
        Vec3 lies = lurker.position();
        ServerPlayer player = player(helper, "qa-lurker-wakes", middle.add(8, 0, 0));
        int near = 30;
        helper.runAfterDelay(near, () -> {
            helper.assertTrue(lurker.isAsleep(), "it sleeps while the player is 8 blocks away");
            move(helper, player, middle.add(5, 0, 0));
        });
        long[] woke = {0};
        helper.onEachTick(() -> {
            long now = helper.getTick();
            if (woke[0] == 0 && !lurker.isAsleep()) {
                helper.assertTrue(now >= near, "it woke before the player came near, at " + now);
                woke[0] = now;
            }
            if (woke[0] == 0 || now < woke[0] + WAKE) {
                helper.assertTrue(lurker.position().distanceTo(lies) < 1e-6 && !rolling(lurker)
                        && player.getHealth() >= player.getMaxHealth(), "it does nothing until it is awake, at " + now);
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(woke[0] > 0 && rolling(lurker), "it woke and curls up to roll at the player");
            helper.assertValueEqual(SoundLog.near(level, lies, 2, start).stream()
                    .filter(Realmforge.id("entity.boulder_lurker.wake")::equals).count(), 1L, "wake sounds");
            logout(player);
        });
    }

    /**
     * At a target 8 blocks away it curls up for 1 s with a rumble and rolls to 4 blocks beyond it, which hurts a target
     * that stood still once and throws it on; then it lies stunned for 1.5 s.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itRollsThroughItsTargetAndLiesStunned(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-rolls", SPOT);
        long start = helper.getLevel().getGameTime();
        helper.succeedWhen(() -> {
            Roll roll = fight.over();
            helper.assertTrue(roll.curled, "it curls up");
            long curl = roll.rolled - roll.began;
            helper.assertTrue(Math.abs(curl - CURL) <= 1, "it was curled up for " + curl + " ticks");
            assertEndedAt(helper, roll, SPOT.add(OVERSHOOT, 0, 0));
            assertStunned(helper, roll, END_STUN);
            helper.assertValueEqual(fight.hits.size(), 1, "hits on a target that stood still");
            helper.assertTrue(fight.pushed > 0.3, "the roll throws its target on, at " + fight.pushed);
            helper.assertTrue(SoundLog.near(helper.getLevel(), helper.absoluteVec(START), 3, start)
                    .contains(Realmforge.id("entity.boulder_lurker.rumble")), "it rumbles as it curls up");
            fight.leave();
        });
    }

    /** A target that moved 3 blocks sideways during the curl takes nothing: the roll goes where the target had stood. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aStepAsideDodgesItsRoll(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-dodged", SPOT);
        boolean[] aside = {false};
        helper.onEachTick(() -> {
            if (!aside[0] && rolling(fight.lurker) && !fight.rolls.isEmpty()
                    && fight.now() >= fight.rolls.getFirst().began + CURL / 2) {
                move(helper, fight.player, SPOT.add(0, 0, 3));
                aside[0] = true;
            }
        });
        helper.succeedWhen(() -> {
            Roll roll = fight.over();
            helper.assertTrue(aside[0], "the target stepped aside during the curl");
            assertEndedAt(helper, roll, SPOT.add(OVERSHOOT, 0, 0));
            helper.assertTrue(fight.hits.isEmpty(), "the roll hurt a target that stepped aside: " + fight.hits);
            fight.leave();
        });
    }

    /** A wall behind its target is a trap for it: it stops there and lies stunned for 2.5 s. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aWallStunsItLonger(GameTestHelper helper) {
        int wall = 12;
        for (int y = 1; y <= 4; y++) {
            for (int z = 5; z <= 11; z++) {
                helper.setBlock(new BlockPos(wall, y, z), Blocks.STONE);
            }
        }
        Fight fight = new Fight(helper, "qa-lurker-wall", SPOT);
        helper.succeedWhen(() -> {
            Roll roll = fight.over();
            assertEndedAt(helper, roll, new Vec3(wall - fight.lurker.getBbWidth() / 2, 1, START.z));
            assertStunned(helper, roll, BLOCKED_STUN);
            fight.leave();
        });
    }

    /** It never rolls at a target farther than 12 blocks away, and does at one right in front of it, through it. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itRollsAtATargetInFrontOfItAndNoneBeyondTwelveBlocks(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-window", START.add(12.5, 0, 0));
        root(fight.lurker);
        Vec3 near = START.add(1.5, 0, 0);
        int tooFar = 40;
        helper.runAfterDelay(tooFar, () -> {
            helper.assertTrue(fight.lurker.getTarget() == fight.player && fight.lurker.hasLineOfSight(fight.player),
                    "it sees its target");
            helper.assertTrue(fight.rolls.isEmpty(), "it rolls at a target 12.5 blocks away: " + fight.rolls);
            move(helper, fight.player, near);
        });
        helper.succeedWhen(() -> {
            Roll roll = fight.over();
            assertEndedAt(helper, roll, near.add(OVERSHOOT, 0, 0));
            helper.assertValueEqual(fight.rollHits, 1, "rolls that hit the target in front of it");
            fight.leave();
        });
    }

    /** With its target 8 blocks away again right after a roll, it rolls again only 4 s after the last curl ended. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 400)
    public static void itRollsAtMostEveryFourSeconds(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-cooldown", SPOT);
        // It stays where its roll ended, 4 blocks beyond the spot.
        root(fight.lurker);
        boolean[] moved = {false};
        helper.onEachTick(() -> {
            if (!moved[0] && !fight.rolls.isEmpty() && fight.rolls.getFirst().ended > 0) {
                move(helper, fight.player, SPOT.add(OVERSHOOT - 8, 0, 0));
                moved[0] = true;
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(fight.rolls.size() == 2, "two rolls: " + fight.rolls);
            long pause = fight.rolls.getLast().began - fight.rolls.getFirst().rolled;
            helper.assertTrue(pause >= COOLDOWN - 1 && pause <= COOLDOWN + 10, "it rolled again after " + pause
                    + " ticks: " + fight.rolls);
            fight.leave();
        });
    }

    /**
     * Its roll is its main attack (Matěj, 2027-01-02, RLM-1054): at a player who stays within 3 blocks it rolls at least
     * five times in 30 s, and slams them only in between.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = LONG_FIGHT + 100)
    public static void itRollsAgainAndAgainAtAPlayerInFrontOfIt(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-close", START.add(2, 0, 0));
        helper.onEachTick(() -> fight.keepPlayerWithin(1.5, 2.5));
        afterALongFight(helper, fight, "stays within 3 blocks", () -> {
            assertRollsAgainAndAgain(helper, fight);
            // One before the first roll, and one in the pause after each.
            helper.assertTrue(fight.slams > 0 && fight.slams <= fight.rolls.size() + 1, "it slams in between, at most "
                    + "once a pause: " + fight.slams + " slams, " + fight.rolls.size() + " rolls");
        });
    }

    /** The same at a player who stays 8 blocks away. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = LONG_FIGHT + 100)
    public static void itRollsAgainAndAgainAtAPlayerEightBlocksAway(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-far", SPOT);
        // It walks nowhere, as a player who keeps 8 blocks away would leave the platform.
        root(fight.lurker);
        helper.onEachTick(() -> fight.keepPlayerWithin(8, 8));
        afterALongFight(helper, fight, "stays 8 blocks away", () -> assertRollsAgainAndAgain(helper, fight));
    }

    /**
     * A player who stands still takes no more than a quarter more in 30 s than before the roll became its main attack:
     * then it rolled once and slammed 13 times.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = LONG_FIGHT + 100)
    public static void standingStillCostsAboutWhatItsSlamsDid(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-still", new Vec3(8.5, 1, 8.5));
        afterALongFight(helper, fight, "stands still", () -> {
            assertRollsAgainAndAgain(helper, fight);
            helper.assertTrue(fight.damage() <= 1.25 * DAMAGE_BEFORE, "its damage in 30 s, " + fight.damage()
                    + " slams', is at most a quarter more than " + DAMAGE_BEFORE);
        });
    }

    /** One who steps aside from every roll, and goes back up to it to hit it, takes its slams alone. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = LONG_FIGHT + 100)
    public static void steppingAsideFromEveryRollCostsOnlyItsSlams(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-dodger", SPOT);
        helper.onEachTick(fight::dodge);
        afterALongFight(helper, fight, "dodges", () -> {
            assertRollsAgainAndAgain(helper, fight);
            helper.assertValueEqual(fight.rollHits, 0, "rolls that hit a player who steps aside");
        });
    }

    /** Runs {@code then} once {@code fight} has lasted 30 s, and logs what it did. */
    private static void afterALongFight(GameTestHelper helper, Fight fight, String player, Runnable then) {
        helper.runAfterDelay(LONG_FIGHT, () -> {
            LOGGER.info("The Boulder Lurker in {} ticks against a player who {}: {} rolls, of which {} hit, and {} "
                    + "slams: {} times its slam's damage", LONG_FIGHT, player, fight.rolls.size(), fight.rollHits,
                    fight.slams, fight.damage());
            then.run();
            fight.leave();
            helper.succeed();
        });
    }

    private static void assertRollsAgainAndAgain(GameTestHelper helper, Fight fight) {
        helper.assertTrue(fight.rolls.size() >= 5, "five rolls in 30 s: " + fight.rolls);
    }

    /** Its roll passes over the stone creatures in its way, a Sentinel and a Hound, and hurts its target behind them. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itsRollSparesStoneCreatures(GameTestHelper helper) {
        Fight fight = new Fight(helper, "qa-lurker-spares", SPOT);
        List<MeleeMob> kin = List.of(helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), START.add(5, 0, 0.5)),
                helper.spawn(GeneratedMobs.HEWN_HOUND.get(), START.add(6.5, 0, -0.5)));
        kin.forEach(mob -> mob.setNoAi(true));
        List<CombatEvent.Hit> hits = new ArrayList<>();
        Consumer<CombatEvent.Hit> onHit = hit -> {
            if (kin.contains(hit.getEntity())) {
                hits.add(hit);
            }
        };
        NeoForge.EVENT_BUS.addListener(CombatEvent.Hit.class, onHit);
        helper.succeedWhen(() -> {
            Roll roll = fight.over();
            assertEndedAt(helper, roll, SPOT.add(OVERSHOOT, 0, 0));
            helper.assertValueEqual(fight.hits.size(), 1, "hits on its target");
            for (MeleeMob mob : kin) {
                helper.assertValueEqual(mob.getHealth(), mob.getMaxHealth(), "the health of " + mob);
            }
            helper.assertTrue(hits.isEmpty(), "the roll hit a stone creature");
            NeoForge.EVENT_BUS.unregister(onHit);
            fight.leave();
        });
    }

    /** One roll by game time: when the curl began, when it rolled, when and where it ended, and its stun's ticks. */
    private static final class Roll {
        private final long began;
        private boolean curled;
        private long rolled;
        private long ended;
        private Vec3 where;
        private long stunned;
        private boolean over;

        private Roll(long began) {
            this.began = began;
        }

        @Override
        public String toString() {
            return "curl " + began + ", roll " + rolled + ", ended " + ended + ", stunned for " + stunned;
        }
    }

    /** An awake Lurker at {@link #START} against one player, followed every tick: its rolls and its hits. */
    private static final class Fight {
        private final GameTestHelper helper;
        private final MeleeMob lurker;
        private final ServerPlayer player;
        private final List<Roll> rolls = new ArrayList<>();
        private final List<Long> hits = new ArrayList<>();
        private final Consumer<CombatEvent.Hit> onHit = this::onHit;
        /** The fastest the player was thrown along the roll's line, in blocks a tick. */
        private double pushed;
        private int slams;
        private int rollHits;

        private Fight(GameTestHelper helper, String name, Vec3 where) {
            this.helper = helper;
            this.player = player(helper, name, where);
            this.lurker = helper.spawn(GeneratedMobs.BOULDER_LURKER.get(), START);
            lurker.setAsleep(false);
            lurker.targetSelector.removeAllGoals(goal -> true);
            lurker.setTarget(player);
            NeoForge.EVENT_BUS.addListener(CombatEvent.Hit.class, onHit);
            helper.onEachTick(this::follow);
        }

        private long now() {
            return lurker.level().getGameTime();
        }

        private void onHit(CombatEvent.Hit event) {
            if (event.getEntity() == player && event.getSource().getEntity() == lurker) {
                hits.add(now());
                // The roll deals spell damage, the slam is a mob's melee hit.
                if (event.getSchool().isPresent()) {
                    rollHits++;
                } else {
                    slams++;
                }
            }
        }

        /** What its hits dealt together, in its slam's damage: the same whatever its level. */
        private double damage() {
            return slams + ROLL_DAMAGE * rollHits;
        }

        /**
         * Keeps the player {@code min} to {@code max} blocks from it while it is not curled up or rolling, on the side
         * of the platform's middle, so that no roll leaves the platform.
         */
        private void keepPlayerWithin(double min, double max) {
            if (rolling(lurker) || lurker.isLunging()) {
                return;
            }
            Vec3 at = helper.relativeVec(lurker.position());
            double distance = helper.relativeVec(player.position()).subtract(at).horizontalDistance();
            if (distance < min || distance > max) {
                Vec3 in = new Vec3(8.5 - at.x, 0, 8.5 - at.z);
                Vec3 side = in.length() < 0.1 ? new Vec3(1, 0, 0) : in.normalize();
                move(helper, player, new Vec3(at.x, 1, at.z).add(side.scale((min + max) / 2)));
            }
        }

        /** Steps 3 blocks aside halfway through each curl, and back up to it, 2 blocks away, once the roll is over. */
        private void dodge() {
            if (rolls.isEmpty()) {
                return;
            }
            Roll last = rolls.getLast();
            if (last.rolled == 0 && now() == last.began + CURL / 2) {
                Vec3 at = helper.relativeVec(player.position());
                Vec3 line = at.subtract(helper.relativeVec(lurker.position())).multiply(1, 0, 1).normalize();
                move(helper, player, at.add(-line.z * 3, 0, line.x * 3));
            } else if (last.ended > 0) {
                keepPlayerWithin(1.5, 2.5);
            }
        }

        private void follow() {
            player.setHealth(player.getMaxHealth());
            pushed = Math.max(pushed, player.getDeltaMovement().x);
            if (rolling(lurker) && (rolls.isEmpty() || rolls.getLast().rolled > 0)) {
                rolls.add(new Roll(now()));
            }
            if (rolls.isEmpty()) {
                return;
            }
            Roll last = rolls.getLast();
            last.curled |= lurker.castAnimation().filter(SpellCast.Animation.CURL::equals).isPresent();
            if (lurker.isLunging()) {
                last.rolled = last.rolled == 0 ? now() : last.rolled;
            } else if (last.rolled > 0 && last.ended == 0) {
                last.ended = now();
                last.where = lurker.position();
            }
            if (last.ended > 0 && !last.over && !lurker.hasEffect(GeneratedEffects.STUNNED)) {
                last.stunned = now() - last.ended;
                last.over = true;
            }
        }

        /** Its first roll, once the stun after it is over too. */
        private Roll over() {
            helper.assertTrue(!rolls.isEmpty() && rolls.getFirst().over, "its roll and its stun are over: " + rolls);
            return rolls.getFirst();
        }

        private void leave() {
            NeoForge.EVENT_BUS.unregister(onHit);
            logout(player);
        }
    }

    private static void assertEndedAt(GameTestHelper helper, Roll roll, Vec3 expected) {
        Vec3 at = helper.relativeVec(roll.where);
        helper.assertTrue(at.distanceTo(expected) <= 0.5, "the roll ended at " + at + ", not at " + expected);
    }

    private static void assertStunned(GameTestHelper helper, Roll roll, int ticks) {
        helper.assertTrue(Math.abs(roll.stunned - ticks) <= 2, "it was stunned for " + roll.stunned + " ticks, not "
                + ticks);
    }

    private static boolean rolling(MeleeMob lurker) {
        return Spells.currentCast(lurker).filter(cast -> cast.spell().equals(GeneratedSpells.LURKER_ROLL)).isPresent();
    }

    private static void root(MeleeMob mob) {
        mob.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
    }

    private static void move(GameTestHelper helper, ServerPlayer player, Vec3 where) {
        Vec3 there = helper.absoluteVec(where);
        player.teleportTo(there.x, there.y, there.z);
    }

    /** A fake player in survival at {@code where} on the platform. */
    private static ServerPlayer player(GameTestHelper helper, String name, Vec3 where) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, where);
        player.setGameMode(GameType.SURVIVAL);
        // A fake player's client never reports that it loaded, which keeps the player invulnerable.
        player.connection.markClientLoaded();
        return player;
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
