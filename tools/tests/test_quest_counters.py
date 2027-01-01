"""content/quests/: the tasks our mod counts in statistics of their own (RLM-716: kills inside a structure, blocks
broken, a place inside a structure reached) and the raid tasks (RLM-717), architecture 16."""

from __future__ import annotations

import json
from typing import Any

import pytest

from realmforge_tools.generate.quests import sample_counters
from realmforge_tools.id_universe import load_pack
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.schema.quest import code_string, object_id
from tests.test_quests import (
    BOOK,
    FIRST,
    LANG,
    LAST,
    SECOND,
    add_quests,
    book,
    generate,
    problems_for,
    quests_of,
)

COUNTERS = "mod/src/generated/resources/data/realmforge/realmforge/quest_counter"
STATS = "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedQuestStats.java"
QA_DATA = "qa-mod/src/generated/resources/data/realmforge_qa"
QA_LANG = REPO_ROOT / "qa-mod/src/main/resources/assets/realmforge_qa/lang/en_us.json"

RAIDERS = """\
id: raiders
chapter: chapter_1
realm: overworld
level: 5
title: {en_us: Raiders}
position: {x: 0, y: 3}
tasks:
  - type: structure_kill
    structure: [minecraft:pillager_outpost, minecraft:mansion]
    category: monster
    count: 20
    title: {en_us: Slay 20 monsters in their forts}
  - type: structure_kill
    structure: minecraft:pillager_outpost
    entity_tag: minecraft:raiders
    piece: watchtower
    count: 3
    key: tower-raiders
    title: {en_us: Slay 3 raiders in the watchtower}
  - type: structure_kill
    structure: "#minecraft:village"
    entity: minecraft:pillager
    title: {en_us: Slay a pillager in a village}
  - type: block_break
    block: minecraft:stone
    count: 64
    title: {en_us: Break 64 stone}
  - type: block_break
    block_tag: minecraft:logs
    structure: minecraft:pillager_outpost
    title: {en_us: Break a log of an outpost}
  - type: structure_reach
    structure: minecraft:pillager_outpost
    piece: watchtower
    title: {en_us: Enter a watchtower}
  - type: structure_reach
    structure: minecraft:pillager_outpost
    height: 15
    title: {en_us: Climb a watchtower}
  - type: raid_wave
    wave: 3
  - type: stat
    stat: realmforge:bad_omens_received
    value: 2
"""
OUTPOST = "minecraft_pillager_outpost"
# Each counted task's statistic, its counter without the statistic, and the value that completes it.
EXPECTED: dict[str, tuple[dict[str, Any], int]] = {
    "quest_raiders_structure_kill_structures_monster": (
        {
            "event": "kill",
            "category": "monster",
            "structures": ["minecraft:pillager_outpost", "minecraft:mansion"],
        },
        20,
    ),
    "quest_raiders_tower_raiders": (
        {
            "event": "kill",
            "entity": "#minecraft:raiders",
            "structures": ["minecraft:pillager_outpost"],
            "piece": "watchtower",
        },
        3,
    ),
    "quest_raiders_structure_kill_tag_minecraft_village_minecraft_pillager": (
        {"event": "kill", "entity": "minecraft:pillager", "structures": ["#minecraft:village"]},
        1,
    ),
    "quest_raiders_block_break_anywhere_minecraft_stone": (
        {"event": "block_break", "block": "minecraft:stone"},
        64,
    ),
    f"quest_raiders_block_break_{OUTPOST}_tag_minecraft_logs": (
        {"event": "block_break", "block": "#minecraft:logs", "structures": ["minecraft:pillager_outpost"]},
        1,
    ),
    f"quest_raiders_structure_reach_{OUTPOST}_watchtower": (
        {"event": "reach", "structures": ["minecraft:pillager_outpost"], "piece": "watchtower"},
        1,
    ),
    f"quest_raiders_structure_reach_{OUTPOST}_height": (
        {"event": "reach", "structures": ["minecraft:pillager_outpost"], "height": 15},
        1,
    ),
}


