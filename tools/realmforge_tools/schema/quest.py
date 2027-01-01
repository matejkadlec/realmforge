"""Quests: ``content/quests/<id>.yaml``, the quest book that FTB Quests shows (architecture 16, ADR 0006).

A quest belongs to a chapter of ``content/chapters/``, stands at a position on the chapter's page, or on a quest page
of its own choice (``page``, ``content/quest_pages/``, RLM-712), waits for the quests it depends on, and is completed
by its tasks: items to bring (detected or consumed), an advancement, a statistic, kills (of an entity type or of a tag
of them), a structure to visit, a dimension to enter, a checkmark the player clicks, or one of our own (Q1-2, RLM-713):
a character level to reach, a dungeon to complete, a spell to cast, a boss to defeat, a realm portal's frame to raise, a
room of a dungeon to reach or a raid's wave to defeat (RLM-717). FTB Quests has no task type of ours (ADR 0006), so
each of our tasks becomes an advancement without a display, completed by one of our criteria triggers, that FTB Quests'
advancement task reads. What FTB Quests cannot count, kills inside a structure, blocks broken and a place inside a
structure reached, is counted by our mod in a custom statistic of the task's own, which FTB Quests' stat task reads
(``COUNTER_TASKS``, RLM-716). Its rewards are items and our own advancements, such as a realm's unlock
``realmforge:realm/<id>``, and its character XP, which nobody writes: the pipeline computes it from the quest's
``level`` and ``type`` (``quest_xp``, RLM-189; ``xp`` replaces it) and adds it as a ``CommandReward`` that runs our
operator command ``/realmforge xp quest``. A quest with ``buy`` is a purchase in the quest shop (Q1-4, RLM-424): the
book holds one quest per purchase at a price of its own, each taking that price in coins and giving the item, and a
purchase without a limit is one quest that starts over (RLM-886, ``book_quests``). A quest with ``sell`` takes items for
coins, again and again. A ``repeatable`` quest (RLM-712) takes items and gives its rewards again and again, without a limit. A chapter's last
quest says ``completes_chapter: true`` and grants the chapter's advancement ``realmforge:chapter/<id>``, which raises
the level cap (C2). Every advancement reward is per player and claims itself, so each member of an FTB Teams team gets
it (architecture 16, RLM-73).

A quest's data names its ``realm``, for a structure task its ``place``, and its ``level``, which a quest that sends the
player somewhere or after something (an errand: any task but a checkmark, a level or a spell) needs and which lies in its
realm's level band. The book shows none of them (Matěj, 2026-12-31, ADR 0090: players find that patronizing); the story
and the task list say what to do. Only a boss quest, one with ``equipment``, ends with its recommended level and
equipment. A realm's final boss quest says ``requires_mandatory: true``: it then also waits for every mandatory
(non-optional) quest of its realm in its chapter (RLM-367).

A text never types a level or a colour: levels come from data (``{level}`` in a description is the level task's), and the
words of ``content/quest_words/`` get their colour from the pipeline (``quest_words.py``), which also refuses them in
wrong capitals.

``generate/quests.py`` writes the quest book as FTB Quests 26.1.2's JSON5 files into ``pack/config/ftbquests/quests/``.
FTB Quests saves a player's progress under the ids of its chapters, quests, tasks and rewards: an id it cannot read, or
one that two objects share, is replaced by a random one, and the progress is lost. Every id is therefore derived from a
key (``object_id``): a chapter's, a page's, a page group's and a quest's from their content ids, a task's and a
reward's from the quest's id and the task's or reward's key, which defaults to its type and target
(``item:minecraft:diamond``). Reordering tasks or changing a count, a position or a text keeps every id; changing a
target changes that task's or reward's id, unless its ``key`` keeps the old one.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import Field, PrivateAttr, StringConstraints, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.apotheosis import Purity
from realmforge_tools.schema.chapter import MAX_LEVEL, advancement_id
from realmforge_tools.schema.coin import split
from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    NonEmptyText,
    ResourceId,
    StrictModel,
    UniqueContentIds,
    UniqueResourceIds,
)
from realmforge_tools.schema.curve import CurveDef
from realmforge_tools.schema.dimension_rules import StructureRef, UniqueStructureRefs
from realmforge_tools.schema.dungeon import RoomRole
from realmforge_tools.schema.leveling import java_round
from realmforge_tools.schema.world_structure import is_world_structure

# FTB Quests reads a quest object's id as 16 hex digits into a Java long and rejects 0 and 1 (BaseQuestFile#readID;
# 1 is the quest file itself), so ids are positive longs from 2 up.
_LONG_MAX = 0x7FFF_FFFF_FFFF_FFFF
# FTB Quests' limits (checked in the FTB Quests 26.1.2.9 jar): StatTask#value is a Java int, ItemReward#count is
# clamped to 1-8192, and a quest's position may be any double; a page of a few hundred units is plenty.
_INT_MAX = 2**31 - 1
_MAX_REWARD_COUNT = 8192
_MAX_POSITION = 1000.0

# A task's or reward's key: lowercase, digits and the separators of a default key (``item:minecraft:diamond``), so a
# key may pin an old default key after its target changes.
ObjectKey = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z0-9_.:/-]+$", max_length=128),
    Field(
        description=(
            "Keeps the task's or reward's id stable. Defaults to its type and target (item:minecraft:diamond); set "
            "it only to tell two tasks or rewards of one quest apart, or to keep the old id after the target changes."
        )
    ),
]


def object_id(path: str) -> int:
    """The FTB Quests id of the quest object with the key ``path``: the first 63 bits of its SHA-256, from 2 up."""
    value = int.from_bytes(hashlib.sha256(path.encode("utf-8")).digest()[:8], "big") & _LONG_MAX
    return value if value > 1 else value + 2


def code_string(object_id_: int) -> str:
    """The id as FTB Quests writes it: 16 uppercase hex digits (``QuestObjectBase#getCodeString``)."""
    return f"{object_id_:016X}"


def chapter_key(chapter_id: str) -> str:
    return f"realmforge:chapter/{chapter_id}"


def page_key(page_id: str) -> str:
    """The key of a quest page (``content/quest_pages/``)."""
    return f"realmforge:quest_page/{page_id}"


def page_group_key(group_id: str) -> str:
    """The key of a group of quest pages."""
    return f"realmforge:quest_page_group/{group_id}"


def quest_key(quest_id: str) -> str:
    return f"realmforge:quest/{quest_id}"


def task_key(quest_id: str, key: str) -> str:
    return f"{quest_key(quest_id)}/task/{key}"


def reward_key(quest_id: str, key: str) -> str:
    return f"{quest_key(quest_id)}/reward/{key}"


# Our custom statistics, ``realmforge:<name>`` (progression/ProgressionStats in the core mod, Q1-2), which a stat task
# may name: dungeons completed, for repeatable quests, and how often the player received Bad Omen (RLM-717).
CUSTOM_STATS = ("dungeons_completed", "bad_omens_received")
# The most waves a raid has: seven on Hard and the bonus wave of a Raid Omen above level 1 (Raid#getNumGroups).
MAX_RAID_WAVE = 8
# The tallest a dimension can be (DimensionType.Y_SIZE), so the most blocks a place lies above a structure's bottom.
_MAX_HEIGHT = 4064

# The key of a quest's character XP reward, which the pipeline adds: no reward a quest writes may take it.
XP_REWARD_KEY = "xp"
# A level typed into a quest's text: "level 12", "Lv. 12", "lvl 12". A quest names levels only through its data.
TYPED_LEVEL = re.compile(r"\b(?:level|lvl|lv)\.?\s*\d", re.IGNORECASE)
# A key in a quest's description, {key:spellbook}: a key mapping of content/texts/key.yaml, which the text shows as the
# player's own binding (docs/lore/style.md: never a literal letter).
KEY_PLACEHOLDER = re.compile(r"\{key:([a-z][a-z0-9_.]*)\}")
KEY_TEXT_GROUP = "key"
# Key mappings of the pack's mods a description may name the same way: {key:quests} opens the quest book itself
# (FTBQuestsKeyMappings in the FTB Quests 26.1.2.9 jar; the pack binds it in config/defaultoptions/keybindings.txt).
PACK_KEYS = {"quests": "key.ftbquests.keys.quests"}
# The level of the quest's one level task, in a description.
LEVEL_PLACEHOLDER = "{level}"
# The level cap of the quest's chapter until the chapter is completed, in a description.
LEVEL_CAP_PLACEHOLDER = "{level_cap}"
# A Minecraft colour code typed by hand, &a or §a: colours come from content/quest_words/.
TYPED_COLOR = re.compile(r"[&§][0-9a-fk-or]", re.IGNORECASE)


class PositionDef(StrictModel):
    """Where the quest stands on its page, in FTB Quests' grid units (one quest is 1 wide)."""

    x: float = Field(
        ge=-_MAX_POSITION, le=_MAX_POSITION, allow_inf_nan=False, description="Right is positive."
    )
    y: float = Field(
        ge=-_MAX_POSITION, le=_MAX_POSITION, allow_inf_nan=False, description="Down is positive."
    )


class _TaskDef(StrictModel):
    key: ObjectKey | None = None
    title: LocalizedText | None = Field(
        default=None, description="Replaces FTB Quests' own title for the task (e.g. 'Kill 10 Zombie')."
    )

    def default_key(self) -> str:
        raise NotImplementedError

    def effective_key(self) -> str:
        return self.key if self.key is not None else self.default_key()


class ItemTaskDef(_TaskDef):
    """Have items in the inventory: FTB Quests detects them, and takes them only with ``consume``."""

    type: Literal["item"]
    item: ResourceId
    count: int = Field(default=1, ge=1, le=_INT_MAX)
    consume: bool = Field(
        default=False,
        description="Take the items when the task completes; otherwise they stay with the player.",
    )

    def default_key(self) -> str:
        return f"item:{self.item}"


class AdvancementTaskDef(_TaskDef):
    """Have an advancement, or one of its criteria. Retroactive: an advancement earned before counts."""

    type: Literal["advancement"]
    advancement: ResourceId
    criterion: str = Field(
        default="",
        max_length=128,
        description="One criterion of the advancement; empty for the whole advancement.",
    )

    def default_key(self) -> str:
        return f"advancement:{self.advancement}" + (f"#{self.criterion}" if self.criterion else "")


class StatTaskDef(_TaskDef):
    """Reach a value of a custom statistic (``minecraft:custom``, e.g. minecraft:mob_kills). Retroactive."""

    type: Literal["stat"]
    stat: ResourceId
    value: int = Field(ge=1, le=_INT_MAX)

    def default_key(self) -> str:
        return f"stat:{self.stat}"


class KillTaskDef(_TaskDef):
    """Kill mobs of a type, or of any type in a tag, after the quest opens (not retroactive: prefer an advancement or
    a statistic where one exists, research notes 3)."""

    type: Literal["kill"]
    entity: ResourceId | None = Field(
        default=None, description="The entity type, e.g. minecraft:zombie. Give this or entity_tag."
    )
    entity_tag: ResourceId | None = Field(
        default=None,
        description=(
            "An entity type tag instead of one type, without its #, e.g. minecraft:undead: a kill of any of its types "
            "counts. The task then needs a title, since a tag has no name in the game."
        ),
    )
    count: int = Field(default=1, ge=1, le=_INT_MAX)

    @model_validator(mode="after")
    def _one_target(self) -> KillTaskDef:
        if (self.entity is None) == (self.entity_tag is None):
            raise ValueError("a kill task names either an entity or an entity_tag")
        if self.entity_tag is not None and self.title is None:
            raise ValueError(
                "a kill task with an entity_tag needs a title ('Slay 10 undead'): a tag has no name in the game, so "
                "the player would read its id"
            )
        return self

    @property
    def target(self) -> str:
        """What to kill: the entity type, or the tag after ``#``."""
        return self.entity if self.entity is not None else f"#{self.entity_tag}"

    def default_key(self) -> str:
        return f"kill:{self.target}"


class StructureTaskDef(_TaskDef):
    """Visit a structure: stand inside one of its pieces after the quest opens. Any structure of a tag or of a list
    counts. Titled from the name of the quest's ``place`` ("Visit the Trial Chambers") unless it has a ``title``."""

    type: Literal["structure"]
    structure: StructureRef | Annotated[UniqueStructureRefs, Field(min_length=1)] = Field(
        description=(
            "The structure to visit, e.g. minecraft:trial_chambers, a structure tag after #, e.g. #minecraft:village, "
            "or a list of them of which any one counts, for which the pipeline writes the tag "
            "realmforge:quest/<quest>."
        )
    )

    def default_key(self) -> str:
        # A list's key names none of its structures, so adding one keeps the task's id and the players' progress.
        return "structures" if isinstance(self.structure, list) else f"structure:{self.structure}"


class DimensionTaskDef(_TaskDef):
    """Enter a dimension."""

    type: Literal["dimension"]
    dimension: ResourceId

    def default_key(self) -> str:
        return f"dimension:{self.dimension}"


class CheckmarkTaskDef(_TaskDef):
    """A checkmark the player clicks, for a quest that only tells something."""

    type: Literal["checkmark"]

    def default_key(self) -> str:
        return "checkmark"


class LevelTaskDef(_TaskDef):
    """Reach a character level or a higher one (``realmforge:level_reached``, which fires at every level change and
    login, so a level reached before counts)."""

    type: Literal["level"]
    level: int = Field(ge=1, le=MAX_LEVEL)

    def default_key(self) -> str:
        return f"level:{self.level}"


class DungeonTaskDef(_TaskDef):
    """Complete a run of a dungeon type, or of any dungeon: be in its party when its goal is done
    (``realmforge:dungeon_completed``). A run completed before the quest opened counts, as for every advancement."""

    type: Literal["dungeon"]
    dungeon: ResourceId | None = Field(
        default=None,
        description="The dungeon type (content/dungeons/), e.g. realmforge:test_dungeon; any without it.",
    )

    def default_key(self) -> str:
        return "dungeon" if self.dungeon is None else f"dungeon:{self.dungeon}"


class SpellTaskDef(_TaskDef):
    """Cast a spell, or any spell: an instant spell when it is cast, a cast time or a channel when it completes
    (``realmforge:spell_cast``). A cast before the quest opened counts, as for every advancement."""

    type: Literal["spell"]
    spell: ResourceId | None = Field(
        default=None,
        description="The spell (content/spells/), e.g. realmforge:firebolt; any spell without it.",
    )

    def default_key(self) -> str:
        return "spell" if self.spell is None else f"spell:{self.spell}"


class BossTaskDef(_TaskDef):
    """Defeat a boss: damage it, or stand in its arena when it dies (``realmforge:boss_defeated``). A boss defeated
    before the quest opened counts, as for every advancement."""

    type: Literal["boss"]
    boss: ResourceId = Field(description="The boss (content/bosses/), e.g. realmforge:astone.")

    def default_key(self) -> str:
        return f"boss:{self.boss}"


class FrameTaskDef(_TaskDef):
    """Raise a realm portal's frame: place the block that completes one, or light a portal
    (``realmforge:portal_frame_built``). One raised before the quest opened counts, as for every advancement."""

    type: Literal["frame"]

    def default_key(self) -> str:
        return "frame"


class RaidWaveTaskDef(_TaskDef):
    """Defeat a wave of a raid, or a later one: be one of its heroes of the village (who killed a raider) or stand near
    its center when the wave's last raider falls (``realmforge:raid_wave_defeated``, RLM-717). A wave defeated before the
    quest opened counts, as for every advancement."""

    type: Literal["raid_wave"]
    wave: int = Field(
        ge=1,
        le=MAX_RAID_WAVE,
        description=(
            "The wave, from 1; a later one counts too. A raid has 3 waves on Easy, 5 on Normal and 7 on Hard, and one "
            "more for a Raid Omen above level 1."
        ),
    )

    def default_key(self) -> str:
        return f"raid_wave:{self.wave}"


class DungeonRoomTaskDef(_TaskDef):
    """Stand in a room of a role in a run of a dungeon type, as a member of its party
    (``realmforge:dungeon_room_reached``, checked once a second). A room reached before the quest opened counts, as for
    every advancement."""

    type: Literal["dungeon_room"]
    dungeon: ResourceId = Field(
        description="The dungeon type (content/dungeons/), e.g. realmforge:test_dungeon."
    )
    role: RoomRole = Field(description="The room's role; the dungeon type's pool needs a room of it.")

    def default_key(self) -> str:
        return f"dungeon_room:{self.dungeon}:{self.role}"


# A part of a template's id, e.g. illager_hideout_heart.
PieceFilter = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_./:-]+$", max_length=128)]
StructureChoice = StructureRef | Annotated[UniqueStructureRefs, Field(min_length=1)]


