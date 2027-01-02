# 0090. Quests colour and capitalize their words by kind, and only a boss quest shows a level

Date: 2026-12-31

Status: Accepted (amends [0005](0005-content-pipeline-yaml-single-source-of-truth.md)); amended by
[0094](0094-the-journal-replaces-ftb-quests-window-and-reads-its-classes.md) (the Journal shows every quest's level)

## Context

Matěj played the first three quests of chapter 1 on 2026-12-31 (RLM-718) and asked for two changes to every quest text.

- [0005](0005-content-pipeline-yaml-single-source-of-truth.md) wants every quest to say where, how and with what, so
  the generator ended each description with "Where: Overworld" and "Recommended level: 1". He finds these lines
  patronizing: a player knows from the story and from their place in the campaign where to go. A recommended level is
  useful only for a boss, beside the recommended equipment.
- Words with a meaning of their own in the modpack should stand out by colour and capitals, "consistent across all
  chapters", by "some kind of algorithmic-like logic" and not word by word. Dark purple, dark blue and dark red read
  badly.

Colour codes typed into each quest would drift apart within a few chapters, and nothing would notice.

## Decision

- **A kind of word has a colour, not a word.** `content/quest_words/` holds the kinds: characters and titles green,
  groups (races, classes, specializations, teams, peoples) yellow, places dark aqua, spells aqua, stats gold, enemies
  red, the quest book itself dark green, items light purple. Each kind says what belongs to it as a question, takes the
  names of our own content by itself and lists the words no data holds.
- **The pipeline colours the descriptions.** The longest word wins, the plural, the possessive and a key in brackets
  belong to the word, and a hand-typed colour code is refused. Titles, subtitles and notes keep their one colour.
- **The pipeline also checks the capitals** of these words in every text of the quest book. A one-word name from data
  ("Strength", "Charge") is an everyday word too, so it counts only with its capital. A quest that means a word in its
  everyday sense names it in `plain_words`.
- **No quest shows where to go or what to bring.** A boss quest names its `equipment` and ends with its recommended
  level and that equipment; a realm's final boss quest must. The realm, the place and the level stay in a quest's data,
  for its XP, its checks and its task titles.
- **The rules are written down** for writers in the [style guide](../lore/style.md#colours-and-capitals), and for
  Matěj on the Confluence pages "Coloring" and "Capitalization" under Game design, Quests.

## Consequences

- A new stat, spell, item, mob or realm has its colour in every quest at once. A new character, team or term needs a line
  in `content/quest_words/`.
- A changed colour is one line of YAML for all chapters.
- The fields `bring`, `craft` and a place's `biome`, which only fed the removed lines, are gone.
- Chat messages, tooltips and windows do not follow these rules.
