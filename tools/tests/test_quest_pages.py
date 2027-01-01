"""Quest pages, repeatable quests, structure tasks and kills by entity tag (RLM-712; architecture 16).

FTB Quests 26.1.2.9 has all four itself; the JSON keys these tests expect are the ones its classes read (checked in its
jar: ``Chapter#readData``, ``BaseQuestFile#readChapterGroupsFile``, ``Quest#readData``, ``StructureTask#readData``,
``KillTask#readData``). A GameTest loads the same with FTB Quests, from the sample book of ``generate/quests.py``.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.generate.world_structures import structure_tag
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.quest import code_string, object_id
from realmforge_tools.validate import load_and_validate
from tests.conftest import without_signet_recipe, write
from tests.test_quests import (
    BOOK,
    FIRST,
    LANG,
    LAST,
    SECOND,
    add_book,
    add_quests,
    book,
    generate,
    json5,
    problems_for,
)

TAGS = "mod/src/generated/resources/data/realmforge/tags/worldgen/structure"
QA_DATA = "qa-mod/src/generated/resources/data"

# What a final boss quest names beside its level (ADR 0090).
BOSS_GEAR = "equipment: [minecraft:iron_sword]"

TRIALS = """\
id: trials
title: {en_us: Dungeons of the Overworld}
subtitle: {en_us: Not part of the main storyline.}
icon: minecraft:iron_sword
order: 2
group:
  id: realmforge_trials
  title: {en_us: Realmforge Trials}
"""

BASICS = """\
id: basics
title: {en_us: Basics}
icon: minecraft:book
order: 3
"""

HUNT = """\
id: undead_hunt
chapter: chapter_1
page: trials
realm: overworld
level: 5
title: {en_us: Undead Hunt}
position: {x: 0, y: 0}
optional: true
tasks:
  - type: kill
    entity_tag: minecraft:undead
    count: 10
    title: {en_us: Slay 10 undead}
"""

VISIT = """\
id: old_mine
chapter: chapter_1
page: basics
realm: overworld
level: 5
place:
  structure: minecraft:mineshaft
  name: {en_us: a mineshaft}
title: {en_us: The Old Mine}
position: {x: 0, y: 0}
tasks:
  - type: structure
    structure: minecraft:mineshaft
"""

TRADE = """\
id: rotten_trade
chapter: chapter_1
page: basics
realm: overworld
level: 5
title: {en_us: Rotten Trade}
position: {x: 2, y: 0}
repeatable: true
xp: 0
tasks:
  - type: item
    item: minecraft:rotten_flesh
    count: 64
    consume: true
rewards:
  - type: item
    item: realmforge:copper_coin
    count: 10
