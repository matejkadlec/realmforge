"""Status effects: the ``MobEffect`` registrations, icons (drawn ones from effect_icons.py, placeholders otherwise), the
mob effect tags they are in (``data/<ns>/tags/mob_effect/<path>.json``, RLM-601: ``realmforge:bleeds``) and the QA
mod's expectations (the names: the lang files, lang.py)."""

from __future__ import annotations

import math
from pathlib import Path

from realmforge_tools.art import approved
from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate.datapack import seconds_to_ticks
from realmforge_tools.generate.effect_icons import drawn_icon
from realmforge_tools.generate.javagen import constant_name, header, java_file_path, string_literal
from realmforge_tools.generate.textures import placeholder_effect_icon
from realmforge_tools.project import JAVA_PACKAGE, MOD_ID, QA_JAVA_PACKAGE, RepoPaths
from realmforge_tools.schema.common import LocalizedText
from realmforge_tools.schema.effect import EffectDef, EffectModifierDef, effect_description_id, modifier_id

GENERATED_PACKAGE = f"{JAVA_PACKAGE}.generated"
QA_GENERATED_PACKAGE = f"{QA_JAVA_PACKAGE}.generated"
SOURCES = "content/effects/"

# The looks whose holder is drawn in a texture of ours (client/render/FrozenLook), with the flat colour it has until its
# art exists (art/textures/cover/). Frozen's ice is vanilla's own Packed Ice, referenced in place.
COVER_LOOKS = {"stone": (135, 135, 140, 255)}

# YAML category -> vanilla's MobEffectCategory constant.
_CATEGORIES = {"beneficial": "BENEFICIAL", "harmful": "HARMFUL", "neutral": "NEUTRAL"}
# Vanilla's AttributeModifier.Operation constants, by serialized name.
_OPERATIONS = {
    "add_value": "ADD_VALUE",
    "add_multiplied_base": "ADD_MULTIPLIED_BASE",
    "add_multiplied_total": "ADD_MULTIPLIED_TOTAL",
}


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    icons = paths.mod_generated / "resources" / "assets" / MOD_ID / "textures" / "mob_effect"
    files = {
        java_file_path(paths.mod_generated / "java", GENERATED_PACKAGE, "GeneratedEffects"): _registrations(
            content
        ),
        java_file_path(paths.qa_generated / "java", QA_GENERATED_PACKAGE, "GeneratedEffectExpectations"): (
            _expectations(content)
        ),
    }
    for look in COVER_LOOKS:
        if any(entry.model.look == look for entry in content.effects):
            files[icons.parent / "entity" / "cover" / f"{look}.png"] = approved.placeholder_or_approved(
                paths,
                approved.COVER,
                look,
                approved.solid(approved.COVER_SIZE, approved.COVER_SIZE, COVER_LOOKS[look]),
            )
    for entry in content.effects:
        effect = entry.model
        # Approved art first (art/textures/effect/, RLM-642), then a drawn icon, then the placeholder disc.
        drawn = approved.texture(paths, approved.EFFECT, effect.id) or drawn_icon(effect.id)
        files[icons / f"{effect.id}.png"] = (
            drawn if drawn is not None else placeholder_effect_icon(_rgb(effect.color), effect.category)
        )
    members: dict[str, list[str]] = {}
    for entry in content.effects:
        for tag in entry.model.tags:
            members.setdefault(tag, []).append(f"{MOD_ID}:{entry.model.id}")
    for tag, effects in members.items():
        namespace, path = tag.split(":", 1)
        file = paths.mod_generated / "resources" / "data" / namespace / "tags" / "mob_effect" / f"{path}.json"
        files[file] = dump_json({"values": sorted(effects)})
    return files


def translations(content: Content) -> dict[str, LocalizedText]:
    """Every effect's name, by its translation key ``effect.realmforge.<id>``."""
    return {effect_description_id(entry.model.id): entry.model.name for entry in content.effects}


def _rgb(color: str) -> int:
    return int(color.removeprefix("#"), 16)


def _double(value: float) -> str:
    """A Java double literal; repr() gives the shortest text that reads back as the same double."""
    if not math.isfinite(value):
        raise ValueError(f"{value} has no Java double literal; validation should have refused the content")
    return repr(float(value))


