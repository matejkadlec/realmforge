package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-931: a melee mob's abilities ({@code melee.abilities}, {@link MeleeMob}). The test brawler hits every 1.5 seconds
 * and casts Test Stomp (a 1 s cast, a 4 s cooldown) at a target within 3 blocks. The test hurler (RLM-1009) hits at the
 * same pace and casts Test Hurl (a 1 s cast, a 1 s cooldown, the ability's own 4 s) at the ground 3 to 6 blocks away,
 * and an instant bolt at a target 7 to 12 blocks away. {@link BossGameTests} and {@link AstoneGameTests} cover the
 * bosses, which share its aim.
 */
public final class MeleeAbilityGameTests {
    private static final int ATTACK_INTERVAL = 30;
    private static final int COOLDOWN = 80;
    /** Test Hurl's cooldown as an ability, from one cast's start to the next; the spell's own is over sooner. */
    private static final int HURL_COOLDOWN = 80;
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

    /**
     * In water one block deep, where it floats, it stands while it casts at a target out of its melee reach, and turns
     * to the spot of its ground spell (RLM-1009).
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void aMeleeMobStandsInWaterWhileItCasts(GameTestHelper helper) {
        Vec3 spot = new Vec3(6.5, 1, 4.5);
        ServerPlayer player = player(helper, "qa-hurler-water", spot);
        flood(helper);
        MeleeMob hurler = hurler(helper, new Vec3(2.5, 1, 4.5), player);
        // It floats before it fights, drifts nowhere until then and looks aside, so only its cast turns it.
        double speed = hurler.getAttributeBaseValue(Attributes.MOVEMENT_SPEED);
        root(hurler);
        hurler.setTarget(null);
        helper.runAfterDelay(20, () -> {
            helper.assertTrue(hurler.isInWater(), "the hurler floats in the water");
            hurler.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(speed);
            hurler.setYRot(hurler.getYRot() + yawAway(helper, hurler, spot) + 180);
            hurler.setTarget(player);
        });
        Fight fight = new Fight(hurler, player, GeneratedSpells.TEST_HURL);
        int[] facing = {0};
        helper.onEachTick(() -> {
            fight.follow();
            if (fight.held()) {
                assertFaces(helper, hurler, spot);
                facing[0]++;
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(!fight.casts.isEmpty() && !fight.casting, "a cast is over: " + fight);
            Span cast = fight.casts.getFirst();
            helper.assertTrue(facing[0] >= 10, "it faced the spot for " + facing[0] + " ticks: " + fight);
            helper.assertTrue(cast.moved < 0.1, "the hurler swam " + cast.moved + " blocks as it cast: " + fight);
            logout(player);
        });
    }

    /** It casts nothing at a target nearer than the ability's {@code min_range}, and does at one farther away. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void aMeleeMobCastsNothingAtATargetNearerThanItsRangeWindow(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hurler-near", new Vec3(3.5, 1, 4.5));
        MeleeMob hurler = hurler(helper, new Vec3(1.5, 1, 4.5), player);
        root(hurler);
        int near = 60;
        helper.onEachTick(() -> {
            player.setHealth(player.getMaxHealth());
            if (helper.getTick() < near) {
                helper.assertFalse(Spells.currentCast(hurler).isPresent(), "it casts at a target 2 blocks away");
            } else if (helper.getTick() == near) {
                helper.assertTrue(hurler.getTarget() == player && hurler.hasLineOfSight(player),
                        "the hurler sees its target 2 blocks away");
                move(helper, player, new Vec3(6.5, 1, 4.5));
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(helper.getTick() > near && casting(hurler, GeneratedSpells.TEST_HURL),
                    "the hurler casts at a target 5 blocks away");
            logout(player);
        });
    }

    /** It casts again only once the ability's own {@code cooldown_seconds}, which begins with the cast, is over. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 400)
    public static void aMeleeMobWaitsForTheCooldownOfTheAbilityItself(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hurler-cooldown", new Vec3(6.5, 1, 4.5));
        MeleeMob hurler = hurler(helper, new Vec3(1.5, 1, 4.5), player);
        root(hurler);
        Fight fight = new Fight(hurler, player, GeneratedSpells.TEST_HURL);
        helper.onEachTick(fight::follow);
        helper.succeedWhen(() -> {
            helper.assertTrue(fight.casts.size() >= 3, "three casts: " + fight);
            for (int i = 1; i < fight.casts.size(); i++) {
                long pause = fight.casts.get(i).start - fight.casts.get(i - 1).start;
                helper.assertTrue(pause >= HURL_COOLDOWN && pause <= HURL_COOLDOWN + 10,
                        "it cast again " + pause + " ticks after a cast began, with a cooldown of " + HURL_COOLDOWN
                                + ": " + fight);
            }
            logout(player);
        });
    }

    /** While it casts a ground spell it faces the spot it aimed at, not the target that left it, and stands. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void aMeleeMobFacesTheSpotOfItsGroundSpell(GameTestHelper helper) {
        Vec3 left = new Vec3(6.5, 1, 2.5);
        ServerPlayer player = player(helper, "qa-hurler-faces", left);
        MeleeMob hurler = hurler(helper, new Vec3(2.5, 1, 2.5), player);
        Fight fight = new Fight(hurler, player, GeneratedSpells.TEST_HURL);
        int[] facing = {0};
        helper.onEachTick(() -> {
            fight.follow();
            if (fight.casting && fight.casts.size() == 1 && fight.ticksIntoCast() == 0) {
                move(helper, player, new Vec3(2.5, 1, 6.5));
            } else if (fight.held()) {
                assertFaces(helper, hurler, left);
                facing[0]++;
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(!fight.casts.isEmpty() && !fight.casting, "a cast is over: " + fight);
            helper.assertTrue(facing[0] >= 10, "it faced the spot for " + facing[0] + " ticks");
            helper.assertTrue(fight.casts.getFirst().moved < 0.1, "the hurler walked as it cast: " + fight);
            logout(player);
        });
    }

    /** After a cancelled cast its next melee hit comes one attack interval later at the earliest. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void aMeleeMobHitsAnIntervalAfterACancelledCast(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hurler-cancel", new Vec3(6.5, 1, 4.5));
        MeleeMob hurler = hurler(helper, new Vec3(1.5, 1, 4.5), player);
        root(hurler);
        Fight fight = new Fight(hurler, player, GeneratedSpells.TEST_HURL);
        long[] cancelled = {0};
        helper.onEachTick(() -> {
            fight.follow();
            if (cancelled[0] == 0 && fight.casting && fight.ticksIntoCast() >= 5) {
                helper.assertTrue(Spells.cancelCast(hurler), "the cast is cancelled");
                cancelled[0] = hurler.level().getGameTime();
                move(helper, player, new Vec3(3, 1, 4.5));
            }
        });
        helper.succeedWhen(() -> {
            assertHitsAnIntervalAfter(helper, fight, cancelled[0], "a cancelled cast");
            logout(player);
        });
    }

    /** After an instant spell, which never counts as a cast in progress, its next melee hit waits as long. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aMeleeMobHitsAnIntervalAfterAnInstantSpell(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hurler-instant", new Vec3(10.5, 1, 8.5));
        MeleeMob hurler = hurler(helper, new Vec3(2.5, 1, 8.5), player);
        root(hurler);
        Fight fight = new Fight(hurler, player, GeneratedSpells.TEST_NPC_TARGET_BOLT);
        long[] bolt = {0};
        helper.onEachTick(() -> {
            // Nothing but the bolt reaches a target 8 blocks away.
            if (bolt[0] == 0 && player.getHealth() < player.getMaxHealth()) {
                bolt[0] = hurler.level().getGameTime();
                move(helper, player, new Vec3(4, 1, 8.5));
            }
            fight.follow();
        });
        helper.succeedWhen(() -> {
            assertHitsAnIntervalAfter(helper, fight, bolt[0], "an instant spell");
            logout(player);
        });
    }

    private static void assertFaces(GameTestHelper helper, MeleeMob mob, Vec3 spot) {
        float away = yawAway(helper, mob, spot);
        helper.assertTrue(Math.abs(away) < 5, "the mob looks " + away + " degrees away from the spot of its spell");
    }

    /** How far {@code mob} would have to turn to face {@code spot}, in degrees. */
    private static float yawAway(GameTestHelper helper, MeleeMob mob, Vec3 spot) {
        Vec3 way = helper.absoluteVec(spot).subtract(mob.position());
        return Mth.wrapDegrees((float) (Mth.atan2(way.z, way.x) * Mth.RAD_TO_DEG) - 90 - mob.getYRot());
    }

    /** Its first hit came, and no sooner than one attack interval after {@code spellEnd}, in game time. */
    private static void assertHitsAnIntervalAfter(GameTestHelper helper, Fight fight, long spellEnd, String what) {
        helper.assertTrue(spellEnd > 0 && !fight.hits.isEmpty(), "a hit after " + what + ": " + fight);
        long pause = fight.hits.getFirst() - spellEnd;
        helper.assertTrue(pause >= ATTACK_INTERVAL, "it hit " + pause + " ticks after " + what + ": " + fight);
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

    /** What a mob did, by game time: its casts of one spell and its melee hits. */
    private static final class Fight {
        private final MeleeMob mob;
        private final ServerPlayer player;
        private final ResourceKey<Spell> spell;
        private final List<Span> casts = new ArrayList<>();
        private final List<Long> hits = new ArrayList<>();
        private boolean casting;
        private int lastHit;

        private Fight(MeleeMob brawler, ServerPlayer player) {
            this(brawler, player, GeneratedSpells.TEST_STOMP);
        }

        private Fight(MeleeMob mob, ServerPlayer player, ResourceKey<Spell> spell) {
            this.mob = mob;
            this.player = player;
            this.spell = spell;
            this.lastHit = mob.getLastHurtMobTimestamp();
        }

        private void follow() {
            player.setHealth(player.getMaxHealth());
            long now = mob.level().getGameTime();
            boolean casts = casting(mob, spell);
            if (casts && !casting) {
                this.casts.add(new Span(now, mob.position()));
            }
            casting = casts;
            if (casts) {
                Span cast = this.casts.getLast();
                cast.end = now;
                cast.moved = Math.max(cast.moved, mob.position().subtract(cast.from).horizontalDistance());
            }
            // Only a melee hit sets it, never a spell's (Mob#doHurtTarget).
            if (mob.getLastHurtMobTimestamp() != lastHit) {
                lastHit = mob.getLastHurtMobTimestamp();
                hits.add(now);
            }
        }

        private long ticksIntoCast() {
            return casts.getLast().end - casts.getLast().start;
        }

        /** Whether its first cast runs and its hold goal, which starts within two ticks of the cast, has it. */
        private boolean held() {
            return casting && casts.size() == 1 && ticksIntoCast() >= 3;
        }

        @Override
        public String toString() {
            return "casts " + casts + ", hits " + hits;
        }
    }

    private static boolean stomping(MeleeMob brawler) {
        return casting(brawler, GeneratedSpells.TEST_STOMP);
    }

    private static boolean casting(MeleeMob mob, ResourceKey<Spell> spell) {
        return Spells.currentCast(mob).filter(cast -> cast.spell().equals(spell)).isPresent();
    }

    /** The test brawler, which fights {@code player} and nobody else. */
    private static MeleeMob brawler(GameTestHelper helper, Vec3 where, ServerPlayer player) {
        return fighting(helper.spawn(GeneratedMobs.TEST_BRAWLER.get(), where), player);
    }

    /** The test hurler, which fights {@code player} and nobody else. */
    private static MeleeMob hurler(GameTestHelper helper, Vec3 where, ServerPlayer player) {
        return fighting(helper.spawn(GeneratedMobs.TEST_HURLER.get(), where), player);
    }

    private static MeleeMob fighting(MeleeMob mob, ServerPlayer player) {
        mob.targetSelector.removeAllGoals(goal -> true);
        mob.setTarget(player);
        return mob;
    }

    /** Keeps {@code mob} where it is, so its distance to a target that stands still stays. */
    private static void root(MeleeMob mob) {
        mob.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
    }

    private static void move(GameTestHelper helper, ServerPlayer player, Vec3 where) {
        Vec3 there = helper.absoluteVec(where);
        player.teleportTo(there.x, there.y, there.z);
    }

    /** Covers the 9×9 platform with still water one block deep, inside a rim of stone. */
    private static void flood(GameTestHelper helper) {
        for (Block block : List.of(Blocks.STONE, Blocks.WATER)) {
            for (int x = 0; x < 9; x++) {
                for (int z = 0; z < 9; z++) {
                    boolean rim = x == 0 || x == 8 || z == 0 || z == 8;
                    if (rim == (block == Blocks.STONE)) {
                        helper.setBlock(new BlockPos(x, 1, z), block);
                    }
                }
            }
        }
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
