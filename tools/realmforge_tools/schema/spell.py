"""Spells: ``content/spells/<id>.yaml``, the datapack registry ``realmforge:spell`` (architecture 5.2, 6.4, 11).

One engine casts them for players, mobs and bosses (C3a). The first part (C3a-1, RLM-209) has instant casts, the
``damage`` and ``heal`` effect types and the ``self``, ``enemy`` and ``ally`` targeting types; the second (C3a-2,
RLM-210) adds cast times and channels; the third (C3a-3, RLM-211) the spell entities (``projectile``, ``area``), the
status effect, movement and knockback effect types and the ``ground_point`` and ``direction`` targeting types; the
fourth (C3a-4, RLM-212) the NPC targeting types ``current_target``, ``random_player`` and ``farthest_player``. The spell
bar and its tooltips (C3b, RLM-25) add the name and the description, whose numbers come from data through
placeholders (architecture 6.3); our own status effects (C3c, RLM-26) add damage and healing over time. Spell
aiming (RLM-344, RLM-346) lets a projectile fly without a lifetime and a ground point clamp to its range. The class
kits (C4, RLM-27) add what a cast needs in hand (``requires``, RLM-499), the per-rank armor shred, spell penetration
and crit chance of a hit, status effects that last longer and grow stronger with the rank, ``cleanse``, spells cast
while stunned, and the rule that a player's channel ticks every 0.5 s (RLM-518). The Arms Warrior's tree (RLM-543) adds
``charge``, ``gain_resource``, a heal of a share of max health on the caster, a refund on a kill, a target distance
that grows per rank, and a proc's damage over time from the hit that fired it. The Frost Mage's rebalance (RLM-572)
adds a cooldown per rank, a channel's cost up front, a channel whose waves Cast Time Reduction multiplies instead of
shortening it, and a proc's effect that lasts longer per rank. The first bosses with adds (RLM-321) add ``summon``
(RLM-818).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.character import CharacterModifierDef, ResourceType
from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    ResourceId,
    Seconds,
    SignedSeconds,
    StrictModel,
)
from realmforge_tools.schema.spell_school import HexColor
from realmforge_tools.schema.stat_rule import Role

FiniteNumber = Annotated[float, Field(allow_inf_nan=False)]
NonNegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Percent = Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)]

# Vanilla's line of sight check (LivingEntity#hasLineOfSight) fails beyond 128 blocks, so no range may exceed it.
MAX_RANGE = 128.0
# Half a second, as in WoW, so instant spells cannot be spammed (Matěj, 2026-10-19, RLM-25; it replaced research
# SP-11's second). Every spell is on it, physical abilities too (Matěj, 2026-10-24): a spell may change its length,
# never switch it off.
DEFAULT_GLOBAL_COOLDOWN = 0.5
MAX_SPELL_LEVEL = 100

# What a spell's numbers grow with (Matěj, 2026-10-15): spell power for magic, attack damage for physical abilities.
# Off-class stats do nothing for a class's abilities, so a spell's school decides which one it may name.
ScalesWith = Literal["spell_power", "attack_damage"]
SCALING_OF_KIND: dict[str, str] = {"magic": "spell_power", "physical": "attack_damage"}

# Combat effects keep their own short time scale (research SP-8: most last 4-10 s, none beyond 30 s in CTE2).
MAX_EFFECT_SECONDS = 60.0
# A status effect a spell applies may be a long buff (Matěj, 2026-11-03: Battle Shout's 600 s): at most 10 minutes.
MAX_APPLY_EFFECT_SECONDS = 600.0
MAX_AMPLIFIER = 9
MAX_PROJECTILE_SPEED = 100.0
# How long an instant spell's animation plays and blocks its caster's melee, in ticks (RLM-641): SpellCast.PUSH_TICKS.
INSTANT_ANIMATION_TICKS = 10
MAX_PROJECTILE_SIZE = 4.0
MAX_PROJECTILE_LIFETIME = 10.0
MAX_AREA_RADIUS = 16.0
MAX_AREA_DURATION = 60.0
MAX_STRENGTH = 5.0
# A dash's upward speed, in blocks per tick (RLM-805).
MAX_DASH_LIFT = 2.0
# Every channel a player casts ticks every half second (Matěj, 2026-10-29, RLM-518: more, smaller hits beat fewer,
# bigger ones). Mob and boss spells keep their own pace for now (Astone's Quake slams every 0.75 s), and so does a
# channel whose waves Cast Time Reduction multiplies (Matěj, 2026-11-01, RLM-572: Blizzard's wave a second).
PLAYER_CHANNEL_INTERVAL = 0.5
# A bolt's splash (RLM-399): within about a block of its target, at most 4.
MAX_SPLASH_RADIUS = 4.0
# A cone in front of the caster (RLM-542: Cone of Cold's 5 blocks): at most as far as an area's radius.
MAX_CONE_RANGE = 16.0
# What a window or an internal cooldown lasts at most: a minute.
MAX_WINDOW_SECONDS = 60.0
# A charge's speed (RLM-543: Charge's 24 blocks a second, about WoW's): at most 3 blocks a tick.
MAX_CHARGE_SPEED = 60.0
# A lunge (RLM-932): a mob's rush or leap along a fixed line, as fast as a charge at most; its line is cut at 24 blocks.
MAX_LUNGE_BLOCKS = 24.0
MAX_LUNGE_LIFT = 8.0
# A summon (RLM-818): how many mobs a cast brings, how far from its target they appear, how many one caster may have
# alive, and how long they stay at most (ten minutes; without a lifetime, as long as their caster is there).
MAX_SUMMON_COUNT = 8
MIN_SUMMON_RADIUS = 1.0
MAX_SUMMON_RADIUS = 16.0
MAX_SUMMONS_ALIVE = 16
MAX_SUMMON_LIFETIME = 600.0
MIN_BLINK_RADIUS = 2.0
MAX_BLINK_RADIUS = 32.0
MAX_BLINK_MIN_DISTANCE = 16.0

# What a player's cast needs in hand (RLM-499); mobs and bosses cast without it. melee_weapon: an item of
# realmforge:melee_weapons in the main hand; shield: a shield (c:tools/shield) in either hand; ranged_weapon (RLM-805):
# an item of realmforge:ranged_weapons, a bow or a crossbow, in the main hand.
Requirement = Literal["melee_weapon", "shield", "ranged_weapon"]

DAMAGE = f"{MOD_ID}:damage"
HEAL = f"{MOD_ID}:heal"
APPLY_EFFECT = f"{MOD_ID}:apply_effect"
REMOVE_EFFECT = f"{MOD_ID}:remove_effect"
CLEANSE = f"{MOD_ID}:cleanse"
KNOCKBACK = f"{MOD_ID}:knockback"
PROJECTILE = f"{MOD_ID}:projectile"
# The trajectory of a projectile that names none (content/spell_trajectories/straight.yaml).
STRAIGHT = f"{MOD_ID}:straight"
DAMAGE_OVER_TIME = f"{MOD_ID}:damage_over_time"
MELEE = f"{MOD_ID}:melee"
AREA = f"{MOD_ID}:area"
TELEPORT = f"{MOD_ID}:teleport"
DASH = f"{MOD_ID}:dash"
CONE = f"{MOD_ID}:cone"
CHARGE = f"{MOD_ID}:charge"
LUNGE = f"{MOD_ID}:lunge"
GAIN_RESOURCE = f"{MOD_ID}:gain_resource"
SUMMON = f"{MOD_ID}:summon"
BLINK = f"{MOD_ID}:blink"
SELF = f"{MOD_ID}:self"
ENEMY = f"{MOD_ID}:enemy"
ALLY = f"{MOD_ID}:ally"
GROUND_POINT = f"{MOD_ID}:ground_point"
DIRECTION = f"{MOD_ID}:direction"
CURRENT_TARGET = f"{MOD_ID}:current_target"
RANDOM_PLAYER = f"{MOD_ID}:random_player"
FARTHEST_PLAYER = f"{MOD_ID}:farthest_player"
# The targeting types a mob or boss chooses its target with: only npc_only spells use them (architecture 11.2).
NPC_TARGETING: tuple[str, ...] = (CURRENT_TARGET, RANDOM_PLAYER, FARTHEST_PLAYER)

# The placeholders a description may name, filled in the game from the spell's data at the player's spell level and
# with their current stats (spell/SpellText; architecture 6.3: numbers come from data, never from prose):
# - damage, heal: the first damage or heal effect (a projectile's or an area's included), raised by spell power and the
#   school's power as the hit or heal would be, before the target's resistance and without a crit;
# - duration: the first apply_effect's duration in seconds;
# - periodic, periodic_total, interval: one tick, every tick and the time between two ticks of that effect's damage or
#   healing over time (one of ours with periodic), raised by the caster's stats as its ticks are;
# - against_damage: the first damage effect's damage against a target with its against_effect's status effect
#   (RLM-542: Ice Lance against a Frozen target), as damage reads;
# - radius: the first area's radius in blocks, or with no area the first cone's range, or the first charge's landing
#   radius;
# - armor_shred, penetration: the first damage effect's extra armor shred and spell penetration, in percent;
# - crit_chance: the spell's bonus crit chance, in percent;
# - bonus: the one attribute modifier of the first apply_effect's status effect at its strength, in percent for a
#   multiplied operation and in the attribute's points otherwise; bonus_<attribute>, e.g. {bonus_attack_speed}, its
#   modifier on that attribute (by the id's path) when it has several (RLM-543: Battle Shout's two);
# - dot_damage, dot_duration: the first damage_over_time's damage over its whole duration, raised by the school's
#   power as its ticks are, and its duration in seconds (RLM-543: Rend's bleed);
# - max_health_heal: the first heal's share of max health, in percent (RLM-543: Victory Rush);
# - resource_gain: the first gain_resource's amount (RLM-543: Charge's rage);
# - min_range, range: the target_distance's nearest and farthest blocks, range a targeted spell's range without one;
# - window: how long the spell's window stays open, in seconds; health_below: its target health condition, in percent;
# - extra_cost, extra_damage: the most extra resource the cost spends and the damage each point adds, in percent;
# - refund, refund_rank: what a kill refunds and from which rank (RLM-543: Execute);
# - ticks: how many times a channel runs its effects for the player's Cast Time Reduction (RLM-572: Blizzard's waves,
#   round(8 * (1 + CTR)) for a channel whose waves it multiplies).
# Every number is the one at the player's spell level (rank).
PLACEHOLDERS: tuple[str, ...] = (
    "damage",
    "against_damage",
    "heal",
    "duration",
    "periodic",
    "periodic_total",
    "interval",
    "radius",
    "armor_shred",
    "penetration",
    "crit_chance",
    "bonus",
    "dot_damage",
    "dot_duration",
    "max_health_heal",
    "resource_gain",
    "min_range",
    "range",
    "window",
    "health_below",
    "extra_cost",
    "extra_damage",
    "refund",
    "refund_rank",
    "ticks",
)
PERIODIC_PLACEHOLDERS: frozenset[str] = frozenset({"periodic", "periodic_total", "interval"})
# {bonus_<attribute>}: the first applied status effect's modifier on the attribute with that path (RLM-543).
ATTRIBUTE_BONUS = re.compile(r"bonus_([a-z_]+)")
# The placeholders a passive spell's description may name (RLM-541), each at the player's rank; the next rank's tooltip
# line reads them at that rank:
# - bonus: the passive's first modifier, in percent for a multiplied operation, in the attribute's unit otherwise;
# - spell_damage: its first spell damage bonus, in percent;
# - crit_chance: its crit chance against the condition, in percent;
# - block_cooldown, block_cooldown_rank: how much shorter a two-handed block's cooldown is, in seconds, and from which
#   rank;
# - splash_radius, splash_radius_rank: how many blocks its first splash bonus adds to a bolt's splash, and from which
#   rank (RLM-542: Improved Frostbolt);
# - proc_chance, proc_duration, proc_cooldown: its first proc's chance in percent, how long the effect or the damage
#   over time it gives lasts and its internal cooldown on each target, in seconds (RLM-542: Frostbite);
# - proc_damage: its first proc's damage over time, as a share of the hit that fired it, in percent (RLM-543: Deep
#   Wounds).
PASSIVE_PLACEHOLDERS: tuple[str, ...] = (
    "bonus",
    "spell_damage",
    "crit_chance",
    "block_cooldown",
    "block_cooldown_rank",
    "splash_radius",
    "splash_radius_rank",
    "proc_chance",
    "proc_duration",
    "proc_cooldown",
    "proc_damage",
)
_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")


class _LeveledAmount(StrictModel):
    """An amount at spell level 1 that grows by ``per_level`` for every level above it (research SP-9)."""

    amount: NonNegative = Field(description="The amount at spell level 1.")
    per_level: NonNegative = Field(default=0, description="Added for every spell level above 1.")

    def amount_at(self, level: int) -> float:
        return self.amount + self.per_level * (level - 1)


class _ScaledAmount(_LeveledAmount):
    """An amount that adds a share of the caster's power, the coefficient, growing per rank like the amount (scaling
    system C, Matěj, 2026-10-30, RLM-534): (amount + coefficient times power) times (1 + the school's power +
    passives). The power is Spell Power for a spell that scales with spell_power and Attack Damage for one that scales
    with attack_damage, so an effect names the coefficient of its spell's power only."""

    attack_damage_percent: NonNegative | None = Field(
        default=None,
        description="Share of the caster's attack damage added to the amount at spell level 1 (100 adds all of it). "
        "Required for the damage of spells that scale with attack_damage, refused for spells that scale with "
        "spell_power.",
    )
    attack_damage_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to attack_damage_percent for every spell level above 1."
    )
    spell_power_percent: NonNegative | None = Field(
        default=None,
        description="Share of the caster's Spell Power (points) added to the amount at spell level 1 (100 adds all "
        "of it). Only for spells that scale with spell_power; without it, Spell Power adds nothing.",
    )
    spell_power_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to spell_power_percent for every spell level above 1."
    )

    @model_validator(mode="after")
    def _coefficient_growth_needs_base(self) -> _ScaledAmount:
        for name in ("attack_damage", "spell_power"):
            if (
                getattr(self, f"{name}_per_level_percent") is not None
                and getattr(self, f"{name}_percent") is None
            ):
                raise ValueError(f"{name}_per_level_percent grows {name}_percent: set it too")
        return self

    def attack_damage_at(self, level: int) -> float:
        """The share of attack damage added at ``level``, in percent; 0 without any."""
        return _leveled_percent(self.attack_damage_percent, self.attack_damage_per_level_percent, level)

    def spell_power_at(self, level: int) -> float:
        """The share of Spell Power added at ``level``, in percent; 0 without any."""
        return _leveled_percent(self.spell_power_percent, self.spell_power_per_level_percent, level)