class _CounterTaskDef(_TaskDef):
    """A task our mod counts in a custom statistic of its own (``progression/QuestCounters``, RLM-716), which FTB Quests'
    stat task reads: retroactive, and every player counts for themselves."""

    @model_validator(mode="after")
    def _has_a_title(self) -> _CounterTaskDef:
        if self.title is None:
            raise ValueError(
                f"a {self.type} task needs a title ('Slay 20 monsters in the maze'): a structure or a tag has no name "
                "in the game, and the title also names the task's statistic in the Statistics screen"
            )
        return self

    @property
    def goal(self) -> int:
        """The value of the statistic that completes the task."""
        raise NotImplementedError


def _structures_key(structure: str | list[str] | None) -> str:
    # As for a structure task, a list's key names none of its structures.
    return "structures" if isinstance(structure, list) else structure or "anywhere"


class StructureKillTaskDef(_CounterTaskDef):
    """Kill mobs inside a structure: the victim or its killer stands in one of its pieces."""

    type: Literal["structure_kill"]
    structure: StructureChoice = Field(
        description="The structure, a structure tag after #, or a list of them of which any one counts."
    )
    entity: ResourceId | None = Field(
        default=None,
        description="The entity type, e.g. minecraft:zombie. Give this, entity_tag or category.",
    )
    entity_tag: ResourceId | None = Field(
        default=None, description="An entity type tag, without its #, e.g. minecraft:undead."
    )
    category: Literal["monster"] | None = Field(
        default=None, description="monster: every mob of the game's monster category."
    )
    piece: PieceFilter | None = Field(
        default=None,
        description=(
            "Only inside the jigsaw pieces whose template's id contains this text, e.g. illager_hideout_heart: the "
            "structure's important room."
        ),
    )
    count: int = Field(default=1, ge=1, le=_INT_MAX)

    @model_validator(mode="after")
    def _one_target(self) -> StructureKillTaskDef:
        if sum(target is not None for target in (self.entity, self.entity_tag, self.category)) != 1:
            raise ValueError("a structure_kill task names exactly one of entity, entity_tag and category")
        return self

    @property
    def goal(self) -> int:
        return self.count

    def default_key(self) -> str:
        target = self.entity or (f"tag/{self.entity_tag}" if self.entity_tag else self.category)
        key = f"structure_kill:{_structures_key(self.structure)}:{target}".replace("#", "tag/")
        return key if self.piece is None else f"{key}:{self.piece}"


