package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.CharacterCreation;
import io.github.matejkadlec.realmforge.character.CharacterRegistries;
import io.github.matejkadlec.realmforge.combat.CombatRegistries;
import io.github.matejkadlec.realmforge.combat.SpellSchools;
import io.github.matejkadlec.realmforge.effect.Effects;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.mob.custom.CasterMob;
import io.github.matejkadlec.realmforge.mob.custom.MeleeMob;
import io.github.matejkadlec.realmforge.qa.command.StatsCommands;
import io.github.matejkadlec.realmforge.spell.CastEnd;
import io.github.matejkadlec.realmforge.spell.CastFailure;
import io.github.matejkadlec.realmforge.spell.CombatState;
import io.github.matejkadlec.realmforge.spell.ResourceTypes;
import io.github.matejkadlec.realmforge.spell.Resources;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.skeleton.Skeleton;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.entity.projectile.arrow.Arrow;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ChargedProjectiles;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-754's eight status effects (architecture 11.4): what each of them changes, that it ends cleanly, and that the
 * mobs of today give theirs: Stoneform dampens, the Hewn Sentinel enrages, the Hewn Chanter wards its kin (Astone's
 * Weight of Stone is {@code AstoneGameTests}', the rule on bosses {@code BossControlGameTests}').
 */
public final class HindranceGameTests {
    private static final double TOLERANCE = 1e-3;
    private static final float HIT = 8;

    private HindranceGameTests() {
    }