"""


def code(key: str) -> str:
    return code_string(object_id(key))


def add_pages(repo: RepoPaths, *pages: str) -> None:
    for page in pages:
        page_id = page.splitlines()[0].removeprefix("id: ")
        write(repo.content / "quest_pages" / f"{page_id}.yaml", page)


def add_everything(repo: RepoPaths) -> None:
    add_book(repo)
    add_pages(repo, TRIALS, BASICS)
    add_quests(repo, HUNT, VISIT, TRADE)


def refuses(repo: RepoPaths, expected: str) -> None:
    problems = problems_for(repo)
    assert any(expected in problem for problem in problems), problems


# ---- Quest pages ----


def test_a_page_is_written_as_a_chapter_of_ftb_quests(repo: RepoPaths) -> None:
    add_everything(repo)
    files = book(repo)
    group = code("realmforge:quest_page_group/realmforge_trials")
    trials = code("realmforge:quest_page/trials")
    basics = code("realmforge:quest_page/basics")
    assert files[f"{BOOK}/chapter_groups.json5"] == {"chapter_groups": [{"id": group}]}

    page = files[f"{BOOK}/chapters/trials.json5"]
    assert (page["id"], page["group"], page["order_index"], page["filename"]) == (trials, group, 0, "trials")
    assert page["icon"] == {"id": "minecraft:iron_sword", "count": 1}
    assert [quest["id"] for quest in page["quests"]] == [code("realmforge:quest/undead_hunt")]
    # The page without a group follows the story chapter in FTB Quests' default group.
    page = files[f"{BOOK}/chapters/basics.json5"]
    assert (page["id"], page["group"], page["order_index"]) == (basics, "", 1)
    story = files[f"{BOOK}/chapters/chapter_1.json5"]
    assert (story["group"], story["order_index"], len(story["quests"])) == ("", 0, 3)
    assert "icon" not in story

    assert files[f"{LANG}/chapter_group.json5"] == {f"chapter_group.{group}.title": "Realmforge Trials"}
    titles = files[f"{LANG}/chapter.json5"]
    assert titles[f"chapter.{trials}.title"] == "Dungeons of the Overworld"
    assert titles[f"chapter.{trials}.chapter_subtitle"] == ["Not part of the main storyline."]
    assert titles[f"chapter.{basics}.title"] == "Basics"
    assert f"chapter.{basics}.chapter_subtitle" not in titles
    hunt = code("realmforge:quest/undead_hunt")
    assert files[f"{LANG}/chapters/trials.json5"][f"quest.{hunt}.title"] == "Undead Hunt"


def test_groups_and_their_pages_follow_the_order(repo: RepoPaths) -> None:
    """A group stands where its first page does, and its pages follow their order, whatever their ids say."""
    add_book(repo)
    group = "group: {{id: {0}, title: {{en_us: {0}}}}}\n"
    placed = {"a": (9, "late"), "b": (4, "early"), "c": (8, "late"), "d": (7, "early")}
    for page, (order, group_id) in placed.items():
        page_id = f"page_{page}"
        add_pages(
            repo,
            BASICS.replace("id: basics", f"id: {page_id}").replace("order: 3", f"order: {order}")
            + group.format(group_id),
        )
        add_quests(
            repo,
            HUNT.replace("page: trials", f"page: {page_id}").replace("id: undead_hunt", f"id: hunt_{page}"),
        )
    files = book(repo)
    assert files[f"{BOOK}/chapter_groups.json5"]["chapter_groups"] == [
        {"id": code("realmforge:quest_page_group/early")},
        {"id": code("realmforge:quest_page_group/late")},
    ]
    assert {page: files[f"{BOOK}/chapters/page_{page}.json5"]["order_index"] for page in placed} == {
        "b": 0,
        "d": 1,
        "c": 0,
        "a": 1,
    }


def test_a_page_without_quests_is_not_written(repo: RepoPaths) -> None:
    add_book(repo)
    add_pages(repo, TRIALS)
    files = book(repo)
    assert f"{BOOK}/chapters/trials.json5" not in files
    assert files[f"{BOOK}/chapter_groups.json5"] == {"chapter_groups": []}
    assert f"{LANG}/chapter_group.json5" not in files


def test_a_quest_on_a_page_still_belongs_to_its_chapter(repo: RepoPaths) -> None:
    """The chapter's last quest may stand on a page, and a final boss quest waits for the mandatory ones there."""
    add_pages(repo, TRIALS)
    add_quests(
        repo,
        FIRST,
        SECOND,
        LAST.replace(
            "completes_chapter: true", "completes_chapter: true\nrequires_mandatory: true\n" + BOSS_GEAR
        ),
        HUNT.replace("optional: true\n", ""),
    )
    last = next(
        quest
        for quest in book(repo)[f"{BOOK}/chapters/chapter_1.json5"]["quests"]
        if quest["id"] == code("realmforge:quest/into_the_undervault")
    )
    assert code("realmforge:quest/undead_hunt") in last["dependencies"]

    add_quests(
        repo, LAST.replace("chapter: chapter_1", "chapter: chapter_1\npage: trials").replace("x: 4", "x: 8")
    )
    files = book(repo)
    assert len(files[f"{BOOK}/chapters/chapter_1.json5"]["quests"]) == 2
    assert len(files[f"{BOOK}/chapters/trials.json5"]["quests"]) == 2


