package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.effect.Periodic;
import io.github.matejkadlec.realmforge.effect.StackedDamage;
import io.github.matejkadlec.realmforge.effect.StatusEffect;
import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.DamageTakenExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.EffectExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.ModifierExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.OnBossesExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.PeriodicExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedEffectExpectations.StacksExpectation;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.locale.Language;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.entity.ai.attributes.Attribute;

/**
 * C3c (RLM-26): every status effect of {@code content/effects/} is registered as its YAML says
 * ({@link GeneratedEffectExpectations}): category, particle colour, modifiers at the first level, damage or healing
 * over time, stacks of damage over time (RLM-539), the immunities and the rules on bosses (RLM-615), the
 * hindrances and shares of damage (RLM-754), and a name in the lang file.
 */
public final class ContentEffectGameTests {
    private ContentEffectGameTests() {
    }

    @QaGameTest
    public static void effectsMatchTheirContent(GameTestHelper helper) {
        helper.assertFalse(GeneratedEffectExpectations.EFFECTS.isEmpty(), "no effect expectations were generated");
        helper.assertValueEqual(GeneratedEffects.ALL.size(), GeneratedEffectExpectations.EFFECTS.size(),
                "a registration per effect");
        for (EffectExpectation expected : GeneratedEffectExpectations.EFFECTS) {
            String id = expected.id();
            MobEffect effect = BuiltInRegistries.MOB_EFFECT.getValue(Identifier.parse(id));
            helper.assertTrue(effect instanceof StatusEffect, id + " is not registered as a StatusEffect");
            StatusEffect status = (StatusEffect) effect;
            helper.assertValueEqual(status.getDescriptionId(), expected.descriptionId(), id + " translation key");
            helper.assertTrue(Language.getInstance().has(status.getDescriptionId()), id + " has no name");
            helper.assertValueEqual(status.getCategory().name().toLowerCase(Locale.ROOT), expected.category(),
                    id + " category");
            helper.assertValueEqual(status.getColor(), expected.color(), id + " colour");
            helper.assertValueEqual(status.periodic().map(ContentEffectGameTests::periodic), expected.periodic(),
                    id + " periodic");
            helper.assertValueEqual(status.stacks().map(ContentEffectGameTests::stacks), expected.stacks(),
                    id + " stacks");
            helper.assertValueEqual(status.isStun(), expected.stun(), id + " stuns");
            helper.assertValueEqual(status.breakChance(), expected.breaksOnDamage(), id + " breaks on damage");
            helper.assertValueEqual(status.immuneTo().map(Identifier::toString), expected.immuneTo(),
                    id + " immune to");
            helper.assertValueEqual(status.onBosses().map(ContentEffectGameTests::onBosses), expected.onBosses(),
                    id + " on bosses");
            helper.assertValueEqual(status.isSilence(), expected.silence(), id + " silences");
            helper.assertValueEqual(status.damageTaken().map(taken -> new DamageTakenExpectation(taken.share(),
                    taken.hits())), expected.damageTaken(), id + " damage taken");
            helper.assertValueEqual(status.weaponDamage(), expected.weaponDamage(), id + " weapon damage");
            helper.assertValueEqual(status.rageGained(), expected.rageGained(), id + " rage gained");
            helper.assertValueEqual(status.stopsSprint(), expected.noSprint(), id + " stops sprinting");
            // RLM-601: the mob effect tags of ours it is in, from the generated tag files.
            List<String> tags = BuiltInRegistries.MOB_EFFECT.wrapAsHolder(status).tags()
                    .map(tag -> tag.location().toString()).filter(tag -> tag.startsWith(Realmforge.MOD_ID + ":"))
                    .sorted().toList();
            helper.assertValueEqual(tags, expected.tags().stream().sorted().toList(), id + " tags");
            status.onBosses().ifPresent(rule -> helper.assertTrue(
                    rule.immunityEffect().value() instanceof StatusEffect immunity
                            && immunity.blocks(BuiltInRegistries.MOB_EFFECT.wrapAsHolder(status)),
                    id + "'s immunity on bosses blocks it"));
            List<ModifierExpectation> modifiers = new ArrayList<>();
            status.createModifiers(0, (attribute, modifier) -> modifiers.add(new ModifierExpectation(
                    attribute.getRegisteredName(), modifier.id().toString(), modifier.amount(),
                    modifier.operation().getSerializedName(), secondLevelAmount(status, attribute))));
            modifiers.sort(Comparator.comparing(ModifierExpectation::attribute));
            List<ModifierExpectation> wanted = new ArrayList<>(expected.modifiers());
            wanted.sort(Comparator.comparing(ModifierExpectation::attribute));
            helper.assertValueEqual(modifiers, wanted, id + " modifiers");
        }
        helper.succeed();
    }

    /** The amount {@code status} gives {@code attribute} at its second level (amplifier 1). */
    private static double secondLevelAmount(StatusEffect status, Holder<Attribute> attribute) {
        double[] amount = {Double.NaN};
        status.createModifiers(1, (modified, modifier) -> {
            if (modified.equals(attribute)) {
                amount[0] = modifier.amount();
            }
        });
        return amount[0];
    }

    private static OnBossesExpectation onBosses(StatusEffect.OnBosses rule) {
        return new OnBossesExpectation(rule.durationFraction(), rule.immunity().toString(), rule.immunityTicks());
    }

    private static StacksExpectation stacks(StackedDamage stacks) {
        return new StacksExpectation(stacks.school().identifier().toString(), stacks.intervalTicks(),
                stacks.ignoresArmor());
    }

    private static PeriodicExpectation periodic(Periodic periodic) {
        return new PeriodicExpectation(periodic.kind().name().toLowerCase(Locale.ROOT),
                periodic.school().identifier().toString(), periodic.amount(), periodic.spellPower(),
                periodic.intervalTicks());
    }
}
