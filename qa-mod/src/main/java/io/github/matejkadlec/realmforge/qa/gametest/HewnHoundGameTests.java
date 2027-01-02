package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.combat.CombatEvent;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.spell.SpellCast;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import org.slf4j.Logger;

/**
 * RLM-935: the Hewn Hound, Undervault's pack runner. It is a little faster than a walking player, and with its target 4
 * to 8 blocks away it crouches for 0.6 s and pounces at the spot the target stood on ({@code hound_pounce}), at most
 * every 6 s. Its numbers, sounds, tag and levels are {@link ContentMobGameTests}' and {@link CustomMobGameTests}', where
 * it spawns {@link RealmSpawnGameTests}', and the rules of abilities and lunges {@link MeleeAbilityGameTests}' and
 * {@link LungeGameTests}'.
 */
public final class HewnHoundGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();

    private static final int CROUCH = 12;
    private static final int COOLDOWN = 120;
    private static final int ATTACK_INTERVAL = 20;
    private static final double LANDING_RADIUS = 1.25;
    private static final Vec3 START = new Vec3(3.5, 1, 8.5);
    /** 6 blocks from {@link #START}, in the middle of its pounce's range window. */
    private static final Vec3 SPOT = new Vec3(9.5, 1, 8.5);

    private HewnHoundGameTests() {
    }

    /**
     * It runs up to its target across flat ground at 4.5 to 5.2 blocks a second: faster than a player walks (4.3), slower
     * than one sprints (5.6). Measured from its second block on, when it is up to speed, until it may pounce.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itRunsALittleFasterThanAPlayerWalks(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-runs", new Vec3(16, 1, 8.5));
        MeleeMob hound = hound(helper, new Vec3(1, 1, 8.5), player);
        List<Vec3> run = new ArrayList<>();
        List<Long> times = new ArrayList<>();
        helper.onEachTick(() -> {
            double x = helper.relativeVec(hound.position()).x;
            if (x >= 2 && Spells.currentCast(hound).isEmpty() && !hound.isLunging() && x < 7.5) {
                run.add(hound.position());
                times.add(hound.level().getGameTime());
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(pouncing(hound), "it pounces at the end of its run");
            double blocks = run.getLast().subtract(run.getFirst()).horizontalDistance();
            helper.assertTrue(blocks > 4, "it ran " + blocks + " blocks");
            double speed = blocks / (times.getLast() - times.getFirst()) * 20;
            LOGGER.info("The Hewn Hound runs {} blocks a second", speed);
            helper.assertTrue(speed >= 4.5 && speed <= 5.2, "it runs " + speed + " blocks a second");
            logout(player);
        });
    }

    /**
     * At a target 6 blocks away it crouches for 0.6 s with a snarl, leaps and lands within 1.25 blocks of it, which hurts
     * it once; its first bite comes no sooner than one second after it landed.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itPouncesAtItsTargetAndBitesASecondLater(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-pounces", SPOT);
        MeleeMob hound = hound(helper, START, player);
        long start = helper.getLevel().getGameTime();
        Pounces pounces = new Pounces(helper, hound, player);
        helper.succeedWhen(() -> {
            helper.assertTrue(!pounces.bites.isEmpty(), "it bites after its pounce: " + pounces);
            Pounce pounce = pounces.all.getFirst();
            helper.assertTrue(pounce.crouched, "it crouches");
            long crouch = pounce.leapt - pounce.began;
            helper.assertTrue(Math.abs(crouch - CROUCH) <= 1, "it crouched for " + crouch + " ticks");
            pounces.assertLandedAt(pounce, SPOT);
            List<Long> hits = pounces.hits.stream().filter(hit -> hit < pounces.bites.getFirst()).toList();
            helper.assertTrue(hits.size() == 1 && Math.abs(hits.getFirst() - pounce.landed) <= 1,
                    "its landing hurts the target once: " + pounces);
            // A lunge ends after the tick's tests have run, so they see it a tick late; its hit has the tick it landed in.
            long pause = pounces.bites.getFirst() - hits.getFirst();
            helper.assertTrue(pause >= ATTACK_INTERVAL, "it bit " + pause + " ticks after it landed");
            helper.assertTrue(SoundLog.near(hound.level(), helper.absoluteVec(START), 3, start)
                    .contains(Realmforge.id("entity.hewn_hound.pounce")), "it snarls as it crouches");
            pounces.leave();
        });
    }

    /** A target that stepped 3 blocks aside during the crouch takes nothing: it lands where the target had stood. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aStepAsideDodgesItsPounce(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-dodged", SPOT);
        MeleeMob hound = hound(helper, START, player);
        Pounces pounces = new Pounces(helper, hound, player);
        boolean[] aside = {false};
        helper.onEachTick(() -> {
            if (!aside[0] && pouncing(hound) && hound.level().getGameTime() >= pounces.began() + CROUCH / 2) {
                move(helper, player, SPOT.add(0, 0, 3));
                aside[0] = true;
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(aside[0] && !pounces.all.isEmpty() && pounces.all.getFirst().landed > 0,
                    "the pounce at a target that stepped aside is over: " + pounces);
            Pounce pounce = pounces.all.getFirst();
            helper.assertTrue(hound.level().getGameTime() >= pounce.landed + ATTACK_INTERVAL / 2,
                    "half a second after it landed");
            pounces.assertLandedAt(pounce, SPOT);
            helper.assertTrue(pounces.hits.isEmpty(), "the pounce hurt a target that stepped aside: " + pounces);
            pounces.leave();
        });
    }

    /** It never pounces at a target nearer than 4 blocks or farther than 8, and does at one in between. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void itPouncesOnlyInsideItsRangeWindow(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-window", START.add(3.5, 0, 0));
        MeleeMob hound = hound(helper, START, player);
        root(hound);
        int step = 50;
        long start = hound.level().getGameTime();
        int[] stage = {0};
        helper.onEachTick(() -> {
            heal(player);
            long now = hound.level().getGameTime() - start;
            if (stage[0] < 2) {
                helper.assertFalse(pouncing(hound), "it pounces at a target " + (stage[0] == 0 ? 3.5 : 8.5)
                        + " blocks away");
                if (now >= step * (stage[0] + 1)) {
                    helper.assertTrue(hound.getTarget() == player && hound.hasLineOfSight(player), "it sees its target");
                    move(helper, player, START.add(stage[0] == 0 ? 8.5 : 6, 0, 0));
                    stage[0]++;
                }
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(stage[0] == 2 && pouncing(hound), "it pounces at a target 6 blocks away");
            logout(player);
        });
    }

    /** With its target always 6 blocks away it pounces again only 6 s after the last crouch ended, and then soon. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 400)
    public static void itPouncesAtMostEverySixSeconds(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-cooldown", SPOT);
        MeleeMob hound = hound(helper, START, player);
        // It stays where it landed.
        root(hound);
        Pounces pounces = new Pounces(helper, hound, player);
        int[] moved = {0};
        helper.onEachTick(() -> {
            if (pounces.all.size() > moved[0] && pounces.all.getLast().landed > 0) {
                moved[0]++;
                move(helper, player, moved[0] % 2 == 1 ? START : SPOT);
            }
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(pounces.all.size() >= 3, "three pounces: " + pounces);
            for (int i = 1; i < pounces.all.size(); i++) {
                long pause = pounces.all.get(i).began - pounces.all.get(i - 1).leapt;
                helper.assertTrue(pause >= COOLDOWN - 1 && pause <= COOLDOWN + 10,
                        "it pounced again " + pause + " ticks after a pounce: " + pounces);
            }
            pounces.leave();
        });
    }

    /** Its landing spares the stone creatures beside its target, a Sentinel and another Hound: a pack never bites itself. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void itsPounceSparesStoneCreatures(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-hound-spares", SPOT);
        MeleeMob hound = hound(helper, START, player);
        List<LivingEntity> kin = List.of(helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), SPOT.add(0.5, 0, 0.8)),
                helper.spawn(GeneratedMobs.HEWN_HOUND.get(), SPOT.add(0.5, 0, -0.8)));
        kin.forEach(mob -> ((MeleeMob) mob).setNoAi(true));
        Pounces pounces = new Pounces(helper, hound, player);
        helper.succeedWhen(() -> {
            helper.assertTrue(!pounces.hits.isEmpty(), "its pounce hurts its target: " + pounces);
            Vec3 landed = pounces.all.getFirst().where;
            for (LivingEntity mob : kin) {
                double away = mob.position().subtract(landed).horizontalDistance();
                helper.assertTrue(away < LANDING_RADIUS, mob + " stands " + away + " blocks from where it landed");
                helper.assertValueEqual(mob.getHealth(), mob.getMaxHealth(), "the health of " + mob);
            }
            pounces.leave();
        });
    }

    /** One pounce by game time: when the crouch began, when it leapt, and when and where it landed. */
    private static final class Pounce {
        private final long began;
        private boolean crouched;
        private long leapt;
        private long landed;
        private Vec3 where;

        private Pounce(long began) {
            this.began = began;
        }

        @Override
        public String toString() {
            return "crouch " + began + ", leap " + leapt + ", landed " + landed;
        }
    }

    /** What a Hound does to its target, followed every tick: its pounces, every hit, and which of them were bites. */
    private static final class Pounces {
        private final GameTestHelper helper;
        private final MeleeMob hound;
        private final ServerPlayer player;
        private final List<Pounce> all = new ArrayList<>();
        private final List<Long> hits = new ArrayList<>();
        private final List<Long> bites = new ArrayList<>();
        private final Consumer<CombatEvent.Hit> onHit = this::onHit;
        private int lastBite;

        private Pounces(GameTestHelper helper, MeleeMob hound, ServerPlayer player) {
            this.helper = helper;
            this.hound = hound;
            this.player = player;
            this.lastBite = hound.getLastHurtMobTimestamp();
            NeoForge.EVENT_BUS.addListener(CombatEvent.Hit.class, onHit);
            helper.onEachTick(this::follow);
        }

        private void onHit(CombatEvent.Hit event) {
            if (event.getEntity() == player && event.getSource().getEntity() == hound) {
                hits.add(hound.level().getGameTime());
            }
        }

        private void follow() {
            heal(player);
            long now = hound.level().getGameTime();
            if (pouncing(hound) && (all.isEmpty() || all.getLast().leapt > 0)) {
                all.add(new Pounce(now));
            }
            if (!all.isEmpty()) {
                Pounce last = all.getLast();
                last.crouched |= hound.castAnimation().filter(SpellCast.Animation.CROUCH::equals).isPresent();
                if (hound.isLunging() && last.leapt == 0) {
                    last.leapt = now;
                } else if (!hound.isLunging() && last.leapt > 0 && last.landed == 0) {
                    last.landed = now;
                    last.where = hound.position();
                }
            }
            // Only a melee hit sets it, never a spell's (Mob#doHurtTarget).
            if (hound.getLastHurtMobTimestamp() != lastBite) {
                lastBite = hound.getLastHurtMobTimestamp();
                bites.add(now);
            }
        }

        private long began() {
            return all.isEmpty() ? Long.MAX_VALUE - CROUCH : all.getLast().began;
        }

        private void assertLandedAt(Pounce pounce, Vec3 spot) {
            double away = pounce.where.subtract(helper.absoluteVec(spot)).horizontalDistance();
            helper.assertTrue(away <= LANDING_RADIUS, "it landed " + away + " blocks from where its target stood");
        }

        private void leave() {
            NeoForge.EVENT_BUS.unregister(onHit);
            logout(player);
        }

        @Override
        public String toString() {
            return "pounces " + all + ", hits " + hits + ", bites " + bites;
        }
    }

    private static boolean pouncing(MeleeMob hound) {
        return Spells.currentCast(hound).filter(cast -> cast.spell().equals(GeneratedSpells.HOUND_POUNCE)).isPresent();
    }

    /** A Hewn Hound that fights {@code player} and nobody else. */
    private static MeleeMob hound(GameTestHelper helper, Vec3 where, ServerPlayer player) {
        MeleeMob hound = helper.spawn(GeneratedMobs.HEWN_HOUND.get(), where);
        hound.targetSelector.removeAllGoals(goal -> true);
        hound.setTarget(player);
        return hound;
    }

    private static void root(MeleeMob mob) {
        mob.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
    }

    private static void heal(ServerPlayer player) {
        player.setHealth(player.getMaxHealth());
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
