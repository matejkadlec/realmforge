"""content/quest_words/: the words the quest book colours and capitalizes by themselves (ADR 0090)."""

from __future__ import annotations

import json

import pytest

from realmforge_tools.project import RepoPaths
from realmforge_tools.quest_words import QuestWords
from realmforge_tools.schema.quest_words import WORD_COLORS
from realmforge_tools.validate import load_and_validate
from tests.conftest import write
from tests.test_quests import FIRST, LANG, LAST, SECOND, add_quests, book, problems_for, quests_of


@pytest.fixture(scope="module")
def words() -> QuestWords:
    content, _ = load_and_validate(RepoPaths())
    return QuestWords(content)


def coloured(words: QuestWords, text: str) -> list[tuple[str, str]]:
    return [(part.text, part.color) for part in words.parts(text) if part.color is not None]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Matěj's own examples (2026-12-31).
        (
            "My name is Maren Vell, of the Wayfarers' Lodge, in Skyhearth.",
            [("Maren Vell", "green"), ("Wayfarers' Lodge", "yellow"), ("Skyhearth", "dark_aqua")],
        ),
        ("The Lodge calls you a Wayfarer.", [("Lodge", "yellow"), ("Wayfarer", "green")]),
        ("Open the Spellbook ({key:spellbook}).", [("Spellbook ({key:spellbook})", "aqua")]),
        ("Put Stat Points into any Stat.", [("Stat Points", "gold"), ("Stat", "gold")]),
        # The longest word wins, across the kinds too.
        (
            "Skyhearth's Mirror shows Skyhearth's towers.",
            [("Skyhearth's Mirror", "light_purple"), ("Skyhearth's", "dark_aqua")],
        ),
        ("More Spell Power for your Spells.", [("Spell Power", "gold"), ("Spells", "aqua")]),
        # Names from data: a realm, a race, a class, a specialization with its class, a spell, a mob.
        (
            "A Human Frost Mage casts Frostbolt at a Hewn Sentinel in the Undervault.",
            [
                ("Human", "yellow"),
                ("Frost Mage", "yellow"),
                ("Frostbolt", "aqua"),
                ("Hewn Sentinel", "red"),
                ("Undervault", "dark_aqua"),
            ],
        ),
        # Whole words only, everyday words left alone, and nothing found inside a placeholder.
        ("A static misspelling in frost and strength.", []),
        ("Open it ({key:quests}) here.", []),
    ],
)
def test_words_get_the_colour_of_their_kind(
    words: QuestWords, text: str, expected: list[tuple[str, str]]
) -> None:
    assert coloured(words, text) == expected
    assert "".join(part.text for part in words.parts(text)) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Open your spellbook.", [("spellbook", "Spellbook")]),
        (
            "Spend stat points on the character sheet.",
            [("stat point", "Stat Point"), ("character sheet", "Character Sheet")],
        ),
        ("MAREN waits.", [("MAREN", "Maren")]),
        ("Gather your strength and charge.", []),  # one-word names of data are everyday words too
        ("The Spellbook holds every Spell.", []),
    ],
)
def test_wrong_capitals_are_found(words: QuestWords, text: str, expected: list[tuple[str, str]]) -> None:
    assert words.wrong_capitals(text) == expected


def test_a_quest_may_mean_a_word_as_an_everyday_one(words: QuestWords) -> None:
    assert words.wrong_capitals("Do not fly into a rage.") == [("rage", "Rage")]
    assert words.wrong_capitals("Do not fly into a rage.", ["Rage"]) == []
    assert [part.color for part in words.parts("Strength comes quickly.", ["Strength"])] == [None]


def test_every_colour_reads_well_and_belongs_to_one_kind() -> None:
    content, _ = load_and_validate(RepoPaths())
    kinds = [entry.model for entry in content.quest_words]
    assert len({kind.color for kind in kinds}) == len(kinds)
    # Black, dark blue, dark red, dark purple, dark gray and blue read badly; gray is a note's and the subtitle's.
    assert not set(WORD_COLORS.values()) & {"&0", "&1", "&4", "&5", "&7", "&8", "&9"}


def test_a_description_is_coloured_and_filled_in(repo: RepoPaths) -> None:
    quest = FIRST.replace(
        "  - {en_us: Look around.}\n",
        "  - {en_us: Ask Maren.}\n"
        "  - kind: hint\n    en_us: 'At level {level}, open the Spellbook ({key:spellbook}).'\n"
        "  - kind: note\n    en_us: 'Maren says: press {key:quests}.'\n"
        "  - kind: note\n    en_us: Maren waits.\n",
    ).replace("tasks:\n", "tasks:\n  - type: level\n    level: 4\n")
    add_quests(repo, quest, SECOND, LAST)
    files = book(repo)
    texts = files[f"{LANG}/chapters/chapter_1.json5"]
    lines = texts[f"quest.{quests_of(files)['First Steps']['id']}.quest_desc"]
    assert lines[2] == "Ask &aMaren&r."
    assert json.loads(lines[4]) == [
        "",
        "At level 4, open the ",
        {"text": "Spellbook (", "color": "aqua"},
        {"keybind": "key.realmforge.spellbook", "color": "aqua"},
        {"text": ")", "color": "aqua"},
        ".",
    ]
    # A note is gray and italic as a whole, its words too.
    assert json.loads(lines[6]) == [
        {"text": "", "color": "gray", "italic": True},
        "Maren says: press ",
        {"keybind": "key.ftbquests.keys.quests"},
        ".",
    ]
    assert lines[8] == "&7&oMaren waits."


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("Look around.", "Open your spellbook.", "description.1: write 'Spellbook', not 'spellbook'"),
        ("Where it all begins", "A letter from maren", "subtitle: write 'Maren', not 'maren'"),
        ("I am ready", "Cast a spell", "tasks.0.title: write 'Spell', not 'spell'"),
        ("Look around.", "'&aMaren&r waits.'", "description.1 types a colour code"),
        ("Look around.", "'Come at {level}.'", "the quest needs exactly one level task"),
        ("xp: 500", "xp: 500\nplain_words: [Teapot]", "'Teapot' is no word of content/quest_words/"),
    ],
)
def test_validation_refuses_wrong_words(repo: RepoPaths, old: str, new: str, expected: str) -> None:
    add_quests(repo, FIRST.replace(old, new), SECOND, LAST)
    problems = problems_for(repo)
    assert any(expected in p for p in problems), problems


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("order: 1\ncolor: aqua\nwords: [Teapot]", "order: 1 belongs to characters already"),
        ("order: 50\ncolor: green\nwords: [Teapot]", "color: green belongs to characters already"),
        ("order: 50\ncolor: aqua\nwords: [Skyhearth]", "words: skyhearth belongs to places already"),
        ("order: 50\ncolor: aqua\nwords: [teapot]", "must start with a capital letter"),
        ("order: 50\ncolor: dark_red\nwords: [Teapot]", "color: Input should be"),
    ],
)
def test_validation_keeps_the_kinds_apart(repo: RepoPaths, kind: str, expected: str) -> None:
    write(repo.content / "quest_words" / "zz_new.yaml", f"id: zz_new\nabout: Is it new?\n{kind}\n")
    problems = problems_for(repo)
    assert any(expected in p for p in problems), problems