def _hex(color: str) -> str:
    return "0x" + color.removeprefix("#").upper()


def _comment(effect: EffectDef) -> str:
    english = effect.name.en_us.replace("*/", "*&#47;").replace("@", "&#64;")
    return f'{effect.category}, "{english}"'


def _periodic(effect: EffectDef) -> str:
    periodic = effect.periodic
    if periodic is None:
        return "Optional.empty()"
    return (
        f"Optional.of(Periodic.{periodic.type}({string_literal(periodic.school)}, {_double(periodic.amount)}, "
        f"{_double(periodic.spell_power_fraction)}, {seconds_to_ticks(periodic.interval_seconds)}))"
    )


def _growth(modifier: EffectModifierDef) -> str:
    """The arguments after the operation: what a level adds, every level's own amount, or none for vanilla's way."""
    if modifier.higher_levels_percent:
        return f", new double[] {{{', '.join(_double(amount) for amount in modifier.game_levels)}}}"
    return "" if modifier.game_per_amplifier is None else f", {_double(modifier.game_per_amplifier)}"


def _registration(effect: EffectDef) -> str:
    modifiers = "".join(
        f"\n                    .modifier({string_literal(modifier.attribute)}, "
        f"{string_literal(modifier_id(effect.id, modifier.attribute))}, {_double(modifier.game_amount)}, "
        f"AttributeModifier.Operation.{_OPERATIONS[modifier.operation]}{_growth(modifier)})"
        for modifier in effect.modifiers
    )
    stun = "\n                    .stuns()" if effect.stun else ""
    if effect.look is not None:
        stun += f"\n                    .looks(StatusEffect.Look.{effect.look.upper()})"
    if effect.breaks_on_damage_percent is not None:
        stun += f"\n                    .breaksOnDamage({_double(effect.breaks_on_damage_percent / 100)})"
    if effect.immune_to is not None:
        stun += f"\n                    .immuneTo({string_literal(effect.immune_to)})"
    if effect.silence:
        stun += "\n                    .silences()"
    if effect.damage_taken is not None:
        taken = effect.damage_taken
        stun += f"\n                    .damageTaken({_double(taken.percent / 100)}, {taken.hits or 0})"
    if effect.disarm:
        stun += "\n                    .disarms()"
    if effect.rage_gained_percent is not None:
        stun += f"\n                    .rageGained({_double(effect.rage_gained_percent / 100)})"
    if effect.no_sprint:
        stun += "\n                    .noSprint()"
    on_bosses = effect.on_bosses
    if on_bosses is not None:
        stun += (
            f"\n                    .onBosses({_double(on_bosses.duration_percent / 100)}, "
            f"{string_literal(on_bosses.immunity)}, {seconds_to_ticks(on_bosses.immunity_seconds)})"
        )
    stacks = effect.stacks
    if stacks is not None:
        stun += (
            f"\n                    .stacks({string_literal(stacks.school)}, "
            f"{seconds_to_ticks(stacks.interval_seconds)}, {'true' if stacks.ignores_armor else 'false'})"
        )
    return (
        f"() -> new StatusEffect(MobEffectCategory.{_CATEGORIES[effect.category]}, {_hex(effect.color)},\n"
        f"                    {_periodic(effect)}){stun}{modifiers}"
    )


