"""Quests: the quest book FTB Quests reads from ``config/ftbquests/quests/`` (architecture 16, ADR 0006).

FTB Quests 26.1.2.9 reads its quest book as JSON5 (``BaseQuestFile#readDataFull``, checked in its jar), not as 1.21.1's
SNBT. Every file here is JSON after a comment header, which JSON5 allows, in ``pack/config/ftbquests/quests/``:

- ``data.json5``: the book's settings: FTB Quests' file version and its defaults (rewards per player and claimed by
  hand, linear progression), never ``suppress_all_autoclaiming``;
- ``chapter_groups.json5``: the groups of the quest pages (RLM-712); FTB Quests adds its default group before them,
  which holds every chapter without one;
- ``chapters/<page>.json5``: a page of the book, which FTB Quests calls a chapter, with its quests, their tasks and
  their rewards: a story chapter of content/chapters/ or a quest page of content/quest_pages/ (``book_pages``);
- ``lang/en_us/``: the texts, split as FTB Quests saves them (``TranslationTable#splitAndSerialize``): the chapters'
  titles with their level range (``schema/chapter.title_with_levels``) and the quest pages' titles and subtitles in
  ``chapter.json5``, the groups' titles in ``chapter_group.json5``, the quests' titles, subtitles and descriptions and
  the tasks' titles in ``chapters/<page>.json5``, the rewards' titles in ``reward.json5``. A key is
  ``<type>.<id>.<field>`` (``TranslationManager#makeKey``).

A page is written once it has a quest, and nothing at all while content/quests/ is empty. FTB Quests rewrites the book in the instance whenever it loads it
(``Chapter#addQuest`` marks it changed), in its own JSON5 style and with its defaults added, keeping every id and value
written here (checked with a GameTest server, 2026-10-25); packwiz-installer brings these files back at the next
launch. Ids come from ``schema/quest.object_id``. A character XP reward is a ``CommandReward`` that runs ``/realmforge
xp quest`` (``xp add`` for a quest without a level) for the claiming player (FTB Quests puts the name in ``{p}``) with
permission level 2, our command's level (FTB Quests' default is 0), quietly; its title reads as FTB Quests' own XP
reward does ("XP: +500", in FTB Quests' translation of "XP"). An advancement reward is per player (``team_reward:
false``) and claims itself (``auto: "enabled"``), as architecture 16 explains.

Our own tasks (Q1-2: a level, a dungeon, a spell) become advancements in the core mod's data,
``data/realmforge/advancement/quest/<quest>/<key>.json``, without a display, so no toast and no advancement screen
entry. Each has one criterion of our triggers, and the quest's task is FTB Quests' advancement task on it, titled from
data ("Reach level 5", "Complete Prisoner's Kingdom", "Cast Firebolt"). FTB Quests reads a title or a description line
that is a JSON text component as one (``TextUtils#parseRawText``), so these titles and the two lines
that end a boss quest's text (its recommended level and equipment, ADR 0090) are components that translate through our
own texts (``content/texts/quest.yaml``) and the game's names of items, dungeons and spells, and a paragraph that names a
key (``{key:spellbook}``) is one that shows the player's own binding. The words of ``content/quest_words/`` get their
colours in every description (``quest_words.py``). A final boss quest's dependencies include its realm's
mandatory quests (``schema/quest.quest_dependencies``, RLM-367).

The generator writes the book's quests (``Content.book_quests``), not the files' one to one: a quest's character XP
is a reward the pipeline computes from its level and type (RLM-189), paid by ``/realmforge xp quest`` with the quest's
level, and a quest that buys something (Q1-4) becomes one quest per purchase, each taking its price in coins (item tasks
that consume) and hidden until the one before it is bought, since FTB Quests has no repeat limit and no price that
changes. A repeatable quest, a quest that sells something and the last purchase without a limit are FTB Quests' own
repeatable quests (``can_repeat``, RLM-886).

A task our mod counts (RLM-716: kills inside a structure, blocks broken, a place inside a structure reached) becomes FTB
Quests' stat task on a custom statistic of its own, ``realmforge:quest_<quest>_<key>`` (``schema/quest.quest_stat``),
which ``GeneratedQuestStats`` lists for ``ProgressionStats`` to register and the lang file names with the task's title, and
an entry of the datapack registry ``realmforge:quest_counter`` under the same name, from which ``progression/QuestCounters``
knows what raises it.

A structure task that lists structures gets a structure tag in the core mod's data, ``realmforge:quest/<quest>``, which
FTB Quests' structure task names (``world_structures.structure_tag``).

For the QA mod it writes ``GeneratedQuestBookExpectations`` (every chapter, quest, task and reward, which a GameTest
compares with the book FTB Quests loaded) and, from sample tasks, advancements in the QA mod's own data that a
GameTest completes through the triggers. Sample counters (``sample_counters``) get statistics and registry entries of the
QA mod's own, so the released jar holds none of them. A small sample book (``sample_book``), written by the same code into the QA
mod's data, shows that FTB Quests reads what our quests do not use yet: pages in groups, repeatable quests, structures,
kills by tag and a quest shop, which a GameTest buys from and sells to.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate import blocks, items
from realmforge_tools.generate.datapack import data_dir, translation_key
from realmforge_tools.generate.javagen import header, java_file_path, string_literal
from realmforge_tools.generate.world_structures import structure_tag
from realmforge_tools.id_universe import load_pack, load_vanilla
from realmforge_tools.project import JAVA_PACKAGE, MOD_ID, QA_JAVA_PACKAGE, QA_MOD_ID, RepoPaths
from realmforge_tools.quest_words import Part, QuestWords
from realmforge_tools.schema.chapter import ChapterDef, title_with_levels
from realmforge_tools.schema.coin import plural_key
from realmforge_tools.schema.common import LocalizedText
from realmforge_tools.schema.mob import mob_description_id
from realmforge_tools.schema.quest import (
    COUNTER_TASKS,
    CUSTOM_STATS,
    KEY_PLACEHOLDER,
    KEY_TEXT_GROUP,
    LEVEL_CAP_PLACEHOLDER,
    LEVEL_PLACEHOLDER,
    OWN_TASKS,
    PACK_KEYS,
    UNLIMITED,
    AdvancementRewardDef,
    AdvancementTaskDef,
    BlockBreakTaskDef,
    BossTaskDef,
    CheckmarkTaskDef,
    CounterTaskDef,
    DimensionTaskDef,
    DungeonRoomTaskDef,
    DungeonTaskDef,
    FrameTaskDef,
    GemRewardDef,
    ItemRewardDef,
    ItemTaskDef,
    KillTaskDef,
    LevelTaskDef,
    OwnTaskDef,
    ParagraphDef,
    PlaceDef,
    QuestDef,
    RaidWaveTaskDef,
    RewardDef,
    SpellTaskDef,
    StatTaskDef,
    StructureKillTaskDef,
    StructureReachTaskDef,
    StructureTaskDef,
    TaskDef,
    XpRewardDef,
    book_quests,
    chapter_key,
    code_string,
    object_id,
    page_group_key,
    page_key,
    quest_dependencies,
    quest_key,
    quest_rewards,
    quest_stat,
    quest_stats,
    reward_key,
    structure_reference,
    structure_tag_path,
    task_advancement_path,
    task_key,
)
from realmforge_tools.schema.quest_page import QuestPageDef, QuestPageGroupDef
from realmforge_tools.schema.quest_words import WORD_COLORS
from realmforge_tools.schema.realm import RealmDef
from realmforge_tools.schema.spell import SELF, SpellDef
from realmforge_tools.schema.text import text_key
from realmforge_tools.schema.world_structure import world_structure_tag

SOURCES = "content/quests/, content/quest_words/, content/quest_pages/ and content/chapters/"
SAMPLE_SOURCES = "the sample book of tools/realmforge_tools/generate/quests.py (sample_book)"
# Where the sample book lies in the QA mod's data, which a GameTest copies into a folder for FTB Quests to read.
SAMPLE_BOOK_DIR = "sample_quest_book"
# The resource the QA GameTest's bare caster has: a sample spell is free or costs it (castable_sample).
MANA = f"{MOD_ID}:mana"
LOCALE = "en_us"
# BaseQuestFile.VERSION in FTB Quests 26.1.2.9: a file of another version is marked changed and saved again on load.
FILE_VERSION = 13
# CommandReward#permissionLevel: 2 is LevelBasedPermissionSet.GAMEMASTER, the level /realmforge xp needs.
COMMAND_PERMISSION_LEVEL = 2
# FTB Quests' translation key of its own XP reward's name (assets/ftbquests/lang/en_us.json: "XP").
XP_NAME_KEY = "ftbquests.reward.ftbquests.xp"
GENERATED_PACKAGE = f"{JAVA_PACKAGE}.generated"
QA_GENERATED_PACKAGE = f"{QA_JAVA_PACKAGE}.generated"
# The datapack registry that says what raises a counted task's statistic (progression/ProgressionRegistries).
QUEST_COUNTER_REGISTRY = "quest_counter"
# The quest the QA mod's sample counters belong to, which no book holds.
SAMPLE_COUNTER_QUEST = "sample"
# Our criteria triggers (progression/ProgressionTriggers in the core mod, architecture 16).
LEVEL_REACHED = f"{MOD_ID}:level_reached"
DUNGEON_COMPLETED = f"{MOD_ID}:dungeon_completed"
SPELL_CAST = f"{MOD_ID}:spell_cast"
BOSS_DEFEATED = f"{MOD_ID}:boss_defeated"
PORTAL_FRAME_BUILT = f"{MOD_ID}:portal_frame_built"
DUNGEON_ROOM_REACHED = f"{MOD_ID}:dungeon_room_reached"
RAID_WAVE_DEFEATED = f"{MOD_ID}:raid_wave_defeated"
# The boss of the sample boss task: the boss framework's test boss, which a GameTest can kill anywhere.
SAMPLE_BOSS = "test_titan"
# The look of a note in a description, gray and italic, as FTB Quests draws a quest's subtitle.
NOTE_CODES = "&7&o"
# The one criterion of a task's advancement.
CRITERION = "done"
# The group of content/texts/ whose texts the generated titles and description lines use.
TEXT_GROUP = "quest"
# Vanilla items whose id is also a block's but whose name is an item's (item.minecraft.<path>), not the block's: they
# register with Items#registerItem, not #registerBlock (checked in the 26.1.2 sources, net.minecraft.world.item.Items).
VANILLA_ITEMS_NAMED_AS_ITEMS = frozenset(
    {"minecraft:nether_wart", "minecraft:resin_clump", "minecraft:wheat"}
)
ITEM_REGISTRY = "minecraft:item"
# Apotheosis's gem item and the components that make it one gem of one purity (``Apoth.Items``, ``Apoth.Components``).
GEM_ITEM = "apotheosis:gem"
GEM_COMPONENT = "apotheosis:gem"
PURITY_COMPONENT = "apotheosis:purity"
BLOCK_REGISTRY = "minecraft:block"
# The objects of the quest book and how FTB Quests resolves their rewards (Reward#isTeamReward, #getAutoClaimType): no
# reward of ours is a team reward (data.json5's default_reward_team is false), an advancement reward claims itself and
# every other reward waits for the player (default_autoclaim_rewards: "disabled").
AUTO_CLAIM_ENABLED = "enabled"
AUTO_CLAIM_DISABLED = "disabled"


@dataclass(frozen=True)
class BookPage:
    """A page of the quest book, which FTB Quests calls a chapter: a story chapter's, or a quest page."""

    id: str
    key: str
    title: str
    subtitle: str | None
    icon: str | None
    group: QuestPageGroupDef | None
    # Its place in its group (the default group without one), from 0, as FTB Quests saves ``order_index``.
    index: int
    quests: list[QuestDef]


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    names = _Names(content, paths)
    realms = {entry.model.id: entry.model for entry in content.realms}
    every_quest = content.book_quests()
    pages = book_pages(
        [entry.model for entry in content.chapters],
        realms,
        [entry.model for entry in content.quest_pages],
        every_quest,
    )
    sample_quests, sample_quest_pages = sample_book(content)
    sample_pages = book_pages(
        [entry.model for entry in content.chapters], realms, sample_quest_pages, sample_quests
    )
    files: dict[Path, bytes] = {
        java_file_path(paths.qa_generated / "java", QA_GENERATED_PACKAGE, "GeneratedQuestBookExpectations"): (
            _expectations(content, pages, every_quest, sample_pages, sample_quests)
        ),
        java_file_path(paths.qa_generated / "java", QA_GENERATED_PACKAGE, "GeneratedQuestCounterSamples"): (
            _counter_samples(sample_counters())
        ),
        java_file_path(paths.mod_generated / "java", GENERATED_PACKAGE, "GeneratedQuestStats"): (
            _stats_class(list(quest_stats(every_quest)))
        ),
    }
    qa_data = paths.qa_generated / "resources" / "data"
    for path, task in sample_tasks(content):
        files[qa_data / QA_MOD_ID / "advancement" / f"{path}.json"] = dump_json(task_advancement(task))
    files |= _counters(qa_data, QA_MOD_ID, sample_counters())
    files |= _book(qa_data / QA_MOD_ID / SAMPLE_BOOK_DIR, SAMPLE_SOURCES, sample_pages, sample_quests, names)
    files |= _quest_data(qa_data / MOD_ID, sample_quests)
    if every_quest:
        files |= _book(paths.pack_quests, SOURCES, pages, every_quest, names)
        files |= _quest_data(data_dir(paths), every_quest)
        files |= _counters(data_dir(paths).parent, MOD_ID, quest_stats(every_quest))
    return files


