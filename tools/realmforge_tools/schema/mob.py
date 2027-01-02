"""Custom mobs: ``content/mobs/<id>.yaml``, our own entity types (architecture 14.2, W3, RLM-33).

Entity types are a static registry, so each mob becomes a generated registration of the archetype it picks, a Java
class with its AI (``mob/custom/``): ``melee`` fights in melee and may cast a few abilities between its hits
(RLM-931), ``caster`` casts its spells through the spell engine
and steps between its casts, and ``boss`` is the body of a boss (``boss/BossMob``), which fights in melee or keeps
its distance and casts the abilities of its phases from its entry in ``content/bosses/`` (W5, architecture 14.3).
``slime`` is vanilla's slime in our own look (``SlimeMob``, RLM-350): it jumps, hurts what it touches and splits into
smaller ones. Everything else is the mob's data: its name, size, attributes, how it idles and hits, its sounds, how it breaks apart, its loot (a vanilla
loot table, ``data/realmforge/loot_table/entities/<id>.json``, one per variant), its variants and its look: its own
model and textures from ``art/models/entity/`` (``model.art``, RLM-743), another mob's (``model.like``, RLM-822), or a
placeholder's build, surface and colours until it has them. A custom mob is hostile, so it gets a level and its scaling
like every hostile mob (architecture 14.1).
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    ResourceId,
    Seconds,
    StrictModel,
    UniqueResourceIds,
)
from realmforge_tools.schema.spell_school import HexColor

PositiveSize = Annotated[float, Field(ge=0.3, le=4.0, allow_inf_nan=False)]

# The archetype classes in mob/custom/, and boss's in boss/ (generate/mobs.py names them).
ARCHETYPES = ("melee", "caster", "boss", "slime")
BOSS = "boss"
SLIME = "slime"
# The sizes a slime spawns with (vanilla's Slime#finalizeSpawn); a split halves them. The smallest is its hitbox in YAML
# and drops its loot, the largest has the attributes in YAML.
SLIME_SIZES = (1, 2, 4)
# NeoForge's tag of bosses, which Neat and our mob levels read (architecture 14.3); every boss's body joins it.
BOSSES_TAG = "c:bosses"
MAX_DROP_COUNT = 64
MAX_LOOTING_COUNT = 8
MAX_KNOCK_UP = 3.0
MIN_ATTACK_INTERVAL = 0.25
MAX_ATTACK_INTERVAL = 5.0
MAX_ABILITIES = 3
MAX_ABILITY_RANGE = 64.0
MIN_RANGED_REACH = 4.0
MAX_RANGED_REACH = 32.0
LURK = "lurk"
MAX_WAKE_RANGE = 16.0
MIN_WAKE_SECONDS = 0.25
MAX_WAKE_SECONDS = 5.0
MIN_SLEEP_AFTER = 1.0
MAX_SLEEP_AFTER = 60.0

# Loot that is there only so a drop does not look empty (the vision's "trash loot like iron nuggets"): a mob never
# drops it (architecture principle 10). Validation refuses these items in a mob's loot.
TRASH_LOOT = frozenset(
    {
        "minecraft:stick",
        "minecraft:iron_nugget",
        "minecraft:gold_nugget",
        "minecraft:copper_nugget",
        "minecraft:rotten_flesh",
        "minecraft:poisonous_potato",
        "minecraft:dead_bush",
        "minecraft:dirt",
        "minecraft:gravel",
        "minecraft:cobblestone",
        "minecraft:cobbled_deepslate",
        "minecraft:wheat_seeds",
    }
)


class MobSizeDef(StrictModel):
    """The mob's hitbox in blocks; the placeholder model fills it. A slime's is its smallest size's: twice and four times
    that for the larger ones."""

    width: PositiveSize = Field(description="Width (and depth) in blocks, 0.3 to 4.")
    height: float = Field(ge=0.3, le=6.0, allow_inf_nan=False, description="Height in blocks, 0.3 to 6.")


class MobAttributesDef(StrictModel):
    """The mob's vanilla attributes at level 1; its level scales health, armor and damage (architecture 14.1). A slime's
    are its largest size's: one of size 2 has a quarter of the health, half the damage and two thirds of the speed, one
    of size 1 a sixteenth, a quarter (it never hits) and half, as vanilla's slimes."""

    max_health: float = Field(gt=0, le=1024, allow_inf_nan=False, description="Health points (2 per heart).")
    attack_damage: float = Field(
        ge=0, le=100, allow_inf_nan=False, description="Damage of a melee hit, in health points."
    )
    armor: float = Field(default=0, ge=0, le=30, allow_inf_nan=False, description="Armor points, 0 to 30.")
    movement_speed: float = Field(
        ge=0.05, le=0.5, allow_inf_nan=False, description="Vanilla's movement speed: a zombie's is 0.23."
    )
    follow_range: float = Field(
        default=16,
        ge=4,
        le=64,
        allow_inf_nan=False,
        description="How far in blocks it notices a player and follows its target.",
    )
    knockback_resistance_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="The share of knockback it shrugs off, 0 to 100.",
    )
    armor_shred_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="The share of a player's armor its hits ignore (realmforge:armor_shred), 0 to 100; its spells add "
        "their own (RLM-580: Astone's 15).",
    )
    magic_shield_damage_percent: float = Field(
        default=0,
        ge=0,
        le=1000,
        allow_inf_nan=False,
        description="How much more of a magic shield its hits drain (realmforge:magic_shield_damage), in percent; its "
        "spells add their own (RLM-580: Astone's 15).",
    )
    armor_wear_reduction_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="How much less its hits wear a target's armor (realmforge:armor_wear_reduction), 0 to 100 "
        "(RLM-580: Astone's 50).",
    )
    spell_resistance_percent: float = Field(
        default=0,
        ge=0,
        le=75,
        allow_inf_nan=False,
        description="Less damage from every magic school (realmforge:spell_resistance), 0 to 75, the stat's cap "
        "(RLM-616: Astone's 10).",
    )


