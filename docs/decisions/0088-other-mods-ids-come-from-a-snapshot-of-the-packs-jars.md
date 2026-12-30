# 0088. Other mods' ids come from a snapshot of the pack's jars

Date: 2026-12-30

Status: Accepted (amends [0005](0005-content-pipeline-yaml-single-source-of-truth.md))

## Context

[0005](0005-content-pipeline-yaml-single-source-of-truth.md) validates every id against the ID universe and planned to
add the pack's other mods through the Registry Dump mod. Until then content could not name another mod's id, and
chapter 1 needs that: its quests reward a backpack of Sophisticated Backpacks (RLM-711).

A registry dump needs the whole game started with the pack, by hand or in CI, and one more mod to do it. Its result
changes with every mod in the pack, and nobody can check it without starting the game again.

Most of what content names is written in the jars themselves: structures, structure templates, advancements and tags
are data files, every item has an item model definition (`assets/<namespace>/items/<id>.json`), and blocks and entity
types have a name in the English lang file.

## Decision

- `uv run rf ids pack` (`tools/realmforge_tools/pack_ids.py`) reads the ids from the jars that `pack/mods/*.pw.toml`
  pins, checked against their hashes, and writes `tools/id_universe/pack.json`, which is committed. There is no
  Registry Dump mod.
- Only the mods in `SNAPSHOT_MODS` are read. A mod joins the list when content needs its ids. Sophisticated Backpacks
  is the first.
- The snapshot holds ids, tag names, and each mod's version and hash. No file of a mod is copied from its jar.
- Items, blocks and entity types count only in the mod's own namespace, because lang files also name things of other
  mods. Data files count in every namespace, because the game loads them from any.
- Validation accepts the snapshot's items, entity types, structures, advancements and tags wherever content names one.
  Block ids are in the snapshot, and the quest book uses them to find a block item's name, but content cannot name
  them: rooms and set pieces keep to vanilla's blocks and ours until Matěj decides otherwise (RLM-863).
- CI's ID universe job writes the snapshot again and fails on any difference.

## Consequences

- No game start is needed, the command takes seconds, and anyone can repeat it from the pinned jars.
- The snapshot says what a jar contains, not what the game registers. An item that a mod registers only next to
  another mod, or a data file behind a load condition, counts as existing. Whoever names such an id checks it in the
  game.
- Item tags and recipes are not read, so an item that must be craftable (a quest's `craft`) can only be vanilla's or
  ours.
- FTB Quests' book belongs to the pack, so its ids are there whenever it is. The core mod's own data also runs without
  the pack, where another mod's id is unknown and can stop a registry from loading
  ([0085](0085-stat-rules-may-name-apothic-attributes-stats.md) shows one way to handle that).
- After the pack updates a mod of `SNAPSHOT_MODS`, `rf ids pack` runs again. A pytest fails until it has.