def translations(content: Content) -> dict[str, LocalizedText]:
    """The names of the counted tasks' statistics in the Statistics screen: the tasks' titles (RLM-716)."""
    names: dict[str, LocalizedText] = {}
    for stat, task in quest_stats(entry.model for entry in content.quests).items():
        assert task.title is not None  # the schema wants one
        names[f"stat.{MOD_ID}.{stat}"] = task.title
    return names


def _counters(data: Path, namespace: str, counters: dict[str, CounterTaskDef]) -> dict[Path, bytes]:
    """The ``realmforge:quest_counter`` entry of every counted task, by its statistic's name; ``data`` is a ``data``
    folder."""
    return {
        data / namespace / MOD_ID / QUEST_COUNTER_REGISTRY / f"{stat}.json": dump_json(
            counter_entry(f"{namespace}:{stat}", task)
        )
        for stat, task in counters.items()
    }


def counter_entry(stat: str, task: CounterTaskDef) -> dict[str, Any]:
    """What raises the statistic ``stat`` (``progression/QuestCounter``): an event and its filters."""
    entry: dict[str, Any] = {"statistic": stat}
    match task:
        case StructureKillTaskDef():
            entry["event"] = "kill"
            if task.category is not None:
                entry["category"] = task.category
            else:
                entry["entity"] = task.entity if task.entity is not None else f"#{task.entity_tag}"
        case BlockBreakTaskDef():
            entry["event"] = "block_break"
            entry["block"] = task.block if task.block is not None else f"#{task.block_tag}"
        case StructureReachTaskDef():
            entry["event"] = "reach"
            if task.height is not None:
                entry["height"] = task.height
    if task.structure is not None:
        entry["structures"] = task.structure if isinstance(task.structure, list) else [task.structure]
    if not isinstance(task, BlockBreakTaskDef) and task.piece is not None:
        entry["piece"] = task.piece
    return entry