class KitingDef(StrictModel):
    """How a caster moves between two casts (research BM-22): a quick step of ``step_blocks``, away from its target
    when it stays in range there, otherwise around the target or a little toward it, so the next cast is in range and
    in sight again. The mob AI's reusable kiting (``mob/ai/Kiting``)."""

    step_blocks: float = Field(
        default=2, ge=1, le=6, allow_inf_nan=False, description="How far one step goes, in blocks: 1 to 6."
    )
    speed_percent: float = Field(
        default=150,
        ge=50,
        le=300,
        allow_inf_nan=False,
        description="How fast it steps, in percent of its walking speed: 50 to 300.",
    )


class CasterDef(StrictModel):
    """What a caster casts and how it fights: it casts each spell at its target whenever the spell is ready and the
    target is in range and in sight, in the listed order. While it casts it stands still and faces its target; a
    target out of range or out of sight sends it after the target until it can cast again."""

    spells: UniqueResourceIds = Field(
        min_length=1,
        description="Its spells, by id (realmforge:<id>), most important first. Each targets an enemy, or is an area "
        "round itself that helps its kin (an area's kin, RLM-754), which it casts only while one near it lacks the "
        "help; at least one targets an enemy.",
    )
    kiting: KitingDef | None = Field(
        default=None, description="Its step between two casts; without it, it stands where it cast."
    )