class AgainstEffectDef(StrictModel):
    """More damage against a target that has a status effect (RLM-540: Ice Lance against a Frozen target), growing per
    rank (RLM-542: Ice Lance's x 2 to x 3)."""

    effect: ResourceId = Field(description="The status effect the target has, e.g. realmforge:frozen.")
    damage_percent: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)] = Field(
        description="How much more damage the hit deals then at spell level 1, in percent: 200 triples it."
    )
    damage_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to damage_percent for every spell level above 1."
    )

    def damage_at(self, level: int) -> float:
        """How much more damage at ``level``, in percent."""
        return _leveled_percent(self.damage_percent, self.damage_per_level_percent, level)


class DamageEffectDef(_ScaledAmount):
    """Damage of the spell's school to each target: its amount plus its coefficient of the caster's power (Spell
    Power for magic, Attack Damage for a physical ability), then times (1 + the school's power + passives) in the damage
    pipeline (architecture 9.1). The hit can crit as the spell's ``crit`` says."""

    type: Literal["realmforge:damage"]
    armor_shred_percent: Percent | None = Field(
        default=None,
        description="Armor shred this hit adds to the caster's own, in percent at spell level 1: the share of the "
        "target's armor (after armor pierce) the hit ignores. Only a school that armor stops (physical).",
    )
    armor_shred_per_level_percent: Percent | None = Field(
        default=None, description="Added to armor_shred_percent for every spell level above 1."
    )
    penetration_percent: Percent | None = Field(
        default=None,
        description="Spell penetration, in percent at spell level 1: the share of the target's resistance to the "
        "school the hit ignores. Only a magic school.",
    )
    penetration_per_level_percent: Percent | None = Field(
        default=None, description="Added to penetration_percent for every spell level above 1."
    )
    against_effect: AgainstEffectDef | None = Field(
        default=None,
        description="More damage against a target with a status effect (RLM-540), e.g. "
        "{effect: realmforge:frozen, damage_percent: 200} triples it against a Frozen target.",
    )
    magic_shield_damage_percent: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)] | None = Field(
        default=None,
        description="How much more of a magic shield the hit drains, in percent, added to the caster's own "
        "(realmforge:magic_shield_damage; RLM-580: Astone's spells, 15 on her own 15).",
    )

    @model_validator(mode="after")
    def _per_level_needs_base(self) -> DamageEffectDef:
        for name in ("armor_shred", "penetration"):
            if (
                getattr(self, f"{name}_per_level_percent") is not None
                and getattr(self, f"{name}_percent") is None
            ):
                raise ValueError(f"{name}_per_level_percent grows {name}_percent: set it too")
        return self

    def armor_shred_at(self, level: int) -> float:
        """The extra armor shred at ``level``, in percent; 0 without any."""
        return _leveled_percent(self.armor_shred_percent, self.armor_shred_per_level_percent, level)

    def penetration_at(self, level: int) -> float:
        """The spell penetration at ``level``, in percent; 0 without any."""
        return _leveled_percent(self.penetration_percent, self.penetration_per_level_percent, level)


def _leveled_percent(base: float | None, per_level: float | None, level: int) -> float:
    return (base or 0) + (per_level or 0) * (level - 1)


class HealEffectDef(_ScaledAmount):
    """Healing of each target: its amount plus its coefficient of the caster's power and its share of the healed
    entity's max health, times (1 + the school's power) for a spell that scales with spell power. Heals can crit too
    (Matěj, 2026-10-15). With ``on_caster`` it heals the caster instead (RLM-543: Victory Rush strikes an enemy and heals
    the Warrior)."""

    type: Literal["realmforge:heal"]
    max_health_percent: NonNegative | None = Field(
        default=None,
        description="Share of the healed entity's max health added at spell level 1, in percent (Victory Rush's 10).",
    )
    max_health_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to max_health_percent for every spell level above 1."
    )
    on_caster: Literal[True] | None = Field(
        default=None,
        description="true: heals the caster instead of the spell's target, once, whatever the spell targets. Only "
        "among the spell's own effects, not a projectile's, an area's, a melee shape's, a cone's or a charge's.",
    )

    @model_validator(mode="after")
    def _max_health_growth_needs_base(self) -> HealEffectDef:
        if self.max_health_per_level_percent is not None and self.max_health_percent is None:
            raise ValueError("max_health_per_level_percent grows max_health_percent: set it too")
        return self

    def max_health_at(self, level: int) -> float:
        """The share of max health healed at ``level``, in percent; 0 without any."""
        return _leveled_percent(self.max_health_percent, self.max_health_per_level_percent, level)


class DamageOverTimeEffectDef(_ScaledAmount):
    """Damage over time kept as the caster's own stack of a status effect with ``stacks`` (RLM-539; Rend and Deep
    Wounds, RLM-601): the amount (plus its coefficient of the caster's power) is the damage over the whole duration,
    fixed from the caster's stats when it is applied, and its ticks split it evenly. Another spell or caster stacks; the same spell from the
    same caster refreshes its stack."""

    type: Literal["realmforge:damage_over_time"]
    effect: ResourceId = Field(description="One of our status effects with stacks, e.g. realmforge:rend.")
    duration_seconds: Seconds = Field(
        description="How long it lasts at spell level 1: a whole number of the effect's intervals, at most 60."
    )
    duration_per_level_seconds: Seconds | None = Field(
        default=None, description="Added to the duration for every spell level above 1."
    )

    @model_validator(mode="after")
    def _duration(self) -> DamageOverTimeEffectDef:
        if not 0 < self.duration_seconds <= MAX_EFFECT_SECONDS:
            raise ValueError(
                f"duration_seconds is more than 0 and at most {MAX_EFFECT_SECONDS:g} (research SP-8)"
            )
        if self.duration_per_level_seconds is not None and self.duration_per_level_seconds <= 0:
            raise ValueError("duration_per_level_seconds is more than 0: leave it out for no growth")
        return self

    def duration_at(self, level: int) -> float:
        """How long it lasts at spell ``level``, in seconds."""
        return self.duration_seconds + (self.duration_per_level_seconds or 0) * (level - 1)


class ApplyEffectEffectDef(StrictModel):
    """Gives each target a status effect: a vanilla one (``minecraft:slowness``) or our own (C3c). Combat effects keep
    their own short time scale (research SP-8), but a buff may last long (Matěj, 2026-11-03: Battle Shout's 10
    minutes), so at most 600 seconds."""

    type: Literal["realmforge:apply_effect"]
    effect: ResourceId = Field(description="The status effect, e.g. minecraft:slowness.")
    duration_seconds: Seconds = Field(
        description="How long it lasts at spell level 1; more than 0, at most 600."
    )
    duration_per_level_seconds: Seconds | None = Field(
        default=None,
        description="Added to the duration for every spell level above 1 (C4: a rank lasts longer).",
    )
    amplifier: int = Field(
        default=0,
        ge=0,
        le=MAX_AMPLIFIER,
        description="Its strength above the first at spell level 1: 0 is Slowness I, 1 is Slowness II.",
    )
    stronger_at_levels: list[int] = Field(
        default_factory=list,
        description="Spell levels (ranks) from which the amplifier is one higher, in ascending order: [5] makes "
        "Slowness I Slowness II from rank 5.",
    )
    roles: list[Role] | None = Field(
        default=None,
        min_length=1,
        description="Only players whose class plays one of these roles (melee, caster, ranged) get it, and no mob "
        "(RLM-827: the Illusioner's Hush silences casters and disarms the others); left out, every target does.",
    )

    @model_validator(mode="after")
    def _roles_once(self) -> ApplyEffectEffectDef:
        if self.roles is not None and len(set(self.roles)) != len(self.roles):
            raise ValueError(f"a role is listed twice: {self.roles}")
        return self

    @model_validator(mode="after")
    def _duration(self) -> ApplyEffectEffectDef:
        if not 0 < self.duration_seconds <= MAX_APPLY_EFFECT_SECONDS:
            raise ValueError(f"duration_seconds is more than 0 and at most {MAX_APPLY_EFFECT_SECONDS:g}")
        if self.stronger_at_levels != sorted(set(self.stronger_at_levels)) or any(
            level < 2 for level in self.stronger_at_levels
        ):
            raise ValueError("stronger_at_levels lists spell levels from 2 up, each once, in ascending order")
        if self.amplifier + len(self.stronger_at_levels) > MAX_AMPLIFIER:
            raise ValueError(f"the amplifier never rises above {MAX_AMPLIFIER}")
        return self

    def duration_at(self, level: int) -> float:
        """How long it lasts at spell ``level``, in seconds."""
        return self.duration_seconds + (self.duration_per_level_seconds or 0) * (level - 1)

    @model_validator(mode="after")
    def _growth(self) -> ApplyEffectEffectDef:
        if self.duration_per_level_seconds is not None and self.duration_per_level_seconds <= 0:
            raise ValueError("duration_per_level_seconds is more than 0: leave it out for no growth")
        return self

    def amplifier_at(self, level: int) -> int:
        """Its amplifier at spell ``level``."""
        return self.amplifier + sum(1 for stronger in self.stronger_at_levels if level >= stronger)


class RemoveEffectEffectDef(StrictModel):
    """Removes a status effect from each target, if it has it."""

    type: Literal["realmforge:remove_effect"]
    effect: ResourceId = Field(description="The status effect, e.g. minecraft:slowness.")


class CleanseEffectDef(StrictModel):
    """Removes every harmful status effect from each target: debuffs, damage over time and loss of control such as a
    stun (the Human's Will To Survive, C4)."""

    type: Literal["realmforge:cleanse"]


class KnockbackEffectDef(StrictModel):
    """Pushes each target away along the spell's direction (from the caster, the projectile's flight or the area's
    middle) and interrupts its cast, unless that may be cast while moving. Knockback Resistance weakens it. The only
    way a spell pushes: its damage never knocks back (architecture 9.1)."""

    type: Literal["realmforge:knockback"]
    strength: float = Field(
        gt=0,
        le=MAX_STRENGTH,
        allow_inf_nan=False,
        description="As vanilla's knockback: a melee hit pushes with 0.4, at most 5.",
    )


# Effects that act on an entity: the spell's target, or what a projectile hits or an area holds.
EntityEffectDef = Annotated[
    DamageEffectDef
    | HealEffectDef
    | DamageOverTimeEffectDef
    | ApplyEffectEffectDef
    | RemoveEffectEffectDef
    | CleanseEffectDef
    | KnockbackEffectDef,
    Field(discriminator="type"),
]