def _book(
    root: Path, sources: str, pages: list[BookPage], every_quest: list[QuestDef], names: _Names
) -> dict[Path, bytes]:
    """The files of a quest book in the folder ``root``, as FTB Quests reads them."""

    def json5(data: dict[str, Any]) -> bytes:
        return header(Path(__file__), sources).encode("utf-8") + dump_json(data)

    lang = root / "lang" / LOCALE
    groups = page_groups(pages)
    files = {
        root / "data.json5": json5(_data()),
        root / "chapter_groups.json5": json5(
            {"chapter_groups": [{"id": _code(page_group_key(group.id))} for group in groups]}
        ),
    }
    page_texts: dict[str, Any] = {}
    reward_titles: dict[str, Any] = {}
    for page in pages:
        files[root / "chapters" / f"{page.id}.json5"] = json5(_chapter(page, every_quest))
        page_texts[_translation_key("chapter", page.key, "title")] = page.title
        if page.subtitle is not None:
            # A list, one entry per line (TranslationKey.CHAPTER_SUBTITLE).
            page_texts[_translation_key("chapter", page.key, "chapter_subtitle")] = [page.subtitle]
        texts: dict[str, Any] = {}
        for quest in page.quests:
            texts.update(_quest_texts(quest, names))
            reward_titles.update(_reward_titles(quest))
        files[lang / "chapters" / f"{page.id}.json5"] = json5(texts)
    files[lang / "chapter.json5"] = json5(page_texts)
    if groups:
        files[lang / "chapter_group.json5"] = json5(
            {
                _translation_key("chapter_group", page_group_key(group.id), "title"): group.title.en_us
                for group in groups
            }
        )
    if reward_titles:
        files[lang / "reward.json5"] = json5(reward_titles)
    return files


def _quest_data(data: Path, quests: list[QuestDef]) -> dict[Path, bytes]:
    """What the quests need in our own data (``data`` is a ``data/realmforge`` folder): an advancement per task of our
    own kinds and a structure tag per structure task with a list."""
    files: dict[Path, bytes] = {}
    for quest in quests:
        for task in quest.tasks:
            if isinstance(task, OWN_TASKS):
                path = task_advancement_path(quest.id, task)
                files[data / "advancement" / f"{path}.json"] = dump_json(task_advancement(task))
            elif isinstance(task, StructureTaskDef) and isinstance(task.structure, list):
                path = structure_tag_path(quest.id)
                files[data / "tags" / "worldgen" / "structure" / f"{path}.json"] = dump_json(
                    structure_tag(task.structure)
                )
    return files


def book_pages(
    chapters: Iterable[ChapterDef],
    realms: dict[str, RealmDef],
    pages: Iterable[QuestPageDef],
    quests: Iterable[QuestDef],
) -> list[BookPage]:
    """The pages with quests, in the order the book shows them: the story chapters in story order, each after its guides
    (``before_chapter``), which makes the first chapter's guide the page a new player's book opens on, the quest pages
    without a group by their ``order``, then each group's pages by theirs, the groups by their first page's. FTB Quests
    always lists its default group, the pages without one, first."""
    on_chapter: dict[str, list[QuestDef]] = {}
    on_page: dict[str, list[QuestDef]] = {}
    for quest in sorted(quests, key=lambda quest: quest.id):
        if quest.page is None:
            on_chapter.setdefault(quest.chapter, []).append(quest)
        else:
            on_page.setdefault(quest.page, []).append(quest)
    shown = sorted((page for page in pages if page.id in on_page), key=lambda page: page.order)
    ordered: list[BookPage] = []
    for chapter in sorted(chapters, key=lambda chapter: chapter.order):
        ordered += [
            _quest_page(page, len(ordered) + index, on_page[page.id])
            for index, page in enumerate(page for page in shown if page.before_chapter == chapter.id)
        ]
        if chapter.id in on_chapter:
            ordered.append(
                BookPage(
                    id=chapter.id,
                    key=chapter_key(chapter.id),
                    title=title_with_levels(chapter, realms[chapter.realm]),
                    subtitle=None,
                    icon=None,
                    group=None,
                    index=len(ordered),
                    quests=on_chapter[chapter.id],
                )
            )
    # Each group's quest pages, the default group (None) first; a dict keeps the order of the groups' first pages.
    in_group: dict[str | None, list[QuestPageDef]] = {None: []}
    for page in shown:
        if page.before_chapter is None:
            in_group.setdefault(None if page.group is None else page.group.id, []).append(page)
    for group_id, group_pages in in_group.items():
        first = len(ordered) if group_id is None else 0
        ordered += [
            _quest_page(page, index, on_page[page.id]) for index, page in enumerate(group_pages, start=first)
        ]
    return ordered


def _quest_page(page: QuestPageDef, index: int, quests: list[QuestDef]) -> BookPage:
    return BookPage(
        id=page.id,
        key=page_key(page.id),
        title=page.title.en_us,
        subtitle=None if page.subtitle is None else page.subtitle.en_us,
        icon=page.icon,
        group=page.group,
        index=index,
        quests=quests,
    )


def page_groups(pages: list[BookPage]) -> list[QuestPageGroupDef]:
    """The groups of the pages, each once, in the order the book shows them."""
    groups = {page.group.id: page.group for page in reversed(pages) if page.group is not None}
    return list(reversed(groups.values()))


def task_advancement(task: OwnTaskDef) -> dict[str, Any]:
    """The advancement that stands for one of our own tasks: no display, one criterion of our triggers."""
    match task:
        case LevelTaskDef():
            criterion: dict[str, Any] = {
                "trigger": LEVEL_REACHED,
                "conditions": {"level": {"min": task.level}},
            }
        case DungeonTaskDef():
            criterion = {"trigger": DUNGEON_COMPLETED}
            if task.dungeon is not None:
                criterion["conditions"] = {"dungeon": task.dungeon}
        case SpellTaskDef():
            criterion = {"trigger": SPELL_CAST}
            if task.spell is not None:
                criterion["conditions"] = {"spell": task.spell}
        case BossTaskDef():
            criterion = {"trigger": BOSS_DEFEATED, "conditions": {"boss": task.boss}}
        case FrameTaskDef():
            criterion = {"trigger": PORTAL_FRAME_BUILT}
        case DungeonRoomTaskDef():
            criterion = {
                "trigger": DUNGEON_ROOM_REACHED,
                "conditions": {"dungeon": task.dungeon, "role": task.role},
            }
        case RaidWaveTaskDef():
            criterion = {"trigger": RAID_WAVE_DEFEATED, "conditions": {"wave": {"min": task.wave}}}
    return {"criteria": {CRITERION: criterion}, "requirements": [[CRITERION]]}


