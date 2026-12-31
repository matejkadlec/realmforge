"""Status effects: ``content/effects/<id>.yaml``, our own ``MobEffect`` registrations (architecture 11.4, C3c, RLM-26).

``MobEffect`` is a static registry, so each effect becomes a generated registration of ``effect/StatusEffect``: its
attribute modifiers, and damage or healing at every interval while it lasts. Spells apply it through
``realmforge:apply_effect``, which remembers who applied it and with which spell (``effect/EffectSources``), for
dispels and its ticks.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.character import CharacterModifierDef, FiniteNumber
from realmforge_tools.schema.common import ContentId, LocalizedText, ResourceId, Seconds, StrictModel
from realmforge_tools.schema.spell_school import HexColor

Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]

# A share its holder keeps of something, in percent: less than all of it.
Share = Annotated[float, Field(ge=0, lt=100, allow_inf_nan=False)]

# What a stun's modifiers bring to a halt (C4): walking and jumping.
STUN_STOPS: tuple[str, ...] = ("minecraft:movement_speed", "minecraft:jump_strength")

# The mob effect tag of every bleed (RLM-601): physical damage over time kept per caster's spell, through armor, as
# Rend's and Deep Wounds'. Code that asks whether a target bleeds reads the tag, so a later bleed only joins it.
BLEEDS_TAG = f"{MOD_ID}:bleeds"
# The rules every effect of BLEEDS_TAG keeps (RLM-539): the school of its stacks' ticks, through armor.
BLEED_SCHOOL = f"{MOD_ID}:physical"

# A tick of damage or healing is a hit or a heal of its own, so a few per second at most.
MIN_INTERVAL_SECONDS = 0.25
MAX_INTERVAL_SECONDS = 10.0


class EffectModifierDef(CharacterModifierDef):
    """An attribute modifier the effect gives while it lasts. The amount is the first level's: vanilla multiplies it
    by the amplifier + 1, so Slowness II (amplifier 1) slows twice as much as Slowness I, unless ``per_amplifier`` (or
    ``per_amplifier_percent``) gives what each level above the first adds, or ``higher_levels_percent`` lists every
    level's own amount, instead (NeoForge's attribute curve). Units follow the stat rules: multiplied operations take ``amount_percent``; ``add_value`` on
    one of our stats takes its unit."""

    per_amplifier: FiniteNumber | None = Field(
        default=None,
        description="Added for every amplifier level above the first, in the amount's units, instead of vanilla's "
        "multiplying the amount by the level.",
    )
    per_amplifier_percent: FiniteNumber | None = Field(
        default=None, description="per_amplifier in percent, for an amount_percent."
    )
    higher_levels_percent: list[FiniteNumber] = Field(
        default_factory=list,
        max_length=20,
        description="The amounts of the levels above the first, in percent, for an amount_percent whose levels follow "
        "no rule (RLM-754; Rallied: amount_percent 10, then [20, 40, 80]). A level above the last keeps the last.",
    )

    @model_validator(mode="after")
    def _per_amplifier(self) -> EffectModifierDef:
        if self.per_amplifier is not None and self.per_amplifier_percent is not None:
            raise ValueError("set at most one of per_amplifier and per_amplifier_percent")
        if self.per_amplifier is not None and self.is_percent:
            raise ValueError("the amount is amount_percent: write its growth as per_amplifier_percent")
        if self.per_amplifier_percent is not None and not self.is_percent:
            raise ValueError("the amount is amount: write its growth as per_amplifier")
        if self.higher_levels_percent and not self.is_percent:
            raise ValueError("higher_levels_percent goes with an amount_percent")
        if self.higher_levels_percent and self.game_per_amplifier is not None:
            raise ValueError("set at most one of higher_levels_percent and a per_amplifier")
        return self

    @property
    def game_per_amplifier(self) -> float | None:
        """What each amplifier level above the first adds, in game units; None for vanilla's multiplication."""
        if self.per_amplifier_percent is not None:
            return self.per_amplifier_percent / 100
        return self.per_amplifier

    @property
    def game_levels(self) -> list[float]:
        """Every level's own amount, in game units; just the first without ``higher_levels_percent``."""
        return [self.game_amount, *(percent / 100 for percent in self.higher_levels_percent)]

    def game_amount_at(self, amplifier: int) -> float:
        """The amount at ``amplifier`` (0 for the first level), as the game gives it."""
        if self.higher_levels_percent:
            return self.game_levels[min(amplifier, len(self.higher_levels_percent))]
        per_amplifier = self.game_per_amplifier
        if per_amplifier is None:
            return self.game_amount * (amplifier + 1)
        return self.game_amount + per_amplifier * amplifier