class BlockBreakTaskDef(_CounterTaskDef):
    """Break blocks in Survival or Adventure mode, anywhere or inside a structure."""

    type: Literal["block_break"]
    block: ResourceId | None = Field(
        default=None, description="The block, e.g. minecraft:spawner. Give this or block_tag."
    )
    block_tag: ResourceId | None = Field(
        default=None, description="A block tag, without its #, e.g. minecraft:logs."
    )
    structure: StructureChoice | None = Field(
        default=None,
        description=(
            "Only blocks inside a piece of this structure: one, a structure tag after #, or a list of them of which "
            "any one counts. Anywhere without it."
        ),
    )
    count: int = Field(default=1, ge=1, le=_INT_MAX)

    @model_validator(mode="after")
    def _one_target(self) -> BlockBreakTaskDef:
        if (self.block is None) == (self.block_tag is None):
            raise ValueError("a block_break task names either a block or a block_tag")
        return self

    @property
    def goal(self) -> int:
        return self.count

    def default_key(self) -> str:
        target = self.block or f"tag/{self.block_tag}"
        return f"block_break:{_structures_key(self.structure)}:{target}".replace("#", "tag/")


class StructureReachTaskDef(_CounterTaskDef):
    """Reach a place inside a structure: one of its jigsaw pieces, or a height above its bottom (checked once a
    second)."""

    type: Literal["structure_reach"]
    structure: StructureChoice = Field(
        description="The structure, a structure tag after #, or a list of them of which any one counts."
    )
    piece: PieceFilter | None = Field(
        default=None,
        description=(
            "Stand in a jigsaw piece whose template's id contains this text, e.g. monster_maze/boss. Give this or "
            "height."
        ),
    )
    height: int | None = Field(
        default=None,
        ge=1,
        le=_MAX_HEIGHT,
        description=(
            "Stand in any piece, at least this many blocks above the lowest block of the whole structure: the top of "
            "a tower."
        ),
    )

    @model_validator(mode="after")
    def _one_place(self) -> StructureReachTaskDef:
        if (self.piece is None) == (self.height is None):
            raise ValueError("a structure_reach task names either a piece or a height")
        return self

    @property
    def goal(self) -> int:
        return 1

    def default_key(self) -> str:
        # Without the height, which is tuning: changing it keeps the task's id and the players' progress.
        place = "height" if self.piece is None else self.piece
        return f"structure_reach:{_structures_key(self.structure)}:{place}".replace("#", "tag/")


