"""Dimension rules: ``content/dimensions/<id>.yaml``, the datapack registry ``realmforge:dimension_rules``
(architecture 5.2, 14.1, 15.1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints, model_validator

from realmforge_tools.schema.common import ContentId, ResourceId, StrictModel, require_unique
from realmforge_tools.schema.requirement import RequirementDef

# The game reads these numbers as Java ints (world/MobLevelRule).
JAVA_INT_MAX = 2**31 - 1
# The most offsets either side of the player's level (world/MobLevelRule.MAX_SPREAD), and the largest weight
# (world/MobLevelRule.MAX_WEIGHT): far beyond any sensible rule, so a weight sum always fits an int.
MAX_SPREAD = 10
MAX_WEIGHT = 1000
# Vanilla's monster cap (MobCategory.MONSTER): a rule may lower it, not raise it, as vanilla stops trying at it.
VANILLA_MONSTER_CAP = 70
# What one natural spawn attempt of vanilla's brings at most (Mob#getMaxSpawnClusterSize): a rule may only lower it too.
VANILLA_MAX_PACK = 4
# The registry of world generation structures, which a structure floor names (or one of its tags).
WORLDGEN_STRUCTURE_REGISTRY = "minecraft:worldgen/structure"

# A structure, or a structure tag after "#": the game reads it with ExtraCodecs.TAG_OR_ELEMENT_ID.
StructureRef = Annotated[
    str,
    StringConstraints(pattern=r"^#?[a-z0-9_.-]+:[a-z0-9_./-]+$"),
    Field(
        description=(
            "A structure, e.g. minecraft:ancient_city, or a structure tag after #, e.g. #minecraft:village. "
            "Our own names for places are the tags of content/structures/, e.g. #realmforge:ancient_city. "
            "Validated against the ID universe."
        )
    ),
]

# A list of structures and structure tags without repeats.
UniqueStructureRefs = Annotated[
    list[StructureRef],
    AfterValidator(require_unique),
    Field(json_schema_extra={"uniqueItems": True}),
]


@dataclass(frozen=True)
class LevelChances:
    """The levels a mob may spawn at near a player, with their weights (not normalised): ``weights[i]`` is the
    weight of level ``lowest + i``."""

    lowest: int
    weights: tuple[int, ...]

    @property
    def highest(self) -> int:
        return self.lowest + len(self.weights) - 1


class StructureFloorDef(StrictModel):
    """A structure's floor (RLM-342): a mob that gets its level inside one of the structure's pieces is never below
    ``level``."""

    structure: StructureRef
    level: int = Field(
        ge=1,
        le=JAVA_INT_MAX,
        description=(
            "The lowest level of a mob that gets its level inside one of the structure's pieces: above the rule's "
            "entry_level, at most its max_level. A player below it meets every such mob at it."
        ),
    )


class MobLevelRuleDef(StrictModel):
    """How the level of a mob spawning in the dimension follows the nearest player (RLM-240, architecture 14.1):
    near the player's level, by ``weights`` for the offsets around it, never below its floor nor above
    ``max_level``. The floor is ``entry_level`` (the realm's), or the highest of ``structure_floors`` whose structure
    holds the spot (RLM-342)."""

    entry_level: int = Field(
        ge=1,
        le=JAVA_INT_MAX,
        description=(
            "The realm's floor: the level needed to enter it. No mob that spawns there is lower, and a player below "
            "it meets every mob at it. A mob that comes through a realm portal keeps the level it has."
        ),
    )
    max_level: int = Field(ge=1, le=JAVA_INT_MAX, description="The highest level a mob there gets.")
    weights: list[int] = Field(
        min_length=1,
        max_length=2 * MAX_SPREAD + 1,
        description=(
            "The weight of each offset from the nearest player's level, lowest first, the middle one for the "
            "player's own level: [5, 10, 20, 30, 20, 10, 5] is -3 to +3. An odd number of weights, each 1 to "
            f"{MAX_WEIGHT}; the floor and the cap drop offsets, and the rest share the chance by their weights."
        ),
    )
    structure_floors: list[StructureFloorDef] | None = Field(
        default=None,
        min_length=1,
        description=(
            "Optional: structures that raise the floor of the mobs they hold, each above entry_level, one entry per "
            "structure or tag. A mob that gets its level inside a piece of one of them is never below its level, "
            "and inside several, never below the highest."
        ),
    )

    @model_validator(mode="after")
    def _shape(self) -> MobLevelRuleDef:
        if self.entry_level > self.max_level:
            raise ValueError(f"entry_level {self.entry_level} is above max_level {self.max_level}")
        if len(self.weights) % 2 == 0:
            raise ValueError(
                f"weights needs an odd number of entries, the middle one for offset 0: {self.weights}"
            )
        if any(not 1 <= weight <= MAX_WEIGHT for weight in self.weights):
            raise ValueError(f"every weight must be 1 to {MAX_WEIGHT}: {self.weights}")
        seen: set[str] = set()
        for floor in self.structure_floors or []:
            if not self.entry_level < floor.level <= self.max_level:
                raise ValueError(
                    f"the floor of {floor.structure}, {floor.level}, must be above entry_level {self.entry_level} "
                    f"and at most max_level {self.max_level}"
                )
            if floor.structure in seen:
                raise ValueError(f"{floor.structure} has two structure floors")
            seen.add(floor.structure)
        return self

    @property
    def floors(self) -> list[int]:
        """Every floor a mob may get its level at: the realm's, then each structure's, without repeats."""
        floors = [self.entry_level]
        for floor in self.structure_floors or []:
            if floor.level not in floors:
                floors.append(floor.level)
        return floors

    @property
    def spread(self) -> int:
        """How many levels a mob may be above or below the player."""
        return len(self.weights) // 2

    def chances(self, player_level: int, floor: int | None = None) -> LevelChances:
        """The levels a mob spawning near a player of ``player_level`` may get where its floor is ``floor`` (the
        realm's ``entry_level`` when not given, or a structure's): the game's ``MobLevelRule`` computes the same. A
        player below the floor meets every mob at it; when the cap leaves no offset (a player far above it), every mob
        is at the cap."""
        floor = self.entry_level if floor is None else floor
        if not self.entry_level <= floor <= self.max_level:
            raise ValueError(f"floor {floor} is outside {self.entry_level} to {self.max_level}")
        if player_level < floor:
            return LevelChances(floor, (1,))
        lowest = max(floor, player_level - self.spread)
        highest = min(self.max_level, player_level + self.spread)
        if lowest > highest:
            return LevelChances(self.max_level, (1,))
        start = lowest - player_level + self.spread
        return LevelChances(lowest, tuple(self.weights[start : start + highest - lowest + 1]))


class DimensionRulesDef(StrictModel):
    """The gameplay rules of one dimension, which the ``dimension`` field names: the rule for mob levels, how
    many monsters spawn there by themselves and what a player needs to enter it. At most one entry per dimension."""

    id: ContentId
    dimension: ResourceId = Field(description="The dimension these rules are for, e.g. minecraft:overworld.")
    mob_levels: MobLevelRuleDef | None = Field(
        default=None,
        description="Optional: the level of mobs spawning there. Without it, mobs have no level.",
    )
    monster_cap: int | None = Field(
        default=None,
        ge=1,
        le=VANILLA_MONSTER_CAP,
        description=(
            "Optional: how many monsters may stand around a player before no more spawn there by themselves, 1 to "
            f"{VANILLA_MONSTER_CAP}. Without it, vanilla's {VANILLA_MONSTER_CAP}. Spawners, spawn eggs and commands are not held back."
        ),
    )
    max_pack: int | None = Field(
        default=None,
        ge=1,
        le=VANILLA_MAX_PACK,
        description=(
            "Optional: how many monsters one natural spawn attempt brings at most, whatever their types, 1 to "
            f"{VANILLA_MAX_PACK}. Vanilla's attempt makes up to three groups round one spot, so the groups of a biome's "
            f"spawners alone do not limit a pack. Without it, vanilla's {VANILLA_MAX_PACK} for most mobs."
        ),
    )
    access: list[RequirementDef] | None = Field(
        default=None,
        min_length=1,
        description=(
            "Optional: what a player needs to enter the dimension, every requirement at once; refused on every way "
            "in (a portal, a command, a warp). A realm's rules name its unlock advancement (realm portal spec)."
        ),
    )
