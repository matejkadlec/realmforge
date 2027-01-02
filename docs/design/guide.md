# In-game guide

> Design of the in-game guide (RLM-102), written on 2026-10-12 from Matěj's requirements of the same day: a key
> opens a screen about the realms, dungeons, bosses and rewards; it is searchable; chapters unlock with progression.
> **Approved by Matěj on 2026-10-13 with changes, for M4 (RLM-116)**: nested tabs with a Character tab, the systems
> in Basics, ores and loot in the entries ([Decisions](#decisions)). **Changed by Matěj on 2027-01-02** (RLM-1026,
> RLM-1032): the guide is a section of [the Journal](journal.md), our one window for story, quests, merchants and guide,
> and comes with v0.2.0 (RLM-1038, its ores and loot RLM-1039). Research: PR-2 in
> [reference-games.md](../research/reference-games.md) (one source for quest texts and guide entries). Art:
> [guide UI spike](../../art/spike-guide-ui/README.md). How things are built: [architecture](../architecture.md).

## What it is

- **A screen, not a book.** `J` opens the Journal on it (rebindable under Realmforge in Controls), unless a mod in the
  pack already uses `J`. Book guides such as Patchouli fit one small mod, but for a whole pack they have no search and
  fit little text on a page.
- **Our own screen, not GuideME.** GuideME (AE2's guidebook library) was evaluated on 2026-10-12 and dropped:
  locking chapters per player would need its internal API, and its layout is fixed.
- **About the world and the systems:** realms, dungeons, bosses and what they reward, and a Character and a Basics
  part that explain what a stat, class, race, specialization or spell does and how the other systems work (Matěj: "I
  100% want it there").
- **It replaces EMI Loot and EMI Ores**, which the 26.1.2 port removed (EMI has no newer build): realm entries list
  their ores, dungeon entries their notable loot, boss entries their full loot table ([Loot and ores](#loot-and-ores)).
- **Beside the quests, in one window.** Quests and entries link to each other, with Back. The guide's own text never
  tells a quest's progress; an entry only lists the quests that name it.
- **It follows the player's chapter.** In chapter 2 the player reads about chapters 1 and 2, not 3.
- **It leaves some things to Skyhearth** (Matěj, RLM-188): from chapter 3 on, since Skyhearth opens at about level
  15 (RLM-245), a realm entry may end with a hint such as "… the citizens of Skyhearth could know more about this
  realm.", and the campaign hints themselves come from Skyhearth's NPCs ([realm design](realms.md#the-hub-realm)).
- **English only**, like the rest of the game.

## Screen

The guide is a section of [the Journal](journal.md): its entries stand in the window's menu on the left, and the chosen
one is the page on the right ([picture 5](../../art/quest-book/journal/5-guide.png)). The tabs on top, the search at the
top right and the navy and gold look of 2026-10-13 are gone with the screen of its own.

- **Its parts nest in the menu:** Realms, Dungeons, Bosses, Character (with Classes, Races and Stats) and Basics, for
  the remaining systems (leveling and the level cap, chapters, dungeon instances, later professions and enchanting).
  Each folds like the Journal's sections.
- **Spells sit with what grants them:** a class entry lists its spells and a race entry its innate spells (every
  race's racial passive and active, [architecture 10.1](../architecture.md#101-races-and-classes)), each with its
  icon and a tooltip (school, cost, cast time, cooldown, the level that unlocks it), generated from the class or race
  data; a class entry shows each specialization's spell tree by row, with the same tooltips. There is no Talents
  part: no talents as of v1.0.0; they could be added later, but they are not planned (Matěj, 2026-11-03,
  RLM-586). A spell that another system grants,
  such as summoning a mount (M4), appears in that system's Basics entry. An item that grants a spell (an item
  component) shows it in the item's own tooltip, so it appears wherever an entry lists that item (a dungeon's
  notable loot, a boss's loot table); items have no entries of their own. A Spells part would repeat these
  lists; searching a spell's name finds the entry that lists it.
- **The entries** of a part are grouped by chapter, newest chapter last. A chapter the
  player has not reached is one line ("Locked arc") without a number or a title, so nothing is spoiled. Character and
  Basics entries mostly belong to chapter 1 and are readable from the start; a system that arrives with a later
  chapter names that chapter.
- **An entry's page:** title, chapter, a one-line summary, the text, a facts block and related entries.
  Item and spell icons in the facts block show their tooltip on hover; a related entry opens on click. Back returns
  to the page the player came from.
- **Search** is the Journal's, at the top of the menu. It finds quests, story pages and goods too ([Search](#search)).
- Names in this document are examples, not content. Where it says "Chapter 1" for short, the player reads the chapter's
  title with its level range, "The Ominous Tale (Lv. 1 - 10)": no text in the guide has a chapter number or the word
  "chapter", and where it needs a word, it says "arc" ([style guide](../lore/style.md#text-types), RLM-334).

Rewards are not a separate list: each realm, dungeon and boss entry lists what it gives, and searching an item's
name finds the entries that list it ("where does this drop?").

### Look

The Journal's: old paper, dark leather and gold, in the typeface Philosopher like our other windows. It replaces the
navy panel with its gold frame and the tab icons of 2026-10-12 and 2026-10-13, which stay in
[art/spike-guide-ui/](../../art/spike-guide-ui/README.md).

## Loot and ores

What EMI Loot and EMI Ores showed now lives in the entries, generated like every other fact, so it follows the data:

- **Realms: ores.** A realm entry lists the ores found in its dimension, generated from the dimension's ore
  features (Overworld's from vanilla's).
- **Dungeons: notable loot.** One line, "In this dungeon, you can find: {items}", not a loot table: the items that
  no other source gives (the pipeline's "every item obtainable" rule,
  [architecture 6.1](../architecture.md#61-stages), knows every source) plus the rare ones (below a drop chance the
  generator sets when the guide is built).
- **Bosses: the full loot table.** Every item the boss can drop, with its chance per kill in %, computed by the
  generator from the loot table's pools, rolls, weights and chance conditions. A condition it cannot turn into a
  chance fails validation until the generator learns it, so the guide never shows a wrong number.

## Data: `content/guide/`

Guide entries are content like everything else
([ADR 0005](../decisions/0005-content-pipeline-yaml-single-source-of-truth.md)): one YAML file per entry.

```yaml
# content/guide/catacombs.yaml (sketch; names are examples)
id: catacombs
category: dungeon                 # realm | dungeon | boss | class | race | stat | basics
chapter: realmforge:chapter_2     # the realmforge:chapter whose players can read it
subject: realmforge:catacombs     # optional: the dungeon type, boss, dimension, class, race or stat
title: {en_us: Catacombs}
summary: {en_us: "Dungeon in Undervault, levels {level_min}-{level_max}"}
text:
  en_us: |
    An open crypt under Undervault's mines...
related: [realmforge:stone_realm, realmforge:bone_warden]
keywords: {en_us: [crypt, undead]}
requires: []                      # optional extra unlocks, same types as dimension access
```

- **Categories map to the menu:** `class`, `race` and `stat` stand under Character; each of the others is a part of its
  own.
- **Facts come from the subject, never from prose** ([architecture 6.3](../architecture.md#63-conventions)): the
  generator fills the facts block and placeholders such as `{level_min}` from the dungeon type, boss, dimension
  rules, class, race or stat rules the entry describes (level range, where it is, how to enter, its
  bosses and their levels, its ores or loot; a class's resource and spells, a race's bonuses and innate spells,
  what a stat point gives, the spells of a class's specialization trees). An item icon's tooltip lists the spells it
  grants.
  A changed boss level changes the guide with it.
- **One source for quests and the guide (PR-2):** a quest names a guide entry (`guide: realmforge:catacombs`) and
  its FTB Quests description gets the entry's summary and a "see the guide" line, generated from the same text.
  Teaching quests and Basics entries share their text the same way, so nothing is written twice.
- **Generated:** a synced datapack registry `realmforge:guide_entry`
  (`data/realmforge/realmforge/guide_entry/<id>.json`) with the category, chapter, subject, related entries, the
  computed facts and translation keys (`guide_entry.realmforge.<id>.title`, …); the texts go into the generated
  `lang/en_us.json`.
- **Validation** (Python): the chapter, subject, related entries and requirements exist; the subject fits the
  category; `requires` uses only requirement types the server recomputes on ([Unlock rule](#unlock-rule)); every
  placeholder resolves; every loot chance can be computed; every realm, dungeon type, boss, class, race and stat
  has a guide entry once the guide ships, and every spell a class (its specialization trees), race or other system
  grants appears in one. Item-granted spells are left out of that rule: they show in their item's tooltip, and an item
  that comes from crafting, a quest or a trade may appear in no entry.

## Unlock rule

- **An entry is readable once its chapter is reached:** chapter 1 from the start, chapter N once chapter N − 1 is
  completed (its chapter advancement, [architecture 16](../architecture.md#16-progression-and-quests)).
- **Optional `requires`** uses the requirement types the architecture defines for unlocking dimensions and dungeons
  (`realmforge:requirement_type`, [architecture 5.3](../architecture.md#53-type-registries)), for an entry that should
  wait for more than its chapter, such as a secret boss.
- **The server decides** ([principle 1](../architecture.md#2-principles)): it evaluates the rule and sends the
  player the set of readable entry ids on login and after `/reload`, and recomputes it whenever a requirement
  type's input can change: any advancement criterion granted or revoked
  (`AdvancementEvent.AdvancementProgressEvent`, both `ProgressType`s) for `chapter_completed` (chapters complete
  through their advancements) and `has_advancement`, a level-up for `level_at_least`, and a class change for
  `class_is`. Not `AdvancementEarnEvent`: NeoForge posts it only for advancements with a display (still so in
  26.1.2), and never on a revoke. It sends the set again only when it changed, since every criterion of every
  advancement (recipe unlocks included) posts the event. Validation accepts in `requires` only the requirement types
  with such a trigger, so a type added later needs its trigger here first. The client shows and searches only the
  readable entries. The texts themselves reach every client with the registry and the lang files, which is fine:
  locking prevents spoilers, it does not keep secrets.

## Search

- One search for the whole Journal. It runs on the client over the readable entries: title, keywords, summary, text,
  and the names of the items and spells in the facts block.
- Ignores case. Ignoring accents too is cheap and may stay, but is no longer a requirement, since the game is
  English only.
- Orders matches by where they hit (title, then keywords, then summary, then text, then item and spell names), then
  by chapter and title. Results update while typing; Enter opens the first one.
- A few hundred entries are expected, so a plain scan per keystroke is enough; no index.

## Code shape

For the task that builds it ([architecture 4 and 18](../architecture.md#4-code-layout)):

- a `guide/` feature package: `GuideFeature`, the `realmforge:guide_entry` registry, the unlock rule as plain Java,
  and an owner-only payload with the readable entry ids;
- its pages for the Journal's page model (grouping, filtering, search, ordering in common code) and their drawing in the
  Journal's window ([journal.md](journal.md), RLM-1033);
- tests: pytest for the schema, validation and generation (the ore lists, the notable loot, the loot chances);
  JUnit for the unlock rule and the search (ordering); GameTests that a completed chapter advancement adds the next
  chapter's entries to the payload, and that an entry gated by `requires` (`has_advancement`, `level_at_least`)
  joins it in the same session once the player earns that advancement (one without a display included) or reaches
  that level, and leaves it when the advancement is revoked.

Two tasks: the data, the unlock rule, the pages and the entries of the content that exists then (RLM-1038), then the
ores and loot (RLM-1039). Each later chapter adds its entries with its content.

## Milestone

**v0.2.0, M2's second step** (Matěj, 2027-01-02; M4 until then), with the rest of the Journal and the entries for the
content of chapters 1 and 2. M4 adds those of chapters 3 and 4.

**The full chapter texts** ([chapters](../lore/chapters/01-the-ominous-tale.md)) are the Journal's story pages, not
guide entries (RLM-1037), and come with v0.2.0 too. Until 2027-01-02 they were planned for much later.

## Decisions

Matěj's answers of 2026-10-13 (RLM-116), with his changes of 2027-01-02; none is open.

1. **The design is approved**, with nested tabs and the new Character tab (Classes, Races, Talents, Stats) beside
   Realms, Dungeons, Bosses and Basics. Where spells go was left to the design: with what grants them, a class, a
   race or another system ([Screen](#screen)). The Talents sub-tab dropped out on 2026-11-03: no talents as of
   v1.0.0 (RLM-586). The tabs became parts of the Journal's menu on 2027-01-02.
2. **Milestone:** v0.2.0 (M4 until 2027-01-02).
3. **Default key:** `J`, unless a mod in the pack already uses it (checked when it is built; RLM-42's Night Vision key
   takes `N`).
4. **Locked chapters:** one line that says the chapter is locked ("Chapter N: locked" until RLM-334 took the number and
   the word "chapter" out of what players read; "Locked arc" is the working text).
5. **Basics:** the systems too, not only the world.
6. **Loot and ores**, replacing EMI Loot and EMI Ores: realms list their ores, dungeons their notable loot, bosses
   their full loot table with drop chances ([Loot and ores](#loot-and-ores)).

Decided earlier and recorded with these: our own screen instead of GuideME, and English only with
optional accent-insensitive search.