def test_quests_on_different_pages_may_share_a_place(repo: RepoPaths) -> None:
    add_everything(repo)  # first_steps, undead_hunt and old_mine all stand at 0, 0
    load_and_validate(repo)
    add_quests(repo, TRADE.replace("x: 2", "x: 0"))
    refuses(repo, "place on the page 'basics': quests of a page stand apart")


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        (TRIALS.replace("iron_sword", "iron_swort"), "trials.yaml: icon: unknown id 'minecraft:iron_swort'"),
        (TRIALS.replace("order: 2", "order: 3"), "has the order 3 already"),
        (TRIALS.replace("order: 2", "order: 0"), "greater than or equal to 1"),
        (TRIALS.replace("icon: minecraft:iron_sword\n", ""), "Field required"),
        (TRIALS.replace("id: trials", "id: chapter_1"), "'chapter_1' is a story chapter's id"),
        (
            BASICS.replace("id: basics", "id: more_trials").replace("order: 3", "order: 4")
            + "group: {id: realmforge_trials, title: {en_us: Trials}}\n",
            "the pages of a group write the same title",
        ),
    ],
)
def test_validation_refuses_a_broken_page(repo: RepoPaths, page: str, expected: str) -> None:
    add_everything(repo)
    add_pages(repo, page)
    refuses(repo, expected)


def test_a_quests_page_exists(repo: RepoPaths) -> None:
    add_everything(repo)
    add_quests(repo, HUNT.replace("page: trials", "page: trialz"))
    refuses(repo, "undead_hunt.yaml: page: unknown quest page 'trialz'")


def test_a_page_and_a_group_may_have_one_id(repo: RepoPaths) -> None:
    """Their keys differ, so their quest book ids do too."""
    add_everything(repo)
    add_pages(repo, TRIALS.replace("id: realmforge_trials", "id: trials"))
    files = book(repo)
    assert files[f"{BOOK}/chapters/trials.json5"]["group"] != files[f"{BOOK}/chapters/trials.json5"]["id"]


# ---- A guide before a chapter (RLM-768) ----

GUIDE = """\
id: guide
title: {en_us: Guide}
icon: minecraft:book
order: 9
before_chapter: chapter_1
"""

LEVELS = """\
id: guide_levels
chapter: chapter_1
page: guide
realm: overworld
title: {en_us: Levels}
description:
  - {en_us: "XP stops at level {level_cap}."}
position: {x: 0, y: 0}
tasks:
  - type: checkmark
rewards:
  - type: gem
    gem: apotheosis:core/splendor
    purity: chipped
"""

MOBS = """\
id: guide_mobs
chapter: chapter_1
page: guide
realm: overworld
title: {en_us: Mobs}
position: {x: 2, y: 0}
tasks:
  - type: checkmark
"""


def add_guide(repo: RepoPaths) -> None:
    add_everything(repo)
    add_pages(repo, GUIDE)
    add_quests(repo, LEVELS, MOBS)


def dependencies(files: dict[str, Any], page: str, quest_id: str) -> list[str]:
    return quest_on(files, page, quest_id).get("dependencies", [])


def test_a_guide_stands_before_its_chapter_and_locks_it(repo: RepoPaths) -> None:
    add_guide(repo)
    files = book(repo)
    index = {page: files[f"{BOOK}/chapters/{page}.json5"]["order_index"] for page in ("guide", "chapter_1")}
    assert index == {"guide": 0, "chapter_1": 1}
    assert files[f"{BOOK}/chapters/basics.json5"]["order_index"] == 2
    lock = [code("realmforge:quest/guide_levels"), code("realmforge:quest/guide_mobs")]
    assert dependencies(files, "chapter_1", "first_steps") == lock
    # Only the chapter's first quests get the lock: not its later ones, nor the quests on other pages.
    assert dependencies(files, "chapter_1", "stone_hunter") == [code("realmforge:quest/first_steps")]
    for page, quest_id in (("basics", "old_mine"), ("trials", "undead_hunt"), ("guide", "guide_mobs")):
        assert dependencies(files, page, quest_id) == []


def test_a_quest_added_to_the_guide_joins_the_lock(repo: RepoPaths) -> None:
    add_guide(repo)
    add_quests(repo, MOBS.replace("guide_mobs", "guide_coins").replace("x: 2", "x: 4"))
    assert code("realmforge:quest/guide_coins") in dependencies(book(repo), "chapter_1", "first_steps")