def sample_tasks(content: Content) -> list[tuple[str, OwnTaskDef]]:
    """One task of each of our kinds, for the QA mod's advancements (``realmforge_qa:quest_task/<name>``) that a
    GameTest completes: a level, any dungeon and the first dungeon type, any spell and the first spell a player casts on
    themselves at once (``castable_sample``), which a test casts without a target, the test boss, a frame, a raid's
    second wave and the room that ends a run of the first dungeon type. Without a dungeon type, such a spell or the test boss, its sample is left
    out."""
    samples: list[tuple[str, OwnTaskDef]] = [
        ("quest_task/level", LevelTaskDef(type="level", level=5)),
        ("quest_task/any_dungeon", DungeonTaskDef(type="dungeon")),
        ("quest_task/any_spell", SpellTaskDef(type="spell")),
        ("quest_task/frame", FrameTaskDef(type="frame")),
        ("quest_task/raid_wave", RaidWaveTaskDef(type="raid_wave", wave=2)),
    ]
    if content.dungeons:
        dungeon = f"{MOD_ID}:{content.dungeons[0].model.id}"
        samples.append(("quest_task/dungeon", DungeonTaskDef(type="dungeon", dungeon=dungeon)))
        role = content.dungeons[0].model.layout.ending
        room = DungeonRoomTaskDef(type="dungeon_room", dungeon=dungeon, role=role)
        samples.append(("quest_task/dungeon_room", room))
    if any(entry.model.id == SAMPLE_BOSS for entry in content.bosses):
        samples.append(("quest_task/boss", BossTaskDef(type="boss", boss=f"{MOD_ID}:{SAMPLE_BOSS}")))
    castable = [entry.model.id for entry in content.spells if castable_sample(entry.model)]
    if castable:
        samples.append(("quest_task/spell", SpellTaskDef(type="spell", spell=f"{MOD_ID}:{castable[0]}")))
    return samples


def sample_counters() -> dict[str, CounterTaskDef]:
    """Counted tasks of every kind and filter, by their statistics' names, for the QA mod's own statistics and registry
    entries, which ``QuestCounterGameTests`` raises in a pillager outpost, vanilla's jigsaw structure whose tower is a
    list element. Their titles are the QA mod's hand-written lang file's."""
    outpost = "minecraft:pillager_outpost"
    tasks: list[CounterTaskDef] = [
        StructureKillTaskDef(
            type="structure_kill",
            key="husks",
            title=LocalizedText(en_us="Sample: Husks in an Outpost"),
            structure=outpost,
            entity="minecraft:husk",
            count=2,
        ),
        StructureKillTaskDef(
            type="structure_kill",
            key="tower_monsters",
            title=LocalizedText(en_us="Sample: Monsters in the Watchtower"),
            structure=["#minecraft:village", outpost],
            category="monster",
            piece="watchtower",
        ),
        StructureKillTaskDef(
            type="structure_kill",
            key="village_undead",
            title=LocalizedText(en_us="Sample: Undead in a Village"),
            structure="#minecraft:village",
            entity_tag="minecraft:undead",
        ),
        StructureKillTaskDef(
            type="structure_kill",
            key="outpost_undead",
            title=LocalizedText(en_us="Sample: Undead in an Outpost"),
            structure=outpost,
            entity_tag="minecraft:undead",
        ),
        BlockBreakTaskDef(
            type="block_break",
            key="stone",
            title=LocalizedText(en_us="Sample: Stone Broken"),
            block="minecraft:stone",
        ),
        BlockBreakTaskDef(
            type="block_break",
            key="outpost_logs",
            title=LocalizedText(en_us="Sample: Logs Broken in an Outpost"),
            block_tag="minecraft:logs",
            structure=outpost,
        ),
        StructureReachTaskDef(
            type="structure_reach",
            key="tower",
            title=LocalizedText(en_us="Sample: Watchtower Reached"),
            structure=outpost,
            piece="watchtower",
        ),
        StructureReachTaskDef(
            type="structure_reach",
            key="tower_top",
            title=LocalizedText(en_us="Sample: Top of an Outpost Reached"),
            structure=outpost,
            height=12,
        ),
    ]
    return {quest_stat(SAMPLE_COUNTER_QUEST, task): task for task in tasks}


def sample_book(content: Content) -> tuple[list[QuestDef], list[QuestPageDef]]:
    """The quests and quest pages of the QA mod's sample book, which a GameTest loads with FTB Quests and compares with
    the pipeline's expectations (RLM-712): the first story chapter with a structure task that lists structures, a page
    without a group with structure tasks on a tag and on one structure, a page in a group with kills by tag and a
    repeatable quest, and a shop (RLM-886): a purchase without a limit, one whose price doubles up to a cap, one whose
    first is free and a sale. It names vanilla's ids and our coins only, so no other content change touches it."""
    chapter = min((entry.model for entry in content.chapters), key=lambda chapter: chapter.order)

    def quest(id_: str, x: int, title: str, **fields: Any) -> QuestDef:
        return QuestDef.model_validate(
            {
                "id": id_,
                "chapter": chapter.id,
                "realm": chapter.realm,
                "level": 5,
                "title": {"en_us": title},
                "position": {"x": x, "y": 0},
                **fields,
            }
        )

    group = QuestPageGroupDef.model_validate({"id": "sample_group", "title": {"en_us": "Sample Group"}})
    pages = [
        QuestPageDef.model_validate(
            {
                "id": "sample_trials",
                "title": {"en_us": "Sample Trials"},
                "subtitle": {"en_us": "A page in a group."},
                "icon": "minecraft:iron_sword",
                "order": 1,
                "group": group,
            }
        ),
        QuestPageDef.model_validate(
            {
                "id": "sample_basics",
                "title": {"en_us": "Sample Basics"},
                "icon": "minecraft:book",
                "order": 2,
            }
        ),
        QuestPageDef.model_validate(
            {
                "id": "sample_shop",
                "title": {"en_us": "Sample Shop"},
                "icon": "minecraft:chest",
                "order": 3,
            }
        ),
    ]
    quests = [
        quest(
            "sample_mine",
            0,
            "Sample Mine",
            place={"structure": "minecraft:mineshaft", "name": {"en_us": "a mineshaft"}},
            tasks=[{"type": "structure", "structure": ["minecraft:mineshaft", "minecraft:mineshaft_mesa"]}],
        ),
        quest(
            "sample_landmarks",
            0,
            "Sample Landmarks",
            page="sample_basics",
            tasks=[
                {
                    "type": "structure",
                    "structure": "#minecraft:village",
                    "title": {"en_us": "Visit a village"},
                },
                {
                    "type": "structure",
                    "structure": "minecraft:ancient_city",
                    "title": {"en_us": "Visit an ancient city"},
                },
            ],
        ),
        quest(
            "sample_undead",
            0,
            "Sample Hunt",
            page="sample_trials",
            tasks=[
                {
                    "type": "kill",
                    "entity_tag": "minecraft:undead",
                    "count": 10,
                    "title": {"en_us": "Slay 10 undead"},
                },
                {"type": "kill", "entity": "minecraft:creeper", "count": 3},
            ],
        ),
        quest(
            "sample_trade",
            2,
            "Sample Trade",
            page="sample_trials",
            dependencies=["sample_undead"],
            repeatable=True,
            xp=0,
            tasks=[{"type": "item", "item": "minecraft:rotten_flesh", "count": 64, "consume": True}],
            rewards=[{"type": "item", "item": "minecraft:emerald"}],
        ),
        quest(
            "sample_bread",
            0,
            "Sample Purchase",
            page="sample_shop",
            optional=True,
            buy={"item": "minecraft:bread", "price": 20, "limit": UNLIMITED},
        ),
        # 50, 100, 200, then 300 again and again.
        quest(
            "sample_paper",
            2,
            "Sample Rising Price",
            page="sample_shop",
            optional=True,
            buy={
                "item": "minecraft:paper",
                "price": 50,
                "price_factor": 2.0,
                "price_cap": 300,
                "limit": UNLIMITED,
            },
        ),
        quest(
            "sample_compass",
            7,
            "Sample Free Purchase",
            page="sample_shop",
            optional=True,
            buy={"item": "minecraft:compass", "price": 30, "limit": UNLIMITED, "first_free": True},
        ),
        quest(
            "sample_flesh",
            10,
            "Sample Sale",
            page="sample_shop",
            optional=True,
            sell={"item": "minecraft:rotten_flesh", "count": 64, "pays": 110},
        ),
    ]
    # Without the curve of a kill's XP, so no sample gives character XP.
    return book_quests(quests, content.coins(), None), pages


