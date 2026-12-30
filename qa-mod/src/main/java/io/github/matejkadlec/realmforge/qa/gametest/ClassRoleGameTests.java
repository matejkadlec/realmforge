package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.CharacterCreation;
import io.github.matejkadlec.realmforge.character.CharacterRegistries;
import io.github.matejkadlec.realmforge.character.CharacterSheetView;
import io.github.matejkadlec.realmforge.combat.HealthRegeneration;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.qa.command.StatsCommands;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedStatExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedStatExpectations.Bonus;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedStatExpectations.Sample;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedStatExpectations.StatRuleExpectation;
import io.github.matejkadlec.realmforge.stats.CharacterStats;
import io.github.matejkadlec.realmforge.stats.ClassRole;
import io.github.matejkadlec.realmforge.stats.StatBonus;
import io.github.matejkadlec.realmforge.stats.StatRule;
import io.github.matejkadlec.realmforge.stats.StatRules;
import io.github.matejkadlec.realmforge.stats.StatsRegistries;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-170: Dexterity and Vitality give different bonuses by class role (architecture 8.3). A Warrior (melee) and a Mage
 * (caster) with the same Dexterity and Vitality get the bonuses the pipeline computes for their role: the Warrior
 * attack speed and armor, the Mage cooldown reduction and magic shield instead, both the role-free ones alike, and each
 * one's character sheet lists only its own. RLM-529: Vitality's defenses are flat points, so they count without gear,
 * and its milestone at 25 gives max health and healing received, no Spell Resistance.
 */
public final class ClassRoleGameTests {
    /** A value every role-bound rule samples: both rules' last milestone. */
    private static final double POINTS = 25;

    private ClassRoleGameTests() {
    }