def test_a_guide_without_quests_locks_nothing(repo: RepoPaths) -> None:
    add_everything(repo)
    add_pages(repo, GUIDE)
    files = book(repo)
    assert f"{BOOK}/chapters/guide.json5" not in files
    assert files[f"{BOOK}/chapters/chapter_1.json5"]["order_index"] == 0
    assert dependencies(files, "chapter_1", "first_steps") == []


def test_the_final_boss_quest_does_not_wait_for_the_guide(repo: RepoPaths) -> None:
    """Else a quest added to the guide later would hold a player who is long past the chapter's start."""
    add_guide(repo)
    add_quests(
        repo,
        LAST.replace(
            "completes_chapter: true", "completes_chapter: true\nrequires_mandatory: true\n" + BOSS_GEAR
        ),
    )
    waits = dependencies(book(repo), "chapter_1", "into_the_undervault")
    assert code("realmforge:quest/old_mine") in waits
    assert code("realmforge:quest/guide_levels") not in waits


def test_a_guide_quest_names_the_level_cap_and_gives_a_gem(repo: RepoPaths) -> None:
    add_guide(repo)
    files = book(repo)
    key = code("realmforge:quest/guide_levels")
    assert files[f"{LANG}/chapters/guide.json5"][f"quest.{key}.quest_desc"] == ["XP stops at level 10."]
    (reward,) = quest_on(files, "guide", "guide_levels")["rewards"]
    components = {"apotheosis:gem": "apotheosis:core/splendor", "apotheosis:purity": "chipped"}
    assert reward == {
        "id": code("realmforge:quest/guide_levels/reward/gem:apotheosis:core/splendor"),
        "type": "item",
        "item": {"id": "apotheosis:gem", "count": 1, "components": components},
        "count": 1,
    }


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        (GUIDE.replace("chapter: chapter_1", "chapter: chapter_9"), "unknown chapter 'chapter_9'"),
        (GUIDE + "group: {id: reads, title: {en_us: Reads}}\n", "a page before a chapter stands in no group"),
    ],
)
def test_validation_refuses_a_broken_guide(repo: RepoPaths, page: str, expected: str) -> None:
    add_guide(repo)
    add_pages(repo, page)
    refuses(repo, expected)


@pytest.mark.parametrize(
    ("quest", "expected"),
    [
        (MOBS + "optional: true\n", "guide_mobs.yaml: optional: 'guide' is a guide"),
        (
            TRADE.replace("page: basics", "page: guide"),
            "rotten_trade.yaml: repeatable: 'guide' is a guide",
        ),
        (MOBS + "completes_chapter: true\n", "guide_mobs.yaml: completes_chapter: 'guide' is a guide"),
        (MOBS.replace("chapter: chapter_1", "chapter: chapter_2"), "is the guide before 'chapter_1'"),
        (MOBS + "dependencies: [first_steps]\n", "the dependencies form a cycle"),
        (LEVELS.replace("core/splendor", "core/splendour"), "unknown gem 'apotheosis:core/splendour'"),
        (
            LEVELS.replace("core/splendor", "overworld/royalty"),
            "apotheosis:overworld/royalty exists from flawed up, not as chipped",
        ),
    ],
)
def test_validation_refuses_a_broken_guide_quest(repo: RepoPaths, quest: str, expected: str) -> None:
    add_guide(repo)
    add_quests(repo, quest)
    refuses(repo, expected)


def test_a_gem_that_is_switched_off_is_no_reward(repo: RepoPaths) -> None:
    add_guide(repo)
    write(
        repo.content / "apotheosis_gems" / "splendor.yaml",
        "id: splendor\ngem: apotheosis:core/splendor\ndisabled: true\n",
    )
    refuses(repo, "apotheosis:core/splendor is switched off")


# ---- Repeatable quests ----


def quest_on(files: dict[str, Any], page: str, quest_id: str) -> dict[str, Any]:
    return next(
        quest
        for quest in files[f"{BOOK}/chapters/{page}.json5"]["quests"]
        if quest["id"] == code(f"realmforge:quest/{quest_id}")
    )