def castable_sample(spell: SpellDef) -> bool:
    """Whether the GameTest's bare caster can cast ``spell`` on itself at once (RLM-472): a player's spell that is
    cast (no passive, no aura), targets its caster, lands at once (instant, without a swing's animation: the game's
    ``SpellCast#instant``), needs nothing in hand, waits for no window (a kill, a block), and is free or costs mana,
    the one resource that caster has. A self-targeted shout that costs rage, a self channel, a swing, a spell that
    needs a weapon or one that only a kill opens would fail the test's cast, in whatever content pull request added
    it. These are all of ``SpellCaster#cast``'s refusals and delays that a spell's own data decides for a fresh
    caster on itself: a target's health or distance is no condition of a self-targeted spell, since validation
    keeps those to spells at an enemy."""
    return (
        not spell.npc_only
        and spell.is_cast
        and spell.targeting.type == SELF
        and spell.cast.type == "instant"
        and spell.cast.animation_seconds is None
        and not spell.requires
        and spell.window is None
        and (spell.cost is None or spell.cost.resource == MANA)
    )


class _Names:
    """Text components that name things through the game's own translations, and the words with a colour."""

    def __init__(self, content: Content, paths: RepoPaths) -> None:
        self.words = QuestWords(content)
        self._level_caps = {entry.model.id: entry.model.level_cap for entry in content.chapters}
        self._items = {entry.model.id for entry in content.items}
        self._blocks = {entry.model.id for entry in content.blocks}
        self._places = {
            world_structure_tag(entry.model.id): entry.model.name.en_us for entry in content.structures
        }
        self._bosses = {f"{MOD_ID}:{entry.model.id}": entry.model.entity for entry in content.bosses}
        self._paths = paths
        self._block_items: set[str] | None = None

    def level_cap(self, quest: QuestDef) -> int:
        """The level cap while the quest's chapter is not completed, which ``{level_cap}`` shows."""
        return self._level_caps[quest.chapter]

    def place(self, place: PlaceDef) -> str:
        """What the text calls a quest's place: its own name, or that of the entry of content/structures/ it names."""
        return place.name.en_us if place.name is not None else self._places[place.structure]

    def boss(self, boss: str) -> dict[str, Any]:
        """A boss's name: its body's, the entity type of content/mobs/ its fight runs on."""
        return _translate(mob_description_id(self._bosses[boss].split(":", 1)[1]))

    def coin(self, coin: str, count: int) -> dict[str, Any]:
        """The name of ``count`` of our coins: "Copper Coin", or "Copper Coins" for more than one."""
        return self.item(coin) if count == 1 else _translate(plural_key(coin.split(":", 1)[1]))

    def item(self, item: str) -> dict[str, Any]:
        """An item's name: ours from content, vanilla's under ``block.minecraft.<path>`` for a block item (its id is a
        block's too) and ``item.minecraft.<path>`` for the rest (Item.Properties#useBlockDescriptionPrefix), and
        another mod's the same way: the pack snapshot knows a block by that very lang key (``pack_ids.py``)."""
        namespace, path = item.split(":", 1)
        if namespace == MOD_ID:
            return _translate(
                items.translation_key(path) if path in self._items else blocks.translation_key(path)
            )
        if self._block_items is None:
            universes = (load_vanilla(self._paths), load_pack(self._paths))
            blocks_known = set().union(*(known.registries[BLOCK_REGISTRY] for known in universes))
            self._block_items = blocks_known - VANILLA_ITEMS_NAMED_AS_ITEMS
        prefix = "block" if item in self._block_items else "item"
        return _translate(f"{prefix}.{namespace}.{path.replace('/', '.')}")


def _translate(key: str, *args: Any) -> dict[str, Any]:
    component: dict[str, Any] = {"translate": key}
    if args:
        component["with"] = list(args)
    return component


def _text(name: str, *args: Any) -> dict[str, Any]:
    """One of our quest texts (content/texts/quest.yaml)."""
    return _translate(text_key(TEXT_GROUP, name), *args)


def _component(component: dict[str, Any]) -> str:
    """A text component as FTB Quests reads it from a title or a description line: one line of JSON."""
    return json.dumps(component, ensure_ascii=False, separators=(",", ":"))


def _listed(components: list[Any]) -> list[Any]:
    """Names in a row, separated by commas: one component."""
    joined: list[Any] = [""]
    for i, component in enumerate(components):
        joined += [", ", component] if i else [component]
    return joined


def task_title(task: OwnTaskDef, names: _Names) -> dict[str, Any]:
    """The title of one of our own tasks, from data: "Reach level 5", "Complete Prisoner's Kingdom", "Cast a Spell",
    "Defeat Astone, the Unbroken"."""
    match task:
        case LevelTaskDef():
            return _text("task_level", task.level)
        case DungeonTaskDef():
            if task.dungeon is None:
                return _text("task_any_dungeon")
            return _text("task_dungeon", _translate(_registry_name("dungeon_type", task.dungeon)))
        case SpellTaskDef():
            if task.spell is None:
                return _text("task_any_spell")
            return _text("task_spell", _translate(_registry_name("spell", task.spell)))
        case BossTaskDef():
            return _text("task_boss", names.boss(task.boss))
        case FrameTaskDef():
            return _text("task_frame")
        case DungeonRoomTaskDef():
            return _text(
                "task_dungeon_room",
                _text(f"room_{task.role}"),
                _translate(_registry_name("dungeon_type", task.dungeon)),
            )
        case RaidWaveTaskDef():
            return _text("task_raid_wave", task.wave)


def _registry_name(registry: str, entry: str) -> str:
    """The name key of one of our datapack entries (``realm.realmforge.stone.name``)."""
    return translation_key(registry, entry.split(":", 1)[1], "name")


def boss_lines(quest: QuestDef, names: _Names) -> list[dict[str, Any]]:
    """What a boss quest's text ends with, and no other quest's (ADR 0090): its recommended level and equipment."""
    if not quest.equipment:
        return []
    return [
        _text("level", quest.level),
        _text("equipment", _listed([names.item(item) for item in quest.equipment])),
    ]


