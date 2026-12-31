"""Quest words: ``content/quest_words/<id>.yaml``, the words the quest book colours and capitalizes (ADR 0090).

One entry is one kind of word (a character, a place, a spell, ...) with one colour. A text never says which word is
coloured: the pipeline finds the words in it (``quest_words.py``), so every chapter reads the same. An entry takes the
names of our own content by itself (``names_from``) and lists the words no data holds (``words``).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from realmforge_tools.schema.common import ContentId, NonEmptyText, StrictModel

# The colours a word may have: Minecraft's names and codes (ChatFormatting). Those that read badly on the quest book's
# dark window are no choice: black (&0), dark blue (&1), dark red (&4), dark purple (&5), dark gray (&8) and blue (&9)
# (Matěj, 2026-12-31). Gray (&7) is a note's colour and the subtitle's.
WORD_COLORS: dict[str, str] = {
    "dark_green": "&2",
    "dark_aqua": "&3",
    "gold": "&6",
    "green": "&a",
    "aqua": "&b",
    "red": "&c",
    "light_purple": "&d",
    "yellow": "&e",
}
WordColor = Literal["dark_green", "dark_aqua", "gold", "green", "aqua", "red", "light_purple", "yellow"]
# The content types whose names a kind can take. A specialization is named with its class, "Frost Mage", as "Frost"
# alone is an everyday word; of the spells only the players' count.
NameSource = Literal[
    "races",
    "classes",
    "specializations",
    "merchants",
    "mobs",
    "realms",
    "dungeons",
    "spells",
    "stats",
    "items",
    "blocks",
]


class QuestWordsDef(StrictModel):
    """One kind of word in the quest book's texts, with its colour."""

    id: ContentId
    order: int = Field(
        ge=1,
        le=100,
        description="Which kind wins when two know the same name, lowest first. Every kind has its own.",
    )
    color: WordColor = Field(description="The colour of every word of this kind; no other kind has it.")
    about: NonEmptyText = Field(
        description="What belongs here, as a question a writer can answer. For writers, never shown in the game."
    )
    names_from: list[NameSource] = Field(
        default_factory=list, description="Content types whose names belong to this kind by themselves."
    )
    words: list[NonEmptyText] = Field(
        default_factory=list,
        description=(
            "Words of this kind that no data names, in the singular and with their capitals: Stat Point. The plural "
            "and the possessive follow by themselves. In any other capitals validation refuses the word."
        ),
    )

    @field_validator("words")
    @classmethod
    def _capitalized(cls, words: list[str]) -> list[str]:
        for word in words:
            if word != word.strip() or not word[0].isupper():
                raise ValueError(f"{word!r} must start with a capital letter and have no spaces around it")
        if len({word.lower() for word in words}) != len(words):
            raise ValueError("duplicate words")
        return words
