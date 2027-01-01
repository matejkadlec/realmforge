package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.character.CharacterCreation;
import io.github.matejkadlec.realmforge.character.CharacterRegistries;
import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedRaceExpectations;
import io.github.matejkadlec.realmforge.spell.CastFailure;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.EffectContext;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellTarget;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.SummonEffect;
import io.github.matejkadlec.realmforge.spell.Summons;
import io.github.matejkadlec.realmforge.spell.Targets;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.chicken.Chicken;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;

/**
 * The summon effect and whom its summons belong to (RLM-818, architecture 11.3), with the test spell
 * {@code test_titan_summon}: two Hewn Sentinels within 5 blocks of the caster, at most three alive, 10 s each. The
 * caster is a husk without AI, a player or the test titan.
 */
public final class SummonGameTests {
    private static final Vec3 MIDDLE = new Vec3(8.5, 1, 8.5);
    private static final int RADIUS = 5;
    private static final int LIFETIME = 200;

    private SummonGameTests() {
    }

    /**
     * A cast brings two sentinels at once, at the caster's level and full health, each on the floor within the radius,
     * in no block, no creature and no other summon, though pillars stand round the caster, each too near for a sentinel (1.2
     * blocks wide) on the 8 blocks beside it.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aCastBringsItsMobsOntoFreeSpots(GameTestHelper helper) {
        for (int x = 2; x <= 14; x += 4) {
            for (int z = 2; z <= 14; z += 4) {
                // Too high to stand on: 4 above the caster's feet.
                for (int y = 1; y <= 4; y++) {
                    helper.setBlock(x, y, z, Blocks.STONE);
                }
            }
        }
        Husk caster = caster(helper, 7);
        for (int cast = 0; cast < 10; cast++) {
            assertCast(helper, caster);
            List<Mob> summons = Summons.of(caster);
            helper.assertValueEqual(summons.size(), 2, "sentinels a cast brings");
            for (Mob summon : summons) {
                helper.assertTrue(summon.getType() == GeneratedMobs.HEWN_SENTINEL.get(), "a sentinel: " + summon);
                helper.assertValueEqual(MobLevels.level(summon), OptionalInt.of(7), "the caster's level");
                helper.assertValueEqual(summon.getHealth(), summon.getMaxHealth(), "full health");
                helper.assertTrue(summon.position().subtract(caster.position()).horizontalDistance() <= RADIUS,
                        "within the radius: " + helper.relativeVec(summon.position()));
                helper.assertValueEqual(helper.relativeVec(summon.position()).y, 1.0, "on the floor");
                helper.assertTrue(helper.getLevel().noCollision(summon), "in no block");
                helper.assertTrue(helper.getLevel().getEntities(summon, summon.getBoundingBox(),
                        LivingEntity.class::isInstance).isEmpty(), "in no other creature");
                helper.assertTrue(Summons.owner(summon).filter(owner -> owner == caster).isPresent(), "its owner");
            }
            Summons.removeAll(caster);
            helper.assertTrue(summons.stream().allMatch(Entity::isRemoved), "all removed");
        }
        helper.succeed();
    }

    /**
     * Where nothing can stand, nothing appears: a caster on a lone block in the air, its own spot taken by itself, 4
     * blocks above the floor and 4 below the top of the barrier the game puts over a test.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void aSummonWithoutASpotIsLeftOut(GameTestHelper helper) {
        helper.setBlock(4, 4, 4, Blocks.STONE);
        Husk caster = caster(helper, 1);
        caster.snapTo(helper.absoluteVec(new Vec3(4.5, 5, 4.5)));
        assertCast(helper, caster);
        helper.assertTrue(Summons.of(caster).isEmpty(), "the floor is 4 blocks below the caster: no spot");
        helper.succeed();
    }

    /**
     * A summoned zombie leaves the world's chickens alone: a vanilla baby mounts a free one near it, 1 zombie in 400, so
     * 3,000 zombies would show it. It brings no chicken of its own either.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void aSummonedZombieTakesNoChicken(GameTestHelper helper) {
        Husk caster = caster(helper, 1);
        caster.snapTo(helper.absoluteVec(new Vec3(4.5, 1, 4.5)));
        Chicken chicken = helper.spawn(EntityType.CHICKEN, new Vec3(1.5, 1, 1.5));
        chicken.setNoAi(true);
        SummonEffect zombies = new SummonEffect(EntityType.ZOMBIE, SummonEffect.MAX_COUNT, 2, Optional.empty(),
                Optional.empty(), false, 0);
        EffectContext context = EffectContext.of(helper.getLevel(), caster, spell(helper), 1, Optional.empty());
        for (int cast = 0; cast < 375; cast++) {
            zombies.apply(context, SpellTarget.of(caster, caster));
            helper.assertFalse(Summons.of(caster).isEmpty(), "zombies came");
            Summons.of(caster).forEach(zombie -> {
                helper.assertFalse(zombie.isPassenger(), "a zombie on foot");
                zombie.discard();
            });
        }
        helper.assertFalse(chicken.isRemoved(), "the chicken is still there");
        helper.assertFalse(chicken.isChickenJockey(), "and is no jockey's mount");
        helper.assertValueEqual(helper.getEntities(EntityType.CHICKEN).size(), 1, "chickens");
        helper.succeed();
    }

    /** At most three alive: the second cast brings one, then the spell is not ready until one is gone. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aFullCastersSpellIsNotReady(GameTestHelper helper) {
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        assertCast(helper, caster);
        helper.assertValueEqual(Summons.of(caster).size(), 3, "the second cast keeps to max_alive");
        Spells.resetCooldowns(caster);
        helper.assertValueEqual(cast(helper, caster).failure(), Optional.of(CastFailure.ON_COOLDOWN),
                "a full caster's cast");
        SpellCaster.castProc(caster, spell(helper), 1, SpellAim.NONE, Realmforge.id("test"));
        helper.assertValueEqual(Summons.of(caster).size(), 3, "a proc brings no more either");
        Husk other = caster(helper, 1);
        other.snapTo(helper.absoluteVec(new Vec3(4.5, 1, 4.5)));
        assertCast(helper, other);
        helper.assertValueEqual(Summons.of(other).size(), 2, "another caster's summons are counted apart");
        Summons.of(caster).getFirst().discard();
        assertCast(helper, caster);
        helper.assertValueEqual(Summons.of(caster).size(), 3, "one gone, one more fits");
        helper.succeed();
    }

    /** A player's kill of a summon gives no character XP, orbs, coins or loot; one of an ordinary sentinel does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSummonPaysNothing(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-summon-pay", new Vec3(2.5, 1, 2.5));
        createCharacter(helper, player);
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        for (Mob summon : Summons.of(caster)) {
            helper.assertFalse(paid(level, summon, player), "a summon pays nothing");
        }
        helper.assertValueEqual(Characters.data(player).totalXp(), 0L, "no character XP");
        Mob ordinary = helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), new Vec3(12.5, 1, 12.5));
        MobLevels.setLevel(ordinary, 1);
        helper.assertTrue(paid(level, ordinary, player), "an ordinary sentinel leaves coins and experience");
        helper.assertTrue(Characters.data(player).totalXp() > 0, "and gives character XP");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /** Its lifetime over, a summon goes, in the burst of its spell's look; not before. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = LIFETIME + 60)
    public static void aSummonGoesAfterItsLifetime(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-summon-life", new Vec3(2.5, 1, 2.5));
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        List<Mob> summons = Summons.of(caster);
        summons.forEach(summon -> summon.setNoAi(true));
        helper.startSequence()
                .thenExecuteAfter(LIFETIME - 5, () -> {
                    helper.assertValueEqual(Summons.of(caster).size(), 2, "alive until the lifetime is over");
                    QaPlayers.sentPackets(player, ClientboundLevelParticlesPacket.class);
                })
                .thenExecuteAfter(10, () -> {
                    helper.assertTrue(summons.stream().allMatch(Entity::isRemoved), "gone after the lifetime");
                    helper.assertFalse(QaPlayers.sentPackets(player, ClientboundLevelParticlesPacket.class).isEmpty(),
                            "in a burst of particles");
                    CastGameTests.logout(player);
                })
                .thenSucceed();
    }

    /** Its owner's death takes a summon with it at once. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSummonGoesWithItsOwnersDeath(GameTestHelper helper) {
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        List<Mob> summons = Summons.of(caster);
        caster.hurtServer(helper.getLevel(), helper.getLevel().damageSources().generic(), 1_000_000);
        helper.assertTrue(caster.isDeadOrDying(), "the owner died");
        helper.assertTrue(summons.size() == 2 && summons.stream().allMatch(Entity::isRemoved), "its summons are gone");
        helper.succeed();
    }

    /** An owner gone without dying (a logout, another dimension) leaves its summons 5 s. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 160)
    public static void aSummonGoesFiveSecondsAfterItsOwnerLeft(GameTestHelper helper) {
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        List<Mob> summons = Summons.of(caster);
        caster.discard();
        helper.startSequence()
                .thenExecuteAfter(90, () -> helper.assertTrue(summons.stream().noneMatch(Entity::isRemoved),
                        "still there after 4.5 s"))
                .thenExecuteAfter(15, () -> helper.assertTrue(summons.stream().allMatch(Entity::isRemoved),
                        "gone after 5 s"))
                .thenSucceed();
    }

    /** A boss's summons go when it resets and when it dies. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aBossTakesItsSummonsWithIt(GameTestHelper helper) {
        BossMob titan = titan(helper, MIDDLE);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(titan.home().isPresent(), "the titan took its home"))
                .thenExecute(() -> {
                    assertCast(helper, titan);
                    List<Mob> summons = Summons.of(titan);
                    helper.assertValueEqual(summons.size(), 2, "the titan's sentinels");
                    helper.assertValueEqual(MobLevels.level(summons.getFirst()), OptionalInt.of(5), "the titan's level");
                    titan.reset();
                    helper.assertTrue(summons.stream().allMatch(Entity::isRemoved), "gone with its reset");
                    assertCast(helper, titan);
                    List<Mob> more = Summons.of(titan);
                    helper.assertValueEqual(more.size(), 2, "the titan's next sentinels");
                    titan.hurtServer(helper.getLevel(), helper.getLevel().damageSources().genericKill(), 1_000_000);
                    helper.assertTrue(titan.isDeadOrDying(), "the titan died");
                    helper.assertTrue(more.stream().allMatch(Entity::isRemoved), "gone with its death");
                })
                .thenSucceed();
    }

    /** A boss at the edge of its arena (radius 12) summons only inside it. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void aBossSummonsInsideItsArena(GameTestHelper helper) {
        BossMob titan = titan(helper, new Vec3(1.5, 1, 1.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(titan.home().isPresent(), "the titan took its home"))
                .thenExecute(() -> {
                    Vec3 edge = helper.absoluteVec(new Vec3(9.5, 1, 9.5));
                    titan.teleportTo(edge.x, edge.y, edge.z);
                    helper.assertTrue(titan.inArena(titan), "the titan is in its arena");
                    for (int cast = 0; cast < 20; cast++) {
                        assertCast(helper, titan);
                        List<Mob> summons = Summons.of(titan);
                        helper.assertValueEqual(summons.size(), 2, "the titan's sentinels");
                        for (Mob summon : summons) {
                            helper.assertTrue(titan.inArena(summon), "inside the arena: "
                                    + helper.relativeVec(summon.position()));
                        }
                        Summons.removeAll(titan);
                    }
                })
                .thenSucceed();
    }

    /** A summon, its owner and its owner's other summon never target or hurt each other; it hurts its owner's enemy. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSummonNeverFightsItsOwnSide(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        Mob one = Summons.of(caster).getFirst();
        Mob other = Summons.of(caster).getLast();
        for (List<Mob> pair : List.of(List.of(one, caster), List.of(caster, one), List.of(one, other))) {
            Mob attacker = pair.getFirst();
            Mob victim = pair.getLast();
            attacker.setTarget(victim);
            helper.assertTrue(attacker.getTarget() == null, attacker + " does not target " + victim);
            attacker.doHurtTarget(level, victim);
            helper.assertValueEqual(victim.getHealth(), victim.getMaxHealth(), attacker + " does not hurt " + victim);
            helper.assertTrue(Targets.allied(attacker, victim), "their spells take them for allies");
        }
        Husk enemy = caster(helper, 1);
        enemy.snapTo(helper.absoluteVec(new Vec3(12.5, 1, 12.5)));
        helper.assertFalse(Targets.allied(one, enemy), "another husk is no ally");
        one.doHurtTarget(level, enemy);
        helper.assertTrue(enemy.getHealth() < enemy.getMaxHealth(), "it hurts another husk");
        helper.succeed();
    }

    /** A summon fights what its owner fights, whatever it picked itself, and lets go when its owner does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSummonFightsWhatItsOwnerFights(GameTestHelper helper) {
        Husk caster = caster(helper, 1);
        assertCast(helper, caster);
        Mob summon = Summons.of(caster).getFirst();
        summon.setNoAi(true);
        Husk enemy = caster(helper, 1);
        enemy.snapTo(helper.absoluteVec(new Vec3(12.5, 1, 12.5)));
        Husk bystander = caster(helper, 1);
        bystander.snapTo(helper.absoluteVec(new Vec3(4.5, 1, 12.5)));
        caster.setTarget(enemy);
        helper.startSequence()
                .thenExecuteAfter(2, () -> {
                    helper.assertTrue(summon.getTarget() == enemy, "its owner's enemy");
                    summon.setTarget(bystander);
                    helper.assertTrue(summon.getTarget() == enemy, "its own pick gives way to its owner's enemy");
                    caster.setTarget(null);
                })
                .thenExecuteAfter(2, () -> {
                    helper.assertTrue(summon.getTarget() == null, "its owner's fight is over");
                    summon.setTarget(bystander);
                    helper.assertTrue(summon.getTarget() == bystander, "then it may pick its own enemy");
                })
                .thenSucceed();
    }

    /** A player's summons have their level, side with every player and fight what the player hits. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aPlayersSummonsAreTheirs(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-summon-own", MIDDLE);
        ServerPlayer friend = QaPlayers.loginOnPlatform(helper, "qa-summon-pal", new Vec3(2.5, 1, 2.5));
        player.setData(StatsAttachments.LEVEL, new EntityLevel(9));
        assertCast(helper, player);
        Mob summon = Summons.of(player).getFirst();
        summon.setNoAi(true);
        helper.assertValueEqual(MobLevels.level(summon), OptionalInt.of(9), "the player's level");
        for (ServerPlayer ally : List.of(player, friend)) {
            summon.setTarget(ally);
            helper.assertTrue(summon.getTarget() == null, "it targets no player");
            helper.assertTrue(Targets.allied(ally, summon), "it is every player's ally");
        }
        Husk enemy = caster(helper, 1);
        enemy.snapTo(helper.absoluteVec(new Vec3(12.5, 1, 12.5)));
        enemy.hurtServer(helper.getLevel(), helper.getLevel().damageSources().playerAttack(player), 1);
        helper.startSequence()
                .thenExecuteAfter(2, () -> {
                    helper.assertTrue(summon.getTarget() == enemy, "it fights what the player hit");
                    CastGameTests.logout(player);
                    CastGameTests.logout(friend);
                })
                .thenSucceed();
    }

    /** A saved summon keeps its owner and its time; loaded without its owner, it is gone, and with it, it stays. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void aSavedSummonWithoutItsOwnerGoesOnLoad(GameTestHelper helper) {
        Husk gone = caster(helper, 1);
        assertCast(helper, gone);
        Mob orphan = reload(helper, Summons.of(gone).getFirst());
        Summons.removeAll(gone);
        gone.discard();
        Husk there = caster(helper, 1);
        there.snapTo(helper.absoluteVec(new Vec3(4.5, 1, 4.5)));
        assertCast(helper, there);
        Mob kept = reload(helper, Summons.of(there).getFirst());
        helper.assertTrue(helper.getLevel().addFreshEntity(orphan), "the orphan loads");
        helper.assertTrue(helper.getLevel().addFreshEntity(kept), "the other loads");
        helper.startSequence()
                .thenExecuteAfter(2, () -> {
                    helper.assertTrue(orphan.isRemoved(), "no owner: gone on load");
                    helper.assertFalse(kept.isRemoved(), "its owner is there: it stays");
                    helper.assertTrue(Summons.of(there).contains(kept), "and belongs to it");
                })
                .thenSucceed();
    }

    /** Saves {@code mob}, removes it and reads it back, not yet in the level. */
    private static Mob reload(GameTestHelper helper, Mob mob) {
        ServerLevel level = helper.getLevel();
        try (ProblemReporter.ScopedCollector problems = new ProblemReporter.ScopedCollector(LogUtils.getLogger())) {
            TagValueOutput output = TagValueOutput.createWithContext(problems, level.registryAccess());
            mob.saveWithoutId(output);
            CompoundTag saved = output.buildResult();
            mob.discard();
            Mob loaded = GeneratedMobs.HEWN_SENTINEL.get().create(level,
                    EntitySpawnReason.LOAD);
            loaded.load(TagValueInput.create(problems, level.registryAccess(), saved));
            return loaded;
        }
    }