class PeriodicDef(StrictModel):
    """Damage or healing of a spell school at the end of every interval while the effect lasts (damage or healing
    over time). One tick is (amount + its share of the caster's Spell Power) times (1 + the school's power), scaling
    system C (RLM-534): a damage over time splits its spell's coefficient over its ticks. Each amplifier level adds the
    tick again. The caster's stats count as each tick lands. Ticks never crit."""

    type: Literal["damage", "heal"] = Field(description="damage: a hit of the school; heal: healing.")
    school: ResourceId = Field(description="The spell school, e.g. realmforge:fire.")
    amount: Positive = Field(description="Damage or healing of one tick at the first level (amplifier 0).")
    spell_power_percent: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)] | None = Field(
        default=None,
        description="Share of the caster's Spell Power (points) one tick adds at the first level, in percent (a magic "
        "school only). Without it, Spell Power adds nothing.",
    )
    interval_seconds: Seconds = Field(description="The time between two ticks, from 0.25 to 10 s.")

    @property
    def spell_power_fraction(self) -> float:
        """The share of Spell Power a tick adds, as a fraction; 0 without any."""
        return (self.spell_power_percent or 0) / 100

    @model_validator(mode="after")
    def _interval(self) -> PeriodicDef:
        if not MIN_INTERVAL_SECONDS <= self.interval_seconds <= MAX_INTERVAL_SECONDS:
            raise ValueError(
                f"interval_seconds is from {MIN_INTERVAL_SECONDS:g} to {MAX_INTERVAL_SECONDS:g} seconds"
            )
        return self


class StacksDef(StrictModel):
    """Damage over time that each caster's spell keeps on a target as a stack of its own (RLM-539; Rend and Deep
    Wounds, RLM-601): the
    spell that applies it (``realmforge:damage_over_time``) names how much it deals in all, fixed from the caster's
    stats when it is applied, and its ticks split that evenly. Two spells, or two casters, stack; the same spell from
    the same caster refreshes its stack. The status effect shows while any stack lasts. Ticks never crit, are never
    dodged or blocked, and never knock back."""

    school: ResourceId = Field(description="The spell school of its ticks, e.g. realmforge:physical.")
    interval_seconds: Seconds = Field(description="The time between two ticks, from 0.25 to 10 s.")
    ignores_armor: bool = Field(
        default=False, description="Whether its ticks ignore the target's armor, as bleeds do in WoW."
    )

    @model_validator(mode="after")
    def _interval(self) -> StacksDef:
        if not MIN_INTERVAL_SECONDS <= self.interval_seconds <= MAX_INTERVAL_SECONDS:
            raise ValueError(
                f"interval_seconds is from {MIN_INTERVAL_SECONDS:g} to {MAX_INTERVAL_SECONDS:g} seconds"
            )
        return self


class OnBossesDef(StrictModel):
    """How the effect works on a boss (RLM-615; Matěj, 2026-11-04): shorter, then an immunity, so a boss is never
    stun-locked or kept frozen but its holder's crowd control still counts. Every boss of ``content/bosses/`` follows
    it, on top of its own ``immune_to``."""

    duration_percent: Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)] = Field(
        description="How long it lasts on a boss, in percent of its normal duration (Stunned and Frozen: 50)."
    )
    immunity: ResourceId = Field(
        description="The effect a boss gets when this one ends, one of ours whose immune_to names this effect "
        "(realmforge:stun_immunity)."
    )
    immunity_seconds: Seconds = Field(description="How long that immunity lasts (10 s).")

    @model_validator(mode="after")
    def _immunity_lasts(self) -> OnBossesDef:
        if self.immunity_seconds <= 0:
            raise ValueError("immunity_seconds is above 0")
        return self