def test_a_counted_task_is_a_statistic_a_counter_and_a_stat_task(repo: RepoPaths) -> None:
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS)
    files = generate(repo)
    counters = {
        path.removeprefix(f"{COUNTERS}/").removesuffix(".json"): json.loads(data)
        for path, data in files.items()
        if path.startswith(COUNTERS)
    }
    assert counters == {
        stat: {"statistic": f"realmforge:{stat}", **entry} for stat, (entry, _) in EXPECTED.items()
    }
    for stat in EXPECTED:
        assert f'"{stat}"' in files[STATS].decode()

    tasks = quests_of(book(repo))["Raiders"]["tasks"]
    assert [(task["type"], task["stat"], task["value"]) for task in tasks[:7]] == [
        ("stat", f"realmforge:{stat}", value) for stat, (_, value) in EXPECTED.items()
    ]
    assert tasks[8]["stat"] == "realmforge:bad_omens_received"


def test_a_counters_statistic_is_named_by_its_tasks_title(repo: RepoPaths) -> None:
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS)
    files = generate(repo)
    lang = json.loads(files["mod/src/generated/resources/assets/realmforge/lang/en_us.json"])
    assert lang["stat.realmforge.quest_raiders_tower_raiders"] == "Slay 3 raiders in the watchtower"
    texts = book(repo)[f"{LANG}/chapters/chapter_1.json5"]
    title = f"task.{code_string(object_id('realmforge:quest/raiders/task/tower-raiders'))}.title"
    assert texts[title] == "Slay 3 raiders in the watchtower"


def test_a_raid_wave_task_is_an_advancement_of_our_trigger(repo: RepoPaths) -> None:
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS)
    files = generate(repo)
    path = "mod/src/generated/resources/data/realmforge/advancement/quest/raiders/raid_wave/3.json"
    assert json.loads(files[path])["criteria"]["done"] == {
        "trigger": "realmforge:raid_wave_defeated",
        "conditions": {"wave": {"min": 3}},
    }
    task = quests_of(book(repo))["Raiders"]["tasks"][7]
    assert (task["type"], task["advancement"]) == (
        "advancement",
        "realmforge:quest/raiders/raid_wave/3",
    )


def test_retuning_a_counted_task_keeps_its_statistic(repo: RepoPaths) -> None:
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS)
    before = {path for path in generate(repo) if path.startswith(COUNTERS)}
    add_quests(
        repo,
        RAIDERS.replace("height: 15", "height: 18")
        .replace("count: 20", "count: 30")
        .replace(", minecraft:mansion", ""),
    )
    assert {path for path in generate(repo) if path.startswith(COUNTERS)} == before