TaskDef = Annotated[
    ItemTaskDef
    | AdvancementTaskDef
    | StatTaskDef
    | KillTaskDef
    | StructureTaskDef
    | DimensionTaskDef
    | CheckmarkTaskDef
    | LevelTaskDef
    | DungeonTaskDef
    | SpellTaskDef
    | BossTaskDef
    | FrameTaskDef
    | DungeonRoomTaskDef
    | RaidWaveTaskDef
    | StructureKillTaskDef
    | BlockBreakTaskDef
    | StructureReachTaskDef,
    Field(discriminator="type"),
]
# Our own tasks: FTB Quests has no task type for them, so each becomes an advancement its advancement task reads.
OwnTaskDef = (
    LevelTaskDef
    | DungeonTaskDef
    | SpellTaskDef
    | BossTaskDef
    | FrameTaskDef
    | DungeonRoomTaskDef
    | RaidWaveTaskDef
)
OWN_TASKS = (
    LevelTaskDef,
    DungeonTaskDef,
    SpellTaskDef,
    BossTaskDef,
    FrameTaskDef,
    DungeonRoomTaskDef,
    RaidWaveTaskDef,
)
# The tasks our mod counts: each becomes a custom statistic, an entry of the registry realmforge:quest_counter that says
# what raises it, and FTB Quests' stat task (RLM-716).
CounterTaskDef = StructureKillTaskDef | BlockBreakTaskDef | StructureReachTaskDef
COUNTER_TASKS = (StructureKillTaskDef, BlockBreakTaskDef, StructureReachTaskDef)
# Tasks that send the player somewhere or after something; a quest with one needs its recommended level. A checkmark,
# a level and a spell are done anywhere.
ERRAND_TASKS = (
    ItemTaskDef,
    AdvancementTaskDef,
    StatTaskDef,
    KillTaskDef,
    StructureTaskDef,
    DimensionTaskDef,
    DungeonTaskDef,
    BossTaskDef,
    FrameTaskDef,
    DungeonRoomTaskDef,
    RaidWaveTaskDef,
    *COUNTER_TASKS,
)


def quest_stat(quest_id: str, task: CounterTaskDef) -> str:
    """The name of the custom statistic that counts a task, ``quest_<quest>_<key>``, every character of the key but
    a-z, 0-9 and _ as _: it keeps its count as long as the task keeps its key."""
    return f"quest_{quest_id}_{re.sub('[^a-z0-9_]', '_', task.effective_key())}"


def quest_stats(quests: Iterable[QuestDef]) -> dict[str, CounterTaskDef]:
    """The statistics of the quests' counted tasks by name, in the quests' order."""
    return {
        quest_stat(quest.id, task): task
        for quest in quests
        for task in quest.tasks
        if isinstance(task, COUNTER_TASKS)
    }


def task_advancement_path(quest_id: str, task: OwnTaskDef) -> str:
    """The path of the advancement that stands for one of our own tasks: ``quest/<quest>/<key>``, the key's colons as
    slashes (``realmforge:quest/first_steps/level/5``), so it keeps its id as long as the task keeps its key."""
    return f"quest/{quest_id}/{task.effective_key().replace(':', '/')}"


def structure_tag_path(quest_id: str) -> str:
    """The path of the structure tag that stands for a structure task's list: ``realmforge:quest/<quest>``."""
    return f"quest/{quest_id}"


def structure_reference(quest_id: str, task: StructureTaskDef) -> str:
    """What FTB Quests' structure task names: the structure, the tag after ``#``, or the tag written for a list."""
    if isinstance(task.structure, list):
        return f"#{MOD_ID}:{structure_tag_path(quest_id)}"
    return task.structure


class _RewardDef(StrictModel):
    key: ObjectKey | None = None

    def default_key(self) -> str:
        raise NotImplementedError

    def effective_key(self) -> str:
        return self.key if self.key is not None else self.default_key()


class ItemRewardDef(_RewardDef):
    """Items, given when the player claims the reward."""

    type: Literal["item"]
    item: ResourceId
    count: int = Field(default=1, ge=1, le=_MAX_REWARD_COUNT)

    def default_key(self) -> str:
        return f"item:{self.item}"


class GemRewardDef(_RewardDef):
    """One gem of Apotheosis's, with the kind and the purity it always has, given when the player claims the reward."""

    type: Literal["gem"]
    gem: ResourceId = Field(description="One of Apotheosis's gems, e.g. apotheosis:core/splendor.")
    purity: Purity = Field(
        description=(
            "How strong the gem is. Its colour is a rarity's: cracked gray, chipped green (Uncommon), flawed blue "
            "(Rare), normal purple, flawless orange, perfect all colours."
        )
    )

    def default_key(self) -> str:
        return f"gem:{self.gem}"


class XpRewardDef(_RewardDef):
    """Character XP, with the player's XP multiplier and level-ups (architecture 10.2). Never written in a quest's
    ``rewards``: the pipeline computes it from the quest's ``level`` and ``type``, or takes the quest's ``xp``
    (``quest_xp``, RLM-189). With a ``level`` it is paid by ``/realmforge xp quest``, which lowers it for a player far
    above the quest; without one by ``/realmforge xp add``."""

    type: Literal["xp"]
    amount: int = Field(ge=1, le=_LONG_MAX)
    level: int | None = Field(default=None, ge=1, le=MAX_LEVEL, description="The quest's level.")

    def default_key(self) -> str:
        return XP_REWARD_KEY


class AdvancementRewardDef(_RewardDef):
    """One of our own advancements, such as a realm's unlock ``realmforge:realm/<id>``; per player and claimed by
    itself. A chapter's advancement comes from ``completes_chapter`` instead."""

    type: Literal["advancement"]
    advancement: ResourceId

    def default_key(self) -> str:
        return f"advancement:{self.advancement}"


RewardDef = Annotated[
    ItemRewardDef | GemRewardDef | XpRewardDef | AdvancementRewardDef, Field(discriminator="type")
]


class PlaceDef(StrictModel):
    """The structure in its realm the quest sends the player to, which titles its structure task."""

    structure: StructureRef = Field(
        description=(
            "Our own name for a place, the tag of an entry of content/structures/ after #, e.g. "
            "#realmforge:ancient_city, or a world structure (minecraft:worldgen/structure), e.g. "
            "minecraft:trial_chambers, or another structure tag."
        ),
    )
    name: LocalizedText | None = Field(
        default=None,
        description=(
            "How the text names the structure, which has no name of its own in the game: 'the Trial Chambers'. "
            "Required, except for an entry of content/structures/, which brings its own name."
        ),
    )

    @model_validator(mode="after")
    def _is_named_once(self) -> PlaceDef:
        if is_world_structure(self.structure):
            if self.name is not None:
                raise ValueError(
                    f"{self.structure} has its name in content/structures/: give the place no name of its own"
                )
        elif self.name is None:
            raise ValueError(f"{self.structure} has no name in the game: give the place its name")
        return self