class SplashDef(StrictModel):
    """A bolt's small explosion where it hits an enemy (RLM-399): every other enemy within ``radius`` of the target
    takes the projectile's effects too, its damage at ``damage_percent`` and every other effect at full strength."""

    radius: float = Field(
        gt=0,
        le=MAX_SPLASH_RADIUS,
        allow_inf_nan=False,
        description="In blocks from the target's hitbox, at most 4.",
    )
    damage_percent: Percent = Field(description="The share of the damage the enemies round the target take.")


class ProjectileEffectDef(StrictModel):
    """Launches a projectile from the caster's eyes toward the target (an enemy, a ground point or along a
    direction, where the crosshair points). It flies straight and stops at the first living entity in its way that is
    not the caster or its ally: one that can be damaged, hostile or passive, takes its own ``effects``, and one that
    cannot (invulnerable) or of ``spares`` stops it untouched. A block or the end of its lifetime ends it without them,
    and so does leaving the world: above the build height, beyond where entities move, or in the void (architecture
    11.3, RLM-344)."""

    type: Literal["realmforge:projectile"]
    speed: float = Field(
        gt=0, le=MAX_PROJECTILE_SPEED, allow_inf_nan=False, description="Blocks per second, at most 100."
    )
    size: float = Field(
        default=0.5,
        gt=0,
        le=MAX_PROJECTILE_SIZE,
        allow_inf_nan=False,
        description="Width and height of its hitbox in blocks, at most 4.",
    )
    lifetime_seconds: Seconds | None = Field(
        default=None,
        description="How long it flies before it fizzles; more than 0, at most 10. Without it, it flies until it hits "
        "something or leaves the world.",
    )
    effects: list[EntityEffectDef] = Field(
        min_length=1, description="What it does to the enemy it hits, in order."
    )
    spares: ResourceId | None = Field(
        default=None,
        description="An entity type tag, e.g. realmforge:stone_creatures: an entity in it stops the projectile but "
        "takes none of its effects.",
    )
    model: ResourceId | None = Field(
        default=None,
        description="Its shape, a spell model (content/spell_models/), e.g. realmforge:orb, drawn with the material "
        "of the spell's look (visuals.look). Without it the projectile has no body: only its look's trail, or a "
        "trail of sparks for a spell without a look.",
    )
    trajectory: ResourceId = Field(
        default=STRAIGHT,
        description="How it flies, a spell trajectory (content/spell_trajectories/). realmforge:straight by "
        "default, the only one (ADR 0052).",
    )
    splash: SplashDef | None = Field(
        default=None,
        description="A small explosion where it hits an enemy (RLM-399): the enemies round the target take its "
        "effects too, its damage at a share.",
    )

    @model_validator(mode="after")
    def _lifetime(self) -> ProjectileEffectDef:
        if self.lifetime_seconds is not None and not 0 < self.lifetime_seconds <= MAX_PROJECTILE_LIFETIME:
            raise ValueError(f"lifetime_seconds is more than 0 and at most {MAX_PROJECTILE_LIFETIME:g}")
        return self


class AreaEffectDef(StrictModel):
    """Places a ground zone at the target (the caster's feet, an enemy's or a ground point) that runs its own
    ``effects`` on every enemy (or ally) inside it as it appears and then every interval, once per interval of
    ``duration_seconds`` (architecture 11.3)."""

    type: Literal["realmforge:area"]
    radius: float = Field(gt=0, le=MAX_AREA_RADIUS, allow_inf_nan=False, description="In blocks, at most 16.")
    duration_seconds: Seconds = Field(
        description="How long it lasts: a whole number of intervals, at most 60 s."
    )
    interval_seconds: Seconds = Field(description="The time between two runs of its effects; more than 0.")
    affects: Literal["enemies", "allies"] = Field(
        default="enemies", description="Whom its effects act on: the caster's enemies or its allies."
    )
    kin: ResourceId | None = Field(
        default=None,
        description="An entity type tag, e.g. realmforge:stone_creatures: with affects: allies, its effects act on "
        "the entities of the tag in the caster's sight, not on the caster itself, instead of on its team (RLM-754: a mob has no team; "
        "the Hewn Chanter's Stone Ward).",
    )
    effects: list[EntityEffectDef] = Field(
        min_length=1, description="What it does to each entity inside each time it acts, in order."
    )
    ring_color: HexColor | None = Field(
        default=None,
        description='The colour of the ring of dust that shows its edge, "#RRGGBB"; without it, a ring of purple '
        "sparks (until C6, RLM-29).",
    )

    @model_validator(mode="after")
    def _kin_are_allies(self) -> AreaEffectDef:
        if self.kin is not None and self.affects != "allies":
            raise ValueError("kin names whom an area helps: give it affects: allies")
        return self

    @model_validator(mode="after")
    def _ticks(self) -> AreaEffectDef:
        if self.interval_seconds <= 0:
            raise ValueError("an area runs its effects after an interval of more than 0 seconds")
        ticks = round(self.duration_seconds / self.interval_seconds)
        if ticks < 1 or abs(ticks * self.interval_seconds - self.duration_seconds) > 1e-9:
            raise ValueError(
                f"duration_seconds {self.duration_seconds} is not a whole number of intervals of "
                f"{self.interval_seconds} s"
            )
        if self.duration_seconds > MAX_AREA_DURATION:
            raise ValueError(f"duration_seconds is at most {MAX_AREA_DURATION:g}")
        return self


class MeleeEffectDef(StrictModel):
    """A melee spell's hit shape in front of the caster (RLM-399): every enemy whose hitbox it strikes takes
    ``effects``, the same for each, and none behind a wall: an enemy more than half hidden behind blocks from the
    caster's eyes is spared. The shape is one of Better Combat's sword hitboxes at the caster's melee reach (its entity
    interaction range: 3, 5 in creative mode), so it grows with the reach (Matěj's playtest of 2026-10-31), and it
    follows the caster's look (the crosshair), so it tilts with the pitch. swing: Better Combat's sword swing, twice
    the reach wide, reach / 3 tall, reach deep and 120° wide, the default melee hit shape (Slam, Reckless Strike);
    stab: its sword stab, reach / 2 wide and tall and as deep (Shield Bash)."""

    type: Literal["realmforge:melee"]
    shape: Literal["swing", "stab"] = Field(
        description="swing: Better Combat's sword swing, the default; stab: its narrower sword stab."
    )
    effects: list[EntityEffectDef] = Field(
        min_length=1, description="What it does to each enemy inside, in order."
    )
    sound: ResourceId | None = Field(
        default=None,
        description="A sound event of the hit (RLM-445), played once where the first enemy it strikes stands; "
        "nothing when it strikes none.",
    )


class ConeEffectDef(StrictModel):
    """A cone along the caster's look (RLM-542: Cone of Cold): every enemy whose hitbox lies within ``range`` blocks of
    the cone's tip (the caster's eyes, lowered as a melee shape's origin) and within half of ``angle_degrees`` of the
    look (its middle or its nearest point) takes ``effects``, the same for each; none behind a wall (more than half
    hidden from the caster's eyes, as for a melee shape). It follows the look, so the spell needs no target: an empty
    cone hits nothing. Its sound plays from the caster, and its particle block's break particles fill it."""

    type: Literal["realmforge:cone"]
    range: float = Field(
        gt=0, le=MAX_CONE_RANGE, allow_inf_nan=False, description="How far it reaches, in blocks, at most 16."
    )
    angle_degrees: float = Field(
        gt=0, le=180, allow_inf_nan=False, description="How wide it opens, in degrees: 60 is 30 to each side."
    )
    effects: list[EntityEffectDef] = Field(
        min_length=1, description="What it does to each enemy inside, in order."
    )
    sound: ResourceId | None = Field(default=None, description="A sound event played from the caster.")
    particles: ResourceId | None = Field(
        default=None, description="A block whose break particles fill the cone, e.g. minecraft:packed_ice."
    )


class TeleportEffectDef(StrictModel):
    """Moves the caster at once to the target: a ground point, or as far along a direction as its range allows. It
    stops short of blocks, and does not move when no free spot is found on the way."""

    type: Literal["realmforge:teleport"]


class DashEffectDef(StrictModel):
    """Throws the caster toward the target (an enemy, a ground point or along a direction) with a burst of speed,
    which friction then slows as for any push; with ``backward`` away from where it looks (RLM-805: a ranged class's
    leap back)."""

    type: Literal["realmforge:dash"]
    strength: float = Field(
        gt=0,
        le=MAX_STRENGTH,
        allow_inf_nan=False,
        description="The burst's speed in blocks per tick (1 carries about 2 blocks on the ground), at most 5.",
    )
    strength_per_level: NonNegative = Field(
        default=0, description="Added to strength for every rank above 1; at most 5 in all at max_level."
    )
    lift: float = Field(
        default=0,
        ge=0,
        le=MAX_DASH_LIFT,
        allow_inf_nan=False,
        description="Upward speed in blocks per tick added to the throw (a player's jump is 0.42), at most 2. A throw "
        "that leaves the ground carries farther, as only the ground slows it quickly.",
    )
    backward: bool = Field(
        default=False,
        description="Throws the caster against its look instead of along it, level with the ground however far up or "
        "down it looks. Only with realmforge:direction targeting.",
    )

    def strength_at(self, level: int) -> float:
        """The burst's speed at rank ``level``, in blocks per tick."""
        return self.strength + self.strength_per_level * (level - 1)


class ChargeEffectDef(StrictModel):
    """Rushes the caster at its enemy target (RLM-543: the Arms Warrior's Charge) to the side of the target it came
    from, the server moving a mob and a player's own client moving them, then runs ``effects`` on every enemy within
    ``landing_radius`` of where it lands (Charge's stun) and hops the caster a block back. A charge that cannot get
    through (a wall) lands where it stopped, without the hop."""

    type: Literal["realmforge:charge"]
    speed: float = Field(
        gt=0,
        le=MAX_CHARGE_SPEED,
        allow_inf_nan=False,
        description=f"How fast the caster rushes, in blocks per second, at most {MAX_CHARGE_SPEED:g}.",
    )
    landing_radius: float = Field(
        gt=0,
        le=MAX_AREA_RADIUS,
        allow_inf_nan=False,
        description="The blocks round the landing whose enemies the effects reach, at most 16.",
    )
    effects: list[EntityEffectDef] = Field(
        default_factory=list, description="What the landing does to each enemy round it, e.g. a stun."
    )


class LungeReachDef(StrictModel):
    """Whom a lunge reaches, on its way or round its end, and what it does to them."""

    radius: float = Field(
        gt=0,
        le=MAX_AREA_RADIUS,
        allow_inf_nan=False,
        description="How near an enemy stands to the caster's middle, in blocks across the ground, at most 16.",
    )
    effects: list[EntityEffectDef] = Field(
        min_length=1, description="What it does to each enemy it reaches, in order."
    )


class LungeEffectDef(StrictModel):
    """Sends a mob along a fixed line (RLM-932): a rush on the ground, or with ``lift_blocks`` a leap, from where it
    stands when the cast ends through the ground point it aimed at when the cast began, ``overshoot_blocks`` beyond it
    and at most 24 blocks. Nothing steers it on the way, and its mob marks the line while it casts, so a player who
    leaves the line is missed. It never goes through a wall: it stops there. It lasts at most 3 seconds."""

    type: Literal["realmforge:lunge"]
    speed: float = Field(
        gt=0,
        le=MAX_CHARGE_SPEED,
        allow_inf_nan=False,
        description=f"How fast the caster goes, in blocks per second, at most {MAX_CHARGE_SPEED:g}.",
    )
    overshoot_blocks: float = Field(
        default=0,
        ge=0,
        le=MAX_LUNGE_BLOCKS,
        allow_inf_nan=False,
        description="How far beyond the aimed point its line ends, in blocks; 0 by default.",
    )
    lift_blocks: float = Field(
        default=0,
        ge=0,
        le=MAX_LUNGE_LIFT,
        allow_inf_nan=False,
        description="0, the default, is a rush on the ground; more is a leap whose top is this many blocks above "
        f"where it began, at most {MAX_LUNGE_LIFT:g}.",
    )
    contact: LungeReachDef | None = Field(
        default=None,
        description="What it does to each enemy it comes near on the way, once per lunge.",
    )
    landing: LungeReachDef | None = Field(
        default=None, description="What it does to each enemy round where it ends."
    )
    spares: ResourceId | None = Field(
        default=None,
        description="An entity type tag, e.g. realmforge:stone_creatures: neither contact nor landing acts on an entity "
        "in it, so a pack does not hurt itself.",
    )
    end_effects: list[EntityEffectDef] = Field(
        default_factory=list,
        description="What it does to the caster itself when it reaches the end of its line, e.g. a stun.",
    )
    blocked_effects: list[EntityEffectDef] | None = Field(
        default=None,
        description="What it does to the caster itself instead when a wall stopped it short; end_effects by default.",
    )