def test_a_repeatable_quest_can_repeat(repo: RepoPaths) -> None:
    add_everything(repo)
    files = book(repo)
    trade = quest_on(files, "basics", "rotten_trade")
    assert trade["can_repeat"] is True
    assert trade["tasks"][0]["consume_items"] is True
    assert [reward["type"] for reward in trade["rewards"]] == ["item"]
    assert "can_repeat" not in quest_on(files, "basics", "old_mine")


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda q: q + "completes_chapter: true\n", "neither completes its chapter"),
        (lambda q: q + "requires_mandatory: true\n", "neither completes its chapter"),
        (
            lambda q: q[: q.index("xp: 0")] + "optional: true\nbuy: {item: minecraft:bread, price: 5}\n",
            "neither completes its chapter",
        ),
        (lambda q: q.replace("    consume: true\n", ""), "tasks.0 (item) cannot repeat"),
        *(
            (lambda q, task=task: q.replace("rewards:", f"  - {task}\nrewards:"), "tasks.1 (" + kind)
            for kind, task in {
                "advancement": "{type: advancement, advancement: minecraft:story/mine_stone}",
                "stat": "{type: stat, stat: minecraft:mob_kills, value: 5}",
                "level": "{type: level, level: 5}",
                "dungeon": "{type: dungeon}",
                "spell": "{type: spell}",
                "kill": "{type: kill, entity: minecraft:zombie}",
                "checkmark": "{type: checkmark}",
            }.items()
        ),
        (lambda q: q.replace("xp: 0\n", ""), "say how much with xp"),
        (lambda q: q[: q.index("rewards:")], "a repeatable quest needs a reward"),
    ],
)
def test_validation_refuses_a_broken_repeatable_quest(repo: RepoPaths, change: Any, expected: str) -> None:
    add_everything(repo)
    add_quests(repo, change(TRADE))
    refuses(repo, expected)


def test_no_quest_waits_for_a_repeatable_one(repo: RepoPaths) -> None:
    """FTB Quests takes a repeatable quest's completion back when it starts over, which would lock the next quest."""
    add_everything(repo)
    add_quests(
        repo,
        LAST.replace(
            "completes_chapter: true", "completes_chapter: true\nrequires_mandatory: true\n" + BOSS_GEAR
        ),
    )
    last = quest_on(book(repo), "chapter_1", "into_the_undervault")
    assert code("realmforge:quest/old_mine") in last["dependencies"]
    assert code("realmforge:quest/rotten_trade") not in last["dependencies"]

    add_quests(repo, VISIT.replace("tasks:", "dependencies: [rotten_trade]\ntasks:"))
    refuses(repo, "old_mine.yaml: dependencies.0: 'rotten_trade' is repeatable")


def test_a_repeatable_quest_is_a_signets_renewable_source(repo: RepoPaths) -> None:
    signet = "  - type: item\n    item: realmforge:undervault_signet\n"
    without_signet_recipe(repo)
    add_everything(repo)
    add_quests(repo, TRADE + signet)
    load_and_validate(repo)
    add_quests(repo, TRADE, LAST + signet)
    refuses(repo, "a lost signet needs a renewable source")


# ---- Structure tasks ----


def test_a_structure_task_names_a_structure_or_a_tag(repo: RepoPaths) -> None:
    add_everything(repo)
    files = book(repo)
    (task,) = quest_on(files, "basics", "old_mine")["tasks"]
    key = "realmforge:quest/old_mine/task/structure:minecraft:mineshaft"
    assert task == {"id": code(key), "type": "structure", "structure": "minecraft:mineshaft"}
    title = json.loads(files[f"{LANG}/chapters/basics.json5"][f"task.{code(key)}.title"])
    assert title == {"translate": "quest.realmforge.task_structure", "with": [{"text": "a mineshaft"}]}

    # A title of its own replaces the place's name, and then the quest needs no place.
    add_quests(
        repo,
        VISIT.replace("place:\n  structure: minecraft:mineshaft\n  name: {en_us: a mineshaft}\n", "").replace(
            "structure: minecraft:mineshaft", 'structure: "#minecraft:village"'
        )
        + "    title: {en_us: Visit a village}\n",
    )
    files = book(repo)
    (task,) = quest_on(files, "basics", "old_mine")["tasks"]
    assert task["structure"] == "#minecraft:village"
    assert files[f"{LANG}/chapters/basics.json5"][f"task.{task['id']}.title"] == "Visit a village"