# What a paragraph of a description is. A story paragraph and a hint look the same, but only the story counts towards a
# quest's 50 words (docs/lore/style.md); a note is one gray, italic line in the look of the subtitle.
ParagraphKind = Literal["story", "hint", "note"]


class ParagraphDef(LocalizedText):
    """One paragraph of a quest's description."""

    kind: ParagraphKind = Field(
        default="story",
        description=(
            "story: the giver's voice. hint: one tutorial line apart from the story, which may name keys and windows. "
            "note: an aside in gray italics, like the subtitle, without coloured words."
        ),
    )

    def translations(self) -> dict[str, str]:
        return {"en_us": self.en_us}


# What a quest is, which scales its XP (Matěj's XP model, 2026-10-15, RLM-189): a small errand, a standard quest, a
# step of a chapter's main questline, a dungeon quest, a chapter's finale.
QuestType = Literal["small", "standard", "main", "dungeon", "finale"]
QUEST_TYPE_FACTORS: dict[str, float] = {
    "small": 0.5,
    "standard": 1.0,
    "main": 1.5,
    "dungeon": 2.0,
    "finale": 4.0,
}
# The most purchases a buy quest with a number as its limit allows: each is a quest of its own in the book.
MAX_PURCHASES = 9
# The limit of a buy quest that can be bought again and again.
UNLIMITED = "unlimited"
# The most quests a purchase without a limit becomes in the book while its price rises to the cap, the free one included.
MAX_PRICE_CHAIN = 24
# How far apart the purchases of a buy quest stand, to the right of the first, in FTB Quests' grid units.
PURCHASE_SPACING = 1.0


def quest_xp(kill_xp: CurveDef, level: int, quest_type: str) -> int:
    """The character XP of a quest of ``quest_type`` at ``level`` (RLM-189): ``(10 + 0.25 x level)`` kills of a normal
    mob of that level (the curve ``kill_xp``, 45 + 5 x level) times the type's factor, rounded to the nearest 10,
    halves up: a standard quest gives 510 at level 1, 2180 at 20 and 8630 at 60."""
    kills = 10 + 0.25 * level
    return 10 * java_round(kills * kill_xp.value_at(level) * QUEST_TYPE_FACTORS[quest_type] / 10)


class BuyDef(StrictModel):
    """Makes the quest a purchase in the quest shop (Q1-4, RLM-424; realm portal design, "Realm signets"): its task
    takes coins and its reward is an item. FTB Quests has no repeat limit and no price that changes, so the pipeline
    writes one quest per purchase, each opening with the one before it; the last of a purchase without a limit starts
    over each time it is bought (RLM-886)."""

    item: ResourceId = Field(description="What is bought, e.g. realmforge:undervault_signet.")
    count: int = Field(default=1, ge=1, le=_MAX_REWARD_COUNT, description="How many a purchase gives.")
    price: int = Field(
        ge=1,
        le=_INT_MAX,
        description=(
            "What the first purchase costs, in the smallest coin (copper), and every other one without a "
            "price_factor: 50 is 50 Copper Coins, 250 is 2 Silver Coins and 50 Copper Coins. The quest takes the coins."
        ),
    )
    price_factor: float = Field(
        default=1.0,
        ge=1,
        allow_inf_nan=False,
        description=(
            "What each purchase multiplies the price by, rounded to whole copper: 2 doubles it every time. 1, the "
            "default, keeps the price."
        ),
    )
    price_cap: int | None = Field(
        default=None,
        ge=1,
        le=_INT_MAX,
        description=(
            "The most a rising price becomes, in copper. Required for a rising price without a limit: the purchase at "
            "the cap is the one that repeats."
        ),
    )
    limit: Annotated[int, Field(ge=1, le=MAX_PURCHASES)] | Literal["unlimited"] = Field(
        default=1,
        description=(
            "How often it can be bought, then never again: 3 for a realm's lost signet; or unlimited. A free first "
            "purchase does not count."
        ),
    )
    first_free: bool = Field(
        default=False,
        description=(
            "The first purchase costs nothing, once per player; the ones after it follow price, price_factor and "
            "limit as if they were the first."
        ),
    )

    @model_validator(mode="after")
    def _prices_add_up(self) -> BuyDef:
        if self.price_cap is not None:
            if self.price_factor == 1:
                raise ValueError(
                    "price_cap limits a rising price: give a price_factor above 1, or no price_cap"
                )
            if self.price_cap < self.price:
                raise ValueError(f"price_cap {self.price_cap} is below the price {self.price}")
        elif self.limit == UNLIMITED and self.price_factor > 1:
            raise ValueError(
                "a price that rises without a limit needs a price_cap: the purchase at the cap is the one that repeats"
            )
        if self.limit == UNLIMITED and self.quest_count() > MAX_PRICE_CHAIN:
            raise ValueError(
                f"the price needs more than {MAX_PRICE_CHAIN} quests in the book to reach its price_cap, one per "
                "purchase (a free first one included): raise the price_factor or the price, or lower the price_cap"
            )
        if self.prices()[-1] > _INT_MAX:
            raise ValueError(f"the last purchase would cost more than {_INT_MAX} copper: give a price_cap")
        return self

    def prices(self) -> list[int]:
        """What each purchase costs, in copper, without the free one: ``price * price_factor^(n - 1)``, at most
        ``price_cap``, to the nearest whole copper, halves up. Without a limit the last price is the one that repeats:
        the cap, or the price that never changes. A chain that never gets there stops one past what the book may hold,
        which validation refuses."""
        if self.limit == UNLIMITED:
            prices = [self._price(1)]
            while (
                self.price_cap is not None and prices[-1] < self.price_cap and len(prices) <= MAX_PRICE_CHAIN
            ):
                prices.append(self._price(len(prices) + 1))
            return prices
        return [self._price(number) for number in range(1, self.limit + 1)]

    def _price(self, number: int) -> int:
        # The factor as it is written (1.1), not as the float next to it, so a price never misses by a copper.
        exact = self.price * Fraction(str(self.price_factor)) ** (number - 1)
        price = int(exact + Fraction(1, 2))
        return price if self.price_cap is None else min(price, self.price_cap)

    def quest_count(self) -> int:
        """How many quests it becomes in the book, the free purchase included."""
        return len(self.prices()) + self.first_free


class SellDef(StrictModel):
    """Makes the quest a sale in the quest shop (RLM-886): it takes items and pays coins, as often as the player likes."""

    item: ResourceId = Field(description="What the player sells, e.g. minecraft:rotten_flesh. Never a coin.")
    count: int = Field(default=1, ge=1, le=_INT_MAX, description="How many a sale takes.")
    pays: int = Field(
        ge=1,
        le=_INT_MAX,
        description="What a sale pays, in the smallest coin (copper), handed out in the largest coins.",
    )