class DamageTakenDef(StrictModel):
    """A share of the damage its holder takes (RLM-754), after armor and resistances. With ``hits`` it is a ward
    (Stone Ward): only an attacker's hits that land are lowered and counted, never the ticks of a damage over time nor
    the world's damage, and it ends after the last of them. Without ``hits`` (Petrified) it lowers every damage."""

    percent: Share = Field(
        description="How much of the damage its holder still takes, in percent (Stone Ward and Petrified: 50)."
    )
    hits: Annotated[int, Field(ge=1, le=100)] | None = Field(
        default=None,
        description="The hits it lowers before it ends (Stone Ward: 3); applying it again starts the count again. "
        "Without it, it lowers all damage as long as it lasts.",
    )


class EffectDef(StrictModel):
    """A status effect of ours, ``realmforge:<id>``: harmful, beneficial or neutral, with attribute modifiers, damage
    or healing over time, or both. Its name is the effect's translation, ``effect.realmforge.<id>``, shown in the
    inventory and on the HUD with its icon (a placeholder until the art exists)."""

    id: ContentId
    name: LocalizedText = Field(description="The effect's name, shown with its icon.")
    category: Literal["beneficial", "harmful", "neutral"] = Field(
        description="beneficial: a buff; harmful: a debuff (it can be dispelled as one); neutral: neither."
    )
    color: HexColor = Field(description='Colour of its particles, "#RRGGBB".')
    modifiers: list[EffectModifierDef] = Field(
        default_factory=list, description="Attribute modifiers it gives while it lasts."
    )
    periodic: PeriodicDef | None = Field(
        default=None, description="Damage or healing at the end of every interval while it lasts."
    )
    stacks: StacksDef | None = Field(
        default=None,
        description="Damage over time kept per caster's spell (RLM-539; Rend, Deep Wounds): the spell that applies it "
        "through realmforge:damage_over_time names the damage, fixed when applied. Instead of periodic.",
    )
    tags: list[ResourceId] = Field(
        default_factory=list,
        description=f"Mob effect tags of ours it is in, e.g. [{BLEEDS_TAG}] (RLM-601): code and content that ask "
        f"about a kind of effect (is the target bleeding? a boss's immune_to: [#{BLEEDS_TAG}]) name the tag, so a "
        f"new effect of that kind only joins it. Every effect of {BLEEDS_TAG} is a bleed: stacks of {BLEED_SCHOOL} "
        "damage that ignore armor.",
    )
    look: Literal["ice", "stone"] | None = Field(
        default=None,
        description="How clients draw its holder: ice covers its body in Packed Ice and makes it shiver (Frozen, "
        "RLM-539); stone covers it in stone (Petrified, RLM-754).",
    )
    breaks_on_damage_percent: Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)] | None = Field(
        default=None,
        description="The chance that any damage its holder takes ends it, in percent (Frozen: 50, Matěj, 2026-11-01, "
        "RLM-542). The hit that deals the damage still sees it.",
    )
    immune_to: ResourceId | None = Field(
        default=None,
        description="An effect its holder never takes while it lasts (RLM-615: Stun Immunity's realmforge:stunned). "
        "An immunity needs no modifiers.",
    )
    on_bosses: OnBossesDef | None = Field(
        default=None,
        description="Shorter on a boss, then an immunity to it there (RLM-615: Stunned and Frozen, 50 % and 10 s).",
    )
    stun: bool = Field(
        default=False,
        description="A stun (C4): its holder neither attacks nor casts, a mob's AI stands still, and a cast in "
        "progress is interrupted. Harmful only; its modifiers stop movement (movement_speed and jump_strength at "
        "-100 % add_multiplied_total).",
    )

    silence: bool = Field(
        default=False,
        description="A silence (RLM-754; Silenced): its holder casts no spell, and a cast in progress is "
        "interrupted; weapons, food and potions still work. Harmful only.",
    )
    damage_taken: DamageTakenDef | None = Field(
        default=None,
        description="Its holder takes only a share of the damage, of a number of hits or of all of it (RLM-754; "
        "Stone Ward, Petrified).",
    )
    disarm: bool = Field(
        default=False,
        description="A disarm (RLM-754; Disarmed): its holder's weapons do nothing. Its melee attacks land nothing, "
        "and it neither draws, loads, fires, throws nor raises a weapon; spells, physical ones too, shields, food and "
        "potions still work. Harmful only.",
    )
    rage_gained_percent: Share | None = Field(
        default=None,
        description="The share of the rage it would gain that its holder gains, in percent (RLM-754; Dampened: 50). "
        "Harmful only. Mana regeneration is a stat: lower it with a modifier.",
    )
    no_sprint: bool = Field(
        default=False,
        description="Its holder cannot sprint (RLM-754; Weight of Stone). Harmful only.",
    )

    @model_validator(mode="after")
    def _does_something(self) -> EffectDef:
        if not (
            self.modifiers
            or self.periodic is not None
            or self.stacks is not None
            or self.immune_to is not None
            or self.silence
            or self.damage_taken is not None
            or self.disarm
            or self.rage_gained_percent is not None
            or self.no_sprint
        ):
            raise ValueError(
                "an effect gives modifiers, periodic damage or healing, stacks, an immunity or one of the rules "
                "silence, damage_taken, disarm, rage_gained_percent and no_sprint"
            )
        hindrances = {
            "silence": self.silence,
            "disarm": self.disarm,
            "rage_gained_percent": self.rage_gained_percent is not None,
            "no_sprint": self.no_sprint,
        }
        hindering = [name for name, given in hindrances.items() if given]
        if hindering and self.category != "harmful":
            raise ValueError(f"{', '.join(hindering)}: it hinders its holder, so the effect is harmful")
        if self.immune_to is not None and self.category == "harmful":
            raise ValueError("an immunity protects its holder, so it is beneficial or neutral")
        if self.periodic is not None and self.stacks is not None:
            raise ValueError("an effect's ticks come from periodic or from stacks, not both")
        if self.stacks is not None and self.category != "harmful":
            raise ValueError("stacks deal damage over time, so the effect is harmful")
        if self.stun:
            if self.category != "harmful":
                raise ValueError("a stun is harmful")
            stopped = {
                modifier.attribute
                for modifier in self.modifiers
                if modifier.operation == "add_multiplied_total" and modifier.amount_percent == -100
            }
            missing = sorted(set(STUN_STOPS) - stopped)
            if missing:
                raise ValueError(
                    f"a stun stops movement: give it {', '.join(missing)} at amount_percent -100, "
                    "add_multiplied_total"
                )
        foreign = sorted(tag for tag in self.tags if not tag.startswith(f"{MOD_ID}:"))
        if foreign:
            raise ValueError(f"tags are ours, {MOD_ID}:<name>: {', '.join(foreign)}")
        repeated_tags = sorted({tag for tag in self.tags if self.tags.count(tag) > 1})
        if repeated_tags:
            raise ValueError(f"a tag is named once: {', '.join(repeated_tags)}")
        if BLEEDS_TAG in self.tags and (
            self.stacks is None or self.stacks.school != BLEED_SCHOOL or not self.stacks.ignores_armor
        ):
            raise ValueError(
                f"an effect of {BLEEDS_TAG} is a bleed (RLM-539, RLM-601): stacks of {BLEED_SCHOOL} damage with "
                "ignores_armor: true"
            )
        attributes = [modifier.attribute for modifier in self.modifiers]
        repeated = sorted({attribute for attribute in attributes if attributes.count(attribute) > 1})
        if repeated:
            # MobEffect keeps one modifier per attribute: a second one would replace the first.
            raise ValueError(f"one modifier per attribute: {', '.join(repeated)}")
        return self


def effect_id(effect: str) -> str:
    """The full id of an effect in ``content/effects/``: ``realmforge:<id>``."""
    return f"{MOD_ID}:{effect}"


def effect_description_id(effect: str) -> str:
    """The effect's translation key, ``effect.realmforge.<id>`` (``MobEffect#getDescriptionId``)."""
    return f"effect.{MOD_ID}.{effect}"


def modifier_id(effect: str, attribute: str) -> str:
    """The id of an effect's modifier on ``attribute``: ``realmforge:effect.<effect>.<namespace>.<path>``."""
    namespace, path = attribute.split(":", 1)
    return f"{MOD_ID}:effect.{effect}.{namespace}.{path.replace('/', '.')}"