    /** The effects that change attributes change them by their share, and give everything back when they run out. */
    @QaGameTest
    public static void attributesChangeAndComeBack(GameTestHelper helper) {
        List<Change> changes = List.of(
                new Change(GeneratedEffects.WEIGHT_OF_STONE, 1, Attributes.MOVEMENT_SPEED, 0.6),
                new Change(GeneratedEffects.WEIGHT_OF_STONE, 1, Attributes.JUMP_STRENGTH, 0),
                new Change(GeneratedEffects.ENRAGED, 1, Attributes.ATTACK_DAMAGE, 1.15),
                new Change(GeneratedEffects.ENRAGED, 1, Attributes.MOVEMENT_SPEED, 1.05),
                new Change(GeneratedEffects.ENRAGED, 2, Attributes.ATTACK_DAMAGE, 1.25),
                new Change(GeneratedEffects.ENRAGED, 2, Attributes.MOVEMENT_SPEED, 1.15),
                new Change(GeneratedEffects.ENRAGED, 3, Attributes.ATTACK_DAMAGE, 1.35),
                new Change(GeneratedEffects.ENRAGED, 3, Attributes.MOVEMENT_SPEED, 1.25),
                new Change(GeneratedEffects.ENRAGED, 4, Attributes.ATTACK_DAMAGE, 1.35),
                new Change(GeneratedEffects.PETRIFIED, 1, Attributes.MOVEMENT_SPEED, 0),
                new Change(GeneratedEffects.PETRIFIED, 1, Attributes.JUMP_STRENGTH, 0));
        for (Change change : changes) {
            Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 2));
            double before = husk.getAttributeValue(change.attribute());
            helper.assertTrue(before > 0, "a husk has some " + change.attribute().getRegisteredName());
            husk.addEffect(new MobEffectInstance(change.effect(), 10, change.level() - 1));
            assertClose(helper, husk.getAttributeValue(change.attribute()), before * change.share(),
                    change + " while it lasts");
            helper.runAfterDelay(12, () -> {
                helper.assertFalse(husk.hasEffect(change.effect()), change + " ran out");
                assertClose(helper, husk.getAttributeValue(change.attribute()), before, change + " after it");
            });
        }
        helper.runAfterDelay(13, helper::succeed);
    }

    private record Change(Holder<MobEffect> effect, int level, Holder<Attribute> attribute, double share) {
        @Override
        public String toString() {
            return effect.getRegisteredName() + " " + level + "'s " + attribute.getRegisteredName();
        }
    }

    /** Rallied speeds a player's attacks up by 10, 20, 40 and 80 %, no further above level IV, and deals no more. */
    @QaGameTest
    public static void ralliedRaisesAttackSpeedByItsLevel(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-rallied");
        double speed = player.getAttributeValue(Attributes.ATTACK_SPEED);
        double damage = player.getAttributeValue(Attributes.ATTACK_DAMAGE);
        double[] shares = {1.1, 1.2, 1.4, 1.8, 1.8};
        for (int amplifier = 0; amplifier < shares.length; amplifier++) {
            player.addEffect(new MobEffectInstance(GeneratedEffects.RALLIED, 60, amplifier));
            assertClose(helper, player.getAttributeValue(Attributes.ATTACK_SPEED), speed * shares[amplifier],
                    "attack speed at level " + (amplifier + 1));
            assertClose(helper, player.getAttributeValue(Attributes.ATTACK_DAMAGE), damage, "attack damage");
        }
        player.removeEffect(GeneratedEffects.RALLIED);
        assertClose(helper, player.getAttributeValue(Attributes.ATTACK_SPEED), speed, "attack speed after Rallied");
        logout(player);
        helper.succeed();
    }

    /** Weight of Stone restricts a player's mobility as Blindness does, which is what stops a sprint on its client. */
    @QaGameTest
    public static void weightOfStoneStopsSprinting(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-weight-sprint");
        helper.assertFalse(player.isMobilityRestricted(), "a player without effects may sprint");
        player.addEffect(new MobEffectInstance(GeneratedEffects.WEIGHT_OF_STONE, 40));
        helper.assertTrue(player.isMobilityRestricted(), "Weight of Stone stops sprinting");
        player.removeEffect(GeneratedEffects.WEIGHT_OF_STONE);
        helper.assertFalse(player.isMobilityRestricted(), "and gives it back when it ends");
        logout(player);
        helper.succeed();
    }

    /**
     * Silenced interrupts the cast in progress and refuses a new one, while a weapon hit still deals its full damage;
     * Will To Survive, castable while stunned, breaks it.
     */
    @QaGameTest
    public static void silencedStopsSpellsButNotWeapons(GameTestHelper helper) {
        ServerPlayer player = character(helper, "qa-silence", "mage");
        StatsCommands.setBase(player, GeneratedStats.MAX_MANA, 100);
        Resources.set(player, ResourceTypes.MANA, 100);
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 3));
        learn(helper, player, GeneratedSpells.TEST_SLOW_BOLT);
        learn(helper, player, GeneratedSpells.TEST_BOLT);
        double weaponHit = loss(helper, husk, helper.getLevel().damageSources().playerAttack(player));
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.TEST_SLOW_BOLT, husk).success(), "a cast begins");
        player.addEffect(new MobEffectInstance(GeneratedEffects.SILENCED, 60));
        CastGameTests.assertEnded(helper, player, GeneratedSpells.TEST_SLOW_BOLT, CastEnd.SILENCED);
        Spells.resetCooldowns(player);
        helper.assertValueEqual(SpellCaster.cast(player, GeneratedSpells.TEST_BOLT, husk).failureOrNull(),
                CastFailure.SILENCED, "a silenced player's cast");
        assertClose(helper, loss(helper, husk, helper.getLevel().damageSources().playerAttack(player)), weaponHit,
                "a silenced player's weapon hit");
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.WILL_TO_SURVIVE, (LivingEntity) null).success(),
                "Will To Survive is cast while silenced");
        helper.assertFalse(player.hasEffect(GeneratedEffects.SILENCED), "and breaks the silence");
        Spells.resetCooldowns(player);
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.TEST_BOLT, husk).success(), "it casts again");
        logout(player);
        helper.succeed();
    }

    /**
     * A disarmed player's melee hit lands nothing, with a sword, by hand or through Player#attack, while a spell's hit
     * and an arrow already in flight deal all of theirs; after it a hit is whole again.
     */
    @QaGameTest
    public static void disarmedLandsNoMeleeHit(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-disarmed");
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 3));
        Arrow arrow = new Arrow(EntityType.ARROW, helper.getLevel());
        DamageSource melee = helper.getLevel().damageSources().playerAttack(player);
        DamageSource shot = helper.getLevel().damageSources().arrow(arrow, player);
        DamageSource spell = spell(helper, player);
        double meleeWhole = loss(helper, husk, melee);
        double shotWhole = loss(helper, husk, shot);
        double spellWhole = loss(helper, husk, spell);
        player.addEffect(new MobEffectInstance(GeneratedEffects.DISARMED, 60));
        for (Item held : List.of(Items.AIR, Items.IRON_SWORD)) {
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(held));
            assertClose(helper, hit(helper, husk, melee), 0, "a disarmed player's melee hit with " + held);
            husk.invulnerableTime = 0;
            player.attack(husk);
            assertClose(helper, husk.getHealth(), husk.getMaxHealth(), "its health after an attack with " + held);
        }
        assertClose(helper, loss(helper, husk, shot), shotWhole, "an arrow loosed before");
        assertClose(helper, loss(helper, husk, spell), spellWhole, "a disarmed player's spell");
        player.removeEffect(GeneratedEffects.DISARMED);
        assertClose(helper, loss(helper, husk, melee), meleeWhole, "a melee hit after Disarmed");
        logout(player);
        helper.succeed();
    }

    /** A disarmed Warrior still casts Slam, and its hit, physical as it is, lands. */
    @QaGameTest(timeoutTicks = 100)
    public static void aDisarmedWarriorsSlamStillHits(GameTestHelper helper) {
        ServerPlayer player = character(helper, "qa-disarmed-slam", "warrior");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_SWORD));
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 2));
        husk.setNoAi(true);
        learn(helper, player, GeneratedSpells.SLAM);
        Resources.set(player, ResourceTypes.RAGE, 100);
        player.addEffect(new MobEffectInstance(GeneratedEffects.DISARMED, 100));
        helper.assertTrue(SpellCaster.cast(player, GeneratedSpells.SLAM, husk).success(), "a disarmed Slam begins");
        helper.succeedWhen(() -> {
            helper.assertTrue(husk.getHealth() < husk.getMaxHealth(), "a disarmed player's Slam hit the husk");
            logout(player);
        });
    }

    /**
     * A disarmed player draws no bow, fires no loaded crossbow, throws no trident and raises no two-handed weapon; food
     * and a shield still work, and a bow already drawn goes down without a shot. All of it comes back afterwards.
     */
    @QaGameTest
    public static void disarmedUsesNoRangedWeapon(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-disarmed-bow");
        player.getInventory().setItem(9, new ItemStack(Items.ARROW, 16));
        player.getFoodData().setFoodLevel(10);
        ItemStack loaded = new ItemStack(Items.CROSSBOW);
        loaded.set(DataComponents.CHARGED_PROJECTILES,
                ChargedProjectiles.ofNonEmpty(List.of(new ItemStack(Items.ARROW))));
        Item katana = BuiltInRegistries.ITEM.getValue(Realmforge.id("iron_katana"));
        use(player, new ItemStack(Items.BOW));
        helper.assertTrue(player.isUsingItem(), "a player draws a bow");
        player.addEffect(new MobEffectInstance(GeneratedEffects.DISARMED, 60));
        helper.assertFalse(player.isUsingItem(), "Disarmed takes the drawn bow down");
        for (ItemStack weapon : List.of(new ItemStack(Items.BOW), new ItemStack(Items.CROSSBOW),
                new ItemStack(Items.TRIDENT), new ItemStack(katana))) {
            use(player, weapon);
            helper.assertFalse(player.isUsingItem(), "a disarmed player used " + weapon);
        }
        use(player, loaded);
        helper.assertTrue(CrossbowItem.isCharged(player.getMainHandItem()), "a disarmed player fired its crossbow");
        helper.assertValueEqual(arrows(helper), 0, "arrows loosed while disarmed");
        for (Item item : List.of(Items.BREAD, Items.SHIELD)) {
            use(player, new ItemStack(item));
            helper.assertTrue(player.isUsingItem(), "a disarmed player uses " + item);
            player.stopUsingItem();
        }
        player.removeEffect(GeneratedEffects.DISARMED);
        use(player, loaded);
        helper.assertValueEqual(arrows(helper), 1, "arrows of the crossbow after Disarmed");
        logout(player);
        helper.succeed();
    }

    /** A skeleton beside its target shoots none of its arrows while disarmed, and shoots again afterwards. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void aDisarmedSkeletonDoesNotShoot(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-disarmed-archer", new Vec3(12.5, 1, 8.5));
        Skeleton skeleton = helper.spawn(EntityType.SKELETON, new Vec3(6.5, 1, 8.5));
        skeleton.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
        skeleton.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        skeleton.addEffect(new MobEffectInstance(GeneratedEffects.DISARMED, 100));
        helper.onEachTick(() -> {
            player.setHealth(player.getMaxHealth());
            skeleton.setTarget(player);
            helper.assertFalse(skeleton.hasEffect(GeneratedEffects.DISARMED) && arrows(helper) > 0,
                    "a disarmed skeleton shot");
        });
        helper.succeedWhen(() -> {
            helper.assertFalse(skeleton.hasEffect(GeneratedEffects.DISARMED), "Disarmed ran out");
            helper.assertTrue(arrows(helper) > 0, "it shoots again");
            logout(player);
        });
    }

    /** Better Combat's swings are off while the disarm lasts, whoever takes it away, and on again after it. */
    @QaGameTest
    public static void disarmedTurnsBetterCombatOff(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-disarmed-swing");
        player.addEffect(new MobEffectInstance(GeneratedEffects.DISARMED, 60));
        helper.startSequence()
                .thenExecuteAfter(2, () -> {
                    helper.assertTrue(player.entityTags().contains(CombatState.BETTER_COMBAT_DISABLED_TAG),
                            "a disarmed player has Better Combat's tag");
                    player.removeEffect(GeneratedEffects.DISARMED);
                })
                .thenExecuteAfter(2, () -> {
                    helper.assertFalse(player.entityTags().contains(CombatState.BETTER_COMBAT_DISABLED_TAG),
                            "the tag is gone with it");
                    logout(player);
                })
                .thenSucceed();
    }

    /** A petrified holder is stunned and takes half of every damage, the world's too, and all of it afterwards. */
    @QaGameTest
    public static void petrifiedStunsAndHalvesAllDamage(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-petrified");
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 3));
        DamageSource melee = helper.getLevel().damageSources().playerAttack(player);
        DamageSource world = helper.getLevel().damageSources().magic();
        double meleeWhole = loss(helper, husk, melee);
        double worldWhole = loss(helper, husk, world);
        husk.addEffect(new MobEffectInstance(GeneratedEffects.PETRIFIED, 60));
        helper.assertTrue(Effects.isStunned(husk), "a petrified husk is stunned");
        for (int i = 0; i < 4; i++) {
            assertClose(helper, loss(helper, husk, melee), meleeWhole / 2, "hit " + i + " on a petrified husk");
        }
        assertClose(helper, loss(helper, husk, world), worldWhole / 2, "the world's damage on a petrified husk");
        husk.removeEffect(GeneratedEffects.PETRIFIED);
        helper.assertFalse(Effects.isStunned(husk), "the stun ended with it");
        assertClose(helper, loss(helper, husk, melee), meleeWhole, "a hit after Petrified");
        logout(player);
        helper.succeed();
    }

    /**
     * Stone Ward halves three hits and ends after the third; the world's damage goes through it whole and uses nothing
     * up; applied again, it counts from the start.
     */
    @QaGameTest
    public static void stoneWardEndsAfterItsThirdHit(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-ward");
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 3));
        DamageSource melee = helper.getLevel().damageSources().playerAttack(player);
        DamageSource world = helper.getLevel().damageSources().magic();
        double meleeWhole = loss(helper, husk, melee);
        double worldWhole = loss(helper, husk, world);
        ward(husk);
        assertClose(helper, loss(helper, husk, melee), meleeWhole / 2, "the first hit");
        assertClose(helper, loss(helper, husk, world), worldWhole, "the world's damage on a ward");
        assertClose(helper, loss(helper, husk, melee), meleeWhole / 2, "the second hit");
        ward(husk);
        for (int i = 1; i <= 3; i++) {
            helper.assertTrue(husk.hasEffect(GeneratedEffects.STONE_WARD), "the renewed ward holds before hit " + i);
            assertClose(helper, loss(helper, husk, melee), meleeWhole / 2, "hit " + i + " on the renewed ward");
        }
        helper.assertFalse(husk.hasEffect(GeneratedEffects.STONE_WARD), "the ward ended after its third hit");
        assertClose(helper, loss(helper, husk, melee), meleeWhole, "the fourth hit");
        // A new ward does not remember the old one's hits.
        ward(husk);
        loss(helper, husk, melee);
        helper.assertTrue(husk.hasEffect(GeneratedEffects.STONE_WARD), "a new ward holds after one hit");
        logout(player);
        helper.succeed();
    }

    /** Dampened halves the rage a hit gives and the mana that comes back, and nothing after it. */
    @QaGameTest
    public static void dampenedHalvesRageAndMana(GameTestHelper helper) {
        ServerPlayer warrior = character(helper, "qa-damp-warrior", "warrior");
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 2));
        second(warrior);
        helper.assertTrue(warrior.getAttackStrengthScale(0.5F) >= 1, "a full-strength swing is ready");
        warrior.addEffect(new MobEffectInstance(GeneratedEffects.DAMPENED, 60));
        warrior.attack(husk);
        assertClose(helper, Resources.amount(warrior, ResourceTypes.RAGE), 5, "a dampened hit's rage, half of 10");
        logout(warrior);

        ServerPlayer mage = character(helper, "qa-damp-mage", "mage");
        double whole = manaPerSecond(mage);
        helper.assertTrue(whole > 0, "a mage regenerates mana");
        mage.addEffect(new MobEffectInstance(GeneratedEffects.DAMPENED, 60));
        assertClose(helper, manaPerSecond(mage), whole / 2, "a dampened mage's mana in a second");
        mage.removeEffect(GeneratedEffects.DAMPENED);
        assertClose(helper, manaPerSecond(mage), whole, "a mage's mana in a second after Dampened");
        logout(mage);
        helper.succeed();
    }

    /** Stoneform leaves the player it hits Dampened for 6 s; a Chanter without kin near it never casts Stone Ward. */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 200)
    public static void stoneformDampensItsTarget(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-damp-target", new Vec3(12.5, 1, 8.5));
        CasterMob chanter = helper.spawn(GeneratedMobs.HEWN_CHANTER.get(), new Vec3(6.5, 1, 8.5));
        AtomicBoolean warded = new AtomicBoolean();
        helper.onEachTick(() -> {
            chanter.setTarget(player);
            if (casting(chanter, GeneratedSpells.STONE_WARD)) {
                warded.set(true);
            }
        });
        helper.succeedWhen(() -> {
            MobEffectInstance dampened = player.getEffect(GeneratedEffects.DAMPENED);
            helper.assertTrue(dampened != null, "Stoneform dampened the player");
            helper.assertTrue(dampened.getDuration() > 110 && dampened.getDuration() <= 120,
                    "for 6 s: " + dampened);
            helper.assertFalse(warded.get(), "a Chanter alone cast Stone Ward");
            logout(player);
        });
    }

    /**
     * The Chanter wards the Sentinel near it before it attacks, and neither itself, a husk nor a Sentinel behind a
     * wall; while the ward holds it turns to Stoneform.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_17X17, timeoutTicks = 300)
    public static void aHewnChanterWardsItsKin(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-ward-target", new Vec3(12.5, 1, 8.5));
        CasterMob chanter = helper.spawn(GeneratedMobs.HEWN_CHANTER.get(), new Vec3(6.5, 1, 8.5));
        MeleeMob near = sentinel(helper, new Vec3(6.5, 1, 12.5));
        MeleeMob hidden = sentinel(helper, new Vec3(2.5, 1, 4.5));
        for (int z = 1; z <= 7; z++) {
            for (int y = 1; y <= 5; y++) {
                helper.setBlock(new BlockPos(4, y, z), Blocks.STONE);
            }
        }
        Husk husk = SpellGameTests.husk(helper, new BlockPos(8, 1, 11));
        helper.onEachTick(() -> {
            chanter.setTarget(player);
            helper.assertFalse(chanter.hasEffect(GeneratedEffects.STONE_WARD), "the Chanter warded itself");
            helper.assertFalse(husk.hasEffect(GeneratedEffects.STONE_WARD), "the Chanter warded a husk");
        });
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(near.hasEffect(GeneratedEffects.STONE_WARD),
                        "the Chanter warded the Sentinel near it"))
                .thenExecute(() -> {
                    MobEffectInstance ward = near.getEffect(GeneratedEffects.STONE_WARD);
                    helper.assertTrue(ward != null && ward.getDuration() > 190 && ward.getDuration() <= 200,
                            "for 10 s: " + ward);
                    helper.assertFalse(hidden.hasEffect(GeneratedEffects.STONE_WARD), "it warded one behind a wall");
                    helper.assertFalse(player.hasEffect(GeneratedEffects.DAMPENED), "the ward comes first");
                })
                .thenWaitUntil(() -> helper.assertTrue(casting(chanter, GeneratedSpells.STONEFORM),
                        "then it casts Stoneform"))
                .thenExecute(() -> logout(player))
                .thenSucceed();
    }

    /** The Sentinel enrages once below 30 % of its health, until it dies, and a reload does not make it do so again. */
    @QaGameTest
    public static void aHewnSentinelEnragesOnce(GameTestHelper helper) {
        MeleeMob sentinel = sentinel(helper, new Vec3(2.5, 1, 2.5));
        sentinel.setHealth(sentinel.getMaxHealth() * 0.31F);
        helper.startSequence()
                .thenExecuteAfter(3, () -> {
                    helper.assertFalse(sentinel.hasEffect(GeneratedEffects.ENRAGED), "not at 31 % of its health");
                    sentinel.setHealth(sentinel.getMaxHealth() * 0.29F);
                })
                .thenExecuteAfter(3, () -> {
                    MobEffectInstance enraged = sentinel.getEffect(GeneratedEffects.ENRAGED);
                    helper.assertTrue(enraged != null && enraged.isInfiniteDuration() && enraged.getAmplifier() == 1,
                            "Enraged II at 29 %, for good: " + enraged);
                    sentinel.removeEffect(GeneratedEffects.ENRAGED);
                    sentinel.setHealth(sentinel.getMaxHealth());
                })
                .thenExecuteAfter(3, () -> sentinel.setHealth(1))
                .thenExecuteAfter(3, () -> {
                    helper.assertFalse(sentinel.hasEffect(GeneratedEffects.ENRAGED), "it enraged a second time");
                    MeleeMob loaded = reloaded(helper, sentinel);
                    loaded.aiStep();
                    helper.assertFalse(loaded.hasEffect(GeneratedEffects.ENRAGED), "it enraged again after a reload");
                    loaded.discard();
                })
                .thenSucceed();
    }

    private static MeleeMob reloaded(GameTestHelper helper, MeleeMob sentinel) {
        ProblemReporter.Collector problems = new ProblemReporter.Collector();
        TagValueOutput output = TagValueOutput.createWithContext(problems, helper.getLevel().registryAccess());
        sentinel.saveWithoutId(output);
        CompoundTag saved = output.buildResult();
        MeleeMob loaded = GeneratedMobs.HEWN_SENTINEL.get().create(helper.getLevel(), EntitySpawnReason.LOAD);
        helper.assertTrue(loaded != null, "a Sentinel can be created");
        loaded.load(TagValueInput.create(problems, helper.getLevel().registryAccess(), saved));
        return loaded;
    }

    private static MeleeMob sentinel(GameTestHelper helper, Vec3 where) {
        MeleeMob sentinel = helper.spawn(GeneratedMobs.HEWN_SENTINEL.get(), where);
        sentinel.setNoAi(true);
        return sentinel;
    }

    private static boolean casting(LivingEntity caster, ResourceKey<Spell> spell) {
        return Spells.currentCast(caster).filter(cast -> cast.spell().equals(spell)).isPresent();
    }

    private static void ward(LivingEntity entity) {
        entity.addEffect(new MobEffectInstance(GeneratedEffects.STONE_WARD, 200));
    }

    /** What a hit of {@link #HIT} takes from {@code husk} at full health, outside any hurt cooldown. */
    private static double loss(GameTestHelper helper, Husk husk, DamageSource source) {
        double loss = hit(helper, husk, source);
        helper.assertTrue(loss > 0, source.getMsgId() + " hurt the husk");
        return loss;
    }

    /** The same for a hit that may take nothing. */
    private static double hit(GameTestHelper helper, Husk husk, DamageSource source) {
        husk.invulnerableTime = 0;
        husk.setHealth(husk.getMaxHealth());
        husk.hurtServer(helper.getLevel(), source, HIT);
        return husk.getMaxHealth() - husk.getHealth();
    }

    /** {@code player} right clicks with {@code stack} in the main hand, as the server handles it. */
    private static void use(ServerPlayer player, ItemStack stack) {
        player.setItemInHand(InteractionHand.MAIN_HAND, stack);
        player.gameMode.useItem(player, player.level(), stack, InteractionHand.MAIN_HAND);
    }

    private static int arrows(GameTestHelper helper) {
        return helper.getLevel().getEntitiesOfClass(AbstractArrow.class, helper.getBounds().inflate(2)).size();
    }

    private static DamageSource spell(GameTestHelper helper, LivingEntity caster) {
        return SpellSchools.damage(helper.getLevel().registryAccess(),
                ResourceKey.create(CombatRegistries.SPELL_SCHOOL, Realmforge.id("arcane")), caster, caster);
    }

    private static double manaPerSecond(ServerPlayer player) {
        Resources.set(player, ResourceTypes.MANA, 5);
        second(player);
        return Resources.amount(player, ResourceTypes.MANA) - 5;
    }

    /** A second of player ticks, which a fake player's connection never gives it. */
    private static void second(ServerPlayer player) {
        for (int i = 0; i < Resources.INTERVAL_TICKS; i++) {
            player.tickCount++;
            player.doTick();
        }
    }

    private static ServerPlayer character(GameTestHelper helper, String name, String playerClass) {
        ServerPlayer player = player(helper, name);
        helper.assertValueEqual(CharacterCreation.create(player,
                        ResourceKey.create(CharacterRegistries.RACE, Realmforge.id("human")),
                        ResourceKey.create(CharacterRegistries.CLASS, Realmforge.id(playerClass))),
                CharacterCreation.Result.CREATED, "a human " + playerClass);
        StatsCommands.setBase(player, GeneratedStats.CRIT_CHANCE, 0);
        return player;
    }

    private static ServerPlayer player(GameTestHelper helper, String name) {
        return player(helper, name, new Vec3(2.5, 1, 0.5));
    }

    /** A player in survival who cannot crit. */
    private static ServerPlayer player(GameTestHelper helper, String name, Vec3 where) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, where);
        player.setGameMode(GameType.SURVIVAL);
        // A fake player's client never reports that it loaded, which keeps the player invulnerable.
        player.connection.markClientLoaded();
        StatsCommands.setBase(player, GeneratedStats.CRIT_CHANCE, 0);
        return player;
    }

    private static void learn(GameTestHelper helper, ServerPlayer player, ResourceKey<Spell> spell) {
        Spells.learn(player, Spells.get(helper.getLevel().registryAccess(), spell).orElseThrow(), 1);
    }

    private static void assertClose(GameTestHelper helper, double got, double want, String what) {
        helper.assertTrue(Math.abs(got - want) <= TOLERANCE, what + ": expected " + want + ", got " + got);
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