class GainResourceEffectDef(_LeveledAmount):
    """Gives the caster an amount of a resource, growing per rank (RLM-543: Charge generates 10/20 rage). Players only,
    as only their casts cost anything."""

    type: Literal["realmforge:gain_resource"]
    resource: ResourceType = Field(description="The resource the caster gains, e.g. realmforge:rage.")

    @model_validator(mode="after")
    def _positive(self) -> GainResourceEffectDef:
        if self.amount == 0 and self.per_level == 0:
            raise ValueError("a gain of 0 gives nothing: leave the effect out")
        return self


class SummonEffectDef(StrictModel):
    """Brings mobs that belong to the caster (RLM-818) onto free spots around the target (the caster's feet, an enemy's
    or a ground point): a solid floor, room for the mob, at most 3 blocks above or below the caster's feet, and for a
    boss inside its arena; a mob without a spot is left out. They have their caster's level, fight what it fights, pay
    nothing for their death and go with their caster (architecture 11.3)."""

    type: Literal["realmforge:summon"]
    entity: ResourceId = Field(
        description="The entity type of the mob, one of ours or vanilla's, e.g. realmforge:hewn_sentinel."
    )
    count: int = Field(
        default=1, ge=1, le=MAX_SUMMON_COUNT, description="How many a cast brings, 1 to 8; 1 by default."
    )
    radius: float = Field(
        ge=MIN_SUMMON_RADIUS,
        le=MAX_SUMMON_RADIUS,
        allow_inf_nan=False,
        description="How far from the target they may appear, in blocks across the ground, 1 to 16.",
    )
    max_alive: int | None = Field(
        default=None,
        ge=1,
        le=MAX_SUMMONS_ALIVE,
        description="How many summons of this spell one caster may have alive, 1 to 16; count by default. A cast "
        "brings only as many as still fit, and the spell is not ready while none does.",
    )
    lifetime_seconds: Seconds | None = Field(
        default=None,
        gt=0,
        le=MAX_SUMMON_LIFETIME,
        description="How long each stays, at most 600 s; without it, until its caster is gone.",
    )
    decoy: bool = Field(
        default=False,
        description="true: each is an image of its caster (RLM-822), with the caster's name, level, health bar and "
        "armor; its mob gives the look (model.like). Nothing hurts it, and a player's first hit or spell bursts it, in "
        "the spell's look and with the mob's death sound. Not a boss's mob: a decoy is no boss.",
    )
    decoy_damage_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="The share of their damage a decoy's own hits and spells deal, in percent; 0 by default: none.",
    )

    @model_validator(mode="after")
    def _decoy_damage(self) -> SummonEffectDef:
        if self.decoy_damage_percent > 0 and not self.decoy:
            raise ValueError("decoy_damage_percent is a decoy's: give the summon decoy: true")
        return self


class BlinkEffectDef(StrictModel):
    """Moves the caster at once to a random free spot (RLM-821), whatever the spell targets: another block than its own
    with a solid floor and room for the caster, at most 3 blocks above or below where the radius is counted from, and
    in sight, so never through a wall, floor or roof. For a boss it lies inside its arena. The spell's look bursts, and
    its sound plays, where the caster left and where it lands. With no free spot the caster stays, and the spell still
    goes on cooldown (architecture 11.3)."""

    type: Literal["realmforge:blink"]
    radius: float = Field(
        ge=MIN_BLINK_RADIUS,
        le=MAX_BLINK_RADIUS,
        allow_inf_nan=False,
        description="How far the spot may lie, in blocks across the ground, 2 to 32: from a boss's home, or from the "
        "caster itself for anyone else.",
    )
    min_distance: float = Field(
        default=4,
        ge=0,
        le=MAX_BLINK_MIN_DISTANCE,
        allow_inf_nan=False,
        description="How far from the caster's current target, and from every player in a boss's arena, it lands at "
        "least, in blocks, 0 to 16; 4 by default. When none of up to 32 random free spots is that far, it takes the "
        "one farthest from its target.",
    )
    with_summons: bool = Field(
        default=False,
        description="true: every living summon of the caster jumps in the same cast, each to a free spot of its own.",
    )


SpellEffectDef = Annotated[
    DamageEffectDef
    | HealEffectDef
    | DamageOverTimeEffectDef
    | ApplyEffectEffectDef
    | RemoveEffectEffectDef
    | CleanseEffectDef
    | KnockbackEffectDef
    | ProjectileEffectDef
    | AreaEffectDef
    | MeleeEffectDef
    | ConeEffectDef
    | TeleportEffectDef
    | DashEffectDef
    | ChargeEffectDef
    | LungeEffectDef
    | GainResourceEffectDef
    | SummonEffectDef
    | BlinkEffectDef,
    Field(discriminator="type"),
]


class SelfTargetingDef(StrictModel):
    """The caster itself."""

    type: Literal["realmforge:self"]


class EnemyTargetingDef(StrictModel):
    """A living entity that is not the caster's ally, in range and in line of sight. A melee spell's (``melee:
    true``) is instead in the caster's melee swing, Better Combat's sword swing at its melee reach (the default melee
    hit shape, Matěj's playtest of 2026-10-31), so it reaches as far as a melee attack."""

    type: Literal["realmforge:enemy"]
    range: float | None = Field(
        default=None, gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128."
    )
    melee: Literal[True] | None = Field(
        default=None,
        description="true: the target must be in the caster's melee swing instead; then no range.",
    )

    @model_validator(mode="after")
    def _range_or_melee(self) -> EnemyTargetingDef:
        if (self.range is None) == (not self.melee):
            raise ValueError("an enemy targeting has either a range or melee: true")
        return self


