# 0085. Stat rules may name Apothic Attributes' stats

Date: 2026-12-29

Status: Accepted (amends [0005](0005-content-pipeline-yaml-single-source-of-truth.md) and
[0064](0064-neoforges-attributes-join-the-id-universe.md))

## Context

Matěj's ticket RLM-529 gives Vitality +50 % Healing Received at 25 points instead of Spell Resistance. Healing Received
is `apothic_attributes:healing_received`, a stat of Apotheosis's attribute library, which the pack ships
([0038](0038-apotheosis-carries-gear-rarity-affixes-gems-and-enchanting.md)). Two things stood in the way:

- [0005](0005-content-pipeline-yaml-single-source-of-truth.md) validates ids against the ID universe, which holds no
  third-party mod's ids until a registry dump of the whole pack exists.
- The core mod runs without Apothic Attributes (the lean dev client, the jar on its own). An id the game does not know
  in a datapack registry stops it from loading.

## Decision

- A stat rule may write an attribute of Apothic Attributes that Apotheosis's pinned data snapshot names
  ([0063](0063-apotheosis-data-is-fitted-from-a-pinned-snapshot.md)). Validation refuses every other
  `apothic_attributes:` id, and those one of our own stats replaces in the pack
  (`content/apotheosis_stat_remaps/`), as they do nothing there.
- The game leaves out a stat rule's bonus to an attribute whose mod is not loaded, with a line in the log. An unknown
  attribute of a loaded mod still stops the game, so a typo never passes quietly.
- Other content (races, classes, gear, effects) and every other mod's ids stay as 0005 and 0064 have them.

## Consequences

- Vitality's milestone gives Healing Received in the pack; without Apothic Attributes it gives its other bonuses only.
- Only stats that Apotheosis's own data uses can be named. Another one needs the registry dump, or its own decision.
- `rf ids apotheosis` after an Apotheosis update also refreshes which ids a stat rule may name.