def shop_lines(quest: QuestDef, names: _Names) -> list[dict[str, Any]]:
    """The generated line of a quest in the quest shop; none for any other quest.

    A purchase (Q1-4) says which of how many it is when its limit allows more than one, and nothing without a limit: its
    price shows as its tasks. A free first purchase says that it is free (RLM-886). A sale says what it takes and what it
    pays, the rewards the book gives it."""
    if quest.buy is not None:
        if quest.free:
            return [_text("purchase_free")]
        if quest.buy.limit == UNLIMITED or quest.buy.limit == 1:
            return []
        return [_text("purchase", quest.paid_purchase, quest.buy.limit)]
    if quest.sell is not None:
        coins: list[Any] = []
        for reward in quest.rewards:
            assert isinstance(reward, ItemRewardDef)
            coins.append([f"{reward.count} ", names.coin(reward.item, reward.count)])
        return [_text("sale", quest.sell.count, names.item(quest.sell.item), _listed(coins))]
    return []


def _code(key: str) -> str:
    return code_string(object_id(key))


def _translation_key(object_type: str, key: str, field: str) -> str:
    return f"{object_type}.{_code(key)}.{field}"


def _data() -> dict[str, Any]:
    """The book's settings, in the order FTB Quests writes them (``BaseQuestFile#writeData``); its constructor's
    defaults except the file version."""
    return {
        "version": FILE_VERSION,
        "default_reward_team": False,
        "default_consume_items": False,
        "default_autoclaim_rewards": AUTO_CLAIM_DISABLED,
        "default_quest_shape": "circle",
        "default_quest_disable_jei": False,
        "emergency_items_cooldown": 300,
        "drop_loot_crates": False,
        "disable_gui": False,
        "grid_scale": 0.5,
        "pause_game": False,
        "lock_message": "",
        "progression_mode": "linear",
        "detection_delay": 20,
        "show_lock_icons": False,
        "drop_book_on_death": False,
        "hide_excluded_quests": False,
        "fallback_locale": LOCALE,
        "verify_on_load": False,
    }


def _chapter(page: BookPage, every_quest: list[QuestDef]) -> dict[str, Any]:
    """A page, which FTB Quests calls a chapter; the default group's id is empty."""
    data: dict[str, Any] = {"id": _code(page.key)}
    if page.icon is not None:
        data["icon"] = _item_stack(page.icon)
    return data | {
        "group": _group_code(page),
        "order_index": page.index,
        "filename": page.id,
        "default_quest_shape": "",
        "default_hide_dependency_lines": False,
        "quests": [_quest(quest, every_quest) for quest in page.quests],
        "quest_links": [],
        "images": [],
    }


def _group_code(page: BookPage) -> str:
    return "" if page.group is None else _code(page_group_key(page.group.id))


def _item_stack(item: str) -> dict[str, Any]:
    return {"id": item, "count": 1}


def _quest(quest: QuestDef, every_quest: list[QuestDef]) -> dict[str, Any]:
    data: dict[str, Any] = {"id": _code(quest_key(quest.id)), "x": quest.position.x, "y": quest.position.y}
    if quest.icon is not None:
        data["icon"] = _item_stack(quest.icon)
    dependencies = quest_dependencies(quest, every_quest)
    if dependencies:
        data["dependencies"] = [_code(quest_key(dependency)) for dependency in dependencies]
    if quest.optional:
        data["optional"] = True
    if quest.hide_until_dependencies_complete:
        data["hide_until_deps_complete"] = True
    if quest.repeatable:
        data["can_repeat"] = True
    data["tasks"] = [_task(quest, task) for task in quest.tasks]
    data["rewards"] = [_reward(quest, reward) for reward in quest_rewards(quest)]
    return data


def _task(quest: QuestDef, task: TaskDef) -> dict[str, Any]:
    data: dict[str, Any] = {"id": _code(task_key(quest.id, task.effective_key()))}
    match task:
        case ItemTaskDef():
            data |= {
                "type": "item",
                "item": _item_stack(task.item),
                "count": task.count,
                "consume_items": task.consume,
            }
        case AdvancementTaskDef():
            data |= {"type": "advancement", "advancement": task.advancement, "criterion": task.criterion}
        case StatTaskDef():
            data |= {"type": "stat", "stat": task.stat, "value": task.value}
        case KillTaskDef():
            # KillTask#readData: the tag's key is camelCase, unlike the config screen's entity_type_tag.
            target = {"entity": task.entity} if task.entity is not None else {"entityTypeTag": task.target}
            data |= {"type": "kill", **target, "value": task.count}
        case StructureTaskDef():
            data |= {"type": "structure", "structure": structure_reference(quest.id, task)}
        case DimensionTaskDef():
            data |= {"type": "dimension", "dimension": task.dimension}
        case CheckmarkTaskDef():
            data |= {"type": "checkmark"}
        case (
            LevelTaskDef()
            | DungeonTaskDef()
            | SpellTaskDef()
            | BossTaskDef()
            | FrameTaskDef()
            | DungeonRoomTaskDef()
            | RaidWaveTaskDef()
        ):
            data |= {
                "type": "advancement",
                "advancement": f"{MOD_ID}:{task_advancement_path(quest.id, task)}",
                "criterion": "",
            }
        case StructureKillTaskDef() | BlockBreakTaskDef() | StructureReachTaskDef():
            data |= {"type": "stat", "stat": f"{MOD_ID}:{quest_stat(quest.id, task)}", "value": task.goal}
    return data


def _reward(quest: QuestDef, reward: RewardDef) -> dict[str, Any]:
    data: dict[str, Any] = {"id": _code(reward_key(quest.id, reward.effective_key()))}
    match reward:
        case ItemRewardDef():
            data |= {"type": "item", "item": _item_stack(reward.item), "count": reward.count}
        case GemRewardDef():
            # ItemReward#readData reads the stack with ItemStack.CODEC, so Apotheosis's components come along.
            components = {GEM_COMPONENT: reward.gem, PURITY_COMPONENT: reward.purity}
            data |= {"type": "item", "item": _item_stack(GEM_ITEM) | {"components": components}, "count": 1}
        case XpRewardDef():
            data |= {
                "type": "command",
                "command": xp_command(reward),
                "permission_level": COMMAND_PERMISSION_LEVEL,
                "silent": True,
            }
        case AdvancementRewardDef():
            data |= {
                "type": "advancement",
                "team_reward": False,
                "auto": AUTO_CLAIM_ENABLED,
                "advancement": reward.advancement,
                "criterion": "",
            }
    return data


def xp_command(reward: XpRewardDef) -> str:
    """The command that pays a quest's character XP to the claiming player (FTB Quests puts the name in ``{p}``):
    ``/realmforge xp quest`` with the quest's level, which lowers the XP of a player far above it (RLM-189), or
    ``/realmforge xp add`` for a quest without a level."""
    if reward.level is None:
        return f"/realmforge xp add {{p}} {reward.amount}"
    return f"/realmforge xp quest {{p}} {reward.amount} {reward.level}"