class AllyTargetingDef(StrictModel):
    """The caster or one of its allies (for players: other players), in range and in line of sight. Without a
    target the spell takes the caster."""

    type: Literal["realmforge:ally"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


class GroundPointTargetingDef(StrictModel):
    """Where a ground spell lands, never refused for range (RLM-346): the block the crosshair hits within range, or
    the farthest point in range along the crosshair's line (clamp cast), on the ground below it; aimed at an entity or
    a point in range, its feet or the point (in sight). No entity: effects that act on one run through a projectile or
    an area."""

    type: Literal["realmforge:ground_point"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


class DirectionTargetingDef(StrictModel):
    """A direction from the caster's eyes: toward what the cast aims at, or else where the caster looks, which a
    player's crosshair shows and a cast time or a channel follows until its effects run (RLM-344). Its point is
    ``range`` blocks along it, or the first block in the way (a teleport's destination). It never refuses a cast."""

    type: Literal["realmforge:direction"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


class CurrentTargetTargetingDef(StrictModel):
    """NPC only: the caster's current target (the mob's attack target), an enemy in range and in line of sight."""

    type: Literal["realmforge:current_target"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


class RandomPlayerTargetingDef(StrictModel):
    """NPC only: a random player in range and in line of sight that the caster may attack (not in creative or
    spectator mode, not its ally)."""

    type: Literal["realmforge:random_player"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


class FarthestPlayerTargetingDef(StrictModel):
    """NPC only: the farthest player in range and in line of sight that the caster may attack, as random_player
    chooses from."""

    type: Literal["realmforge:farthest_player"]
    range: float = Field(gt=0, le=MAX_RANGE, allow_inf_nan=False, description="Range in blocks, at most 128.")


TargetingDef = Annotated[
    SelfTargetingDef
    | EnemyTargetingDef
    | AllyTargetingDef
    | GroundPointTargetingDef
    | DirectionTargetingDef
    | CurrentTargetTargetingDef
    | RandomPlayerTargetingDef
    | FarthestPlayerTargetingDef,
    Field(discriminator="type"),
]


class InstantCastDef(StrictModel):
    """The spell's effects run when it is cast, and a player's arms play its animation for half a second, the push of
    both hands, during which the player cannot melee (RLM-641, ADR 0073 decision 8). With ``animation_seconds``, it
    starts at once but plays out over its animation (RLM-399: a Warrior's swing), whose weapon move is its
    ``player_animation`` (RLM-444), and its effects run at its hit moment. The caster may move but not swing a weapon meanwhile; another spell cuts it, and a stun or death before the
    hit moment gives half its cost and half its cooldown back."""

    type: Literal["instant"]
    animation_seconds: Seconds | None = Field(
        default=None,
        description="How long it plays out (its animation, about 0.5 to 1.5 s); Attack Speed never shortens it.",
    )
    hit_at_percent: float | None = Field(
        default=None,
        gt=0,
        le=100,
        allow_inf_nan=False,
        description="When its effects run, in percent of the animation (50 by default: the middle of a swing).",
    )
    sound: ResourceId | None = Field(
        default=None,
        description="A sound event the caster makes as it casts (RLM-445): the push of the hands' short cast sound "
        "(realmforge:spell.cast.instant), or a swing's whoosh as the swing begins.",
    )
    player_animation: ResourceId | None = Field(
        default=None,
        description="A player animation of ours (assets/realmforge/player_animations/, by its name: "
        "realmforge:<name>) that a casting player's arms play instead of realmforge:instant, the push of both hands "
        "every instant spell plays for half a second (RLM-641). It plays once and is over within 10 ticks, the time "
        "the spell keeps its caster from melee. With animation_seconds it is the swing's weapon move (RLM-444), which "
        "plays once and lasts exactly as long; a swing without one raises no hands.",
    )

    @model_validator(mode="after")
    def _animation(self) -> InstantCastDef:
        if self.animation_seconds is not None and self.animation_seconds <= 0:
            raise ValueError("animation_seconds is more than 0: leave it out for a spell that lands at once")
        if self.hit_at_percent is not None and self.animation_seconds is None:
            raise ValueError("hit_at_percent is a moment of the animation: name animation_seconds too")
        return self


class _TimedCastDef(StrictModel):
    """What cast-time spells and channels share: moving never cancels them (ADR 0039), the cast halves its caster's
    speed unless the spell allows full speed (ADR 0047), and the target is checked again before the effects run
    (architecture 11.2)."""

    castable_while_moving: bool = Field(
        default=False,
        description="Whether the caster moves at full speed during the cast; by default the cast halves its speed "
        "(moving never cancels it).",
    )
    lock_on: bool = Field(
        default=False,
        description="Whether the spell keeps its target once cast: the target must still be alive and in the caster's "
        "dimension, but range and line of sight are not checked again.",
    )
    keep_sight: bool = Field(
        default=False,
        description="Whether the caster must keep its target in sight for the whole cast: losing sight of it ends the "
        "cast at once.",
    )
    keep_range_percent: float | None = Field(
        default=None,
        gt=0,
        le=100,
        allow_inf_nan=False,
        description="For this share of the cast, in percent, the target must stay in range, or the cast ends at once; "
        "after it, range no longer matters. Left out: range is checked only before the effects.",
    )
    sound: ResourceId | None = Field(
        default=None, description="A sound event the caster makes when the cast begins, e.g. its chant."
    )
    animation: Literal["raise", "slam", "crouch", "curl"] | None = Field(
        default=None,
        description="How a custom mob or boss moves while it casts (its model's animation), by its model's rig. A "
        "biped's: raise (its default) lifts its arms forward and up, the hands before its forehead; slam beats its "
        "fists up and down, one slam every 0.75 s, the time a channel of the same interval ticks at (a quake). A "
        "quadruped's (RLM-933): crouch (its default) lowers its body, front legs folded and head down; curl folds its "
        "legs into its body and tucks its head under it. Players' casts ignore it.",
    )
    player_animation: ResourceId | None = Field(
        default=None,
        description="A player animation of ours (assets/realmforge/player_animations/, by its name: "
        "realmforge:<name>) that a casting player's arms play instead of the cast type's own (RLM-641): "
        "realmforge:cast for a cast time, realmforge:channel for a channel. It loops for as long as the cast runs. "
        "Mobs' casts ignore it (animation is theirs).",
    )

    @model_validator(mode="after")
    def _keeps(self) -> _TimedCastDef:
        if self.lock_on and (self.keep_sight or self.keep_range_percent is not None):
            raise ValueError(
                "a spell that locks on checks neither sight nor range: drop keep_sight and "
                "keep_range_percent, or lock_on"
            )
        return self


class CastTimeCastDef(_TimedCastDef):
    """The spell takes ``duration_seconds`` to cast, which Cast Time Reduction shortens. At the end the cost and the
    target are checked again; the cost, its own cooldown and the effects follow. The global cooldown starts with the
    cast."""

    type: Literal["cast_time"]
    duration_seconds: Seconds = Field(description="The cast time, before Cast Time Reduction; more than 0.")

    @model_validator(mode="after")
    def _positive(self) -> CastTimeCastDef:
        if self.duration_seconds <= 0:
            raise ValueError("a cast time of 0 is an instant cast: use {type: instant}")
        return self


class ChannelCastDef(_TimedCastDef):
    """The spell pays its cost and starts its cooldowns when the channel begins, then runs its effects every
    ``interval_seconds`` for ``duration_seconds``, checking the target before every tick. Cast Time Reduction shortens
    the interval, so the channel keeps its number of ticks; or, with ``cast_time_reduction: adds_ticks``, the channel
    keeps its duration and gets more ticks instead (RLM-572: Blizzard's waves)."""

    type: Literal["channel"]
    duration_seconds: Seconds = Field(
        description="How long the channel lasts, before Cast Time Reduction: a whole number of intervals."
    )
    interval_seconds: Seconds = Field(description="The time between two ticks of the effects; more than 0.")
    tick_sound: ResourceId | None = Field(
        default=None,
        description="A sound event the caster makes at each tick, as its effects run (RLM-445: each of Arcane "
        "Missiles' launches); the cast's own sound plays once as it begins.",
    )
    cast_time_reduction: Literal["shortens", "adds_ticks"] | None = Field(
        default=None,
        description="What Cast Time Reduction does to the channel: shortens (left out) shortens its interval and "
        "its duration, so it keeps its number of ticks; adds_ticks keeps its duration and runs round(ticks * (1 + "
        "Cast Time Reduction)) ticks in it, halves up, evenly spread (Matěj, 2026-11-01, RLM-572: Blizzard's 8 waves "
        "in 8 s become 10 with 25 %).",
    )

    @model_validator(mode="after")
    def _ticks(self) -> ChannelCastDef:
        if self.interval_seconds <= 0:
            raise ValueError("a channel ticks after an interval of more than 0 seconds")
        ticks = round(self.duration_seconds / self.interval_seconds)
        if ticks < 1 or abs(ticks * self.interval_seconds - self.duration_seconds) > 1e-9:
            raise ValueError(
                f"duration_seconds {self.duration_seconds} is not a whole number of intervals of "
                f"{self.interval_seconds} s"
            )
        return self


CastDef = Annotated[InstantCastDef | CastTimeCastDef | ChannelCastDef, Field(discriminator="type")]


class ExtraCostDef(StrictModel):
    """More of the resource a cast spends when the caster has it (RLM-540: Execute's extra rage), each point raising
    the spell's damage."""

    max: Annotated[float, Field(gt=0, allow_inf_nan=False)] = Field(
        description="The most it spends beyond the cost, e.g. 30 rage."
    )
    damage_per_point_percent: Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)] = Field(
        description="How much more damage the spell deals for each point spent, in percent."
    )


class KillRefundDef(StrictModel):
    """Resource a player's cast gets back for each enemy its hits kill, growing per rank, from a rank on (RLM-543:
    Execute refunds 5/10/15 rage, Matěj, 2026-11-03)."""

    amount: Annotated[float, Field(gt=0, allow_inf_nan=False)] = Field(
        description="How much comes back at rank 1, e.g. 5."
    )
    per_level: NonNegative | None = Field(
        default=None, description="Added for every rank above 1, if it grows."
    )
    from_level: int = Field(
        default=1, ge=1, le=MAX_SPELL_LEVEL, description="The rank from which a kill refunds it."
    )

    def amount_at(self, level: int) -> float:
        """What a kill refunds at rank ``level``: nothing below from_level."""
        return self.amount + (self.per_level or 0) * (level - 1) if level >= self.from_level else 0


class UpFrontCostDef(_LeveledAmount):
    """What a channel costs when it begins, on top of its first second's cost (RLM-572: Blizzard's 40 mana up front,
    then 15 a second), growing per spell level."""

    @model_validator(mode="after")
    def _positive(self) -> UpFrontCostDef:
        if self.amount == 0 and self.per_level == 0:
            raise ValueError("an up-front cost of 0 is none: leave up_front out instead")
        return self


class CostDef(_LeveledAmount):
    """What a cast costs: an amount of a resource (mana, rage or energy), growing per spell level like the effects; a
    channel's for each second, and optionally an amount up front when it begins."""

    resource: ResourceType = Field(description="The resource the cast costs.")
    up_front: UpFrontCostDef | None = Field(
        default=None,
        description="A channel's cost when it begins, on top of its first second's: {amount: 40, per_level: 20} "
        "(RLM-572: Blizzard). Channels only.",
    )
    extra: ExtraCostDef | None = Field(
        default=None,
        description="More of the resource the cast spends when the caster has it, for more damage (RLM-540).",
    )
    refund_on_kill: KillRefundDef | None = Field(
        default=None,
        description="Resource that comes back for each enemy the spell's hits kill, from a rank on (RLM-543: "
        "Execute's {amount: 5, per_level: 5}).",
    )

    @model_validator(mode="after")
    def _positive(self) -> CostDef:
        if self.amount == 0 and self.per_level == 0:
            raise ValueError("a cost of 0 is no cost: leave cost out instead")
        return self


class CritDef(StrictModel):
    """How the spell crits (Matěj, 2026-10-15). By default every spell can crit, on the caster's crit chance, and a
    crit deals or heals 1 + the caster's crit damage (150 % with the base 50 %)."""

    can_crit: bool = Field(default=True, description="Whether the spell can crit at all.")
    multiplier_percent: float | None = Field(
        default=None,
        ge=100,
        allow_inf_nan=False,
        description="A crit's own multiplier in percent (200 doubles), instead of 1 + the caster's crit damage.",
    )
    bonus_chance_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="Crit chance in percent added to the caster's own for this spell, at spell level 1. A chance "
        "above 100 % in all turns into crit damage, 1 % for 1 % (C4).",
    )
    bonus_chance_per_level_percent: Percent | None = Field(
        default=None, description="Added to bonus_chance_percent for every spell level above 1."
    )

    @model_validator(mode="after")
    def _consistent(self) -> CritDef:
        if not self.can_crit and (
            self.multiplier_percent is not None
            or self.bonus_chance_percent != 0
            or self.bonus_chance_per_level_percent is not None
        ):
            raise ValueError(
                "a spell that cannot crit takes no multiplier_percent, bonus_chance_percent or "
                "bonus_chance_per_level_percent"
            )
        return self

    def bonus_chance_at(self, level: int) -> float:
        """The bonus crit chance at spell ``level``, in percent."""
        return _leveled_percent(self.bonus_chance_percent, self.bonus_chance_per_level_percent, level)


class PassiveModifierDef(CharacterModifierDef):
    """An attribute modifier a passive spell gives (RLM-541), growing per rank: its amount at rank 1 plus ``per_level``
    (or ``per_level_percent``, in the amount's unit) for every rank above it."""

    per_level: FiniteNumber | None = Field(
        default=None, description="Added to amount for every rank above 1."
    )
    per_level_percent: FiniteNumber | None = Field(
        default=None, description="Added to amount_percent for every rank above 1."
    )

    @model_validator(mode="after")
    def _growth_unit(self) -> PassiveModifierDef:
        if self.per_level is not None and self.amount is None:
            raise ValueError("per_level grows amount: write it as per_level_percent with amount_percent")
        if self.per_level_percent is not None and self.amount_percent is None:
            raise ValueError("per_level_percent grows amount_percent: write it as per_level with amount")
        return self

    def amount_at(self, level: int) -> float:
        """The amount at rank ``level`` in its own unit (percent for amount_percent)."""
        if self.amount_percent is not None:
            return _leveled_percent(self.amount_percent, self.per_level_percent, level)
        assert self.amount is not None
        return self.amount + (self.per_level or 0) * (level - 1)

    def grows(self) -> bool:
        return self.per_level is not None or self.per_level_percent is not None


class SpellDamageDef(StrictModel):
    """More damage for named spells (RLM-541: Improved Frostbolt), added to their hits' (1 + School Power + passives)
    layer."""

    spells: Annotated[list[ResourceId], Field(min_length=1)] = Field(
        description="The spells whose hits deal more, e.g. [realmforge:frostbolt]."
    )
    damage_percent: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)] = Field(
        description="How much more damage at rank 1, in percent."
    )
    damage_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to damage_percent for every rank above 1."
    )

    @model_validator(mode="after")
    def _unique(self) -> SpellDamageDef:
        if len(set(self.spells)) != len(self.spells):
            raise ValueError("spells names each spell once")
        return self

    def damage_at(self, level: int) -> float:
        """The bonus at rank ``level``, in percent."""
        return _leveled_percent(self.damage_percent, self.damage_per_level_percent, level)


class SplashRadiusDef(StrictModel):
    """A wider splash for named spells' bolts from a rank on (RLM-542: Improved Frostbolt's rank 3 widens Frostbolt's
    splash from 1 to 1.5 blocks, Matěj, 2026-10-31)."""

    spells: Annotated[list[ResourceId], Field(min_length=1)] = Field(
        description="The spells whose projectiles' splash grows, e.g. [realmforge:frostbolt]."
    )
    radius: float = Field(
        gt=0, le=MAX_SPLASH_RADIUS, allow_inf_nan=False, description="Blocks added to the splash's radius."
    )
    from_level: int = Field(
        default=1, ge=1, le=MAX_SPELL_LEVEL, description="The rank from which it applies."
    )


class CritChanceDef(StrictModel):
    """More crit chance for the player's spell hits on a target with a status effect (RLM-541: Shatter, against Frozen
    targets)."""

    chance_percent: Percent = Field(description="The crit chance added at rank 1, in percent.")
    chance_per_level_percent: Percent | None = Field(
        default=None, description="Added to chance_percent for every rank above 1."
    )
    against: ResourceId = Field(description="The status effect the target has, e.g. realmforge:frozen.")

    def chance_at(self, level: int) -> float:
        """The crit chance added at rank ``level``, in percent."""
        return _leveled_percent(self.chance_percent, self.chance_per_level_percent, level)


class BlockCooldownDef(StrictModel):
    """A raised two-handed weapon's cooldown after a block or after lowering it (architecture 9.3), shorter from a rank
    on (RLM-541: Two-Handed Specialization's 0.25 s at rank 3)."""

    reduction_seconds: Seconds = Field(description="How much shorter, in seconds; more than 0, at most 10.")
    from_level: int = Field(
        default=1, ge=1, le=MAX_SPELL_LEVEL, description="The rank from which it applies."
    )

    @model_validator(mode="after")
    def _seconds(self) -> BlockCooldownDef:
        if not 0 < self.reduction_seconds <= 10:
            raise ValueError("reduction_seconds is more than 0 and at most 10")
        return self


class ProcDurationFromLevelDef(StrictModel):
    """A proc's effect that lasts longer from a rank on (RLM-542: Frostbite's Frozen, 3 s instead of 2 at rank 3)."""

    level: int = Field(
        ge=2, le=MAX_SPELL_LEVEL, description="The rank from which it lasts longer; at least 2."
    )
    duration_seconds: Seconds = Field(
        description="How long it lasts from that rank; more than 0, at most 60."
    )


class ProcApplyEffectDef(StrictModel):
    """A status effect a proc gives the other entity."""

    effect: ResourceId = Field(description="The status effect, e.g. realmforge:frozen.")
    duration_seconds: Seconds = Field(description="How long it lasts at rank 1; more than 0, at most 60.")
    duration_per_level_seconds: Seconds | None = Field(
        default=None,
        description="Added to the duration for every rank above 1 (RLM-572: Frostbite's Frozen, 4/6/8 s).",
    )
    from_level: ProcDurationFromLevelDef | None = Field(
        default=None, description="A longer duration from a rank on, e.g. {level: 3, duration_seconds: 3}."
    )

    @model_validator(mode="after")
    def _duration(self) -> ProcApplyEffectDef:
        durations = [self.duration_seconds]
        if self.from_level is not None:
            durations.append(self.from_level.duration_seconds)
        if not all(0 < duration <= MAX_EFFECT_SECONDS for duration in durations):
            raise ValueError(f"duration_seconds is more than 0 and at most {MAX_EFFECT_SECONDS:g}")
        if self.duration_per_level_seconds is not None and self.duration_per_level_seconds <= 0:
            raise ValueError("duration_per_level_seconds is more than 0: leave it out for no growth")
        if self.duration_per_level_seconds is not None and self.from_level is not None:
            raise ValueError("a proc's effect grows per rank or from a rank, not both")
        return self

    def duration_at(self, level: int) -> float:
        """How long it lasts at rank ``level``, in seconds."""
        if self.from_level is not None and level >= self.from_level.level:
            return self.from_level.duration_seconds
        return self.duration_seconds + (self.duration_per_level_seconds or 0) * (level - 1)