class MobAbilityDef(StrictModel):
    """A spell a melee mob casts between its hits (RLM-931), whenever it is ready and its target stands within the
    ability's range window, measured across the ground."""

    spell: ResourceId = Field(
        description="The spell, realmforge:<id> (content/spells/): npc_only, at its target (current_target), at the "
        "spot its target stands on (ground_point) or on itself (self)."
    )
    min_range: float = Field(
        default=0,
        ge=0,
        le=MAX_ABILITY_RANGE,
        allow_inf_nan=False,
        description="How far away its target is at least, in blocks across the ground; 0 (the default): however near.",
    )
    max_range: float | None = Field(
        default=None,
        gt=0,
        le=MAX_ABILITY_RANGE,
        allow_inf_nan=False,
        description="How far away its target is at most, in blocks across the ground, no farther than the spell "
        "reaches: its range, or the radius of an area round the mob itself. The default is that reach; a spell on "
        "itself without such an area has none, so its ability names it.",
    )
    cooldown_seconds: Seconds = Field(
        default=0,
        description="The ability's own pause between two casts, on top of the spell's cooldown; 0 (the default): the "
        "spell's cooldown alone.",
    )


class MeleeDef(StrictModel):
    """How a melee mob, or a boss, hits, and what a melee mob casts between its hits."""

    attack_interval_seconds: Seconds = Field(
        default=1.0,
        description="The time between two of its hits, in seconds: vanilla's monsters hit every 1 s.",
    )
    knock_up_blocks: float = Field(
        default=0,
        ge=0,
        le=MAX_KNOCK_UP,
        allow_inf_nan=False,
        description="How high each hit throws its target, in blocks, on top of vanilla's knockback; 0 for none.",
    )
    abilities: list[MobAbilityDef] = Field(
        default_factory=list,
        max_length=MAX_ABILITIES,
        description="What a melee mob casts between its hits, most important first, at most 3 (RLM-931). While it "
        "casts it stands and hits nothing, and its next hit comes one attack interval after the cast at the "
        "earliest. Not for a boss, whose abilities are its phases' (content/bosses/).",
    )

    @model_validator(mode="after")
    def _interval(self) -> MeleeDef:
        if not MIN_ATTACK_INTERVAL <= self.attack_interval_seconds <= MAX_ATTACK_INTERVAL:
            raise ValueError(
                f"attack_interval_seconds is {MIN_ATTACK_INTERVAL:g} to {MAX_ATTACK_INTERVAL:g} seconds"
            )
        return self

    @model_validator(mode="after")
    def _unique_spells(self) -> MeleeDef:
        spells = [ability.spell for ability in self.abilities]
        repeated = sorted({spell for spell in spells if spells.count(spell) > 1})
        if repeated:
            raise ValueError(f"one ability per spell: {', '.join(repeated)}")
        return self


class RangedDef(StrictModel):
    """How a boss that fights from a distance keeps it (RLM-821): it never hits in melee. It stands and faces its
    target while it sees it within ``reach_blocks``, and walks towards one out of sight or farther away, never out of
    its arena."""

    reach_blocks: float = Field(
        ge=MIN_RANGED_REACH,
        le=MAX_RANGED_REACH,
        allow_inf_nan=False,
        description="How near its target it stands and casts, in blocks, 4 to 32: no farther than its abilities reach.",
    )


class LurkDef(StrictModel):
    """How a mob that lurks (``idle: lurk``, RLM-934) sleeps and wakes. It lies curled up like a rock from its spawn on,
    until a player in survival or adventure mode comes near or something hurts it, and lies down again where it stands
    once it has had no target for a while and no such player is near."""

    wake_range_blocks: float = Field(
        ge=1,
        le=MAX_WAKE_RANGE,
        allow_inf_nan=False,
        description="How near a player wakes it, in blocks in every direction, seen or not: 1 to 16.",
    )
    wake_seconds: Seconds = Field(
        description="How long waking takes, 0.25 to 5 s: it uncurls, and neither moves nor attacks."
    )
    sleep_after_seconds: Seconds = Field(
        description="How long it has no target before it lies down again, 1 to 60 s."
    )
    wake_sound: ResourceId | None = Field(
        default=None, description="The sound event it plays as it starts to wake; none when left out."
    )

    @model_validator(mode="after")
    def _durations(self) -> LurkDef:
        if not MIN_WAKE_SECONDS <= self.wake_seconds <= MAX_WAKE_SECONDS:
            raise ValueError(f"wake_seconds is {MIN_WAKE_SECONDS:g} to {MAX_WAKE_SECONDS:g} seconds")
        if not MIN_SLEEP_AFTER <= self.sleep_after_seconds <= MAX_SLEEP_AFTER:
            raise ValueError(f"sleep_after_seconds is {MIN_SLEEP_AFTER:g} to {MAX_SLEEP_AFTER:g} seconds")
        return self