LISTED = VISIT.replace(
    "    structure: minecraft:mineshaft\n",
    "    structure: [minecraft:mineshaft_mesa, minecraft:mineshaft]\n",
)


def test_a_list_of_structures_becomes_a_tag(repo: RepoPaths) -> None:
    add_everything(repo)
    add_quests(repo, LISTED)
    files = generate(repo)
    assert json.loads(files[f"{TAGS}/quest/old_mine.json"]) == {
        "values": ["minecraft:mineshaft", "minecraft:mineshaft_mesa"]
    }
    (task,) = quest_on(book(repo), "basics", "old_mine")["tasks"]
    assert task["structure"] == "#realmforge:quest/old_mine"
    # The list may grow without a new id, which would cost the players' progress.
    assert task["id"] == code("realmforge:quest/old_mine/task/structures")


NAMED = VISIT.replace(
    "  structure: minecraft:mineshaft\n  name: {en_us: a mineshaft}\n",
    "  structure: '#realmforge:ancient_city'\n",
).replace("    structure: minecraft:mineshaft\n", "    structure: '#realmforge:ancient_city'\n")


def test_a_place_of_content_structures_brings_its_name(repo: RepoPaths) -> None:
    """RLM-858: the task names our tag, and its title calls the place what its entry does."""
    add_everything(repo)
    add_quests(repo, NAMED)
    files = book(repo)
    (task,) = quest_on(files, "basics", "old_mine")["tasks"]
    assert task["structure"] == "#realmforge:ancient_city"
    title = json.loads(files[f"{LANG}/chapters/basics.json5"][f"task.{task['id']}.title"])
    assert title == {"translate": "quest.realmforge.task_structure", "with": [{"text": "an Ancient City"}]}


def test_a_list_may_hold_places_of_content_structures(repo: RepoPaths) -> None:
    add_everything(repo)
    add_quests(repo, LISTED.replace("minecraft:mineshaft_mesa", "'#realmforge:ancient_city'"))
    assert json.loads(generate(repo)[f"{TAGS}/quest/old_mine.json"]) == {
        "values": ["#realmforge:ancient_city", "minecraft:mineshaft"]
    }


@pytest.mark.parametrize(
    ("place", "expected"),
    [
        (
            "{structure: '#realmforge:ancient_city', name: {en_us: a city}}",
            "#realmforge:ancient_city has its name in content/structures/",
        ),
        (
            "{structure: '#realmforge:no_such_place'}",
            "place.structure: unknown tag '#realmforge:no_such_place'",
        ),
        ("{structure: minecraft:igloo}", "minecraft:igloo has no name in the game: give the place its name"),
    ],
)
def test_validation_refuses_a_broken_place(repo: RepoPaths, place: str, expected: str) -> None:
    add_everything(repo)
    old = "place:\n  structure: minecraft:mineshaft\n  name: {en_us: a mineshaft}\n"
    add_quests(repo, VISIT.replace(old, f"place: {place}\n"))
    refuses(repo, expected)


def test_another_mods_structure_is_optional_in_the_tag() -> None:
    """The core mod also runs without the pack, where the structure does not exist."""
    assert structure_tag(["towns:tower", "realmforge:hall", "minecraft:mineshaft"]) == {
        "values": ["minecraft:mineshaft", "realmforge:hall", {"id": "towns:tower", "required": False}]
    }


