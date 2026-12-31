"""Finds the words of ``content/quest_words/`` in a quest's text (ADR 0090): which colour each has and whether its
capitals are right.

The rules, the same for every quest:

1. The longest word wins: "Skyhearth's Mirror" is an item, not the place Skyhearth, and "Spell Power" a stat, not a
   spell. Between two kinds that know the same name, a listed word beats a name from data, then the lower ``order``.
2. A word counts as a whole word, with its plural and its possessive: "Stats", "Maren's", "the Wayfarers'".
3. A key right after a word belongs to it: "Spellbook ({key:spellbook})" is one colour with its brackets.
4. A listed word, and a name of several words from data, is refused in other capitals ("spellbook", "stat Point"). A
   one-word name from data ("Charge", "Strength") counts only in its own capitals, as most are everyday words too.
5. A quest's ``plain_words`` are left alone in that quest.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from functools import lru_cache

from realmforge_tools.content import Content
from realmforge_tools.schema.quest_words import QuestWordsDef

_KEY_AFTER = r"(?: \(\{key:[a-z][a-z0-9_.]*\}\))?"
_ENDING = r"(?:es|s)?(?:['\u2019]s?)?"


@dataclass(frozen=True)
class _Word:
    text: str
    color: str
    strict: bool
    """Refused in other capitals; else those are no word of ours."""


@dataclass(frozen=True)
class Part:
    """A piece of a text; ``color`` is None for ordinary words."""

    text: str
    color: str | None


class QuestWords:
    """The words of every kind, ready to be looked for."""

    def __init__(self, content: Content) -> None:
        kinds = sorted((entry.model for entry in content.quest_words), key=lambda kind: kind.order)
        words: dict[str, _Word] = {}
        for kind in kinds:
            for text in kind.words:
                words.setdefault(text.lower(), _Word(text, kind.color, strict=True))
        for kind in kinds:
            for text in names(kind, content):
                words.setdefault(text.lower(), _Word(text, kind.color, strict=" " in text))
        self._words = words
        self._pattern = lru_cache(maxsize=None)(self._compile)

    def knows(self, word: str) -> bool:
        return word.lower() in self._words

    def parts(self, text: str, plain: Collection[str] = ()) -> list[Part]:
        """``text`` cut into its coloured words and what lies between them."""
        parts: list[Part] = []
        end = 0
        for match, word in self._matches(text, plain):
            if match.start() > end:
                parts.append(Part(text[end : match.start()], None))
            parts.append(Part(match.group(), word.color))
            end = match.end()
        if end < len(text) or not parts:
            parts.append(Part(text[end:], None))
        return parts

    def wrong_capitals(self, text: str, plain: Collection[str] = ()) -> list[tuple[str, str]]:
        """The words written in other capitals than their own: as written and as they should be."""
        return [
            (match["word"], word.text)
            for match, word in self._matches(text, plain)
            if match["word"] != word.text
        ]

    def _matches(self, text: str, plain: Collection[str]) -> Iterator[tuple[re.Match[str], _Word]]:
        pattern = self._pattern(frozenset(word.lower() for word in plain))
        if pattern is None:
            return
        for match in pattern.finditer(text):
            if match["word"] is not None:
                yield match, self._words[match["word"].lower()]

    def _compile(self, plain: frozenset[str]) -> re.Pattern[str] | None:
        known = [word for key, word in self._words.items() if key not in plain]
        if not known:
            return None
        known.sort(key=lambda word: (-len(word.text), word.text))
        options = "|".join(
            f"(?i:{re.escape(word.text)})" if word.strict else re.escape(word.text) for word in known
        )
        # A placeholder on its own ({key:quests}) comes first, so no word is found inside it.
        return re.compile(rf"\{{[^}}]*\}}|(?<!\w)(?P<word>{options}){_ENDING}(?!\w){_KEY_AFTER}")


def names(kind: QuestWordsDef, content: Content) -> list[str]:
    """The names of our content that belong to ``kind`` (``names_from``)."""
    found: list[str] = []
    for source in kind.names_from:
        if source == "specializations":
            found += [
                f"{specialization.name.en_us} {entry.model.name.en_us}"
                for entry in content.classes
                for specialization in entry.model.specializations
            ]
        elif source == "spells":
            found += [entry.model.name.en_us for entry in content.spells if not entry.model.npc_only]
        else:
            found += [entry.model.name.en_us for entry in content.entries(source)]
    return found