def test_the_core_mod_holds_no_sample_counter(repo: RepoPaths) -> None:
    """The samples are the QA mod's own statistics and counters, named in its hand-written lang file."""
    files = generate(repo)
    assert not any(path.startswith((COUNTERS, BOOK)) for path in files)
    assert "NAMES = List.of();" in files[STATS].decode()
    lang = json.loads(QA_LANG.read_text(encoding="utf-8"))
    samples = sample_counters()
    assert {key for key in lang if key.startswith("stat.")} == {
        f"stat.realmforge_qa.{stat}" for stat in samples
    }
    for stat, task in samples.items():
        entry = json.loads(files[f"{QA_DATA}/realmforge/quest_counter/{stat}.json"])
        assert entry["statistic"] == f"realmforge_qa:{stat}"
        assert task.title is not None and lang[f"stat.realmforge_qa.{stat}"] == task.title.en_us


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("    category: monster\n", "", "exactly one of entity, entity_tag and category"),
        (
            "    category: monster\n",
            "    category: monster\n    entity: minecraft:husk\n",
            "exactly one of entity",
        ),
        ("category: monster", "category: creature", "Input should be 'monster'"),
        ("    title: {en_us: Break 64 stone}\n", "", "a block_break task needs a title"),
        ("    title: {en_us: Climb a watchtower}\n", "", "a structure_reach task needs a title"),
        ("    block: minecraft:stone\n", "", "either a block or a block_tag"),
        ("    height: 15\n", "", "either a piece or a height"),
        ("    height: 15\n", "    height: 15\n    piece: watchtower\n", "either a piece or a height"),
        ("height: 15", "height: 0", "greater than or equal to 1"),
        ("wave: 3", "wave: 0", "greater than or equal to 1"),
        ("wave: 3", "wave: 9", "less than or equal to 8"),
        ("minecraft:mansion]", "minecraft:mansions]", "tasks.0.structure.1: unknown id 'minecraft:mansions'"),
        ("#minecraft:village", "#minecraft:villages", "tasks.2.structure: unknown tag '#minecraft:villages'"),
        ("minecraft:raiders", "minecraft:raider", "tasks.1.entity_tag: unknown tag '#minecraft:raider'"),
        ("entity: minecraft:pillager", "entity: minecraft:pilager", "tasks.2.entity: unknown id"),
        ("minecraft:stone", "minecraft:stoned", "tasks.3.block: unknown id 'minecraft:stoned'"),
        ("minecraft:logs", "minecraft:log", "tasks.4.block_tag: unknown tag '#minecraft:log'"),
        (
            "    piece: watchtower\n    count",
            "    piece: watchtowr\n    count",
            "tasks.1.piece: no structure template's id contains 'watchtowr'",
        ),
        ("realmforge:bad_omens_received", "realmforge:bad_omens", "tasks.8.stat: unknown id"),
    ],
)
def test_validation_refuses_a_broken_task(repo: RepoPaths, old: str, new: str, expected: str) -> None:
    assert old in RAIDERS
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS.replace(old, new, 1))
    problems = problems_for(repo)
    assert any(expected in problem for problem in problems), problems


def test_two_tasks_never_share_a_statistic(repo: RepoPaths) -> None:
    """Different keys, and quests with different ids, can come to one name."""
    add_quests(repo, FIRST, SECOND, LAST, RAIDERS.replace("    count: 64\n", "    key: tower_raiders\n"))
    assert any(
        "tasks.3: shares the statistic realmforge:quest_raiders_tower_raiders" in p
        for p in problems_for(repo)
    )
    other = RAIDERS.replace("id: raiders", "id: raiders_tower").replace("y: 3", "y: 4")
    add_quests(repo, RAIDERS, other.replace("key: tower-raiders", "key: raiders"))
    assert any("shares the statistic realmforge:quest_raiders_tower_raiders" in p for p in problems_for(repo))


def test_a_piece_is_a_template_of_the_mod_that_brings_the_structure(repo: RepoPaths) -> None:
    """Another mod's templates may lie in other namespaces; a tag that is not ours leaves the piece unchecked."""
    pack = load_pack(RepoPaths(REPO_ROOT))
    assert any(
        "illager_hideout_heart" in id_ for id_ in pack.templates_near("nova_structures:illager_hideout")
    )
    mine = RAIDERS.replace("structure: minecraft:pillager_outpost\n    piece", "structure: PLACE\n    piece")
    assert "PLACE" in mine
    hideout = mine.replace("PLACE", "nova_structures:illager_hideout")
    add_quests(repo, FIRST, SECOND, LAST, hideout)
    assert any("contains 'watchtower'" in problem for problem in problems_for(repo))
    add_quests(
        repo,
        hideout.replace(
            "illager_hideout\n    piece: watchtower", "illager_hideout\n    piece: hideout_heart"
        ),
    )
    generate(repo)
    add_quests(
        repo,
        mine.replace("PLACE", '"#minecraft:village"').replace(
            "piece: watchtower\n    title", "piece: nowhere\n    title"
        ),
    )
    generate(repo)