class ProcDamageOverTimeDef(StrictModel):
    """A damage over time a hit or crit proc gives the entity hit: a share of the hit's damage, after its reductions, as
    the player's own stack of a status effect with stacks (RLM-543: Deep Wounds bleeds for 20/40/60 % of a crit's
    damage over 6 s). A new proc refreshes the stack and adds what the old one had left, so every hit's share is
    dealt."""

    effect: ResourceId = Field(description="One of our status effects with stacks, e.g. realmforge:rend.")
    damage_percent: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)] = Field(
        description="The share of the hit's damage dealt over the duration at rank 1, in percent."
    )
    damage_per_level_percent: NonNegative | None = Field(
        default=None, description="Added to damage_percent for every rank above 1."
    )
    duration_seconds: Seconds = Field(
        description="How long it lasts: a whole number of the effect's intervals, at most 60."
    )

    @model_validator(mode="after")
    def _duration(self) -> ProcDamageOverTimeDef:
        if not 0 < self.duration_seconds <= MAX_EFFECT_SECONDS:
            raise ValueError(f"duration_seconds is more than 0 and at most {MAX_EFFECT_SECONDS:g}")
        return self

    def damage_at(self, level: int) -> float:
        """The share at rank ``level``, in percent."""
        return _leveled_percent(self.damage_percent, self.damage_per_level_percent, level)


class ProcDef(StrictModel):
    """A proc of a passive spell (RLM-540): when its trigger happens, at its chance and outside its internal cooldown
    on that target (research SP-15), it does one thing: gives the other entity a status effect, casts a spell at it
    at the passive's rank, opens a spell's window, or makes it bleed for a share of the hit (RLM-543). Procs never
    trigger procs."""

    trigger: Literal["hit", "crit", "kill", "hit_taken", "applies_effect", "tick"] = Field(
        description="hit, crit, kill, hit_taken: the player's hit, crit or kill, or a hit on the player; "
        "applies_effect: the player gives an enemy the status effect `effect`; tick: a tick of the player's damage "
        "over time of `effect` (and `spell`) on an enemy."
    )
    effect: ResourceId | None = Field(
        default=None, description="applies_effect, tick: the status effect, e.g. minecraft:slowness."
    )
    spell: ResourceId | None = Field(
        default=None,
        description="tick: only the ticks of this spell's damage over time, e.g. realmforge:rend.",
    )
    chance_percent: Percent = Field(description="The chance it fires at rank 1, in percent.")
    chance_per_level_percent: Percent | None = Field(
        default=None, description="Added to chance_percent for every rank above 1."
    )
    cooldown_seconds: Seconds = Field(
        default=0, description="Its internal cooldown on each target, after it fired; at most 60 s."
    )
    apply_effect: ProcApplyEffectDef | None = Field(
        default=None, description="Gives the other entity a status effect."
    )
    cast: ResourceId | None = Field(
        default=None,
        description="Casts this spell at the other entity, at the passive's rank (at most its own).",
    )
    open_window: ResourceId | None = Field(
        default=None, description="Opens this spell's window for the player, e.g. realmforge:overpower."
    )
    damage_over_time: ProcDamageOverTimeDef | None = Field(
        default=None,
        description="A hit or crit proc: makes the entity hit bleed for a share of the hit's damage (RLM-543: Deep "
        "Wounds).",
    )

    @model_validator(mode="after")
    def _consistent(self) -> ProcDef:
        actions = [
            name
            for name in ("apply_effect", "cast", "open_window", "damage_over_time")
            if getattr(self, name) is not None
        ]
        if len(actions) != 1:
            raise ValueError("a proc does one thing: apply_effect, cast, open_window or damage_over_time")
        if self.damage_over_time is not None and self.trigger not in ("hit", "crit"):
            raise ValueError("a damage_over_time proc takes a share of a hit: its trigger is hit or crit")
        if self.trigger in ("applies_effect", "tick") and self.effect is None:
            raise ValueError(f"a {self.trigger} proc names the effect it watches")
        if self.trigger not in ("applies_effect", "tick") and self.effect is not None:
            raise ValueError("only an applies_effect or tick proc names an effect")
        if self.trigger != "tick" and self.spell is not None:
            raise ValueError("only a tick proc names a spell")
        if self.cooldown_seconds > MAX_WINDOW_SECONDS:
            raise ValueError(f"cooldown_seconds is at most {MAX_WINDOW_SECONDS:g}")
        return self

    def chance_at(self, level: int) -> float:
        """The chance at rank ``level``, in percent."""
        return _leveled_percent(self.chance_percent, self.chance_per_level_percent, level)


class PassiveDef(StrictModel):
    """What a passive spell does (RLM-541): it is never cast and never on the spell bar; while the player knows it, at
    its rank, it gives modifiers, raises named spells' damage, adds crit chance against a condition or shortens a
    two-handed block's cooldown, and its procs fire (RLM-540: Frostbite, Bloodthirst, Deep Wounds)."""

    while_wielding: ResourceId | None = Field(
        default=None,
        description="An item tag, e.g. realmforge:two_handed_weapons: the whole passive applies only while the main "
        "hand holds an item of it.",
    )
    modifiers: list[PassiveModifierDef] = Field(
        default_factory=list, description="Attribute modifiers it gives, growing per rank."
    )
    spell_damage: list[SpellDamageDef] = Field(
        default_factory=list, description="More damage for named spells, growing per rank."
    )
    crit_chance: CritChanceDef | None = Field(
        default=None,
        description="More crit chance for the player's spell hits on a target with a status effect.",
    )
    procs: list[ProcDef] = Field(
        default_factory=list,
        description="What fires on the player's hits, crits, kills, effects and ticks (RLM-540): Frostbite, "
        "Bloodthirst, Deep Wounds.",
    )
    block_cooldown: BlockCooldownDef | None = Field(
        default=None, description="A two-handed block's cooldown, shorter from a rank on."
    )
    splash_radius: list[SplashRadiusDef] = Field(
        default_factory=list, description="A wider splash for named spells' bolts from a rank on."
    )

    @model_validator(mode="after")
    def _does_something(self) -> PassiveDef:
        if not (
            self.modifiers
            or self.spell_damage
            or self.crit_chance
            or self.block_cooldown
            or self.procs
            or self.splash_radius
        ):
            raise ValueError(
                "a passive gives modifiers, spell_damage, crit_chance, block_cooldown, splash_radius or procs"
            )
        return self

    def grows(self) -> bool:
        """Whether anything grows with the rank."""
        return (
            any(modifier.grows() for modifier in self.modifiers)
            or any(bonus.damage_per_level_percent is not None for bonus in self.spell_damage)
            or (self.crit_chance is not None and self.crit_chance.chance_per_level_percent is not None)
            or (self.block_cooldown is not None and self.block_cooldown.from_level > 1)
            or any(proc.chance_per_level_percent is not None for proc in self.procs)
            or any(
                proc.apply_effect is not None and proc.apply_effect.from_level is not None
                for proc in self.procs
            )
            or any(
                proc.damage_over_time is not None
                and proc.damage_over_time.damage_per_level_percent is not None
                for proc in self.procs
            )
            or any(bonus.from_level > 1 for bonus in self.splash_radius)
        )


AURA_GROUP = r"^[a-z][a-z0-9_]*$"
# The cooldown every aura shares (RLM-595; Matěj, 2026-11-03), never shortened by Cooldown Reduction:
# spell/Aura#COOLDOWN_TICKS.
AURA_COOLDOWN_SECONDS = 180


class AuraDef(PassiveDef):
    """What an aura spell does (RLM-595; Matěj, 2026-11-03): a spell with ranks that the player turns on and off from
    the spell bar, free and off the global cooldown. While it is on it works as a passive spell does, at its rank: its
    weapon condition (while_wielding) pauses it, never turns it off. One aura of a group is on at a time (the Warrior's
    stances), and turning any aura on, off or switching starts a 3 minute cooldown that every aura shares, which
    Cooldown Reduction never shortens. It stays on through death and relog."""

    group: str = Field(
        pattern=AURA_GROUP,
        description="The auras of which only one is on at a time, e.g. stance: turning one on turns the others off.",
    )


# The forming styles that show the spell's projectile, its first effect, in the caster's hands during a cast time.
FORMS_MODEL = ("grow", "storm")


class SpellVisualsDef(StrictModel):
    """How a spell looks, combined from the kit's parts (RLM-439, ADR 0073, docs/design/spell-visuals.md). Its
    projectiles name their model and trajectory themselves."""

    look: ResourceId = Field(
        description="Its element's look, a spell look (content/spell_looks/), e.g. realmforge:frost: the material "
        "its projectile's model is drawn with, the particles of its trail and its impact, and the impact's sound."
    )
    forming: Literal["grow", "storm", "hands"] | None = Field(
        default=None,
        description="What shows in the caster's hands while it casts. grow: the projectile's model grows there cube "
        "by cube during a cast time (Matěj's choice, 2026-10-29); storm: it scales up there as a whole, grow's "
        "fallback; hands: only the look's swirl of particles at the hands, during a cast time or a channel. A "
        "projectile that forms flies from the hands. Only a model of cubes grows cube by cube: the orb, which has "
        "none, scales up as a whole under grow too.",
    )
    impact_sound: ResourceId | None = Field(
        default=None,
        description="A sound event of its own for its projectile's hit, instead of its look's "
        "(realmforge:spell.astone_boulder.impact).",
    )


# The fields an active spell names and a passive one leaves out (RLM-541).
ACTIVE_FIELDS: tuple[str, ...] = (
    "scales_with",
    "targeting",
    "cast",
    "cost",
    "cooldown_seconds",
    "global_cooldown_seconds",
    "crit",
    "npc_only",
    "requires",
    "castable_while_stunned",
    "window",
    "target_health_below_percent",
    "target_distance",
    "visuals",
    "effects",
)
REQUIRED_ACTIVE_FIELDS: tuple[str, ...] = ("scales_with", "targeting", "cast", "effects")


# The effect type each placeholder reads; crit_chance reads the spell's crit data instead.
_PLACEHOLDER_EFFECT: dict[str, str] = {
    "damage": DAMAGE,
    "against_damage": DAMAGE,
    "heal": HEAL,
    "duration": APPLY_EFFECT,
    "periodic": APPLY_EFFECT,
    "periodic_total": APPLY_EFFECT,
    "interval": APPLY_EFFECT,
    "radius": AREA,
    "armor_shred": DAMAGE,
    "penetration": DAMAGE,
    "bonus": APPLY_EFFECT,
    "dot_damage": DAMAGE_OVER_TIME,
    "dot_duration": DAMAGE_OVER_TIME,
    "max_health_heal": HEAL,
    "resource_gain": GAIN_RESOURCE,
}
# Placeholders that read a field of the first effect they need, which it must set.
_FIELD_PLACEHOLDERS: dict[str, str] = {
    "against_damage": "against_effect",
    "armor_shred": "armor_shred_percent",
    "penetration": "penetration_percent",
    "max_health_heal": "max_health_percent",
}
# Placeholders that read a part of the spell rather than an effect (RLM-543): what they read, and whether it is there.
_SPELL_PLACEHOLDERS: dict[str, tuple[str, Callable[[SpellDef], bool]]] = {
    "min_range": (
        "target_distance's min",
        lambda spell: spell.target_distance is not None and spell.target_distance.min > 0,
    ),
    "range": (
        "a range: target_distance's max, or the targeting's range",
        lambda spell: (
            spell.target_distance is not None or getattr(spell.targeting, "range", None) is not None
        ),
    ),
    "window": ("the spell's window", lambda spell: spell.window is not None),
    "health_below": (
        "target_health_below_percent",
        lambda spell: spell.target_health_below_percent is not None,
    ),
    "extra_cost": ("cost.extra", lambda spell: spell.cost is not None and spell.cost.extra is not None),
    "extra_damage": ("cost.extra", lambda spell: spell.cost is not None and spell.cost.extra is not None),
    "refund": (
        "cost.refund_on_kill",
        lambda spell: spell.cost is not None and spell.cost.refund_on_kill is not None,
    ),
    "refund_rank": (
        "cost.refund_on_kill",
        lambda spell: spell.cost is not None and spell.cost.refund_on_kill is not None,
    ),
    "ticks": ("a channel's ticks", lambda spell: spell.cast.type == "channel"),
}


