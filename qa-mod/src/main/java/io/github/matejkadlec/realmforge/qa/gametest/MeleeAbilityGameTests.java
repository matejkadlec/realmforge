package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-931: a melee mob's abilities ({@code melee.abilities}, {@link MeleeMob}), on the test brawler: a hit every 1.5
 * seconds and Test Stomp (a 1 s cast, a 4 s cooldown) at a target within 3 blocks. {@link BossGameTests} and {@link
 * AstoneGameTests} cover the bosses, which share its aim and its stand.
 */
public final class MeleeAbilityGameTests {
    private static final int ATTACK_INTERVAL = 30;
    private static final int COOLDOWN = 80;
    /** A target here is in the brawler's melee reach, and 2 blocks from {@link #NEAR_IT}. */
    private static final Vec3 TARGET = new Vec3(4.5, 1, 4.5);
    private static final Vec3 NEAR_IT = new Vec3(2.5, 1, 4.5);

    private MeleeAbilityGameTests() {
    }

    /** It casts Test Stomp at a target 2 blocks away, and never at one 6 blocks away, outside its range window. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void aMeleeMobCastsOnlyInsideItsRangeWindow(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-brawler-range", new Vec3(7.5, 1, 4.5));
        MeleeMob brawler = brawler(helper, new Vec3(1.5, 1, 4.5), player);
        // It stands where it is, so the distance stays.
        brawler.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
        int far = 60;
        helper.onEachTick(() -> {
            if (helper.getTick() < far) {
                helper.assertFalse(stomping(brawler), "the brawler casts at a target 6 blocks away");
            } else if (helper.getTick() == far) {
                helper.assertTrue(brawler.getTarget() == player && brawler.hasLineOfSight(player),
                        "the brawler sees its target 6 blocks away");
                Vec3 near = helper.absoluteVec(new Vec3(3.5, 1, 4.5));
                player.teleportTo(near.x, near.y, near.z);
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(helper.getTick() > far && stomping(brawler),
                    "the brawler casts at a target 2 blocks away");
            logout(player);
        });
    }

    /**
     * While it casts it stands, also when it began as it walked up to its target, and lands no melee hit on a target in
     * its reach.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 300)
    public static void aMeleeMobStandsAndHitsNothingWhileItCasts(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-brawler-stands", new Vec3(7.5, 1, 4.5));
        MeleeMob brawler = brawler(helper, new Vec3(1.5, 1, 4.5), player);
        Fight fight = new Fight(brawler, player);
        helper.onEachTick(fight::follow);
        helper.succeedWhen(() -> {
            helper.assertTrue(fight.casts.size() >= 3 && !fight.hits.isEmpty(), "three casts and a hit: " + fight);
            for (Span cast : fight.casts.subList(0, 2)) {
                helper.assertTrue(cast.moved < 0.1, "the brawler walked " + cast.moved + " blocks as it cast: " + fight);
                helper.assertTrue(fight.hits.stream().noneMatch(hit -> hit >= cast.start && hit <= cast.end),
                        "a melee hit landed during a cast: " + fight);
            }
            helper.assertTrue(fight.hits.stream().anyMatch(hit -> hit < fight.casts.get(1).start),
                    "the target was in its reach before its second cast: " + fight);
            logout(player);
        });
    }

    /** It casts again only once the spell's cooldown, which begins as the cast completes, is over, and then soon. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 400)
    public static void aMeleeMobWaitsForItsAbilitysCooldown(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-brawler-cooldown", TARGET);
        Fight fight = new Fight(brawler(helper, NEAR_IT, player), player);
        helper.onEachTick(fight::follow);
        helper.succeedWhen(() -> {
            helper.assertTrue(fight.casts.size() >= 3, "three casts: " + fight);
            for (int i = 1; i < fight.casts.size(); i++) {
                long pause = fight.casts.get(i).start - fight.casts.get(i - 1).end;
                helper.assertTrue(pause >= COOLDOWN && pause <= COOLDOWN + 10,
                        "it cast again " + pause + " ticks after a cast, with a cooldown of " + COOLDOWN + ": " + fight);
            }
            logout(player);
        });
    }

    /** Its first melee hit after a cast comes one attack interval after the cast's end at the earliest. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 400)
    public static void aMeleeMobHitsAnIntervalAfterItsCast(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-brawler-hits", TARGET);
        Fight fight = new Fight(brawler(helper, NEAR_IT, player), player);
        helper.onEachTick(fight::follow);
        helper.succeedWhen(() -> {
            helper.assertTrue(fight.casts.size() >= 3, "three casts: " + fight);
            for (int i = 0; i < 2; i++) {
                long end = fight.casts.get(i).end;
                long next = fight.casts.get(i + 1).start;
                List<Long> between = fight.hits.stream().filter(hit -> hit > end && hit < next).toList();
                helper.assertFalse(between.isEmpty(), "it hits between two casts: " + fight);
                helper.assertTrue(between.getFirst() - end >= ATTACK_INTERVAL,
                        "it hit " + (between.getFirst() - end) + " ticks after a cast: " + fight);
            }
            logout(player);
        });
    }

    /** A stun ends its cast, and while stunned it casts nothing; once the stun is over it casts again. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 300)
    public static void aStunEndsAMeleeMobsCast(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-brawler-stun", TARGET);
        MeleeMob brawler = brawler(helper, NEAR_IT, player);
        boolean[] stunned = {false};
        int[] stunTicks = {0};
        helper.onEachTick(() -> {
            player.setHealth(player.getMaxHealth());
            if (!stunned[0] && stomping(brawler)) {
                helper.assertTrue(brawler.addEffect(new MobEffectInstance(GeneratedEffects.STUNNED, 40)),
                        "the brawler takes the stun");
                stunned[0] = true;
                helper.assertFalse(stomping(brawler), "the stun ends the cast");
            } else if (brawler.hasEffect(GeneratedEffects.STUNNED)) {
                stunTicks[0]++;
                helper.assertFalse(Spells.currentCast(brawler).isPresent(), "a stunned brawler casts");
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(stunTicks[0] >= 35 && !brawler.hasEffect(GeneratedEffects.STUNNED) && stomping(brawler),
                    "the brawler casts again after " + stunTicks[0] + " ticks of stun");
            logout(player);
        });
    }

    /** One cast: the game times it was first and last seen in progress, and how far the mob walked meanwhile. */
    private static final class Span {
        private final long start;
        private final Vec3 from;
        private long end;
        private double moved;