class EnrageDef(StrictModel):
    """An effect the mob gives itself once in its life, when its health falls below a share (RLM-754; the Hewn
    Sentinel's Enraged). It lasts until the mob dies."""

    effect: ResourceId = Field(description="The status effect it gets, e.g. realmforge:enraged.")
    below_health_percent: float = Field(
        gt=0,
        lt=100,
        allow_inf_nan=False,
        description="The share of its max health below which it gets the effect, in percent.",
    )
    level: int = Field(
        default=1,
        ge=1,
        le=10,
        description="The effect's level, 1 for the first (the Hewn Sentinel: 2, Enraged II).",
    )


class DropCountDef(StrictModel):
    """How many of the item one drop gives: a whole number from ``min`` to ``max``, each as likely. A ``min`` of 0
    sometimes gives none, as vanilla's witch drops 0 to 2 glowstone dust; Looting's extra still counts then."""

    min: int = Field(ge=0, le=MAX_DROP_COUNT)
    max: int = Field(ge=1, le=MAX_DROP_COUNT)

    @model_validator(mode="after")
    def _ordered(self) -> DropCountDef:
        if self.min > self.max:
            raise ValueError(f"min ({self.min}) is more than max ({self.max})")
        return self


class DropDef(StrictModel):
    """How one drop rolls when a mob dies: on its own, so drops never crowd each other out. Looting raises it as
    vanilla's drops: more of the item, a better chance, or both."""

    count: DropCountDef = Field(
        default=DropCountDef(min=1, max=1), description="How many: from min to max, 1 by default."
    )
    chance_percent: float = Field(
        default=100,
        gt=0,
        le=100,
        allow_inf_nan=False,
        description="The chance it drops at all, in percent: 100 by default.",
    )
    looting_count: int = Field(
        default=0,
        ge=0,
        le=MAX_LOOTING_COUNT,
        description="Each level of Looting adds 0 to this many more of the item (vanilla's 0 to 1 for most drops).",
    )
    looting_chance_percent: float = Field(
        default=0,
        ge=0,
        le=100,
        allow_inf_nan=False,
        description="Each level of Looting adds this much to the chance, in percent points.",
    )

    @model_validator(mode="after")
    def _looting(self) -> DropDef:
        if self.looting_chance_percent > 0 and self.chance_percent >= 100:
            raise ValueError("looting_chance_percent raises a chance below 100 percent")
        return self


class MobDropDef(DropDef):
    """One item the mob may drop when it dies. Every drop is worth having (the vision: no trash loot)."""

    item: ResourceId = Field(description="The item, e.g. minecraft:iron_ingot.")


class MobSoundsDef(StrictModel):
    """The sounds it makes, by sound event id (ours from content/sounds/, or vanilla's); a sound left out is
    vanilla's for hostile mobs (none for ambient, and the step sound of the block it walks on)."""

    ambient: ResourceId | None = Field(default=None, description="Now and then while it lives.")
    hurt: ResourceId | None = Field(default=None, description="When it is hurt.")
    death: ResourceId | None = Field(default=None, description="When it dies.")
    step: ResourceId | Literal["silent"] | None = Field(
        default=None, description="Each step it takes; silent: it walks without a sound."
    )
    attack: ResourceId | None = Field(
        default=None,
        description="Each melee attack, as it swings (a melee mob's or a boss's with melee); none when left out (RLM-621). "
        "A slime's: each time its touch hurts.",
    )
    jump: ResourceId | None = Field(default=None, description="A slime's only: each jump.")
    land: ResourceId | None = Field(default=None, description="A slime's only: each landing.")
    split: ResourceId | None = Field(
        default=None,
        description="A slime's only: when one that is not the smallest dies and splits; death is the smallest's.",
    )


