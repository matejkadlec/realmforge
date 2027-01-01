package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.combat.MagicShields;
import io.github.matejkadlec.realmforge.effect.AttackPace;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.Summons;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestSequence;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.illager.Pillager;
import net.minecraft.world.entity.monster.illager.Vindicator;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-827 (architecture 14.3): Illusioner, the Ominous Chief ({@code content/bosses/illusioner.yaml}), Overworld's final
 * boss. His phases, each of his five spells in the fight, his mirror images, the illagers he rallies, his drop, and a
 * whole fight in a room as big as the top of his tower, without Blindness or Darkness. His target goals are gone, so a
 * player of another test never draws him into a fight; the tests give him his target.
 */
public final class IllusionerGameTests {
    private static final Vec3 MIDDLE = new Vec3(8.5, 1, 8.5);
    private static final String NAME = "Illusioner, the Ominous Chief";
    private static final double HUSK_HEALTH = 1000;
    private static final int TICKS = 20;
    /** A blink always takes him farther than this in a tick (its spot is at least a block away), and a step never. */
    private static final double JUMP = 0.9;
    private static final String ARMOR_III = "[enchantments={\"minecraft:protection\":3}]";
    /**
     * The playtest's setup line for a Warrior (gear.md's expected gear for the Illusioner): every stat back to its
     * default, a new Human Warrior of level 8, his 7 points spent as the tree allows (Slam 5 and Victory Rush 1 open the
     * row of Charge and Rend), full diamond armor with Protection III and a diamond sword with Sharpness III. Like the
     * lines against Astone it leaves the character without a specialization. The handoff gives it to Matěj as
     * {@code execute as @p at @p run} and this line.
     */
    private static final String WARRIOR_SETUP = "qa run qa stats reset; qa character reset; "
            + "qa character create realmforge:human realmforge:warrior; qa level 8; "
            + "qa spell learn realmforge:slam 5; qa spell learn realmforge:victory_rush 1; "
            + "qa spell learn realmforge:charge 1; qa spell learn realmforge:rend 1; "
            + "give @s minecraft:diamond_helmet" + ARMOR_III + "; give @s minecraft:diamond_chestplate" + ARMOR_III
            + "; give @s minecraft:diamond_leggings" + ARMOR_III + "; give @s minecraft:diamond_boots" + ARMOR_III
            + "; give @s minecraft:diamond_sword[enchantments={\"minecraft:sharpness\":3}]";
    /** The same for a Mage: Frostbolt 5 and Cone of Cold 1, then Frost Nova and Ice Barrier; the Arcane Silk set. */
    private static final String MAGE_SETUP = "qa run qa stats reset; qa character reset; "
            + "qa character create realmforge:human realmforge:mage; qa level 8; "
            + "qa spell learn realmforge:frostbolt 5; qa spell learn realmforge:cone_of_cold 1; "
            + "qa spell learn realmforge:frost_nova 1; qa spell learn realmforge:ice_barrier 1; "
            + "give @s realmforge:arcane_silk_cap" + ARMOR_III + "; give @s realmforge:arcane_silk_robes" + ARMOR_III
            + "; give @s realmforge:arcane_silk_pants" + ARMOR_III + "; give @s realmforge:arcane_silk_sandals"
            + ARMOR_III + "; give @s realmforge:diamond_wand";

    private IllusionerGameTests() {
    }