class QuestDef(StrictModel):
    """A quest in the quest book: where it stands, what opens it, what completes it and what it gives."""

    id: ContentId
    chapter: ContentId = Field(
        description=(
            "The chapter of content/chapters/ the quest belongs to, whatever page shows it: its level cap, its "
            "mandatory quests and its last quest count by this. Its page shows the quest unless page names another."
        )
    )
    page: ContentId | None = Field(
        default=None,
        description="A page of content/quest_pages/ that shows the quest instead of its chapter's page.",
    )
    realm: ContentId = Field(
        description=(
            "The realm of content/realms/ the quest takes place in (overworld for the Overworld), which the book does "
            "not show. Its mandatory quests are its non-optional quests of the same chapter (requires_mandatory)."
        )
    )
    place: PlaceDef | None = Field(
        default=None,
        description="The structure in the realm the quest sends to, which titles its structure task.",
    )
    level: int | None = Field(
        default=None,
        ge=1,
        le=MAX_LEVEL,
        description=(
            "The character level the quest is made for, within the realm's level band and at most the cap its chapter "
            "leaves: its XP counts by it, and the book shows it only for a boss quest (equipment). Required for an "
            "errand (any task but a checkmark, a level or a spell)."
        ),
    )
    equipment: UniqueResourceIds = Field(
        default_factory=list,
        description=(
            "Only for a boss quest: the gear a player should bring. The quest's text then ends with its recommended "
            "level and this equipment; no other quest shows either."
        ),
    )
    requires_mandatory: bool = Field(
        default=False,
        description=(
            "The realm's final boss quest (RLM-367): it also waits for every mandatory (non-optional) quest of its "
            "realm in its chapter, so killing the boss alone opens nothing."
        ),
    )
    title: LocalizedText
    subtitle: LocalizedText | None = Field(default=None, description="One line under the title.")
    description: list[ParagraphDef] = Field(
        default_factory=list,
        description=(
            "The quest's text, one entry per paragraph. {key:spellbook} shows the key the player has bound to a key "
            "mapping of content/texts/key.yaml, {key:quests} the quest book's, {level} the level of the quest's "
            "level task, and {level_cap} the level cap until the quest's chapter is completed. The words of content/quest_words/ get their colours by themselves."
        ),
    )
    plain_words: list[NonEmptyText] = Field(
        default_factory=list,
        description=(
            "Words of content/quest_words/ that this quest uses in their everyday sense ('fly into a rage'): they get "
            "no colour and may have any capitals."
        ),
    )
    icon: ResourceId | None = Field(
        default=None,
        description="An item shown as the quest's icon; FTB Quests picks one from the tasks without it.",
    )
    position: PositionDef
    dependencies: UniqueContentIds = Field(
        default_factory=list, description="Quests that must be completed before this one opens."
    )
    optional: bool = Field(
        default=False, description="Optional quests do not count towards the chapter's progress."
    )
    completes_chapter: bool = Field(
        default=False,
        description=(
            "The chapter's last quest: it grants the chapter's advancement realmforge:chapter/<chapter>, per player "
            "and claimed by itself, which raises the level cap."
        ),
    )
    hide_until_dependencies_complete: bool = Field(
        default=False,
        description="Show the quest on its page only once every quest it depends on is completed.",
    )
    repeatable: bool = Field(
        default=False,
        description=(
            "The quest starts over once its rewards are claimed, without a limit: items for coins in the quest shop. "
            "Only for quests whose every task is an item task with consume: true. It says its xp itself, 0 for none, "
            "since it pays it every time, and no quest can wait for it."
        ),
    )
    type: QuestType = Field(
        default="standard",
        description=(
            "What the quest is, which scales its XP: small (x 0.5), standard (x 1), main (a step of the chapter's "
            "main questline, x 1.5), dungeon (x 2) or finale (the chapter's last quest, x 4)."
        ),
    )
    xp: int | None = Field(
        default=None,
        ge=0,
        le=_LONG_MAX,
        description=(
            "Replaces the character XP the pipeline computes from the quest's level and type, for a special quest; 0 "
            "for none. A quest without a level gives XP only through this."
        ),
    )
    buy: BuyDef | None = Field(
        default=None,
        description=(
            "Makes the quest a purchase in the quest shop: it takes coins and gives an item, up to its limit. Such "
            "a quest has no tasks, rewards or XP of its own and is optional."
        ),
    )
    sell: SellDef | None = Field(
        default=None,
        description=(
            "Makes the quest a sale in the quest shop: it takes items and pays coins, without a limit. Such a quest "
            "has no tasks, rewards or XP of its own, is optional and does not buy anything."
        ),
    )
    tasks: list[TaskDef] = Field(
        default_factory=list,
        description="Every task must be done to complete the quest. At least one, unless the quest buys or sells something.",
    )
    rewards: list[RewardDef] = Field(
        default_factory=list,
        description="Items, gems and advancements. Character XP is computed from the quest's level and type (or its xp).",
    )
    # Which purchase of a buy quest this is, from 1; 0 for a quest as written. Set by book_quests on its copies.
    _purchase: int = PrivateAttr(default=0)
    # Whether it stands on a guide, a page before a chapter. Set by with_guides on its copies.
    _guide: bool = PrivateAttr(default=False)

    @model_validator(mode="after")
    def _consistent(self) -> QuestDef:
        if self.id in self.dependencies:
            raise ValueError(f"the quest {self.id!r} cannot depend on itself")
        if self.optional and self.completes_chapter:
            raise ValueError("the quest that completes its chapter cannot be optional")
        if self.optional and self.requires_mandatory:
            raise ValueError(
                "a quest that waits for its realm's mandatory quests (a final boss) cannot be optional"
            )
        if any(isinstance(reward, XpRewardDef) for reward in self.rewards):
            raise ValueError(
                "character XP is no reward to write: the pipeline computes it from the quest's level and type; set "
                "the quest's xp to give another amount"
            )
        if any(reward.effective_key() == XP_REWARD_KEY for reward in self.rewards):
            raise ValueError(
                f"the reward key {XP_REWARD_KEY!r} is taken: it is the key of the quest's computed character XP"
            )
        if self.buy is not None and self.sell is not None:
            raise ValueError("a quest buys or sells, never both: write two quests")
        if self.buy is None and self.sell is None:
            if not self.tasks:
                raise ValueError("a quest needs at least one task")
        else:
            trades = "buys" if self.buy is not None else "sells"
            if self.tasks or self.rewards or self.xp is not None:
                raise ValueError(
                    f"a quest that {trades} something has no tasks, rewards or xp of its own: what it takes is its "
                    "task and what it gives its reward"
                )
            if not self.optional or self.completes_chapter or self.requires_mandatory:
                raise ValueError(
                    f"a quest that {trades} something is optional (optional: true), and neither completes its chapter "
                    "nor is a final boss quest: a trade never counts towards the story"
                )
        if self.repeatable:
            self._check_repeatable()
        errands = sorted({task.type for task in self.tasks if isinstance(task, ERRAND_TASKS)})
        if errands and self.level is None:
            raise ValueError(
                f"its {', '.join(errands)} task sends the player somewhere or after something: give the recommended "
                "level"
            )
        if self.equipment and self.level is None:
            raise ValueError("a boss quest shows its equipment with its recommended level: give the level")
        if self.requires_mandatory and not self.equipment:
            raise ValueError(
                "a realm's final boss quest names the equipment a player should bring, shown with its level"
            )
        levels = [task.level for task in self.tasks if isinstance(task, LevelTaskDef)]
        for field, text in self.texts():
            if TYPED_COLOR.search(text.en_us):
                raise ValueError(
                    f"{field} types a colour code ({text.en_us!r}): colours come from content/quest_words/"
                )
            if TYPED_LEVEL.search(text.en_us):
                raise ValueError(
                    f"{field} types a level by hand ({text.en_us!r}): levels come from data (the quest's level, our "
                    "level tasks), which the generated text names"
                )
            rest = text.en_us
            if field.startswith("description."):
                rest = KEY_PLACEHOLDER.sub("", rest)
                if LEVEL_PLACEHOLDER in rest and len(levels) != 1:
                    raise ValueError(
                        f"{field} names {LEVEL_PLACEHOLDER}, so the quest needs exactly one level task"
                    )
                rest = rest.replace(LEVEL_PLACEHOLDER, "").replace(LEVEL_CAP_PLACEHOLDER, "")
            if "{" in rest or "}" in rest:
                raise ValueError(
                    f"{field} has a brace that is no placeholder ({text.en_us!r}): only a description takes them, "
                    "{key:<name>}, a key mapping of content/texts/key.yaml, {level}, its level task's level, and "
                    "{level_cap}, its chapter's level cap"
                )
        structure_tasks = [task for task in self.tasks if isinstance(task, StructureTaskDef)]
        if any(task.title is None for task in structure_tasks) and self.place is None:
            raise ValueError(
                "a structure task is titled from the name of the quest's place ('Visit the Trial Chambers'): give the place "
                "its structure and name, or the task a title"
            )
        if sum(isinstance(task.structure, list) for task in structure_tasks) > 1:
            raise ValueError(
                f"two structure tasks with a list would share the tag {MOD_ID}:{structure_tag_path(self.id)}: a quest "
                "has at most one, so use a structure tag for the other"
            )
        paths = [task_advancement_path(self.id, task) for task in self.tasks if isinstance(task, OWN_TASKS)]
        for path in paths:
            if any(segment in ("", ".", "..") for segment in path.split("/")):
                raise ValueError(
                    f"the advancement path {path!r} of a task has an empty, '.' or '..' part: change its key"
                )
        shared = sorted({path for path in paths if paths.count(path) > 1})
        if shared:
            raise ValueError(
                f"two tasks would share the advancement {', '.join(f'{MOD_ID}:{path}' for path in shared)}: give one "
                "of them its own key"
            )
        for what, keys in (
            ("task", [task.effective_key() for task in self.tasks]),
            ("reward", [reward.effective_key() for reward in self.rewards]),
        ):
            duplicates = sorted({key for key in keys if keys.count(key) > 1})
            if duplicates:
                raise ValueError(
                    f"two {what}s share the key {', '.join(duplicates)}: give one of them its own key, so each keeps "
                    "its own id"
                )
        return self

    def _check_repeatable(self) -> None:
        """FTB Quests starts a repeatable quest over when a player has claimed its last reward: it resets the tasks'
        progress and takes the quest's completion back (``Quest#resetProgressIfRepeatable``, 26.1.2.9)."""
        if self.completes_chapter or self.requires_mandatory or self.buy is not None or self.sell is not None:
            raise ValueError(
                "a repeatable quest neither completes its chapter nor is a final boss quest nor buys or sells "
                "something (buy has its own limit, and sell repeats by itself): it is never done for good"
            )
        for i, task in enumerate(self.tasks):
            if not isinstance(task, ItemTaskDef) or not task.consume:
                raise ValueError(
                    f"tasks.{i} ({task.type}) cannot repeat: every task of a repeatable quest is an item task with "
                    "consume: true, since any other would be done again at once or never"
                )
        if self.xp is None:
            raise ValueError(
                "a repeatable quest gives its character XP every time, without a limit: say how much with xp, 0 for "
                "none"
            )
        if not self.rewards and self.xp == 0:
            raise ValueError(
                "a repeatable quest needs a reward: it starts over when its last reward is claimed, so without one it "
                "never does"
            )

    def level_task_level(self) -> int | None:
        """The level of the quest's level task, which ``{level}`` in a description shows."""
        return next((task.level for task in self.tasks if isinstance(task, LevelTaskDef)), None)

    @property
    def purchase(self) -> int:
        """Which purchase of a buy quest this book quest is, from 1; 0 for a quest as written (``book_quests``)."""
        return self._purchase

    @property
    def free(self) -> bool:
        """Whether this book quest is a buy quest's free first purchase (``first_free``)."""
        return self.buy is not None and self.buy.first_free and self._purchase == 1

    @property
    def paid_purchase(self) -> int:
        """Which paid purchase of a buy quest this book quest is, from 1, as ``limit`` counts them."""
        return self._purchase - (1 if self.buy is not None and self.buy.first_free else 0)

    @property
    def starts_over(self) -> bool:
        """Whether the quest under its own id in the book is never done for good, so no quest can wait for it: a
        repeatable quest, a sale, or a purchase without a limit whose first price is the one that repeats."""
        if self.buy is not None:
            return self.buy.limit == UNLIMITED and self.buy.quest_count() == 1
        return self.repeatable or self.sell is not None

    @property
    def guide(self) -> bool:
        """Whether the quest stands on a guide, a quest page before a chapter (``with_guides``)."""
        return self._guide

    def texts(self) -> list[tuple[str, LocalizedText]]:
        """Every text written by hand, with its field: the title, subtitle, description, place name and task titles."""
        texts: list[tuple[str, LocalizedText]] = [("title", self.title)]
        if self.subtitle is not None:
            texts.append(("subtitle", self.subtitle))
        texts += [(f"description.{i}", paragraph) for i, paragraph in enumerate(self.description)]
        if self.place is not None and self.place.name is not None:
            texts.append(("place.name", self.place.name))
        texts += [
            (f"tasks.{i}.title", task.title) for i, task in enumerate(self.tasks) if task.title is not None
        ]
        return texts