class MobVariantDef(StrictModel):
    """One kind of the mob, rolled when it spawns and kept for its life: its own texture (``<id>_<variant>``, or its
    accent colour in the placeholder's), and drops on top of the mob's own."""

    id: ContentId = Field(description="The variant's id, e.g. sapphire.")
    weight: int = Field(default=1, ge=1, le=1000, description="How likely it is against the other variants.")
    accent: HexColor | None = Field(
        default=None,
        description='Its colour in the placeholder texture: pupils and gems, "#RRGGBB". Every variant of a '
        "placeholder has one, and none of a mob with model.art or model.like, whose variants have textures.",
    )
    loot: list[MobDropDef] = Field(
        default_factory=list, description="What this variant drops besides the mob's own."
    )


# The rigs of a mob's model (RLM-933) and the builds of each: the bones are art/mob_models.py's.
BIPED = "biped"
QUADRUPED = "quadruped"
BIPED_BUILDS = ("humanoid", "slim", "golem")
QUADRUPED_BUILDS = ("hound", "boulder")


class MobArtDef(StrictModel):
    """What the pipeline cannot read off a mob's own model (``art/models/entity/<id>.geo.json``)."""

    hand_height: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="Every mob with arms names it, a slime and a quadruped have none. How high above its feet the middle of its hands is while its arms hang down, in model pixels "
        "(16 a block). A projectile that its spell forms grows there once the arms are raised.",
    )