def _registrations(content: Content) -> bytes:
    fields = "".join(
        f"    /** {{@code {MOD_ID}:{entry.model.id}}} from {{@code {entry.source}}}: {_comment(entry.model)}. */\n"
        f"    public static final DeferredHolder<MobEffect, MobEffect> {constant_name(entry.model.id)} =\n"
        f"            EFFECTS.register({string_literal(entry.model.id)}, {_registration(entry.model)});\n"
        "\n"
        for entry in content.effects
    )
    every = ", ".join(constant_name(entry.model.id) for entry in content.effects)
    source = (
        header(Path(__file__), SOURCES) + f"package {GENERATED_PACKAGE};\n"
        "\n"
        f"import {JAVA_PACKAGE}.Realmforge;\n"
        f"import {JAVA_PACKAGE}.effect.Periodic;\n"
        f"import {JAVA_PACKAGE}.effect.StatusEffect;\n"
        "import java.util.List;\n"
        "import java.util.Optional;\n"
        "import net.minecraft.core.registries.Registries;\n"
        "import net.minecraft.world.effect.MobEffect;\n"
        "import net.minecraft.world.effect.MobEffectCategory;\n"
        "import net.minecraft.world.entity.ai.attributes.AttributeModifier;\n"
        "import net.neoforged.bus.api.IEventBus;\n"
        "import net.neoforged.neoforge.registries.DeferredHolder;\n"
        "import net.neoforged.neoforge.registries.DeferredRegister;\n"
        "\n"
        "/**\n"
        " * Status effects generated from {@code content/effects/} (architecture 11.4): attribute modifiers, damage or\n"
        " * healing over time ({@link Periodic}), damage over time kept per caster's spell (stacks), stuns,\n"
        " * immunities, their rules on bosses, silences and shares of damage and rage (RLM-754). NeoForge registers attributes before status effects, so a\n"
        " * modifier finds its attribute, ours included, when its effect is built.\n"
        " */\n"
        "public final class GeneratedEffects {\n"
        "    public static final DeferredRegister<MobEffect> EFFECTS =\n"
        "            DeferredRegister.create(Registries.MOB_EFFECT, Realmforge.MOD_ID);\n"
        "\n" + fields + "    /** Every effect above, in id order. */\n"
        f"    public static final List<DeferredHolder<MobEffect, MobEffect>> ALL = List.of({every});\n"
        "\n"
        "    private GeneratedEffects() {\n"
        "    }\n"
        "\n"
        "    /** Registers the effects. Call once from the mod constructor. */\n"
        "    public static void register(IEventBus modEventBus) {\n"
        "        EFFECTS.register(modEventBus);\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _expectation(effect: EffectDef) -> str:
    modifiers = ", ".join(
        f"new ModifierExpectation({string_literal(modifier.attribute)}, "
        f"{string_literal(modifier_id(effect.id, modifier.attribute))}, {_double(modifier.game_amount)}, "
        f"{string_literal(modifier.operation)}, {_double(modifier.game_amount_at(1))})"
        for modifier in effect.modifiers
    )
    stacks = effect.stacks
    stacks_expectation = (
        f"Optional.of(new StacksExpectation({string_literal(stacks.school)}, "
        f"{seconds_to_ticks(stacks.interval_seconds)}, {'true' if stacks.ignores_armor else 'false'}))"
        if stacks is not None
        else "Optional.empty()"
    )
    periodic = effect.periodic
    periodic_expectation = (
        f"Optional.of(new PeriodicExpectation({string_literal(periodic.type)}, {string_literal(periodic.school)}, "
        f"{_double(periodic.amount)}, {_double(periodic.spell_power_fraction)}, "
        f"{seconds_to_ticks(periodic.interval_seconds)}))"
        if periodic is not None
        else "Optional.empty()"
    )
    on_bosses = effect.on_bosses
    on_bosses_expectation = (
        f"Optional.of(new OnBossesExpectation({_double(on_bosses.duration_percent / 100)}, "
        f"{string_literal(on_bosses.immunity)}, {seconds_to_ticks(on_bosses.immunity_seconds)}))"
        if on_bosses is not None
        else "Optional.empty()"
    )
    taken = effect.damage_taken
    taken_expectation = (
        f"Optional.of(new DamageTakenExpectation({_double(taken.percent / 100)}, {taken.hits or 0}))"
        if taken is not None
        else "Optional.empty()"
    )
    rage = 100 if effect.rage_gained_percent is None else effect.rage_gained_percent
    immune_to = f"Optional.of({string_literal(effect.immune_to)})" if effect.immune_to else "Optional.empty()"
    tags = ", ".join(string_literal(tag) for tag in effect.tags)
    return (
        "            new EffectExpectation(\n"
        f"                    {string_literal(f'{MOD_ID}:{effect.id}')},\n"
        f"                    {string_literal(effect_description_id(effect.id))},\n"
        f"                    {string_literal(effect.category)},\n"
        f"                    {_hex(effect.color)},\n"
        f"                    List.of({modifiers}),\n"
        f"                    {periodic_expectation},\n"
        f"                    {stacks_expectation},\n"
        f"                    {'true' if effect.stun else 'false'},\n"
        f"                    {_double((effect.breaks_on_damage_percent or 0) / 100)},\n"
        f"                    {immune_to},\n"
        f"                    {on_bosses_expectation},\n"
        f"                    {'true' if effect.silence else 'false'},\n"
        f"                    {taken_expectation},\n"
        f"                    {'true' if effect.disarm else 'false'},\n"
        f"                    {_double(rage / 100)},\n"
        f"                    {'true' if effect.no_sprint else 'false'},\n"
        f"                    List.of({tags}))"
    )


def _expectations(content: Content) -> bytes:
    rows = [_expectation(entry.model) for entry in content.effects]
    effects = "List.of(\n" + ",\n".join(rows) + ")" if rows else "List.of()"
    source = (
        header(Path(__file__), SOURCES) + f"package {QA_GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "import java.util.Optional;\n"
        "\n"
        "/**\n"
        " * What {@code content/effects/} says about every status effect, so GameTests can check that the game agrees.\n"
        " * Ids are full resource locations, e.g. {@code realmforge:test_burning}; numbers are in game units (ticks,\n"
        " * fractions).\n"
        " */\n"
        "public final class GeneratedEffectExpectations {\n"
        "    /**\n"
        "     * An attribute modifier at the first level (amplifier 0), and its amount at the second (amplifier 1): vanilla\n"
        "     * multiplies it by the amplifier + 1, a per-amplifier growth adds its step instead.\n"
        "     */\n"
        "    public record ModifierExpectation(String attribute, String id, double amount, String operation,\n"
        "            double secondLevelAmount) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * Damage or healing over time: one tick's amount and its share of the caster's Spell Power at the first level,\n"
        "     * every {@code intervalTicks}.\n"
        "     */\n"
        "    public record PeriodicExpectation(String type, String school, double amount, double spellPower,\n"
        "            int intervalTicks) {\n"
        "    }\n"
        "\n"
        "    /** Damage over time kept per caster's spell (RLM-539): the school of its ticks, their interval, armor. */\n"
        "    public record StacksExpectation(String school, int intervalTicks, boolean ignoresArmor) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * How it works on a boss (RLM-615): the share of its duration it lasts there, and the immunity a boss gets for\n"
        "     * {@code immunityTicks} when it ends.\n"
        "     */\n"
        "    public record OnBossesExpectation(double durationFraction, String immunity, int immunityTicks) {\n"
        "    }\n"
        "\n"
        "    /** The share of its damage a hit deals the holder (RLM-754), for {@code hits} hits, 0 for all damage. */\n"
        "    public record DamageTakenExpectation(double share, int hits) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * Expected state of one effect: its category, particle colour (RGB), modifiers, periodic ticks, stacks,\n"
        "     * whether it stuns, the chance that damage ends it (a fraction, 0 for none), the effect its holder is immune\n"
        "     * to, how it works on a boss, whether it silences, the damage its holder takes, whether it disarms, the\n"
        "     * share of its rage gained (1 for all), whether it stops sprinting (RLM-754), and the mob effect tags\n"
        "     * it is in (RLM-601).\n"
        "     */\n"
        "    public record EffectExpectation(String id, String descriptionId, String category, int color,\n"
        "            List<ModifierExpectation> modifiers, Optional<PeriodicExpectation> periodic,\n"
        "            Optional<StacksExpectation> stacks, boolean stun, double breaksOnDamage, Optional<String> immuneTo,\n"
        "            Optional<OnBossesExpectation> onBosses, boolean silence,\n"
        "            Optional<DamageTakenExpectation> damageTaken, boolean disarm, double rageGained,\n"
        "            boolean noSprint, List<String> tags) {\n"
        "    }\n"
        "\n"
        f"    public static final List<EffectExpectation> EFFECTS = {effects};\n"
        "\n"
        "    private GeneratedEffectExpectations() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")