class WindowDef(StrictModel):
    """How long a spell stays usable after what opens its window (RLM-540). The spell bar shows the open window with a
    glow and the time left; a cast closes it."""

    duration_seconds: Seconds = Field(description="How long the window stays open; more than 0, at most 60.")
    opened_by: list[Literal["block", "kill"]] = Field(
        default_factory=list,
        description="block: the player blocks a hit with a shield or a two-handed weapon; kill: the player kills an "
        "enemy that is not gray (its level at least the player's - 3). A passive's proc may open it too.",
    )

    @model_validator(mode="after")
    def _seconds(self) -> WindowDef:
        if not 0 < self.duration_seconds <= MAX_WINDOW_SECONDS:
            raise ValueError(f"duration_seconds is more than 0 and at most {MAX_WINDOW_SECONDS:g}")
        if len(set(self.opened_by)) != len(self.opened_by):
            raise ValueError("opened_by names each trigger once")
        return self


class TargetDistanceDef(StrictModel):
    """How near and how far the spell's enemy may be, the farthest growing per rank (RLM-543: Charge reaches 3 to 10
    blocks, 12 at rank 2), from the caster's eyes to the nearest point of the target's box as a range is. The
    targeting's range is the farthest any rank reaches, which aim assistance and the client's pick use."""

    min: NonNegative = Field(default=0, description="The nearest the target may be, in blocks.")
    max: float = Field(
        gt=0, le=MAX_RANGE, allow_inf_nan=False, description="The farthest at rank 1, in blocks, at most 128."
    )
    max_per_level: NonNegative = Field(default=0, description="Added to max for every rank above 1.")

    def max_at(self, level: int) -> float:
        """The farthest at rank ``level``, in blocks."""
        return self.max + self.max_per_level * (level - 1)


class SpellDef(StrictModel):
    """A spell for players or NPCs: its school, what it scales with, its targeting, cast, cost, cooldowns, crit
    rules and typed effects, with numbers per spell level up to ``max_level`` (architecture 11.1)."""

    id: ContentId
    name: LocalizedText = Field(
        description="The spell's name, on the spell bar, in the spellbook and on the cast bar."
    )
    description: LocalizedText = Field(
        description="What the spell does, in its tooltip: one or two sentences. Numbers come from data through "
        "placeholders: {damage}, {heal}, {duration}, {periodic}, {periodic_total}, {interval} and {radius}."
    )
    school: ResourceId | None = Field(
        default=None,
        description="The spell school whose damage it deals, e.g. realmforge:fire. A spell that neither deals damage "
        "nor heals may leave it out: it belongs to no school (Will To Survive, Matěj, 2026-10-30), and the spell bar "
        "frames it in black.",
    )
    scales_with: ScalesWith = Field(
        default="spell_power",
        description="spell_power for magic schools, attack_damage for physical abilities (Matěj, 2026-10-15). "
        "Required for an active spell; a passive one leaves it out.",
    )
    targeting: TargetingDef = Field(
        default_factory=lambda: SelfTargetingDef(type=SELF),
        description="Who the spell can target. Required for an active spell; a passive one leaves it out.",
    )
    cast: CastDef = Field(
        default_factory=lambda: InstantCastDef(type="instant"),
        description="How it is cast: {type: instant}, {type: cast_time, duration_seconds: 2} or "
        "{type: channel, duration_seconds: 3, interval_seconds: 1}. Required for an active spell; a passive one "
        "leaves it out.",
    )
    cost: CostDef | None = Field(
        default=None,
        description="What a cast costs, paid when it begins; a channel pays it again as each later second begins, "
        "and its up_front when it begins. Leave out for a free spell.",
    )
    cooldown_seconds: Seconds = Field(
        default=0, description="The spell's own cooldown at rank 1; Cooldown Reduction shortens it."
    )
    cooldown_per_level_seconds: SignedSeconds | None = Field(
        default=None,
        description="Added to the cooldown for every rank above 1, usually less than 0: cooldowns don't shrink with "
        "rank as a rule, with exceptions (Matěj, 2026-11-03; RLM-572: Frost Nova's 20/15/10 s is "
        "{cooldown_seconds: 20, cooldown_per_level_seconds: -5}). The cooldown stays 0 or more at max_level.",
    )
    global_cooldown_seconds: Seconds = Field(
        default=DEFAULT_GLOBAL_COOLDOWN,
        gt=0,
        description="How long a cast blocks every other spell (0.5 s by default, as in WoW). Every spell is on the "
        "global cooldown.",
    )
    max_level: int = Field(default=1, ge=1, le=MAX_SPELL_LEVEL, description="Highest spell level (rank).")
    crit: CritDef = Field(
        default_factory=CritDef, description="How the spell crits; every spell can by default."
    )
    npc_only: bool = Field(default=False, description="For mob and boss spells that no player may cast.")
    requires: list[Requirement] = Field(
        default_factory=list,
        description="What a player needs in hand to cast it (RLM-499): melee_weapon (an item of "
        "realmforge:melee_weapons in the main hand), shield (a shield in either hand) or ranged_weapon (RLM-805: an "
        "item of realmforge:ranged_weapons, a bow or a crossbow, in the main hand, which every cast wears by 1). A "
        "player's physical spell that deals damage outside a projectile names one. Mobs and bosses cast without it.",
    )
    castable_while_stunned: bool = Field(
        default=False,
        description="Whether a stunned caster may cast it, as the Human's Will To Survive breaks a stun; every other "
        "spell waits until the stun ends.",
    )
    window: WindowDef | None = Field(
        default=None,
        description="Makes the spell usable only for a while after something happens (RLM-540): Overpower after a "
        "block, Victory Rush after a kill. A cast closes the window.",
    )
    target_health_below_percent: Percent | None = Field(
        default=None,
        description="Castable only on a target below this share of its health, in percent (RLM-540: Execute's 20).",
    )
    target_distance: TargetDistanceDef | None = Field(
        default=None,
        description="Castable only on an enemy this near or far, the farthest growing per rank (RLM-543: Charge's "
        "{min: 3, max: 10, max_per_level: 2}); the targeting's range is the farthest at max_level.",
    )
    visuals: SpellVisualsDef | None = Field(
        default=None,
        description="How the spell looks (RLM-439): its look, and how its projectile forms during the cast. Without "
        "it a projectile is a trail of sparks.",
    )
    effects: list[SpellEffectDef] = Field(
        default_factory=list,
        description="What the spell does, in order. Required for an active spell; a passive one leaves it out.",
    )
    passive: PassiveDef | None = Field(
        default=None,
        description="Makes the spell passive (RLM-541): learned with ranks, never cast and never on the spell bar, it "
        "does this while the player knows it. A passive spell names no targeting, cast, cost, cooldowns, crit, "
        "effects or scales_with.",
    )
    aura: AuraDef | None = Field(
        default=None,
        description="Makes the spell an aura (RLM-595): learned with ranks and put on the spell bar, which turns it on "
        "and off, free and off the global cooldown, on a 3 minute cooldown every aura shares; while it is on it does "
        "what a passive does. An aura spell names no targeting, cast, cost, cooldowns, crit, effects or scales_with.",
    )

    @model_validator(mode="after")
    def _active_or_passive(self) -> SpellDef:
        if self.passive is not None and self.aura is not None:
            raise ValueError("a spell is passive or an aura, not both")
        if self.passive is None and self.aura is None:
            missing = [name for name in REQUIRED_ACTIVE_FIELDS if name not in self.model_fields_set]
            if missing:
                raise ValueError(
                    f"an active spell names {', '.join(missing)}; a passive one names passive, an aura aura instead"
                )
            if not self.effects:
                raise ValueError("an active spell has at least one effect")
            return self
        named = [name for name in ACTIVE_FIELDS if name in self.model_fields_set]
        if named:
            kind = (
                "a passive spell is never cast"
                if self.passive is not None
                else "an aura spell is only toggled"
            )
            raise ValueError(f"{kind}, so it names no {', '.join(named)}")
        return self

    @property
    def is_passive(self) -> bool:
        return self.passive is not None

    @property
    def is_aura(self) -> bool:
        return self.aura is not None

    @property
    def is_cast(self) -> bool:
        """Whether a cast runs its effects: neither a passive spell (never cast) nor an aura (toggled, RLM-595)."""
        return self.passive is None and self.aura is None

    @property
    def bonus(self) -> tuple[str, PassiveDef] | None:
        """What a passive spell gives, or an aura while it is on (RLM-595), with its field's name; None otherwise."""
        if self.passive is not None:
            return "passive", self.passive
        if self.aura is not None:
            return "aura", self.aura
        return None

    @model_validator(mode="after")
    def _levels(self) -> SpellDef:
        if self.max_level == 1:
            leveled = [path for path, effect in self.all_effects() if _grows_with_level(effect)]
            if self.bonus is not None and self.bonus[1].grows():
                leveled.append(self.bonus[0])
            if self.cost is not None and self.cost.per_level != 0:
                leveled.append("cost")
            if self.cost is not None and self.cost.up_front is not None and self.cost.up_front.per_level != 0:
                leveled.append("cost.up_front")
            if self.cooldown_per_level_seconds is not None:
                leveled.append("cooldown_per_level_seconds")
            refund = self.cost.refund_on_kill if self.cost is not None else None
            if refund is not None and (refund.from_level > 1 or refund.per_level):
                leveled.append("cost.refund_on_kill")
            if self.crit.bonus_chance_per_level_percent is not None:
                leveled.append("crit")
            if self.target_distance is not None and self.target_distance.max_per_level != 0:
                leveled.append("target_distance")
            if leveled:
                raise ValueError(
                    f"nothing grows with the level at max_level 1 ({', '.join(leveled)}): raise max_level or drop "
                    "the per-level growth"
                )
        return self

    @model_validator(mode="after")
    def _school(self) -> SpellDef:
        if self.school is None:
            hits = [path for path, effect in self.all_effects() if effect.type in (DAMAGE, HEAL)]
            if hits:
                raise ValueError(
                    f"{hits[0]}: a spell that deals damage or heals names its school; only a spell that does "
                    "neither belongs to none"
                )
        return self

    @model_validator(mode="after")
    def _top_rank(self) -> SpellDef:
        top = self.max_level
        for path, effect in self.all_effects():
            if effect.type == DAMAGE and max(effect.armor_shred_at(top), effect.penetration_at(top)) > 100:
                raise ValueError(f"{path}: armor shred and penetration stay at most 100 % at max_level {top}")
            if (
                effect.type == DAMAGE
                and effect.against_effect is not None
                and effect.against_effect.damage_at(top) > 1000
            ):
                raise ValueError(
                    f"{path}.against_effect: stays at most 1000 % more damage at max_level {top}"
                )
            if effect.type == DASH and effect.strength_at(top) > MAX_STRENGTH + 1e-9:
                raise ValueError(
                    f"{path}: the dash's strength is {effect.strength_at(top):g} at max_level {top}, more than "
                    f"{MAX_STRENGTH:g}"
                )
            if effect.type == APPLY_EFFECT:
                if effect.duration_at(top) > MAX_APPLY_EFFECT_SECONDS:
                    raise ValueError(
                        f"{path}: lasts {effect.duration_at(top):g} s at max_level {top}, more than "
                        f"{MAX_APPLY_EFFECT_SECONDS:g}"
                    )
                if any(level > top for level in effect.stronger_at_levels):
                    raise ValueError(
                        f"{path}.stronger_at_levels: a level above max_level {top} is never reached"
                    )
        if self.crit.bonus_chance_at(top) > 100:
            raise ValueError(f"crit: the bonus chance stays at most 100 % at max_level {top}")
        if self.cooldown_at(top) < -1e-9:
            raise ValueError(
                f"cooldown_per_level_seconds: the cooldown is {self.cooldown_at(top):g} s at max_level {top}; it "
                "stays 0 or more"
            )
        refund = self.cost.refund_on_kill if self.cost is not None else None
        if refund is not None and refund.from_level > top:
            raise ValueError(f"cost.refund_on_kill.from_level: a rank above max_level {top} is never reached")
        if self.bonus is not None:
            field, passive = self.bonus
            if passive.crit_chance is not None and passive.crit_chance.chance_at(top) > 100:
                raise ValueError(f"{field}.crit_chance stays at most 100 % at max_level {top}")
            if passive.block_cooldown is not None and passive.block_cooldown.from_level > top:
                raise ValueError(
                    f"{field}.block_cooldown.from_level: a rank above max_level {top} is never reached"
                )
            for n, bonus in enumerate(passive.splash_radius):
                if bonus.from_level > top:
                    raise ValueError(
                        f"{field}.splash_radius.{n}.from_level: a rank above max_level {top} is never reached"
                    )
            for n, proc in enumerate(passive.procs):
                if proc.apply_effect is not None and proc.apply_effect.duration_at(top) > MAX_EFFECT_SECONDS:
                    raise ValueError(
                        f"{field}.procs.{n}.apply_effect: lasts {proc.apply_effect.duration_at(top):g} s at max_level "
                        f"{top}, more than {MAX_EFFECT_SECONDS:g}"
                    )
                longer = proc.apply_effect.from_level if proc.apply_effect is not None else None
                if longer is not None and longer.level > top:
                    raise ValueError(
                        f"{field}.procs.{n}.apply_effect.from_level.level: a rank above max_level {top} is never "
                        "reached"
                    )
        return self

    @model_validator(mode="after")
    def _requirements(self) -> SpellDef:
        if len(set(self.requires)) != len(self.requires):
            raise ValueError("requires names each requirement once")
        if self.requires and self.npc_only:
            raise ValueError("requires is checked for players only; a mob or boss casts without it (RLM-499)")
        return self

    @model_validator(mode="after")
    def _player_channel(self) -> SpellDef:
        interval = getattr(self.cast, "interval_seconds", None)
        if (
            self.cast.type == "channel"
            and not self.npc_only
            and self.cast.cast_time_reduction != "adds_ticks"
            and abs(interval - PLAYER_CHANNEL_INTERVAL) > 1e-9
        ):
            raise ValueError(
                f"a player's channel ticks every {PLAYER_CHANNEL_INTERVAL:g} s (Matěj, 2026-10-29, RLM-518), not "
                f"every {interval:g} s, unless Cast Time Reduction adds to its ticks (cast_time_reduction: "
                "adds_ticks, RLM-572)"
            )
        return self

    @model_validator(mode="after")
    def _up_front(self) -> SpellDef:
        if self.cost is not None and self.cost.up_front is not None and self.cast.type != "channel":
            raise ValueError("cost.up_front is what a channel costs when it begins: the cast is a channel")
        return self

    def cooldown_at(self, level: int) -> float:
        """The spell's own cooldown at rank ``level``, in seconds, before Cooldown Reduction."""
        return self.cooldown_seconds + (self.cooldown_per_level_seconds or 0) * (level - 1)

    @model_validator(mode="after")
    def _visuals(self) -> SpellDef:
        models = [path for path, effect in self.all_effects() if getattr(effect, "model", None) is not None]
        if self.visuals is None:
            if models:
                raise ValueError(
                    f"a projectile's model is drawn with the material of the spell's look: name visuals.look, or "
                    f"drop the model of {', '.join(models)}"
                )
            return self
        forming = self.visuals.forming
        if forming in FORMS_MODEL:
            first = self.effects[0] if self.effects else None
            if (
                self.cast.type != "cast_time"
                or first is None
                or first.type != PROJECTILE
                or first.model is None
            ):
                raise ValueError(
                    f"visuals.forming: {forming} forms the spell's projectile during a cast time, so the cast is a "
                    "cast_time and the first effect a projectile with a model"
                )
        elif forming is not None and self.cast.type not in ("cast_time", "channel"):
            raise ValueError(f"visuals.forming: {forming} shows during a cast time or a channel")
        return self

    @property
    def forms_projectile(self) -> bool:
        """Whether its first effect, a projectile, forms in the caster's hands during its cast time."""
        return self.visuals is not None and self.visuals.forming in FORMS_MODEL

    @model_validator(mode="after")
    def _npc_targeting(self) -> SpellDef:
        if self.targeting.type in NPC_TARGETING and not self.npc_only:
            raise ValueError(f"{self.targeting.type} chooses a mob's target, so the spell is npc_only: true")
        return self

    @model_validator(mode="after")
    def _target_distance(self) -> SpellDef:
        distance = self.target_distance
        if distance is None:
            return self
        reach = getattr(self.targeting, "range", None)
        if self.targeting.type != ENEMY or reach is None:
            raise ValueError(
                "target_distance is how far an enemy target is: the targeting is an enemy with a range"
            )
        if distance.min >= distance.max:
            raise ValueError(f"target_distance: min {distance.min:g} is nearer than max {distance.max:g}")
        farthest = distance.max_at(self.max_level)
        if abs(reach - farthest) > 1e-9:
            raise ValueError(
                f"targeting.range is the farthest any rank reaches, target_distance's {farthest:g} blocks at "
                f"max_level {self.max_level}, not {reach:g}"
            )
        return self

    @model_validator(mode="after")
    def _heal_on_caster(self) -> SpellDef:
        for path, effect in self.all_effects():
            if effect.type == HEAL and effect.on_caster and path.count(".") > 1:
                raise ValueError(
                    f"{path}.on_caster: a heal of the caster is one of the spell's own effects, run once; inside "
                    "a projectile, an area, a melee shape, a cone, a charge or a lunge it would run for every entity reached"
                )
        return self

    @model_validator(mode="after")
    def _lunge(self) -> SpellDef:
        lunges = [n for n, effect in enumerate(self.effects) if effect.type == LUNGE]
        if not lunges:
            return self
        if len(lunges) > 1:
            raise ValueError(f"a spell has at most one {LUNGE}: a second one would replace the first")
        if not self.npc_only:
            raise ValueError(f"npc_only: {LUNGE} moves a mob on the server, so the spell is npc_only: true")
        if self.targeting.type != GROUND_POINT:
            raise ValueError(
                f"targeting.type: {LUNGE} goes along a fixed line through a spot on the ground, so the targeting is "
                f"{GROUND_POINT}, not {self.targeting.type}"
            )
        if self.cast.type == "channel":
            raise ValueError(
                f"cast.type: a channel would start its {LUNGE} again at every tick; the cast is instant or a cast_time"
            )
        return self

    @model_validator(mode="after")
    def _one_summon(self) -> SpellDef:
        if sum(effect.type == SUMMON for effect in self.effects) > 1:
            raise ValueError(
                f"a spell has at most one {SUMMON}: max_alive counts every summon of the spell, whichever brought it"
            )
        return self

    @model_validator(mode="after")
    def _placeholders(self) -> SpellDef:
        text = self.description.en_us
        if _PLACEHOLDER.sub("", text).count("{") or _PLACEHOLDER.sub("", text).count("}"):
            raise ValueError("description: a brace that opens or closes no {placeholder}")
        if self.bonus is not None:
            self._passive_placeholders()
            return self
        for name in self.placeholders():
            if ATTRIBUTE_BONUS.fullmatch(name):
                if self.first_effect(APPLY_EFFECT) is None:
                    raise ValueError(
                        f"description: {{{name}}} needs a {APPLY_EFFECT} effect, and the spell has none"
                    )
                continue
            if name not in PLACEHOLDERS:
                raise ValueError(
                    f"description: unknown placeholder {{{name}}}; known: {', '.join(PLACEHOLDERS)} and "
                    "bonus_<attribute>"
                )
            if name == "crit_chance":
                if self.crit.bonus_chance_at(self.max_level) == 0:
                    raise ValueError(
                        "description: {crit_chance} reads the crit's bonus chance, and the spell has none"
                    )
                continue
            if name in _SPELL_PLACEHOLDERS:
                reads, present = _SPELL_PLACEHOLDERS[name]
                if not present(self):
                    raise ValueError(f"description: {{{name}}} reads {reads}, and the spell has none")
                continue
            needed = _PLACEHOLDER_EFFECT[name]
            first = self.first_effect(needed)
            if name == "radius" and first is None:
                needed = f"{AREA}, {CONE}, {CHARGE} or {LUNGE}"
                first = self.first_effect(CONE) or self.first_effect(CHARGE) or self.first_effect(LUNGE)
                if (
                    first is not None
                    and first.type == LUNGE
                    and first.landing is None
                    and first.contact is None
                ):
                    raise ValueError(
                        f"description: {{radius}} reads the {LUNGE}'s landing or contact, and it has neither"
                    )
            if first is None:
                raise ValueError(f"description: {{{name}}} needs a {needed} effect, and the spell has none")
            field = _FIELD_PLACEHOLDERS.get(name)
            if field is not None and getattr(first, field) is None:
                raise ValueError(
                    f"description: {{{name}}} reads the first {needed.removeprefix(f'{MOD_ID}:')} effect's {field}, "
                    "which it lacks"
                )
        return self

    def _passive_placeholders(self) -> None:
        assert self.bonus is not None
        kind, passive = self.bonus
        attributes = {modifier.attribute.split(":", 1)[1] for modifier in passive.modifiers}
        present = {
            "bonus": bool(passive.modifiers),
            "spell_damage": bool(passive.spell_damage),
            "crit_chance": passive.crit_chance is not None,
            "block_cooldown": passive.block_cooldown is not None,
            "block_cooldown_rank": passive.block_cooldown is not None,
            "splash_radius": bool(passive.splash_radius),
            "splash_radius_rank": bool(passive.splash_radius),
            "proc_chance": bool(passive.procs),
            "proc_duration": bool(passive.procs)
            and (passive.procs[0].apply_effect is not None or passive.procs[0].damage_over_time is not None),
            "proc_cooldown": bool(passive.procs) and passive.procs[0].cooldown_seconds > 0,
            "proc_damage": bool(passive.procs) and passive.procs[0].damage_over_time is not None,
        }
        for name in self.placeholders():
            attribute = ATTRIBUTE_BONUS.fullmatch(name)
            if attribute is not None:
                # {bonus_<attribute>} (RLM-596): the modifier on that attribute, by the id's path.
                if attribute.group(1) not in attributes:
                    raise ValueError(
                        f"description: {{{name}}} reads the {kind}'s modifier on {attribute.group(1)}, and it has none"
                    )
                continue
            if name not in PASSIVE_PLACEHOLDERS:
                raise ValueError(
                    f"description: unknown placeholder {{{name}}} for a {kind} spell; known: "
                    f"{', '.join(PASSIVE_PLACEHOLDERS)} and bonus_<attribute>"
                )
            if not present[name]:
                raise ValueError(f"description: {{{name}}} reads a part of the {kind} it does not have")

    def placeholders(self) -> list[str]:
        """The names of the placeholders in the description, in order."""
        return _PLACEHOLDER.findall(self.description.en_us)

    def first_effect(self, effect_type: str) -> BaseModel | None:
        """The first effect of ``effect_type`` in ``all_effects`` order, what a placeholder reads."""
        return next((effect for _, effect in self.all_effects() if effect.type == effect_type), None)

    def all_effects(self) -> list[tuple[str, BaseModel]]:
        """Every effect with its path, those that another one runs (a projectile, an area, a lunge) included."""
        found: list[tuple[str, BaseModel]] = []
        for n, effect in enumerate(self.effects):
            found.append((f"effects.{n}", effect))
            found += [(f"effects.{n}.{path}", inner) for path, inner, _ in inner_effects(effect)]
        return found