        private Span(long start, Vec3 from) {
            this.start = start;
            this.end = start;
            this.from = from;
        }

        @Override
        public String toString() {
            return start + " to " + end;
        }
    }

    /** What the brawler did, by game time: its casts of Test Stomp and its melee hits. */
    private static final class Fight {
        private final MeleeMob brawler;
        private final ServerPlayer player;
        private final List<Span> casts = new ArrayList<>();
        private final List<Long> hits = new ArrayList<>();
        private boolean casting;
        private int lastHit;

        private Fight(MeleeMob brawler, ServerPlayer player) {
            this.brawler = brawler;
            this.player = player;
            this.lastHit = brawler.getLastHurtMobTimestamp();
        }

        private void follow() {
            player.setHealth(player.getMaxHealth());
            long now = brawler.level().getGameTime();
            boolean casts = stomping(brawler);
            if (casts && !casting) {
                this.casts.add(new Span(now, brawler.position()));
            }
            casting = casts;
            if (casts) {
                Span cast = this.casts.getLast();
                cast.end = now;
                cast.moved = Math.max(cast.moved, brawler.position().subtract(cast.from).horizontalDistance());
            }
            // Only a melee hit sets it, never a spell's (Mob#doHurtTarget).
            if (brawler.getLastHurtMobTimestamp() != lastHit) {
                lastHit = brawler.getLastHurtMobTimestamp();
                hits.add(now);
            }
        }

        @Override
        public String toString() {
            return "casts " + casts + ", hits " + hits;
        }
    }

    private static boolean stomping(MeleeMob brawler) {
        return Spells.currentCast(brawler).filter(cast -> cast.spell().equals(GeneratedSpells.TEST_STOMP)).isPresent();
    }

    /** The test brawler, which fights {@code player} and nobody else. */
    private static MeleeMob brawler(GameTestHelper helper, Vec3 where, ServerPlayer player) {
        MeleeMob brawler = helper.spawn(GeneratedMobs.TEST_BRAWLER.get(), where);
        brawler.targetSelector.removeAllGoals(goal -> true);
        brawler.setTarget(player);
        return brawler;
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
