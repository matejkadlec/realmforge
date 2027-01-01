package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.combat.CombatEvent;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;

/**
 * RLM-932: {@code realmforge:lunge}, a mob's rush or leap along a fixed line, with Test Lunge Rush (a 1 s cast, 12 blocks
 * a second, 4 blocks beyond the aimed point) and Test Lunge Leap (a 0.6 s cast, a top 1 block high), cast by the test
 * brawler; and the marks of a custom mob's cast. The points of a marked line are {@code LungeLineTest}'s.
 */
public final class LungeGameTests {
    private static final int ATTACK_INTERVAL = 30;
    /** What the rush stuns its caster for at the end of its line, and when a wall stopped it, in ticks. */
    private static final int END_STUN = 30;
    private static final int BLOCKED_STUN = 50;
    private static final Vec3 START = new Vec3(2.5, 1, 8.5);
    /** 4 blocks from {@link #START}, along x. */
    private static final Vec3 AIM = new Vec3(6.5, 1, 8.5);
    private static final double RUSH_END = 10.5;

    private LungeGameTests() {
    }

    /** A rush ends at the aimed point and its overshoot, and the brawler is lunging from the cast's end until then. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aRushEndsBeyondTheAimedPoint(GameTestHelper helper) {
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), GeneratedSpells.TEST_LUNGE_RUSH);
        lunge.castAt(SpellAim.at(helper.absoluteVec(AIM)));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            assertNear(helper, lunge.end, new Vec3(RUSH_END, 1, 8.5));
            helper.assertTrue(lunge.top < 0.1, "a rush stays on the ground, and it rose " + lunge.top);
            // 8 blocks at 0.6 a tick.
            helper.assertTrue(lunge.ticks >= 13 && lunge.ticks <= 16, "it took " + lunge.ticks + " ticks");
            int stun = lunge.stun;
            helper.assertTrue(stun > 0 && stun <= END_STUN, "the end of its line stuns it for 1.5 s: " + stun);
        });
    }

    /** A rush off a ledge comes down with the floor and still ends where its line does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aRushFollowsTheFloorDown(GameTestHelper helper) {
        for (int x = 1; x <= 4; x++) {
            for (int z = 7; z <= 9; z++) {
                helper.setBlock(new BlockPos(x, 1, z), Blocks.STONE);
            }
        }
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START.add(0, 1, 0)), GeneratedSpells.TEST_LUNGE_RUSH);
        lunge.castAt(SpellAim.at(helper.absoluteVec(AIM)));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            assertNear(helper, lunge.end, new Vec3(RUSH_END, 1, 8.5));
            List<Vec3> points = lunge.path.points().stream().map(helper::relativeVec).toList();
            helper.assertTrue(points.stream().allMatch(point -> Math.abs(point.y - (point.x < 5 ? 2 : 1)) < 0.01),
                    "its line is marked on the ground: " + points);
        });
    }

    /** A leap's top is its lift above its start, and it comes down on the aimed point. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aLeapRisesByItsLiftAndLandsOnTheAimedPoint(GameTestHelper helper) {
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), GeneratedSpells.TEST_LUNGE_LEAP);
        lunge.castAt(SpellAim.at(helper.absoluteVec(AIM)));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            assertNear(helper, lunge.end, AIM);
            helper.assertTrue(Math.abs(lunge.top - 1) <= 0.25, "its top is 1 block high, not " + lunge.top);
            helper.assertTrue(lunge.caster.onGround(), "it ends on the ground");
        });
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aRushHitsATargetThatStandsStillOnce(GameTestHelper helper) {
        hitsAStandingTargetOnce(helper, GeneratedSpells.TEST_LUNGE_RUSH, "qa-rush-stands");
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aLeapHitsATargetThatStandsStillOnce(GameTestHelper helper) {
        hitsAStandingTargetOnce(helper, GeneratedSpells.TEST_LUNGE_LEAP, "qa-leap-stands");
    }

    private static void hitsAStandingTargetOnce(GameTestHelper helper, ResourceKey<Spell> spell, String name) {
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), spell);
        lunge.at(player(helper, name, AIM));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            helper.assertTrue(helper.getTick() >= lunge.endTick + 10, "ten ticks after the lunge");
            helper.assertValueEqual(lunge.hits, 1, "hits on a target that stood still");
            lunge.leave();
        });
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aRushMissesATargetThatLeftItsLine(GameTestHelper helper) {
        missesATargetThatSidestepped(helper, GeneratedSpells.TEST_LUNGE_RUSH, "qa-rush-steps", RUSH_END);
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aLeapMissesATargetThatLeftItsLine(GameTestHelper helper) {
        missesATargetThatSidestepped(helper, GeneratedSpells.TEST_LUNGE_LEAP, "qa-leap-steps", AIM.x);
    }

    /** A target that moved 3 blocks sideways during the cast takes nothing, and the lunge goes where it aimed. */
    private static void missesATargetThatSidestepped(GameTestHelper helper, ResourceKey<Spell> spell, String name,
            double end) {
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), spell);
        ServerPlayer player = player(helper, name, AIM);
        lunge.at(player);
        helper.runAfterDelay(Lunge.CAST_TICK + 5, () -> {
            helper.assertTrue(lunge.casting(), "the cast runs as the target steps aside");
            Vec3 aside = helper.absoluteVec(AIM.add(0, 0, 3));
            player.teleportTo(aside.x, aside.y, aside.z);
        });
        helper.succeedWhen(() -> {
            lunge.assertOver();
            helper.assertTrue(helper.getTick() >= lunge.endTick + 10, "ten ticks after the lunge");
            assertNear(helper, lunge.end, new Vec3(end, 1, 8.5));
            helper.assertValueEqual(lunge.hits, 0, "hits on a target that left the line");
            lunge.leave();
        });
    }

    /** A wall stops a rush, and its caster takes the longer stun of {@code blocked_effects} alone. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aWallStopsARush(GameTestHelper helper) {
        for (int y = 1; y <= 4; y++) {
            for (int z = 5; z <= 11; z++) {
                helper.setBlock(new BlockPos(8, y, z), Blocks.STONE);
            }
        }
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), GeneratedSpells.TEST_LUNGE_RUSH);
        lunge.castAt(SpellAim.at(helper.absoluteVec(AIM)));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            assertNear(helper, lunge.end, new Vec3(8 - lunge.caster.getBbWidth() / 2, 1, 8.5));
            int stun = lunge.stun;
            helper.assertTrue(stun > END_STUN && stun <= BLOCKED_STUN, "the wall stuns it for 2.5 s: " + stun);
        });
    }

    /** A wall it meets at an angle stops it where its line does: it never slides along the wall, off what it marked. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aWallAtAnAngleStopsARush(GameTestHelper helper) {
        for (int y = 1; y <= 4; y++) {
            for (int z = 1; z <= 15; z++) {
                helper.setBlock(new BlockPos(8, y, z), Blocks.STONE);
            }
        }
        // Diagonally across the platform, so both axes carry half of its speed.
        Vec3 start = new Vec3(2.5, 1, 4.5);
        Lunge lunge = new Lunge(helper, idleBrawler(helper, start), GeneratedSpells.TEST_LUNGE_RUSH);
        lunge.castAt(SpellAim.at(helper.absoluteVec(start.add(4, 0, 4))));
        helper.succeedWhen(() -> {
            lunge.assertOver();
            Vec3 end = helper.relativeVec(lunge.end).subtract(start);
            double atWall = 8 - lunge.caster.getBbWidth() / 2 - start.x;
            helper.assertTrue(Math.abs(end.x - atWall) < 0.1, "it ends at the wall, not at " + end.add(start));
            double beside = Math.abs(end.z - end.x) / Math.sqrt(2);
            helper.assertTrue(beside <= 0.5, "it ends on its line, not " + beside + " blocks beside it");
            int stun = lunge.stun;
            helper.assertTrue(stun > END_STUN && stun <= BLOCKED_STUN, "the wall stuns it for 2.5 s: " + stun);
        });
    }

    /** A stun in the middle of a rush stops it there, without what its end does to the caster. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 120)
    public static void aStunStopsARush(GameTestHelper helper) {
        int stun = 10;
        Lunge lunge = new Lunge(helper, idleBrawler(helper, START), GeneratedSpells.TEST_LUNGE_RUSH);
        lunge.castAt(SpellAim.at(helper.absoluteVec(AIM)));
        // Not "on tick 5": a test's callbacks run in no fixed order within a tick, so this one may see 4 and then 6.
        helper.onEachTick(() -> {
            if (lunge.ticks >= 5 && lunge.caster.isLunging() && !lunge.caster.hasEffect(GeneratedEffects.STUNNED)) {
                lunge.caster.addEffect(new MobEffectInstance(GeneratedEffects.STUNNED, stun));
            }
        });
        helper.succeedWhen(() -> {
            lunge.assertOver();
            helper.assertTrue(lunge.stun <= stun, "the end of its line stuns nobody: " + lunge.stun);
            helper.assertTrue(helper.getTick() >= lunge.endTick + 20, "twenty ticks after the stun");
            double x = helper.relativeVec(lunge.caster.position()).x;
            helper.assertTrue(x > START.x + 1 && x < AIM.x + 1, "it stopped on its way, at " + x);
        });
    }

    /**
     * It takes no other action while it lunges, and its next melee hit comes one attack interval after it landed beside
     * its target. Test Stomp, its ability, is on its cooldown, so only its hits are left.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aLungingMobHitsAnIntervalAfterItLanded(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-leap-hits", AIM);
        MeleeMob brawler = helper.spawn(GeneratedMobs.TEST_BRAWLER.get(), START);
        brawler.targetSelector.removeAllGoals(goal -> true);
        Lunge lunge = new Lunge(helper, brawler, GeneratedSpells.TEST_LUNGE_LEAP);
        lunge.target = player;
        long[] hit = {0};
        helper.runAfterDelay(Lunge.CAST_TICK, () -> lunge.cast(GeneratedSpells.TEST_STOMP, SpellAim.NONE));
        // The stomp's 1 s cast and the 0.5 s global cooldown, which began with it.
        helper.runAfterDelay(Lunge.CAST_TICK + 25, () -> {
            lunge.cast(GeneratedSpells.TEST_LUNGE_LEAP, SpellAim.at(player));
            brawler.setTarget(player);
        });
        int[] last = {brawler.getLastHurtMobTimestamp()};
        helper.onEachTick(() -> {
            player.setHealth(player.getMaxHealth());
            if (brawler.getLastHurtMobTimestamp() != last[0]) {
                last[0] = brawler.getLastHurtMobTimestamp();
                helper.assertFalse(brawler.isLunging(), "it hit during its lunge");
                if (hit[0] == 0) {
                    hit[0] = helper.getTick();
                }
            }
        });
        helper.succeedWhen(() -> {
            lunge.assertOver();
            helper.assertTrue(hit[0] > 0, "it hits its target after the lunge");
            long pause = hit[0] - lunge.endTick;
            helper.assertTrue(pause >= ATTACK_INTERVAL - 1 && pause <= ATTACK_INTERVAL + 15,
                    "its first hit came " + pause + " ticks after the lunge, with an interval of " + ATTACK_INTERVAL);
            lunge.leave();
        });
    }

    /**
     * While a lunge is being cast its line is marked with forced dust from the mob to its end, and a leap's landing with
     * a ring; the ring of an area (Test Stomp) shows for a mob that is no boss too.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aCustomMobsCastIsMarked(GameTestHelper helper) {
        ServerPlayer watcher = QaPlayers.loginOnPlatform(helper, "qa-lunge-marks", new Vec3(1.5, 1, 1.5));
        watcher.setGameMode(GameType.SPECTATOR);
        MeleeMob brawler = idleBrawler(helper, START);
        Lunge lunge = new Lunge(helper, brawler, GeneratedSpells.TEST_LUNGE_LEAP);
        helper.startSequence()
                .thenExecuteAfter(Lunge.CAST_TICK, () -> {
                    QaPlayers.sentPackets(watcher, ClientboundLevelParticlesPacket.class);
                    lunge.cast(GeneratedSpells.TEST_LUNGE_LEAP, SpellAim.at(helper.absoluteVec(AIM)));
                })
                .thenExecuteAfter(7, () -> {
                    CustomMob.LungePath path = brawler.lungePath().orElseThrow();
                    helper.assertValueEqual(path.points().size(), 9, "points of a line of 4 blocks");
                    CustomMob.Landing landing = path.landing().orElseThrow();
                    helper.assertValueEqual(landing.radius(), 1.25, "its landing's radius");
                    helper.assertTrue(brawler.landing().isEmpty(), "a lunge is no area");
                    List<Vec3> dust = dust(helper, watcher);
                    for (Vec3 point : path.points()) {
                        helper.assertTrue(dust.stream().anyMatch(at -> at.distanceTo(point.add(0, 0.1, 0)) < 0.01),
                                "dust marks the line at " + helper.relativeVec(point));
                    }
                    helper.assertTrue(onRing(dust, landing) >= 10, "dust marks its landing's ring");
                })
                .thenWaitUntil(() -> lunge.assertOver())
                .thenExecuteAfter(1, () -> {
                    dust(helper, watcher);
                    lunge.cast(GeneratedSpells.TEST_STOMP, SpellAim.NONE);
                })
                .thenExecuteAfter(6, () -> {
                    helper.assertTrue(brawler.lungePath().isEmpty(), "an area is no lunge");
                    CustomMob.Landing landing = brawler.landing().orElseThrow();
                    helper.assertValueEqual(landing.radius(), 3.0, "the stomp's radius");
                    helper.assertTrue(onRing(dust(helper, watcher), landing) >= 30, "dust marks the stomp's ring");
                    logout(watcher);
                })
                .thenSucceed();
    }

    private static long onRing(List<Vec3> dust, CustomMob.Landing ring) {
        return dust.stream().filter(at -> Math.abs(at.subtract(ring.middle()).horizontalDistance() - ring.radius())
                < 0.01).count();
    }

    /** Where the dust lay that the server sent {@code watcher} since the last look, each particle of it forced. */
    private static List<Vec3> dust(GameTestHelper helper, ServerPlayer watcher) {
        List<ClientboundLevelParticlesPacket> dust = QaPlayers
                .sentPackets(watcher, ClientboundLevelParticlesPacket.class).stream()
                .filter(packet -> packet.getParticle() instanceof DustParticleOptions).toList();
        helper.assertTrue(dust.stream().allMatch(ClientboundLevelParticlesPacket::isOverrideLimiter),
                "every particle of a mark overrides the client's particle limiter");
        return dust.stream().map(packet -> new Vec3(packet.getX(), packet.getY(), packet.getZ())).toList();
    }

    /** The last lunge of a brawler, followed every tick. */
    private static final class Lunge {
        /** When the brawler casts: it stands on the ground by then. */
        private static final int CAST_TICK = 5;

        private final GameTestHelper helper;
        private final MeleeMob caster;
        private final ResourceKey<Spell> spell;
        private final Consumer<CombatEvent.Hit> onHit = this::onHit;
        private ServerPlayer target;
        private int hits;
        private CustomMob.LungePath path;
        private Vec3 from;
        private double top;
        private int ticks;
        private Vec3 end;
        private long endTick;
        /** The ticks of stun left when the lunge had just ended. */
        private int stun;

        private Lunge(GameTestHelper helper, MeleeMob caster, ResourceKey<Spell> spell) {
            this.helper = helper;
            this.caster = caster;
            this.spell = spell;
            helper.onEachTick(this::follow);
        }

        private void castAt(SpellAim aim) {
            helper.runAfterDelay(CAST_TICK, () -> cast(spell, aim));
        }

        /** Casts at {@code player} and counts the caster's hits on them. */
        private void at(ServerPlayer player) {
            target = player;
            NeoForge.EVENT_BUS.addListener(CombatEvent.Hit.class, onHit);
            castAt(SpellAim.at(player));
        }

        private void cast(ResourceKey<Spell> key, SpellAim aim) {
            helper.assertTrue(SpellCaster.cast(caster, key, aim).success(), "the brawler casts " + key.identifier());
        }

        private void onHit(CombatEvent.Hit event) {
            if (event.getEntity() == target && event.getSource().getEntity() == caster) {
                hits++;
            }
        }

        private boolean casting() {
            return Spells.currentCast(caster).filter(cast -> cast.spell().equals(spell)).isPresent();
        }

        private void follow() {
            if (casting()) {
                helper.assertFalse(caster.isLunging(), "it lunges before its cast ended");
                path = caster.lungePath().orElseThrow();
                from = caster.position();
            }
            if (caster.isLunging()) {
                ticks++;
                top = Math.max(top, caster.getY() - from.y);
            } else if (ticks > 0 && end == null) {
                end = caster.position();
                endTick = helper.getTick();
                MobEffectInstance stunned = caster.getEffect(GeneratedEffects.STUNNED);
                stun = stunned == null ? 0 : stunned.getDuration();
            }
        }

        private void assertOver() {
            helper.assertTrue(end != null, "the lunge is over");
        }

        private void leave() {
            NeoForge.EVENT_BUS.unregister(onHit);
            logout(target);
        }
    }

    private static void assertNear(GameTestHelper helper, Vec3 end, Vec3 expected) {
        Vec3 at = helper.relativeVec(end);
        helper.assertTrue(at.distanceTo(expected) <= 0.5, "the lunge ended at " + at + ", not at " + expected);
    }

    /** A test brawler that does nothing but what the test has it cast. */
    private static MeleeMob idleBrawler(GameTestHelper helper, Vec3 where) {
        MeleeMob brawler = helper.spawn(GeneratedMobs.TEST_BRAWLER.get(), where);
        brawler.targetSelector.removeAllGoals(goal -> true);
        brawler.goalSelector.removeAllGoals(goal -> true);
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
