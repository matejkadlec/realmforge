package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.spell.BlinkEffect;
import io.github.matejkadlec.realmforge.spell.CastFailure;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.EffectContext;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellTarget;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.Summons;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.network.protocol.game.ClientboundSoundEntityPacket;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/**
 * The blink effect (RLM-821, architecture 11.3), with the test spell {@code test_oracle_blink} (within 8 blocks, at least
 * 4 from the target, with the caster's summons), or an effect of its own where a test needs other numbers. The caster is
 * the test oracle, whose arena has a radius of 12, a husk without AI or a player.
 */
public final class BlinkGameTests {
    private static final Vec3 MIDDLE = new Vec3(8.5, 1, 8.5);
    private static final double RADIUS = 8;
    private static final double MIN_DISTANCE = 4;

    private BlinkGameTests() {
    }

    /**
     * In a closed room of 9x9 blocks, 6 high, with floor to stand on all round it, the oracle's home 3 blocks off its
     * middle: 100 blinks, one a tick, all land inside the room, on its floor, in no block, within the radius of home, on
     * another block than before and away from the target; and the oracle never resets, so its wound stays.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void aBossNeverBlinksOutOfItsRoom(GameTestHelper helper) {
        room(helper);
        BossMob oracle = oracle(helper, new Vec3(11.5, 1, 8.5));
        Husk target = husk(helper, new Vec3(6.5, 1, 8.5));
        int[] blinks = new int[1];
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    oracle.setTarget(target);
                    oracle.setHealth(oracle.getMaxHealth() * 0.9F);
                })
                .thenExecuteFor(100, () -> {
                    Vec3 before = oracle.position();
                    assertCast(helper, oracle, GeneratedSpells.TEST_ORACLE_BLINK);
                    blinks[0]++;
                    Vec3 at = helper.relativeVec(oracle.position());
                    helper.assertTrue(at.x > 4 && at.x < 13 && at.z > 4 && at.z < 13 && at.y == 1,
                            "on the room's floor: " + at);
                    helper.assertTrue(helper.getLevel().noCollision(oracle), "in no block: " + at);
                    helper.assertTrue(oracle.inArena(oracle), "inside the arena: " + at);
                    helper.assertTrue(across(oracle.position(), oracle.middle().orElseThrow()) <= RADIUS,
                            "within the radius of home: " + at);
                    helper.assertTrue(oracle.position().distanceTo(before) >= 1, "another spot than before: " + at);
                    helper.assertTrue(oracle.position().distanceTo(target.position()) >= MIN_DISTANCE,
                            "away from the target: " + at);
                    helper.assertTrue(oracle.getHealth() < oracle.getMaxHealth(), "it never reset");
                })
                .thenExecute(() -> helper.assertTrue(blinks[0] >= 100, "blinks: " + blinks[0]))
                .thenSucceed();
    }

    /** A blink wider than the arena stays inside the arena, counted from home and not from where the boss stands. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aBossBlinksInsideItsArena(GameTestHelper helper) {
        BossMob oracle = oracle(helper, new Vec3(1.5, 1, 1.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    for (int blink = 0; blink < 100; blink++) {
                        apply(helper, oracle, new BlinkEffect(BlinkEffect.MAX_RADIUS, 0, false));
                        helper.assertTrue(oracle.inArena(oracle), "inside the arena: "
                                + helper.relativeVec(oracle.position()));
                        apply(helper, oracle, new BlinkEffect(3, 0, false));
                        helper.assertTrue(across(oracle.position(), oracle.middle().orElseThrow()) <= 3,
                                "within 3 blocks of home: " + helper.relativeVec(oracle.position()));
                    }
                })
                .thenSucceed();
    }

    /** A boss also keeps away from the players in its arena that are not its target. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aBossKeepsAwayFromEveryPlayerInItsArena(GameTestHelper helper) {
        BossMob oracle = oracle(helper, MIDDLE);
        Husk target = husk(helper, new Vec3(4.5, 1, 8.5));
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-blink-arena", new Vec3(12.5, 1, 8.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(oracle.home().isPresent(), "the oracle took its home"))
                .thenExecute(() -> {
                    oracle.setTarget(target);
                    for (int blink = 0; blink < 50; blink++) {
                        assertCast(helper, oracle, GeneratedSpells.TEST_ORACLE_BLINK);
                        for (LivingEntity enemy : List.of(target, player)) {
                            helper.assertTrue(oracle.position().distanceTo(enemy.position()) >= MIN_DISTANCE,
                                    "away from " + enemy + ": " + helper.relativeVec(oracle.position()));
                        }
                    }
                    CastGameTests.logout(player);
                })
                .thenSucceed();
    }

    /** Where no spot keeps the distance, the caster takes the one farthest from its target. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aBlinkWithoutRoomForItsDistanceGoesFarthest(GameTestHelper helper) {
        Husk caster = husk(helper, MIDDLE);
        caster.setTarget(husk(helper, new Vec3(7.5, 1, 8.5)));
        apply(helper, caster, new BlinkEffect(2, BlinkEffect.MAX_MIN_DISTANCE, false));
        helper.assertValueEqual(helper.relativeVec(caster.position()), new Vec3(10.5, 1, 8.5),
                "the farthest of the 12 blocks round it");
        helper.succeed();
    }

    /** With nowhere to go (a lone block in the air), the caster stays, and the spell is on cooldown all the same. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 100)
    public static void aBlinkWithoutASpotStays(GameTestHelper helper) {
        helper.setBlock(4, 4, 4, Blocks.STONE);
        Husk caster = husk(helper, new Vec3(4.5, 5, 4.5));
        Vec3 before = caster.position();
        assertCast(helper, caster, GeneratedSpells.TEST_ORACLE_BLINK);
        helper.assertValueEqual(caster.position(), before, "where it stands");
        helper.startSequence()
                // Past the global cooldown of 0.5 s, within the spell's own 2 s.
                .thenExecuteAfter(20, () -> helper.assertValueEqual(
                        cast(helper, caster, GeneratedSpells.TEST_ORACLE_BLINK).failure(),
                        Optional.of(CastFailure.ON_COOLDOWN), "the next cast"))
                .thenSucceed();
    }

    /** Every summon of the caster jumps with it, each to a spot of its own; without {@code with_summons} none does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aCastersSummonsBlinkWithIt(GameTestHelper helper) {
        room(helper);
        Husk caster = husk(helper, MIDDLE);
        assertCast(helper, caster, GeneratedSpells.TEST_TITAN_SUMMON);
        assertCast(helper, caster, GeneratedSpells.TEST_TITAN_SUMMON);
        List<Mob> summons = Summons.of(caster);
        helper.assertValueEqual(summons.size(), 3, "summons");
        summons.forEach(summon -> summon.setNoAi(true));
        for (int blink = 0; blink < 20; blink++) {
            Map<LivingEntity, Vec3> before = new HashMap<>(Map.of(caster, caster.position()));
            summons.forEach(summon -> before.put(summon, summon.position()));
            assertCast(helper, caster, GeneratedSpells.TEST_ORACLE_BLINK);
            before.forEach((body, from) -> {
                Vec3 at = helper.relativeVec(body.position());
                helper.assertTrue(body.position().distanceTo(from) >= 1, body + " jumped: " + at);
                helper.assertTrue(at.x > 4 && at.x < 13 && at.z > 4 && at.z < 13 && at.y == 1, "in the room: " + at);
                helper.assertTrue(helper.getLevel().getEntities(body, body.getBoundingBox(),
                        LivingEntity.class::isInstance).isEmpty(), "in no other creature: " + at);
            });
        }
        List<Vec3> stood = summons.stream().map(Mob::position).toList();
        apply(helper, caster, new BlinkEffect(RADIUS, 0, false));
        helper.assertValueEqual(summons.stream().map(Mob::position).toList(), stood, "summons left alone");
        helper.succeed();
    }

    /** A player blinks too, round themselves; the look bursts and the spell's sound plays once at each end. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aPlayersBlinkShowsAndSoundsAtBothEnds(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-blink-player", MIDDLE);
        Vec3 from = player.position();
        QaPlayers.sentPackets(player, ClientboundSoundPacket.class);
        assertCast(helper, player, GeneratedSpells.TEST_ORACLE_BLINK);
        Vec3 to = player.position();
        helper.assertTrue(across(from, to) >= 1 && across(from, to) <= RADIUS, "the player moved: " + to);
        List<Object> packets = QaPlayers.sentPackets(player, Object.class);
        List<Vec3> sounds = packets.stream().filter(ClientboundSoundPacket.class::isInstance)
                .map(ClientboundSoundPacket.class::cast)
                .filter(sound -> sound.getSound().value() == SoundEvents.ILLUSIONER_MIRROR_MOVE)
                .map(sound -> new Vec3(sound.getX(), sound.getY(), sound.getZ())).toList();
        helper.assertValueEqual(sounds.size(), 2, "sounds");
        // A sound packet holds floats, which so far out in the test world count in whole blocks.
        helper.assertTrue(across(sounds.getFirst(), from) <= 1 && across(sounds.getLast(), to) <= 1,
                "one at each end: " + sounds);
        helper.assertFalse(packets.stream().filter(ClientboundSoundEntityPacket.class::isInstance)
                .map(ClientboundSoundEntityPacket.class::cast)
                .anyMatch(sound -> sound.getSound().value() == SoundEvents.ILLUSIONER_MIRROR_MOVE), "none twice");
        for (Vec3 end : List.of(from, to)) {
            helper.assertTrue(packets.stream().filter(ClientboundLevelParticlesPacket.class::isInstance)
                    .map(ClientboundLevelParticlesPacket.class::cast)
                    .anyMatch(burst -> across(new Vec3(burst.getX(), burst.getY(), burst.getZ()), end) < 0.01),
                    "a burst at " + helper.relativeVec(end));
        }
        CastGameTests.logout(player);
        helper.succeed();
    }

    /** A closed room of 9x9 blocks, 6 high, on the platform: its walls stand 4 blocks inside the platform's edge. */
    private static void room(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(3, 1, 3, 13, 7, 13)) {
            boolean inside = pos.getX() > 3 && pos.getX() < 13 && pos.getZ() > 3 && pos.getZ() < 13 && pos.getY() < 7;
            if (!inside) {
                helper.setBlock(pos, Blocks.STONE);
            }
        }
    }

    private static double across(Vec3 from, Vec3 to) {
        return to.subtract(from).horizontalDistance();
    }

    private static CastResult cast(GameTestHelper helper, LivingEntity caster, ResourceKey<Spell> spell) {
        return SpellCaster.cast(caster, spell(helper, spell), 1, SpellAim.NONE);
    }

    /** Casts it without a spellbook, off every cooldown. */
    private static void assertCast(GameTestHelper helper, LivingEntity caster, ResourceKey<Spell> spell) {
        Spells.resetCooldowns(caster);
        CastResult result = cast(helper, caster, spell);
        helper.assertTrue(result.success(), "the cast: " + result.failure());
    }

    /** Runs {@code blink} as if the test spell had it. */
    private static void apply(GameTestHelper helper, LivingEntity caster, BlinkEffect blink) {
        blink.apply(EffectContext.of(helper.getLevel(), caster, spell(helper, GeneratedSpells.TEST_ORACLE_BLINK), 1,
                Optional.empty()), SpellTarget.of(caster, caster));
    }

    private static Holder.Reference<Spell> spell(GameTestHelper helper, ResourceKey<Spell> spell) {
        return Spells.get(helper.getLevel().registryAccess(), spell).orElseThrow();
    }

    /** A husk that stands still. */
    private static Husk husk(GameTestHelper helper, Vec3 where) {
        Husk husk = helper.spawn(EntityType.HUSK, where);
        husk.setNoAi(true);
        return husk;
    }

    /** The test oracle, which picks no target by itself and cannot walk. */
    private static BossMob oracle(GameTestHelper helper, Vec3 where) {
        BossMob oracle = (BossMob) helper.spawn(GeneratedMobs.TEST_ORACLE.get(), where);
        oracle.targetSelector.removeAllGoals(goal -> true);
        oracle.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
        return oracle;
    }
}