def chapter_advancement_reward(chapter_id: str) -> AdvancementRewardDef:
    """The reward of a chapter's last quest: the chapter's advancement (``completes_chapter``)."""
    return AdvancementRewardDef(type="advancement", advancement=f"realmforge:{advancement_id(chapter_id)}")


def purchase_id(quest_id: str, number: int) -> str:
    """The id of a buy quest's ``number``-th purchase (from 1): the quest's own id for the first, so the book keeps
    it, then ``<id>_2``, ``<id>_3``."""
    return quest_id if number == 1 else f"{quest_id}_{number}"


def purchase_ids(quest: QuestDef) -> list[str]:
    """The ids of the quests a buy quest becomes in the book; empty for any other quest."""
    if quest.buy is None:
        return []
    return [purchase_id(quest.id, number) for number in range(1, quest.buy.quest_count() + 1)]


def book_quests(
    quests: Iterable[QuestDef], coins: list[tuple[str, int]], kill_xp: CurveDef | None
) -> list[QuestDef]:
    """The quests as the quest book holds them, which the generator writes and the checks of ids and places read:

    - a buy quest becomes one quest per purchase (``purchase_ids``): each takes its price (``BuyDef.prices``) in the
      largest coins of ``coins`` (item id and value, smallest first) and gives the item; the first keeps the quest's
      dependencies and place, each later one depends on the purchase before it, stands ``PURCHASE_SPACING`` further
      right and is hidden until that one is bought. A free first purchase has a checkmark in place of the coins, and the
      last purchase without a limit is repeatable. They give no XP;
    - a sell quest becomes a repeatable quest that takes its items and gives the coins, largest first, and no XP;
    - any other quest gets its character XP as a reward, after its own rewards: its ``xp``, or ``quest_xp`` of its
      level and type on the curve ``kill_xp`` (none without a level, an ``xp`` of 0, or the curve).
    """
    book: list[QuestDef] = []
    for quest in quests:
        if quest.buy is not None:
            book += _purchases(quest, quest.buy, coins)
        elif quest.sell is not None:
            book.append(_sale(quest, quest.sell, coins))
        else:
            book.append(_with_xp(quest, kill_xp))
    return book