class MobModelDef(StrictModel):
    """The mob's look: its own model and textures (``art``), another mob's (``like``), or a placeholder until it has
    them: a build that fills the hitbox, a surface, eyes and colours."""

    like: ResourceId | None = Field(
        default=None,
        description="Another custom mob, e.g. realmforge:astone, whose model, textures and animations it uses "
        "(RLM-822): a boss's mirror image. Alone in model. That mob has a look of its own, the same size and the same "
        "variants.",
    )
    art: MobArtDef | None = Field(
        default=None,
        description="Its own model and textures, art/models/entity/<id>.geo.json and <id>.png (or "
        "<id>_<variant>.png for each variant), take the placeholder's place. Beside it only rig and build stay.",
    )
    rig: Literal["biped", "quadruped"] = Field(
        default="biped",
        description="The bones its animations turn (RLM-933), all children of its body. biped: head, left_arm, "
        "right_arm, left_leg, right_leg; quadruped: head, front_left_leg, front_right_leg, back_left_leg, "
        "back_right_leg, without hands. A model may have more bones (a tail, a jaw).",
    )
    build: Literal["humanoid", "slim", "golem", "hound", "boulder"] = Field(
        default="humanoid",
        description="A biped's: humanoid: legs, body and head in thirds; slim: an enderman's long legs and arms, a "
        "tall head; golem: a broad body with shells on its front and back, long thick arms and a big head. The arms of "
        "a golem, also of one with art, swing less as it walks. A quadruped names one of: hound: a long lean body on "
        "high legs, its muzzle before its chest; boulder: a big rounded body on short thick legs, its small head low. "
        "A quadruped with art moves as its build does: a hound trots and leaps stretched out, a boulder treads heavily "
        "and rolls.",
    )
    surface: Literal["speckled", "smooth", "mossy_bricks"] = Field(
        default="speckled",
        description="speckled stone; smooth stone; mossy stone bricks with moss clumps and strands hanging off, and "
        "gems (the variant's accent) in long cracks of the shells.",
    )
    eyes: Literal["dot", "tall", "gem"] = Field(
        default="dot",
        description="dot: one bright pixel each; tall: two bright pixels each; gem: 2x3 white with a two-pixel pupil "
        "in the variant's accent.",
    )
    color: HexColor | None = Field(
        default=None, description='The placeholder\'s main colour, "#RRGGBB"; it needs one.'
    )
    moss: HexColor = Field(default="#56702F", description='The moss of mossy_bricks, "#RRGGBB".')
    arm_thickness: int | None = Field(
        default=None,
        ge=2,
        le=12,
        description="The arms' width and depth in texture pixels, 2 to 12 (a player's are 4); by default the "
        "build's: a golem's are 4, a slim mob's 2, a humanoid's grow with its width. Their length stays the build's.",
    )

    @model_validator(mode="after")
    def _one_look(self) -> MobModelDef:
        if self.like is not None:
            extra = sorted(self.model_fields_set - {"like"})
            if extra:
                raise ValueError(
                    f"a mob that looks like another has only like in its model, no {', '.join(extra)}"
                )
            return self
        if (self.build in QUADRUPED_BUILDS) != (self.rig == QUADRUPED):
            builds = QUADRUPED_BUILDS if self.rig == QUADRUPED else BIPED_BUILDS
            raise ValueError(f"the build of a {self.rig} is {' or '.join(builds)}, not {self.build}")
        if self.rig == QUADRUPED and self.arm_thickness is not None:
            raise ValueError("a quadruped has no arms: leave arm_thickness out")
        if self.rig == QUADRUPED and self.art is not None and self.art.hand_height is not None:
            raise ValueError("a quadruped has no hands: leave model.art.hand_height out")
        if self.art is None:
            if self.color is None:
                raise ValueError(
                    "a placeholder needs its color; a mob with its own model has art, or another's like"
                )
            return self
        extra = sorted(self.model_fields_set - {"art", "rig", "build"})
        if extra:
            raise ValueError(
                f"only a placeholder has {', '.join(extra)}: a mob with art keeps only rig and build"
            )
        return self