# Whom the effects an effect runs itself act on: an enemy or ally it reaches, or its caster.
Reached = Literal["reached", "caster"]


def inner_effects(effect: BaseModel) -> list[tuple[str, BaseModel, Reached]]:
    """The effects that ``effect`` runs itself, in the game's order (``SpellText#allEffects``): each one's path within
    it, and whether it acts on those it reaches or on its caster, as a lunge's ``end_effects`` do."""
    if effect.type != LUNGE:
        return [(f"effects.{m}", inner, "reached") for m, inner in enumerate(getattr(effect, "effects", ()))]
    found: list[tuple[str, BaseModel, Reached]] = []
    for name in ("contact", "landing"):
        reach = getattr(effect, name)
        if reach is not None:
            found += [(f"{name}.effects.{m}", inner, "reached") for m, inner in enumerate(reach.effects)]
    for name in ("end_effects", "blocked_effects"):
        found += [(f"{name}.{m}", inner, "caster") for m, inner in enumerate(getattr(effect, name) or ())]
    return found


def target_reach(spell: SpellDef) -> float | None:
    """How far from its caster ``spell`` reaches an enemy, in blocks: its range, or for a spell on the caster itself the
    radius of the area it lands first, unless that helps allies or kin; None for one that reaches no enemy."""
    if spell.targeting.type != SELF:
        return getattr(spell.targeting, "range", None)
    first = spell.effects[0] if spell.effects else None
    if first is None or first.type != AREA or first.affects != "enemies":
        return None
    return first.radius


def _grows_with_level(effect: BaseModel) -> bool:
    """Whether an effect has anything that grows with the spell level."""
    return (
        getattr(effect, "per_level", 0) != 0
        or getattr(effect, "strength_per_level", 0) != 0
        or getattr(effect, "attack_damage_per_level_percent", None) is not None
        or getattr(effect, "spell_power_per_level_percent", None) is not None
        or getattr(effect, "max_health_per_level_percent", None) is not None
        or getattr(effect, "armor_shred_per_level_percent", None) is not None
        or getattr(effect, "penetration_per_level_percent", None) is not None
        or getattr(getattr(effect, "against_effect", None), "damage_per_level_percent", None) is not None
        or getattr(effect, "duration_per_level_seconds", None) is not None
        or bool(getattr(effect, "stronger_at_levels", ()))
    )