    /** Kills {@code mob} as {@code player} and returns whether it left items or orbs, which are removed. */
    private static boolean paid(ServerLevel level, Mob mob, ServerPlayer player) {
        mob.hurtServer(level, level.damageSources().playerAttack(player), 1_000_000);
        // Vanilla gives the experience and the drops as the mob dies.
        List<Entity> left = level.getEntities(mob, mob.getBoundingBox().inflate(3),
                entity -> entity instanceof ItemEntity || entity instanceof ExperienceOrb);
        left.forEach(Entity::discard);
        boolean died = mob.isDeadOrDying();
        mob.discard();
        if (!died) {
            throw new IllegalStateException(mob + " did not die");
        }
        return left.stream().anyMatch(ItemEntity.class::isInstance)
                || left.stream().anyMatch(ExperienceOrb.class::isInstance);
    }

    private static void createCharacter(GameTestHelper helper, ServerPlayer player) {
        var race = GeneratedRaceExpectations.RACES.getFirst();
        CharacterCreation.create(player,
                ResourceKey.create(CharacterRegistries.RACE, Identifier.parse(race.id())),
                ResourceKey.create(CharacterRegistries.CLASS,
                        Identifier.parse(race.classes().getFirst())));
        helper.assertTrue(Characters.exists(player), "the player has a character");
    }