class MobDef(StrictModel):
    """A custom mob, ``realmforge:<id>``: an entity type of one archetype with its data. Its name is the entity
    type's translation, ``entity.realmforge.<id>``, shown in Neat's card, Jade's tooltip and death messages."""

    id: ContentId
    name: LocalizedText = Field(description="The mob's name, Title Case (lore style guide).")
    archetype: Literal["melee", "caster", "boss", "slime"] = Field(
        description="melee: walks up to its target and hits it; caster: casts its spells from a distance; boss: the "
        "body of a boss, which hits in melee or keeps its distance (ranged) and casts its phases' abilities (content/bosses/); "
        "slime: jumps, hurts what it touches and splits in three sizes, as vanilla's slime."
    )
    size: MobSizeDef
    attributes: MobAttributesDef
    idle: Literal["stroll", "guard", "lurk"] = Field(
        default="stroll",
        description="stroll (the default): wanders while it has no target, as vanilla's mobs do, at the Zombified "
        "Piglin's speed; guard: stands at the spot where it spawned and walks back to it once it loses its target; "
        "lurk (RLM-934): lies still like a rock until a player comes near, for a melee mob on four legs (lurk says how). "
        "A boss always guards its arena, so it leaves this out.",
    )
    lurk: LurkDef | None = Field(
        default=None, description="How it sleeps and wakes; only with idle: lurk, which needs it."
    )
    melee: MeleeDef | None = Field(
        default=None,
        description="How a melee mob or a boss hits; only for archetypes melee and boss. A boss names exactly one of "
        "melee and ranged.",
    )
    ranged: RangedDef | None = Field(
        default=None,
        description="How a boss that fights from a distance keeps it, instead of melee (RLM-821); only for archetype "
        "boss.",
    )
    caster: CasterDef | None = Field(
        default=None, description="A caster's spells and steps; only for archetype caster."
    )
    enrage: EnrageDef | None = Field(
        default=None,
        description="An effect it gives itself once, when its health falls below a share (RLM-754). Not for a boss, "
        "whose phases do that.",
    )
    sounds: MobSoundsDef = Field(default=MobSoundsDef(), description="Its sounds.")
    death_particles: ResourceId | None = Field(
        default=None,
        description="A block, e.g. realmforge:vaultstone: the mob breaks apart into its particles when it dies, as a "
        "mined block does, and its body is gone at once.",
    )
    tags: UniqueResourceIds = Field(
        default_factory=list,
        description="The entity type tags it belongs to: ours, e.g. realmforge:stone_creatures, which a spell's "
        "projectile may spare, or vanilla's, e.g. minecraft:illager, whose members are allies. A boss joins c:bosses by "
        "itself.",
    )
    loot: list[MobDropDef] = Field(
        default_factory=list,
        description="What it may drop when it dies. Of a slime, only the smallest drops it.",
    )
    variants: list[MobVariantDef] = Field(
        default_factory=list, description="Its kinds, one rolled at spawn; none: a single kind."
    )
    model: MobModelDef = Field(description="Its model and texture: its own, another mob's, or a placeholder.")

    @model_validator(mode="after")
    def _archetype_fields(self) -> MobDef:
        if self.archetype == SLIME:
            self._check_slime()
        else:
            only = [name for name in ("jump", "land", "split") if getattr(self.sounds, name) is not None]
            if only:
                raise ValueError(f"sounds.{only[0]} is only for archetype slime, not {self.archetype}")
            if (
                self.model.art is not None
                and self.model.art.hand_height is None
                and self.model.rig != QUADRUPED
            ):
                raise ValueError("model.art names the hand_height of a mob with arms")
        if self.archetype == "caster" and self.caster is None:
            raise ValueError("a caster names its spells: caster: {spells: [...]}")
        if self.archetype != "caster" and self.caster is not None:
            raise ValueError(f"caster is only for archetype caster, not {self.archetype}")
        if self.archetype in ("caster", BOSS) and self.melee is not None and self.melee.abilities:
            instead = (
                "a boss's abilities are its phases' (content/bosses/)"
                if self.archetype == BOSS
                else "a caster's are its caster.spells"
            )
            raise ValueError(f"melee.abilities is only for archetype melee, not {self.archetype}: {instead}")
        if self.archetype == "caster" and self.melee is not None:
            raise ValueError("melee is only for archetypes melee and boss, not caster")
        if self.archetype == "caster" and self.sounds.attack is not None:
            raise ValueError("sounds.attack is only for archetypes melee and boss: a caster never swings")
        if self.archetype != BOSS and self.ranged is not None:
            raise ValueError(f"ranged is only for archetype boss, not {self.archetype}")
        if self.ranged is not None and self.sounds.attack is not None:
            raise ValueError("sounds.attack is only for a boss with melee: a ranged one never swings")
        if self.archetype == BOSS and self.enrage is not None:
            raise ValueError("a boss has phases instead of enrage (content/bosses/)")
        if self.archetype == BOSS and "idle" in self.model_fields_set:
            raise ValueError("a boss guards its arena: leave idle out")
        if self.idle == LURK and self.archetype != "melee":
            raise ValueError(f"idle: lurk is only for archetype melee, not {self.archetype}")
        if self.lurk is not None and self.idle != LURK:
            raise ValueError("lurk is only for a mob with idle: lurk")
        if self.idle == LURK and self.lurk is None:
            raise ValueError("a mob with idle: lurk says how in lurk: {wake_range_blocks, wake_seconds, ...}")
        if self.archetype == BOSS and (self.melee is None) == (self.ranged is None):
            raise ValueError(
                "a boss names exactly one of melee and ranged: how it hits, or how it keeps its distance"
            )
        ids = [variant.id for variant in self.variants]
        repeated = sorted({variant for variant in ids if ids.count(variant) > 1})
        if repeated:
            raise ValueError(f"one variant per id: {', '.join(repeated)}")
        if len(self.variants) == 1:
            raise ValueError("a mob of one kind needs no variants: name two or more, or none")
        if self.model.eyes == "gem" and not self.variants:
            raise ValueError("gem eyes take their pupils from the variants' accents: name the variants")
        for variant in self.variants:
            placeholder = self.model.art is None and self.model.like is None
            if (variant.accent is not None) != placeholder:
                raise ValueError(
                    f"variant {variant.id}: accent colours the placeholder's eyes and gems, so every variant of a "
                    "placeholder has one, and none of a mob with model.art or model.like"
                )
        for drops in [self.loot] + [self.loot + variant.loot for variant in self.variants]:
            items = [drop.item for drop in drops]
            repeated = sorted({item for item in items if items.count(item) > 1})
            if repeated:
                raise ValueError(f"one drop per item: {', '.join(repeated)}")
        return self

    def _check_slime(self) -> None:
        """A slime moves and hits as vanilla's, so it names nothing of how the other archetypes do."""
        fields = ("idle", "lurk", "melee", "ranged", "caster", "enrage", "variants")
        extra = [name for name in fields if name in self.model_fields_set]
        extra += [f"sounds.{name}" for name in ("ambient", "step") if getattr(self.sounds, name) is not None]
        if extra:
            raise ValueError(f"a slime moves and hits as vanilla's: it has no {', '.join(extra)}")
        if self.model.art is None or self.model.model_fields_set != {"art"}:
            raise ValueError("a slime has a model of its own and no build: model: {art: {}}")
        if self.model.art.hand_height is not None:
            raise ValueError("a slime has no hands: leave model.art.hand_height out")
        if self.death_particles is None:
            raise ValueError("a slime names its death_particles: it also throws them up as it lands")