    @QaGameTest
    public static void aWarriorAndAMageGetTheirRolesBonuses(GameTestHelper helper) {
        ServerPlayer warrior = character(helper, "qa-role-warrior", "warrior", new Vec3(1.5, 1, 2.5));
        ServerPlayer mage = character(helper, "qa-role-mage", "mage", new Vec3(3.5, 1, 2.5));
        helper.assertValueEqual(CharacterStats.role(warrior), Optional.of(ClassRole.MELEE), "the Warrior's role");
        helper.assertValueEqual(CharacterStats.role(mage), Optional.of(ClassRole.CASTER), "the Mage's role");
        for (ServerPlayer player : List.of(warrior, mage)) {
            setValue(player, GeneratedStats.DEXTERITY, POINTS);
            setValue(player, GeneratedStats.VITALITY, POINTS);
        }

        for (String stat : List.of("realmforge:dexterity", "realmforge:vitality")) {
            StatRuleExpectation rule = rule(stat);
            assertRuleBonuses(helper, warrior, rule, sample(rule, "melee"));
            assertRuleBonuses(helper, mage, rule, sample(rule, "caster"));
        }
        assertRuleBonus(helper, warrior, Attributes.ATTACK_SPEED, "dexterity", true);
        assertRuleBonus(helper, warrior, Attributes.ARMOR, "vitality", true);
        assertRuleBonus(helper, warrior, GeneratedStats.COOLDOWN_REDUCTION, "dexterity", false);
        assertRuleBonus(helper, warrior, GeneratedStats.MAGIC_SHIELD, "vitality", false);
        assertRuleBonus(helper, mage, GeneratedStats.COOLDOWN_REDUCTION, "dexterity", true);
        assertRuleBonus(helper, mage, GeneratedStats.MAGIC_SHIELD, "vitality", true);
        assertRuleBonus(helper, mage, Attributes.ATTACK_SPEED, "dexterity", false);
        assertRuleBonus(helper, mage, Attributes.ARMOR, "vitality", false);

        assertSheetNames(helper, warrior, GeneratedStats.DEXTERITY, "Attack Speed", "Cooldown Reduction");
        assertSheetNames(helper, warrior, GeneratedStats.VITALITY, "Armor", "Magic Shield");
        assertSheetNames(helper, mage, GeneratedStats.DEXTERITY, "Cooldown Reduction", "Attack Speed");
        assertSheetNames(helper, mage, GeneratedStats.VITALITY, "Magic Shield", "Armor");
        for (ServerPlayer player : List.of(warrior, mage)) {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /**
     * RLM-529: each point of Vitality is a point of the role's defense, whatever gear is worn: Armor for a Warrior,
     * Magic Shield for a Mage without a robe, a percentage point of Dodge Chance for a ranged class. No class is ranged
     * yet, so that rule's bonuses are worked out for the role.
     */
    @QaGameTest
    public static void vitalityGivesFlatPointsOfTheRolesDefense(GameTestHelper helper) {
        ServerPlayer warrior = character(helper, "qa-vit-warrior", "warrior", new Vec3(1.5, 1, 2.5));
        ServerPlayer mage = character(helper, "qa-vit-mage", "mage", new Vec3(3.5, 1, 2.5));
        for (ServerPlayer player : List.of(warrior, mage)) {
            player.getInventory().clearContent();
            player.doTick();
            // More than race and class give, as a base value never goes below 0.
            setValue(player, GeneratedStats.VITALITY, 10);
        }
        double armor = warrior.getAttributeValue(Attributes.ARMOR);
        double shield = mage.getAttributeValue(GeneratedStats.MAGIC_SHIELD);
        assertClose(helper, shield, 10, "a Mage's 10 Vitality: 10 Magic Shield without a robe");
        for (ServerPlayer player : List.of(warrior, mage)) {
            setValue(player, GeneratedStats.VITALITY, 12);
        }
        assertClose(helper, warrior.getAttributeValue(Attributes.ARMOR), armor + 2, "a Warrior's 2 more Vitality: +2 Armor");
        assertClose(helper, mage.getAttributeValue(GeneratedStats.MAGIC_SHIELD), 12,
                "a Mage's 12 Vitality: 12 Magic Shield without a robe");

        StatRule vitality = helper.getLevel().registryAccess().lookupOrThrow(StatsRegistries.STAT_RULE)
                .getValue(Realmforge.id("vitality"));
        List<StatBonus> dodge = StatRules.bonuses(Realmforge.id("vitality"), vitality, 12, Optional.of(ClassRole.RANGED))
                .stream().filter(bonus -> bonus.attribute().is(GeneratedStats.DODGE_CHANCE.getKey())).toList();
        helper.assertValueEqual(dodge.size(), 1, "one Dodge Chance bonus for a ranged class");
        AttributeInstance chance = Objects.requireNonNull(warrior.getAttribute(GeneratedStats.DODGE_CHANCE));
        double before = chance.getValue();
        chance.addTransientModifier(dodge.getFirst().modifier());
        assertClose(helper, chance.getValue(), before + 0.12, "a ranged class's 12 Vitality: +12% Dodge Chance");
        for (ServerPlayer player : List.of(warrior, mage)) {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /**
     * RLM-529: 25 Vitality gives +10 % Max Health and +50 % Healing Received, so a heal of 10 heals 15, and no Spell
     * Resistance.
     */
    @QaGameTest
    public static void vitalityAt25RaisesHealthAndHealingReceived(GameTestHelper helper) {
        ServerPlayer player = character(helper, "qa-vit-healing", "warrior", new Vec3(2.5, 1, 2.5));
        setValue(player, GeneratedStats.VITALITY, 24);
        player.setHealth(10);
        player.heal(10);
        assertClose(helper, player.getHealth(), 20, "24 Vitality: a heal of 10 heals 10");
        setValue(player, GeneratedStats.VITALITY, 25);
        assertClose(helper, player.getAttributeValue(Attributes.MAX_HEALTH), (20 + 25) * 1.1, "+10% of 45 Max Health");
        player.setHealth(10);
        player.heal(10);
        assertClose(helper, player.getHealth(), 25, "25 Vitality: a heal of 10 heals 15");

        // Matěj, 2026-12-30: Healing Received leaves Health Regeneration alone. Food heals only above 17 food.
        player.getFoodData().setFoodLevel(17);
        player.getFoodData().setSaturation(0);
        player.setHealth(10);
        for (int tick = 0; tick < HealthRegeneration.PERIOD_TICKS; tick++) {
            player.tickCount++;
            player.doTick();
        }
        assertClose(helper, player.getHealth(), 15.5, "25 Vitality's 5.5 Health Regeneration heals 5.5 in 5 seconds");
        assertClose(helper, player.getAttributeValue(GeneratedStats.SPELL_RESISTANCE), 0, "no Spell Resistance");
        List<String> lines = CharacterSheetView.of(player).character().primary().stream()
                .flatMap(primary -> primary.row().tooltip().stream()).map(Component::getString).toList();
        helper.assertTrue(lines.contains("At 25: +10% Max Health, +50% Healing Received"),
                "the sheet's line for the milestone: " + lines);
        helper.assertTrue(lines.contains("+25 Armor"), "the sheet's line for the armor: " + lines);
        helper.getLevel().getServer().getPlayerList().remove(player);
        helper.succeed();
    }

    private static void assertClose(GameTestHelper helper, double got, double expected, String what) {
        helper.assertTrue(Math.abs(got - expected) < 1e-3, what + ": " + expected + " expected, got " + got);
    }

    /** A human of {@code playerClass}, in survival, as {@code RageGameTests} makes one. */
    private static ServerPlayer character(GameTestHelper helper, String name, String playerClass, Vec3 at) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, at);
        player.setGameMode(GameType.SURVIVAL);
        helper.assertValueEqual(CharacterCreation.create(player,
                        ResourceKey.create(CharacterRegistries.RACE, Realmforge.id("human")),
                        ResourceKey.create(CharacterRegistries.CLASS, Realmforge.id(playerClass))),
                CharacterCreation.Result.CREATED, "a human " + playerClass);
        return player;
    }

    /** Sets the stat's base so that its value, the race's and class's points included, is {@code value}. */
    private static void setValue(ServerPlayer player, Holder<Attribute> stat, double value) {
        AttributeInstance instance = Objects.requireNonNull(player.getAttribute(stat));
        StatsCommands.setBase(player, stat, value - (instance.getValue() - instance.getBaseValue()));
    }

    /** The player carries exactly the modifiers the pipeline computes for the rule at its role's sample. */
    private static void assertRuleBonuses(GameTestHelper helper, ServerPlayer player, StatRuleExpectation rule,
            Sample sample) {
        String where = rule.id() + " for a " + sample.role() + " at " + sample.value();
        helper.assertValueEqual(player.getAttributeValue(ContentStatGameTests.attribute(rule.stat())), sample.value(),
                where + ": the stat's value");
        for (Bonus bonus : sample.bonuses()) {
            AttributeModifier got = player.getAttribute(ContentStatGameTests.attribute(bonus.attribute()))
                    .getModifier(Identifier.parse(bonus.id()));
            helper.assertTrue(got != null, where + ": no modifier " + bonus.id() + " on " + bonus.attribute());
            helper.assertTrue(ContentStatGameTests.close(got.amount(), bonus.amount()),
                    where + ": " + bonus.id() + " amount " + bonus.amount() + " expected, got " + got.amount());
        }
        long expected = sample.bonuses().size();
        long carried = ruleModifiers(player, Identifier.parse(rule.id()).getPath()).size();
        helper.assertValueEqual(carried, expected, where + ": number of the rule's modifiers");
    }

    /** Whether the player carries a modifier of the rule {@code realmforge:<rule>} on {@code attribute}. */
    private static void assertRuleBonus(GameTestHelper helper, ServerPlayer player, Holder<Attribute> attribute,
            String rule, boolean expected) {
        AttributeInstance instance = Objects.requireNonNull(player.getAttribute(attribute));
        boolean found = instance.getModifiers().stream().anyMatch(modifier -> isRuleModifier(modifier, rule));
        helper.assertValueEqual(found, expected, player.getPlainTextName() + ": " + rule + " gives "
                + attribute.getRegisteredName());
    }

    /** The stat's tooltip on the player's own sheet (RLM-509) names {@code shown} and never {@code hidden}. */
    private static void assertSheetNames(GameTestHelper helper, ServerPlayer player, Holder<Attribute> stat,
            String shown, String hidden) {
        String id = stat.value().getDescriptionId();
        List<String> lines = CharacterSheetView.of(player).character().primary().stream()
                .filter(primary -> primary.row().id().equals(id))
                .flatMap(primary -> primary.row().tooltip().stream().skip(1))
                .map(line -> line.getString())
                .toList();
        helper.assertTrue(lines.stream().anyMatch(line -> line.endsWith(" " + shown) || line.contains(" " + shown
                + ",")), player.getPlainTextName() + "'s sheet lists " + shown + " under " + stat.getRegisteredName()
                + ": " + lines);
        helper.assertFalse(lines.stream().anyMatch(line -> line.contains(" " + hidden)),
                player.getPlainTextName() + "'s sheet hides " + hidden + ": " + lines);
    }

    private static List<AttributeModifier> ruleModifiers(ServerPlayer player, String rule) {
        return GeneratedStatExpectations.STAT_RULES.stream()
                .flatMap(expected -> expected.samples().stream())
                .flatMap(sample -> sample.bonuses().stream())
                .map(Bonus::attribute)
                .distinct()
                .map(id -> Objects.requireNonNull(player.getAttribute(ContentStatGameTests.attribute(id))))
                .flatMap(instance -> instance.getModifiers().stream())
                .filter(modifier -> isRuleModifier(modifier, rule))
                .toList();
    }

    private static boolean isRuleModifier(AttributeModifier modifier, String rule) {
        return StatRules.isStatModifier(modifier.id()) && modifier.id().getPath().endsWith("/" + rule);
    }

    private static StatRuleExpectation rule(String stat) {
        return GeneratedStatExpectations.STAT_RULES.stream()
                .filter(rule -> rule.stat().equals(stat))
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("no stat rule reads " + stat));
    }

    private static Sample sample(StatRuleExpectation rule, String role) {
        return rule.samples().stream()
                .filter(sample -> role.equals(sample.role()) && sample.value() == POINTS)
                .findFirst()
                .orElseThrow(() -> new IllegalStateException(rule.id() + " has no sample at " + POINTS + " for a "
                        + role));
    }
}