    private static Holder.Reference<Spell> spell(GameTestHelper helper) {
        return Spells.get(helper.getLevel().registryAccess(), GeneratedSpells.TEST_TITAN_SUMMON).orElseThrow();
    }

    /** Casts the test spell without a spellbook, as a mob does. */
    private static CastResult cast(GameTestHelper helper, LivingEntity caster) {
        return SpellCaster.cast(caster, spell(helper), 1, SpellAim.NONE);
    }

    /** Casts it, off the global cooldown. */
    private static void assertCast(GameTestHelper helper, LivingEntity caster) {
        Spells.resetCooldowns(caster);
        CastResult result = cast(helper, caster);
        helper.assertTrue(result.success(), "the cast: " + result.failure());
    }

    /** A husk in the middle that stands still. */
    private static Husk caster(GameTestHelper helper, int level) {
        Husk husk = helper.spawn(EntityType.HUSK, MIDDLE);
        husk.setNoAi(true);
        MobLevels.setLevel(husk, level);
        return husk;
    }

    /** The test titan, which picks no target by itself and cannot walk. */
    private static BossMob titan(GameTestHelper helper, Vec3 where) {
        BossMob titan = (BossMob) helper.spawn(GeneratedMobs.TEST_TITAN.get(), where);
        titan.targetSelector.removeAllGoals(goal -> true);
        titan.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
        return titan;
    }
}