def idle_of(mob: MobDef) -> str:
    """What ``mob`` does without a target: its ``idle``, or ``guard`` for a boss, which keeps to its arena."""
    return "guard" if mob.archetype == BOSS else mob.idle


def tags_of(mob: MobDef) -> list[str]:
    """The entity type tags ``mob`` joins: its own, and ``c:bosses`` for a boss's body."""
    return [*mob.tags, BOSSES_TAG] if mob.archetype == BOSS else list(mob.tags)


def melee_of(mob: MobDef) -> MeleeDef:
    """How ``mob`` hits: its ``melee``, or vanilla's defaults."""
    return mob.melee if mob.melee is not None else MeleeDef()


def mob_texture(mob: MobDef, variant: MobVariantDef | None) -> str:
    """The texture's name under ``textures/entity/``: the mob's id, a variant's ``<id>_<variant>``."""
    return mob.id if variant is None else f"{mob.id}_{variant.id}"


def mob_textures(mob: MobDef) -> list[str]:
    """The names of every texture of ``mob``: one, or one per variant."""
    return [mob_texture(mob, variant) for variant in mob.variants or [None]]


def mob_id(mob: str) -> str:
    """The full id of a mob in ``content/mobs/``: ``realmforge:<id>``."""
    return f"{MOD_ID}:{mob}"


def mob_description_id(mob: str) -> str:
    """The entity type's translation key, ``entity.realmforge.<id>`` (``EntityType#getDescriptionId``)."""
    return f"entity.{MOD_ID}.{mob}"


def mob_loot_table(mob: str, variant: str | None = None) -> str:
    """The loot table of the mob's entity type, vanilla's default: ``realmforge:entities/<id>``; a variant's,
    with the mob's own drops and its own: ``realmforge:entities/<id>/<variant>``."""
    return f"{MOD_ID}:entities/{mob}" if variant is None else f"{MOD_ID}:entities/{mob}/{variant}"
