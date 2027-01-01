package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import io.github.matejkadlec.realmforge.mob.custom.CustomMobSpec;
import io.github.matejkadlec.realmforge.spell.Decoys;
import io.github.matejkadlec.realmforge.spell.EffectContext;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellTarget;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.Summons;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageSources;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.entity.projectile.arrow.Arrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.Tags;

/**
 * Decoys (RLM-822, architecture 11.3), with the test spell {@code test_titan_decoy}: two images of the caster, of the
 * mob {@code test_titan_image}, which looks like the test titan, that deal a quarter of their damage. The caster is the
 * test titan or a husk without AI. {@code test_sentinel_decoy} brings Hewn Sentinels that deal nothing.
 */
public final class DecoyGameTests {
    private static final Vec3 MIDDLE = new Vec3(8.5, 1, 8.5);
    /** Where a test puts the decoy it is about, and the other one, both away from the caster and the player. */
    private static final Vec3 HERE = new Vec3(13.5, 1, 3.5);
    private static final Vec3 THERE = new Vec3(13.5, 1, 13.5);
    private static final Vec3 PLAYER = new Vec3(2.5, 1, 2.5);
    private static final double SHARE = 0.25;

    private DecoyGameTests() {
    }

    /**
     * A boss's decoys have its name, level, maximum health, armor and share of health, which follows the boss's as it is
     * hurt and heals, and none of what makes it a boss.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aDecoyHasItsOwnersState(GameTestHelper helper) {
        BossMob titan = (BossMob) helper.spawn(GeneratedMobs.TEST_TITAN.get(), MIDDLE);
        titan.targetSelector.removeAllGoals(goal -> true);
        titan.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
        ServerLevel level = helper.getLevel();
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(titan.home().isPresent(), "the titan took its home"))
                .thenExecute(() -> {
                    titan.hurtServer(level, level.damageSources().generic(), titan.getMaxHealth() * 0.2F);
                    helper.assertTrue(titan.getHealth() < titan.getMaxHealth(), "the titan is hurt");
                    for (Mob decoy : cast(helper, titan, GeneratedSpells.TEST_TITAN_DECOY)) {
                        assertImage(helper, decoy, titan);
                        helper.assertFalse(decoy instanceof BossMob || decoy instanceof MobLevels.FixedLevel,
                                "a decoy has no boss's rules");
                        helper.assertFalse(decoy.is(Tags.EntityTypes.BOSSES), "a decoy is no boss");
                        helper.assertTrue(Decoys.stoodFor(decoy) == titan, "it passes for the titan");
                    }
                    titan.hurtServer(level, level.damageSources().generic(), titan.getMaxHealth() * 0.2F);
                })
                .thenExecuteAfter(2, () -> {
                    Summons.of(titan).forEach(decoy -> assertImage(helper, decoy, titan));
                    titan.setHealth(titan.getMaxHealth());
                    MobLevels.setLevel(titan, 9);
                })
                .thenExecuteAfter(2, () -> {
                    helper.assertValueEqual(Summons.of(titan).size(), 2, "decoys");
                    Summons.of(titan).forEach(decoy -> assertImage(helper, decoy, titan));
                })
                .thenSucceed();
    }

    /** A decoy of a mob with variants is of its owner's, whichever it rolled. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aDecoyIsOfItsOwnersVariant(GameTestHelper helper) {
        CustomMob sentinel = helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), MIDDLE);
        sentinel.setNoAi(true);
        sentinel.setVariant("topaz");
        List<Mob> decoys = cast(helper, sentinel, GeneratedSpells.TEST_SENTINEL_DECOY);
        helper.assertTrue(decoys.size() >= 6, "decoys: " + decoys.size());
        helper.assertTrue(decoys.stream().allMatch(decoy -> ((CustomMob) decoy).variant()
                .map(CustomMobSpec.Variant::id).equals(Optional.of("topaz"))), "every one a topaz");
        helper.succeed();
    }

    /**
     * A player's melee hit, arrow and area spell, a spell that deals no damage, and a hit of the player's own summon
     * each burst the decoy they reach: gone in particles with its mob's death sound, never hurt, leaving nothing. Neither
     * its owner nor the other decoy notices.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void aPlayersMeleeHitBurstsADecoy(GameTestHelper helper) {
        bursts(helper, "qa-decoy-melee", (player, decoy) -> player.attack(decoy));
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void aPlayersArrowBurstsADecoy(GameTestHelper helper) {
        bursts(helper, "qa-decoy-arrow", (player, decoy) -> {
            Arrow arrow = new Arrow(helper.getLevel(), player, new ItemStack(Items.ARROW), null);
            arrow.setPos(decoy.position().add(-3, 1.5, 0));
            arrow.shoot(1, 0, 0, 1.5F, 0);
            helper.getLevel().addFreshEntity(arrow);
        });
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void aPlayersAreaSpellBurstsADecoy(GameTestHelper helper) {
        bursts(helper, "qa-decoy-area", (player, decoy) -> SpellCaster.castProc(player,
                spell(helper, GeneratedSpells.TEST_SCORCH), 1, SpellAim.at(decoy.position()), Realmforge.id("test")));
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void aPlayersSpellWithoutDamageBurstsADecoy(GameTestHelper helper) {
        bursts(helper, "qa-decoy-sap", (player, decoy) -> spell(helper, GeneratedSpells.TEST_SAP).value().effects()
                .forEach(effect -> effect.apply(context(helper, player, GeneratedSpells.TEST_SAP),
                        SpellTarget.of(player, decoy))));
    }

    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 60)
    public static void aPlayersSummonBurstsADecoy(GameTestHelper helper) {
        bursts(helper, "qa-decoy-summon", (player, decoy) -> {
            Mob sentinel = cast(helper, player, GeneratedSpells.TEST_TITAN_SUMMON).getFirst();
            sentinel.setNoAi(true);
            sentinel.doHurtTarget(helper.getLevel(), decoy);
            Summons.removeAll(player);
        });
    }

    /**
     * A fall, a wall, fire, a mob's hit and a mob's spell neither burst nor hurt a decoy; the void and {@code /kill} end
     * it at once.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void nothingElseHurtsADecoy(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Husk caster = husk(helper, MIDDLE);
        List<Mob> decoys = cast(helper, caster, GeneratedSpells.TEST_TITAN_DECOY);
        Mob decoy = decoys.getFirst();
        Husk enemy = husk(helper, PLAYER);
        DamageSources sources = level.damageSources();
        decoy.causeFallDamage(30, 1, sources.fall());
        for (DamageSource source : List.of(sources.fall(), sources.inWall(), sources.onFire(), sources.lava(),
                sources.drown(), sources.generic(), sources.mobAttack(enemy), sources.explosion(null, enemy))) {
            helper.assertFalse(decoy.hurtServer(level, source, 1000), source.getMsgId() + " does nothing");
        }
        SpellCaster.castProc(enemy, spell(helper, GeneratedSpells.TEST_NPC_BOLT), 1, SpellAim.at(decoy),
                Realmforge.id("test"));
        helper.assertFalse(decoy.isRemoved(), "the decoy is still there");
        assertImage(helper, decoy, caster);
        decoy.kill(level);
        helper.assertTrue(decoy.isRemoved(), "/kill ends it");
        // What the void does each tick, far less than its health.
        helper.assertTrue(decoys.getLast().getHealth() > 4, "a tick of the void is no killing blow");
        decoys.getLast().hurtServer(level, sources.fellOutOfWorld(), 4);
        helper.assertTrue(decoys.getLast().isRemoved(), "the void ends it");
        helper.assertTrue(Summons.of(caster).isEmpty(), "neither counts for the caster's cap");
        helper.succeed();
    }

    /**
     * A decoy's spell and its hit deal a quarter of what a mob like it deals, and without a share nothing at all: no
     * damage, and no hit either.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aDecoyDealsItsShare(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Husk caster = husk(helper, MIDDLE);
        Mob decoy = cast(helper, caster, GeneratedSpells.TEST_TITAN_DECOY).getFirst();
        Mob ordinary = helper.spawn(GeneratedMobs.TEST_TITAN_IMAGE.get(), THERE);
        MobLevels.setLevel(ordinary, 1);
        double bolt = bolt(helper, ordinary);
        helper.assertTrue(bolt > 0, "an ordinary image's bolt hurts");
        assertClose(helper, bolt(helper, decoy), bolt * SHARE, "a decoy's bolt");
        double hit = damage(helper, victim -> ordinary.doHurtTarget(level, victim));
        helper.assertTrue(hit > 0, "an ordinary image's hit hurts");
        assertClose(helper, damage(helper, victim -> decoy.doHurtTarget(level, victim)), hit * SHARE, "a decoy's hit");
        Summons.removeAll(caster);
        Mob harmless = cast(helper, caster, GeneratedSpells.TEST_SENTINEL_DECOY).getFirst();
        assertClose(helper, bolt(helper, harmless), 0, "a harmless decoy's bolt");
        assertClose(helper, damage(helper, victim -> {
            harmless.doHurtTarget(level, victim);
            helper.assertValueEqual(victim.hurtTime, 0, "no hit to see");
        }), 0, "a harmless decoy's hit");
        helper.succeed();
    }

    /** What a decoy's spell left ticking goes on at its share once the decoy is gone. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aDecoysEffectsOverTimeDealItsShare(GameTestHelper helper) {
        Husk caster = husk(helper, MIDDLE);
        Mob decoy = cast(helper, caster, GeneratedSpells.TEST_TITAN_DECOY).getFirst();
        Husk burning = husk(helper, HERE);
        Husk bleeding = husk(helper, THERE);
        for (LivingEntity victim : List.of(burning, bleeding)) {
            ResourceKey<Spell> spell = victim == burning ? GeneratedSpells.TEST_IGNITE : GeneratedSpells.TEST_REND;
            spell(helper, spell).value().effects().forEach(effect -> effect.apply(context(helper, decoy, spell),
                    SpellTarget.of(decoy, victim)));
        }
        decoy.discard();
        helper.startSequence()
                // Test Burning: 2 a second for 4 s. Rend: 12 over 6 s, two ticks a second, past armor.
                .thenExecuteAfter(90, () -> {
                    assertClose(helper, burning.getMaxHealth() - burning.getHealth(), 4 * 2 * SHARE, "the burning");
                    double bled = bleeding.getMaxHealth() - bleeding.getHealth();
                    helper.assertTrue(bled > 1.5 && bled <= 12 * SHARE, "the bleeding at its share: " + bled);
                })
                .thenSucceed();
    }

    /** Its owner's death takes a decoy with it. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aDecoyGoesWithItsOwner(GameTestHelper helper) {
        Husk caster = husk(helper, MIDDLE);
        List<Mob> decoys = cast(helper, caster, GeneratedSpells.TEST_TITAN_DECOY);
        caster.hurtServer(helper.getLevel(), helper.getLevel().damageSources().generic(), 1_000_000);
        helper.assertTrue(caster.isDeadOrDying(), "the owner died");
        helper.assertTrue(decoys.size() == 2 && decoys.stream().allMatch(Entity::isRemoved), "its decoys are gone");
        helper.succeed();
    }

    @FunctionalInterface
    private interface Hit {
        void on(ServerPlayer player, Mob decoy);
    }

    private static void bursts(GameTestHelper helper, String name, Hit hit) {
        ServerLevel level = helper.getLevel();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, PLAYER);
        Husk caster = husk(helper, MIDDLE);
        List<Mob> decoys = cast(helper, caster, GeneratedSpells.TEST_TITAN_DECOY);
        helper.assertValueEqual(decoys.size(), 2, "decoys");
        Mob decoy = decoys.getFirst();
        Mob other = decoys.getLast();
        decoys.forEach(each -> each.setNoAi(true));
        decoy.snapTo(helper.absoluteVec(HERE));
        other.snapTo(helper.absoluteVec(THERE));
        QaPlayers.sentPackets(player, ClientboundSoundPacket.class);
        hit.on(player, decoy);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(decoy.isRemoved(), "the decoy burst"))
                // A tick later: the server holds its packets back until the end of the tick.
                .thenExecuteAfter(1, () -> {
                    helper.assertValueEqual(decoy.getHealth(), decoy.getMaxHealth(), "the decoy was never hurt");
                    List<Object> sent = QaPlayers.sentPackets(player, Object.class);
                    helper.assertTrue(sent.stream().anyMatch(packet -> packet instanceof ClientboundSoundPacket sound
                            && sound.getSound().value().location().equals(
                                    Realmforge.id("entity.hewn_sentinel.death"))), "its mob's death sound");
                    helper.assertTrue(sent.stream().anyMatch(ClientboundLevelParticlesPacket.class::isInstance),
                            "a burst of particles");
                    helper.assertTrue(level.getEntities((Entity) null, decoy.getBoundingBox().inflate(3),
                            entity -> entity instanceof ItemEntity || entity instanceof ExperienceOrb).isEmpty(),
                            "it leaves nothing");
                    helper.assertValueEqual(caster.getHealth(), caster.getMaxHealth(), "its owner is unhurt");
                    helper.assertFalse(other.isRemoved(), "the other decoy is still there");
                    CastGameTests.logout(player);
                })
                .thenSucceed();
    }

    /** Whether {@code decoy} shows its owner's name, level, maximum health, armor and share of health. */
    private static void assertImage(GameTestHelper helper, Mob decoy, Mob owner) {
        helper.assertValueEqual(decoy.getName(), owner.getName(), "the owner's name");
        helper.assertValueEqual(MobLevels.level(decoy), MobLevels.level(owner), "the owner's level");
        helper.assertValueEqual(decoy.getMaxHealth(), owner.getMaxHealth(), "the owner's maximum health");
        helper.assertValueEqual(decoy.getArmorValue(), owner.getArmorValue(), "the owner's armor");
        helper.assertValueEqual(decoy.getHealth(), owner.getHealth(), "the owner's health");
    }