def _paragraph(paragraph: ParagraphDef, quest: QuestDef, names: _Names) -> str:
    """A paragraph of a description with its words in their colours (``quest_words.py``) and its levels filled in.

    Without a key it is plain text with Minecraft's colour codes (``&aMaren Vell&r``), which FTB Quests reads. With a key
    ({key:spellbook}) it is a text component whose keybind parts show the player's own binding
    (``TextUtils#parseRawText`` reads a line that is a JSON array as one). A note is gray and italic as a whole, so its
    words keep that colour."""
    text = paragraph.en_us.replace(LEVEL_PLACEHOLDER, str(quest.level_task_level()))
    text = text.replace(LEVEL_CAP_PLACEHOLDER, str(names.level_cap(quest)))
    note = paragraph.kind == "note"
    parts = [Part(text, None)] if note else names.words.parts(text, quest.plain_words)
    if KEY_PLACEHOLDER.search(text) is None:
        coloured = "".join(
            part.text if part.color is None else f"{WORD_COLORS[part.color]}{part.text}&r" for part in parts
        )
        return f"{NOTE_CODES}{coloured}" if note else coloured
    # The first element is the parent of the rest, which take its style: empty for a story, the note's look for a note.
    component: list[Any] = [{"text": "", "color": "gray", "italic": True} if note else ""]
    for part in parts:
        style = {} if part.color is None else {"color": part.color}
        # split with one group: the texts at the even places, the keys' names at the odd ones.
        for i, piece in enumerate(KEY_PLACEHOLDER.split(part.text)):
            if i % 2:
                component.append({"keybind": PACK_KEYS.get(piece) or text_key(KEY_TEXT_GROUP, piece)} | style)
            elif piece:
                component.append({"text": piece} | style if style else piece)
    return json.dumps(component, ensure_ascii=False, separators=(",", ":"))


def _quest_texts(quest: QuestDef, names: _Names) -> dict[str, Any]:
    key = quest_key(quest.id)
    texts: dict[str, Any] = {_translation_key("quest", key, "title"): quest.title.en_us}
    if quest.subtitle is not None:
        texts[_translation_key("quest", key, "quest_subtitle")] = quest.subtitle.en_us
    # One line per paragraph, an empty line between two paragraphs, then the generated block.
    lines: list[str] = []
    for paragraph in quest.description:
        lines += [*([""] if lines else []), _paragraph(paragraph, quest, names)]
    generated = [*shop_lines(quest, names), *boss_lines(quest, names)]
    if generated:
        lines += [*([""] if lines else []), *(_component(line) for line in generated)]
    texts[_translation_key("quest", key, "quest_desc")] = lines
    for task in quest.tasks:
        title_key = _translation_key("task", task_key(quest.id, task.effective_key()), "title")
        if task.title is not None:
            texts[title_key] = task.title.en_us
        elif isinstance(task, OWN_TASKS):
            texts[title_key] = _component(task_title(task, names))
        elif isinstance(task, StructureTaskDef):
            # FTB Quests' own title would show the raw id. The schema wants a place when there is no title.
            assert quest.place is not None
            texts[title_key] = _component(_text("task_structure", {"text": names.place(quest.place)}))
    return texts


def _reward_titles(quest: QuestDef) -> dict[str, Any]:
    titles: dict[str, Any] = {}
    for reward in quest_rewards(quest):
        if isinstance(reward, XpRewardDef):
            # A text component, which FTB Quests reads from a title that is a JSON array (TextUtils#parseRawText).
            title = [{"translate": XP_NAME_KEY}, ": ", {"text": f"+{reward.amount}", "color": "green"}]
            key = reward_key(quest.id, reward.effective_key())
            titles[_translation_key("reward", key, "title")] = json.dumps(title, ensure_ascii=False)
    return titles


def _ftb_type(task: TaskDef) -> str:
    """The FTB Quests type a task becomes (``RegisteredQuestObjectType#getTypeForSerialization``)."""
    if isinstance(task, COUNTER_TASKS):
        return "stat"
    return "advancement" if isinstance(task, OWN_TASKS) else task.type


def _ftb_reward_type(reward: RewardDef) -> str:
    match reward:
        case XpRewardDef():
            return "command"
        case GemRewardDef():
            return "item"
        case _:
            return reward.type


def _reward_target(reward: RewardDef) -> str:
    """What an item reward gives, ``4 minecraft:bread``, which the GameTest reads back; empty for the rest."""
    match reward:
        case ItemRewardDef():
            return f"{reward.count} {reward.item}"
        case GemRewardDef():
            return f"1 {GEM_ITEM}"
        case _:
            return ""


def _ftb_target(quest: QuestDef, task: TaskDef) -> str:
    """What a kill or structure task is about, a tag after ``#``, which the GameTest reads back; empty for the rest."""
    match task:
        case KillTaskDef():
            return task.target
        case StructureTaskDef():
            return structure_reference(quest.id, task)
        case _:
            return ""


def _page_rows(pages: list[BookPage], every_quest: list[QuestDef]) -> list[str]:
    """The ``ChapterExpectation`` of every page."""
    rows = []
    for page in pages:
        quest_rows = []
        for quest in page.quests:
            tasks = [
                f"new TaskExpectation({string_literal(_code(task_key(quest.id, task.effective_key())))}, "
                f"{string_literal(_ftb_type(task))}, {string_literal(_ftb_target(quest, task))})"
                for task in quest.tasks
            ]
            rewards = []
            for reward in quest_rewards(quest):
                auto = AUTO_CLAIM_ENABLED if isinstance(reward, AdvancementRewardDef) else AUTO_CLAIM_DISABLED
                rewards.append(
                    f"new RewardExpectation({string_literal(_code(reward_key(quest.id, reward.effective_key())))}, "
                    f"{string_literal(_ftb_reward_type(reward))}, false, {string_literal(auto)}, "
                    f"{string_literal(_reward_target(reward))})"
                )
            dependencies = [
                _code(quest_key(dependency)) for dependency in quest_dependencies(quest, every_quest)
            ]
            quest_rows.append(
                "                    new QuestExpectation(\n"
                f"                            {string_literal(f'{MOD_ID}:{quest.id}')}, "
                f"{string_literal(_code(quest_key(quest.id)))}, {_boolean(quest.optional)}, "
                f"{_boolean(quest.repeatable)},\n"
                f"                            {_strings(dependencies)},\n"
                f"                            {_inline(tasks)},\n"
                f"                            {_inline(rewards)})"
            )
        rows.append(
            "            new ChapterExpectation(\n"
            f"                    {string_literal(f'{MOD_ID}:{page.id}')}, {string_literal(_code(page.key))},\n"
            f"                    {string_literal(page.title)}, {string_literal(page.subtitle or '')}, "
            f"{string_literal(_group_code(page))},\n"
            f"                    {_rows(quest_rows)})"
        )
    return rows


def _group_rows(pages: list[BookPage]) -> list[str]:
    return [
        f"            new GroupExpectation({string_literal(_code(page_group_key(group.id)))}, "
        f"{string_literal(group.title.en_us)})"
        for group in page_groups(pages)
    ]