@pytest.mark.parametrize(
    ("quest", "expected"),
    [
        (
            VISIT.replace("    structure: minecraft:mineshaft\n", "    structure: minecraft:mineshift\n"),
            "tasks.0.structure: unknown id 'minecraft:mineshift'",
        ),
        (
            VISIT.replace("    structure: minecraft:mineshaft\n", '    structure: "#minecraft:vilage"\n'),
            "tasks.0.structure: unknown tag '#minecraft:vilage'",
        ),
        (
            LISTED.replace("mineshaft_mesa", "mineshaft_mess"),
            "tasks.0.structure.0: unknown id 'minecraft:mineshaft_mess'",
        ),
        (LISTED.replace("mineshaft_mesa", "mineshaft"), "duplicate entries"),
        (LISTED.replace("[minecraft:mineshaft_mesa, minecraft:mineshaft]", "[]"), "at least 1 item"),
        (
            LISTED.replace("[minecraft:mineshaft_mesa,", '["#realmforge:no_such_place",'),
            "tasks.0.structure.0: unknown tag '#realmforge:no_such_place'",
        ),
        (
            VISIT.replace("place:\n  structure: minecraft:mineshaft\n  name: {en_us: a mineshaft}\n", ""),
            "a structure task is titled from the name of the quest's place",
        ),
        (
            LISTED + "  - {type: structure, key: other, structure: [minecraft:igloo]}\n",
            "would share the tag realmforge:quest/old_mine",
        ),
        (VISIT.replace("level: 5\n", ""), "its structure task sends the player somewhere"),
    ],
)
def test_validation_refuses_a_broken_structure_task(repo: RepoPaths, quest: str, expected: str) -> None:
    add_everything(repo)
    add_quests(repo, quest)
    refuses(repo, expected)


# ---- Kills by entity tag ----


def test_a_kill_task_may_name_an_entity_tag(repo: RepoPaths) -> None:
    add_everything(repo)
    files = book(repo)
    (task,) = quest_on(files, "trials", "undead_hunt")["tasks"]
    # KillTask#readData reads entityTypeTag; with any other key it would silently count zombies.
    assert task == {
        "id": code("realmforge:quest/undead_hunt/task/kill:#minecraft:undead"),
        "type": "kill",
        "entityTypeTag": "#minecraft:undead",
        "value": 10,
    }
    assert files[f"{LANG}/chapters/trials.json5"][f"task.{task['id']}.title"] == "Slay 10 undead"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda q: q.replace("minecraft:undead", "minecraft:undeed"), "unknown tag '#minecraft:undeed'"),
        (lambda q: q.replace("    entity_tag: minecraft:undead\n", ""), "either an entity or an entity_tag"),
        (lambda q: q + "    entity: minecraft:zombie\n", "either an entity or an entity_tag"),
        (lambda q: q.replace("    title: {en_us: Slay 10 undead}\n", ""), "needs a title"),
    ],
)
def test_validation_refuses_a_broken_tag_kill(repo: RepoPaths, change: Any, expected: str) -> None:
    add_everything(repo)
    add_quests(repo, change(HUNT))
    refuses(repo, expected)


# ---- The QA mod's sample book ----


def test_the_sample_book_shows_them_all_without_a_quest_of_ours(repo: RepoPaths) -> None:
    files = generate(repo)
    assert not any(path.startswith((BOOK, f"{TAGS}/quest/")) for path in files)
    root = f"{QA_DATA}/realmforge_qa/sample_quest_book"
    sample = {
        path.removeprefix(f"{root}/"): json5(data) for path, data in files.items() if path.startswith(root)
    }
    (group,) = sample["chapter_groups.json5"]["chapter_groups"]
    trials = sample["chapters/sample_trials.json5"]
    assert trials["group"] == group["id"]
    assert [quest.get("can_repeat", False) for quest in trials["quests"]] == [True, False]
    assert trials["quests"][1]["tasks"][0]["entityTypeTag"] == "#minecraft:undead"
    # The shop (RLM-886): a purchase without a limit, four of a rising price, a free and a paid one, and a sale.
    shop = sample["chapters/sample_shop.json5"]
    assert sorted((quest["x"], quest.get("can_repeat", False)) for quest in shop["quests"]) == [
        (0, True),
        (2, False),
        (3, False),
        (4, False),
        (5, True),
        (7, False),
        (8, True),
        (10, True),
    ]
    structures = [
        task["structure"]
        for page in ("chapter_1", "sample_basics")
        for quest in sample[f"chapters/{page}.json5"]["quests"]
        for task in quest["tasks"]
    ]
    assert structures == ["#realmforge:quest/sample_mine", "#minecraft:village", "minecraft:ancient_city"]
    assert json.loads(files[f"{QA_DATA}/realmforge/tags/worldgen/structure/quest/sample_mine.json"]) == {
        "values": ["minecraft:mineshaft", "minecraft:mineshaft_mesa"]
    }