    /**
     * Level 8 and 400 health. Below 70 % health he enters Mirror Images, and below 30 % The Last Trick: each time two
     * images appear, he stands elsewhere, and for 1.5 s he changes phase unhurt.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void illusionerGoesThroughEveryPhase(GameTestHelper helper) {
        BossMob boss = illusioner(helper, MIDDLE);
        Vec3[] before = new Vec3[1];
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    boss.setNoAi(true);
                    boss.setTarget(husk(helper, new Vec3(8.5, 1, 1.5)));
                    helper.assertValueEqual(MobLevels.level(boss), OptionalInt.of(8), "his fixed level");
                    helper.assertTrue(Math.abs(boss.getMaxHealth() - 400) < 2, "health " + boss.getMaxHealth());
                    helper.assertValueEqual(boss.bossBar().color(), BossEvent.BossBarColor.PURPLE, "the bar");
                    assertPhase(helper, boss, 0, "The Ominous Chief");
                    before[0] = boss.position();
                    boss.setHealth(boss.getMaxHealth() * 0.65F);
                })
                .thenExecuteAfter(2, () -> {
                    assertPhase(helper, boss, 1, "Mirror Images");
                    assertEntered(helper, boss, before[0], 2);
                })
                .thenExecuteAfter(31, () -> {
                    helper.assertFalse(boss.changingPhase(), "the phase change lasts 1.5 s");
                    before[0] = boss.position();
                    boss.setHealth(boss.getMaxHealth() * 0.25F);
                })
                .thenExecuteAfter(2, () -> {
                    assertPhase(helper, boss, 2, "The Last Trick");
                    assertEntered(helper, boss, before[0], 4);
                })
                .thenSucceed();
    }

    private static void assertEntered(GameTestHelper helper, BossMob boss, Vec3 before, int images) {
        helper.assertTrue(boss.changingPhase(), "he changes phase");
        helper.assertValueEqual(Summons.of(boss).size(), images, "his images");
        helper.assertTrue(boss.position().distanceTo(before) > JUMP, "he vanished from where he stood");
        helper.assertTrue(boss.inArena(boss), "and stands in his arena");
    }

    /** His bolt flies past a vindicator between him and his target, whom it hurts for about 14. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void hisBoltPassesAVindicator(GameTestHelper helper) {
        BossMob boss = illusioner(helper, new Vec3(8.5, 1, 1.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 9.5));
        Vindicator vindicator = vindicator(helper, new Vec3(8.5, 1, 5.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    boss.setNoAi(true);
                    helper.assertTrue(SpellCaster.cast(boss, GeneratedSpells.ILLUSIONER_BOLT, husk).success(),
                            "he casts his bolt");
                })
                .thenWaitUntil(() -> helper.assertTrue(husk.getHealth() < husk.getMaxHealth(), "the bolt hit"))
                .thenExecute(() -> {
                    float hit = husk.getMaxHealth() - husk.getHealth();
                    helper.assertTrue(hit > 13 && hit < 15, "about 14 damage at level 8: " + hit);
                    helper.assertValueEqual(vindicator.getHealth(), vindicator.getMaxHealth(), "the vindicator");
                })
                .thenSucceed();
    }

    /** In his first phase he vanishes every 10 s at most, and always to a spot in his arena. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 900)
    public static void heSeldomVanishesInHisFirstPhase(GameTestHelper helper) {
        List<Long> blinks = new ArrayList<>();
        fightFor(helper, 0, 700, blinks).thenExecute(() -> {
            helper.assertTrue(blinks.size() >= 3, "blinks: " + blinks);
            for (int n = 1; n < blinks.size(); n++) {
                helper.assertTrue(blinks.get(n) - blinks.get(n - 1) >= 10 * TICKS, "10 s apart: " + blinks);
            }
        }).thenSucceed();
    }

    /** In his last phase he vanishes about every 6 s: a cast in progress may hold it up. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 900)
    public static void heOftenVanishesInHisLastPhase(GameTestHelper helper) {
        List<Long> blinks = new ArrayList<>();
        // The first is the phase's own, which starts no cooldown.
        fightFor(helper, 2, 600, blinks).thenExecute(() -> {
            helper.assertTrue(blinks.size() >= 4, "blinks: " + blinks);
            for (int n = 2; n < blinks.size(); n++) {
                long gap = blinks.get(n) - blinks.get(n - 1);
                helper.assertTrue(gap >= 6 * TICKS && gap <= 9 * TICKS, "about 6 s apart: " + blinks);
            }
        }).thenSucceed();
    }

    /** He fights a husk in phase {@code phase} for {@code ticks}; {@code blinks} gets the time of each of his jumps. */
    private static GameTestSequence fightFor(GameTestHelper helper, int phase,
            int ticks, List<Long> blinks) {
        BossMob boss = illusioner(helper, MIDDLE);
        Husk husk = husk(helper, new Vec3(8.5, 1, 4.5));
        Vec3[] last = {null};
        return helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    last[0] = boss.position();
                    boss.setTarget(husk);
                    if (phase > 0) {
                        boss.enterPhase(phase);
                    }
                })
                .thenExecuteFor(ticks, () -> {
                    if (boss.position().distanceTo(last[0]) > JUMP) {
                        blinks.add(helper.getTick());
                    }
                    last[0] = boss.position();
                    helper.assertTrue(boss.inArena(boss), "he stays in his arena");
                    helper.assertValueEqual(boss.phaseIndex(), phase, "his phase");
                });
    }

    /**
     * His images come two at a time and are never more than four; they bear his name and level, and one is gone at a
     * player's hit. All are gone when he resets, and when he dies.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void hisImagesBurstAndGoWithHim(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BossMob boss = illusioner(helper, MIDDLE);
        ServerPlayer player = player(helper, "qa-illusioner-images", new Vec3(2.5, 1, 2.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    boss.setNoAi(true);
                    for (int expected : List.of(2, 4, 4)) {
                        images(helper, boss);
                        helper.assertValueEqual(Summons.of(boss).size(), expected, "images");
                    }
                    for (Mob image : Summons.of(boss)) {
                        helper.assertTrue(image.getType() == GeneratedMobs.ILLUSIONER_IMAGE.get(), "his image");
                        helper.assertValueEqual(image.getName().getString(), boss.getName().getString(), "its name");
                        helper.assertValueEqual(MobLevels.level(image), OptionalInt.of(8), "its level");
                        helper.assertTrue(boss.inArena(image), "it stands in his arena");
                    }
                    Mob image = Summons.of(boss).getFirst();
                    player.attack(image);
                    helper.assertTrue(image.isRemoved(), "the hit burst it");
                    helper.assertValueEqual(Summons.of(boss).size(), 3, "images left");
                    boss.reset();
                    helper.assertTrue(Summons.of(boss).isEmpty(), "none after a reset");
                    images(helper, boss);
                    boss.kill(level);
                    helper.assertTrue(Summons.of(boss).isEmpty(), "none after his death");
                    logout(player);
                })
                .thenSucceed();
    }

    /** An image never appears behind a wall, though his arena reaches past it: there it would fool nobody. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void hisImagesStandOnHisSideOfAWall(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(10, 1, 0, 10, 5, 16)) {
            helper.setBlock(pos, Blocks.STONE);
        }
        BossMob boss = illusioner(helper, MIDDLE);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    for (int cast = 0; cast < 20; cast++) {
                        images(helper, boss);
                        helper.assertValueEqual(Summons.of(boss).size(), 2, "images");
                        for (Mob image : Summons.of(boss)) {
                            Vec3 spot = helper.relativeVec(image.position());
                            helper.assertTrue(spot.x < 10, "on his side of the wall: " + spot);
                        }
                        Summons.removeAll(boss);
                    }
                })
                .thenSucceed();
    }

    private static void images(GameTestHelper helper, BossMob boss) {
        proc(helper, boss, GeneratedSpells.ILLUSIONER_MIRROR_IMAGES);
    }

    /** With a vindicator near him he rallies it, himself and his images, and never a player. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void heRalliesIllagersAndHisImages(GameTestHelper helper) {
        BossMob boss = illusioner(helper, MIDDLE);
        Husk husk = husk(helper, new Vec3(8.5, 1, 3.5));
        Vindicator vindicator = vindicator(helper, new Vec3(8.5, 1, 9.5));
        ServerPlayer player = player(helper, "qa-illusioner-rally", new Vec3(7.5, 1, 9.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    images(helper, boss);
                    boss.setTarget(husk);
                })
                .thenWaitUntil(() -> helper.assertTrue(rallied(vindicator), "the vindicator is Rallied"))
                .thenExecute(() -> {
                    helper.assertValueEqual(vindicator.getEffect(GeneratedEffects.RALLIED).getAmplifier(), 0, "level I");
                    helper.assertTrue(rallied(boss), "so is he");
                    helper.assertValueEqual(Summons.of(boss).size(), 2, "images");
                    helper.assertTrue(Summons.of(boss).stream().allMatch(IllusionerGameTests::rallied),
                            "and both his images");
                    helper.assertFalse(rallied(player) || rallied(husk), "no player and no enemy");
                    logout(player);
                })
                .thenSucceed();
    }

    /** Alone with his images he never calls; once an illager stands near, he does. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 700)
    public static void heCallsNobodyWhileAlone(GameTestHelper helper) {
        BossMob boss = illusioner(helper, MIDDLE);
        Husk husk = husk(helper, new Vec3(8.5, 1, 4.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    boss.setTarget(husk);
                    boss.enterPhase(1);
                })
                .thenExecuteFor(300, () -> {
                    helper.assertFalse(Summons.of(boss).isEmpty(), "his images are there");
                    helper.assertFalse(rallied(boss), "no Rallying Call for himself and his images");
                })
                .thenExecute(() -> vindicator(helper, MIDDLE))
                .thenWaitUntil(() -> helper.assertTrue(rallied(boss), "he calls for the vindicator"))
                .thenSucceed();
    }

    /**
     * Rallied makes a mob attack faster, not harder: a vindicator hits and a pillager shoots more often than one beside it
     * without the effect. Level I takes a tenth of the speed off a wait of 20 ticks; the fight here uses level IV, whose
     * difference chance cannot hide.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 500)
    public static void ralliedIllagersAttackFaster(GameTestHelper helper) {
        Vindicator calm = vindicator(helper, new Vec3(2.5, 1, 2.5));
        Vindicator quick = vindicator(helper, new Vec3(14.5, 1, 2.5));
        Husk calmHusk = husk(helper, new Vec3(2.5, 1, 3.7));
        Husk quickHusk = husk(helper, new Vec3(14.5, 1, 3.7));
        Pillager calmArcher = pillager(helper, new Vec3(2.5, 1, 9.5));
        Pillager quickArcher = pillager(helper, new Vec3(14.5, 1, 9.5));
        Husk calmMark = husk(helper, new Vec3(2.5, 1, 15.5));
        Husk quickMark = husk(helper, new Vec3(14.5, 1, 15.5));
        quick.addEffect(new MobEffectInstance(GeneratedEffects.RALLIED, 1000, 0));
        helper.assertValueEqual(AttackPace.ticks(quick, 20), 18, "a wait of 20 ticks at level I");
        helper.assertValueEqual(AttackPace.ticks(calm, 20), 20, "a wait without an effect");
        quickArcher.addEffect(new MobEffectInstance(GeneratedEffects.RALLIED, 1000, 0));
        helper.assertValueEqual(CrossbowItem.getChargeDuration(quickArcher.getMainHandItem(), quickArcher), 23,
                "the crossbow's own draw at level I, which loads it");
        helper.assertValueEqual(CrossbowItem.getChargeDuration(calmArcher.getMainHandItem(), calmArcher), 25,
                "a draw without an effect");
        quick.addEffect(new MobEffectInstance(GeneratedEffects.RALLIED, 1000, 3));
        quickArcher.addEffect(new MobEffectInstance(GeneratedEffects.RALLIED, 1000, 3));
        List<Mob> mobs = List.of(calm, quick, calmArcher, quickArcher);
        List<Husk> marks = List.of(calmHusk, quickHusk, calmMark, quickMark);
        for (int n = 0; n < mobs.size(); n++) {
            mobs.get(n).setNoAi(false);
            mobs.get(n).setTarget(marks.get(n));
        }
        int[] hits = new int[4];
        float[] health = new float[4];
        boolean[] loaded = new boolean[4];
        helper.startSequence()
                .thenExecuteFor(400, () -> {
                    for (int n = 0; n < 2; n++) {
                        float now = marks.get(n).getHealth();
                        hits[n] += now < health[n] ? 1 : 0;
                        health[n] = now;
                    }
                    for (int n = 2; n < 4; n++) {
                        // A shot empties a loaded crossbow: a draw that loads nothing is none.
                        boolean now = CrossbowItem.isCharged(mobs.get(n).getMainHandItem());
                        hits[n] += !now && loaded[n] ? 1 : 0;
                        loaded[n] = now;
                    }
                })
                .thenExecute(() -> {
                    String counted = "hits " + hits[0] + " and " + hits[1] + ", shots " + hits[2] + " and " + hits[3];
                    helper.assertTrue(hits[0] >= 6 && hits[1] >= hits[0] * 1.4, "vindicators: " + counted);
                    helper.assertTrue(hits[2] >= 4 && hits[3] >= hits[2] + 2, "pillagers: " + counted);
                    helper.assertTrue(quickMark.getHealth() < quickMark.getMaxHealth(), "the arrows arrive");
                })
                .thenSucceed();
    }

    /**
     * Hush (Matěj, 2027-01-01): every player within 10 blocks, whoever his target is, a caster Silenced and a melee
     * class Disarmed for 3 s, never both. A player farther away, a player without a class and a mob get nothing.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void hushSilencesCastersAndDisarmsTheOthers(GameTestHelper helper) {
        BossMob boss = illusioner(helper, new Vec3(8.5, 1, 1.5));
        ServerPlayer mage = player(helper, "qa-hush-mage", new Vec3(5.5, 1, 6.5), "mage");
        ServerPlayer warrior = player(helper, "qa-hush-warrior", new Vec3(11.5, 1, 6.5), "warrior");
        ServerPlayer far = player(helper, "qa-hush-far", new Vec3(8.5, 1, 14.5), "mage");
        ServerPlayer classless = player(helper, "qa-hush-none", new Vec3(8.5, 1, 7.5));
        Husk husk = husk(helper, new Vec3(8.5, 1, 4.5));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    boss.setNoAi(true);
                    helper.assertTrue(SpellCaster.cast(boss, GeneratedSpells.ILLUSIONER_SILENCE, SpellAim.NONE)
                            .success(), "he casts Hush");
                })
                .thenExecuteAfter(15, () -> helper.assertFalse(hushed(mage) || hushed(warrior), "a tell of 1 s first"))
                .thenWaitUntil(() -> helper.assertTrue(hushed(mage) && hushed(warrior), "both are hushed"))
                .thenExecute(() -> {
                    assertHushed(helper, mage, GeneratedEffects.SILENCED, GeneratedEffects.DISARMED);
                    assertHushed(helper, warrior, GeneratedEffects.DISARMED, GeneratedEffects.SILENCED);
                })
                .thenExecuteAfter(5, () -> {
                    helper.assertFalse(hushed(far), "13 blocks away");
                    helper.assertFalse(hushed(classless), "without a class");
                    helper.assertFalse(hushed(husk), "a mob");
                    List.of(mage, warrior, far, classless).forEach(IllusionerGameTests::logout);
                })
                .thenSucceed();
    }

    private static boolean hushed(LivingEntity entity) {
        return entity.hasEffect(GeneratedEffects.SILENCED) || entity.hasEffect(GeneratedEffects.DISARMED);
    }

    private static void assertHushed(GameTestHelper helper, ServerPlayer player, Holder<MobEffect> has,
            Holder<MobEffect> lacks) {
        String name = player.getScoreboardName();
        helper.assertTrue(player.hasEffect(has), name + " has " + has.getRegisteredName());
        int left = player.getEffect(has).getDuration();
        helper.assertTrue(left > 50 && left <= 60, name + " for 3 s: " + left);
        helper.assertFalse(player.hasEffect(lacks), name + " without " + lacks.getRegisteredName());
    }

    /** His bolt drains 50 % more of a magic shield than it deals (Matěj, 2027-01-01): about 21 of 100 points. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void hisBoltDrainsMoreOfAMagicShield(GameTestHelper helper) {
        BossMob boss = illusioner(helper, new Vec3(8.5, 1, 1.5));
        ServerPlayer player = player(helper, "qa-illusioner-shield", new Vec3(8.5, 1, 9.5));
        CombatGameTests.setBase(player, GeneratedStats.MAGIC_SHIELD, 100);
        helper.startSequence()
                .thenExecuteFor(5, player::doTick)
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> {
                    helper.assertValueEqual(MagicShields.points(player), 100F, "a full shield");
                    boss.setNoAi(true);
                    helper.assertTrue(SpellCaster.cast(boss, GeneratedSpells.ILLUSIONER_BOLT, player).success(),
                            "he casts his bolt");
                })
                .thenWaitUntil(() -> helper.assertTrue(MagicShields.points(player) < 100, "the bolt hit"))
                .thenExecute(() -> {
                    float drained = 100 - MagicShields.points(player);
                    helper.assertTrue(drained > 20 && drained < 22, "drained " + drained);
                    helper.assertValueEqual(player.getHealth(), player.getMaxHealth(), "health behind the shield");
                    logout(player);
                })
                .thenSucceed();
    }

    /** He drops the Stone Signet Shard on every kill. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 100)
    public static void heDropsTheShardOnEveryKill(GameTestHelper helper) {
        for (int kill = 0; kill < 3; kill++) {
            BossMob boss = illusioner(helper, MIDDLE);
            boss.kill(helper.getLevel());
            helper.assertItemEntityCountIs(GeneratedItems.STONE_SIGNET_SHARD.get(), BlockPos.containing(MIDDLE), 6, 1);
            helper.killAllEntitiesOfClass(ItemEntity.class);
        }
        helper.succeed();
    }

    /**
     * A whole fight in a closed room of 9 x 9 x 6 blocks, the top of his tower, where he stands 3 blocks off its middle:
     * a player hits him until he dies. He and his images never leave the room, he goes through his phases in order and
     * never resets, he silences the player, a Mage, in the last one, and the player is never blind nor in Darkness.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 1500)
    public static void aWholeFightInHisTowerRoom(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(3, 1, 3, 13, 7, 13)) {
            if (pos.getX() == 3 || pos.getX() == 13 || pos.getZ() == 3 || pos.getZ() == 13 || pos.getY() == 7) {
                helper.setBlock(pos, Blocks.STONE);
            }
        }
        ServerLevel level = helper.getLevel();
        AABB room = AABB.encapsulatingFullBlocks(helper.absolutePos(new BlockPos(4, 1, 4)),
                helper.absolutePos(new BlockPos(12, 6, 12)));
        BossMob boss = illusioner(helper, new Vec3(8.5, 1, 5.5));
        ServerPlayer player = player(helper, "qa-illusioner-fight", new Vec3(8.5, 1, 11.5), "mage");
        CombatGameTests.setBase(player, Attributes.MAX_HEALTH, 1000);
        player.setHealth(1000);
        int[] phase = {0};
        boolean[] seen = new boolean[3];
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(boss.home().isPresent(), "he took his home"))
                .thenExecute(() -> boss.setTarget(player))
                .thenExecuteFor(1300, () -> {
                    helper.assertFalse(player.hasEffect(MobEffects.BLINDNESS) || player.hasEffect(MobEffects.DARKNESS),
                            "no Blindness and no Darkness");
                    seen[0] |= player.hasEffect(GeneratedEffects.SILENCED);
                    seen[1] |= player.getHealth() < player.getMaxHealth();
                    if (boss.isDeadOrDying()) {
                        return;
                    }
                    List<LivingEntity> all = new ArrayList<>(Summons.of(boss));
                    seen[2] |= !all.isEmpty();
                    all.add(boss);
                    for (LivingEntity each : all) {
                        helper.assertTrue(room.contains(each.position()), each.getType().toShortString()
                                + " stays in the room: " + helper.relativeVec(each.position()));
                    }
                    helper.assertTrue(boss.phaseIndex() >= phase[0], "no reset, no phase back");
                    helper.assertTrue(boss.getTarget() == player, "he keeps his target");
                    phase[0] = boss.phaseIndex();
                    // 400 health in 1,000 ticks: each phase lasts long enough for all its spells.
                    if (helper.getTick() % 10 == 0) {
                        boss.hurtServer(level, level.damageSources().playerAttack(player), 4);
                    }
                })
                .thenExecute(() -> {
                    helper.assertTrue(boss.isDeadOrDying(), "he died: " + boss.getHealth());
                    helper.assertValueEqual(phase[0], 2, "in his last phase");
                    helper.assertTrue(seen[0], "he silenced the player");
                    helper.assertTrue(seen[1], "he hurt the player");
                    helper.assertTrue(seen[2], "he had images");
                    helper.assertTrue(Summons.of(boss).isEmpty(), "his images went with him");
                    logout(player);
                })
                .thenSucceed();
    }

    /** The playtest's commands work on him: {@code /summon}, {@code /qa boss phase} and {@code /qa boss reset}. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17)
    public static void thePlaytestCommandsReachHisPhases(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        CommandSourceStack source = level.getServer().createCommandSourceStack().withLevel(level)
                .withPosition(helper.absoluteVec(MIDDLE)).withPermission(PermissionSet.ALL_PERMISSIONS);
        run(level, source, "summon realmforge:illusioner ~ ~ ~");
        Vec3 spot = helper.absoluteVec(MIDDLE);
        List<BossMob> summoned = level.getEntitiesOfClass(BossMob.class, new AABB(spot, spot).inflate(1),
                found -> found.getType() == GeneratedMobs.ILLUSIONER.get());
        helper.assertValueEqual(summoned.size(), 1, "Illusioners summoned");
        BossMob boss = summoned.getFirst();
        boss.targetSelector.removeAllGoals(goal -> true);
        run(level, source, "qa boss phase images");
        assertPhase(helper, boss, 1, "Mirror Images");
        helper.assertValueEqual(Summons.of(boss).size(), 2, "images");
        run(level, source, "qa boss phase last_trick");
        assertPhase(helper, boss, 2, "The Last Trick");
        run(level, source, "qa boss reset");
        assertPhase(helper, boss, 0, "The Ominous Chief");
        helper.assertTrue(Summons.of(boss).isEmpty(), "the reset took his images");
        helper.succeed();
    }

    /** {@link #WARRIOR_SETUP} and {@link #MAGE_SETUP} reach their states: level 8, 8 ranks, the gear. */
    @QaGameTest
    public static void thePlaytestSetupLinesReachTheirStates(GameTestHelper helper) {
        assertSetup(helper, "qa-illusioner-arms", WARRIOR_SETUP, "warrior",
                Map.of(GeneratedSpells.SLAM, 5, GeneratedSpells.VICTORY_RUSH, 1, GeneratedSpells.CHARGE, 1,
                        GeneratedSpells.REND, 1),
                List.of(Items.DIAMOND_HELMET, Items.DIAMOND_CHESTPLATE, Items.DIAMOND_LEGGINGS, Items.DIAMOND_BOOTS,
                        Items.DIAMOND_SWORD));
        assertSetup(helper, "qa-illusioner-frost", MAGE_SETUP, "mage",
                Map.of(GeneratedSpells.FROSTBOLT, 5, GeneratedSpells.CONE_OF_COLD, 1, GeneratedSpells.FROST_NOVA, 1,
                        GeneratedSpells.ICE_BARRIER, 1),
                List.of(GeneratedItems.ARCANE_SILK_CAP.get(), GeneratedItems.ARCANE_SILK_ROBES.get(),
                        GeneratedItems.ARCANE_SILK_PANTS.get(), GeneratedItems.ARCANE_SILK_SANDALS.get(),
                        GeneratedItems.DIAMOND_WAND.get()));
        helper.succeed();
    }

    private static void assertSetup(GameTestHelper helper, String name, String line, String playerClass,
            Map<ResourceKey<Spell>, Integer> ranks, List<Item> gear) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name);
        player.connection.markClientLoaded();
        run(helper.getLevel(), player.createCommandSourceStack().withPermission(PermissionSet.ALL_PERMISSIONS), line);
        helper.assertValueEqual(Characters.mainClass(player).map(entry -> entry.key().identifier().getPath()),
                Optional.of(playerClass), "the class");
        helper.assertValueEqual(Characters.level(player), 8, "the level");
        ranks.forEach((spell, rank) -> helper.assertValueEqual(
                player.getData(SpellAttachments.SPELLBOOK).level(spell), Optional.of(rank),
                spell.identifier() + "'s rank"));
        for (Item item : gear) {
            helper.assertTrue(player.getInventory().contains(stack -> stack.is(item)), "holds " + item);
        }
        logout(player);
    }

    private static void run(ServerLevel level, CommandSourceStack source, String command) {
        level.getServer().getCommands().performPrefixedCommand(source, command);
    }

    private static void proc(GameTestHelper helper, BossMob boss, ResourceKey<Spell> key) {
        SpellCaster.castProc(boss, Spells.get(helper.getLevel().registryAccess(), key).orElseThrow(), 1, SpellAim.NONE,
                Realmforge.id("test"));
    }

    private static boolean rallied(LivingEntity entity) {
        return entity.hasEffect(GeneratedEffects.RALLIED);
    }

    private static BossMob illusioner(GameTestHelper helper, Vec3 where) {
        BossMob boss = (BossMob) helper.spawn(GeneratedMobs.ILLUSIONER.get(), where);
        boss.targetSelector.removeAllGoals(goal -> true);
        return boss;
    }

    /** A husk that stands still and outlives his bolts, at level 1. */
    private static Husk husk(GameTestHelper helper, Vec3 where) {
        Husk husk = helper.spawn(EntityType.HUSK, where);
        husk.setNoAi(true);
        MobLevels.setLevel(husk, EntityLevel.MIN);
        CombatGameTests.setBase(husk, Attributes.MAX_HEALTH, HUSK_HEALTH);
        husk.setHealth((float) HUSK_HEALTH);
        return husk;
    }

    /** A vindicator that stands still until a test lets it think, and attacks only whom the test names. */
    private static Vindicator vindicator(GameTestHelper helper, Vec3 where) {
        return illager(helper.spawn(EntityType.VINDICATOR, where));
    }

    private static Pillager pillager(GameTestHelper helper, Vec3 where) {
        Pillager pillager = illager(helper.spawn(EntityType.PILLAGER, where));
        pillager.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.CROSSBOW));
        return pillager;
    }

    private static <T extends Mob> T illager(T mob) {
        mob.setNoAi(true);
        mob.targetSelector.removeAllGoals(goal -> true);
        return mob;
    }

    /** A survival player whose client has loaded, so spells reach it. */
    private static ServerPlayer player(GameTestHelper helper, String name, Vec3 where) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, where);
        player.setGameMode(GameType.SURVIVAL);
        player.connection.markClientLoaded();
        return player;
    }

    /** The same with a Human character of {@code playerClass}, whose role decides what Hush does to it. */
    private static ServerPlayer player(GameTestHelper helper, String name, Vec3 where, String playerClass) {
        ServerPlayer player = player(helper, name, where);
        run(helper.getLevel(), player.createCommandSourceStack().withPermission(PermissionSet.ALL_PERMISSIONS),
                "qa character create realmforge:human realmforge:" + playerClass);
        return player;
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }

    private static void assertPhase(GameTestHelper helper, BossMob boss, int index, String name) {
        helper.assertValueEqual(boss.phaseIndex(), index, "his phase");
        helper.assertValueEqual(boss.bossBar().title().getString(), NAME + " — " + name, "the boss bar's title");
    }
}