def _expectations(
    content: Content,
    pages: list[BookPage],
    every_quest: list[QuestDef],
    sample_pages: list[BookPage],
    sample_quests: list[QuestDef],
) -> bytes:
    """The quest book as FTB Quests should load it, the sample book and the sample task advancements."""
    samples = [
        f"            new TaskSample({string_literal(f'{QA_MOD_ID}:{path}')}, {string_literal(task.type)}, "
        f"{_target(task)})"
        for path, task in sample_tasks(content)
    ]
    stats = [f'"{MOD_ID}:{stat}"' for stat in (*CUSTOM_STATS, *quest_stats(every_quest))]
    source = (
        header(
            Path(__file__),
            "content/quests/, content/quest_pages/, content/chapters/, content/dungeons/, content/spells/ and "
            "content/bosses/",
        )
        + f"package {QA_GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "import java.util.Map;\n"
        "\n"
        "/**\n"
        " * What {@code content/quests/} says the quest book holds, so a GameTest can compare it with the book FTB Quests\n"
        " * loaded, and our sample quest tasks (architecture 16). Ids are FTB Quests' 16 hex digits, types its own\n"
        " * ({@code RegisteredQuestObjectType#getTypeForSerialization}); a reward's team and auto-claim are as FTB Quests\n"
        " * resolves them ({@code Reward#isTeamReward}, {@code Reward#getAutoClaimType}).\n"
        " */\n"
        "public final class GeneratedQuestBookExpectations {\n"
        "    /** A group of quest pages, by its quest book id. */\n"
        "    public record GroupExpectation(String code, String title) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * A page of ours, which FTB Quests calls a chapter: a story chapter or a quest page, by its content id and its\n"
        "     * quest book id, with its quests in content id order. The subtitle is empty for none, the group for the default\n"
        "     * group.\n"
        "     */\n"
        "    public record ChapterExpectation(String id, String code, String title, String subtitle, String group,\n"
        "            List<QuestExpectation> quests) {\n"
        "    }\n"
        "\n"
        "    /** A quest, with the quest book ids of the quests it waits for. */\n"
        "    public record QuestExpectation(String id, String code, boolean optional, boolean repeatable,\n"
        "            List<String> dependencies, List<TaskExpectation> tasks, List<RewardExpectation> rewards) {\n"
        "    }\n"
        "\n"
        "    /** A task; its target is a kill task's entity type or a structure task's structure, a tag after #, or empty. */\n"
        "    public record TaskExpectation(String code, String type, String target) {\n"
        "    }\n"
        "\n"
        "    /** A reward; its target is what an item reward gives, as in 4 minecraft:bread, or empty. */\n"
        "    public record RewardExpectation(String code, String type, boolean team, String autoClaim, String target) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * A sample of one of our own quest tasks: the QA mod's advancement the pipeline wrote for it, its kind\n"
        "     * ({@code level}, {@code dungeon}, {@code spell}, {@code boss}, {@code frame}, {@code dungeon_room},\n"
        "     * {@code raid_wave}) and its target: the level, the wave, or the dungeon type's, spell's or boss's id, empty\n"
        "     * for any and for a frame; a dungeon room's is the dungeon type's id, a space and the room's role.\n"
        "     */\n"
        "    public record TaskSample(String advancement, String kind, String target) {\n"
        "    }\n"
        "\n"
        "    /** The groups of the quest pages, in the order the book shows them. */\n"
        f"    public static final List<GroupExpectation> GROUPS = {_rows(_group_rows(pages))};\n"
        "\n"
        "    /** The pages of ours, in the order the book shows them; empty while {@code content/quests/} is. */\n"
        "    public static final List<ChapterExpectation> CHAPTERS = "
        f"{_rows(_page_rows(pages, every_quest))};\n"
        "\n"
        "    /** The folder of the sample quest book in the QA mod's data. */\n"
        f"    public static final String SAMPLE_BOOK = {string_literal(SAMPLE_BOOK_DIR)};\n"
        "\n"
        "    /** The groups of the sample quest book. */\n"
        f"    public static final List<GroupExpectation> SAMPLE_GROUPS = {_rows(_group_rows(sample_pages))};\n"
        "\n"
        "    /** The pages of the sample quest book. */\n"
        "    public static final List<ChapterExpectation> SAMPLE_CHAPTERS = "
        f"{_rows(_page_rows(sample_pages, sample_quests))};\n"
        "\n"
        "    /** The structure tags written for the sample book's structure tasks with a list, with their structures. */\n"
        f"    public static final Map<String, List<String>> SAMPLE_STRUCTURE_TAGS = {_structure_tags(sample_quests)};\n"
        "\n"
        f"    public static final List<TaskSample> TASK_SAMPLES = {_rows(samples)};\n"
        "\n"
        "    /** Our custom statistics: those a stat task may name, and those of the quests' counted tasks. */\n"
        f"    public static final List<String> CUSTOM_STATS = List.of({', '.join(stats)});\n"
        "\n"
        "    private GeneratedQuestBookExpectations() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _stats_class(stats: list[str]) -> bytes:
    """The core mod's list of the counted tasks' statistics, which ``ProgressionStats`` registers (RLM-716)."""
    names = ["            " + string_literal(stat) for stat in stats]
    source = (
        header(Path(__file__), "content/quests/") + f"package {GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "\n"
        "/**\n"
        " * The custom statistics of the quests' tasks that our mod counts (kills and places inside structures, broken\n"
        " * blocks): {@code ProgressionStats} registers them, and the entry of the same name in the registry\n"
        " * {@code realmforge:quest_counter} says what raises each.\n"
        " */\n"
        "public final class GeneratedQuestStats {\n"
        "    /** Their paths in our namespace. */\n"
        f"    public static final List<String> NAMES = {_rows(names)};\n"
        "\n"
        "    private GeneratedQuestStats() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _counter_samples(counters: dict[str, CounterTaskDef]) -> bytes:
    """The QA mod's sample counters, which it registers like the core mod's."""
    rows = []
    for stat, task in counters.items():
        assert task.title is not None
        rows.append(
            f"            new CounterSample({string_literal(stat)}, {string_literal(task.title.en_us)})"
        )
    source = (
        header(Path(__file__), "its sample counters (sample_counters)") + f"package {QA_GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "\n"
        "/** Sample tasks that our mod counts (architecture 16), with statistics in the QA mod's namespace. */\n"
        "public final class GeneratedQuestCounterSamples {\n"
        "    /** A statistic's path in the QA mod's namespace and its name in the Statistics screen. */\n"
        "    public record CounterSample(String stat, String title) {\n"
        "    }\n"
        "\n"
        f"    public static final List<CounterSample> SAMPLES = {_rows(rows)};\n"
        "\n"
        "    private GeneratedQuestCounterSamples() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _target(task: OwnTaskDef) -> str:
    match task:
        case RaidWaveTaskDef():
            return string_literal(str(task.wave))
        case LevelTaskDef():
            return string_literal(str(task.level))
        case DungeonTaskDef():
            return string_literal(task.dungeon or "")
        case SpellTaskDef():
            return string_literal(task.spell or "")
        case BossTaskDef():
            return string_literal(task.boss)
        case FrameTaskDef():
            return string_literal("")
        case DungeonRoomTaskDef():
            return string_literal(f"{task.dungeon} {task.role}")


def _structure_tags(quests: list[QuestDef]) -> str:
    entries = [
        f"{string_literal(f'{MOD_ID}:{structure_tag_path(quest.id)}')}, {_strings(sorted(task.structure))}"
        for quest in quests
        for task in quest.tasks
        if isinstance(task, StructureTaskDef) and isinstance(task.structure, list)
    ]
    return f"Map.of({', '.join(entries)})"


def _boolean(value: bool) -> str:
    return "true" if value else "false"


def _rows(rows: list[str]) -> str:
    """A ``List.of`` with one row per line."""
    return "List.of(\n" + ",\n".join(rows) + ")" if rows else "List.of()"


def _inline(rows: list[str]) -> str:
    """A ``List.of`` on one line."""
    return "List.of(" + ", ".join(rows) + ")"


def _strings(values: list[str]) -> str:
    return f"List.of({', '.join(string_literal(value) for value in values)})"