def _in_coins(amount: int, coins: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """The coins that make up ``amount``, largest first: item id and count."""
    counts = split(amount, [value for _, value in coins])
    return [
        (item, count) for (item, _), count in reversed(list(zip(coins, counts, strict=True))) if count > 0
    ]


def _purchases(quest: QuestDef, buy: BuyDef, coins: list[tuple[str, int]]) -> list[QuestDef]:
    reward = ItemRewardDef(type="item", item=buy.item, count=buy.count)
    payments: list[list[TaskDef]] = [
        [
            ItemTaskDef(type="item", item=item, count=count, consume=True)
            for item, count in _in_coins(price, coins)
        ]
        for price in buy.prices()
    ]
    if buy.first_free:
        payments.insert(0, [CheckmarkTaskDef(type="checkmark")])
    purchases: list[QuestDef] = []
    for number, tasks in enumerate(payments, start=1):
        later = number > 1
        copy = quest.model_copy(
            update={
                "id": purchase_id(quest.id, number),
                "tasks": tasks,
                "rewards": [reward],
                "dependencies": [purchase_id(quest.id, number - 1)] if later else list(quest.dependencies),
                "position": PositionDef(
                    x=quest.position.x + (number - 1) * PURCHASE_SPACING, y=quest.position.y
                ),
                "hide_until_dependencies_complete": later or quest.hide_until_dependencies_complete,
                "repeatable": buy.limit == UNLIMITED and number == len(payments),
            }
        )
        copy._purchase = number
        purchases.append(copy)
    return purchases


def _sale(quest: QuestDef, sell: SellDef, coins: list[tuple[str, int]]) -> QuestDef:
    return quest.model_copy(
        update={
            "tasks": [ItemTaskDef(type="item", item=sell.item, count=sell.count, consume=True)],
            "rewards": [
                ItemRewardDef(type="item", item=item, count=count)
                for item, count in _in_coins(sell.pays, coins)
            ],
            "repeatable": True,
        }
    )


def with_guides(quests: Iterable[QuestDef], guides: Mapping[str, str]) -> list[QuestDef]:
    """The quests with the lock of their guides (RLM-768). ``guides`` maps a guide, a quest page with a
    ``before_chapter``, to that chapter. The chapter's first quests, those on its own page that wait for no other, wait
    for every quest on its guides, so a quest added to a guide joins the lock by itself."""
    candidates = list(quests)
    on_guides: dict[str, list[str]] = {}
    for quest in candidates:
        if quest.page in guides:
            on_guides.setdefault(guides[quest.page], []).append(quest.id)
    locked: list[QuestDef] = []
    for quest in candidates:
        if quest.page in guides:
            quest = quest.model_copy()
            quest._guide = True
        elif quest.page is None and not quest.dependencies and quest.chapter in on_guides:
            quest = quest.model_copy(update={"dependencies": sorted(on_guides[quest.chapter])})
        locked.append(quest)
    return locked


def _with_xp(quest: QuestDef, kill_xp: CurveDef | None) -> QuestDef:
    if quest.xp is not None:
        amount = quest.xp
    elif quest.level is not None and kill_xp is not None:
        amount = quest_xp(kill_xp, quest.level, quest.type)
    else:
        amount = 0
    if amount < 1:
        return quest
    reward = XpRewardDef(type="xp", amount=amount, level=quest.level)
    return quest.model_copy(update={"rewards": [*quest.rewards, reward]})


def quest_rewards(quest: QuestDef) -> list[RewardDef]:
    """The quest's rewards as the quest book lists them: its own, then the chapter's advancement if it completes the
    chapter."""
    rewards: list[RewardDef] = list(quest.rewards)
    if quest.completes_chapter:
        rewards.append(chapter_advancement_reward(quest.chapter))
    return rewards


def quest_object_keys(quest: QuestDef) -> list[str]:
    """The keys of the quest and of every task and reward it puts into the quest book (``object_id``)."""
    return [
        quest_key(quest.id),
        *(task_key(quest.id, task.effective_key()) for task in quest.tasks),
        *(reward_key(quest.id, reward.effective_key()) for reward in quest_rewards(quest)),
    ]


def mandatory_quests(quest: QuestDef, quests: Iterable[QuestDef]) -> list[str]:
    """The quests a realm's final boss quest (``requires_mandatory``) also waits for (RLM-367): every mandatory
    (non-optional) quest of its realm in its chapter, but repeatable ones, which are never done for good, itself, the
    quests that come after it (which depend on it, directly or through others) and any other quest that waits for them.
    A guide's quests are left out too: they lock the chapter's start, and one added later must not hold the boss quest of
    a player who is past it. Empty for any other quest."""
    if not quest.requires_mandatory:
        return []
    candidates = list(quests)
    dependants: dict[str, list[str]] = {}
    for other in candidates:
        for dependency in other.dependencies:
            dependants.setdefault(dependency, []).append(other.id)
    after: set[str] = set()
    pending = [quest.id]
    while pending:
        for dependant in dependants.get(pending.pop(), []):
            if dependant not in after:
                after.add(dependant)
                pending.append(dependant)
    return sorted(
        other.id
        for other in candidates
        if other.id != quest.id
        and other.realm == quest.realm
        and other.chapter == quest.chapter
        and not other.optional
        and not other.repeatable
        and not other.guide
        and not other.requires_mandatory
        and other.id not in after
    )


def quest_dependencies(quest: QuestDef, quests: Iterable[QuestDef]) -> list[str]:
    """The quests it waits for, as the quest book writes them: its own dependencies, then the mandatory quests of its
    realm it does not name already (``mandatory_quests``)."""
    return list(quest.dependencies) + [
        other for other in mandatory_quests(quest, quests) if other not in quest.dependencies
    ]