    private static void assertClose(GameTestHelper helper, double actual, double expected, String what) {
        helper.assertTrue(Math.abs(actual - expected) < 0.01, what + ": " + actual + ", expected " + expected);
    }

    /** What the bolt of {@code caster} takes from a fresh husk. */
    private static double bolt(GameTestHelper helper, Mob caster) {
        return damage(helper, victim -> SpellCaster.castProc(caster, spell(helper, GeneratedSpells.TEST_NPC_BOLT), 1,
                SpellAim.at(victim), Realmforge.id("test")));
    }

    /** What {@code hit} takes from a fresh husk without armor, which is then removed. */
    private static double damage(GameTestHelper helper, Consumer<LivingEntity> hit) {
        Husk victim = husk(helper, HERE);
        victim.getAttribute(Attributes.ARMOR).setBaseValue(0);
        hit.accept(victim);
        double damage = victim.getMaxHealth() - victim.getHealth();
        victim.discard();
        return damage;
    }

    private static EffectContext context(GameTestHelper helper, LivingEntity caster, ResourceKey<Spell> spell) {
        return EffectContext.of(helper.getLevel(), caster, spell(helper, spell), 1, Optional.empty());
    }

    private static Holder.Reference<Spell> spell(GameTestHelper helper, ResourceKey<Spell> spell) {
        return Spells.get(helper.getLevel().registryAccess(), spell).orElseThrow();
    }

    /** Casts a summoning spell, off its cooldown, and returns what it brought. */
    private static List<Mob> cast(GameTestHelper helper, LivingEntity caster, ResourceKey<Spell> spell) {
        Spells.resetCooldowns(caster);
        var result = SpellCaster.cast(caster, spell(helper, spell), 1, SpellAim.NONE);
        helper.assertTrue(result.success(), "the cast: " + result.failure());
        return Summons.of(caster, spell);
    }

    /** A husk of level 1 that stands still. */
    private static Husk husk(GameTestHelper helper, Vec3 where) {
        Husk husk = helper.spawn(EntityType.HUSK, where);
        husk.setNoAi(true);
        MobLevels.setLevel(husk, 1);
        return husk;
    }
}
