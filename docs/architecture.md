# Architecture

> How the Realmforge core mod is built: code layout, registries, data flow and the main systems. Better Key Binds
> (`better-key-binds/`), our standalone client mod, is not part of it and follows its own
> [README](../better-key-binds/README.md) ([ADR 0048](decisions/0048-better-key-binds-our-own-client-mod-independent-of-realmforge.md)). Goals live in
> [vision.md](vision.md), settled decisions in the [ADRs](decisions/README.md), the order of work in
> [roadmap.md](roadmap.md). This document describes mechanisms and boundaries, not game numbers: coefficients,
> class kits and balance are data in `content/`.
>
> **Status:** baseline of 2026-10-11, recorded in [ADR 0014](decisions/0014-core-mod-architecture.md). Almost
> everything below is planned; today the item pipeline and the empty feature skeleton (M1 task F1: the packages of
> [4.2](#42-packages-of-the-core-mod), `network/`, `client/` and the import check) exist. M1 and M2 build most of it;
> parts that come later are marked with their milestone (M3, M4, ...). Since 2026-10-29 M1 is the character to level
> 18 and M2 the world of chapters 1 and 2 ([ADR 0058](decisions/0058-player-systems-before-world-content.md)), in
> two steps, v0.1.0 and v0.2.0, neither of them a release by itself
> ([ADR 0086](decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)).
>
> **Living document.** When code and this document disagree, fix one of them in the same PR. Changing one of the
> decisions recorded in [ADR 0014](decisions/0014-core-mod-architecture.md) needs a new ADR
> ([section 21](#21-decisions-and-open-questions)).
>
> **APIs.** Every Minecraft, NeoForge and FML API named here was checked against the pinned sources: Minecraft
> 1.21.1 and NeoForge 21.1.259 on 2026-10-11, and again for Minecraft 26.1.2 and NeoForge 26.1.2.116 with the port of
> 2026-10-12 ([ADR 0026](decisions/0026-platform-minecraft-26-1-2-neoforge.md)). The FTB Quests and Better Combat
> facts were checked against their 1.21.1 jars (FTB Quests 2101.1.36, Better Combat 2.4.0), FTB Quests' quest book
> format and reward claiming again against its 26.1.2 build (26.1.2.9, Q1-1, section 16), Better Combat's disable
> tag and Player Animation Library's API against their 26.1.2 builds (Better Combat 3.2.2, PAL 1.2.8). Libraries we
> have not added yet (GeckoLib, Curios, Jade, Xaero) are marked *verify*: check their API before first use
> (CLAUDE.md rule 6).

## At a glance

- One core mod split into **feature packages** (`character/`, `spell/`, `boss/`, `dungeon/`, ...), each with one
  `<Name>Feature` entry class. All client-only code sits under `client/`, enforced by an automated check.
- **Three kinds of registries:** static (what Minecraft needs Java objects for: items, entities, status effects,
  attributes), datapack (our game definitions: races, classes, spells, bosses, dungeon types, affixes),
  reloadable vanilla data (loot tables, recipes, tags, advancements). Polymorphic data dispatches on Java
  "type registries".
- **YAML → `rf gen` → generated Java and JSON → jar → game.** Python validates first; codecs validate again at
  world load; GameTests compare the running game with expectations generated from the same YAML.
- **One spell and effect engine** for players, mobs, bosses, items and passive spells' procs. Boss abilities are
  spells.
- **One attribute model:** primary stats (STR, DEX, INT, ...) are attributes; race, class, level, passive spells,
  gear and effects all act through attribute modifiers. Our own damage pipeline sits on NeoForge's damage events.
- **Player state** lives in NeoForge data attachments that sync to the client automatically.
- **Quests stay in FTB Quests**, bridged by advancements and statistics: a chapter's last quest grants an
  advancement, and that raises the level cap.
- **Dungeons** are planned and laid out by pure, seed-driven Java, then built from generated or imported NBT rooms
  into plots of one instance dimension.
- **Networking:** one registration point, versioned by the mod version; client → server messages are intents that
  the server validates.

## Contents

1. [Terms](#1-terms)
2. [Principles](#2-principles)
3. [Overview](#3-overview)
4. [Code layout](#4-code-layout)
5. [Registries](#5-registries)
6. [Data flow: from YAML into the game](#6-data-flow-from-yaml-into-the-game)
7. [Player state](#7-player-state)
8. [Stats and attributes](#8-stats-and-attributes)
9. [Combat](#9-combat)
10. [Character: races, classes, leveling](#10-character-races-classes-leveling)
11. [Spells and status effects](#11-spells-and-status-effects)
12. [Talents](#12-talents)
13. [Items, gear and loot](#13-items-gear-and-loot)
14. [Mobs and bosses](#14-mobs-and-bosses)
15. [Dimensions and dungeons](#15-dimensions-and-dungeons)
16. [Progression and quests](#16-progression-and-quests)
17. [Networking](#17-networking)
18. [Client code: rendering, GUI, input](#18-client-code-rendering-gui-input)
19. [Cross-cutting rules](#19-cross-cutting-rules)
20. [Tests per layer](#20-tests-per-layer)
21. [Decisions and open questions](#21-decisions-and-open-questions)

## 1. Terms

| Term | Meaning |
| --- | --- |
| Logical server / client | The server runs the rules and owns all state; the client renders and sends input. In singleplayer both run in one process, but the code still keeps them apart. |
| Mod bus / game bus | Two event buses. The mod bus carries startup and registration events; the game bus (`NeoForge.EVENT_BUS`) carries gameplay events (damage, ticks, logins). |
| Static registry | A Minecraft registry filled from Java code at game start and frozen afterwards: items, blocks, entity types, status effects, attributes. |
| Datapack registry | A registry filled from JSON files when a world loads, like vanilla biomes or enchantments. Each file is decoded and validated by a codec; the registry can be synced to clients. |
| Codec, `StreamCodec` | Mojang's declarative serializers. A `Codec` reads and validates JSON or NBT (the Java counterpart of a pydantic model); a `StreamCodec` encodes network messages. |
| `MapCodec`, dispatch | A codec for the fields of an object. Dispatch picks the `MapCodec` from a `type` field, like a pydantic discriminated union. |
| `ResourceKey`, `Holder` | A `ResourceKey` names a registry entry (`realmforge:firebolt` in the spell registry); a `Holder` is a resolved reference to the entry itself. |
| Tag | A named set of registry entries defined in data, such as `#minecraft:swords` or `#minecraft:bypasses_armor`. |
| Data attachment | NeoForge's way to store our own data on a player, entity, chunk or level (character level, spellbook), saved with its holder and optionally synced. |
| Data component | Typed data on an item stack (replaces stack NBT since 1.20.5): rarity, affixes, sockets. |
| Attribute, modifier | Vanilla's stat system (`generic.max_health`, `generic.attack_damage`, ...). Modifiers with an id add to or multiply the base value. |
| `SavedData` | Vanilla's way to store data for a whole level or world (our dungeon plots, world flags). |
| Payload | One network message: a Java `record` plus its `StreamCodec`. |
| Jigsaw | Vanilla's structure assembler (villages, Trial Chambers): rooms from template pools joined at jigsaw blocks. |
| GameTest | An automated test that runs inside a headless game server ([ADR 0010](decisions/0010-testing-strategy.md)). |
| Property test | A test that checks rules against many random inputs, like Python's Hypothesis. |
| Mixin, access transformer | Ways to patch Minecraft classes or open up private members. Last resort here ([19.3](#193-mixins-and-access-transformers)). |

## 2. Principles

1. **Server-authoritative.** All rules and state live on the logical server. The client renders, plays effects and
   sends intents ("cast spell X at target Y"); the server validates every intent.
2. **Java holds behaviour types, data holds instances**
   ([ADR 0005](decisions/0005-content-pipeline-yaml-single-source-of-truth.md)). A new spell, boss or dungeon type is
   YAML. Java changes only for a new kind of behaviour, such as a new spell effect type.
3. **One effect engine.** Players, mobs, bosses, items and passive spells' procs act through the same spell system. Boss
   abilities are spells, so interrupts, dispels and crowd control work on bosses by design ("boss mechanics that
   tie in with the skills and talents" in the [vision](vision.md)).
4. **One attribute model.** Every combat number is a vanilla or Realmforge attribute changed by modifiers with
   stable ids, so all sources stack the same way and show up in tooltips. One exception: the damage multiple a mob's
   level brings applies to each hit the mob causes, as arrows, explosions and thrown potions read no attribute
   ([14.1](#141-mob-levels)).
5. **Pure core, thin glue.** Formulas, generators, state machines and rule checks are plain Java with as few
   Minecraft types as possible, tested by JUnit in milliseconds. Event handlers only translate between Minecraft
   and that core.
6. **Client code is isolated** ([ADR 0003](decisions/0003-platform-minecraft-1-21-1-neoforge.md)). Rendering,
   screens, input and `Minecraft.getInstance()` live only under `client/`; a future port rewrites mostly that.
7. **Fail at load, not in play.** Python validates content before the build. When a world loads, an error in one of
   our registries stops it; errors in vanilla data (loot tables, recipes, advancements, tags) are only logged, so
   CI fails on those log lines. GameTests compare the running game with generated expectations.
8. **Integrate through standard surfaces:** advancements, statistics, data files and public APIs, never another
   mod's internals ([ADR 0006](decisions/0006-quests-ftb-quests-generated-from-data.md)). The one exception is Neat's
   render state hook: Neat has no API, Matěj chose it for the mob level (RLM-166, RLM-338), and
   [19.4](#194-optional-integrations) describes the hook and how its version range guards it.
9. **Performance is a requirement:** event-driven work with early exits, no per-tick scans of all entities,
   world generation spread over ticks, throttled network sync.
10. **Hard no's are validation rules.** Where a hard no from the vision can be checked mechanically (no flying
    bosses, few bosses with blindness or darkness, no trash loot), `tools/` enforces it.

## 3. Overview

```text
content/   YAML, plus worldgen JSON and room NBT
   │  uv run rf gen    tools/: schema → ids and references → semantic rules → generators
   ▼
generated and committed, never edited by hand
   mod/src/generated/java ........ registrations and id constants (items, blocks, entities, effects, ...)
   mod/src/generated/resources ... assets: models, textures, lang, sounds
                                   data: our registries, loot tables, recipes, tags, advancements,
                                         damage types, worldgen, structures
   qa-mod/src/generated .......... expectations and structures for GameTests
   pack/config/ftbquests/quests .. the quest book (FTB Quests' JSON5), once content/quests/ has quests
   │  ./gradlew build → realmforge jar                packwiz → modpack
   ▼
game start .. static registries (generated and hand-written Java), then frozen
world load .. datapack registries decoded by codecs and synced to clients
/reload ..... loot tables, recipes, tags, advancements
   ▼
server: feature systems (character, stats, combat, spells, mobs, bosses, dungeons, ...)
   ⇅  payloads and synced attachments
client: HUD, screens, input, renderers (client/ only)
```

## 4. Code layout

### 4.1 Gradle projects

| Project | Mod ID | Contents | Released |
| --- | --- | --- | --- |
| `mod/` | `realmforge` | everything players get | yes |
| `qa-mod/` | `realmforge_qa` | GameTests, `/qa` commands, training dummy, combat log, test scenarios | never |

The QA mod may call the core mod's public APIs; the core mod never depends on the QA mod (CLAUDE.md rule 7).

Both, and Better Key Binds, compile with `-Xlint:deprecation -Xlint:removal` (RLM-583), so the build prints every
deprecated Minecraft or NeoForge call with its file and line, as a warning that never fails the build. The code
uses none (RLM-581, RLM-582):

- **Holders compare with `equals`** (NeoForge's `Holder.Reference` and `DeferredHolder` compare by key, as vanilla's
  `MobEffectInstance#is` does), or `List#contains`, never the deprecated `Holder#is(Holder)`. A tag check on an item
  or an entity type goes through its registry holder: `BuiltInRegistries.ENTITY_TYPE.wrapAsHolder(type).is(tag)`.
- **NeoForge's overloads replace vanilla's deprecated ones:** a structure processor overrides `process(...)` (the
  one with the template), not `processBlock`; a stack's stored enchantments are `getTagEnchantments()` and its
  level for gameplay `getEnchantmentLevel(holder)`; light emission and explosion resistance take the level and the
  position.
- **A deprecated call stays only where vanilla makes the same one and offers nothing else:**
  `StructureMode.LEGACY_CODEC` for a structure block's `"mode"` and `ValueInput#read(MapCodec)` for a player's
  saved position, each under `@SuppressWarnings("deprecation")` on one local variable with a one-line reason.

### 4.2 Packages of the core mod

```text
io.github.matejkadlec.realmforge
├─ Realmforge         entry point: registers every feature in a fixed order
├─ generated/         output of `rf gen` (never edit)
├─ core/              shared infrastructure: registry keys, codec helpers, requirements, curves, the welcome line
├─ network/           payload registration (one place), versioned by the mod version
├─ progression/       chapters, criteria triggers, statistics: the bridge to quests
├─ stats/             attributes, entity levels, mob ranks, stat sources, derived stats, caps
├─ combat/            spell schools, damage pipeline, crit, dodge, resistances, armor formula, pierce and shred,
│                     lifesteal, overheal, health regeneration, magic shield, combat text, damage over time
├─ effect/            behaviour classes of our status effects
├─ spell/             spells, effect types, casting, cooldowns, resources, procs, spell entities
├─ item/              item behaviours, gear components, coins and their converter; affixes and gems later
├─ loot/              loot entries of our own, container loot by loot points, loot containers, mob coin drops, the
│                     item a player's first container holds
├─ character/         races, classes, character data, leveling, level caps, the character sheet's view
├─ world/             dimension rules and access, realms, world blocks, world defaults, Night Vision, griefing
│                     protection, the Wayfarer's Compass
├─ mob/               mob levels and scaling, AI goal library, custom mobs, merchants (villager professions)
├─ boss/              boss definitions, phase machine, boss entity, the boss bar
├─ dungeon/           dungeon types, planner, layout, builder, instances
├─ command/           `/realmforge` operator commands (developer commands live in the QA mod)
├─ compat/            optional integrations, one subpackage per mod (client parts: client/compat/)
├─ mixin/             mixins, the last resort (19.3): the accessor that raises attribute caps
└─ client/            everything client-only, mirroring the features
   ├─ RealmforgeClient   client entry point
   └─ hud/  screen/  input/  render/  tooltip/  network/  compat/
```

Later milestones add `profession/`, `pet/`, `mount/`, `enchanting/` and `contract/` (procedural quests).

Every feature package exists from the start with its `<Name>Feature` class, and `Realmforge` calls them in the
order of the dependency table ([4.4](#44-dependencies-between-features)), lowest first. The client subpackages
appear with their first class.

### 4.3 Shape of a feature package

Every feature has the same parts, so it is clear where code goes:

| Part | Example in `spell/` | Role |
| --- | --- | --- |
| `<Name>Feature` | `SpellFeature` | `static void register(IEventBus modBus)`: the feature's `DeferredRegister`s, registry declarations and event listeners. Called once from `Realmforge`. |
| Records with `CODEC` (and `STREAM_CODEC` when sent) | `Spell`, `SpellEffect` | Shapes of datapack entries, attachment values and payloads. |
| Pure logic | `CastRules`, `SpellScaling` | Formulas and decisions without world access; JUnit. |
| Systems | `SpellCaster` | Glue: read the world, call the pure logic, apply the result. |
| `net/` | `CastSpellPayload` | The feature's payload records (registered in `network/`). |
| Public API | `Spells` | The only part other features use. |

Event listeners are registered explicitly in `<Name>Feature.register` (`modBus.addListener(...)`,
`NeoForge.EVENT_BUS.addListener(...)`) rather than through `@EventBusSubscriber`, so every hook of a feature is
visible in one file.

### 4.4 Dependencies between features

Dependencies point one way, and data references follow the same direction (a class names its specialization
trees' spells, so `character` sits above `spell`). "May use" includes whatever the used package may use.

| Package | May use |
| --- | --- |
| `core` | - |
| `progression`, `stats` | `core` |
| `combat` | `stats` |
| `effect` | `combat` |
| `spell` | `effect`, `progression` |
| `item` | `spell` |
| `loot` | `item` |
| `character` | `spell`, `progression` |
| `world` | `progression`, `stats` |
| `mob` | `world`, `loot` |
| `boss` | `mob` |
| `dungeon` | `boss`, `character` |
| `Realmforge` (entry point), `command`, `compat`, `network` | public APIs of any feature |
| `client` | anything; nothing outside `client/` uses `client/`, except a `compat/<mod>` plugin calling its `client/compat/<mod>` part from a client-only entry point, such as Jade's `registerClient` ([19.4](#194-optional-integrations)) |

Generated classes belong to the feature that owns their content type (`GeneratedItems` to `item`, `GeneratedBlocks`
to `world`, generated status effects to `effect`) and follow that feature's row.

How features cooperate without breaking the direction:

- **Higher calls lower** through its public API: when a player picks a specialization or spends a spell point,
  `character` teaches the tree's spells through `spell`'s API (and takes them back when the level falls); after a
  change, `spell` asks `stats` to recompute and drops its cached spell modifiers.
- **Lower asks higher through provider interfaces** it defines and the higher feature implements: casting needs
  passive spells' modifiers, the spellbook needs spells granted by equipped items, and `stats` collects modifiers
  from race, class and passive spells.
- **Higher reacts to lower through our own events** posted on the game bus: for example, `combat` reports a
  critical hit and the proc engine in `spell` reacts to it.
- **Each feature declares its own registries and their keys** (`spell/SpellRegistries.SPELL`). Shared type
  registries are filled by their users: `core` declares `realmforge:requirement_type`, `character` registers
  `level_at_least` in it and `progression` registers `chapter_completed`.
- **Facts that many features read live low:** every living entity's level is one attachment in `stats`
  ([7](#7-player-state)), written by `character` for players and by `mob` for mobs. A mob's rank is there too
  (`stats/MobRanks`): `character` owns the kill XP multipliers and provides the rank at mod construction, and the
  features below `character` read it, aim assistance in `spell` and coin drops in `loot`.

### 4.5 Startup and lifecycle

| When | Event (bus) | What we do |
| --- | --- | --- |
| Mod construction | constructor `Realmforge(IEventBus modBus, ModContainer container)` | call every `<Name>Feature.register(modBus)`; register configs with `container.registerConfig(...)` |
| Registration | `DeferredRegister`s (mod) | static entries: items, blocks, entity types, mob effects, attributes, attachment types, data components, sounds, particles, menus, criteria triggers, custom statistics, loot function types |
| | `NewRegistryEvent` (mod) | our type registries ([5.3](#53-type-registries)) |
| | `DataPackRegistryEvent.NewRegistry` (mod) | our datapack registries ([5.2](#52-our-datapack-registries)) |
| | `EntityAttributeModificationEvent` (mod) | add our attributes to players and other living entities |
| | `EntityAttributeCreationEvent` (mod) | attributes of our own entity types |
| | `RegisterPayloadHandlersEvent` (mod) | all payloads ([17](#17-networking)) |
| | `RegisterTicketControllersEvent` (mod) | chunk ticket controllers: instance plots ([15.5](#155-instances)) |
| World creation | `LevelEvent.CreateSpawnPosition` (game; listened to, never cancelled) | the gamerules of a new world, once ([19.1](#191-world-defaults)) |
| Server start | `RegisterCommandsEvent`, `ServerStartedEvent` (game) | commands |
| Player | `PlayerEvent.PlayerLoggedInEvent`, `PlayerEvent.Clone`, `PlayerRespawnPositionEvent`, `PlayerEvent.PlayerRespawnEvent`, `PlayerEvent.PlayerChangedDimensionEvent`, `PlayerTickEvent.Post` (game) | recompute stats at the end of a new player entity's first tick and after a change; keep health across respawns ([8.2](#82-where-modifiers-come-from)); bring a character's level cap and level up to date at login ([10.2](#102-leveling)); keep or end the player's instance run, and respawn a death inside it at its entrance ([15.5](#155-instances)); respawn a death in a realm in Overworld ([15.1](#151-dimensions)); reapply Night Vision ([19.1](#191-world-defaults)) |
| Travel | `EntityTravelToDimensionEvent` (game) | refuse a player without a dimension's access and every other entity a trip into or out of a realm; put a travelling player's shoulder entities down ([15.1](#151-dimensions)) |
| Play | damage, death, spawn, tick and advancement events (game) | sections 8-16 |
| Client start | `RealmforgeClient` constructor; client registration events (mod) | [section 18](#18-client-code-rendering-gui-input) |

## 5. Registries

### 5.1 Which kind for what

| Kind | Filled | `/reload` | Client | We use it for |
| --- | --- | --- | --- | --- |
| Static | at game start from Java, then frozen | no | ids synced by NeoForge | everything Minecraft needs a Java object for: items, blocks, entity types, status effects (`MobEffect`), attributes, sounds, particles, attachment types, data components, menus, criteria triggers, custom statistics |
| Datapack | at world load from `data/`, decoded by codecs | no, the world must be reopened | synced if registered with a network codec | our game definitions ([5.2](#52-our-datapack-registries)) |
| Reloadable vanilla data | at world load and on `/reload` | yes | partly (recipes, tags, advancements) | loot tables, recipes, tags, advancements |

- Static entries that are content (items, blocks, mobs, status effects) are still written in YAML. `rf gen` turns
  them into Java registration code, so Java refers to them by constants and a typo fails compilation.
- A datapack registry only changes when the world is reopened (in singleplayer: save, quit, reopen; seconds). If
  some table needs hot reload while tuning, it can move to a reload listener (`AddReloadListenerEvent`); decide
  per case.
- File location: `data/<pack namespace>/<registry namespace>/<registry path>/<entry>.json`. NeoForge prefixes
  non-vanilla registries with their namespace (`CommonHooks.prefixNamespace`), so the spell `realmforge:firebolt`
  is `data/realmforge/realmforge/spell/firebolt.json`.
- Registration: `DataPackRegistryEvent.NewRegistry#dataPackRegistry(key, codec, networkCodec)`. With a network
  codec the registry is synced to clients and every client must have it; without one it stays on the server.
  Use the same codec for both unless an entry is large: a client with the same mod version can load the entries
  from its own jar with the network codec, so that codec must still read the full JSON.

### 5.2 Our datapack registries

| Registry | Content | One entry | Synced | Milestone |
| --- | --- | --- | --- | --- |
| `realmforge:race` | `content/races/` | playable race: base modifiers, innate spells, allowed classes | yes | M1 |
| `realmforge:class` | `content/classes/` | class: role (melee, caster, ranged), resource type, starting stats, its specializations' spell trees (C5), starting kit | yes | M1 |
| `realmforge:spell_school` | `content/spell_schools/` | school (owned by `combat`): kind (physical or magic), colour, its damage type, and the stats that are its power and resistance (attributes from `content/stats/`, static registrations, so a new school's stats need a game restart) | yes | M1 |
| `realmforge:spell` | `content/spells/` | spell for players or NPCs: school, what it scales with, targeting, cast, cost, cooldowns, crit rules, typed effects with values per spell level (C3a-1), its name and description with placeholders (C3b) | yes | M1 |
| `realmforge:spell_look` | `content/spell_looks/` | an element's look of the spell visuals kit (owned by `spell`, RLM-439): its colours, the particles of a projectile's trail and burst and of a weapon's swing trail, its impact sound; its material is `textures/spell/material/<look>.png` ([11.3](#113-spell-entities)) | yes | M1 |
| `realmforge:spell_model` | `content/spell_models/` | a projectile's shape: the orb or a GeckoLib model of cubes (RLM-640), its scale, how it turns in flight | yes | M1 |
| `realmforge:spell_trajectory` | `content/spell_trajectories/` | how a projectile flies: its kind, only `straight` ([ADR 0052](decisions/0052-spells-aim-with-the-crosshair.md)) | yes | M1 |
| `realmforge:talent_tree` | `content/talents/` | WoW-style tree: nodes on a grid, ranks, prerequisites, typed effects per rank | yes | not planned: no talents as of v1.0.0 ([12](#12-talents)) |
| `realmforge:stat_rule` | `content/stat_rules/` | what a primary stat gives: per-point modifiers, milestone bonuses, each for every player or some class roles | yes | M1 |
| `realmforge:curve` | `content/curves/` | named table of points (level → value), linearly interpolated: XP per level, mob scaling, item budgets | yes | M1 |
| `realmforge:chapter` | `content/chapters/` | story chapter (owned by `progression`, C2): order, the level cap while it is the player's current chapter and the one once it is completed; its advancement `realmforge:chapter/<id>` marks it completed (what a chapter unlocks names the chapter through `chapter_completed`) | yes | M1 |
| `realmforge:quest_counter` | the counted tasks of `content/quests/` | what raises the custom statistic of a quest's counted task (owned by `progression`, RLM-716, [16](#16-progression-and-quests)): an event (`kill`, `block_break`, `reach`) and its filters, which name structures, entity types and blocks by id, looked up only when the event happens | no | M2 |
| `realmforge:kill_xp_multiplier` | `content/kill_xp_multipliers/` | how much kill XP the mobs of one entity type give (owned by `character`, C2), named in an `entity` field, by size for slimes and magma cubes; the XP model calls it the mob's rank. Validation allows one entry per entity type | no | M1 |
| `realmforge:dimension_rules` | `content/dimensions/` | gameplay rules of one dimension, named in a `dimension` field (for example `minecraft:overworld`): mob levels, the monster cap, the largest pack and the access requirements ([15.1](#151-dimensions)); flags later. Validation allows one entry per dimension; the server indexes the entries by dimension | no | M1 |
| `realmforge:realm` | `content/realms/` | a realm (owned by `world`, W2a): its dimension, name, the name as a sentence refers to it (`in_sentence`: "the Undervault", RLM-337, ADR 0045, which holds the name), subtitle, plain description ("stone realm"), locked hint, level band, the world tier a visit raises a player to (`world_tier`, optional, RLM-1011), flavour line and the icon of its unlock advancement `realmforge:realm/<id>`, and the realm portal's fields (W2b): its signet, colour, particle, sound pitch and arrival (where a trip may build a portal). Overworld has an entry too, which is no realm: no unlock, signet, description, hint or flavour, its colour the return portals', its in-sentence form "the Overworld". Validation allows one entry per dimension and one realm per signet; `world/realm/Realms` indexes them by dimension and by signet, and `Realms#of` never returns Overworld's | yes | M2 |
| `realmforge:world_structure` | `content/structures/` | a place under our own name (owned by `world`, RLM-319): its name in a sentence, its title in a list and its group; its structures are the structure tag of the same id ([15.6](#156-world-structures-m2)) | yes | M2 |
| `realmforge:structure_group` | `content/structure_groups/` | a group of places in the Wayfarer's Compass's window ([15.7](#157-the-wayfarers-compass)): name, order, icon item | yes | M2 |
| `realmforge:boss` | `content/bosses/` | a boss's fight (`boss/Boss`, W5a): the entity type of its body (a mob of archetype `boss`, whose attributes, loot and model come from `content/mobs/`), fixed level, arena, boss bar colour, phase change, phases (name, trigger, `on_enter` spells, abilities); [14.3](#143-bosses) | no | M2 |
| `realmforge:netherite_upgrade` | `content/netherite_upgrades/` | a netherite upgrade (owned by `item`, RLM-566, [13](#13-items-gear-and-loot)): the line an upgraded piece's tooltip shows and its colour, and the bonus per archetype of the piece (melee, caster); the pipeline also writes its item and template, which its smithing recipe uses | yes | M1 |
| `realmforge:dungeon_type` | `content/dungeons/` | rule set: the room pool it is built from, resolved into its rooms (template, size, role, weight, connectors), and its layout rules (W4a); its key and how long a portal to it stays open (W4d); its base level (RLM-459, [14.1](#141-mob-levels)); each room's container loot table (RLM-290) and set-piece spots, the pieces that fill them and the density per role (RLM-280, RLM-282, [15.4](#154-rooms)); theme and encounters join with the tasks that use them | no | M2 |
| `realmforge:affix` | `content/affixes/` | rollable modifier: item categories (tags), tiers by rarity and level | yes | M1 |
| `realmforge:gem` | `content/gems/` | socketable gem and its bonuses | yes | M1 |

Professions, pets, mounts and contract templates follow in later milestones. A milestone task may still rename a
registry before its first use. Server-only registries reach players only through what the server sends: the boss
bar's title carries the boss's phase name, for example.

### 5.3 Type registries

Polymorphic data uses Mojang's dispatch pattern: each JSON object has a `type` that selects a `MapCodec` and a
Java class, the way vanilla handles loot functions. The types are entries of static registries we create in
`NewRegistryEvent` (`RegistryBuilder`), so a new behaviour means "write a class and register its type".

| Registry | Types (first set) | Used by |
| --- | --- | --- |
| `realmforge:spell_effect_type` | damage, heal (C3a-1, `spell/SpellEffectTypes`); apply_effect, remove_effect, projectile, area, teleport, dash, knockback (C3a-3); melee, cone, charge, gain_resource (M1's class kits); summon (RLM-818); blink (RLM-821); lunge (RLM-932) | spells, so also boss abilities and procs |
| `realmforge:targeting_type` | self, enemy, ally (C3a-1, `spell/TargetingTypes`); ground point, direction (C3a-3); for NPCs current target, random player, farthest player (C3a-4); arena point with the first boss that needs it | spells, boss abilities |
| `realmforge:talent_effect_type` | attribute_modifier, spell_modifier, grant_spell, proc | talents (not planned: no talents as of v1.0.0, [12](#12-talents)); glyphs and set bonuses if they come |
| `realmforge:resource_type` | mana, rage (`spell/ResourceTypes`; C1 gave them ids and names, C3a-1 their pools, C3a-4 rage's gain and decay), energy (RLM-854) | classes, spell costs |
| `realmforge:phase_trigger_type` | health_below, time_in_phase (W5a, `boss/PhaseTriggerTypes`); adds_defeated with a spell that summons adds | bosses |
| `realmforge:dungeon_ending_type` | boss_lair, treasury; later puzzle, wave_arena, escape, mounted_run, exploration | dungeon types |
| `realmforge:requirement_type` | has_advancement (`core/HasAdvancement`), level_at_least (`character/LevelAtLeast`), chapter_completed (`progression/ChapterCompleted`), all W2a; class_is later. A requirement may say what a player who does not meet it reads (`Requirement#unmetHint`: a level's "Requires level 6.", RLM-306) | unlocks: dimensions (W2a), dungeons, items |
| `realmforge:affix_type` (M1) | attribute, on_hit, on_kill | affixes |

### 5.4 Using registry entries in Java

- Each feature declares the keys of the registries it owns (`spell/SpellRegistries.SPELL`); `core` declares only
  its own (`curve`, `requirement_type`). Lookups go through the level's registries:
  `level.registryAccess().lookupOrThrow(SpellRegistries.SPELL)`.
- Saved data (attachments, item components) stores `ResourceKey`s; runtime code resolves them to `Holder`s. A key
  whose entry no longer exists (content removed) is dropped with a warning in the log, never a crash.
- Entries reference each other with `RegistryFixedCodec` (by id) or `RegistryFileCodec` (by id or inline), and
  lists with `RegistryCodecs.homogeneousList` (which also accepts `#tag`). A dangling reference fails the world
  load; Python reports it earlier and with a better message.
- Java rarely names a specific content entry. Where it must (well-known curves, QA presets), `rf gen` emits
  `ResourceKey` constants, so a renamed entry breaks compilation instead of play.

## 6. Data flow: from YAML into the game

### 6.1 Stages

1. **Schema:** one pydantic model per content type (`tools/realmforge_tools/schema/`).
2. **Ids and references** against the ID universe: the vanilla snapshot, NeoForge's own attributes
   (`id_universe.NEOFORGE_ATTRIBUTES`, [ADR 0064](decisions/0064-neoforges-attributes-join-the-id-universe.md)), our
   content, and the ids of other pack mods from the snapshot of their jars (`SNAPSHOT_MODS`, `rf ids pack`,
   [ADR 0088](decisions/0088-other-mods-ids-come-from-a-snapshot-of-the-packs-jars.md)), except their blocks.
3. **Semantic rules:** the ADR 0005 rules (every item obtainable, rewards usable and repairable in their chapter,
   quest texts match the data, no orphaned lang keys or textures), structural rules per type (spell trees have
   no cycles and no unreachable spells, boss phase thresholds decrease, dungeon rules are satisfiable) and the
   vision guardrails (principle 10). A rule that is only a rough guide is a warning (`Problem.warning`, RLM-627):
   `rf validate` and `rf gen` print it, and it never fails them.
4. **Generators** write every derived file; CI fails when `rf gen` changes anything.
5. **Runtime:** when a world loads, a decoding error in one of our datapack registries stops the GameTest server
   and fails CI. Vanilla data (loot tables, recipes, advancements, tags) is different: a broken file is logged
   (`Couldn't parse element`, `Parsing error loading recipe`, ...) and skipped. So CI also fails on those log lines
   (`uv run rf gametest-log` after the GameTests: every ERROR or FATAL line outside a reasoned allowlist, loot table
   validation warnings, and Apotheosis's warning for an extra gem bonus it refused; `tools/realmforge_tools/gamelog.py`),
   and GameTests check that every generated id
   resolves and matches the generated expectations.

### 6.2 What each content type becomes

| `content/` | Generated | Loaded as |
| --- | --- | --- |
| `items/` (exists), `stats/` (exists: attributes, [8.1](#81-the-attribute-set)), `blocks/` (exists: blocks with their items, loot tables, tags and recipes; a block's kind picks its class, below), `effects/` (exists: status effects, [11.4](#114-status-effects)), `mobs/` (exists: entity types of an archetype with their attributes, loot tables, tags and placeholder GeckoLib models, [14.2](#142-custom-mobs)), `sounds/` (exists: our sound events `realmforge:<category>.<subject>.<name>` playing vanilla sounds by reference with their own pitch and volume, [ADR 0007](decisions/0007-asset-pipeline.md); `GeneratedSounds` belongs to `core`), `particles/` (exists: our particle types, greyscale frames that a spawn's colour tints, with how they move; `GeneratedParticles` belongs to `spell`, [11.3](#113-spell-entities)) | `Generated*.java` registrations; models, blockstates, textures (placeholders until art exists), lang, `sounds.json`; QA expectations | static registries |
| `races/`, `classes/`, `spells/`, `spell_looks/`, `spell_models/`, `spell_trajectories/`, `spell_schools/`, `stat_rules/`, `curves/`, `chapters/`, `dimensions/`, `realms/`, `bosses/`, `dungeons/`, `netherite_upgrades/` | `data/realmforge/realmforge/<registry>/<id>.json`, lang, `ResourceKey` constants where needed, QA expectations | datapack registries |
| `spell_looks/` (also), `particles/` (also) | a look's material `assets/realmforge/textures/spell/material/<look>.png` (its art from `art/textures/material/<look>.png`, or a placeholder of soft patches in the look's colours until it has one); a particle's sprite set `assets/realmforge/particles/<id>.json` and its frames `textures/particle/<id>_<n>.png` (`generate/spell_visuals.py`) | textures; the particle atlas |
| `spell_schools/` (also) | `data/realmforge/damage_type/<school>.json` (death messages `death.attack.realmforge.<school>`), the tag entries in `#minecraft:bypasses_cooldown` and, for magic schools, `#minecraft:bypasses_armor` and `#realmforge:is_magic`, for physical ones `#neoforge:is_physical` ([9.1](#91-damage-pipeline)); the school's power and resistance are stats in `content/stats/` that it names | vanilla damage types, tags |
| `dungeons/` (also) | the entry carries its pool's rooms resolved (template, size, role, weight, and the connectors read from the templates' jigsaw blocks; `generate/dungeons.py`), so the planner needs no template, each room's container loot table and its set-piece spots, and the type's set pieces ([15.4](#154-rooms)); a biome per type, `worldgen/biome/dungeon_<id>.json`, named like it (`generate/instance_biomes.py`, [15.5](#155-instances)) | the planner ([15.3](#153-generation-pure-first-then-minecraft)); the builder's loot containers and set pieces |
| `loot/`, tags; the `recipe` of an item or block (exists, W4d); an item's `dropped_by` (RLM-172) | `data/realmforge/loot_table/`, `recipe/<id>.json` (vanilla's `crafting_shaped`, `crafting_shapeless` or `smithing_transform`, with item or tag ingredients, the result the entry itself), `tags/`; per `dropped_by` mob a loot table `loot_table/item_drops/<item>/<ns>/<entity>.json` and a NeoForge `neoforge:add_table` loot modifier `loot_modifiers/item_drops/<item>/<ns>/<entity>.json` that adds it to the mob's own table ([13](#13-items-gear-and-loot)) | reloadable vanilla data; global loot modifiers |
| `chapters/`, `realms/`, `quests/` | `data/realmforge/advancement/` (a chapter's `chapter/<id>`, a realm's unlock `realm/<id>`, a quest task of ours `quest/<quest>/<key>`); a quest's counted task: `data/realmforge/realmforge/quest_counter/<statistic>.json`, its statistic in `GeneratedQuestStats` and its name in the lang file (RLM-716); `pack/config/ftbquests/quests/` (FTB Quests' JSON5, stable ids per ADR 0006; exists, Q1-1, [16](#16-progression-and-quests)) | advancements; the FTB Quests book |
| `worldgen/<registry>/<id>.json` (JSON, [ADR 0012](decisions/0012-procedural-dungeons-and-dimensions.md)) | validated and copied unchanged to `data/realmforge/dimension/`, `dimension_type/`, `worldgen/<registry>/` | vanilla worldgen registries |
| `structures/` (exists, RLM-858; [15.6](#156-world-structures-m2)), `structure_groups/` (exists, RLM-319) | the structure tag `data/realmforge/tags/worldgen/structure/<id>.json`, and `data/realmforge/realmforge/world_structure/<id>.json` and `structure_group/<id>.json` with their lang (`world_structure.realmforge.<id>.name` and `.title`) | a vanilla structure tag; datapack registries |
| an item's `needle`, its `first_container` (exist, RLM-319) | an item model that picks one of 32 pictures by the lodestone the item points at; `data/realmforge/loot_modifiers/first_container/<id>.json` ([13](#13-items-gear-and-loot)) | an item model definition; a loot modifier |
| `rooms/` (NBT plus a YAML sidecar; [15.4](#154-rooms)) | validated and copied, normalized, to `data/realmforge/structure/rooms/` | structure templates |
| `room_specs/`, `room_themes/` (exist, A4d; [15.4](#154-rooms)) | each kept seed of a spec built by the room generator into `data/realmforge/structure/rooms/generated/<spec>/seed_<n>.nbt`; themes name the blocks it builds with | structure templates |
| `set_pieces/` (NBT plus a YAML fit rule; exist, RLM-280; [15.4](#154-rooms)) | the template, normalized, at `data/realmforge/structure/set_pieces/<id>.nbt`; its spots, and the blocks of it that vary, in the dungeon type entries that place it ([ADR 0078](decisions/0078-a-set-pieces-variants-are-data-drawn-with-the-layout.md)); QA expectations | structure templates; the planner's set-piece draw |
| item YAML of a melee weapon (`gear.weapon_type`; exists, RLM-617) | `data/realmforge/weapon_attributes/<item>.json` (Better Combat format: its preset as `parent`) | read by Better Combat |
| mob YAML | Xaero's Minimap icon files (*verify* format) | read by Xaero's Minimap |
| `texts/` (exists) | lang keys `<group>.realmforge.<name>`, `GeneratedTexts` constants | translations |
| `art/textures/<kind>/<id>.png` (not content: the approved art, drawn by a script of `art/draw/` (`rf art draw`, RLM-701) or, older, the cleaned texture of a picked candidate; A1, RLM-642, [ADR 0007](decisions/0007-asset-pipeline.md), [ADR 0081](decisions/0081-pictures-are-drawn-in-code-with-draw-with-python.md), [art/README.md](../art/README.md)) | in place of the generated placeholder: an item's texture (`item`; or, named in `art/textures/variants.yaml`, another item's texture recoloured ramp by ramp, ADR 0007's variants scripted from one base, `art/variants.py`, RLM-505: three of the four caster sets' icons), a status effect's icon (`effect`, a 16 x 16 one centred on vanilla's 18 x 18), a spell's icon as the GUI sprite `textures/gui/sprites/spell/<id>.png` with `GeneratedSpellIcons`, the list of the spells that have one and of those whose icon fills its slot, 22 x 22 (`spell`), a window's whole picture as the GUI sprite `approved.GUI_SPRITES` names, as it was drawn and in its own colours (`gui`: the spellbook's open book and the tabs' icons, `generate/gui_sprites.py`, [ADR 0084](decisions/0084-our-windows-write-in-philosopher-and-keep-their-pictures-own-colours.md)), the cloth and trim tiles of an armor look (`armor`, `armor_trim`), from which `generate/worn_armor.py` composes the look's two worn textures on vanilla's 64 x 32 humanoid armor layout (RLM-505: a cap, robes, pants and sandals, shaded down the palette's ramps), and a block's tile (`block`, RLM-301: a `simple` block's texture, a log's side and ends, and for the Gatewright Bricks the one tile every look of the realm portal's frame is made from, `art/frame_looks.py`, `generate/portal_frame.py`); re-encoded by our own encoder, so the bytes are the same on every machine (`art/approved.py`). Validation refuses a file that names no content or that is not what the game can take (its size, half-transparent pixels, colours outside the palette, a `gui` picture's aside) | assets |
| `art/sounds/<subject>/<name>.ogg` (not content: our sound files, each a pick from the sound store converted to mono OGG Vorbis by `rf sound pick`, with its source in `art/sounds/sources.yaml`; RLM-126, [ADR 0079](decisions/0079-our-sounds-come-from-elevenlabs-through-its-api-and-ship-as-committed-mono-ogg.md), [art/README.md](../art/README.md#sound-pipeline)) | copied byte for byte to `assets/realmforge/sounds/<subject>/<name>.ogg`, never encoded by `rf gen`; a sound event of `content/sounds/` plays it with `file: <subject>/<name>`. Validation refuses a file that is not mono Vorbis, has no source or that no event plays, and an event that names a missing file (`sound/art.py`) | assets |
| `apotheosis_new_affixes/` (exists, RLM-557) | an affix of our own at `data/realmforge/apotheosis/affixes/<id>.json`, its name and suffix in lang (`affix.realmforge:<id>`, `.suffix`) ([19.4](#194-optional-integrations)) | Apotheosis's affix registry, which reads every namespace |
| `apotheosis_gem_bonuses/` (exists, RLM-547) | a gem's extra bonuses at `data/realmforge/apotheosis/extra_gem_bonuses/<id>.json`, their gem classes' names in lang (`gem_class.<path>` from the loot category's plural in `texts/loot_category.yaml` for one category of ours, `gem_class.realmforge.<key>` from `texts/gem_class.yaml` for several) ([19.4](#194-optional-integrations)) | Apotheosis's extra gem bonus registry, which reads every namespace and adds each to its gem as the gems load |
| `apotheosis_affixes/` (exists, RLM-271), `apotheosis_gems/`, `apotheosis_tier_augments/`, `apotheosis_rarities/`, `apotheosis_stat_remaps/` (exist, RLM-272), `apotheosis_rarity_overrides/` (exists, RLM-232) | each Apotheosis entry they change, from its snapshot, at Apotheosis's own path `data/apotheosis/apotheosis/<kind>/<path>.json`, and Apotheosis's MIT `LICENSE` with our `NOTICE` in `META-INF/third_party/apotheosis/` ([19.4](#194-optional-integrations)) | Apotheosis's affix, gem, tier augment, rarity and rarity override registries |
| `enchantments/` (exists, RLM-537) | `data/realmforge/enchantment/<id>.json`, the vanilla enchantment tags it joins, its highest level with Apothic Enchanting (`data/apothic_enchanting/data_maps/enchantment/enchantment_info.json`), `#realmforge:protections` and `#minecraft:exclusive_set/armor` without Fire, Blast and Projectile Protection, `GeneratedEnchantments` keys, lang ([13](#13-items-gear-and-loot)) | vanilla's enchantment registry (datapack) |
| `recipe_removals/` (exists, RLM-272) | `data/<namespace>/recipe/<path>.json` per recipe, a file NeoForge skips (`neoforge:never`); `data/c/tags/item/hidden_from_recipe_viewers.json` for the items it hides from JEI | reloadable vanilla data |
| `mob_loot/` (exists, RLM-985) | `data/<namespace>/loot_table/entities/<path>.json`: the whole loot of a mob that is not ours, in place of its own, for a player's kill only; an Apotheosis gem through `realmforge:tier_gem` ([13](#13-items-gear-and-loot)) | a vanilla loot table |
| `recipes/` (exists, RLM-447) | `data/minecraft/recipe/<path>.json`, replacing the vanilla recipe at that path, since the core mod's data pack sits above vanilla's (`generate/recipes.py`) | reloadable vanilla data |
| `container_loot/` (exists, RLM-289; [13](#13-items-gear-and-loot)) | `data/realmforge/loot_table/containers/<id>.json`: a chest loot table whose one entry is our `realmforge:budget`, with a coins option written once per world tier; QA expectations | a loot table Lootr rolls once per player |
| every type | `tools/schemas/<type>.schema.json` | editor completion |

**The Bricks family of a custom stone** (RLM-619). `brick_family: true` in a stone's YAML makes seven more blocks from
that one entry, as vanilla's Stone has them: Bricks, Cracked Bricks, Brick Stairs, Brick Slab, Brick Wall, Chiseled
Bricks and Mossy Bricks, with the stone's hardness, blast resistance, tool, sound and map colour.
`schema/brick_family.py` makes them when the content loads, right after their stone, so every reader of the blocks (ids,
names, loot, tags, rooms, the QA expectations) sees ordinary blocks; `generate/block_shapes.py` writes the
shapes' vanilla models, and `generate/brick_family.py` their placeholder textures and all their recipes (crafting table, stonecutter, furnace) exactly as vanilla's
Stone Bricks have them. The stairs, slab and wall are vanilla's classes in vanilla's tags `#minecraft:stairs`, `slabs`
and `walls`. Validation refuses a custom stone (a simple block of `minecraft:natural_blocks` that a pickaxe mines)
without `brick_family`; an ore is none and has no family.

**Ores** (RLM-896). `ore` in a block's YAML makes it an ore as vanilla's are: the block is vanilla's `DropExperienceBlock`
with the `xp` range, written straight into `GeneratedBlocks` (no block kind: vanilla's class does everything), its loot
table has the shape of vanilla's `iron_ore.json` (the block with Silk Touch, otherwise `drops`, multiplied by Fortune
unless `fortune: false`), and `smelts_to` adds `recipe/<result>_from_smelting_<block>.json` and
`<result>_from_blasting_<block>.json`. `stone` names the block the ore is set in, for its texture. The first three are
Undervault's Vaultstone Iron, Gold and Emerald Ore: vanilla's drops, hardness 3, no tool tier (Matěj, 2026-10-26). Its
gem ores (RLM-898), Vaultstone Ruby, Sapphire and Topaz Ore, drop their gem with the experience of vanilla's diamond ore
and need a diamond pickaxe (`tool_tier`, Matěj, 2026-12-31); they name `c:ores` in their tags, which holds the others
through vanilla's ore tags.

**Vanilla's shapes** (RLM-905). The kinds `pillar` (a log), `slab`, `stairs`, `fence` and `fence_gate` are vanilla's own
classes, written straight into `GeneratedBlocks` like an ore's, with vanilla's blockstates and models
(`generate/block_shapes.py`, which a Bricks family's stairs, slab and wall share) and vanilla's tag of the shape, which
fences and walls connect by. `texture_of` is the block a shape shows, `strips_to` what an axe makes of a log (NeoForge's
data map `data/neoforge/data_maps/block/strippables.json`), and `set` the wood of a gate, a `WoodType` and its
`BlockSetType` in `GeneratedWoodTypes`. Stairs copy the state of their full block, so they register after every other
block. A wood also has its `door`, `trapdoor`, `button` and `pressure_plate` (RLM-906) and its `sign`, `hanging_sign` and
`shelf` (RLM-907). A sign's one entry registers two blocks, the standing or hanging one and the one on a wall
(`BlockDef.wall_id`), which shares the first one's item, loot table and name. Signs and shelves are block entities of
vanilla's types, which `GeneratedBlocks` adds our blocks to (`BlockEntityTypeAddBlocksEvent`); the client tells
vanilla's sign renderers our woods ([18](#18-client-code-rendering-gui-input)). `particles_of` is the block they break
into. The first set is Undervault's Vaultwood: twice oak's hardness, oak's blast resistance, and the Nether's wood in
fire (Matěj, RLM-892): no flammability, out of `#minecraft:logs_that_burn`, its items in
`#minecraft:non_flammable_wood`, so it is no furnace fuel and makes no charcoal.

**A grove's ground and plants** (RLM-908). The kinds `vaultgrass`, `plant` and `double_plant` are classes of ours in
`world/grove/` (`GroveBlocks` provides them, below), because vanilla's own mix with vanilla's world: a `GrassBlock`
spreads onto dirt, needs light and grows flowers. The Vaultgrass Block spreads to Vaultdirt in any light and dies under a
block that is solid and opaque, or under water or lava; bone meal grows Stone Grass and, one time in six where two blocks are free,
Tall Stone Grass. The plants stand only on the block tag `#realmforge:grove_soil`, those two blocks, which are in none of
vanilla's tags but `mineable/shovel`: so no hoe or shovel changes them and no vanilla plant grows there. Loot follows
vanilla's grass block, short and tall grass and dead bush (`_vaultgrass_loot`, `_plant_loot` in `generate/blocks.py`);
`VaultgrassBlock` names its dirt and grasses through `GeneratedBlocks`, so validation requires them
(`VAULTGRASS_NEEDS`). Nothing places them in the world yet (RLM-268).

**A grove's leaves and sapling** (RLM-909). The kinds `leaves` and `sapling` are vanilla's `LeavesBlock` and
`SaplingBlock` with a few changes, in `world/grove/` too. `GroveLeavesBlock` drops no falling leaves, and lava does not
light it; decay, the distance to a log and shears are vanilla's. `GroveSaplingBlock` stands on `#realmforge:grove_soil`
alone and leaves out vanilla's light check, since no sky reaches Undervault. It grows the configured feature its YAML
names as `tree`, through a `TreeGrower` that `GroveBlocks#sapling` makes; `GeneratedBlocks` calls that directly, not
through `BlockKinds`, whose factories know only the properties. The leaves' loot is oak's without the apple
(`_leaves_loot` in `generate/blocks.py`). The plants are in `#minecraft:replaceable_by_trees`, so a tree grows through
them. The tree is worldgen ([15.1](#151-dimensions)).

**Pebbles** (RLM-900). The kind `pebbles` is `world/PebblesBlock`: an outline a pixel high, no collision, replaceable,
broken by a piston, by a bare hand at once and with the block under it, which needs a whole top. `generate/pebbles.py`
writes six models of one to three stones, boxes of 2 x 3 to 4 x 5 pixels that touch neither each other nor the block's
edge, drawn from a hash of the block's id so every `rf gen` gives the same, and the 24 variants (each model in four
turns) the game picks from by position. A stone's top shows another piece of the tile than the one it lies on, or it
would not stand out from the floor.

**Tags of a block.** `tags` and `item_tags` add a block and its item to tags of any namespace
(`data/<namespace>/tags/block/`, `tags/item/`), one file per tag whoever names it; only `minecraft:` tags are validated.

**Block kinds.** A block in `content/blocks/` is `simple` (a full block) unless its `kind` names one of vanilla's shapes
(above) or behavior that is game code: a grove's five (above), `pebbles` (above), `dungeon_portal`, `dungeon_exit` and `boss_altar` ([15.5](#155-instances)), and the realm portal's `gatewright_bricks`,
`gatewright_sealstone` and `realm_portal` ([15.1](#151-dimensions)). `GeneratedBlocks` belongs to `world`, below the
features that own most kinds, so it creates such a block through `world/BlockKinds`, a provider the owning feature fills
when the mod is constructed (`dungeon/portal/DungeonBlocks`, `world/realm/RealmPortalBlocks`, `world/grove/GroveBlocks`, `world/PebblesBlock`); the kind also decides the
blockstate and models (`generate/blocks.py`), and `BlockKinds#blocks(kind)` hands the owner its blocks, for a block
entity type, a point-of-interest type or for placing one. Kinds the game uses one block of (`dungeon_exit`, `boss_altar`, `vaultgrass` and the realm
portal's three) allow one block each. A `dungeon_portal` and a `boss_altar` have two looks, a model and a texture each:
`open`, and `lit`, whose dark one is `<id>_dark`. `gatewright_bricks` and `gatewright_sealstone` have the blockstate property
`generated`, which a trip sets on the frames it builds, and their loot tables drop the block only without it, and
`look` (RLM-301), the frame's look, which picks their model: one per look, the sealstone's with the look's bricks on
its sides and bottom and the signet's socket on its top. The sealstone also has `glow` (0 to 15), its block light,
which its block entity's ticker sets (RLM-406); their blockstates name `look` alone, which matches every `generated`
and every `glow`. `realm_portal` has `animation` beside its `axis` (RLM-300), one animated texture for each
([15.1](#151-dimensions)).
`realm_portal` has no item: no block item, no loot table (`noLootTable`), no recipe and no creative tab. `hardness: -1`
makes a block unbreakable, as vanilla's bedrock and portals.

The quest book is part of the modpack (All Rights Reserved, [ADR 0009](decisions/0009-licensing.md)), so its
files are generated into `pack/`, not into the jar. FTB Quests reads them from `config/ftbquests/quests/` in the
instance. `pack/config/ftbquests/quests/` is a generated directory, owned by `rf gen` like `mod/src/generated/`, and
its files carry the `GENERATED FILE` header. When `rf gen` changes files in `pack/`, it runs `packwiz refresh` itself,
or, without `packwiz` on the `PATH`, exits with 1 and asks for it (CI checks the pack index). The dev runs get the
book with the rest of `pack/config/` (`seedPackConfig`), which deletes each run's copy first, so a chapter file
`rf gen` removed leaves the runs too (RLM-425).

### 6.3 Conventions

- One YAML file per entry; the file name equals the id (existing rule).
- Every entry we generate is `realmforge:<id>`: a datapack entry takes its namespace from the folder under `data/`,
  and we write everything under `data/realmforge/`. An entry about something in another namespace (the rules of
  `minecraft:overworld`) names it in a field, never in its id.
- snake_case keys in YAML and JSON, as in vanilla data.
- **Human units in YAML, game units in data.** YAML says `cooldown_seconds: 8` or `chance_percent: 5`; generated
  JSON and Java use ticks and fractions. Field names carry the unit; generators convert: `<name>_seconds` becomes
  `<name>_ticks` (the `Seconds` type in `schema/common.py` allows only whole ticks) and `<name>_percent` becomes the
  fraction `<name>`.
- Player-facing text is `LocalizedText` in YAML; generated data holds only translation keys, following the scheme
  `<registry>.realmforge.<id>.<field path>`, for example `spell.realmforge.firebolt.name` (a nested field adds its
  path: `spell.realmforge.firebolt.effects.0.label`). Texts that belong to no content type (key mapping names,
  messages) live in `content/texts/<group>.yaml` and get the key `<group>.realmforge.<name>`
  (`key.realmforge.night_vision`); Java names them through the generated `GeneratedTexts` constants
  (`GeneratedTexts.KEY_NIGHT_VISION`), which belong to `core`, so every feature and `client` may use them.
- One generator writes every datapack type (`tools/realmforge_tools/generate/datapack.py`): the `id` becomes the
  file name, texts become keys, units are converted, unset optional fields are left out, as are fields declared with
  `exclude=True`, which only the pipeline reads (a chapter's `realm`), and everything else keeps its YAML name and value. A type that needs a different JSON shape converts in its own generator instead.
- Numbers shown to players come from data, never typed into prose. Spell tooltips fill placeholders such as
  `{damage}` at runtime from the current values, passive spells included; quest texts are generated from the same
  YAML as the game (boss level, location, recipe).

### 6.4 Example: the life of a spell

```yaml
# content/spells/firebolt.yaml (the format of C3a and C3b, schema/spell.py; projectiles, areas, status effects and
# movement in 11.3; the description's placeholders in 11.6)
id: firebolt
name: {en_us: Firebolt}
description: {en_us: "Hurls a bolt of fire for {damage} damage."}   # the number shows Fire's icon and colour
school: realmforge:fire
scales_with: spell_power                # magic; a physical ability scales with attack_damage
targeting: {type: realmforge:enemy, range: 24}
cast: {type: cast_time, duration_seconds: 2.5}  # or {type: instant}, or a channel (11.2)
cost: {resource: realmforge:mana, amount: 20, per_level: 2}
cooldown_seconds: 0
max_level: 5
crit: {multiplier_percent: 200}         # optional: every spell crits by default, for 1 + crit damage
effects:
  - {type: realmforge:damage, amount: 12, per_level: 3, spell_power_percent: 100}   # + 100 % of Spell Power (RLM-534)
```

1. `uv run rf validate` checks the schema, that `realmforge:fire` is a known school, that the stat it scales with
   fits the school's kind, and that its effects fit its targeting.
2. `uv run rf gen` writes `data/realmforge/realmforge/spell/firebolt.json` in game units (ticks, fractions), a
   `GeneratedSpells` key and a GameTest expectation, and the `spell.realmforge.firebolt.*` lang entries.
3. `./gradlew build` packs them into the jar, whose resources act as the mod's built-in data pack.
4. When a world loads, `Spell.CODEC` decodes the file and resolves its references; NeoForge syncs the registry to
   joining clients.
5. The player presses a spell key (C3b; `/qa spell cast` drives it too). The client sends `CastSpellPayload`;
   `SpellCaster` validates it and begins the cast; the caster and nearby clients get `CastStartedPayload` for the cast
   bar and animation, and when the cast completes (`spell/Casting`) the effects run and the damage goes through the
   combat pipeline.
6. A GameTest compares the decoded spell with the expectation (`ContentSpellGameTests`), and the spell GameTests
   cast the test spells at husks and compare the damage (`SpellGameTests`).

### 6.5 Adding a content type

CLAUDE.md rule 1 lists the Python side; a datapack-registry type is also a `DatapackType` entry in
`schema/__init__.py`, which the generic generator turns into data and lang entries. On the Java side it needs a
record with a `CODEC` in its feature package, the registry key in that feature's registries class, the
`dataPackRegistry(...)` call, and a GameTest that checks the generated expectations. Curves are the worked
example: `CurveDef`, `generate/curves.py` (`GeneratedCurves` key constants, `GeneratedCurveExpectations`),
`core/Curve`, `core/CoreRegistries` and `ContentCurveGameTests`. The pydantic model and the codec describe the
same shape; CI keeps them in step because it starts a game that decodes every generated file and compares it with
the expectations.

## 7. Player state

Player and entity data lives in NeoForge data attachments, one per rate of change and audience:

| Attachment | Owner package | On | Holds | Synced to |
| --- | --- | --- | --- | --- |
| `realmforge:level` | `stats` | every living entity | the level: derived from XP and the cap for players, set at spawn for mobs, fixed for bosses | the player itself and everyone tracking the entity |
| `realmforge:character` | `character` | players | race, class, specialization ([10.1](#101-races-and-classes)), total character XP, cached level cap, the stat points spent on each primary stat | the owner and nearby players (small, nothing secret) |
| `realmforge:starting_kit` | `character` | players | whether the player has received a class's starting kit, which comes with their first character only, so a new character after a reset brings none (Matěj, 2026-10-30); a login records it for a character older than the attachment; copied on death | not synced |
| `realmforge:spellbook` | `spell` | players | known spells and their levels, the spell bar's layout: its eight slots and the racial slot beside it (C3b), and the aura spells that are on (RLM-595) | owner |
| `realmforge:combat` | `spell` | players and mobs that cast | resource pools (mana, rage, energy), cooldowns, current cast (transient), whether a cast set Better Combat's disable tag | owner, throttled (players; clients never read a mob's copy) |
| `realmforge:summoned` | `spell` | summoned mobs | the owner's UUID, the id of the spell that brought it and the ticks it has left ([11.3](#113-spell-entities), RLM-818); a conversion copies it | everyone tracking the mob (the owner and the spell: a client's aim passes its own summons over) |
| `realmforge:effect_sources` | `effect` | living entities | who applied each status effect a spell gave the holder: the caster's UUID, the spell's id, the proc origin ([11.4](#114-status-effects), C3c) | not synced (the server reads it) |
| `realmforge:night_vision` | `world` | players | whether Night Vision is switched on (on by default) | not synced (the effect itself is) |
| `realmforge:visited_realms` | `world` | players | the ids of the realms the player has arrived in, so the arrival shows a realm's flavour line once (W2b); copied on death | not synced |
| `realmforge:first_container_items` | `loot` | players | the items a loot container already gave the player because it was their first ([13](#13-items-gear-and-loot), RLM-319); copied on death | not synced |
| `realmforge:instance` | `dungeon` | players | the run's plot, the return point (spike 3) and the game mode to give back when entering switched it to Adventure (W4c) | not synced |
| `realmforge:stat_tracker` | `stats` | players | when the stat modifiers were last recomputed and what a respawn owes the health ([8.2](#82-where-modifiers-come-from)); transient: not saved or copied | not synced |
| `realmforge:in_combat` | `combat` | living entities that dealt or took a hit | the game time of the last hit dealt to, or taken from, another living entity and when its combat ends ([9.4](#94-in-combat), RLM-348); transient: not saved or copied, so a new entity starts out of combat | the owner (the time, for UI that shows it) |
| `realmforge:magic_shield` | `combat` | players (any entity with the stat) | the points left in the magic shield and the tick count from which it refills ([9.1](#91-damage-pipeline)); transient: not saved or copied, so a new player entity starts with a full shield | the owner, points only (the HUD bar) |
| `realmforge:enchantment_protection` | `combat` | players | what the player's protection enchantments block of a hit of each `combat/DamageKind` (`combat/EnchantmentProtection`, RLM-235), which the server works out every half second, as enchantment effects need a server level; transient | the owner (the character sheet's Resistances column, [18](#18-client-code-rendering-gui-input)) |
| `realmforge:pending_refill` | `mob` | mobs leveled as they spawn | a mark: refill the mob's health to its scaled maximum when it joins the level ([14.1](#141-mob-levels)); saved (a chunk-generation spawn waits in the chunk's data), not copied, removed at the join | not synced |

- Values are immutable records with a `Codec` for saving and a `StreamCodec` for syncing, declared with
  `AttachmentType.builder(...).serialize(codec.fieldOf("value")).copyOnDeath().sync(predicate, streamCodec)`:
  NeoForge 26.1 saves an attachment through a `MapCodec`. A change is `player.setData(type, newValue)`; NeoForge
  then sends the update to the players the predicate allows (for example `(holder, to) -> holder == to` for
  owner-only data).
- A synced attachment sends the same data to every player its predicate accepts (NeoForge encodes each update
  once), so data meant for different audiences needs separate attachments.
- Combat state changes too often for that. It is a mutable object synced explicitly with `player.syncData(type)`,
  at most a few times per second or on important changes (cast started, cooldown started). Cooldowns are stored as
  the server game time when they end, so they survive relogging and need no per-tick updates. The current cast is
  transient: the saved `Codec` leaves it out, so neither relogging nor the copy on death brings it back (NeoForge's
  default copy handler round-trips the saved codec), and death cancels it.
- **The predicate filters updates only.** When a player starts tracking an entity, NeoForge (21.1.259 and 26.1.2.116
  alike) sends that
  player every synced attachment on it without asking the predicate (`ServerEntity#sendPairingData` →
  `AttachmentSync.syncInitialEntityAttachments`). The sync handler's `write` is not told the recipient, so no
  handler can filter that first sync either. Other players' clients therefore hold a snapshot of the owner-only
  attachments (`spellbook`, `combat`) that later updates never refresh. Two rules follow:
  - a synced attachment holds nothing that other players' clients must not see; such data stays unsynced and
    reaches its owner through a payload;
  - client code reads owner-only attachments only from the local player, never from another player's entity.
    What clients show about other players (levels, cast bars) comes from attachments synced to every tracker or
    from payloads ([17.2](#172-what-syncs-how)).
- **Saved shapes stay readable.** NeoForge logs an attachment that fails to decode and skips it
  (`AttachmentHolder#deserializeAttachments`), so the next save drops that player's data. From the first
  published version on (not v0.1.0, which is no release,
  [ADR 0086](decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)), a saved `Codec` therefore changes only compatibly: a new field is `optionalFieldOf` with a default,
  and a change that cannot be expressed that way adds a version field and a migration. JUnit keeps a saved sample
  of every published shape and decodes it.
- Computed values (attribute modifiers, spell modifiers) are derived from these attachments and the registries,
  never treated as a source of truth ([8.2](#82-where-modifiers-come-from)).
- **In code (F3):** each owner package declares its attachments in a `<Feature>Attachments` class
  (`stats/StatsAttachments`, `character/CharacterAttachments`, `spell/SpellAttachments`), registered from its
  `<Name>Feature`. The values are `stats/EntityLevel`, `character/CharacterData`, `spell/Spellbook` and
  `spell/CombatState`; owner-only data syncs with `core/Attachments#toOwner`. Races and classes are `ResourceKey`s
  since C1, and spells since C3a-1, which save the same string, so F3's saves stay readable. F3's `realmforge:talents`
  attachment is gone (RLM-628: no talents as of v1.0.0, [12](#12-talents)). A save from before that still loads:
  NeoForge skips its unknown key with one ERROR line ("Encountered unknown or non-serializable data attachment"), reads
  the other attachments, and the next save leaves it out (`PlayerStateGameTests#aSaveWithTheRemovedTalentsLoads`).
  `CombatState` keeps one pool per resource type (`resources`, by the type's id), absent until the type's pool first
  fills ([11.5](#115-resources-cooldowns-modifiers)). Leveling (C2, [10.2](#102-leveling)) caches the level cap there
  for players with a character, and stat points (RLM-196) save the points spent on each primary stat by the stat's id;
  the unspent points are derived, never saved. Every saved field is optional with a default, so an empty save reads as
  the default value.
- `level` is copied on death, and NeoForge copies the same attachments when a mob converts (a zombie drowns,
  `LivingConversionEvent.Post`), so the converted mob keeps its level, and `mob` gives it that level's scaling
  ([14.1](#141-mob-levels)).

## 8. Stats and attributes

### 8.1 The attribute set

- **Vanilla, kept:** max health, armor, armor toughness, attack damage and speed, movement speed, knockback
  resistance, luck and the rest. Since 1.21.2 their ids have no prefixes (`minecraft:max_health`,
  `minecraft:block_interaction_range`; 1.21.1 had `minecraft:generic.max_health`). The server sends a client only
  the attributes marked syncable (`Attribute#isClientSyncable`). Vanilla marks max health, armor, toughness, attack
  speed and movement speed, but not attack damage, so the client sees only its base value. The character sheet draws
  from the player's own attributes, so `CharacterSheetView#syncShownAttributes` marks every vanilla attribute it
  shows as syncable, attack damage included, and Apothic Attributes' Arrow Damage, Draw Speed, Arrow Velocity and
  Healing Received while it is loaded (RLM-235); a GameTest fails if an attribute on the sheet does not sync. It runs at
  common setup (`FMLCommonSetupEvent#enqueueWork`), once every attribute is registered: at mod construction a
  `DeferredHolder` is still unbound.
- **Primary stats (ours, decision D5):** strength (STR), dexterity (DEX), vitality (VIT: health; Stamina is a
  secondary stat of its own, below) and intellect (INT). They are attributes, so gear, buffs
  and passive spells modify them like anything else. They start at 0: race, class, the stat points a player spends
  and gear raise them (C1 and later; levels give stat points, not stats: RLM-196). Luck and defense stay out (D5).
- **Secondary stats (ours):** crit chance (5 % to start with; a player's is a pseudo-random chance, so long runs
  without a crit never happen while the rate stays the stat, RLM-526, [9.1](#91-damage-pipeline)), crit damage
  (+50 %: a crit deals 150 % for melee,
  ranged and spell hits alike, Matěj, 2026-10-19, who first meant it for spells only), dodge chance (Vitality gives it
  to ranged classes only, and M1 has none: [8.3](#83-derived-stats-and-milestones)), Spell Power (points since
  RLM-534, Matěj, 2026-10-30: gear, Intellect and buffs give it flat or in percent, and a magic spell adds its
  coefficient of it, [11.1](#111-model)), and each magic school's power and
  resistance (`fire_power`, `fire_resistance`, ...; F5, the resistances capped at 75 % so nothing becomes immune
  without a tell, research BM-18). Matěj's playtest of F4b and F5 (2026-10-13) set the rest of the list, shown on the
  character sheet before every one of them works. Working in the damage pipeline ([9.1](#91-damage-pipeline);
  RLM-158, RLM-160): armor pierce and armor shred (`armor_pierce` in points, `armor_shred` a share, Apotheosis's
  name for it, RLM-234; both lower the armor a hit meets, never its toughness), lifesteal (a share of a melee or ranged hit's damage healed back), overheal (a
  share of max health that healing past it fills as absorption), spell resistance (a share, added to a magic
  school's resistance, the sum at most 75 %; a mob's stat, no player gets any, RLM-529), health regeneration (points healed every 5 seconds) and magic shield (a
  pool of points that takes damage before health), and the damage type resistances (RLM-233): Physical, Projectile,
  Explosion and Fall Resistance, shares of at most 75 % that lower the hits of a damage type tag (a stat's
  `resists`). Cast time reduction (C3a-2, RLM-210: `spell/Casting#begin` and the spell tooltips) and the XP
  multiplier (100 % by default; C2, RLM-23: `character/Leveling` applies it to character XP) work too. Max mana,
  mana regeneration and cooldown reduction (which replaced haste)
  work since C3a-1 ([11.5](#115-resources-cooldowns-modifiers)).
  Healing power is gone: healing spells scale with Spell Power (their coefficient) and their school's power. Protection pierce, flat and in
  percent, is gone too (Matěj, 2026-10-14: mainly a PvP stat; RLM-159 rejected, RLM-170).
- **Stamina** (`realmforge:stamina`, points, RLM-170 and RLM-171; Matěj, 2026-10-14: "how quickly a player will
  exhaust (= hunger drain) from sprinting, fighting, etc."): each point lowers the food exhaustion the player gains by
  1 %, at most 50 % (first numbers, the stat's `lowers_exhaustion` in `content/stats/stamina.yaml`). Vitality gives
  10 at its 10-point milestone. No vanilla attribute or NeoForge event scales exhaustion, and vanilla adds all of it
  from sprinting, jumping, swimming, attacking, taking damage, mining and the Hunger effect through
  `Player#causeFoodExhaustion`, so `mixin/PlayerExhaustionMixin` scales the amount there by
  `stats/ExhaustionReduction#factor` ([19.3](#193-mixins-and-access-transformers)). Natural regeneration's food cost
  (`FoodData#tick`) stays vanilla's. The rule is generic: any stat in points may set `lowers_exhaustion`, its share
  per point and its cap become `GeneratedStats.LOWER_EXHAUSTION`, and several stats' shares add up, at most all of the
  exhaustion.
- **Defined in `content/stats/`** (F4): each stat's kind (primary or secondary) and its range, in points (a
  `RangedAttribute`) or as a share (`max_percent`: NeoForge's `PercentageAttribute`, holding a fraction). `rf gen`
  writes their registrations into `generated/GeneratedStats` (owned by `stats`), with the description id
  `attribute.realmforge.<id>` and `setSyncable(true)` for all of them, as the character sheet shows them. Each
  stat's `name` is the lang entry of that description id, shown on the character sheet
  ([18](#18-client-code-rendering-gui-input)) and in tooltips.
- `StatsFeature` adds every stat to players in `EntityAttributeModificationEvent`; mobs get the ones they need
  with the features that use them (spell power for casters). Every mob has armor pierce, armor shred and lifesteal at
  0 (`combat/MobCombatStats`, RLM-272; Matěj, 2026-10-29), which its gear and Apotheosis's tier augments raise and the
  damage pipeline reads on any attacker; mob crits wait for their own ticket.
- **NeoForge's attributes** (`NeoForgeMod`: `neoforge:swim_speed`, a share of 100 % shown as Swimming Speed,
  `nametag_distance` and `creative_flight`) are always there with the loader, so content may name them like vanilla's:
  the pipeline adds them to the ID universe (`id_universe.NEOFORGE_ATTRIBUTES`, read from the pinned NeoForge's
  sources). Dexterity gives swimming speed at 10 points.
- NeoForge's boolean `creative_flight` attribute (`NeoForgeMod.CREATIVE_FLIGHT`) is the planned basis for
  Angel Wings-style spells. It is not the basis for flying mounts: a mount is its own entity the player rides
  (RLM-115), and the mount entity itself flies, as a flying vehicle (`Entity#isFlyingVehicle()`) or with no gravity
  while airborne ([Chococraft research, notes for the mount tasks](research/chococraft.md#notes-for-the-mount-tasks)).

### 8.2 Where modifiers come from

**The formula** (Matěj, RLM-170): every value is `(default + flat) × (1 + sum of percents)`. One Attack Damage, +2 and
+1 from two sources and +15 % and +10 % from two more give `(1 + 2 + 1) × 1.25 = 5`. In vanilla terms, a flat bonus
is `add_value` and every percent on a points attribute is `add_multiplied_base`, whose amounts vanilla sums and
multiplies with the base and every `add_value` (`AttributeInstance#calculateValue`). A percent on a share (Crit
Chance, Dodge Chance) is an `add_value` that adds to the share. No stat bonus multiplies the total on its own
(`add_multiplied_total`): validation refuses it in stat rules, races, classes and gear. Status effects may, as they
scale a whole value for a while: a slow, the cast's half speed ([11.2](#112-casting-server-authoritative)), a boss
phase's Cracked Stone. `StatsGameTests#percentBonusesMultiplyTheFlatSum` plays Matěj's example and Strength's bonuses
in the same sums.

An attribute holds at most one modifier per id. Vanilla's equipment code and the `addOrUpdate...` and
`addOrReplace...` methods replace a modifier with the same id; the plain `add...` methods throw. So every id is
unique per source, entry, equipment slot and modifier (`<n>` is the modifier's position in its entry), the way
vanilla armor uses one id per slot. Otherwise two rings with the same affix would count once, and taking one off
would remove both bonuses.

| Source | Applied by | Modifier id | Lifetime |
| --- | --- | --- | --- |
| race and class | `stats/CharacterStats`, from `character`'s `StatSource` (`character/CharacterBonuses`): each modifier's amount, the same at every level | `realmforge:race/<namespace>/<n>/<path>`, `realmforge:class/<namespace>/<n>/<path>` for the race or class `<namespace>:<path>` | saved, recomputed |
| spent stat points | `stats/CharacterStats`, from `character`'s `StatSource` (`character/StatPoints`, [10.2](#102-leveling)): one modifier per primary stat with points, adding them | `realmforge:stat_points/<namespace>/<path>` for the stat `<namespace>:<path>` | saved, recomputed |
| passive spells (RLM-541) | `stats/CharacterStats`, from `spell`'s `StatSource` (`spell/Passives`): each known passive spell's modifiers at its rank, while its weapon condition holds | `realmforge:spell/<namespace>/<n>/<path>` for the passive spell `<namespace>:<path>` | saved, recomputed |
| derived from primary stats | `stats/CharacterStats`, from stat rules ([8.3](#83-derived-stats-and-milestones)) | `realmforge:stat/<rule namespace>/<entry>/<rule path>`: `<entry>` is `<n>` per point, `at_<points>_<n>` per milestone; the rule's path comes last, as only it may contain slashes | saved, recomputed |
| gear with fixed stats | vanilla, from the item's attribute modifiers ([13](#13-items-gear-and-loot)) | `realmforge:gear/<slot>/<n>` (generated: `<slot>` is `mainhand` or the armor slot); a wand's attack damage and speed use vanilla's base ids (`Item.BASE_ATTACK_DAMAGE_ID`, `BASE_ATTACK_SPEED_ID`), as vanilla's weapons, so the tooltip shows them as its base numbers | while equipped |
| affixes and gems (M1) | vanilla slots: `ItemAttributeModifierEvent` adds them to the stack's modifiers; curio slots (rings, trinkets): Curios' own modifier API, because Curios ignores vanilla equipment modifiers in its slots (*verify* when Curios joins, M3 or later, RLM-625) | `realmforge:affix/<affix>/<slot>/<k>/<n>`: `<k>` counts repeats of the same affix or gem on one stack (two sockets with the same gem), and curio slots use their slot id and index as `<slot>` | while equipped |
| netherite upgrades (RLM-566) | `item/NetheriteUpgrades`: `ItemAttributeModifierEvent` adds the bonus of the piece's archetype from the upgrade's registry entry to the stack's modifiers, in the piece's armor slot | `realmforge:netherite_upgrade/<slot>/<n>` | while equipped |
| status effects | vanilla, `MobEffect#addAttributeModifier` | the effect's | while active |
| mob level | `mob`, when the mob gets its level ([14.1](#141-mob-levels)): health and armor (damage multiplies each hit instead) | `realmforge:mob_level/<attribute>` (`max_health`, `armor`) | saved with the mob, reapplied from its level and the current curves when it loads |

"Saved, recomputed" means: `CharacterStats` writes these modifiers as permanent ones and rewrites the whole set
whenever a source changes, and on the player's first tick after login or respawn. `stats/RecomputedModifiers` does
the rewrite for one source: it owns the ids its predicate accepts (stat rules: our `stat/` prefix), removes those it
no longer produces, and replaces only the modifiers whose amount or operation changed. The data stays the source of
truth, so a rebalanced stat rule applies at the next login without migrations. The modifiers are saved rather than
transient because of how vanilla handles health:

- **Loading a player** applies saved modifiers first, then health, and `setHealth` clamps to the max health at that
  moment (`LivingEntity#readAdditionalSaveData`). Transient bonuses would not exist yet, so health would be cut.
- **Gear applies one tick later.** Equipment modifiers are transient and are first applied on the player's first
  tick (`LivingEntity#detectEquipmentUpdates`), and lowering max health clamps health at once
  (`LivingEntity#onAttributeUpdated`). Hence the recompute after login waits for that first tick, so it sees the same
  gear the saved values were computed with. **Max health on gear** (RLM-565): our own gear still never adds
  `minecraft:max_health` (the item schema refuses it; its max health comes from Vitality through the saved derived
  modifiers), but Apotheosis's gear does: its Blessed affix and its Brawler's and Warlord's gems, which Matěj kept
  (2026-10-30, RLM-511). Such a player's saved health is cut at load to the maximum without them, and Apotheosis gives
  it back itself: its `MHFMixinLivingEntity` keeps the saved `Health` when it is above the maximum at load and sets it
  again at the first `detectEquipmentUpdates`, when the gear's modifiers apply, at most the new maximum. Without
  Apotheosis no gear adds max health, so the core mod adds nothing of its own for a login;
  `StatsGameTests#maxHealthFromGearSurvivesRelog` (full, half and without the piece) notices when an Apotheosis update
  drops that fix. Apotheosis's fix only covers a load; a respawn and leaving the End go through the rules below.
- **Respawning:** after a death, vanilla copies only base values and sets health before our modifiers exist
  (`ServerPlayer#restoreFrom`), so refill health to the new maximum after the first-tick recompute. Leaving the End
  (`PlayerEvent.Clone#isWasDeath` is false) is not a death: vanilla copies the permanent modifiers (ours, and
  effects', which `MobEffect#addAttributeModifiers` adds as permanent ones) and the health, but clamps the health
  while transient equipment modifiers are still missing (Apotheosis's gear with max health). So restore the health
  captured in `PlayerEvent.Clone` after the first-tick recompute instead
  (`StatsGameTests#maxHealthFromGearSurvivesRespawnAndLeavingTheEnd`).

**In code (F4):** `CharacterStats` recomputes at the end of a player tick (`PlayerTickEvent.Post`), after vanilla
applied the tick's equipment changes. Every new player entity (a login, a respawn) starts with a fresh
`realmforge:stat_tracker`, a transient attachment that is neither saved, synced nor copied, so its first tick
recomputes and then applies the health rule above. Other recomputes are in [8.3](#83-derived-stats-and-milestones).
A recompute first applies every `stats/StatSource` that a higher feature registered (race and class since C1, spent
stat points since RLM-196), then the stat rules, so a primary stat a race, a class or a spent point raises gives its
derived bonuses in the same recompute. A login brings the player's level up to date but leaves the recompute to the
first tick too, even when the level changed (RLM-202): a recompute inside `PlayerLoggedInEvent` would read the
primary stats without the gear's and lower max health, clamping the health for good.
A GameTest player (`QaPlayers#loginOnPlatform`) is never ticked by its connection, so the tests play a client tick with
`ServerPlayer#doTick` ([20](#20-tests-per-layer)).

### 8.3 Derived stats and milestones

- A `realmforge:stat_rule` entry (`content/stat_rules/`, `stats/StatRule`) says what one primary stat gives:
  per-point modifiers, each with an optional cap on its total (`max_percent: 20`), and milestone bonuses once the
  stat reaches a number of points. Every point counts, fractions included; a per-point total of 0 gives no modifier.
- **Class roles** (RLM-170; Matěj confirmed the proposal on 2026-10-15): a class names its role
  (`role: melee | caster | ranged` on `content/classes/`, `stats/ClassRole`; the Warrior is melee, the Mage a caster,
  and assassins will count as ranged), and a per-point entry or a milestone modifier may name the roles it applies to
  (`roles: [caster]`); one without roles applies to everyone. One rule per primary stat stays, so Dexterity can give
  melee and ranged classes attack speed and casters cooldown reduction from the same points. `stats` asks
  `character` for a player's role through a provider, as for the stat sources: `CharacterStats#rolesBy`, which
  `CharacterFeature` sets to the main class's role. A player without a character gets the role-free entries only. An
  entry keeps its position in the rule whatever the role, so its modifier id (8.2) is the same for every role that
  gets it, and a class change replaces one role's modifiers with the other's at the next recompute. The character
  sheet lists the bonuses of the player's own role ([18](#18-client-code-rendering-gui-input)). A class with two
  roles (a Rogue with half armor, half dodge) is not modelled: one role per class, until such a class exists.
- What the D5 stats give, with Matěj's numbers of RLM-170 in `content/stat_rules/` (the next numbers after F4's,
  not the final ones; he tunes them in playtests):
  - **Strength:** +0.5 attack damage and +0.5 % lifesteal per point; at 10 +10 % crit chance and +10 % crit damage;
    at 25 +25 % attack damage and +5 armor pierce.
  - **Dexterity:** +0.5 % crit chance per point, and +1.5 % attack speed (melee, ranged) or +0.5 % cooldown reduction
    (casters); at 10 +20 % movement and swimming speed; at 25 +10 % crit chance and +20 % attack speed (melee,
    ranged) or +10 % cooldown reduction (casters).
  - **Vitality:** +1 max health and +0.2 health regeneration per point (Matěj, 2026-10-15), and +1 armor (melee), +1
    magic shield (casters) or +1 % dodge chance (ranged), flat, so it counts without gear too (RLM-529: a percent of a
    Mage's magic shield was nothing without a robe); at 10 +10 Stamina and +10 % health regeneration; at 25 +10 % max
    health and +50 % healing received (Apothic Attributes' `healing_received`; it was +20 % spell resistance, now a
    mob's stat alone).
  - **Intellect:** +0.5 Spell Power (points since RLM-534; it was +2 %), +0.4 % cast time reduction and +1 mana
    regeneration per point; at 10 +100 max mana
    and +5 mana regeneration; at 25 +10 % cooldown reduction.
  - **Cast time and cooldown reduction last until level 60** (RLM-769,
    [ADR 0087](decisions/0087-cast-time-and-cooldown-reduction-last-until-level-60.md)): caps of 50 and 75 %, with every
    source sized by their sum over the levels ([design](design/cast-and-cooldown-reduction.md)), which
    `tools/tests/test_cast_and_cooldown_reduction.py` adds up from `content/`.
- `stats/StatRules` is the pure part: the modifiers a stat value gives a role. The pipeline computes the same
  (`StatRuleDef.bonuses_at`), and a GameTest compares the two at sample values, for a player without a character
  and, for a rule with role-bound entries, for every role (`ContentStatGameTests`); `ClassRoleGameTests` gives a
  Warrior and a Mage the same Dexterity and Vitality.
- Recompute when a primary stat may have changed: marked dirty by `LivingEquipmentChangeEvent`,
  `MobEffectEvent.Added`, `MobEffectEvent.Remove`, `MobEffectEvent.Expired` and our own changes
  (`CharacterStats#markDirty`: level, a passive spell learned), plus a cheap check every 10 ticks that compares
  primary values and the level with the last applied snapshot (covers curios, other mods and commands such as
  `/qa level`).
- **Apothic Attributes' stats** (RLM-529, [ADR 0085](decisions/0085-stat-rules-may-name-apothic-attributes-stats.md)):
  a rule may write one that Apotheosis's snapshot names. The core mod runs without that mod, and an unknown id would
  stop the game from loading, so `StatRule`'s codec leaves out a bonus to an attribute whose mod is not loaded, and a
  milestone with nothing left, and logs it. An unknown attribute of a loaded mod is still an error.
- No cycles: rules read primary stats and write only secondary, vanilla or Apothic Attributes' attributes, and each primary stat has at
  most one rule (validation rules). `StatRule`'s codec also refuses a rule from any other data pack that reads no
  primary stat or writes one: a rule raising a primary stat would read its own bonuses back as a changed input at
  the next check and escalate them to the cap. An `add_value` amount on one of our stats is in its unit
  (`amount_percent` for a share, `amount` for points); a vanilla attribute takes either, as the pipeline does not
  catalogue vanilla units (knockback resistance is a fraction). Multiplied operations always take
  `amount_percent`.

### 8.4 Caps

Vanilla caps in 26.1.2 (as in 1.21.1) are armor 30, armor toughness 20, max health 1024, attack damage 2048 and max
absorption 2048, and the vanilla armor formula never blocks more than 80% (`CombatRules.getDamageAfterAbsorb`). The
vision wanted armor, toughness and health far beyond vanilla; for armor and toughness Matěj corrected that on
2026-10-16 (RLM-223): the best reachable armor and toughness is about netherite × 1.5 (30 armor, 18 toughness), and
better armor gets effects instead. The raised armor and toughness caps stay (Matěj, 2026-10-16): the practical
ceiling is the best armor set with the most armor affixes plus armor curios, which nobody reaches, so a hard cap adds
nothing. So:

- `stats/AttributeCaps` raises those five caps to 100,000 (F4c; max absorption with RLM-158, so overheal's
  absorption, a share of max health, follows max health past 2048), on the client and the server alike, as each clamps
  attribute values itself: a limit against broken numbers, not a balance number. It runs as deferred work of mod
  construction (`FMLConstructModEvent#enqueueWork`), which FML runs serially after every mod's constructor (the
  constructors run in parallel), so it never lowers a cap another mod raised further. A `RangedAttribute`'s maximum
  is a private final field, so the mechanism is a mixin accessor with `@Mutable` (`mixin/RangedAttributeAccessor`,
  [19.3](#193-mixins-and-access-transformers)); an access transformer would work too.
- `AttributeCaps.max` reads the cap of any attribute from the attribute itself, and `AttributeCaps.RAISED` lists the
  raised ones. Our own stats take their caps from `content/stats/` (`max`, `max_percent`), so a stat with a hard cap,
  such as tenacity (research SP-12), is a content entry, and code asks `AttributeCaps.max` for its cap.
- Every other cap stays vanilla's, except two of Apothic Attributes' that are capped down so its crit and dodge
  never fire: its crit damage at 1.0 and its dodge chance at 0 ([19.4](#194-optional-integrations)).
- Armor mitigation is vanilla's formula, after our armor pierce and shred ([9.1](#91-damage-pipeline), RLM-223).

## 9. Combat

### 9.1 Damage pipeline

Built in F5 (RLM-21), with armor pierce, lifesteal and overheal (RLM-158) and spell resistance, health regeneration
and the magic shield (RLM-160): `combat/DamagePipeline` on NeoForge's damage events, with every formula in the pure
`combat/DamageCalculator` (JUnit). Logical server only.

1. **Spell schools.** A school (`realmforge:spell_school`, `content/spell_schools/`, owned by `combat`) is a kind of
   damage: `physical` (armor reduces it, it can be dodged) or `magic` (bypasses armor; its spells scale with Spell
   Power, through their coefficient, [11.1](#111-model)). Each
   school is a vanilla damage type `realmforge:<school>` (death messages `death.attack.realmforge.<school>` keep
   working), in `#minecraft:bypasses_cooldown` and `#minecraft:no_knockback`; magic schools are also in
   `#minecraft:bypasses_armor`. **School hits carry no knockback** (RLM-214): vanilla pushes a target away from the
   source on every hit outside `#minecraft:no_knockback`, which would let every bolt, physical ability and
   damage-over-time tick push like a melee hit. A spell pushes only through its `realmforge:knockback` effect (C3a-3,
   RLM-211); melee and projectile hits keep vanilla's knockback. A hit belongs
   to a school when its damage type is the school's (`combat/SpellSchools#of`), so `combat` needs no knowledge of
   spells: the spell engine (C3a), abilities and bosses deal school damage with `SpellSchools#damage(registries,
   school, direct, causing)`, and so does vanilla's `/damage <target> <amount> realmforge:fire by <attacker>`. M1 has
   the Warrior's `physical` and the Mage's `fire`, `frost` and `arcane` (D1); the remaining schools come in M3. A
   spell's crit rules reach the pipeline in `combat/SchoolDamageSource`, a damage source with a `combat/CritRule`
   (C3a-1, `SpellSchools#damage(registries, school, direct, causing, crit)`); its level and scaling are already in
   the amount the spell engine deals ([11.2](#112-casting-server-authoritative)).

   **Other mods' damage type tags** (RLM-549, RLM-537; Matěj, 2026-10-30, RLM-536 decision G4): physical schools
   join NeoForge's common `#neoforge:is_physical` (1.21.1's `#c:is_physical`), which its readers in the pack take for
   a weapon's hit: Apotheosis's physical damage reduction (`DamageReductionAffix.DamageType.PHYSICAL`: Combatant's
   chestplate and leggings bonus, its physical reduction affixes) now lowers Slam and a mob's physical spells such as
   Astone's, and Apothic Attributes' `AttributeEvents#meleeDamageAttributes` adds an attacker's Fire Damage, Cold
   Damage and Current HP Damage attributes to them, as to a melee hit, when the direct attacker is a living entity
   (`AttributesUtil#isPhysicalDamage`: `#neoforge:is_physical` and not `#apothic_attributes:is_non_physical`); its
   lifesteal and overheal read the same check but are ours now and inert ([19.4](#194-optional-integrations)). The
   magic schools stay **out of `#neoforge:is_magic`**: Apotheosis's magic reduction (Verdant Ruin's chestplate bonus,
   `DamageReductionAffix.DamageType.MAGIC`), Mageslayer's heal and its magic arrows read it, and a player's magic
   defense is Magic Protection, Magic Shield, Dodge and health, so nothing of Apotheosis's stacks with Magic Protection
   ([13](#13-items-gear-and-loot)). Instead they join our `#realmforge:is_magic` with vanilla's `magic` and
   `indirect_magic` (not NeoForge's poison, wither, thorns or dragon's breath): the hits Magic Protection lowers.
   `ApotheosisGemGameTests` check both gems.
2. **`CriticalHitEvent`**, for a player's melee attack: a full-strength attack crits on the player's crit chance and
   deals 1 + crit damage, instead of vanilla's jump crit (a jump no longer matters). Vanilla still plays its crit
   sound and particles, and a crit keeps a sword's sweep (vanilla's jump crits never happened on the ground). Our crit
   and dodge are the only ones: Apothic Attributes' never fire ([19.4](#194-optional-integrations)).
   **Ranged hits crit the same way** (RLM-291): `ProjectileImpactEvent`, as its last listener, marks a player's
   projectile at full strength, the counterpart of a full-strength swing: an arrow vanilla made a crit arrow (a fully
   drawn bow, a player's crossbow, whose bolts always are) and a thrown trident (always fully charged). The arrow
   stops being a crit arrow before it hurts anything, so vanilla's random crit-arrow bonus (up to half the hit again)
   never stacks with ours; its crit trail still shows in flight, and the mark keeps a piercing arrow's later targets
   counted. A marked projectile's hit rolls its shooter's crit chance in step 3. Mobs' projectiles never crit, like
   mobs' melee.
3. **`LivingIncomingDamageEvent`**, before mitigation:
   - **Dodge** (the defender's dodge chance) cancels a melee hit, a projectile or a physical school hit from an
     attacker; magic, explosions and damage from the world cannot be dodged. Cancelling stops a hit cleanly since
     NeoForge 26.1 (below), and `CombatEvent.Dodge` reports it.
   - **Damage type resistances** (RLM-233; Matěj, 2026-10-16: Apotheosis's reduction affixes must work against every
     source, ours and other mods' too), right after the dodge, so a raised weapon and the hurt cooldown judge the same
     amount: a stat with `resists` (`content/stats/`, `GeneratedStats.DAMAGE_RESISTANCES`,
     `stats/DamageTypeResistance`) lowers every hit whose damage type is in its tag by its share, through
     `setAmount`: Physical Resistance `#realmforge:is_physical` (vanilla's mob and player melee, a bee's sting, a spear
     or mace hit, every projectile, and every physical school, which `rf gen` adds to the tag with the schools),
     Projectile Resistance `#minecraft:is_projectile`, Explosion Resistance `#minecraft:is_explosion` and Fall
     Resistance `#minecraft:is_fall`. NeoForge's `#neoforge:is_physical` is broader (falls, cactus, suffocation), so
     it is not used. Each is at most 75 %; several on one hit multiply, and their whole stops at 75 % too
     (`DamageCalculator#damageTypeResistance`: an arrow against 30 % physical and 50 % projectile keeps 35 %). On a
     school hit they multiply with the school's resistance; a magic school is in none of the tags, so a player's magic
     defense stays Magic Protection, the magic shield and health (Spell Resistance is a mob's stat, RLM-529). Mobs
     have none of these stats. Apotheosis's Blast-Forged, Blockading, Deflective and Feathery give them
     ([19.4](#194-optional-integrations)).
   - **A raised two-handed weapon** blocks a hit on a player after the damage type resistances: in full in the first
     half second after raising it (the event is cancelled), by half after that, before armor and the school
     resistances ([9.3](#93-blocking-with-two-handed-weapons)), unless the hurt cooldown drops the hit anyway
     (step 4).
   - **A ranged crit:** a projectile hit marked in step 2 crits on its shooter's crit chance and deals 1 + crit
     damage (150 % by default, as for melee and spells; Matěj, 2026-10-19), through `setAmount`, with the crit combat
     text.
   - **A school hit** gets the attacker side, damage × (1 + the school's power stat + the hit's passives), then the
     crit roll (crit chance and crit damage, as in melee, or the spell's crit rule: no crit at all, a bonus
     chance, its own multiplier; Matěj, 2026-10-15), then the defender's resistance: × (1 −
     resistance), through `setAmount`. The resistance is the defender's resistance to the school, plus its spell
     resistance when the school is magic, at most 75 % together (`DamageCalculator.RESISTANCE_CAP`, research BM-18);
     a physical school hit meets no spell resistance. A magic hit ignores its spell penetration's share of the capped
     resistance (`DamageCalculator#penetrated`): the attacker's Spell Penetration (`realmforge:spell_penetration`, at
     most 50 %; Matěj, 2026-10-30, RLM-535) plus the spell penetration its spell's damage effect may carry (C4, Arcane
     Missiles), at most 100 % together (`DamageCalculator#penetration`). A physical hit meets its whole resistance.
     Players have no resistances (mob-only stats, RLM-233), so it only ever cuts a mob's or a boss's.
     **Spell Power is no multiplier here** (scaling system C, Matěj, 2026-10-30, RLM-534): a spell adds its
     coefficient of the caster's Spell Power to its damage before the hit ([11.1](#111-model)), so a raw school hit
     (`/damage`, a trap) gets none. The hit's passives are the share its caster's passive spells add to it (RLM-541:
     Improved Frostbolt), carried on its `HitBonus` with the armor shred and penetration; a passive spell's crit chance
     against the target (Shatter on a Frozen one) is in the hit's crit rule already.
   - **Crit overflow** (C4, RLM-392): a crit chance above 100 % (Reckless Strike's bonus can take it there) turns
     into crit damage 1:1, every 1 % above 100 % adding 1 % crit damage (`DamageCalculator#critMultiplier`), for
     melee, ranged and school hits alike. Passive spells act through those attributes or are already part of
     the spell's damage ([11.5](#115-resources-cooldowns-modifiers)).
   - **A player's crit is pseudo-random** (Matěj, 2026-10-30, RLM-526): bad-luck protection by Dota 2's
     pseudo-random distribution (`combat/CritDistribution`). The N-th roll since the player's last crit succeeds with
     C × N, a crit starts the count again, and C is worked out from the crit chance P by bisection on the long-run
     rate, so the rate stays P (C is cached per 0.1 % of chance): at 30 % (C = 0.1189) the 9th roll always crits,
     and 7 misses in a row fall from 8.2 % to 0.44 %. Why: with plain rolls Matěj missed 7 crits in a row at 30 %,
     which happens about once in 12 such streaks; League of Legends hides its own version, Dota's is documented.
     Each player has two counts (`combat/CritCounters`, the transient attachment `realmforge:crit_counters`), one
     for weapon attacks (the melee crit of step 2, the ranged crit) and one for spells (school hits and heals), not
     one per target. A login or a respawn starts both again (the attachment is neither saved nor copied), a changed
     crit chance keeps the count and uses its own C, and a roll at 0 % (a hit that cannot crit, a damage-over-time
     tick) counts nothing. Mobs roll plain chance: a spell's hit or heal takes how to roll
     (`DamageCalculator.CritRoll`). Nothing else rolls a crit for a player: vanilla's jump crit and crit arrow are
     replaced (step 2), and Apothic Attributes' crit never fires ([19.4](#194-optional-integrations)).
   - **The armor formula is vanilla's** (`CombatRules.getDamageAfterAbsorb`, Matěj, 2026-10-16, RLM-223), applied
     after our armor pierce through `addReductionModifier(DamageContainer.Reduction.ARMOR, ...)`. The armor a hit
     meets is the defender's armor (whole points, as vanilla's `getArmorValue`) less the attacker's flat armor
     pierce, then less its armor shred share of the rest, never below 0; armor toughness is never pierced and keeps
     its vanilla role. With D the hit's damage: effective armor = clamp(armor − D / (2 + toughness / 4), armor / 5,
     20), and the hit loses effective / 25 of its damage, then vanilla's armor-effectiveness enchantment hook
     (Breach) adjusts that share. So armor counts most against small hits and toughness against big ones, at most
     80 % blocked; the attacker's level reaches armor only through its hit size (mob damage grows with level,
     [14.1](#141-mob-levels)). Armor pierce and shred act on every hit armor meets from that attacker: melee,
     projectiles (their shooter's) and physical school hits. A spell's damage effect may add armor shred to its own
     hit (C4, Slam), on top of the attacker's and at most 100 % together; `combat/HitBonus` carries it, with the
     spell penetration above, on the hit's `SchoolDamageSource`. NeoForge runs that reduction for every hit, so the
     formula keeps vanilla's (zero) reduction for damage in `#minecraft:bypasses_armor`. Vanilla still wears the
     armor down. The formula is ours in code (`DamageCalculator#armorReduction`, JUnit-checked against vanilla's), so
     a mod that replaces `CombatRules` (Apothic Attributes, whose armor and protection formulas the pack sets to
     vanilla's anyway, [19.4](#194-optional-integrations)) does not change it
     ([ADR 0033](decisions/0033-vanilla-armor-formula-amends-our-own.md)).
   - **The magic shield** joins the absorption reduction
     (`addReductionModifier(DamageContainer.Reduction.ABSORPTION, ...)`) of a defender that has the stat or points
     left (step 5). A status effect that raises the stat (Ice Barrier, C4) fills the points it adds at once
     (`MagicShields#onEffectAdded`), so it shields in the middle of a fight; they go when it ends.
4. **Vanilla's hurt cooldown** comes next. Within 10 ticks of the previous hit, a hit that is not bigger than the
   previous one is dropped without any further event, and a bigger one deals only the difference; a hit outside
   that window starts a new one. School hits bypass it (the tag), so spells, damage over time and abilities always
   land. A bypassing hit takes vanilla's `else` branch of `LivingEntity#hurtServer`, which grants new invulnerability
   ticks and sets the protected `lastHurt`, the amount later hits in the window are measured against. Left alone,
   a DoT tick of 1 would let a second zombie's melee hit for 6 land as 5 instead of 0, and a spell hit for 20 would
   swallow a melee hit for 8. **F5 keeps school hits out of the window entirely:** a school hit keeps the
   defender's invulnerable time (`setInvulnerabilityTicks(max(1, invulnerableTime))`: NeoForge refuses 0, and 1
   opens no window) and restores `lastHurt` after the hit, through an access transformer on `LivingEntity#lastHurt`
   ([19.3](#193-mixins-and-access-transformers)). Melee hits in an open window are therefore compared with the
   previous melee hit, as in vanilla. `CombatGameTests` measures it: melee 6, a fire tick of 1, then melee 6 again
   deals 0 (it would deal 5 without the restore); and a fire hit right after a melee hit lands in full.
   **A player's damage never loses anything to the window either** (RLM-311,
   [ADR 0049](decisions/0049-player-hits-bypass-the-hurt-cooldown-in-our-pipeline.md); Matěj: attack speed 3 and more
   will be reachable, a hit every 6 to 7 ticks). A projectile whose causing entity is a player, or a player's melee hit
   at full attack strength (above 0.9, the strength a crit needs; RLM-386,
   [ADR 0051](decisions/0051-player-melee-passes-the-hurt-cooldown-only-at-full-strength.md)), that is no school hit,
   lowers the defender's invulnerable time to 10 in step 3 when it is above, so vanilla deals it in full and opens a
   new window, exactly as for a damage type in `#minecraft:bypasses_cooldown` (`DamagePipeline#landsThroughCooldown`).
   NeoForge resets the attack strength only at the end of `Player#attack`, so it is still the swing's there. A weaker
   melee hit meets the window as in vanilla: no bigger than the window's `lastHurt` it is dropped, a bigger one deals
   the difference, so spam-clicking an item without Better Combat attributes (about 10 weak hits a second, each a
   fifth of a full one) deals no more than timed hits. All three arrows of a Multishot volley still land in full
   (Matěj, 2026-10-23). The tag cannot do it: arrows have one damage type whoever shoots them, and a skeleton's must
   still meet a player's window. Better Combat already does the same for its swings (`allow_fast_attacks` sets the
   target's invulnerable time to 0); this covers arrows, tridents and full-strength attacks without a Better Combat
   weapon. Mobs' and the world's hits keep vanilla's window, on players too: lava, fire, cactus and a crowd of mobs
   hurt a player at most every 10 ticks. Iron's RPG Tweaks, which 0044 first chose for this, cancels a hit of a damage
   type that hurt the same entity the tick before, a second player's hit and our school hits included, so it is not in
   the pack. `HurtCooldownGameTests` measures it: two full-strength melee hits 6 ticks apart and a player's arrows in
   the window land in full, a weak melee hit right after a full one deals nothing (or, from a stronger weapon, only its
   difference) while a full-strength one in the same window lands in full, a skeleton's arrow deals only its difference,
   and lava, fire, cactus and five zombies land a full hit at most every 10 ticks. `DamagePipeline#droppedByCooldown`
   tells the other rules which hits the window drops anyway (a raised weapon ignores them,
   [9.3](#93-blocking-with-two-handed-weapons)).
5. The reductions apply: armor (our formula), enchantments, effects. **`LivingDamageEvent.Pre`** sees the damage
   before absorption hearts take their share. Then absorption hearts take what they can, the **magic shield** takes
   what they left, up to its points (`combat/MagicShields`), and health takes the rest. The shield acts in the
   absorption reduction, after `Pre`, so the hit's inflicted damage (what the combat text shows and what the hurt
   cooldown measures the next hit against, `lastHurt`) stays the whole hit. NeoForge subtracts the whole absorption
   reduction from the absorption hearts, which is right because the shield only takes something once they are
   empty.
6. **`LivingDamageEvent.Post`** puts both sides in combat ([9.4](#94-in-combat), as a dodge and a full block in
   step 3 do) and reports what was dealt: `combat` posts `CombatEvent.Hit` (school, crit, the original damage, what armor
   blocked, the damage dealt and taken from health) for higher features (procs since C3a, threat later, the QA mod's
   combat log), and sends the combat text (`combat/net/CombatTextPayload`) to the player who dealt the hit
   ([18](#18-client-code-rendering-gui-input)). A tick of a damaging effect has no attacker:
   `combat/DamageOverTime` remembers the player who applied each poison or wither (from `MobEffectEvent.Added`'s
   source: the player, or the owner of the splash potion, tipped arrow or lingering cloud; the latest application
   decides, and the entry goes when the effect ends or is removed), and the tick's number goes to that player in the
   effect's colour, dark green for poison and ash grey for wither (RLM-186). Our own status effects (C3c) need no
   entry there: their ticks are school hits from their caster ([11.4](#114-status-effects)), so the caster sees them
   in the school's colour, as any school hit. The player who took it gets no number, the
   health bar shows the damage, but the direction it came from (`combat/net/HitDirectionPayload`), as for a dodge,
   which also shows "Miss!" to both players. A melee or ranged hit (`DamagePipeline#meleeOrRanged`: a mob or player
   attack, or a projectile, from an attacker; never a school hit or an explosion) then heals its attacker by the
   attacker's **lifesteal** share of the inflicted damage, which counts what absorption hearts and the magic shield
   took (Matěj, 2026-10-14: melee and ranged hits only, never spells).
7. **`LivingHealEvent`**, the last listener: **overheal** turns the part of a heal beyond max health into absorption
   (below), and the combat text shows the health the heal restores to the players near the healed entity, from half
   a point up (Matěj, 2026-10-13).

**Overheal** (`combat/Overheal`): healing beyond max health becomes absorption, up to the overheal share of max
health. Vanilla clamps absorption to `minecraft:max_absorption` (a golden apple's Absorption effect adds a modifier
to it), so overheal makes room with a transient modifier `realmforge:overheal` of the same size. **It does not decay
gradually; it expires** 10 seconds after the last heal that overflowed, like WotLK's absorb shields (Divine Aegis,
Val'anyr's Protection of Ancient Kings), so it cannot be stocked up out of combat and carried into a fight, while
steady healing in a fight (lifesteal) keeps it up. **Overheal and other absorption (a golden apple's) stack**, each
within its own cap, and damage eats the overheal first: each server tick, what the absorption lost since the last look
comes off the overheal first, and its modifier shrinks with it. A drop that the other absorption's cap explains is not
damage: when the Absorption effect ends (or milk clears it), vanilla clamps the absorption to what is left of the
maximum, the overheal's share, and the overheal stays. When an Absorption effect starts while overhealed, vanilla
raises the absorption only to the effect's amount (`AbsorptionMobEffect#onEffectStarted`, after
`MobEffectEvent.Added`), so the next server tick puts the overheal back on top: 5 overheal and an apple's 4 make 9,
and the apple's 4 are left when the overheal expires (RLM-195). Its state is per entity and transient (maps with weak
keys, checked each server tick); a player who logs in has absorption above the maximum clamped away, since the
modifier is not saved. Passive health regeneration never overheals.

**Health regeneration** (`combat/HealthRegeneration`): a player with X health regeneration heals X health every 5
seconds (X/2 hearts), WotLK's "health per 5" (Matěj, 2026-10-15, RLM-170: every second, his first rule of
2026-10-14, was too strong), on top of vanilla's food regeneration, never beyond max health. It runs on the player's
tick and spreads the points evenly: a tenth of them every 10 ticks (half a second) of its tick count, so 10 health
regeneration heals 1 every half second (RLM-531). It is no heal: it sets the health itself, without `LivingHealEvent`,
so Healing Received, which Vitality raises too, never multiplies it (Matěj, 2026-12-30: both together would be too
strong), and it shows no combat text. Food regeneration is a heal and takes Healing Received. Mana regeneration is per
second instead ([11.5](#115-resources-cooldowns-modifiers)).

**Magic shield** (`combat/MagicShields`; Matěj, 2026-10-13: "a secondary healthbar, that is hit first, and only
when empty the player begin to lose health; mainly for casters"): a pool of up to the magic shield stat's points in
the transient `realmforge:magic_shield` attachment ([7](#7-player-state)). It takes damage after absorption hearts
and before health (step 5), and refills to full, all at once, 10 seconds (`MagicShields.REFILL_DELAY_TICKS`) after
the last damage the player took, any damage, even with the pool empty (Matěj's playtest, 2026-10-14); a new player
entity starts full. The pool syncs to its owner on every change, and `client/hud/MagicShieldHud` draws it as a
translucent bar over the bottom row of hearts, a new colour every 10 points ([18](#18-client-code-rendering-gui-input)).
Like absorption hearts, it takes any damage that reaches health (falls, drowning, starvation included). A hit may
drain more of it than it takes of the hit (RLM-580, Astone): the attacker's `realmforge:magic_shield_damage`, a stat
only mobs' data set (hidden on the character sheet), plus its spell's own (`DamageEffect`'s `magic_shield_damage`, in
the `HitBonus`) is the bonus; the shield loses the damage left × (1 + bonus), up to its points, and takes that loss
÷ (1 + bonus) of the hit, so health gets the rest (`DamageCalculator#shieldDrained`, `#shieldAbsorbs`). Astone and the
Illusioner's bolt (50 %, RLM-827) have one. When more enemies turn out to need it, the magic shield itself is lowered
instead and every such bonus is removed (Matěj, 2027-01-01).

`DamageCalculatorTest` covers the formulas, the armor formula against vanilla's `CombatRules` over a grid of damage,
armor and toughness; `DamageTypeResistanceGameTests` plays each damage type resistance against a vanilla source (a
zombie's melee hit, a thrown projectile, an explosion, a fall) and Physical Resistance against our physical school,
their multiplying and cap, and hits outside each tag left alone; `CombatStatGameTests` plays each stat in a world:
armor pierce and shred against a training dummy with 15 armor, spell resistance and its cap on a pillager, and a
fake player for lifesteal (melee and a thrown hit heal, a fire hit does not), overheal (its cap, its expiry, damage
taking it before a golden apple's
absorption, the overheal kept when the Absorption effect ends, an apple eaten while overhealed), health regeneration
(its schedule, no overheal) and the magic shield (before health, after absorption hearts, `lastHurt` kept, the
refill).

What one hit learns in an earlier event and needs in a later one (whether a melee hit crit, whether a player's
projectile comes from a full draw, a school hit's `lastHurt`) waits in `combat/HitTracker`, per defender and matched
by the damage source (a projectile's mark per projectile), because a hit the hurt cooldown drops never reaches `Post`
and one hit's events can nest inside another's. `CombatGameTests` shoots arrows and a trident at a training dummy:
a full draw crits at 100 % crit chance and never gets vanilla's bonus at 0 %, and a weak draw never crits.

**Cancelling `LivingIncomingDamageEvent` stops a hit cleanly since NeoForge 26.1.** `LivingEntity#hurtServer`
pushes a `DamageContainer` onto the defender's `damageContainers` stack, posts the event, and pops the container again
when the event is cancelled (checked in 26.1.2.116). NeoForge 21.1.259 returned without popping it, so on 1.21.1 every
cancel left a container on the defender; that is why this section used to forbid cancelling. A dodge cancels the
event; `CombatGameTests` shows that twenty dodged hits leave the stack empty.

The Python balance simulation (M3) will use the same formulas; one JSON file of inputs and expected outputs, read by
both pytest and JUnit, will keep the two implementations equal.

### 9.2 Better Combat

Taken unchanged ([ADR 0004](decisions/0004-build-rpg-systems-in-house.md)); the core mod compiles against the pack's
build only to read which weapons are two-handed ([9.3](#93-blocking-with-two-handed-weapons)). Our
weapons get Better Combat weapon attribute files generated from item YAML:
`data/realmforge/weapon_attributes/<item>.json` with `"parent": "bettercombat:<preset>"`, the preset of the item's
`gear.weapon_type` (RLM-617: `katana`, `hammer`, `rapier`; `schema/item.py` `WEAPON_TYPES`). Without a file Better
Combat guesses a preset from the item's id (`config/bettercombat/fallback_compatibility.json`), which reads "hammer"
as its one-handed mace, so every weapon of ours gets its file. Better Combat adds a preset's `range_bonus` only to an
item without a range attribute of its own (`EntityAttributeHelper#itemHasRangeAttribute`), and reads the attack range
from `minecraft:entity_interaction_range`: a weapon's reach is therefore a modifier of that attribute in its `gear`
(the Katana's +0.5), which vanilla and our melee spells read too.

Casting and Better Combat ([ADR 0020](decisions/0020-cast-animations-and-melee-while-casting.md), spike 4):

- **Animations:** both use Player Animation Library (PAL), a required client-side dependency of the core mod. Our
  cast layer sits
  at priority 3000, above Better Combat's attack layer (2000) and idle poses (1 to 4), and animates only the body
  parts a cast needs ([11.6](#116-client-side)).
- **No melee while casting:** during a cast-time or channelled spell the server cancels `AttackEntityEvent` (every
  melee hit, Better Combat's included, goes through `Player#attack`) and sets Better Combat's entity tag
  `bettercombat_disabled`, which stops its swings and cancels the one in progress; the client cancels the attack
  key. The `combat` attachment records that a cast set the tag, so an operator's own tag survives and a login
  removes one a crash left behind. A cast cancels a swing; an attack does not interrupt a cast. **In code (C3a-2):**
  `spell/Casting` cancels the event and sets, records (`CombatState#setBetterCombatTag`, saved) and removes the tag;
  `client/spell/ClientCasts` cancels the attack key, swing included, while the local player casts. A mob attacks
  only when its AI says so, so W3's goal library keeps a casting mob from attacking (C3a-4 left it there).
- **No drawn bow while casting** (RLM-805): a cast-time or channelled spell of a player stops the draw of an item of
  `#realmforge:ranged_weapons` when it begins, without a shot, and `Casting#onUseStart` cancels
  `LivingEntityUseItemEvent.Start` for one until the cast ends, on the server and, from the synced `combat` attachment,
  on the player's own client (`Casting#blocksDraw`). Vanilla draws again by itself while the use key is held. A draw
  the client began before it heard of the cast, which the server refused, stops with the `CastStartedPayload`
  (`client/spell/ClientCasts`). Swings and instant spells leave the draw alone, and so does a cast every other item
  (food, a raised two-handed weapon); a loaded crossbow still shoots, as that is no draw.
- **No melee during an instant spell's animation either** (RLM-641,
  [ADR 0073](decisions/0073-spell-visuals-are-reusable-parts-in-data.md) decision 8, which amends ADR 0020's
  "instant spells have no such window"; Matěj, 2026-10-29): for the half second a player's instant spell plays its
  push ([11.2](#112-casting-server-authoritative)), the same three parts hold. The `combat` attachment keeps the
  window (`CombatState#meleeBlockedUntil`, a game time; transient, synced to the owner), `Casting#onAttack` cancels
  `AttackEntityEvent` while it is open, the spell sets `bettercombat_disabled` and the server tick after the
  window's end removes it (unless a cast runs by then, whose end removes it; a logout or a death ends the window at
  once), and `ClientCasts` cancels the attack key while `Casting#meleeBlocked` says so, read from the synced
  attachment, since the push is no cast in the client's store. So a held attack key neither swings nor breaks a
  block during the push.

### 9.3 Blocking with two-handed weapons

Built for RLM-297 (Matěj, 2026-10-20 and 2026-10-22). A player holding a two-handed weapon blocks by holding right
click, as with a shield. **Sword Blocking Mechanics** raises the weapon: its use action (holding right click keeps the
item in use), its first- and third-person poses and animations, for the items in its tag
`swordblockingmechanics:can_perform_sword_blocking` (`combat/WeaponBlocks#RAISABLE`). The pack's config switches its
own parry and damage reduction off (pack README, "Configuration"), and **`combat/WeaponBlocks` decides what a block
does**, in step 3 of the pipeline ([9.1](#91-damage-pipeline)), after the dodge:

- a hit from the arc in front of the player within the first `fullBlockTicks` after raising the weapon is blocked in
  full (the event is cancelled); a later one loses `blockedShare` of what the damage type resistances left of it
  through `setAmount`, before armor and the school resistances take their share of the rest, and still reports
  `CombatEvent.Hit` and its combat text with what it dealt. The time since raising comes from the use duration Sword
  Blocking Mechanics gives the raise (`LivingEntityUseItemEvent.Start`, read last) less the ticks remaining:
  `LivingEntity#getTicksUsingItem` reads the item's own duration, 0;
- after any blocked hit the weapon goes on its cooldown at once and goes down at the end of the server tick;
- the weapon goes on its cooldown whenever it goes down, by hand (`LivingEntityUseItemEvent.Stop`, at once) or by
  switching items (the player's tick), so a new block always starts after it and spamming right click never chains
  full blocks. The cooldown is vanilla's item cooldown: it shows on the hotbar, and vanilla refuses the right click
  on the client and the server while it runs;
- like the mod, a raised weapon never blocks damage that bypasses armor or has no source position (magic, falls,
  drowning), nor a piercing arrow;
- **it never spends itself on a hit the hurt cooldown drops anyway** (RLM-387): `LivingIncomingDamageEvent` comes
  before vanilla's window check, so a hit no bigger than the player's open window's `lastHurt`, which neither
  bypasses nor lands through the window ([9.1](#91-damage-pipeline), step 4: `DamagePipeline#droppedByCooldown`),
  is left to the window: no block sound, no cooldown, the weapon stays raised for the next real hit. Without this, a
  second zombie's equal hit right after a first one lowered the weapon and the first zombie's next swing landed in
  full. The hit it judges is the one after the damage type resistances, as the `lastHurt` the window keeps is: a
  player with Physical Resistance would otherwise spend the weapon on a hit the window then drops.

The numbers are in the common config (`combat/CombatConfig`, [19.2](#192-configuration)) for Matěj to tune in
playtests: the full block 0.5 s, the share 50 %, the cooldown 1 s, the arc 180° (the front half). A player's passive
spells may shorten the cooldown (RLM-541: Two-Handed Specialization's 0.25 s at rank 3): `spell` hands
`WeaponBlocks#cooldownTicks` the reduction through a provider (`cooldownReductionBy`), never below 0. Apotheosis's shield
affixes (Retreating, Psychic, ...) neither roll on these weapons, which are no shields, nor fire on their blocks: they
listen to `LivingShieldBlockEvent`, which only vanilla's shield-style blocking (`minecraft:blocks_attacks`) posts.

**Which weapons are raised:** every weapon Better Combat calls two-handed (`two_handed` in its weapon attributes, from
the weapon's own file or Better Combat's fallback by item id) whose right click does nothing else (its use animation
is `NONE`): a spear keeps its charge (Matěj, 2026-10-22), a bow its draw. Better Combat decides this at run time, after
the tags have loaded, so `compat/bettercombat/TwoHandedWeapons` binds the tag into the items' holders then
(`Holder.Reference#bindTags`, through an access transformer, [19.3](#193-mixins-and-access-transformers)): on the
server when it starts (Better Combat loads its weapons as it is about to start) and after every reload of the data
(`DefaultDataComponentsBoundEvent`: a reload binds the items' tags, then their default components, which a stack
needs). A client of another server (`client/compat/bettercombat/TwoHandedWeaponsClient`) binds it when its
configuration binds the components (the same event), when it joins, and after every tag update its server sends
(`TagsUpdatedEvent.ClientPacketReceived`): a `/reload` there sends the server's tags, which replace the items' own
without this binding, and posts no `DefaultDataComponentsBoundEvent` on the client. `ItemStack#is` reads the holder's
own set of tags; the tag's list of items, which the core mod's data replaces with an empty one (Sword Blocking
Mechanics' default is every sword), stays empty. The server logs the raised weapons when it starts. Our Katanas and Hammers are two-handed by their presets
(RLM-617), so they are raised, and vanilla's spears are two-handed but keep their charge; the QA mod's
`realmforge_qa:test_greatsword` is one too (Better Combat's fallback reads it as a claymore). A Better Combat preset set
on a single stack does not count, since the tag is per item. The same binding fills `#realmforge:two_handed_weapons`
with every weapon Better Combat calls two-handed, spears included (RLM-541): Two-Handed Specialization applies
while one is in the main hand. It is not `#realmforge:two_handed`, our two-handed gear (wands), which locks shields.

`WeaponBlocksTest` covers the amounts and the arc; `WeaponBlockGameTests` raises the test greatsword at a zombie's
hits: in full within 0.5 s, half after it, the cooldown after a block and after lowering it by hand, no block from
behind, of magic or with a one-handed sword, no reaction (no sound, no cooldown, still raised) to a hit the window
drops while the next bigger one is still blocked, the tag's members, and the client's rebind after its server's tag
update.

### 9.4 In combat

Built for RLM-348 (Matěj, 2026-10-21 and 2026-10-22), WoW's rule: **a player or mob is in combat for 10 s after the
last hit it dealt to, or took from, another living entity**, melee, projectiles and school hits (spells, our damage
over time) alike, and a dodged hit or one a raised weapon blocked in full too. Damage from the world (falls, fire,
lava, drowning, a vanilla poison tick) has no attacker, so it never starts or extends combat. `combat/InCombat` is the
one state every rule reads, instead of a timer of its own:

- **The API:** `InCombat#isInCombat(entity)`, `InCombat#ticksLeft(entity)` (game ticks until it is out of combat) and
  `InCombat#ticksSinceLastHit(entity)`. On the server for any living entity; on a client for the local player only.
- **The state:** the transient `realmforge:in_combat` attachment ([7](#7-player-state)), a `combat/CombatTime` with
  the game time of the last hit and the game time its combat ends, synced to the owner, so the client's UI can show
  it; neither saved nor copied, so a new entity (a login, a respawn) starts out of combat. The game time is the
  server's one clock, the same in every dimension. The damage pipeline marks both sides of each hit
  (`InCombat#mark`, from `LivingDamageEvent.Post`, a dodge and a full block): a hit's causing entity (a projectile's
  shooter, a spell's caster), never the defender itself; once per tick, since a sweep or a volley hits many times in
  one.
- **The window** is the common config's `combat.inCombatSeconds`, 10 by default (`combat/CombatConfig`,
  [19.2](#192-configuration)); a hit's combat ends at its time plus the window as it was then.
- **Its users:** rage decays once its holder is out of combat ([11.5](#115-resources-cooldowns-modifiers), RLM-594),
  so the two never disagree about the fight; every scroll (`character/Scrolls`, [10.2](#102-leveling)) refuses to start in
  combat, is kept and says "You can't use this in combat." (`message.realmforge.cannot_use_in_combat`), on both sides,
  so the client swings no arm, and a hit dealt or taken during its 3 s charge stops the charge. The Scroll of Oblivion
  (RLM-196) is the first; the Scroll of Respec (RLM-226) and the Scroll of Rebirth (RLM-228) refuse the same way, and
  later features (boss arena exits, return scrolls, the open-world dungeon mobs held in combat of RLM-305) read it too.

`InCombatGameTests` covers it: a mob's hit and a player's hit put both sides in combat, 9 s after the last hit they
are still in it and 11 s after they are out, a dodged hit counts, falls, lava, fire and drowning do not, the Scroll
of Oblivion fails and is kept in combat and works after a full charge once the window has passed, and a hit or letting
go of right click stops its charge.

### 9.5 Auto Shoot

Built for RLM-496 (Matěj, 2026-10-29): **with the client option Auto Shoot on (the default), holding right click with
a bow fires it at full draw and draws it again, and a crossbow loads, fires and loads again**, for as long as the
button is held and there is ammunition. Letting go early still fires a weaker shot, as in vanilla; with the option
off nothing changes.

- **The rule** (`combat/AutoShoot`): an item is a bow or a crossbow when it is a `ProjectileWeaponItem` with the bow's
  or the crossbow's use animation, so other mods' bows and crossbows count; the trident and throwables do not. A bow
  is released after `BOW_RELEASE_TICKS`, one tick past vanilla's full draw (20 ticks, power 1, the crit arrow that
  `HitTracker` reads): the server counts the draw from the moment the client's use packet reaches it and the
  release packet takes as long, so it counts about the client's ticks, and the extra tick keeps a release that lands
  a tick early at full draw. A crossbow is released once it holds its projectiles (`CrossbowItem#isCharged`), which
  the server sets when loading ends and syncs to the client, so its own charge time (Quick Charge included) decides.
- **The client** (`client/input/AutoShootInput`, every client tick) releases the item in use through the game mode,
  as letting go would, while the option is on and the use key is held. Vanilla's own repeat of a held use key
  (`Minecraft#handleKeybinds`, every 4 ticks while nothing is in use) then draws the bow again, or fires the loaded
  crossbow and loads it again. Nothing on the server changes: no payload, no new rule there.

`AutoShootTest` (JUnit) covers the release rule, and `AutoShootGameTests` the items it counts and that its bow release
fires a crit arrow even a tick early, while a tick short of full draw does not. Holding the button needs a client:
the playtest covers it.

## 10. Character: races, classes, leveling

### 10.1 Races and classes

- **Creation:** while a player's `character` attachment has no race, the client shows the character creation screen,
  which only creating a character closes (Esc opens the pause menu, and creation returns after it).
  `CreateCharacterPayload(race, class)` → the server checks the combination and that no character exists yet → sets
  the attachment, gives the starting kit, recomputes stats.
- **The server enforces creation too:** a client that skips the screen gains nothing. Until the character exists,
  the server refuses the player's gameplay payloads (casting, spell bar, stat points) and awards no character XP, and
  every system that reads race or class handles a missing character instead of assuming one.
- **A race** gives base modifiers, innate spells, optionally a size (`generic.scale`), and the allowed classes.
- **Racial abilities** (Matěj, 2026-10-15, RLM-219; built in C4): every race has one racial passive and one racial
  active. The active is an innate spell in the racial slot beside the spell bar, X by default (Matěj, 2026-10-16;
  C3b); the passive applies whenever its condition
  holds. The Human's:
  - **Will To Survive** (active) cleanses the player of every negative effect: disabling effects such as a stun
    (much rarer here than in WoW) and also damage over time and other debuffs. Cooldown 1 minute (Matěj,
    2026-10-30: 5 minutes is far too long in Minecraft). It belongs to no spell school, so the spell bar frames it in
    black with a dark grey fill.
  - **Sword Specialization** (passive; only its name, not a class specialization) gives +10% damage with sword-like
    weapons: the item tag `#realmforge:sword_like`, vanilla's swords today, and katanas and rapiers once RLM-617 adds
    them, never hammers (Matěj, 2026-11-04, RLM-563, RLM-624). For a Human, the tooltip of every such weapon (hover,
    JEI) shows two lines below the weapon's stats and above the Apotheosis affixes, where Apotheosis puts "Heavenly
    Implements": "Sword Specialization" in gold and " +10% Damage" in yellow, indented by one space as vanilla indents
    the attribute lines under "When in Main Hand:" (Matěj, 2026-10-30; 2026-11-04, RLM-563). The tooltip
    of the round `?` on the character sheet's Character tab (RLM-626,
    [section 18](#18-client-code-rendering-gui-input)) shows the racial ability and passive the same way, each on two lines, the second indented by one space: "Racial
    Ability" in gold over " Will To Survive" in yellow, and "Sword Specialization" in gold over " +10% Damage With
    Sword-like Weapons" in yellow: the sheet names the weapons, the weapon's own tooltip needs only the bonus.
- **A class** gives its role, resource type, starting stats, its specializations' spell trees and starting kit. Its
  role (melee, caster or ranged) decides which role-bound bonuses of the stat rules its players get
  ([8.3](#83-derived-stats-and-milestones), RLM-170). Race and
  class stats stay the same at every level: each level gives stat points the player spends instead
  ([10.2](#102-leveling); Matěj, 2026-10-15, RLM-196: classes are for skills and abilities, not fixed stat
  growth). **Decided 2026-10-21 (Matěj, RLM-170):** races and classes keep small starting stats that differ between
  them, so a Warrior and a Mage already differ at level 1; this is no growth with the level.
- **Specializations, no dual class** (Matěj, 2026-10-15, RLM-218): a player has one class, never two. Every class
  has three specializations (the word replaces "subclass"), each with its own spell tree of active and passive
  spells. The player picks one in game, in a spell trees window, after creating the character (race and class),
  and then spends points in that tree. From a level threshold (proposed: 20) they can pick a secondary
  specialization, a dual spec. M1 has one specialization per class; the other two, and dual spec, come in M3
  (Matěj, 2026-10-16). The `character` attachment stores the class as one value and the picked specialization's id
  beside it (C5, RLM-333); a dual spec adds a second id in M3. A save with the old list of classes reads as its first.
  - **The Warrior's** (Matěj, 2026-10-23/24, RLM-392) follow WotLK: **Arms** starts with Slam, **Fury** with
    Reckless Strike and **Protection** with Shield Bash. Each also gets one stance, a little later in its tree.
  - **The Mage's** (Matěj, 2026-10-23/24, RLM-391) are named after their schools: **Fire** (damage over time, the
    most DPS) starts with Fireball, **Frost** (utility) with Frostbolt and **Arcane** (burst: more damage and higher
    mana costs in general) with Arcane Missiles.
  - **Every specialization's first spell has max rank 5**, and every rank raises its damage and its effect, never
    its cooldown. The spells, their stances and the rules that come with them are in
    [11.7](#117-class-spells-and-stances). M1's trees are Frost for the Mage and Arms for the Warrior (Matěj,
    2026-10-29).
- **Spell trees (C5, RLM-333):**
  - **Shape** (Matěj, 2026-10-30): rows of 1 to 3 spells in three columns. **A row opens by the points spent in the
    tree**, WotLK style (Matěj, 2026-11-04, RLM-631): row N once 5 × (N − 1) are spent, so row 2 after 5, row 3 after
    10 and row 4 after 15, at levels 6, 11 and 16 at the earliest. The first spell's free rank counts as none, and a
    saved point opens nothing: spending is what opens the next row. A spell's arrows (`requires`, any number) each need
    their spell at any rank, from an earlier row or beside it in its own: Bloodthirst needs Overpower beside it and Rend
    above it, Shatter needs Frost Nova beside it. Validation refuses a row the rows above it cannot open (they hold fewer
    ranks to spend than it needs, the free one aside), an arrow from a later row or to itself, and arrows in a circle.
    M1's layouts are Matěj's of 2026-11-04: Arms R1 Slam and Victory Rush, R2 Charge, Rend and Deep Wounds, R3 Battle
    Stance, Overpower and Bloodthirst, R4 Battle Shout, Execute and Two-Handed Specialization (32 ranks); Frost R1
    Frostbolt and Cone of Cold, R2 Shatter, Frost Nova and Ice Barrier, R3 Frostbite and Ice Lance, R4 Improved
    Frostbolt, Blizzard and Icy Veins (34 ranks, RLM-597).
  - **Points:** exactly 1 per level from level 2 on, so 17 at level 18 (Matěj, 2026-11-03 and 2026-11-04). **A pick
    gives the tree's first spell free at rank 1** (decision D4: every class starts with one spell), and every other rank
    costs a point, rank 1 included (Matěj, 2026-11-04). So a level 18 character has 18 ranks of the tree's 32 or 34,
    and class spells no longer come by level. Decision D4's 4 × N active spells by the end of chapter N, a rough guide
    whose excess validation only warns about (Matěj, 2026-11-04, RLM-627), counts the rows
    its cap's points open: chapter 1's 9 points open rows 1 and 2, with 4 actives in each M1 tree, chapter 2's 17 all
    four. Astone was tuned with builds of 26 and 27 ranks but no Apotheosis affixes, gems or
    curios, and Matěj expects those to match the missing ranks (2026-11-04, RLM-503).
  - **In code:** `character/Specialization` and `character/TreeSpell` are the class's `specializations`. A
    specialization without spells comes later (M3): the window names it, and nobody can pick it.
    `character/SpellPoints` holds the pure rules. Nothing saves the points: the spellbook's ranks are their only record
    (spent: the tree's ranks less the free one), so they can never disagree. `character/SpellTrees` applies the rules:
    `pick` and `spend`, each from a payload (`PickSpecializationPayload`, `SpendSpellPointsPayload`) that it checks
    again, `reset` (the Scroll of Respec's effect to come, RLM-226; `/qa spec reset` until then), and `fit`, which
    returns every point, as stat points do, when the level no longer pays for them ("Your level fell") or the known
    ranks no longer follow the tree's rules ("Your spell tree has changed": a spell in a row the points above it do not
    open, or without one of its arrows' spells), as a changed layout leaves them (RLM-631's own reorder does that once
    to every existing character). `spend` says when its point opens a new row. `SpellPoints.POINTS_PER_ROW` and the
    pipeline's `TREE_ROW_POINTS` are the same 5, which `ContentCharacterGameTests` compares.
  - **Planned points** (Matěj, 2026-12-27, RLM-699): a click in the tree spends nothing. A left click plans a rank, a
    right click takes the last planned rank of a spell back, with every planned rank that rested on it, and Confirm
    spends the whole plan. `character/SpellPlan` is the plan and its rules, pure and free of client code: each planned
    point is `SpellPoints#check`ed on top of the ones before it, so it opens rows and arrows for the next, and a known
    rank never comes back. The client holds the plan while the window is open, on either tab and through the options,
    and closing the window drops it. `SpendSpellPointsPayload` carries it whole; `SpellTrees#spend` finds an order in
    which every point passes the same check, and takes all of it or nothing.
  - **The window** (Matěj's playtest of 2026-11-04 and his drawing of 2026-12-28, RLM-700; the book itself:
    [11.6](#116-client-side)): on the left page the class, its three specializations with their icon, summary and points
    (or "Coming later") and the spell under the mouse; on the right page the picked tree, the unspent points, and one
    button: Choose before a pick, in a slow golden glow until the mouse is on it (`ButtonGlow`, Matěj, 2026-12-31),
    Confirm while something is planned. The window's key opens this tab while nothing is picked. A specialization's `summary` and `icon` are data.
    A spell's square is as big as the bar's, holds its rank in its corner (green while planned), and has one of three
    shades (`client/screen/SpellShade`): full light once known or planned, a little darker and pulsing, a second each
    way, while a click would plan it, and very dark while it cannot be learned. An arrow runs down from a row above, or
    straight across from the spell beside it; a closed row's tooltip says how many points open it and how many are
    spent, and an arrow's names the spells still missing. A planned spell's tooltip shows the planned rank's numbers.
  - **Tested by:** `SpellPointsTest` (the rules and refusals: a row's threshold, the free rank, several arrows, a legal
    history), `SpellPlanTest` (several ranks in one spell, a plan that opens the next row, a rank taken back with what
    rests on it, a plan the rules refuse), `SpellTreeGameTests` (a plan that shows at once and spends nothing, a refused
    plan that spends nothing, a row opening by points spent, Bloodthirst's and Shatter's arrows, a spent point
    changing a cast, each refusal, a fallen level, a tree that no longer allows the ranks, the window's states and both
    layouts), `test_class_kits.py`, `test_arms_tree.py` and `test_frost_tree.py` (the format, the validation, D4). `/qa spec show|pick|spend|reset` reach any state.
- **Changing race or class:** a QA command in M1, an in-game way later.
- **In code (C1):** `character/Race` and `character/PlayerClass` are the entries of `realmforge:race` and
  `realmforge:class` (`CharacterRegistries`, both synced). A race names its classes by id, so a missing class fails
  the world load; a class names its resource (`realmforge:resource_type`, [5.3](#53-type-registries)), and a rage
  class its rage numbers (`spell/RageRules`, C3a-4), which `character` hands `spell` as a `Rage.Source`
  ([11.5](#115-resources-cooldowns-modifiers)). Their
  modifiers (`CharacterModifier`: an amount, the same at every level) reach the player through `CharacterBonuses`,
  the `StatSource` that `stats` applies before the stat rules ([8.2](#82-where-modifiers-come-from)).
  `CharacterCreation` holds the rules: the player has no character yet, the race and the class exist, and the race
  lists the class, checked in that order; then it sets the attachment, recomputes the stats, refills health to the
  new maximum and gives the class's starting kit once (into the inventory, or dropped for the player alone when it
  is full, as `/give` does), with the player's first character only (`realmforge:starting_kit`, so a character
  created after `/qa character reset` brings none, Matěj, 2026-10-30), and FTB Quests' Quest Book with every character
  whose player has none (`ftbquests:book`, by its id, only where the pack brings it; RLM-718). `Characters` is the public API (`exists`, `mainClass`). The client opens
  `client/screen/CharacterCreationScreen` once a new player entity has existed for a second without a character (so
  the synced attachment can arrive first), and when the character arrives it closes. The spellbook does not open by
  itself: the quest First Steps sends the player there (Matěj, 2026-12-31). Esc opens the pause menu
  instead, so the player can still change options or quit, and back in the game creation opens again. It pauses
  singleplayer like a menu (the server still handles payloads while paused). Its view model is
  `CharacterCreationView`. M1 has one race, Human, and decision D1's classes, Warrior (rage) and Mage (mana)
  ([content/README](../content/README.md)).
- **In code (C4, RLM-27): the kits.** The pipeline warns about a tree with more than 4 × N active spells by the end of
  chapter N's level cap (decision D4, a rough guide, so never an error, RLM-627; passive spells are never on the bar,
  so they do not count: Matěj, 2026-10-30, RLM-333). A race names its racial spell (`racial_spell`), which `character/RacialSpells` teaches at creation and catches up on at login, into the racial
  slot (X, `Spells#learnRacial`), and its racial passive (`racial_passive`, `character/RacialPassive`): a name, a
  description for the sheet, an optional shorter line for the weapon's tooltip (`tooltip_description`, RLM-563; the
  description when unset), an item tag the main hand's item must be in, and modifiers that `CharacterBonuses` adds
  while it is (`CharacterBonuses#passiveModifierId`); `character/RacialPassives` writes its tooltip lines, which
  `client/tooltip/RacialPassiveTooltip` adds to the weapon's (`AddAttributeTooltipsEvent`). The tooltip of the
  character sheet's `?` (RLM-626) lists both. The Human's Will To Survive is free, as a race spans classes of
  different resources, and casts while stunned (`castable_while_stunned`). `ClassKitGameTests` covers the kits.

### 10.2 Leveling

- **Character XP is separate from vanilla experience** (decision D3, RLM-53). Vanilla XP stays the currency for
  enchanting and anvils until the enchanting overhaul (M5); character XP is never spent.
- **Level is derived:** `level = min(cap, level_for(total_xp))`, with the XP table from `realmforge:curve`, and
  stored in the `realmforge:level` attachment that every system reads.
- **XP stops at the cap** (Matěj, 2026-10-15, as WotLK does at max level; not the Otherworld pattern of the
  [research notes](research-notes.md#inputs), which banks it). A player holds at most the XP of their cap's level
  (`XpTable#capped`). A gain that crosses the cap counts only up to it, and a player at the cap gains nothing, so
  the next chapter's levels cannot be farmed in advance. A raised cap therefore brings no level by itself: the
  player starts at 0 XP toward the next level. Every update cuts the total (a lowered cap after a revoked chapter,
  a save from before this rule at login).
- **A level above the cap stays** (RLM-773): when a new version lowers the cap of a chapter a character completed, as
  chapter 2's from 30 to 20, the character keeps its level and XP and gains none (`Leveling#update`: the synced level
  is above the cap). A revoked chapter and the commands that set XP still bring it down to the cap.
- **Level cap:** the highest cap among completed chapters (a base cap before any), cached in the `character`
  attachment and recomputed when a chapter's advancement is granted or revoked and on login
  ([16](#16-progression-and-quests)). A chapter's cap is its last level, and its main questline raises it (Matěj,
  2026-10-15, superseding D2's 10 then 20; v1 realm layout RLM-188; the story's eight chapters, RLM-466): chapter 1
  (Overworld, levels 1-10) 10 → 18, chapter 2 (Undervault, levels 6-18) 18 → 30
  (20 until chapter 3 exists: Matěj, 2026-12-28, RLM-773,
  [ADR 0089](decisions/0089-nether-portals-stay-dark-and-the-cap-after-chapter-2-is-20.md)), chapter 3 (Sunwastes) none,
  since the twins share cap 30 (RLM-367), chapter 4 (Everwinter) 30 → 40, chapter 5 (Deepholm) 40 → 44, chapter 6
  (Quagmire) 44 → 52, chapter 7 (Ashfire) 52 → 60, and chapter 8 (Unmade Isles) 60, the highest level.
  `content/chapters/` holds chapters 1 and 2 so far. Chapter 3 and the last chapter raise no cap, but `ChapterDef` wants
  `completed_level_cap` above `level_cap`, so the batch that adds chapter 3 makes it optional (the pytest fixture
  `CHAPTER_3` in `tools/tests/test_leveling.py`, 20 → 40, is a synthetic third chapter that exercises the rules, not the
  layout).
- **The XP model** (Matěj, 2026-10-15; [design/leveling.md](design/leveling.md), RLM-192) counts in kill-equivalents
  (KE): one kill of a normal mob of the player's level, `45 + 5 × level` XP (50 at level 1, 345 at 60). A level
  takes `KE(L) × (45 + 5L)` XP, with `KE(1) = 30` (about 5 minutes of farming at 6 kills a minute) and each level
  1.07 times the KE of the one before below level 10, 1.05 times for 10-17, 1.035 times for 18-29 and 1.03 times
  from 30: 1,500 XP from level 1 to 2, 25,960 in all for level 10, 85,890 for 18, 281,690 for 30 and 1,912,740 for
  60. Quest XP is computed from a quest's level and type (RLM-189, [16](#16-progression-and-quests)); dungeon XP
  (RLM-190) and anti-farm rules (RLM-191) join later.
- **XP sources** (amounts are data): kills, where `character` listens to `LivingDeathEvent` and scales the XP by the
  victim's level relative to the player's (mobs far below give nothing) and by its kill XP multiplier (its rank); quests (`/realmforge xp quest`, which
  lowers the XP of a quest far below the player's level); dungeon
  completion and boss kills; later discoveries and professions. A player's XP multiplier (`xp_multiplier`, 100 % by
  default) scales every gain.
- **Level-up:** earn stat points, recompute stats, grant spell points and teach class spells through their
  features' APIs (C4, C5), toast and sound, fire the `realmforge:level_reached` trigger for advancements.
- **Stat points** (Matěj, 2026-10-15, RLM-196): every level from 2 on earns primary stat points, one a level
  (the curve `stat_points_per_level`), which the player spends on the character sheet, a point at a time, on any
  primary stat: no class locks a stat away. A spent point is final until the player unlearns them all with a Scroll of
  Oblivion, an item that is hard to get on purpose (Matěj wants it as a hard repeatable quest's reward, or an expensive
  shop item once coins exist; the quest waits for Q1). Race and class stats no longer grow with the level. Two more
  scrolls follow (Matěj, 2026-10-16): the Scroll of Respecialization returns every spell point, the Scroll
  of Rebirth resets the whole character (race, class, spell and stat points); the three share one scroll texture in
  purple-ish, yellow-ish and red-ish tones.
- **In code (C2, RLM-23):**
  - **The numbers** are five curves ([content README](../content/README.md)): `xp_to_next_level` (the XP from a
    level to the next, rounded half up, at least 1; one point per level 1-59 from the XP model), `kill_xp` (a kill's
    XP by the victim's level, `45 + 5 × level`), `kill_xp_below_player` (90 % at 1 level below, then 15 % less a
    level, nothing from 7 below) and `kill_xp_above_player` (5 % more a level, up to +20 %), by how many levels the
    victim is below or above the player, and `quest_xp_below_player` (RLM-189: all of a quest's XP up to 4 levels
    below the player, then 75, 50 and 25 %, and 10 % from 8 below, so a quest never gives nothing). A kill gives
    `kill_xp × rank × level difference × XP multiplier`, and a quest `its XP × level difference × XP multiplier`, each
    in that order, rounded half up. `character/XpTable`, `character/KillXp` and `character/QuestXp` are the pure
    rules, and `tools/realmforge_tools/schema/leveling.py` computes the same; `LevelingGameTests` compares the two at
    the generated samples.
  - **Kill XP multipliers** (`character/KillXpMultiplier`, the server-only registry `realmforge:kill_xp_multiplier`
    from `content/kill_xp_multipliers/`): the victim's entity type gives its rank, 1 when it has no entry. Vanilla's
    first numbers (Matěj, 2026-10-15): 0 for a size 1 slime and 0.25 for a larger one, 0.1 for a silverfish,
    endermite or vex, 0.5 for a cave spider, 1.5 for a witch, enderman, vindicator or breeze, 2.5 for an evoker, 4
    for a ravager, 10 for an elder guardian or warden. A slime's (ours too) or magma cube's size (`Slime#getSize`) picks its
    `by_size` entry. Our own mobs and bosses take their rank the same way (RLM-190); the XP model's ranks run from 0
    (passive) and 0.25 (minion) through 1 (normal), 1.5 (strong) and 2 (elite) to 5 (miniboss), 10 (dungeon boss)
    and 20 (realm guardian).
  - **Chapters** live in `progression`: `progression/Chapter` (the `realmforge:chapter` entry: `order`, `level_cap`
    while it is the current chapter, `completed_level_cap` once completed), `LevelCaps` (the pure cap rule: the
    highest `completed_level_cap` among completed chapters, never below the first chapter's `level_cap`; with no
    chapter at all only the guard `LevelCaps.MAX_LEVEL`, 1000, holds) and `Chapters`, the public API (a chapter is
    completed once the player has `<namespace>:chapter/<path>`). The pipeline generates each chapter's advancement:
    `minecraft:impossible` as its only criterion and no display, so only the chapter's last quest or a command
    grants it, and it shows no toast or tab. NeoForge posts `AdvancementEvent.AdvancementEarnEvent` only for
    advancements with a display (`PlayerAdvancements#award`), so `character/Leveling` listens to
    `AdvancementProgressEvent`, which follows every grant and revoke of a criterion, after the progress changed.
  - **`character/Leveling`** is the system: on login it brings the cap and level up to date quietly and fires
    `level_reached` with the level, so a new criterion catches up; a chapter's advancement updates them and, when
    the cap rose, says so in chat ("Chapter 1 complete! Your level cap is now 18.") before the level-up it brings,
    whose hint may name the next chapter. A kill of a hostile mob (a
    vanilla `Enemy`; animals, villagers and golems give nothing) gives XP to the player with vanilla's kill credit:
    the one who dealt the killing blow, directly or by a projectile, else the one who hurt the victim in the last
    5 seconds or owns the pet that did (`LivingEntity#getLastHurtByPlayer`, as for experience orbs). It listens at
    the lowest priority and not to cancelled deaths, and shows "+50 XP" in the action bar. Players without a
    character gain nothing ([10.1](#101-races-and-classes)) and leveling leaves them alone; creating the character
    brings their cap and level up to date. `Characters` is the public API: `level`, `rewardXp` (times the XP
    multiplier, with level-up effects), `setTotalXp` (exact, quiet) and `xpToReach`.
  - **A level-up** recomputes the stats at once, shows the title "Level Up!" with "You are now level 5" beneath it
    (vanilla's title packets), plays the challenge fanfare to the player alone, bursts totem particles that everyone
    nearby sees, says in chat how many stat points are unspent and which key opens the sheet (a keybind component),
    and fires `realmforge:level_reached`. A level-up that reaches the cap says in chat which chapter raises it.
    Spell points work the same way ([10.1](#101-races-and-classes)). A login
    updates the level quietly and leaves the stat recompute to the player's first tick
    ([8.2](#82-where-modifiers-come-from), RLM-202); every other update (kills, rewards, commands, chapters) recomputes
    at once.
  - **Stat points** (`character/StatPoints`, RLM-196): the points a player has earned are derived, never saved:
    those of every level from 2 to theirs, each level's the curve `stat_points_per_level` rounded half up and at
    least 0 (`tools/realmforge_tools/schema/leveling.py` computes the same, and a GameTest compares the two). The
    `character` attachment saves only the points spent on each primary stat, so the unspent ones are the earned ones
    less the spent ones. A character from before stat points existed therefore has every point of its levels
    unspent, once, and a rebalanced curve applies at once. The sheet's `+` sends `SpendStatPointPayload(stat)`;
    the server checks that the player has a character, that the stat is one of our primary stats and that a point is
    unspent, then saves it and recomputes the stats. The spent points reach the player through their own
    `StatSource`, one modifier per stat. An item in the tag `realmforge:use/unlearn_stat_points` (the Scroll of
    Oblivion; an item's `use` in content writes the tag, [13](#13-items-gear-and-loot)) is a scroll
    (`character/Scrolls`, below): charged for 3 s out of combat, it returns every spent point and is used up; with
    nothing spent it does not start and is kept.
  - **Scrolls charge** (`character/Scrolls`; Matěj, 2026-10-24, like Waystones' Warp Scroll): right-clicking a scroll
    starts a 3 s charge (`Scrolls.CHARGE_TICKS`), as a bow draws. The player holds right click, slowed as with a drawn
    bow, while purple sparkles (`minecraft:witch`) rise around them, and only the full charge makes the scroll work and
    uses it up. Letting go early, switching items or entering combat ([9.4](#94-in-combat)) stops it, and the scroll
    is kept. A scroll that would be refused (in combat, nothing to undo) does not start: the arm does not swing and a
    chat line says why, at most once a second while right click is held. A scroll is a plain item with no use
    duration, so the charge is NeoForge's item use with its duration set in `LivingEntityUseItemEvent.Start` (as
    Sword Blocking Mechanics raises a sword), the stop is `stopUsingItem` from `LivingEntityUseItemEvent.Tick`
    (cancelling that event would finish the use instead) and the effect comes in `LivingEntityUseItemEvent.Finish`,
    which checks again. It looks like a bow's draw (`client/render/ScrollCharge`, Matěj's playtest of 2026-10-24):
    the bow's pose in third person, and in first person vanilla's bow transform stretched over the 3 s, the scroll
    pulled back and shaking harder as the charge fills, through NeoForge's client item extensions on the scrolls'
    items, as a plain item has no use animation. Other players see the pose too: it reads only the synced use flags,
    because another player's client knows no charge length (the plain item's use duration is 0) and counts its
    remaining ticks below 0 at once; only the first-person draw counts them (RLM-416). Each scroll registers what it checks and does (`Scrolls.add`), and
    its item joins `ScrollCharge`: the Scroll of Oblivion first, the Scroll of Respec (RLM-226) and the Scroll of
    Rebirth (RLM-228) next. A level that falls below what was spent
    (a command, a revoked chapter, a curve that gives fewer) returns every spent point, with a message.
  - **`/realmforge xp add|quest|set|query`** (`command/XpCommand`, permission level 2): `add` gives XP as a reward
    (times the XP multiplier, with level-ups), `quest <players> <xp> <level>` gives a quest's XP the same way, after
    `QuestXp` lowered it for a player far above the quest's level, `set` sets the total exactly and quietly, `query`
    shows XP, level and cap. FTB Quests' `CommandReward` runs `quest` for the rewards of quests with a level, and
    `add` for a quest without one (Q1, RLM-189).
  - **The XP bar** ([18](#18-client-code-rendering-gui-input)) draws `character/XpBarView`.
  - No XP is lost on death in M1 (research PR-7).

## 11. Spells and status effects

### 11.1 Model

A `realmforge:spell` entry ([example in 6.4](#64-example-the-life-of-a-spell), `spell/Spell`) has a school, what it
scales with, targeting (with the range), cast type (instant since C3a-1; cast time and channel since C3a-2), cost,
its own cooldown and the global cooldown, crit rules, typed effects, a maximum level with values per level (the
vision prefers spell levels or power over rarities; research SP-9), and an `npc_only` flag for mob and boss spells.
Its name and description are translation keys from C3b, the description's numbers placeholders filled from the data
([11.6](#116-client-side)). Its `visuals` (`spell/Visuals`, RLM-439) name its look, what forms in the caster's hands
during the cast and an impact sound of its own, from the parts of the spell visuals kit
([11.3](#113-spell-entities)); its icon and animation keys come with C6.

- **What it scales with** (Matěj, 2026-10-15): spell power for magic, attack damage for physical abilities (a
  Warrior's Slam is a weapon move), later summon damage. Off-class stats do nothing for a class's abilities, so the
  pipeline refuses a spell whose `scales_with` does not fit its school's kind.
- **How it scales: system C** (Matěj, 2026-10-30, RLM-534; the "Realmforge – Spell Trees to Level 18" proposal).
  Damage = (Base(rank) + Coefficient(rank) × Power) × (1 + School Power + passives) × crit, where Power is the
  caster's Spell Power (points) for a magic spell and Attack Damage for a physical one. Each damage and heal effect
  names its amount and its coefficient per rank (`spell_power_percent` or `attack_damage_percent`, each with a
  per-level growth; `spell/Coefficient`), and the spell engine adds the coefficient to the amount
  (`spell/SpellScaling#base`) before the hit; the damage pipeline multiplies only by the school's power and the
  passives ([9.1](#91-damage-pipeline)). A magic heal gets × (1 + the school's power) in the engine. Effects over time
  add their own share of Spell Power per tick ([11.4](#114-status-effects)). Spell Power is points with flat and
  percent modifiers, total = flat × (1 + percents) ([8.2](#82-where-modifiers-come-from)): wands give 1 to 5, the robe
  sets 2 to 6, Intellect 0.5 a point. **Coefficient rules**, so Frostbolt and Slam stay the main damage spells: a
  single-target cast has the highest coefficient per cast (Frostbolt 100 to 200 %); an instant spell with a
  cooldown less per cast; an area spell about a third of a single-target spell per target; damage over time and
  channels split theirs over the ticks (Arcane Missiles 35 to 65 % a missile, Burning 3 % a tick). There is no cast
  target (Matěj, 2026-11-04, RLM-624): a boss's depends on the boss (about 60 casts for one with high health and low
  damage, about 30 for one with low health and high damage; Astone against full netherite about 31 Frostbolts, about
  33 after RLM-616), and regular mobs have none, as they vary too much and a cast's damage differs by spell: mob
  health and armor are tuned in playtests, first drafts expected to be off. Mobs have no Spell Power, so their spells
  deal their amounts (their damage grows with their level instead, [14.1](#141-mob-levels)).
- **Passive spells** (RLM-541; Matěj: "passive spells are spells"): a spell with a `passive` (`spell/Passive`) is
  learned with ranks like any other but never cast (`CastFailure.PASSIVE`) and never on the spell bar (learning one
  places nothing, and `Spells#placeOnBar` refuses it); its data names no targeting, cast or effects (the pipeline
  writes the defaults). While its player knows it, at its rank, and while the main hand holds an item of its
  `while_wielding` tag if it names one, `spell/Passives` gives: its attribute modifiers, through a `StatSource` like
  race and class ([8.2](#82-where-modifiers-come-from)), recomputed when a spell is learned and when the held item
  changes; more damage for named spells (`spell_damage`), added to their hits' passives layer through the hit's
  `HitBonus`; more crit chance for the player's spell hits on a target with a status effect (`crit_chance`, Shatter
  against Frozen), added to the hit's crit rule; a two-handed block's cooldown shorter from a rank on
  (`block_cooldown`, [9.3](#93-blocking-with-two-handed-weapons)); and a named spell's splash wider from a rank on
  (`splash_radius`, [11.3](#113-spell-entities); RLM-542). A proc's status effect may last longer from a rank on
  (`apply_effect.from_level`: Frostbite's Frozen, 5 s at rank 3). The spellbook lists it with its rank and "Passive";
  its tooltip shows the rank's description and the next rank's (`SpellTooltip#passiveLines`; an active spell's tooltip
  shows its next rank's numbers below its own too, RLM-542), and an active spell's
  damage number counts the player's passives. Mobs know no spells, so passives give them nothing. A passive's `procs`
  (RLM-540: Frostbite, Bloodthirst, Deep Wounds) reach the proc engine through `Passives#procs`, at the rank, each with
  its internal cooldown per target ([12](#12-talents)). The first are
  Improved Frostbolt, Frostbite, Shatter and Two-Handed Specialization (Attack Damage +4/8/12 % with
  `#realmforge:two_handed_weapons` in hand, as the Human's Sword Specialization gives its +10 %), which the M1 spell
  trees teach ([11.7](#117-class-spells-and-stances)).
- **Aura spells** (RLM-595; Matěj, 2026-11-03): a spell with an `aura` (`spell/Aura`: a `group` and a passive's fields)
  is learned with ranks like any other and goes onto the bar, off; its data names no targeting, cast or effects (the
  pipeline writes the defaults). A cast of it toggles it instead (`spell/Auras`, from `SpellCaster` once the spell is
  known): it costs nothing, neither waits for the global cooldown nor starts it, and leaves a cast in progress running,
  even from the spell bar, whose casts may replace one. Turning an aura on turns off every other aura of its group (one
  stance at a time, dual spec included), and turning one on, off or switching starts `Aura#COOLDOWN_TICKS` (3 minutes)
  on every aura spell of the data, whatever its group, which Cooldown Reduction never shortens; while it runs, or while
  the player is stunned or silenced, a toggle is refused (`ON_COOLDOWN`, `STUNNED`, `SILENCED`). The spellbook saves which auras are on
  (`Spellbook#auras`, [7](#7-player-state)), copied on death, so an aura stays on through death and relog, and leaves
  with its spell when the player forgets it. While it is on, `spell/Passives` treats its bonus as a passive spell's at
  its rank: modifiers, spell damage, crit chance, procs, all paused (never off, no cooldown) while its weapon condition
  (`while_wielding`) is unmet. A mob never turns an aura on (`CANNOT_CAST`), and a proc or a boss never names one
  (validation). The spellbook lists it with its rank and "Aura"; its tooltip shows "Aura", "Instant", "3 min cooldown,
  shared by every aura" and its description, whose `{bonus_<attribute>}` reads its modifier on each attribute (a share
  in percent, `SpellText#passiveValues`). The first is the Arms Warrior's Battle Stance (RLM-596, [11.7](#117-class-spells-and-stances)).
  `AuraGameTests` covers it with the engine's test auras (`test_stance_a`, `test_stance_b`).
- **Knockback:** a spell's damage is school damage, which never knocks back ([9.1](#91-damage-pipeline), RLM-214);
  a spell pushes its target only through a `realmforge:knockback` effect (C3a-3).
- **Crits** (Matěj, 2026-10-15): every spell can crit, heals too, on the caster's crit chance for 1 + the caster's
  crit damage (150 % with the base 50 %), crit damage being shared with melee. A spell's `crit` data may switch
  crits off, add a bonus chance, or set its own multiplier (`combat/CritRule`); passive spells may change
  them (Shatter's crit chance against Frozen targets). A player's spell crits are pseudo-random on their own
  counter, apart from weapon attacks ([9.1](#91-damage-pipeline), RLM-526).

- **What a cast needs in hand** (C4, RLM-499): `requires` lists `melee_weapon` (an item of
  `#realmforge:melee_weapons`: swords, axes, maces, spears, tridents and their like, never a wand) in the main hand
  or `shield` (`#c:tools/shield`) in either hand, or `ranged_weapon` (RLM-805: an item of `#realmforge:ranged_weapons`,
  vanilla's bow and crossbow and other mods' through `c:tools/bow` and `c:tools/crossbow`, never the trident) in
  the main hand; a player's physical spell that deals damage outside a projectile needs one of them (the pipeline
  checks it), and `spell/SpellRequirement` refuses the cast without it. Mobs need nothing.
  `RangedWeaponGameTests` covers the bow's.
- **Conditions** (RLM-540, `spell/SpellConditions`): a spell may be usable only in its **window** (`spell/SpellWindow`,
  Overpower 5 s after a block, Victory Rush 20 s after a kill), and only on a target **below a share of its health**
  (Execute's 20 %, `CastFailure.TARGET_HEALTH_TOO_HIGH`), or **at a distance** that grows per rank
  (`SpellConditions.TargetDistance`, RLM-543: Charge's 3 to 10 blocks, 12 at rank 2, measured as a range is; nearer is
  `CastFailure.TOO_CLOSE`, farther `OUT_OF_RANGE`; the targeting's range is the farthest at the highest rank, which aim
  assistance and the tooltip's range line by rank use). A cost may name **extra** resource (`SpellCost.Extra`, Execute's
  up to 30 more rage): a player's cast spends as much of it as they have after the cost, and its damage effects are
  multiplied by 1 + the share a point times the points spent (the `EffectContext`'s damage scale); and a **refund for a
  kill**, growing per rank and from a rank on (`SpellCost.KillRefund`, RLM-543: Execute's 5/10/15 rage; Matěj,
  2026-11-03), which `DamageEffect` gives a player whose hit killed its target. A damage effect may deal more against a target with a status effect
  (`against_effect`, growing per rank: Ice Lance's × 2 to × 4 against Frozen, RLM-542, RLM-572).
- **The Arms tree's effects** (RLM-543): `realmforge:charge` (`spell/ChargeEffect`) rushes the caster at its enemy at
  its speed to the closest point: the near side of the target's box on the line the charge came on, a gap of 0.4 blocks
  short of it, so two 0.6-wide middles are 1 block apart (from behind, it stops at the target's back, never through it).
  There it lands, and a hop of a third of a block's height takes the caster a block back in 6 ticks, 2 blocks from such
  a target (Matěj's playtests of 2026-11-03). `spell/ChargeMotion` is that movement: it sets the caster's velocity before
  each of its ticks, capped by the distance left, and needs the caster's real position, so it runs where the caster is
  simulated: for a mob on the server (`spell/Charges`), for a player on their own client (`client/spell/ClientCharges`,
  from `spell/net/ChargePayload`, with an empty `ClientInput` until the hop is over, so the movement keys push nothing).
  A velocity sent from the server cannot do this: it reaches the client late and a real client slid about 3 blocks past
  the target whatever the server did then; `ServerPlayer#teleportTo` keeps the client's velocity too. For a player
  `Charges` only watches the position they report and lands within one tick of travel of the closest point. A charge
  also lands when the target is gone or when the time its distance needs plus half a second is up (a wall), without the
  hop. The landing runs the charge's effects on every enemy within its landing radius of the closest point (Charge's
  stun), and the caster takes no fall damage meanwhile. GameTests' fake players have no client, so the QA mod's charge
  trace measures a real one ([dev setup, 3.3](dev-setup.md#33-in-wsl-quick-checks)). `realmforge:gain_resource` gives a player caster some of a resource (Charge's rage).
  A heal may add a share of the healed entity's max health and heal the caster instead of the target (`on_caster`,
  Victory Rush).
- **A mob's lunge** (RLM-932): `realmforge:lunge` (`spell/LungeEffect`) sends a mob along a fixed line (`spell/LungeLine`),
  where a charge follows its target: from where the mob stands when the cast ends, straight across the ground at the
  ground point the cast was aimed at when it began, `overshoot_blocks` beyond it and at most 24 blocks. Nothing steers it
  on the way, so a player who leaves the line, marked while the cast runs ([14.2](#142-custom-mobs)), is missed. `spell/Lunges`
  runs it on the server as `Charges` runs a mob's charge, with `spell/LungeMotion` setting the velocity before each of the
  mob's ticks: a rush leaves the fall to gravity, and with `lift_blocks` it is a leap along a parabola whose top is that
  high above its start, which falls on over lower ground until it touches down. `contact` acts once per lunge on every
  enemy within its radius of the way the mob went, `landing` on those round where it ends, both measured as an area
  measures (`SpellArea#reaches`), and both pass over the creatures of the entity type tag it `spares` (RLM-935), as a
  projectile may: a pack of Hewn Hounds that leaps at one spot would hurt itself, and a Boulder Lurker's roll the Hewn
  in its way. Then the caster itself takes `end_effects` at the end of its line, or `blocked_effects`
  (`end_effects` without them) where a block stopped it short: one it
  meets at an angle stops it too, so it never slides along a wall off its line. After 3 seconds it ends where it is, with the landing
  alone; a stun, a boss's phase change or its reset stops it, and neither part runs. Only `npc_only` spells aimed at a `ground_point`
  may lunge, once and never in a channel (the pipeline checks it). A boss's line is not cut at its arena's edge, and a
  boss that leaves its arena resets: keep a boss's overshoot short. `LungeGameTests` cover it with the test brawler,
  `HewnHoundGameTests` with the Hewn Hound's pounce, `BoulderLurkerGameTests` with the Boulder Lurker's roll.

A player knows a spell through their specialization's tree (C5), race or items (an item
component lists spells granted while equipped or on use): the vision's "some from the race or class, some from items".

### 11.2 Casting (server-authoritative)

1. The client sends `CastSpellPayload(spell, target entity or position)`; a direction spell aims at nothing and flies
   where the crosshair points ([ADR 0052](decisions/0052-spells-aim-with-the-crosshair.md)). Aim assistance helps a
   player's spells aimed at an enemy: the server picks the mob near the crosshair for a targeted spell that names none,
   and a bolt homes in on it ([ADR 0055](decisions/0055-aim-assistance-for-a-players-enemy-spells.md), below).
2. `SpellCaster` checks: the spell is known, off cooldown and global cooldown, the caster has fewer of its summons
   alive than it allows (11.3; a full caster is refused as on cooldown), the resource suffices, a targeted
   spell's target is in range and line of sight, a player holds what the spell `requires` (11.1), and the caster is
   not silenced or stunned (but for a spell `castable_while_stunned`, C4, RLM-754) or already casting. A
   direction or a ground point never refuses a cast for its target (spell aiming, below).
3. Instant spells run now, and a player's arms play the spell's animation for half a second, during which they
   cannot melee (RLM-641, below). A spell the spell bar asks for while a cast has less than a quarter of a second left waits
   for it and is cast right after it (RLM-517, [11.6](#116-client-side)). A cast-time or channelled spell stores the
   current cast in the `combat` attachment and sends `CastStartedPayload` to the caster and tracking players (cast
   bar, animation). A player who starts
   tracking the caster later (walking up to a boss, reconnecting mid-cast) gets the current cast from a
   `PlayerEvent.StartTracking` listener, as a `CastStartedPayload` with the original start time, so the telegraph
   still shows. An interrupt cancels the cast; moving never does, but slows the caster
   ([ADR 0039](decisions/0039-a-cast-slows-its-caster-instead-of-moving-interrupting-it.md)) and stops its sprint
   ([ADR 0057](decisions/0057-a-cast-that-slows-its-caster-stops-its-sprint.md)).
4. A cast pays its cost when it begins, a cast time too (Matěj, 2026-10-24: the bar shows the cost leave at once,
   and an interrupted cast keeps it spent). A player's wand in the main hand loses a point of durability then, once
   per cast, as a sword per hit (RLM-172, [13](#13-items-gear-and-loot)), and so does the bow or crossbow of a
   spell that requires `ranged_weapon` (RLM-805, `SpellCaster#wearWeapon`). When a cast-time spell completes, the
   server checks the target again, because it can die, leave the caster's dimension, move out of range or go behind
   cover during the cast. If the check fails, the cast fails like an interrupt; a spell that should lock on says so in its
   data. Otherwise the spell's own cooldown applies first (the global cooldown started with the cast), then every effect runs on the target with an
   `EffectContext` (caster, the entity that delivers it, spell, spell level, random source). Effects read the caster's
   stats as they run, those that a projectile or an area runs later included ([11.3](#113-spell-entities)).
5. A channel pays its cost and starts its cooldown when it begins, and pays the cost again as each later second
   begins (Matěj, 2026-10-24: as in WoW); a cost may add an amount up front, paid with the first second's
   (`SpellCost.UpFront`, Matěj, 2026-11-01, RLM-572: Blizzard's 40 mana, then 15 a second); a pool that falls short
   ends it. It runs its effects at the tick interval its data sets for as long as it lasts (a player's channel every
   0.5 s, Matěj, 2026-10-29, RLM-518: more, smaller hits beat fewer, bigger ones; the pipeline refuses another
   interval, but `npc_only` spells keep theirs, Astone's Quake its 0.75 s, and so does a channel whose ticks Cast Time
   Reduction multiplies, Blizzard's wave a second, RLM-572),
   checking the target before every tick as in step 4. An interrupt ends it early, and the ticks already run stay
   applied.
6. Mobs and bosses use the same `SpellCaster`, without a payload. Their cooldowns and current cast live in their
   own `combat` attachment ([7](#7-player-state)), and their cast bars, the telegraphs players react to, reach
   clients only through the cast payloads.

**In code (RLM-540): windows.** `spell/Windows` opens a spell's window for a player who knows it: a hit they block with
a shield or a raised two-handed weapon (`CombatEvent.Block`, which `WeaponBlocks` and the shield's
`LivingShieldBlockEvent` post) opens the windows opened by `block`, a kill of an enemy at most 3 levels below them (not
gray) those opened by `kill`, and a passive's proc any spell's (`Proc.OpenWindow`, Bloodthirst). A window is the game
time it closes, in the `combat` attachment (transient, synced to the owner); `SpellCaster` refuses a player's spell
whose window is closed (`CastFailure.NO_WINDOW`) and a cast closes it. The spell bar greys out a closed window's slot
and draws an open one with a glow and its seconds left (`SpellBarView.Slot#windowTicks`, `client/hud/SpellSlots`).
A spell with a target health condition and no window (Execute) lights up the same way, without seconds (Matěj's
playtest of 2026-11-03): every 5 ticks `Windows#checkTargetHealth` opens its entry for 2 s, renewed while the player's
current target (`CombatState#currentTarget`: the enemy they last hit or aimed a spell at, within combat's 10 s; a tick of
damage over time is no hit, so a bleed on another mob leaves it) is below
the share, and closes it once it is not; a cast leaves that entry alone and still checks the health of the target it
aims at. `WindowsAndProcsGameTests` covers both openers, a gray kill, and Execute's condition and extra rage;
`ArmsTreeGameTests` Execute's lit slot.

**In code (RLM-641, [ADR 0077](decisions/0077-an-instant-spells-animation-is-a-players-cast-never-an-auras-toggle.md)):
an instant spell's animation.** Every instant spell a player casts, but a swing (below) and an
aura's toggle ([11.7](#117-class-spells-and-stances): toggled, not cast, and off the global cooldown), runs its
effects at once and then plays its animation: `SpellCaster` calls `Casting#push`, which sends `CastStartedPayload` to
the caster and every tracking player with a `CombatState.Cast` marked `instant` whose duration is the animation's
length, `SpellCast#PUSH_TICKS` (10 ticks, half a second, the global cooldown's default length; Matěj, 2026-10-29).

- **It is no cast.** Nothing goes into the `combat` attachment's current cast or `Casting`'s running casts, so no
  cast bar shows, a second spell is not refused as "already casting", and neither a stun, a new spell nor a cancel
  ends it. No `CastEndedPayload` follows: the client lowers the arms when the length has passed
  ([11.6](#116-client-side)). A player who starts tracking the caster mid-animation is not told of it.
- **No melee for its length** ([9.2](#92-better-combat)): the window in the `combat` attachment, the cancelled
  `AttackEntityEvent`, Better Combat's tag. `Casting` keeps the players whose window is open and closes each on the
  server tick its time is over.
- **Players only:** a mob has no arm layer for it and no `Player#attack`, and a proc's spell
  (`SpellCaster#castProc`) is not cast by anyone's hands, so neither sends it.

`InstantAnimationGameTests` covers the payload, the window, the attack inside and after it, the tag set and cleared,
a cast that begins as the window ends, an operator's own tag, a logout mid-animation, and that an aura and a mob play
none.

**In code (RLM-399): swings.** An instant spell may play out over an animation (`SpellCast#animationTicks`, Slam's
0.5 s swing): it starts at once, paying its cost and starting the global and its own cooldown, but `Casting` keeps it as
a cast of its own (`CombatState.Cast#swing`), with its weapon move for an animation
([11.6](#116-client-side), RLM-444), without the slow or the sprint stop: its caster moves
freely and cannot swing a weapon meanwhile (the cast's Better Combat tag and the cancelled `AttackEntityEvent`, as for
any cast). The cast bar shows it as a channel, emptying while its seconds count down (Matěj's playtest of 2026-10-31:
"instant" begins at once, it does not end at once). Its effects run once, at its hit moment (`SpellCast#hitAt`, a share
of the animation: Slam's middle, Reckless Strike's first contact a quarter of the way in, Shield Bash's after
0.25 s), with the caster's look as it is then. A new spell from the bar cuts it (Matěj, 2026-10-29), so its damage lands only if its hit moment had passed; a stun
or death before the hit moment gives half its cost and half its cooldown back. Attack Speed shortens neither the
animation nor the hit moment. `Spells#landSwing` brings a swing to its end at once, for QA and GameTests.

**In code (C3a-4, RLM-212): NPC casting.** Mobs and bosses cast through the same `SpellCaster`, without a spellbook,
a payload or a cost: their spells are paced by their cooldowns and the global cooldown, which their own `combat`
attachment keeps, and a cast-time spell's bar reaches every tracking player through the cast payloads, as a
player's does. A mob's AI (W3's goal library, W5's boss phases) decides when to cast; until then `/execute as <mob>
run qa spell cast <spell>` drives it. Three targeting types let a mob choose its target, and only `npc_only` spells
use them (the pipeline checks it): `current_target` (`spell/CurrentTargetTargeting`) takes the mob's attack target
(`Mob#getTarget`), checked as an `enemy` target is; `random_player` and `farthest_player` choose among the players in
range and in sight that the mob may attack (`Targets#playerTargets`: alive, neither in creative nor spectator mode,
not invulnerable, not its ally), at random or the farthest from its eyes. Given an entity to aim at, as a cast time's
check before its effects is, they check that one instead of choosing again, so a cast-time spell hits the player it
chose. `arena_point` comes with the first boss that needs it. `NpcCastGameTests` casts all three, the farthest one with
a cast time.

**In code (C3a-1):** `spell/SpellCaster` casts instant spells for any living caster; a player at the level their
spellbook knows, a mob at level 1. It refuses a cast, paying nothing and running nothing, with a `spell/CastFailure`
(research SP-3; `spell/CastTexts` turns each into a text, C3b), checked in this order: the caster is dead or a spectator, the spell
does not exist, a player casts an `npc_only` spell or one their spellbook does not know, the spell's own cooldown
runs, the global cooldown runs and the spell is on it, the targeting finds no valid target (`spell/Targets`: in range
from the caster's eyes to the target's box, and in vanilla's line of sight), a player lacks the cost. Otherwise the
cost and the cooldowns apply (every spell is on the global cooldown, [11.5](#115-resources-cooldowns-modifiers)), then
every effect runs on the target with an `EffectContext` (caster, spell, spell level, random source; C3a-3 adds the
entity that delivers it, and C3a-4 the proc origin, [12](#12-talents)). Allies (`Targets#allied`) are the caster, its
team mates and tamed pets (vanilla's `isAlliedTo`), and for a player every other player, as M1 has no PvP; everything
else is an enemy. Mobs pay no cost (C3a-4 kept it so: their cooldowns pace them). `/qa spell` drives it until the spell
bar exists.

**In code (C3a-2):** a spell's `cast` (`spell/SpellCast`) is `instant`, `cast_time` (a duration) or `channel` (a
duration that is a whole number of intervals), and the two timed types may set `castable_while_moving` and `lock_on`.
`SpellCaster` refuses a cast while one is in progress (`already_casting`, checked before the cooldowns). After every
other check a timed spell starts the global cooldown at once, as in WoW, so it runs during the cast, and pays its
cost (RLM-403, Matěj 2026-10-24); a channel also starts its own cooldown then, a cast time only when it completes.
`spell/Casting` keeps the casts in progress and ends them from the server tick (`ServerTickEvent.Post`): Cast Time
Reduction (at most 50 %, its stat's cap) shortens a cast time, and a channel's interval and its seconds, so a channel
keeps its tick count and its number of payments (`SpellScaling#castTicks`, whole ticks, at least one): one for every
second its data lasts, begun or whole, the first when it begins (with the cost up front, if any) and each later one as
its second begins, after the ticks due then; a pool short of the cost ends it as `not_enough_resource`. **A channel
whose ticks Cast Time Reduction multiplies** (`cast_time_reduction: adds_ticks`, `SpellCast.Haste`; Matěj, 2026-11-01,
RLM-572: Blizzard) keeps its duration and its whole seconds and runs round(ticks × (1 + reduction)) ticks, halves up
(`SpellScaling#moreTicks`: Blizzard's 8 waves in 8 s, 10 with 20 or 25 %), spread evenly over it, each at the nearest
whole tick and the last at its end (`SpellScaling#channelTickAt`); every channel schedules its ticks so, which for a
shortened one is its interval times the tick. Moving never interrupts a cast (it slows
the caster, ADR 0039); death, a dimension change, logging out, the caster's removal and a cancel
(`Spells#cancelCast`, `/qa spell cancel`) do. At its end a cast time checks the target again (`SpellCaster#recheck`:
alive, then the targeting's range, line of sight and enemy or ally; a spell that locks on only needs its target alive
and in the caster's dimension), and a channel checks the target before every tick, run at the end of each interval.
Every end is a `spell/CastEnd` (completed, an interrupt, or the failed check), sent to the caster and its trackers as
`CastEndedPayload` and posted on the game bus as `CastEndedEvent`, which the QA mod logs for `/qa spell show` and the
GameTests (`CastGameTests`). The effects run on the first server tick at or after the cast's end time.

**In code (C3a-3, RLM-211 and RLM-243):** a cast aims at an entity, a point or nothing (`spell/SpellAim`, what the
spell bar's payload will carry), and its targeting resolves that into a `spell/SpellTarget`: an entity (`self`,
`enemy`, `ally`), a point (`ground_point`) or a direction (`direction`), each with a position and a direction from
the caster's eyes. A ground point lands where spell aiming (below) puts it; a direction points at what was aimed at, or
else where the caster looks, and its position is its range along it or the first block in the way. Only an entity
target is checked again before a cast time's effects and a channel's ticks, and seen afresh then (`SpellTarget#now`),
so a projectile flies at where the target stands at the end of the cast (`SpellAimingGameTests`, a husk that steps aside
during a mob's `test_targeted_missile` cast, RLM-484); a direction from the caster's look follows the
look then (spell aiming, below); a point, or a direction aimed at something, stays as it began. **Moving slows, it
never interrupts** (RLM-261,
[ADR 0039](decisions/0039-a-cast-slows-its-caster-instead-of-moving-interrupting-it.md)): a cast-time or channelled
spell that may not be cast while moving gives its caster the transient movement speed modifier
`Casting#CAST_SLOW` (`realmforge:cast_slow`, −50 % `ADD_MULTIPLIED_TOTAL`, [ADR 0047](decisions/0047-the-cast-slow-halves-the-casters-speed.md)) from its start until
it ends, however it ends; a spell with `castable_while_moving` leaves the caster at full speed. The modifier is no
status effect: no icon, no particles, milk does not clear it, and it is never saved, so a crash leaves none behind.
Players and mobs are slowed alike. Such a cast also stops its caster's sprint when it begins and keeps it from
sprinting until it ends, as an item that slows its user does (RLM-371,
[ADR 0057](decisions/0057-a-cast-that-slows-its-caster-stops-its-sprint.md)), so a caster who sprints into it moves
at half its walking speed too: the server stops the sprint at the start and at every tick of the cast
(`Casting#blocksSprint`), and the player's client (`client/spell/ClientCasts`, in NeoForge's
`MovementInputUpdateEvent`, before vanilla starts a sprint) stops it, lets go of the sprint key and forgets the double
tap of forward (`LocalPlayer#sprintTriggerTime`, opened by an access transformer, [19.3](#193-mixins-and-access-transformers)).
After the cast a held or toggled sprint key sprints again. A player's client moves the player, so a modified client
can ignore the slow and the sprint stop as it can ignore vanilla's Slowness. A spell's `realmforge:knockback`
interrupts the target's cast explicitly (`CastEnd.KNOCKED_BACK`), unless it may be cast while moving.
`CastGameTests` covers the slow and the sprint stop, and `SpellEffectGameTests` the knockback.

**In code (spell aiming, RLM-344 and RLM-346; [ADR 0052](decisions/0052-spells-aim-with-the-crosshair.md)):** spells
are aimed, not targeted, unless their data keeps a target (Matěj's playtest of C3b, 2026-10-21: "cast anytime, aim
with the cursor", as Iron's Spells does).

- **Directions** cast at any time. `client/spell/SpellTargetPicker` aims a direction spell at nothing, so the server
  takes the player's look, which the crosshair shows (`DirectionTargeting` resolves it as `SpellTarget#look`). Such a
  target follows the look through a cast time or a channel: `SpellTarget#now(caster, targeting)` resolves it again
  from the caster's look before the effects run, so a bolt leaves where the crosshair points as the cast completes,
  and a channel's every tick where it points then. A direction aimed at an entity or a point (a mob's AI, `/qa spell
  cast_at`) stays as it began.
- **Ground points** (`GroundPointTargeting`, `spell/GroundPoints`) are never refused for range. Aimed at nothing, the
  spell lands on the block the look hits within range; with none in range (farther, or the sky), at the point at the
  range along the look, League of Legends' clamp cast. Either way it lands on the ground below that point: the search
  starts just out of the face the look hit (`GroundPoints#offFace`, a thousandth of a block) and goes straight down to
  the first block that stops movement, ignoring water as the crosshair does, so a wall's face lands at its foot, a
  ceiling on the floor beneath it and a point in the air on the ground under it, however far down; above the void, at
  the point itself. Aimed at an entity in range it lands at its feet, if the caster sees the entity; at a point in
  range, on the point, which must be in sight (`NO_LINE_OF_SIGHT` otherwise); at either beyond the range, clamped
  along the line toward it (`GroundPoints#clamp`) as the look is. The landing needs no line of sight: the spell comes
  down from above (its visuals are C6's). It is placed when the cast begins and stays, as in WoW and League of
  Legends, so a cast-time area is a telegraph players can read.
- **Targeted spells** (`enemy`, `ally`) take the entity the client finds under the crosshair (an ally spell without
  one takes the caster), or the one aim assistance picks (below), within the spell's range, or for a melee spell's
  enemy (`melee: true`) within the caster's melee reach (`SpellTargeting#reach(caster)`).
- `SpellAimingGameTests` casts bolts and ground spells at the sky, a wall, a ceiling, a point beyond range, a mob behind
  a low wall, passive and hostile mobs, an invulnerable mob and an ally, and turns a caster during a cast time;
  `GroundPointsTest` covers the clamp.

**In code (aim assistance, RLM-345; [ADR 0055](decisions/0055-aim-assistance-for-a-players-enemy-spells.md)):** every
spell a player aims at an enemy goes to a hostile mob near the crosshair (Matěj, 2026-10-27, the answers to
[the design document](design/spell-aiming.md)'s questions). `spell/AimAssist` picks, always on the server.

- **The pick** (`AimAssist#enemy`, `#ally`): the first entity under the crosshair in front of every block (direct aim,
  `ClipContext.Block.OUTLINE` as the crosshair's own pick) wins, a passive one too. Otherwise the candidates in sight
  (`hasLineOfSight`) within 32 blocks (`AimAssist#REACH`), alive, visible, pickable, and enemies that can be damaged
  (`canBeSeenAsEnemy`) or allies (`canBeSeenByAnyone`), whose hitbox (with its pick radius) the look misses by at most
  its distance along the look / 8 (`AimAssist#MISS_PER_BLOCK`, `#miss`: the smallest growth of the box that the look's
  line meets). An enemy must be hostile (`AimAssist#hostile`): a neutral mob (`NeutralMob`) only while angry at the
  player or targeting them, any other mob while it targets them, every other monster (`Enemy`); passive mobs get no
  help (Q6). `AimAssist#choose` ranks them in order, each rule breaking only the ties above (Q2): a boss's priority
  adds (a flag a boss's fight may set later; none yet), a boss (`#c:bosses`), below 25 % health, the current target (the
  `combat` attachment's `CombatState#isCurrentTarget`: the entity a player's targeted cast aimed at, or their last
  `CombatEvent.Hit` victim, within the in-combat time, server only, never saved or synced), a higher rank (the kill XP
  multiplier, which `character` hands over through `stats/MobRanks`, [4.4](#44-dependencies-between-features)), a
  higher level, the smallest miss for its distance, then the nearest. `AimAssistTest` covers the cone, the ranking and
  the passive-mob rule.
- **Targeted spells:** `spell/SpellBar` assists an `enemy` or `ally` spell whose payload names no entity, up to the
  spell's range or 32 blocks, whichever is shorter; with none, an enemy spell is refused (`no_target`) and an ally
  spell takes the caster. An entity the client names must lie in front of the player (`SpellBar#inView`: within 90
  degrees of the look, the widest view a client can have), or the cast is refused as `invalid_target`. Mobs, procs and
  `/qa spell` casts aim as before.
- **Bolts** (`ProjectileEffect#homing`): a player's projectile, launched by the player themselves, that follows the
  look is assisted as it leaves (an instant bolt at the cast, a cast time's at its end, each missile of a channel at
  its tick, all from the look then), and one aimed at an enemy entity homes in on that enemy. It leaves toward the
  enemy's middle and turns toward it every tick ([11.3](#113-spell-entities)). A mob's projectile, a direction aimed at
  an entity or a point, and one an area or another projectile launches fly straight.
- **The sticky target** (`SpellCaster#stickyRange`): a player's cast-time or channelled spell on an `enemy` or `ally`
  that does not lock on keeps its entity until the cast ends, beyond the spell's range, and `Casting` ends it at once as
  `out_of_range` when the target goes more than twice the range away, or as `target_lost` when it dies (Q3: no new
  pick; the cast bar says "Target lost", RLM-468). `SpellCaster#recheck` then accepts the target up to twice
  the range, in sight. A spell that locks on keeps its target anywhere in the caster's dimension, as before.
- **The target circle:** while a player casts a cast-time or channelled spell, `Casting` names to their client, when
  it changes, the mob the spell will hit (`CastTargetPayload`): the cast's entity target, or for a direction from the
  look whose spell launches a projectile, the mob `AimAssist#enemy` picks now, every tick, so the circle follows the
  crosshair through Fireball's cast ([11.6](#116-client-side)).
- **The Highlight Spell Target key** (RLM-468; `spell/TargetHighlight`): while a player's highlight is on (the key
  toggled on, or held), their client says so (`HighlightTargetPayload`, when it goes on and off), and every server tick
  the server names to it, when it changes, the mob `AimAssist#enemy` picks now within 32 blocks
  (`HighlightedTargetPayload`), with no cast and no spell on the bar. Going on always sends the pick at once, "no mob"
  included (RLM-521), so it replaces an answer to an earlier "on" that reached the client after it went off. The server
  picks because only it knows a mob's target and a neutral mob's anger. The state is kept by player id, so a respawn
  keeps a highlight that is on, and dropped at logout.
- `SpellAimingGameTests` covers an assisted bolt beside the crosshair, one beyond the cone or toward a cow, one after a
  moving husk, the bar's assisted pick and its view check, the sticky target beyond the range and beyond twice it, and
  a sticky target that dies with its "Target lost", and the highlighted mob, also "no mob" said at once when it goes on
  again (RLM-521).

**Kept targets (W3 revision, RLM-33):** a timed spell may keep its entity target through the cast instead of only
checking it before its effects. With `keep_sight`, `Casting` checks the caster's line of sight to the target every
tick and ends the cast at once when blocks come between them (`CastEnd.NO_LINE_OF_SIGHT`); with
`keep_range_percent`, the target must stay within the spell's range for that share of the cast, or the cast ends at
once (`CastEnd.OUT_OF_RANGE`), and past it the range no longer matters, not even before the effects
(`SpellCaster#recheck` then needs the target only alive, in the dimension and in sight). A spell that locks on keeps
neither. A cast's `sound` plays from the caster when the cast begins (an instant spell's as its hands push, a
swing's as it begins), a channel's `tick_sound` at each of its ticks, a melee shape's `sound` once where the first
enemy it strikes stands, and a cast-time or channelled cast that a stun, a knockback or another cast cuts plays
`realmforge:spell.cast.interrupt` (`Casting#fizzles`: a fade, as what gathered fades; never a swing, a death or a
logout; RLM-445). A cast time whose `visuals.forming` forms
its projectile (`grow` or `storm`, `SpellVisuals#formedProjectile`) launches its first effect's projectile from the
caster's raised hands (`SpellVisuals#formPoint`, the caster's body
facing) toward the target's middle, where its clients drew it forming ([11.6](#116-client-side)). A cast-time or
channelled spell's `animation` says how a custom mob moves its arms while it runs (`SpellCast.Animation`: `raise`, the
default, or `slam`; a quadruped's `crouch`, its default, or `curl`, [14.2](#142-custom-mobs)); players' casts ignore it. The Hewn Chanter's
Stoneform keeps sight for the whole cast and range for its first half (Matěj's playtest, 2026-10-23);
`CustomMobGameTests` covers both.

### 11.3 Spell entities

Registries freeze at startup, so variety lives in data: one generic projectile entity type and one generic area
entity type (persistent ground zones), configured by the spell (speed, size, visuals, effects on hit). A new entity
type only for genuinely new behaviour.

**In code (C3a-3, RLM-211):** `spell/SpellEntities` registers `realmforge:spell_projectile` and
`realmforge:spell_area`; the spell's effects create them.

- **`realmforge:projectile`** (`ProjectileEffect`, `SpellProjectile`): launched from the caster's eyes along the
  target's direction at its `speed` (blocks per second), straight, without gravity or drag, with a hitbox of its
  `size`. It stops at the first living entity in its way that is neither the caster nor one of its allies (who let it
  pass, as spectators and non-living entities do) and is gone (RLM-344, [ADR
  0052](decisions/0052-spells-aim-with-the-crosshair.md)): an entity that can be damaged, hostile or passive, takes its
  own effects; one that cannot (`LivingEntity#canBeSeenAsEnemy` false: invulnerable, a player in creative mode) stops
  it untouched, and so does one of the entity type tag it `spares` (`#realmforge:stone_creatures`: Stoneform spares
  the Hewn). A block stops it without its effects. **Homing** (aim assistance, RLM-345,
  [11.2](#112-casting-server-authoritative)): a player's projectile can home in on an enemy (`SpellProjectile#homing`,
  server only): every tick it turns toward the enemy's middle by at most 6 degrees (`AimAssist#TURN_PER_TICK`,
  `AimAssist#turn`) at the same speed and sets `needsSync`, so its clients get the turned velocity and position at once
  and draw the curve; it flies on straight once the enemy is dead, gone, in another level or behind it. **Nothing flies
  forever:** it has no lifetime unless its data sets `lifetime_ticks` (at most 10 s), and it is removed above the build height (its bottom above the top of the world's
  highest block) while it does not fly down (RLM-446: a caster on the top block layer, or flying above it, still hits a
  mob below), where entities stop moving (its next position not entity-ticking,
  `ServerLevel#isPositionEntityTicking`: beyond every player's simulation distance, which equals the render distance by
  default, or in a chunk that is not loaded; `checkDespawn`, which the server calls even where entities no longer
  tick, removes one left behind), and in the void (vanilla's `Entity#checkBelowWorld`, 64 blocks below the
  bottom). Its `model` and its `trajectory` are parts of the
  spell visuals kit (below), and its impact where it hits a block or an entity is the spell's look's.
- **`realmforge:area`** (`AreaEffect`, `SpellArea`): a zone at the target's position (the caster's feet, an enemy's,
  a ground point) with a `radius`, which runs its own effects on every enemy (or, with `affects: allies`, ally)
  standing within the radius of its middle, from half a block below it to 3 blocks above: on its first tick, then
  every `interval_ticks`, once per interval of its `duration_ticks` (a whole number of intervals). With `affects:
  allies` it may name its `kin` (RLM-754), an entity type tag: a mob has no allies of its own, so its area helps the
  entities of the tag in its sight, never itself (the Hewn Chanter's Stone Ward on `#realmforge:stone_creatures`). It acts as it
  appears (RLM-436): Test Scorch, 3 s of 1 s, pulses at 0, 1 and 2 s and is gone at 3 s. Its client draws its ring
  from its first tick: dust in the area's `ring_color` (synced with its radius; Astone's grey, RLM-491), or purple
  sparks without one, until C6 (RLM-29).
- **A bolt's splash** (RLM-399, Matěj, 2026-10-24; `ProjectileEffect.Splash`): a projectile with a splash explodes where
  it hits an enemy: the caster's other enemies whose hitboxes lie within its radius of the target's take its effects too,
  its damage at the splash's share (the Mage's bolts: 1 block, 50 %) and every other effect at full strength (Burning,
  Slowness, spell penetration), and its impact's particles burst over the whole of it, on its clients. Each of Arcane Missiles' missiles
  explodes on its own. A passive spell may widen a named spell's splash from a rank on (`splash_radius`,
  `Passives#splashRadiusBonus`, RLM-542: Improved Frostbolt's rank 3 adds half a block to Frostbolt's, Matěj,
  2026-10-31).
- **`realmforge:melee`** (RLM-399, `MeleeEffect`, `MeleeShape`): a melee spell's hit shape in front of the caster:
  one of Better Combat's sword hitboxes at the caster's **melee reach**, its entity interaction range (3, 5 in creative
  mode; vanilla's 3 for a mob without the attribute), so a melee spell hits where a melee attack does and **every melee
  spell grows with the reach** (Matěj's playtest of 2026-10-31). **The default melee hit shape is the `swing`**, Better
  Combat's sword slash: 2 × reach wide, reach / 3 tall, reach deep and 120° (Slam, Reckless Strike); the `stab`, its
  sword stab, is reach / 2 wide and tall and as deep (Shield Bash). Better Combat 3.2.2's rules, read from its jar
  (`WeaponHitBoxes`, `TargetFinder`): the box lies in the frame of the look, so it tilts with the pitch, from the eyes
  lowered by 15 % of the caster's height to the reach ahead; an enemy is struck when its hitbox touches the box (a
  separating axis test) or the box holds its middle, its nearest point is within the reach of that origin, and for a
  swing its middle or nearest point is within 60° of the look. A weapon's own Better Combat range bonus is not added
  (a sword's is 0). Every enemy struck takes its effects, the same for each, so most melee spells hit an area and need
  no target (Matěj, 2026-10-24 and 2026-10-30); single target stays for spells like Execute, whose `enemy` targeting
  says `melee: true`: the target must be in the caster's swing instead of within a range (`EnemyTargeting`), and the
  spellbook reads "Melee range" for both. **Cover:** never through a wall, and an enemy more than half behind
  blocks is spared: of 27 points spread through its hitbox, at least half must have no block between them and the
  caster's eyes (Matěj's rule; Better Combat hits a mob whose middle or nearest point a ray reaches). With vanilla's
  hitbox display on (F3 + B), clients draw the shape of every swing in progress as outlines, the box and a swing's 120°
  arc (`client/render/SwingShapes`, a debug renderer of NeoForge's `RegisterDebugRenderersEvent`). Better Combat's own
  F3 + B box shows the hitbox of the player's *next* attack (it reads the combo count after the swing raised it), so
  after the first slash it draws the second's, and after the second slash the stab's. `SwingAndSplashGameTests` covers
  the shapes, the reach, the hit moment, a stun's refund, the splash, a wall and a corner; `MeleeShapeTest` the
  geometry.
- **`realmforge:cone`** (RLM-542, `ConeEffect`, `ConeShape`): a cone along the caster's look, `range` blocks long and
  `angle_degrees` wide (Cone of Cold: 5 blocks, 60°), from a melee shape's origin (the eyes lowered by 15 % of the
  caster's height), so it tilts with the pitch. An enemy is in it when its hitbox's nearest point lies within the range
  of the tip and its middle or its nearest point within half the angle of the look, a swing's angle rule with a range of
  its own. Every enemy in it takes its effects, the same for each, with a melee shape's cover rule (never through a
  wall, none more than half behind blocks); it needs no target, so its spell targets `self`. Its optional `sound`
  plays from the caster and its `particles` block's break particles fill it, placeholders until the Frost visuals
  (RLM-544). `FrostTreeGameTests` covers Cone of Cold's cone, `ConeShapeTest` the geometry.
- Both deliver their effects themselves: the hit's direct entity is the projectile or the area, its causing entity
  the caster, so kill credit and the hit direction work as for an arrow. Their effects read the caster's stats when
  they land; no snapshot is taken at the cast, as nothing (passives, procs) needs one yet. A spell entity ends when its
  caster leaves its level (logs out, changes dimension, a mob that died and was removed).
- **Never saved:** they carry a live cast (the caster, the spell), so a chunk that unloads or a server that stops
  drops them (`shouldBeSaved` is false), they use no portal, and commands cannot summon them. Their size is
  synced, and a projectile's spawn carries what its clients draw it and fly its path from (NeoForge's
  `IEntityWithComplexSpawn`, below); the client moves them and draws a projectile's model and trail and an area's
  ring of particles (`client/render/SpellEntityRenderers`), until the area styles (RLM-443). Their names, "Spell
  Projectile" and "Spell Area", come from `content/texts/entity.yaml` (RLM-259) and show where the game prints an
  entity's own name (F3, `/data`).
- **The other effect types:** `apply_effect` (a status effect from the caster, one of ours from `content/effects/`
  or a vanilla one, remembering who applied it ([11.4](#114-status-effects)), at most 10 minutes, as a buff may last
  long (Matěj, 2026-11-03: Battle Shout's), while combat effects keep a short time scale (research SP-8); never an
  instant one, which vanilla applies on every tick of its duration: the validation refuses
  them, RLM-260) and `remove_effect` act on an entity; `teleport` moves the caster to the target's position (a ground
  point, the end of a direction's ray with its feet where its eyes would be, an entity's feet), stepping back toward
  the caster until its box is free, or not at all; `dash` throws the caster toward the target, or along a direction,
  with a burst of speed in blocks per tick, `strength_per_level` more per rank and with an upward `lift` if it has one,
  or `backward` (RLM-805, with a direction only), against the caster's yaw alone, so looking up or down never changes
  where the leap goes; `knockback` pushes its target along the spell's direction (away from the
  caster, along a projectile's flight, out from an area's middle) with vanilla's knockback, which Knockback Resistance
  weakens, and interrupts its cast. A player moves itself, so a dash or a knockback reaches it as a velocity its
  client applies; the server moves mobs. `SpellEffectGameTests` casts these.
- **`realmforge:summon`** (`spell/SummonEffect`, RLM-818) brings `count` mobs (at most 8) of the entity type `entity`
  onto free spots within `radius` blocks across the ground of the target's position (the caster's feet, an enemy's, a
  ground point). A spot is a block's middle with a solid floor, room for the mob's own size and no other creature in it,
  at most 3 blocks above or below the caster's feet; the caster need not see it, but a
  decoy's spot must be in sight, as a blink's must (RLM-827: an image behind a wall fools nobody). A caster that implements
  `spell/CasterBounds`, as a `BossMob` does with its arena, summons only inside them. A mob without a spot is left
  out, and a cast brings only as many as `max_alive` (at most 16; `count` by default) leaves room for among the spell's living
  summons of that caster: at the cap the spell is not ready, so a boss casts its next ability. A spell has at most one
  summon effect, since its summons share that cap.
  - **Whom it belongs to:** the attachment `realmforge:summoned` ([7](#7-player-state)). `spell/Summons` answers for
    other code: an owner's living summons (`of`), a mob's owner (`owner`), and `removeAll`. It keeps the loaded summons
    by identity, so asking costs no search through the level.
  - **Level:** its owner's, a player's character level (the first level source, [14.1](#141-mob-levels)).
  - **Its side:** a summon, its owner, its owner's other summons and its owner's allies are allies (`Targets#allied`, so
    for spells, on the client too), never target one another (`LivingChangeTargetEvent`) and never hurt one another
    (`LivingIncomingDamageEvent`, cancelled first). It fights what its owner fights: a mob's target; for a player, the
    enemy they last hit or aimed at while the in-combat window lasts, or else whoever hurt them last. While its owner
    fights nobody, it picks enemies as its kind does.
  - **It pays nothing:** no character XP, experience orbs, coins or loot (its drops, its equipment included, are
    cancelled). A kill still counts as one for everything else: a window opened by a kill, Execute's refund.
  - **Its end:** it never despawns by distance, but goes, in the burst of its spell's look, when its `lifetime_seconds`
    are over, when its owner dies or, a boss, resets, when its owner has been out of its level for 5 s, and at once when
    it loads from a save without its owner in the level. One that loads together with its owner (a mob's chunk) stays,
    within the cap. The server sends this burst's particles, since a summon may be any entity type, whose client knows no
    look; everything else about a look stays on the client.
  - **What comes out of a summon** is one too: a conversion copies the attachment, a slime's split children get it. It
    brings no jockey or mount and picks nothing up.
  - `SummonGameTests` cover it with the test spell `test_titan_summon`, two Hewn Sentinels.
- **Decoys** (`spell/Decoys`, RLM-822) are the summons of a `realmforge:summon` with `decoy: true`: mirror images that a
  player tells from their owner only by hitting them. A decoy keeps every rule of a summon above. Nothing more is saved
  for it: whether a summon is a decoy is read from its spell, on the client too.
  - **Its state is its owner's:** name (a custom name), level, maximum health, armor and share of health, compared every
    tick and written where they differ, so Neat's card, Jade's tooltip and a target's health conditions read the same on
    both. Its mob gives the look: one with `model.like` its owner ([14.2](#142-custom-mobs)), of its owner's variant
    (`spell/Lookalike`).
  - **Nothing hurts it.** The first hit of a player, of a player's spell or of a player's summon bursts it, whatever it
    does: gone in its spell's look with its mob's death sound, and the hit, with whatever else that spell does to it, is
    over. A spell's effects ask in `EntityEffect#apply`, so one without damage bursts it too; every other hit asks in
    `LivingIncomingDamageEvent`, after a stunned or disarmed attacker's miss. An area or a splash that also reaches the
    owner hits the owner as ever. Falls, walls, fire and other mobs' hits do nothing; the void and `/kill` end it at once.
  - **Its damage** is `decoy_damage_percent` of what it would deal, 0 by default, and then its hits are cancelled. What it
    left ticking keeps that share after it is gone (`EffectSource#damage`, and a stack's total).
  - **It is no boss,** whatever its owner is: no boss bar, arena or fixed level, and the pipeline refuses a boss's mob as
    one. What treats a boss differently in a way a player could see asks `Decoys#stoodFor`, which names the owner: Neat's
    card ([19.4](#194-optional-integrations)) and aim assistance. Its name tag shows only if its owner's would
    (`client/render/DecoyNameTags`).
  - `DecoyGameTests` cover it with the test spells `test_titan_decoy` and `test_sentinel_decoy`. How the test titan looks
    among its decoys, in the whole pack: [picture](pictures/decoys.jpg) (above, the titan stands in the middle; below, a
    decoy).
- **`realmforge:blink`** (`spell/BlinkEffect`, RLM-821) moves the caster, a player too, at once to a random free spot,
  whatever the spell targets.
  - **Where:** within `radius` blocks (2 to 32) across the ground of the middle of the caster's bounds
    (`spell/CasterBounds`: a boss's home) and inside them, or of the caster itself without bounds. A free spot is a
    summon's (`spell/StandingSpots`: a solid floor, room for the caster's size, no other creature, at most 3 blocks above
    or below that middle), on another block than its own, and **in sight** of that middle or of the caster, at the
    caster's eye height: a boss's arena is a ball that usually reaches past its room, and this keeps a blink from going
    through the room's walls, floor or roof.
  - **How far from its enemies:** the first of up to 32 random free spots at least `min_distance` (0 to 16, 4 by default)
    from what the caster fights (`Summons#enemyOf`: a mob's target, a player's last enemy) and from every player inside
    its bounds; when none is, the one farthest from its target. With no free spot at all the caster stays, and the
    spell is on cooldown all the same.
  - **`with_summons`:** every living summon of the caster jumps in the same cast, each to a spot of its own.
  - **Its show:** the spell's look bursts where each of them left and lands (`spell/LookBurst`, sent by the server, as a
    summon's end is), and the spell's own sound plays where the caster left and where it lands: `SpellCaster` leaves an
    instant blink's sound to the effect, since a sound that follows the caster would leave with it.
  - `BlinkGameTests` cover it with the test spell `test_oracle_blink`: a hundred blinks in a closed room, the arena,
    the distance, a lone block, summons and a player.

**The spell visuals kit (RLM-439, parts 1 and 2: RLM-639, RLM-640;
[ADR 0073](decisions/0073-spell-visuals-are-reusable-parts-in-data.md),
[ADR 0075](decisions/0075-spell-models-are-drawn-cube-by-cube-and-fire-waits-for-dynamic-lights.md),
[design](design/spell-visuals.md)).** A spell's look is a combination of parts, each defined once in `content/` and
named by id, so Frostbolt and Fireball share a model and a trajectory and differ in their look. The engine comes in
three parts: the kit as content and what the server runs (RLM-639), the GeckoLib models and the forming in the
caster's hands (RLM-640, [11.6](#116-client-side)), and the instant spells' animation with its no-melee window and
the `release` and `channel` animations (RLM-641, [11.2](#112-casting-server-authoritative),
[11.6](#116-client-side)).

- **A look** (`realmforge:spell_look`, `spell/SpellLook`, `content/spell_looks/`: frost, fire, arcane, stone,
  physical) is what
  makes an element recognisable: its `colors` (lightest first, at most 16; frost's are Matěj's range of 2026-10-29,
  #B8E2F4 through #8DCFEC to #6ABCE2), the particles of a projectile's `trail` (`per_block`, at most 3) and `burst`
  (`count`, at most 24) and of the `swirl` round a forming one (`per_tick`, at most 8, and at most 80 alive: its rate
  times its particle's longest life), the trail of a weapon move, its `swing` (`per_tick`, at most 6, and at most 30
  alive, RLM-444, [11.6](#116-client-side)), its `light` (`world`, the light where a model is; `glow`, five light levels
  above it, frost's; `emit`, full brightness, fire's, which lights the blocks round it once the pack has dynamic
  lights, ADR 0075) and its `impact_sound`.
  - **Each of the four is a list of emitters** (RLM-440,
    [ADR 0080](decisions/0080-a-looks-trail-burst-and-swirl-are-emitters-with-colours-of-their-own.md), at most
    `SpellLook.MAX_EMITTERS`, 3), which share that budget (the pipeline's validation and the codec both add them up): frost trails motes and a little snow and
    shatters into shards and a puff of snow; fire trails embers, flames and black smoke and bursts into them; arcane
    trails motes and sparkles and bursts into them round one widening ring. An emitter may name `colors` of its
    own, which its particles take instead of the look's (`SpellLook#color(random, own)`): fire's smoke is black, its
    embers orange, the physical look's swing trail light grey (Matěj, 2026-10-29) though its school's colour is
    #B2560D. A burst emitter's `spread` scales how far from the middle of the hit its particles appear and how
    fast they fly out; at 0 they stay still there (arcane's ring).
  - **Its material** is one tileable 16 x 16 texture, `textures/spell/material/<look>.png`
    (`SpellLook#material`), that every model of the look is drawn with, as a block's faces take a block texture: its
    art from `art/textures/material/<look>.png` (`art/approved.py`, [art/README.md](../art/README.md)), or a
    placeholder that `rf gen` writes until it has one, soft patches in the look's colours on a lattice that wraps
    round the tile (`generate/textures.py`). No look has art yet: the three materials are still
    to be drawn (RLM-679).
- **A model** (`realmforge:spell_model`, `spell/SpellModel`, `content/spell_models/`) is a projectile's shape: its
  `shape`, its `scale` (its width as a share of the hitbox) and how it turns in flight (`tumble`, or `forward` along
  the flight with a spin). Its shape is the `orb`, three crossed slabs (`client/render/SpellOrbs`, a model layer of
  our own whose faces take the material pixel for pixel; it repeats, as a texture does unless its metadata clamps
  it), the placeholder of a model without art, or `cubes`, a GeckoLib model of at most 64 cubes
  (`SpellModel#geometry`: `assets/realmforge/geckolib/models/spell/<id>.geo.json`), whose width is the larger of its
  extents across its length. `rf gen` writes that model from its source, `art/models/spell/<id>.geo.json`
  (`tools/realmforge_tools/art/spell_models.py`): Bedrock geometry from Blockbench or from a script, checked (the
  cap, a size above 0 on every side, no rotated bones, since the game draws the cubes and not the bones) and with
  every face of every cube mapped onto the 16 x 16 material pixel for pixel, each cube from another corner of the
  tile, so a model needs no texture of its own. Validation refuses a `cubes` model without its source and a source
  no `cubes` model names. The first three, each written by a script (RLM-440, RLM-441, RLM-442, after Matěj's
  sketches of 2026-10-29): the `ice_chunk`, Frostbolt's, a short fat icicle of 38 cubes, its point first; the
  `fire_ball`, Fireball's, a round lumpy ball of 41 cubes that turns over; and the `crystal`, Arcane Missiles', a
  six-sided shaft of 15 cubes with a long point, which spins about its flight. They took the place of the
  placeholder `chunk`; the orb stays for the projectiles without a model of their own (Ice Lance, Stoneform, Astone's
  boulder).
- **A trajectory** (`realmforge:spell_trajectory`, `spell/SpellTrajectory`, `content/spell_trajectories/`) is how a
  projectile flies, and it is gameplay: `SpellTrajectory#velocity(aim, tick, seed)` gives a tick's step and
  `#position` adds the steps up, a pure function of the launch point, the aim, the ticks flown and the seed.
  `SpellProjectile#tick` moves by that step on the server and on its clients alike, so they fly the same path. The
  aim is the velocity of the line it flies along: homing turns it on the server (`needsSync`, so the clients get the
  turned velocity at once and take it as their aim, `SpellProjectile#lerpMotion`), and a later kind would add its
  offset to that line. The only kind is `straight` ([ADR 0052](decisions/0052-spells-aim-with-the-crosshair.md)): its
  step is the aim, whatever the seed. A projectile that names no trajectory gets `realmforge:straight` (the pipeline
  writes it into the data).
- **A particle** of ours (`content/particles/`: mote, shard, ember, the fleck of the swirls, since RLM-440 flake, flame,
  smoke, sparkle and ring, and the streak of the swing trails, RLM-444) is a shape, one to eight greyscale 8 x 8 frames
  written as pixel rows, with how it moves (`lifetime_ticks`, `size`, `gravity`, `friction`, `glows`) and whether it
  lies along the way it is sent off instead of level on the screen (`along_flight`: the streak). `GeneratedParticles`
  registers a particle type per shape whose options are a colour, vanilla's `ColorParticleOption`
  (`spell/TintedParticles`), and the client's provider (`client/particle/TintedParticle`,
  `RegisterParticleProvidersEvent#registerSpriteSet`) tints it, plays its frames over its life and fades it out. They
  are spawned on the client only, through `Level#addParticle`, so they follow vanilla's Particles option; no particle
  crosses the network.
- **A spell names its parts:** `visuals: {look, forming, impact_sound}` on the spell (`spell/Visuals`), `model` and
  `trajectory` on each projectile (`ProjectileEffect`). A projectile with a model is drawn with its look's material;
  one without has no body, only the look's trail, so validation refuses a projectile with neither a model nor a look
  with a trail (it would fly unseen until its burst); a spell without visuals keeps the old trail of sparks (the test
  spells). `forming` is what shows in the caster's hands during the cast ([11.6](#116-client-side)): `grow` (the
  model grows there cube by cube, Matěj's choice of 2026-10-29), `storm` (it scales up as a whole, grow's fallback)
  or `hands` (only the look's swirl, for a channel such as Arcane Missiles); a projectile that forms flies from the
  hands (`SpellVisuals#formedProjectile`).
- **A projectile's spawn data** carries what its clients need: its spell's look and its model (each optional), its
  trajectory, its aim, its seed, the ticks it has flown (for a client that starts to track it mid-flight) and how
  far its impact bursts (its splash's radius with the caster's passive bonus, or a small puff).
- **Trail:** every client tick the projectile spawns its look's trail, each emitter's `per_block` particles a
  block, each in one of its emitter's colours, along the step before the one it just flew: its client draws it
  between its last two positions, so a particle on the newest step would hang in front of the model (RLM-440). It
  starts after the projectile's second tick of flight: a bolt leaves from its caster's eyes, and a particle spawned
  there would fill the caster's own screen.
- **Impact:** the server plays the impact's sound (the spell's own `impact_sound`, or its look's) and sends one
  entity event, `SpellProjectile.EVENT_HIT_ENTITY` or `EVENT_HIT_BLOCK`, before the projectile is gone, as a snowball
  does. Each client bursts the look's `burst` from it, emitter by emitter (`SpellProjectile#handleEntityEvent`):
  round the creature it hit, over the burst radius, or off the block's face, never into it. A client's projectile is a tick or two off the
  server's, so the client finds the point itself: where the last two ticks of its own flight meet a creature or a
  block, or its own middle when they meet nothing.
- **Tests:** `test_spell_visuals.py` (the content types, the references a spell and a look may name, the caps, what
  `rf gen` writes, and the twin test spells `test_twin_frost` and `test_twin_fire`, which share a model and a
  trajectory and differ only in their look), `SpellTrajectoryTest` and `SpellVisualsTest` (JUnit), and
  `SpellVisualsGameTests` (the content as loaded, the twins flying and hitting alike, the entity event and the sound
  of a hit on a creature and on a block, none for a projectile without a look). What a client draws is checked in a
  rendered client: `REALMFORGE_QA_SPELL_SHOTS` saves a frame of every tick of a few casts
  ([dev setup 3.3](dev-setup.md#33-in-wsl-quick-checks)).

### 11.4 Status effects

- `MobEffect` is a static registry, so our status effects are YAML in `content/effects/` turned into generated
  registrations: attribute modifiers through `MobEffect#addAttributeModifier`, periodic damage or healing through
  a few behaviour classes in `effect/` (`applyEffectTick`, `shouldApplyEffectTickThisTick`). Vanilla effects can be
  referenced directly.
- Effects applied by spells remember their source as plain ids (the caster's UUID, the spell's id), because
  `effect` sits below `spell`; dispels and passive spells' procs use them. They also remember whether a proc
  applied them, and the damage or healing of their ticks carries that proc origin ([12](#12-talents)).
- Guardrail: only a few bosses may apply blindness or darkness (validation counts them).

**In code (C3c, RLM-26):** `content/effects/<id>.yaml` (`schema/effect.py`) names an effect, its category (beneficial,
harmful, neutral), its particle colour, its attribute modifiers (units as for the stat rules: `amount_percent` for the
multiplied operations; one per attribute, as `MobEffect` keeps one) and its `periodic` damage or healing: a school, an
amount per tick at the first level and an interval from 0.25 to 10 s. `generate/effects.py` writes `GeneratedEffects`
(a `DeferredRegister<MobEffect>`, which `effect/EffectFeature` registers; NeoForge registers attributes before status
effects, so a modifier finds its attribute, ours included), an 18 by 18 icon in `textures/mob_effect/<id>.png` (its
approved art from `art/textures/effect/`, which every effect but the test ones has, RLM-754, RLM-702: an effect that
belongs to a spell shows that spell's icon, as WoW shows a debuff, RLM-601, drawn from the same shapes at its own size;
or a placeholder disc in the effect's colour with an arrow up or down), the name
`effect.realmforge.<id>`, the mob effect tags of its `tags` (`data/<ns>/tags/mob_effect/<path>.json`, RLM-601) and
`GeneratedEffectExpectations`, which `ContentEffectGameTests` checks, tags included. Each is an
`effect/StatusEffect`: vanilla's modifiers, multiplied by the amplifier + 1, and an `effect/Periodic` that ticks at the
end of every interval since the effect was first applied (an effect of 4 s and 1 s intervals ticks 4 times, the first
after a second; validation keeps a spell's durations whole intervals), each level adding the amount again. **It ticks at
the pace of its first application** (RLM-487): `effect/EffectAges` counts every server tick each periodic effect runs
on its holder (`realmforge:effect_ages`, saved, never synced) and `Periodic#ticksAtAge` ticks it at every whole interval
of that age, instead of vanilla's remaining duration, which every application resets. A new application of an effect
the holder does not have starts the count again (`MobEffectEvent.Added` without an old instance), and its removal or
expiry forgets it. So an application while it lasts only lengthens it: an area or a channel may apply it again at any
interval (a channel that Cast Time Reduction hastens, a channel's areas that pulse out of step) and it still ticks every
interval, and a recast loses only the partial interval after its last tick, as in Classic. Until RLM-487 validation
refused an area or a channel that applied it sooner than it ticks (RLM-376), which no longer holds anything back.
`effect/EffectTicks` deals a tick as a hit of the school from the effect's caster: its amount plus its share of the
caster's Spell Power (`spell_power_percent` on the effect's `periodic`, system C, RLM-534; Burning's 3 % a tick), each
amplifier level adding that again, which the damage pipeline raises by the caster's school power, both as they are when
it ticks; the target's resistance lowers it, a kill counts for the caster and the caster sees its numbers; ticks never
crit (`CritRule.NONE`) and never knock back. Healing ticks are raised the same way. Once the caster is gone (dead, logged out, in another dimension) the
ticks go on at the bare amount. `apply_effect` applies an effect through `effect/Effects#apply`, which records its
`effect/EffectSource` (the caster's UUID, the spell's id, the proc origin, a decoy's damage share) in the holder's `realmforge:effect_sources`
attachment; the latest application decides, so the same effect from a potion or a command forgets the source, and the
effect's removal or expiry does too. An application that changes nothing (`MobEffectInstance#update` keeps the
effect as it is, and it ends no later) keeps it: `MobEffectEvent.Added` fires before that update, so `Effects` asks a
copy of the old instance (RLM-373). A weaker but longer one forgets it too, though `update` keeps the effect: vanilla
holds it as the hidden effect, which takes over without an event once the stronger one ends. `Effects#source` is
what dispels (C4) and procs read. An effect a proc's spell applied keeps the proc origin, and
its ticks carry it, so they trigger no proc
([12](#12-talents)). `EffectGameTests` covers the ticks, the caster's stats, a caster that left, the modifiers, the
sources, a proc's damage over time, and burning applied again by a hasted channel (`test_kindle`) and by a channel's
overlapping areas (`test_ember_field`), which ticks every second throughout (RLM-487); `PeriodicTest` and
`EffectAgesTest` the pace.

**In code (C4, RLM-27): stuns, ranks and cleanses.** An effect marked `stun` (Stunned, Shield Bash's) gives -100 %
movement speed and jump strength (the pipeline requires both modifiers), and `effect/Stuns` does the rest while it
lasts: a stunned mob's AI waits (RLM-532). Before it ticks, its running goals stop (an evoker's spell warm-up and a
skeleton's draw start over afterwards, a creeper's swelling goes back down), its brain's running behaviors stop (a
piglin's crossbow charge), and its path ends; then `mixin/MobStunMixin` skips its whole AI step (`Mob#serverAiStep`:
goals, brain, navigation, controls), as vanilla skips an immobile mob's (a ravager's own stun), so nothing starts
again, the goals without control flags included (an evoker's or illusioner's spells, a ghast's fireballs) and every
brain-driven attack (a piglin's crossbow, a breeze's wind charges). Its target goals keep their target, so it fights
on afterwards. What a mob does outside its AI goes on: a boss's phase clock, a fuse already lit, a projectile or
evoker fangs already loosed. A stunned attacker's own melee hit deals nothing, and a stunned player cannot
attack; the spell engine refuses a stunned caster's spells and interrupts the cast in progress (`CastEnd.STUNNED`),
but for a spell `castable_while_stunned`. Ordinary mobs have no stun immunity or diminishing returns (Matěj,
2026-10-24, RLM-392). `apply_effect` grows with the spell's rank: `duration_per_level_seconds` adds to its duration
for every rank above 1 (at most 10 minutes) and `stronger_at_levels` lists the ranks that raise its amplifier by one
(Frostbolt's Slowness II at rank 5). Its `roles` give it only to players whose class plays one of them
(`CharacterStats#role`), never to a mob or a player without a character (RLM-827: Hush). An effect's modifier may grow by a fixed step per amplifier level instead of
vanilla's multiplying by the level (`per_amplifier`, NeoForge's attribute curve), or name every level's own amount
(`higher_levels_percent`: Rallied's 10, 20, 40 and 80 %; a level above the last keeps the last).
**Attack speed on a mob** (RLM-827): vanilla's attack speed is a player's attribute, and mobs' goals count fixed ticks
between two attacks, so an effect that gives it would do nothing to a mob. `effect/AttackPace` turns the attack speed of
our effects on a mob into a shorter wait, never that of the weapon it holds, in our melee goal (`PacedMeleeAttackGoal`),
in vanilla's (`MeleeAttackGoalMixin`: vindicators, zombies) and for a mob's crossbow (pillagers): its draw time in the
item itself, which loads the arrow only when that time is over (`CrossbowItemMixin`), and the aim after it in vanilla's
goal (`RangedCrossbowAttackGoalMixin`). Rallied I makes a vindicator's 20 ticks 18. A bow's and a spell's pace stay.
`realmforge:cleanse` (`spell/CleanseEffect`, Will To Survive) removes every harmful effect from the caster or an ally,
a stun included. **Frozen** (`realmforge:frozen`, RLM-541, RLM-539) is a root: -100 % movement speed and jump strength,
but no `stun`, so its holder still attacks and casts; Shatter's crit chance and Ice Lance's bonus read it, Frostbite's
proc applies it, and Will To Survive's cleanse breaks it as a loss of control. **Damage breaks it** (Matěj's playtest
of 2026-11-01, RLM-542): an effect with `breaks_on_damage_percent` (`StatusEffect#breakChance`, Frozen's 50 %, every
Frost freeze's) ends at that chance whenever its holder takes damage of any kind, rolled for each hit after it lands
(`effect/DamageBreaks`, `LivingDamageEvent.Post`), so the hit itself still sees it: Ice Lance's bonus and Shatter's crit
chance count on the hit that may break it, and a spell that damages and then freezes (Frost Nova) freezes after its own
damage. Bosses are immune boss by boss ([14.3](#143-bosses)), and every boss takes it shorter, then an immunity
(below). **Its look** (Matěj, 2026-10-30): an effect's `look` (`StatusEffect.Look`, Frozen's `ice`) reaches
clients through the synced `realmforge:effect_looks` attachment (`effect/EffectLooks`), as vanilla tells clients only of
a player's own effects; `client/render/FrozenLook` makes an iced entity shake as a fully frozen one does in powder snow
and draws its model again in vanilla's Packed Ice texture (referenced where it lies, never copied), for every vanilla
living renderer and the players'. Our GeckoLib mobs shiver (`CustomMob#isFullyFrozen` on the client) without the ice,
whose GeckoLib layer does not compile against our render state, until the Frost visuals (RLM-544).

**In code (RLM-539): stacks of damage over time.** An effect with `stacks` (`effect/StackedDamage`; the bleeds Rend
and Deep Wounds: physical, every 0.5 s, ignoring armor) deals no damage of its own: each caster's spell keeps a stack on the target
(`realmforge:effect_stacks`, `effect/EffectStacks`, saved, never synced), which `realmforge:damage_over_time`
(`spell/DamageOverTimeEffect`) adds through `effect/StackTicks#apply`: its amount plus its coefficient of the caster's
power, fixed when applied, split evenly over its ticks. Another spell or caster adds a stack; the same spell from the same
caster replaces its own. The status effect shows while any stack lasts and counts the stacks down every tick; its removal
(milk, a cleanse) or expiry forgets them. A tick is a school hit from the stack's caster (from nobody once the caster is
gone) that carries `SchoolDamageSource.Tick` (the effect, the spell, whether it ignores armor): the damage pipeline never
dodges it, a raised weapon or a shield never blocks it, and armor stops none of a bleed's tick; it never crits, and it
carries the stack's proc origin.

**In code (RLM-601): the bleeds.** Rend and Deep Wounds are two effects of their own (`realmforge:rend`,
`realmforge:deep_wounds`; Matěj, 2026-11-03: one Bleeding for every bleed showed nobody which one ticked), so a target
shows each with its own timer, as in WotLK. Their shared base is the stacks above, every rule of RLM-539's Bleeding
included, and the mob effect tag `realmforge:bleeds` holds both: an effect of it must be a bleed (stacks of physical
damage that ignore armor, `schema/effect.py`), and whatever asks whether a target bleeds reads the tag instead of
listing effects (a boss's `immune_to: ["#realmforge:bleeds"]`), so a later bleed (a Hunter's, a Rogue's) only joins it.
Rend's recast replaces what is left of the caster's own with a new snapshot of its Attack Damage; Deep Wounds rolls:
a new crit adds its share to what is left (`StackTicks#remaining`, `spell/Procs`) and the sum ticks over a fresh 6 s.
Bloodthirst watches the ticks of Rend's effect from Rend only. `FrozenAndBleedingGameTests` covers a Frozen zombie that
stays and still hits, an immune boss (Frozen, and both bleeds through the tag), Will To Survive, Rend's 12 ticks
through armor, two stacks and a refresh; `ArmsTreeGameTests` Rend and Deep Wounds side by side with their own timers
and totals, Deep Wounds' roll, Rend's new snapshot and both bleeds' ticks and a melee hit in one tick.

**In code (RLM-615): immunities and crowd control on bosses.** An effect with `immune_to` (`StatusEffect#blocks`;
Stun Immunity's `realmforge:stunned`, Frozen Immunity's `realmforge:frozen`) keeps its holder from taking the effect it
names while it lasts: `effect/Immunities` refuses it at `MobEffectEvent.Applicable`, so `addEffect` returns false and
changes nothing. Such an effect needs no modifiers and is never harmful. An effect with `on_bosses`
(`StatusEffect.OnBosses`: Stunned's and Frozen's, Matěj, 2026-11-04) works differently on a boss: it lasts
`duration_percent` of its duration (50 %), and when it ends the boss gets its `immunity` for `immunity_seconds` (10 s),
an effect of ours whose `immune_to` names it (validation checks the pair). The boss framework applies it
([14.3](#143-bosses)). `ContentEffectGameTests` checks both fields against the content, and `BossControlGameTests` the
rule on Astone.

**In code (RLM-754): hindrances and shares of damage.** Five more fields of an effect, each read by the system it
bears on, so an effect stays data:

- `silence` (Silenced): the spell engine refuses its holder's casts and auras (`CastFailure.SILENCED`) and interrupts the
  cast in progress (`CastEnd.SILENCED`: the interrupt sound, and half of a swing's cost and cooldown back, as for a
  stun). Weapons, food, potions and a proc's own cast go on, and a spell `castable_while_stunned` is cast (Will To
  Survive, which breaks it). It holds for players, mobs and bosses alike.
- `damage_taken` (`effect/DamageShares`, at `LivingDamageEvent.Pre`: after armor and resistances, before a magic
  shield): its holder takes only `percent` of the damage. With `hits` it is a ward (Stone Ward, 3): only an
  attacker's hit that deals damage is lowered and counted, a damage over time's tick and the world's damage pass whole
  and use nothing up, and the last hit ends it. `realmforge:effect_hits` (`effect/EffectHits`, saved, never synced)
  counts them, from the start at every application. Without `hits` (Petrified) it lowers every damage but `/kill`'s and
  the void's.
- `disarm` (Disarmed; `effect/Disarms`): its holder swings and shoots as usual, and every weapon hit misses, melee and
  projectiles, with the bold "Miss!" a dodged hit shows (Matěj, 2026-12-31, as in WoW; `DamagePipeline#missed`), by the
  state of the attacker as the hit lands. A hit of a school, a Warrior's swing included, lands and deals all.
- `rage_gained_percent` (Dampened): `Resources#gain`, the way rage from hits and from `gain_resource` goes, keeps that
  share; the loss out of combat stays. Mana regeneration is a stat, so Dampened lowers it with a modifier.
- `no_sprint` (Weight of Stone): `mixin/PlayerSprintMixin` adds it to `Player#isMobilityRestricted`, vanilla's rule for
  Blindness, which a client asks before and during its player's sprint.

On the spell bar every spell a silenced player cannot cast is dark grey in a grey frame (`SpellBarView.Slot#silenced`),
so only Will To Survive keeps its colours. `look: stone` (Petrified) draws a vanilla mob or a player in cracked stone, a
cover of ours (`art/textures/cover/stone.png`, 64 x 64 as a body's skin is laid out, drawn by `art/draw/covers.py`), as
`ice` does in Packed Ice, without the shiver; our GeckoLib mobs show nothing of it yet. Petrified, Silenced and Disarmed have `on_bosses` as Stunned has, each
with its own immunity. Today's givers: Astone's Quake (Weight of Stone, 2 s), Stoneform (Dampened, 6 s), the Hewn
Sentinel (Enraged II) and the Hewn Chanter (Stone Ward, at most 10 s); the Ominous Chief (Rallied, 12 s, and
Silenced or Disarmed by class role, 3 s, RLM-827); Petrified waits for the Halls of Halcyar (RLM-451). `HindranceGameTests` covers what each changes and
that it ends cleanly, and the givers; `BossControlGameTests` the three rules on Astone.

### 11.5 Resources, cooldowns, modifiers

- Resource kinds are Java types (`realmforge:resource_type`: mana regenerates, rage is gained in combat and
  decays, energy regenerates at a fixed pace); a class picks one and sets its numbers in data. **In code (C3a-1):**
  each type says how big a holder's
  pool is and what it regains every second (`spell/ResourceType`), so `spell/Resources` needs no knowledge of the
  holder's class: mana's pool is Max Mana big, fills the first time its maximum is above 0 and regains Mana
  Regeneration every second (Matěj, 2026-10-14: a Mage starts with 100 and 5, from its class modifiers); rage's is
  100 big and starts empty; energy's is below. A pool keeps its amount while its maximum reads 0 (a respawned player
  before the first
  stat recompute) and drops to a lowered maximum otherwise.
- **Rage (C3a-4, RLM-212):** `spell/Rage` gives a holder with `RageRules` (a rage class's `rage` numbers in its data,
  handed over by `character` as a `Rage.Source`) rage from the damage pipeline's hits (`CombatEvent.Hit`): a melee hit
  it deals (a player's or a mob's own attack, not a projectile or a spell) gives `per_hit_dealt` times the swing's
  attack strength, so spam clicks give little, and damage an attacker deals it gives `per_max_health_taken` times
  the share of its max health the hit took (the inflicted damage, a magic shield's share included). **A swing gives
  its rage once, however many mobs it hits** (RLM-278): only the holder's first melee hit in a game tick counts.
  Vanilla hurts a sword's target before its sweep, and Better Combat ([9.2](#92-better-combat)) attacks a swing's
  targets one after another in the same tick, each with its own full-strength `Player#attack`, so neither the sweep
  nor Better Combat's further targets add rage; when the target's hit is dodged, the first hit that lands counts. The
  pool holds while its holder is in combat, the shared in-combat state ([9.4](#94-in-combat), RLM-348: 10 s after the
  last hit dealt or taken, a dodged or fully blocked one included), and once it is out of combat it loses
  `decay_per_second` every second, as rage's regeneration ([`ResourceType`](#115-resources-cooldowns-modifiers)) is
  negative then (RLM-594; Matěj, 2026-11-03), so rage and being in combat never disagree about the fight; a new player
  entity starts out of combat. The Warrior's numbers are 10 a hit, 50 for the whole max health and 5 a second, so a
  full pool holds for 10 s after the fight and is empty 20 s later (until RLM-594 it lost 2 a second from 5 s after the
  last hit, about 55 s for a full pool). Mobs pay no cost
  ([11.2](#112-casting-server-authoritative)), so no mob gains rage. `RageGameTests` and `RageRulesTest` cover it.
- **Energy (RLM-854):** the Hunter's resource (Matěj, 2026-12-30, RLM-806), which no class uses until RLM-810. Its pool
  is 100 big, starts full and regains 10 every second, in and out of combat (`ResourceTypes.ENERGY_MAXIMUM` and
  `ENERGY_REGENERATION`, proposals until RLM-810's playtest); no stat and no class changes it, and only a spell's cost
  takes from it. Every player has the pool, and the resource bar shows it once a class names it. `EnergyGameTests`
  covers it, with the test spell `test_energy_bolt`.
- **Cooldowns:** a spell's own cooldown at its rank (a cooldown may change per rank, `cooldown_per_level_seconds`,
  `Spell#cooldownTicksAt`: Frost Nova's 20/15/10 s, Ice Barrier's 60/45/30 s, RLM-572), shortened by Cooldown
  Reduction (at most 75 %, its stat's cap), and the
  global cooldown, 0.5 s by default as in WoW (Matěj, 2026-10-19, RLM-25; it replaced research SP-11's second), which
  every spell is on, physical abilities too (Matěj, 2026-10-24, RLM-402): a spell may change its length, never switch
  it off, and Cooldown Reduction never touches it. Both are stored as the game time they
  end. Aura spells (RLM-595, [11.1](#111-model)) are the exception: their toggle is off the global cooldown, and they
  share one cooldown of 3 minutes, set on every aura spell when any is turned on, off or switched, which Cooldown
  Reduction never shortens.
- Spell modifiers come from passive spells (`spell/Passives`, RLM-541: more damage for named spells, crit chance
  against Frozen targets, a wider splash), read from the caster's spellbook where they apply; no talents add any (no
  talents as of v1.0.0, [12](#12-talents)), and gear may, should glyphs or set bonuses come.

### 11.6 Client side

The spell bar, cast bar and cooldown sweep are HUD layers; key mappings follow the default scheme Matěj decided for
D4 (a separate spell bar with its own keys, leaving the item hotbar alone); tooltips are built from data with live
numbers; animations and particles start on `CastStartedPayload`. `client/spell/ClientCasts` (C3a-2) keeps
every cast in progress the client was told of, the local player's and every tracked caster's, by entity id, from
`CastStartedPayload` until `CastEndedPayload` (or until 20 ticks after its end, for a caster the player stopped
tracking), so the cast bar and the animations read one store (`CurrentCasts#progress` for the bar). Cast animations are
Emotecraft JSON files in `assets/realmforge/player_animations/`, played by `client/animation` on the caster's PAL layer
for the caster and every tracking player, with the third-person model's arms in first person
([ADR 0020](decisions/0020-cast-animations-and-melee-while-casting.md)). The arms aim where the player looks, since
the model's arms hang on a body that never pitches and trails the head by up to 50 degrees: in first person they
turn rigidly with the camera about the eye (rotation and shoulder pivots), so the hands keep their place on screen;
seen from outside only their rotation follows the head, like vanilla's bow pose.

**In code (C6-1, RLM-435; RLM-641): the cast animations.** `client/animation/CastAnimation` registers one PAL layer
per player at priority 3000 at client setup and plays one animation of `player_animations/` at a time on it
([ADR 0073](decisions/0073-spell-visuals-are-reusable-parts-in-data.md) decision 8,
[ADR 0077](decisions/0077-an-instant-spells-animation-is-a-players-cast-never-an-auras-toggle.md)):

| Animation | File | Plays | When |
| --- | --- | --- | --- |
| `realmforge:cast` | `cast.json` (the QA mod's former test cast) | looped | a cast time: both hands rise and meet below the crosshair |
| `realmforge:channel` | `channel.json` | looped | a channel: both hands pushed forward and held side by side |
| `realmforge:instant` | `instant.json` | once, 10 ticks | an instant spell: both hands push forward and back (the server's `SpellCast#PUSH_TICKS`) |
| `realmforge:release` | `release.json` | once, 5 ticks | a cast time that completed and formed a projectile in the hands (`SpellVisuals#formedProjectile`): a short push as it leaves (`CastAnimation#RELEASE_TICKS`) |
| `realmforge:slam`, `realmforge:stab`, `realmforge:shield_bash` | `slam.json`, `stab.json`, `shield_bash.json` | once, 10 ticks | the swings of Slam, Reckless Strike and Shield Bash (below) |

A spell's cast may name another animation of ours for the first three (`cast.player_animation`,
`SpellCast#playerAnimation`); validation refuses one that is missing or does not fit (an instant spell's plays once
within 10 ticks, a cast time's or a channel's loops, a swing's plays once and is exactly as long as its
`animation_seconds`). A swing has no default: one that names no animation moves no arms.
A looped animation fades in over 4 ticks and stays as it is when the next cast shows the same one; one that plays
once fades in over 2 ticks and always starts again; every animation fades out over 4 ticks. `ClientCasts` decides
which plays: a cast's on `CastStartedPayload`, lowered at the client tick after `CastEndedPayload` unless the caster
cast again by then, so it shows for the caster
and every tracking player, one who starts tracking mid-cast included (the server sends them the cast in progress).
An instant spell's `CastStartedPayload` (marked `instant`) is played and timed but kept out of the casts in progress,
so it has no cast bar and nothing forms; the release is timed the same way, from the client tick after the cast's end
(below).
`client/spell/TimedPoses` keeps the casters whose arms play such an animation with the game time it ends, and the
client tick lowers the arms then, unless a cast took them meanwhile (game time stands still while the game is paused,
so nothing is due then); `TimedPosesTest` covers it, and `CurrentCastsTest` which casts end in the release. The
server ends a cast that another replaces before it starts the new one, in the same tick, so the end arrives first;
lowering at once dipped the hands and raised them again from the animation's first frame (RLM-454).
`client/spell/PendingLowerings` keeps the casters whose casts ended until that tick, each with whether its latest end
lowers the hands or plays the release, and `PendingLoweringsTest` covers it. The release waits for that tick too
(RLM-662): a spell pressed in a cast's last quarter second waits for it and starts in the server tick it completes
(RLM-517), so a Fireball chained to a Frostbolt starts before the tick, and the caster, casting again, keeps the
running `cast` animation as it is, with no release and no dip; a formed cast with no cast after it plays the release
then.
`AimedCastAnimation` wraps the animation with the aim above, and `CastArms` holds its math (decomposing the turned
rotation into the part's angles, the short way round, and the pivot turned about the eye), which `CastArmsTest`
covers. Player Animation Library is a required dependency on the client only (`side = "CLIENT"`); every PAL call of
the core mod sits in `client/animation`. The QA mod's `/qa cast <ticks>` plays `realmforge:cast` through
`CastAnimation#show`, and its cast screenshots (`REALMFORGE_QA_CAST_SHOTS`, [dev setup](dev-setup.md#33-in-wsl-quick-checks))
show each of the four on a real cast.

**In code (RLM-444): the weapon moves and their trail.** A swing ([11.2](#112-casting-server-authoritative)) plays
the animation its spell names on the same layer (`CastAnimation#swing`), for the caster and every tracking player:
Slam's swing from left to right, Reckless Strike's stab, Shield Bash's bash. The blow lands on a keyframe of each: the
tick of the spell's hit moment (`SpellCast#hitTick`: 5, 3 and 5), which `tools/tests/test_cast_animations.py` checks.

- **Which arm:** the files are keyed for a right-handed player, the weapon in the right hand and the shield in the
  left. `client/animation/WeaponMove` says what a player moves: the main hand's weapon, or, for a spell that needs a
  shield, the shield in whichever hand it is. When that is the other arm, PAL's `MirrorModifier` mirrors the
  animation.
- **The tool turns with the arm:** the files key the item's own bone (`rightItem`, `leftItem`) beside the arm, so the
  blade lies along the arm in Slam and points ahead in the stab. They key every channel of both, because PAL lets a
  lower layer's value through where an animation has none, and Better Combat holds its two-handed weapons in poses of
  its own.
- **A two-handed weapon stays in both hands:** the free hand reaches for the end of the handle wherever the swing takes
  it, and lets go over the last 3 ticks (`SwingAnimation`; the math is `HeldTool`, which `HeldToolTest` covers). Every
  weapon Better Combat calls two-handed counts (`#realmforge:two_handed_weapons`), with nothing in the off hand.
- **The trail** (`client/render/SwingTrails`): every client level tick, before the particles' own, so a streak shows at
  once, `SwingAnimation#tool` says where the blade's middle and tip (or the shield's two upper corners) are in the
  world, from the animated arm, as first person or the view from outside shows it, and the look's `swing` emitters spawn
  along the way they took since the last tick, in two lines (`SwingPath`, `SwingPathTest`). Only the strike leaves a
  trail, from 40 % of the time to the hit moment until 2 ticks after it: not the wind-up, nor the ease back to rest. The
  trail follows the animation, so a changed animation needs no change here. The physical look's emitter is the light
  grey `streak`, a thin dash that lies along the way it is sent off (`along_flight`, `client/particle/ParticleTurn`), so
  the few particles of a tick read as streaks, not as beads.

**In code (C3b, RLM-25): the spell bar.**

- **Slots and keys** (Matěj, 2026-10-15, 2026-10-16, his playtest of 2026-10-21 and 2026-11-01): the spellbook
  attachment's bar has eight slots, keyed R, T, F, G, C, Y, Ů and § (Y as a Czech QWERTZ keyboard labels GLFW's `Z`,
  and Ů and § the two keys right of L there, `;` and `'` on a US one;
  [ADR 0069](decisions/0069-spell-slots-5-and-6-on-c-and-y-and-a-lone-alt-press-toggles-the-highlight.md)), and the
  racial slot beside them on X, which the race fills (C4, `Spells#setRacialSpell`), never the player.
  `client/input/SpellKeys` registers them under Realmforge Spell Bar, and P for the spellbook. GLFW names keys by
  their US position. The pack's default keys (`pack/config/defaultoptions/keybindings.txt`,
  [ADR 0046](decisions/0046-spell-bar-default-keys-amend-the-pack-defaults.md)) move vanilla's chat to Enter and
  unbind the keys the bar takes (Xaero's Enlarge Minimap's Z too), Apotheosis's Open World Tier Select moves from
  Ctrl+T to Alt+T (a held sprint key would otherwise steal T), and Night Vision moved from H to ¨ (`\` on a US
  keyboard). Our keys are `client/input/RealmforgeKeyMapping`s, labelled through `KeyLabels`: Minecraft reads `§` in any
  text as a formatting code, so a key on § would show an empty label; ours draws it from the font `realmforge:keys`
  (`assets/realmforge/font/keys.json`), which maps a private codepoint to the section sign of vanilla's font sheet.
  NeoForge's Key Binds screen marks a key yellow when any other mapping shares it, even one that works only in a
  screen (JEI's Show Recipe on R) or with F3 held; in game only the spell bar's key acts. A slot's corner shows its
  key bind short (`KeyLabels#spellBarLabel`, RLM-498; Matěj, 2026-10-29): a fixed label of three capitals for a long
  key name (RMB, CTR, PRS, PGU; the mouse's buttons LMB to MB5 and on, the keypad's keys N and the key, as N1), a name
  of up to three characters as the game shows it (T, F12, §), the first three characters in capitals otherwise, and a
  key with a modifier as the modifier's label, a hyphen and the key's first character (CTRL + R reads CTR-R, CTRL +
  SHIFT reads CTR-S), drawn smaller when it would leave the slot.
- **Learning and placing:** `Spells#learn` puts a newly learned spell into the bar's first empty slot, unless it is a
  mob's. Learning a known spell again, at any level (a spell point, C5), leaves the bar
  as the player arranged it, so a spell taken off stays off (RLM-374). The spellbook (`client/screen/SpellbookScreen`,
  whose Spell Bar tab this is, beside the Spell Tree tab, `client/screen/SpellTreeTab`, drawn from
  `character/SpellTreeView`; C5, RLM-333;
  a scrollbar beside its spells once they fill the page, `client/screen/ScrollBar`, RLM-542; a name too long for
  its row is written in the text size) moves a known spell into a slot, swapping with the
  one there, or empties one, through `SetSpellBarSlotPayload` and `Spells#placeOnBar`, which refuses another slot or an
  unknown spell. **The window is an open
  book with two pages** (RLM-700, Matěj's approved drawing of 2026-12-28, after RLM-609's single page): the sprite
  `realmforge:spellbook/book`, 452 × 262 GUI pixels, drawn whole and never stretched. The Spell Tree tab is
  [10.1](#101-races-and-classes)'s; the Spell Bar tab has the known spells on the left page and, on the right, the eight
  slots in two rows of four with their keys under them and the racial slot below. `client/screen/SpellbookLayout` holds
  every position in the book's own pixels, so nothing lies in the fold, and `client/screen/WindowPlace` centres the book
  with its tabs and draws both smaller where the screen has no room (GUI scale 3 on 1280 × 720), at a size the letters are sharp at.
  `SpellbookScreen` holds the plan, the tabs and the mouse; `SpellTreeTab` and `SpellBarTab` draw their pages through
  `SpellbookPage`.
- **Our windows' lettering** ([ADR 0084](decisions/0084-our-windows-write-in-philosopher-and-keep-their-pictures-own-colours.md),
  RLM-694): `client/screen/Lettering` writes in Philosopher Bold in four faces (title 14, heading 11, text 9, small 8),
  each a font per number of screen pixels a GUI pixel covers (`generate/fonts.py`), because the game draws a TrueType
  font sharp at exactly one. Texts are placed by their baseline on whole screen pixels, without the game's shadow, which
  smears letters this fine; light text on a button or a tab has a closer one, and a rank on a spell's icon a dark
  outline (`Lettering#outlined`), like the slot's own labels. A window that moves to it takes a
  `Lettering` of its scale. A spell's tooltip, on either tab, is written in it too and has the spell's icon in its frame
  beside the name (`client/screen/SpellTooltips`, a tooltip component of our own drawn with the screen's tooltip). What
  the spell bar draws inside a slot (a cooldown's seconds, initials) stays in Minecraft's font.
- **Tabs** (RLM-694): `client/screen/TabBar` draws a dark bar that hangs from a window's bottom edge, a gold line
  between the tabs, the open one lighter with a bright line. A tab shows its icon and its name as a tooltip, or, with the
  client option **Tab Display Names** on Text, its name. The bar takes its tabs and their width (the spellbook's 42), so
  the character sheet can use it (RLM-225). The gear is a bar of one icon at the right end.
- **Casting** (Matěj, 2026-10-19): `client/spell/CastQueue` decides every client tick, from the presses and the held
  keys and the client options `Queue Spell Casts` (off) and `Spells Queue Size` (1 to 3; `client/ClientConfig`, edited
  in the Realmforge config screen, `client/screen/RealmforgeConfigScreen` ([18](#18-client-code-rendering-gui-input)),
  behind the spellbook's gear button and the mod list's Config button).
  Without queueing a press goes at once with `replaceCast`, cancelling another spell's cast in progress, and waits only
  for the global cooldown; with queueing it waits for the cast to end too, and up to the queue size presses wait in
  order, a new press replacing the waiting one at size 1. A held key casts its spell again whenever its cooldowns
  allow, at most every half second, and never cancels a cast; pressing the spell being cast does nothing. Two spells
  never cast at once. An aura (RLM-595) is toggled by a press only, never by a held key, is off the global cooldown on
  the client too, and with queueing its press does not wait for a cast in progress, which its toggle leaves running,
nor for the waiting presses ahead of it, which it goes past at Spells Queue Size 2 or 3 and which keep their places
(RLM-637; `CastQueueTest` covers an aura's press and its held key). With queueing an aura's press counts toward no
queue size (RLM-666): pressed into a full queue it drops none of the waiting presses, and a spell press into a full
queue drops the newest waiting spell, never an aura's press. Without queueing the queue holds only the latest press, an
aura's too (RLM-671): a stance pressed while a spell waits out the global cooldown drops that spell, and a spell
pressed while the stance waits for the server's answer drops the stance. `client/spell/SpellBarInput` sends `CastSpellPayload` (the spell, the living entity under the
  crosshair within its range, `client/spell/SpellTargetPicker`, none for a direction spell, which flies where the
  crosshair points, and `replaceCast`); `spell/SpellBar` picks a targeted spell's target by aim assistance when it names
  none ([11.2](#112-casting-server-authoritative)) and casts it through `SpellCaster`, which with `replaceCast` skips
  the already-casting check for another spell and cancels the cast in progress only once every other check passed. A refusal goes back as `CastRefusedPayload`.
- **A cast nearly done finishes** (Matěj, 2026-10-29, RLM-517): pressing another spell still interrupts the cast in
  progress, unless the cast has less than a quarter of a second left (`finishCastSeconds`, 0.25, in the common config
  `combat/CombatConfig`, [19.2](#192-configuration)): then the cast finishes, and the new spell is cast right after it,
  in the same server tick, so chained casts never cancel a cast a moment from done. It holds with Queue Spell Casts off,
  for an instant new spell too. `SpellCaster` runs every check of the new spell first, as for a replacement (a refused
  spell never waits), then hands it to `Casting#queueAfter` and answers `CastResult#queued`; once the cast ends,
  `Casting` casts the waiting spell at the end of the server tick, after the ended cast's effects, through every check
  and its cost again, and a refusal reaches the player as `CastRefusedPayload`. A newer press replaces the waiting
  spell, and a cast that ends by a cancel, a death, a dimension change or a logout drops it. A swing (RLM-399) is
  always cut: a new spell cuts its animation, and its damage lands only if its hit moment had passed. The server
  decides, so the client's `CastQueue` sends as before; `SpellBarGameTests` covers both sides of the threshold, a
  cast-time and an instant new spell, and a newer press.
- **Right click with a wand** (RLM-500; Matěj, 2026-10-29) is the first slot's key: with an item of
  `#realmforge:wands` in the main hand and a spell in the first slot, `client/spell/WandCasting` turns a right click
  that interacts with nothing into a press of that slot and holding it into holding the key, which `SpellBarInput`
  casts as it does the key's. It listens to NeoForge's `InputEvent.InteractionKeyMappingTriggered`: vanilla's use key
  goes through the main hand first (an entity's interaction, a block's, which sneaking skips, then the wand's use,
  which does nothing) and reaches the off hand only when the main hand found nothing, so that turn becomes the click
  and is cancelled, and the off hand's item is not used. Until right click is let go of, vanilla's repeats of the use
  key are cancelled at the main hand too, so a hold that sweeps across a door never opens it (`WandClicks`). An empty
  first slot, or no wand, leaves right click as it is.
- **HUD** (`client/hud`): the spell bar (`SpellBarHud`, drawn from `spell/SpellBarView` by `SpellSlots`) has its nine
  24 px slots side by side, the racial slot last, 216 px wide (Matěj's playtest of 2026-10-21). Its layer comes right
  after vanilla's selected item name, which is drawn on the line above the status rows and the XP bar. The bar and
  the resource bar under it are one group, which the player can move and resize (below); its default place stays the
  same on the screen, whatever the status rows are (Matěj, 2026-10-24: absorption hearts must not move it): centred,
  14 px above the item name's line of a survival player's usual stack (the health, armor and food rows and the XP bar,
  73 px), 24 px above the XP bar's level text there (twice the gap the bar had before the resource bar). When the
  group lies in the screen's middle columns and reaches down to the action bar message, it raises `Gui#leftHeight` and
  `Gui#rightHeight` above itself, unless the stack already reaches higher, so the message stays above it
  (`SpellBarLayout`); extra heart rows lift only the XP bar and the item name toward the group. It shows even when
  empty (research SP-1). A slot (`client/hud/SpellSlots`) is a dark square framed in its spell's school colour, with
  the spell's icon (A1, RLM-642; Matěj, 2026-10-21: the frame and the key stay, the initials go): the GUI sprite
  `realmforge:spell/<path>`, which `generate/spells.py` writes from the spell's approved art in `art/textures/spell/`
  ([6.2](#62-what-each-content-type-becomes)). A drawn icon is 22 px and fills the 24 px slot up to its frame, a
  texture's pixel for a pixel of the GUI (`GeneratedSpellIcons.FULL_SLOT`, RLM-701); an older one is a sprite of 16 px
  in the slot's middle. Where only 16 px are free (the spell list, a tooltip, the cast bar) a drawn icon is scaled down.
  Every label on a slot (its key, seconds: `SpellSlots#label`; its rank in the tree: `Lettering#outlined`) has a dark
  outline, so it reads on a bright part of a picture.
  `GeneratedSpellIcons` lists the spells that have one, and `client/hud/SpellIcons` asks it: a spell without art (a
  test spell, a mob's, another data pack's) shows its initials, as every slot did before. A passive spell's slot loses
  a sixth of its width at each corner, a medallion instead of a square, which sets it apart from the spells a player
  casts (RLM-588, RLM-591). A slot also shows its key in the corner, a blue tint while the resource does not cover the cost, and the cooldown sweep
  (`CooldownSweep`): a dark wedge that shrinks clockwise from 12 o'clock, for the spell's own cooldown or the global
  cooldown, whichever ends later, with the seconds left of a cooldown of 2 s or more. An aura spell that is on
  (RLM-595) has a bright green frame two pixels wide inside its school's, grey-green while its weapon condition pauses
  it (`SpellBarView.AuraState`); its sweep runs over the 3 minutes every aura shares and never over the global
  cooldown. The cast bar (`CastBarHud`, after
  WoW's casting bar, Matěj's playtest of 2026-10-21) sits toward the middle of the screen, 70 % of the way down at most
  and clear of the spell bar wherever it is: above a group in its way, with room for the action bar message between,
  or below one at the top of the screen: a 200 by 20 px black frame with rounded corners and a 2 px
  border, holding the spell's icon on the school's colour (its initials for a spell without one) and then the bar. The
  bar fills in the spell school's colour, shaded in steps from light at the top to dark at the bottom with an almost white
  leading edge (`CastBarStyle`); a cast time fills from the left, a channel starts full and empties toward the left. The
  spell's name is on the left and the seconds "elapsed / total" on the right, smaller. A melee spell's swing (RLM-399)
  empties like a channel while its seconds count down, "0.5 / 0.5" to "0.0 / 0.5", and goes at 0 (Matěj's playtest of
  2026-10-31). After a cast the bar stays a moment: full and flashing toward white as it fades, or red with how it
  ended in place of the name ("Interrupted", "Out of range"), a swing only in red; and a refused cast's reason shows
  there in red (`spell/CastTexts`, research SP-3).
- **The spell bar's place and size** (RLM-404; Matěj, 2026-10-24 and 2026-10-29): three rows of the Realmforge config
  screen (`client/screen/RealmforgeConfigScreen`), after the casting ones and with no section heading, saved in the
  client config (`client/ClientConfig`). Spellbar Position's button opens the drag mode
  (`client/screen/SpellBarPositionScreen`), which hides the config screen: the player drags the group anywhere on the screen but off it, partly or wholly
  (`SpellBarLayout#clamp`). While dragging, a red dashed line 2 px wide marks the screen's middle, and the group snaps
  to it within 6 px and holds there against a sideways pull until the pull has lasted 0.25 s (`CentreSnap`). Cancel
  (and Escape) goes back with the place before, Save hands the config screen the new one as a draft (its Save & Quit
  keeps it, its Cancel drops it), and the group shows at the size the screen's drafts set; Reset Position (bottom left) puts the group
  back at its default place. In game the screen has no dimmed or blurred background and draws the group itself
  (`SpellBarHud#draw`, which the HUD layer skips meanwhile); from the main menu empty slots stand in for it. A saved
  place is two fractions of the room the screen leaves the group each way (`spellBarX`, `spellBarY`, -1 for the
  default place), so it stays on any screen size; 0.5 is the middle exactly, so a centred group stays centred.
  Spellbar Size (0.5 to 1.5 in steps of 0.05, default 1) scales the group's width, its height with it; Mirror
  Hotbar's Width (off) overrides it, greying the slider out, with the group exactly as wide as the hotbar (182 px).
  The group is drawn through the pose's translation and scale, so its slots and resource bar keep their own sizes.
- **The resource bar** (`client/hud/ResourceBarHud`, RLM-400; Matěj, 2026-10-24): the local player's class resource,
  attached under the spell bar and as wide, 13 px tall: a 1 px black border whose bottom corner pixels are left out
  (rounded, the top square where it meets the slots), a dark gray empty part and the fill in the resource's colour,
  darker at its top and bottom rows and lighter in the middle (`ResourceBarStyle`, shaded with the cast bar's
  `CastBarStyle#shade`), with a darker 1 px line at its leading edge while the pool is neither empty nor full. Each
  resource type's colours are one entry of `ResourceBarStyle.COLORS` (mana #1E90FF, rage #F5241B, energy
  #F2C81E). "current / maximum" sits in the middle in the vanilla font, white with a black outline like vanilla's
  experience level, rounded down and the amount kept within 0 and the maximum; the outlined text fills the 11 inner
  rows but one free row above and below. The fill eases to a new value over 150 ms, the numbers change at once. The
  numbers come from `character/ResourceBarView`, common code reading synced data: the pool in the owner-synced
  `combat` attachment and the type's maximum (the synced Max Mana stat, or the 100 of rage and energy), so no new
  sync was needed and
  `RageGameTests` reads the same view on the server. Hidden without a character or with a maximum below 1.
- **Texts:** a spell's description names its numbers through placeholders (`{damage}`, `{heal}`, `{duration}`,
  `{periodic}`, `{periodic_total}`, `{interval}`, `{radius}`; C4 added `{armor_shred}`, `{penetration}`,
  `{crit_chance}` and `{bonus}`, the one attribute modifier of the applied effect, or `{bonus_<attribute>}` for an
  effect with several, its modifier on that attribute by the id's path, RLM-543: Battle Shout's `{bonus_attack_damage}`
  and `{bonus_attack_speed}`; RLM-572 added `{ticks}`, how often a channel runs its effects for the player's Cast Time
  Reduction: Blizzard's waves), which `spell/SpellText` fills with
  the spell's data at the player's level (an effect's duration and strength at the rank too) and their stats as they
  are now, as the effects would land before the target's resistance and a crit; `schema/spell.py` and validation make
  sure each has the effect it reads. A damage number shows its school
  instead of naming it (Matěj's playtest of 2026-10-21): `SpellText#fill` puts the school's icon before it (an inline
  GUI sprite, `combat/SpellSchools#icon`: `Component.object` with an `AtlasSprite` of the `gui` atlas,
  `textures/gui/sprites/school/<id>.png`: 8 px, drawn as pixel rows in
  `generate/school_icons.py`, a flame, a snowflake, an arcane rune and a burst, with the last column and row empty as
  the gap before the number, RLM-642; a placeholder diamond for a school without one) and draws the number in the
  school's colour, the spell's school for `{damage}` and the effect's for its damage over time; descriptions read
  "for {damage} damage". `spell/SpellTooltip` builds the spellbook's tooltip: name, rank, cost (a channel's per second,
  after its amount up front: "40 Mana, then 15 per sec", RLM-572), range, the cast after Cast Time Reduction (a channel
  whose ticks it multiplies keeps its seconds), the cooldown at the rank after Cooldown Reduction and the filled
  description.
  `SpellTextGameTests` and `SpellBarGameTests` cover the server side and the texts, `CastQueueTest`,
  `CooldownSweepTest`, `SpellBarLayoutTest` (the default place, the clamping, the saved places, the size and mirror
  rules), `CentreSnapTest`, `CastBarStyleTest`, `KeyLabelsTest` (the key labels), `WandClicksTest`, `SpellTextTest`
  and `SpellBarViewTest` the client's logic.

**In code (the kit, RLM-639; the models and the forming, RLM-640): a projectile's model.** A projectile with a
model is drawn by `client/render/SpellProjectileRenderer` with the material of its spell's look
(`textures/spell/material/<look>.png`, [11.3](#113-spell-entities)), as wide as its hitbox times the model's scale,
turned as the model says and lit as the look says (`SpellModels#lit`); a projectile without a model or a look has no
body, only its trail. `client/render/SpellModels` draws a model the same way in flight and while it forms:

- **A model of cubes** is drawn cube by cube by our own code, not by GeckoLib's renderers
  ([ADR 0075](decisions/0075-spell-models-are-drawn-cube-by-cube-and-fire-waits-for-dynamic-lights.md)).
  `client/render/SpellMeshes` takes the model GeckoLib baked (`GeckoLibResources.getBakedModels()`), collects its
  cubes, and keeps them in the order they appear while the model forms: by the distance of their middles from the
  model's heart, the middle of its bounds, with each middle and the bounds turned as `GeoCube#render` turns the
  cube about its pivot. It draws each cube with `GeoCube#render` into `SubmitNodeCollector#submitCustomGeometry`
  (vanilla's `entityCutout` render type with the material, `entityTranslucent` while it fades), scaled about its
  own middle. A reload bakes new models, and the meshes follow them. A model whose GeckoLib model is missing is
  drawn as the orb, with a warning in the log.
- **The orb** (`client/render/SpellOrbs`) is a model layer of our own, baked with the entity renderers at every
  resource load.

**In code (RLM-640): what forms in a caster's hands.** `client/render/SpellForming` is one renderer for every
caster, players and mobs alike (the custom mobs' renderer draws none of it). It reads the casts in progress from
`ClientCasts`, the spells from the synced registry, and draws into the level through NeoForge's custom geometry
events (`ExtractLevelRenderStateEvent` for what each caster's hands hold in the frame, `SubmitCustomGeometryEvent` to
submit it), as the target circle does:

- **Styles** (`FormingCurves`, covered by `FormingCurvesTest`): `grow` shows a model of cubes cube by cube, each
  growing from nothing to its size over a fifth of the cast, the first with the cast's start and the last whole at
  its end; `storm`, and any forming of the orb, which has no cubes to grow one by one, scales the whole model up
  from 15 % of its size. Both run in the look's `swirl`, particles that appear round the hands and fly in
  (`ClientTickEvent`), one of its first emitter's at the growing edge; `hands` shows the swirl alone. Only a cast
  time forms a model; a channel shows a swirl. Round a forming model only flecks swirl (frost's and fire's): a
  bigger particle hides the model growing in the hands (RLM-440's screenshots); arcane's `hands` add sparkles.
- **Where** (`HandPoints`, covered by `HandPointsTest`): a player's hands meet 0.7 blocks along the look. In the
  caster's own first person the whole arms turn about the eye with the camera (`client/animation/CastArms`), so the
  point is 0.7 ahead of the eye and 0.3 below the line of sight: fixed on the screen, below its middle and off the
  crosshair at every field of view (checked at 70 and 110). Seen from outside it is 0.7 from between the shoulders
  along the look. A mob's hands are its form point (`SpellVisuals#formOffset`: where a custom mob's spec puts its
  hands, `SpellVisuals.Hands`, at the end of its arms in the cast pose, which `rf gen` works out from the model; for
  any other caster 0.75 blocks in front of its hitbox and 0.4 above its eyes; never above its height), where the
  server launches its projectile from ([11.2](#112-casting-server-authoritative)).
- **One size in first and third person** (Matěj, 2026-10-29): a player's forming model is drawn at three quarters
  of its size in flight (`SpellForming#PLAYER_SHARE`), the same in both views, and the local player in first person
  sees a third of the swirl, none of it above the model. A mob's model forms at its full size.
- **An interrupted cast's model fades away** over 8 ticks at the size it had reached: `ClientPayloadHandlers` tells
  `SpellForming` of a cast's end before `ClientCasts` drops it, and one that did not complete fades. A completed
  cast's model is gone at once, as its projectile takes over.
- **The projectile leaves the hands** (`SpellForming#launch`): the server launches a player's formed bolt, and a
  channel's missiles, from the caster's form point, above and ahead of the head, which is not where the hands are on
  the screen. So for its first 4 ticks a player's projectile is drawn blended from the hands to its own path, and
  from the forming model's size to its own, when the player was casting as it appeared. Only the drawing moves: the
  entity flies where the server says. A mob's projectile leaves from where it formed already.
- **Light:** a forming model takes the light of the block its point is in, then its look's light, as a flying one
  does.
- **Telegraphs are forced particles** (ADR 0073 decision 4): a spell area's ring (`SpellArea#drawRing`) and a boss's
  landing ring (`BossMob#markLanding`) spawn with vanilla's limiter override, so the Particles option and the
  32-block distance never hide a zone a player must step out of. Every other spell particle follows the option.

**In code (aim assistance, RLM-345): the target circle.** During the local player's cast-time or channelled spell,
`client/spell/TargetCircle` draws a ring on the ground under the mob the server named in `CastTargetPayload`
([11.2](#112-casting-server-authoritative)), its hitbox's half width plus 0.35 blocks out, so a Warden's is wider than
an Enderman's. Never outside a cast unless highlighted (Q4), and gone with the local player's `CastEndedPayload` or a
logout. `SpellAimingGameTests` reads the payload the server sends a cast's caster. Its look is Matěj's (playtest of
2026-10-29, RLM-468, [ADR 0061](decisions/0061-the-target-circle-is-a-smooth-light-ring-and-the-highlight-toggles.md)):
a smooth, very light yellow circle lying flat, no particles and no animation, the same for every spell, as easy to see
in the dark as in daylight and lighting nothing. It is geometry, not a texture: the client extracts the mob's position
between two ticks with the level's render state (`ExtractLevelRenderStateEvent`) and submits 96 to 720 segments (by its
size) of three bands, a 1/16 block core and a 0.1 block glow fading out on each side (`SubmitCustomGeometryEvent`),
through vanilla's `RenderTypes#debugQuads`: translucent position and colour quads with no lightmap, no fog and no depth
write, so neither night nor a torch changes it, every frame, also while paused. **The Highlight Spell Target key**
(RLM-468, `SpellKeys#HIGHLIGHT_SPELL_TARGET`, Left Alt by default, which no key of the pack binds alone, under
Realmforge Spell Bar) shows it without a cast. The client option Highlight Spell Target
(`ClientConfig#HIGHLIGHT_SPELL_TARGET`, a row of the Realmforge config screen) makes it a toggle (the default: a press
switches the highlight on until the next press) or Hold (on while the key is held). Alt is also a modifier (the pack's
Alt+T and Alt+K, Windows' Alt+Tab), so a toggle counts only a lone press (RLM-522,
[ADR 0069](decisions/0069-spell-slots-5-and-6-on-c-and-y-and-a-lone-alt-press-toggles-the-highlight.md)), as vanilla's
F3 counts its overlay: after every NeoForge `InputEvent.Key` and `InputEvent.MouseButton.Post` (fired once vanilla set
the key mappings), `TargetCircle` hands the mapping's own `isDown()` to `client/input/LonePress` (`LonePressTest`), so
a mouse button or Better Key Binds' secondary key bound to it counts as well. It flips the toggle on the mapping's
release only when it went down in game with no screen open, no other key went down in between, and the window still
has its focus (GLFW releases held keys after the focus is lost, which is how Alt+Tab ends); a release no event
announced (a screen opening releases every mapping) is caught on the client tick and counts for nothing. While the
highlight is on, `TargetCircle` draws the ring under the mob the server names
in `HighlightedTargetPayload` ([11.2](#112-casting-server-authoritative)), unless the local player's cast names its own
mob, which wins (`TargetCircle#under`, `TargetCircleTest`). It tells the server when the highlight goes on and off,
forgets the highlighted mob at once when it goes off, and drops a pick that arrives while it is off (RLM-521); a logout
switches it off.

### 11.7 Class spells and stances

Decided by Matěj (2026-10-23/24, RLM-391 and RLM-392); C4 Class kits (RLM-27) built these spells, the engine parts
they need (the stun, spell penetration, per-hit armor shred, the crit overflow, ranks that grow an effect) and their
first balance pass (below); C5 (RLM-333) builds the specialization trees they start ([10.1](#101-races-and-classes)).
The stances come a little later in each tree, as aura spells (RLM-595, RLM-596). The hit moment of
the instant Warrior spells (below) comes with their animations (RLM-399, in C6, RLM-29) and changes
[11.2](#112-casting-server-authoritative) step 3, "Instant spells run now"; until then C4 deals their damage at once,
to a single target. Damage labels (Low, Medium, High) compare a spell with the other spells; they are not numbers.

- **Ranks:** every specialization's first spell has max rank 5 (its maximum level, [11.1](#111-model)). A rank
  raises the spell's damage (its base and, since RLM-534, its coefficient of the caster's power: Frostbolt
  8/9/10/11/12 + 100/115/130/145/160 % of Spell Power since RLM-572, Slam 4/5.5/7/8.5/10 + 120/140/160/180/200 % of
  Attack Damage, system C in [11.1](#111-model)) and its effect. **Cooldowns generally don't shrink with rank:** a spell
  gets a lower base cooldown instead of a high one that shrinks later, since Cooldown Reduction lowers it as the player
  progresses ([11.5](#115-resources-cooldowns-modifiers)); exceptions exist (Matěj, 2026-11-03), such as Frost Nova's
  and Ice Barrier's (RLM-572).
- **Who is limited by what:** the Warrior's spells are instant with longer cooldowns; the Mage's main spells are
  limited by their cast time and have short or no cooldowns, as in WoW. For casters Cast Time Reduction does much
  what Cooldown Reduction does: it sets how often a spell can be cast. Cooldown Reduction is primarily a caster stat;
  it also shortens Warrior spells, but a full-CDR Protection Warrior would have plenty of utility and little damage
  or durability. The global cooldown (0.5 s, [11.5](#115-resources-cooldowns-modifiers)) still applies to all of
  them, so no spell can be spammed even when its cast time drops very low.

**The Mage's first spells** (RLM-391):

| Specialization | First spell | Damage | Cast and cooldown | Effect by rank 1 / 2 / 3 / 4 / 5 |
| --- | --- | --- | --- | --- |
| Fire | Fireball | Medium | 1.5 s cast at every rank, no cooldown | Burning (fire damage over time) I / I / I / I / II |
| Frost | Frostbolt | Medium | 1.5 s cast at every rank, no cooldown | Slowness I / I / I / I / II (RLM-572: I / I / II / II / III, 4 s) |
| Arcane | Arcane Missiles | High | a 1.5 s channel of 3 missiles, one every 0.5 s, at every rank (RLM-518), no cooldown; costs more mana than Fireball or Frostbolt | spell penetration 5 / 10 / 15 / 20 / 25 % |

- Only the cast time limits Fireball and Frostbolt. Cast Time Reduction later brings them down to 0.75 s, never
  below (RLM-769): in the early and mid game they are the main damage, and later the player
  casts many other spells around them.
- **Arcane Missiles fires its 3 missiles in 1.5 s** (Matěj, 2026-10-29, RLM-518; it was 3 s): one at 0.5 s, 1 s and
  1.5 s, as every player channel ticks every 0.5 s, so it matches Fireball's and Frostbolt's 1.5 s cast. Its damage
  per second is now above theirs, which the playtest rebalances.
- Cast Time Reduction shortens Arcane Missiles' channel and keeps its 3 missiles: all the ticks come closer together
  (an effect over time it applies keeps its own pace, RLM-487). That is enough scaling: fewer seconds and more missiles together could be a problem, and not reducing
  a channel's time would be wrong globally.
- "No cooldown" is only for these base spells: many other Mage spells, Ice Block above all, keep normal cooldowns.
- This replaced the proposal of 2026-10-19 (a 1 s cast at rank 1 down to instant at rank 5, and 3 / 3 / 4 / 4 / 5
  missiles).

**The Warrior's first spells** (RLM-392; rage costs approximate, confirmed by Matěj on 2026-10-24):

| Specialization | First spell | Damage | Cast and cooldown | Rage | Effect by rank 1 / 2 / 3 / 4 / 5 |
| --- | --- | --- | --- | --- | --- |
| Arms | Slam | High | instant, about 6 s | about 30 | that hit has an extra 5 / 10 / 15 / 20 / 25 % Armor Shred |
| Fury | Reckless Strike | Medium | instant, about 4 s | about 20 | that hit has an extra 10 / 15 / 20 / 25 / 30 % Crit Chance |
| Protection | Shield Bash | Medium | instant, about 6 s | about 15 | stuns its targets for 0.5 / 0.75 / 1 / 1.25 / 1.5 s |

- **Instant** means the spell starts at once (Matěj, 2026-10-24). It still plays out over its animation (about 0.5 to
  1.5 s), with a cast bar that counts it down (Matěj's playtest of 2026-10-31), and deals its damage at the hit moment
  during it: Slam at the middle of its 0.5 s swing, Reckless Strike at first contact a quarter of the way into its
  0.5 s, Shield Bash at first contact after 0.25 s of its 0.5 s.
- **Areas:** most melee spells hit an area, and single target stays for spells like Execute (Matěj, 2026-10-24).
  Slam is D4's Warrior starting spell, "a Slam but AoE", and Shield Bash's stun hits an area too. Their hit shapes
  (RLM-399) are Better Combat's sword hitboxes at the player's melee reach: Slam and Reckless Strike the swing, Shield
  Bash the narrower stab ([11.3](#113-spell-entities)); the Mage's bolts splash.
- **Shield Bash** hits with the shield, not the weapon: it needs a shield in either hand and needs no weapon. The
  other hand may hold a one-handed weapon or nothing, so it works in Defensive Stance (Matěj, 2026-10-27,
  RLM-418).
- **Crit overflow:** a hit's crit chance above 100 % (Reckless Strike's bonus can take it there) turns into crit
  damage 1:1: every 1 % of chance above 100 % adds 1 % crit damage ([9.1](#91-damage-pipeline)).
- **Rage:** the cost is the same at every rank (spent per second of cooldown: Slam and Reckless Strike 5, Shield
  Bash 2.5; Protection also gains rage from damage taken, [11.5](#115-resources-cooldowns-modifiers)). C4 tunes the
  costs together with the rage gain. A spell may cost 0 rage, but these first spells don't.
- **Later in the trees:** Mortal Strike (Arms) will reduce healing, since our custom mobs and especially bosses heal;
  Bloodthirst (Fury) becomes a self-buff; Lifesteal comes later in the kit.
- **Stuns:** ordinary mobs get no stun immunity or diminishing returns for now (outside boss fights the player rarely
  fights one mob alone), nerfed in the playtest if needed. Bosses are set one by one: by default neither immune nor
  shortened, but many get stun immunity, a stun only once in a while, or stuns only in some phases.
- **No pure tank or pure healer:** every class stands on its own; Protection and the Paladin (RLM-162) are bruisers
  that also deal damage.

**Stances** (RLM-392, a first draft; Matěj, 2026-11-03, RLM-595 and RLM-596): each Warrior specialization gets one
stance, a little later in its tree, as an aura spell of the group `stance` ([11.1](#111-model)). Named after WoW's
(earlier drafts called them Fighter, Berserker and Defensive).

| Stance | Specialization | Bonus | Weapon condition |
| --- | --- | --- | --- |
| Battle Stance (RLM-596) | Arms | +5 Armor Pierce and +10 % Armor Shred, at its only rank; no Attack Damage | a two-handed weapon in the main hand |
| Berserker Stance | Fury | + % Attack Speed and + % Lifesteal; the player takes X % more damage | no shield: one one-handed weapon, two one-handed weapons or a two-handed weapon |
| Defensive Stance | Protection | + % damage reduction and − % damage dealt | a one-handed weapon and a shield |

- **One stance at a time:** a player with several stance spells (through dual spec, say) has only one active.
- **Once every 3 minutes** (Matěj, 2026-11-03; the draft's 5) a stance can be turned on, turned off or switched, so
  fast stance swapping can't be abused: the cooldown every aura shares, which Cooldown Reduction never shortens.
  Turning one on is free and off the global cooldown, and it stays on through death and relog.
- **The weapon condition pauses, never ends, a stance:** while it is not met (a one-handed sword in the main hand),
  the stance stays on and only its bonuses pause; that neither turns it off nor starts the cooldown. The condition
  reads the main hand, as a passive spell's does.
- Berserker Stance and Defensive Stance come with the Fury and Protection trees (M3, RLM-218).

**C4's first balance pass** (RLM-27; the numbers are in `content/spells/`, each file's comment says why; the playtest
tunes them). A tree opens four active spells by level 10, chapter 1's cap: its 9 points open rows 1 and 2
([10.1](#101-races-and-classes)). The M1
specializations' first spells are free with the pick (Arms's Slam, Frost's Frostbolt), and each class's kit is its M1
tree (below): the Mage's since RLM-542, the Warrior's since RLM-543. Before its tree, the other trees' first spells
stood in for the Warrior (Reckless Strike at 3, Shield Bash at 5, Battle Shout at 8; Matěj,
2026-10-30).

**The Frost Mage's "Shatter" tree** (RLM-542; Matěj, 2026-10-30, RLM-333's comment and the "Spell Trees to Level 18"
document, chosen for M1, version 1 of every spell, balanced by Claude): WotLK-like rows, about one passive for every
two actives, in Matěj's layout of 2026-11-04 (RLM-631), whose rows open by the points spent in the tree. Points buy
its ranks in the spell trees window (C5, RLM-333, [10.1](#101-races-and-classes)). Shatter needs Frost Nova beside it.
Fireball and Arcane Missiles come back with their trees in M3 (RLM-218).

| Row (points to open it) | Left | Middle | Right |
| --- | --- | --- | --- |
| 1 (0) | | Frostbolt (5) | Cone of Cold (3) |
| 2 (5) | Shatter (passive, 3) | Frost Nova (3) | Ice Barrier (3) |
| 3 (10) | Frostbite (passive, 3) | Ice Lance (5) | |
| 4 (15) | Improved Frostbolt (passive, 3) | Blizzard (3) | Icy Veins (3) |

- **The loop:** slow (Frostbolt, Cone of Cold, Blizzard), freeze (Frost Nova; Frostbite on a Slowness), then Ice Lance,
  × 2 to × 4 against a Frozen target, with Shatter's crit chance against it.
- **Numbers** (Matěj's rebalance of 2026-11-01, RLM-572, which replaced the first numbers; rank 1 to the highest,
  SP = Spell Power): **Frostbolt** 8/9/10/11/12 + 100/115/130/145/160 % SP, 10/15/20/25/30 mana, no cooldown, Slowness
  for 4 s, I / I / II / II / III. **Cone of Cold** 5/6/7 + 80/90/100 % SP to every enemy in a 5-block, 60° cone
  ([11.3](#113-spell-entities)), Slowness II 4/6/8 s, 10 s, 30/40/50 mana. **Ice Lance** instant, 4/5/6/7/8 +
  45/50/55/60/65 % SP, × 2/2.5/3/3.5/4 against Frozen, no cooldown, 15/25/35/45/55 mana. **Frost Nova** 3/4/5 +
  40/50/60 % SP within 4 blocks, Frozen 6/8/10 s, 20/15/10 s, 30/40/50 mana. **Ice Barrier** 25/35/45 mana, 60/45/30 s
  (its shield below). **Blizzard** an 8 s channel at a ground spot, eight waves of 4/6/8 + 40/60/80 % SP within 4
  blocks, one a second, Slowness I (II at rank 3), 40/60/80 mana up front and 15/20/25 a second, no cooldown; Cast Time
  Reduction adds waves instead of shortening it, round(8 × (1 + CTR)), halves up (10 with 20 or 25 %), and its tooltip
  counts them. **Improved Frostbolt** +5/10/15 % Frostbolt damage; rank 3 widens Frostbolt's splash from 1 to 1.5
  blocks instead of the document's "its Slowness also hits the enemies its splash damages", which the splash already
  does (Matěj, 2026-10-31). **Frostbite** a 5/10/15 % chance on the Mage's Slowness to Freeze for 4/6/8 s, once every
  5 s on each target. **Shatter** +10/20/30 % crit chance against Frozen targets; its tooltip says that crit chance
  above 100 % turns into crit damage. **Icy Veins** (Matěj, 2026-11-03, RLM-597) instant, on the Mage, +10/15/20 % of
  the Mage's whole Spell Power for 10/15/20 s (a multiplied total, `content/effects/icy_veins.yaml`), 20/30/40 mana,
  3 minutes at every rank: a Spell Power buff rather than Cast Time Reduction, which is capped for a reason; like Ice
  Barrier, Cooldown Reduction shortens it and a second cast refreshes it. Damage ends Frozen at a 50 % chance ([11.4](#114-status-effects)).
- **Matěj's playtest of 2026-11-01** set Blizzard's 6 s, its 4 blocks and its cost, Frostbite's and Frost Nova's
  Frozen at their top ranks (5 s and 10 s; the lower ranks scaled by Claude, Frostbite 3 s, Frost Nova × 2.5), every
  cost per rank and Frozen's break on damage; Astone died too fast with little effort, and his rebalance of the same day
  (RLM-572, the numbers above) followed it.
- **No cast target** (Matěj, 2026-11-04, RLM-624): RLM-503's "about 40 casts" for an L18 Mage in good M1 gear against
  Astone (about 3,000 health then; 1,500 since RLM-580) is no target any more. A boss's cast count depends on the
  boss (about 60 for high health and low damage, about 30 for low health and high damage); Astone against full
  netherite takes about 31 Frostbolts, about 33 after RLM-616, and is tuned in playtests.
- `FrostTreeGameTests` covers every active's damage, mana and cooldown at rank 1 and its highest rank, Ice Lance
  against Frozen, Frostbite's chance, duration by rank and cooldown, Frozen breaking on about half the hits, the cone,
  the nova, Blizzard's eight waves and their mana, its ten waves with 20 and 25 % Cast Time Reduction, the wider
  splash, the tooltips (Blizzard's waves and cost, Frost Nova's cooldown by rank, Shatter's overflow line) and the kit by
  rows.

**The Arms Warrior's "Bloodletter" tree** (RLM-543; Matěj, 2026-10-30, RLM-333's comment and the "Spell Trees to Level
18" document, chosen for M1, version 1 of every spell, balanced by Claude): the same kind of rows, in Matěj's layout of
2026-11-04 (RLM-631), the first two holding four actives (D4). Points buy its ranks in the spell trees window (C5,
RLM-333, [10.1](#101-races-and-classes)). Reckless Strike and Shield Bash come back with their trees in M3. Bloodthirst
needs a point in Overpower and one in Rend: it procs on Rend's ticks and opens Overpower's window. Battle Stance
(RLM-596, an aura, above) stands at R3, left, and Overpower stays at R3, middle, so RLM-596's earlier move of Overpower
to level 18 is dropped.

| Row (points to open it) | Left | Middle | Right |
| --- | --- | --- | --- |
| 1 (0) | | Slam (5) | Victory Rush (3) |
| 2 (5) | Charge (2) | Rend (3) | Deep Wounds (passive, 3) |
| 3 (10) | Battle Stance (aura, 1) | Overpower (5) | Bloodthirst (passive, 2) |
| 4 (15) | Battle Shout (2) | Execute (3) | Two-Handed Specialization (passive, 3) |

- **The loop:** Charge in for rage, Rend to bleed and Slam on cooldown; blocks and Bloodthirst's procs on Rend's
  ticks open Overpower, crits bleed through Deep Wounds, kills open Victory Rush, and Execute finishes, refunding rage
  for a kill.
- **Numbers** (rank 1 to the highest, AD = Attack Damage; Matěj's comments of 2026-11-03 on the Warrior design page, and
  his rebalance of that evening, RLM-604): **Charge** a rush at an enemy 3 to 10 blocks away (12 at rank 2) at 24 blocks
  a second that stuns every enemy within 1.5 blocks of the landing for 3 s, 10/20 rage, 10 s. **Rend** 5/6/7 +
  50/60/70 % AD, then its bleed of 8/10/12 + 90/110/130 % AD over 6 s, 20/30/40 rage, 6 s. **Overpower** 6/7/8/9/10 +
  120 to 180 % AD with +10 to 30 % crit chance (above 100 %, crit damage), for 5 s after a block, 20 rage, 4 s.
  **Victory Rush** 5/6/7 + 80/90/100 % AD and a heal of 10/15/20 % of max health, for 20 s after a kill that is not
  gray, 10 rage, no cooldown but the global one, and a cast closes the window. **Execute** below 20 % health, 10/12/14 +
  190/210/230 % AD, 10/20/30 rage and up to 30 more for 3 % more damage each, 5/10/15 rage back for a kill, no cooldown
  but the global one. **Deep Wounds** a crit bleeds for 20/40/60 % of its damage over 6 s, rolling into what is left. **Bloodthirst** a 10/20 % chance on a tick of Rend's bleed to open Overpower, once every
  6 s on each target. Slam, Battle Shout and Two-Handed Specialization: below and [11.1](#111-model).
- **The target** (RLM-503): about 35 damage a second before armor at level 18, against the Frost Mage's about 40, so
  both kill Astone (about 3,000 health in RLM-503's balance; 1,500 since RLM-580) in 2.5 to 3 minutes.
- `ArmsTreeGameTests` covers every active's damage at rank 1 and its highest rank, Rend's bleed, Overpower only after
  a block, Victory Rush only after a kill that is not gray and its heal, Execute's condition, extra rage, refund and lit
  slot, Charge's closest point, stun and hop back (from either side) and its distance by rank, a player's Charge
  landing on the server (within a tick of travel, at its timeout and with its target gone, RLM-602), Deep Wounds' share,
  Bloodthirst's proc, the tooltips' next rank, the kit by rows, the handoff's setup line, the rage and cooldowns
  above (RLM-604), and Battle Stance's bonus only with a two-handed weapon (RLM-596).

- **Slam:** 5 + 1 per rank + 150 % of attack damage and 20 % more per rank, 30 rage, 4 s, needs a melee weapon (RLM-499); armor shred
  5 % per rank. **Reckless Strike:** 2 + 1 per rank + 100 % of attack damage, 20 rage, 4 s, a melee weapon; crit
  chance +10 % and 5 % more per rank. **Shield Bash:** 1 + 0.5 per rank + 60 % of attack damage, 15 rage, 6 s, a
  shield; Stunned 0.5 s and 0.25 s more per rank.
- **Frostbolt:** 8/9/10/11/12 + 100 to 160 % SP (system C, RLM-534; RLM-572), 10/15/20/25/30 mana; Slowness 4 s, II
  from rank 3 and III at rank 5 (RLM-572). **Fireball** (out of the M1 kit since RLM-542): 8 + 2 per rank, 12 mana; Burning (0.75 fire every 0.5 s, many small ticks, RLM-518) 4 s and 0.5 s more per rank, II from
  rank 5. **Arcane Missiles:** 3 × (5 + 1 per rank), 12 mana a second.
- **The self-buffs** (Matěj, 2026-10-30): the Warrior's **Battle Shout** (max rank 2, no rage, 1 minute: +5/10 %
  attack damage and +10/20 % attack speed for the Warrior and the allies within 10 blocks for 10 minutes; Matěj,
  2026-11-03) and the Mage's **Ice Barrier** (max rank 3, 25/35/45 mana, 60/45/30 s since RLM-572: +10 / 20 / 30 Magic
  Shield for 10 / 20 / 30 s, filled at once; the Mage survives
  through shields, not heals, Matěj, 2026-10-22). Spell power raises neither, Cooldown Reduction shortens both, and a
  second cast refreshes the effect instead of stacking it.
- **Will To Survive** (the Human's racial): free, 1 minute, cast while stunned, of no school.
- **Arcane Missiles' damage per second** stays above Frostbolt's and Fireball's (Matěj, 2026-10-30: Frostbolt slows,
  Fireball burns, Arcane Missiles should deal the most damage).
- **Rage gain** stays at the Warrior's starting numbers, and the pool loses 5 a second once out of combat (RLM-594;
  [11.5](#115-resources-cooldowns-modifiers)).

**Open, for the playtest:** the numbers above; Berserker Stance's and Defensive Stance's percentages (X);
whether Frostbolt stays the Mage's D4 starting spell ("a Frostbolt-like fast single-target cast that slows",
RLM-54), as C4 made it.

## 12. Talents

**No talents as of v1.0.0** (Matěj, 2026-11-03, RLM-28, RLM-586): they could be added later, but they are not
planned. They were postponed indefinitely on 2026-10-16 ([ADR 0044](decisions/0044-third-party-mods-by-milestone.md));
each class's spells form specialization spell trees with ranks and passive spells instead (C5, RLM-333; RLM-218,
[10.1](#101-races-and-classes)). No code of talents exists: RLM-628 removed F3's unused `talent` package and its
`talents` attachment ([7](#7-player-state)). The design below is kept for reference, should talents ever come; the
proc engine at its end exists since C3a and serves passive spells.

- **Model:** one `realmforge:talent_tree` entry per tree with its grid size and nodes: id, column, row, icon, max
  rank, prerequisites (another node at some rank; points spent in the tree for each tier) and typed effects per
  rank.
- **Effect types:** attribute modifier; spell modifier (for one spell or a whole school: cast time, cost, cooldown,
  damage, added effects); grant spell; proc (on hit, crit, kill or being hit: cast a spell or apply an effect).
  Big-impact talents are combinations of these.
- **Procs never trigger procs:** a proc's spell or effect runs with a proc origin in its `EffectContext`, our
  damage source carries it, and the proc engine ignores hits that have one. Otherwise a guaranteed on-hit proc
  that deals damage would trigger itself until the server's stack overflows. A status effect applied by a proc
  keeps the origin for all its later ticks ([11.4](#114-status-effects)), so a proc's damage over time cannot
  start a chain either, and its application fires no applies-effect proc, also when a proc's spell lands it ticks
  later (a bolt's Slowness): `Effects.applying` hands the `MobEffectEvent.Added` listeners the source of the
  application `Effects.apply` is making (RLM-564).
- **Learning:** on level-up, `character` grants points through `talent`'s API, as its class data says (for example
  one per level from some level on). `LearnTalentPayload(tree, node)` → pure `TalentRules` check that the tree is
  one of the player's class trees (a provider that `character` implements), points, prerequisites, tier and rank →
  the `talents` attachment → stats and spell modifiers are recomputed. Respec is a QA command first, an in-game way
  later.
- **Validation:** Python checks every tree (no cycles, every node reachable, the tier math works out); JUnit
  property tests check that no sequence of payloads reaches an invalid allocation.
- **Glyphs** (not planned either) would reuse the same effect types, with glyph items as the source.
- **Screen:** a WoW-style grid, drawn from a pure `TalentTreeView`.
- **In code (C3a-4, RLM-212): the proc engine.** A `spell/Proc` has an id, a trigger (`HIT`, `CRIT`, `KILL` or
  `HIT_TAKEN`, from its holder's side), a chance, an internal cooldown in ticks (research SP-15) and an action: cast a
  spell (`CastSpell`, at the other entity, or for a kill at the point where the victim died, so a `self` spell takes
  the holder) or apply a status effect (`ApplyEffect`, to the holder or the other entity). `spell/Procs` reacts to
  `CombatEvent.Hit` (every hit with an attacker: melee, ranged and spells, a dodged one never) and to kills
  (`LivingDeathEvent`, last, so a totem's save counts), and fires the procs that every `Procs.Source` gives the
  entities involved; passive spells give theirs (RLM-540), items will add theirs, and the QA mod adds `QaProcs` for
  its tests.
  A proc fires at its chance outside its internal cooldown, which starts once its spell was cast or its effect took
  hold. Its spell goes through `SpellCaster#castProc`: at once and free, whatever its cast type, without the spell's
  cooldowns or the global cooldown, while another cast runs. The proc origin is the proc's id: `EffectContext`
  carries it to every effect, a projectile or an area keeps it, `DamageEffect` puts it into its
  `combat/SchoolDamageSource`, and `Procs` ignores every hit and kill whose source carries one. Vanilla status
  effects' ticks have no attacker, so no proc reacts to them; our own status effects (C3c) keep the origin: a proc's
  `apply_effect` records it in the effect's source, and the effect's ticks carry it.
  Internal cooldowns are transient, by holder and proc id. `ProcGameTests` covers a proc on hit and its internal
  cooldown, a proc's own hit triggering nothing, and the crit and kill triggers.
- **In code (RLM-540): procs of passive spells.** Two more triggers: `APPLIES_EFFECT` (the holder gave another entity a
  status effect, `MobEffectEvent.Added`; Frostbite on the player's Slowness) and `TICK` (a tick of the holder's damage
  over time, which `SchoolDamageSource.Tick` names; Bloodthirst on Rend's), each watching a named effect and, for a
  tick, a named spell; a third action, `OpenWindow`. A proc's internal cooldown may run per target
  (`Proc#perTarget`), as every passive spell's does (research SP-15). While a proc's action runs, nothing it sets off (a
  status effect it gives, a spell it casts) fires another proc, so the rule holds for synchronous chains too; a
  proc's `ApplyEffect` records its origin in the effect's source. `WindowsAndProcsGameTests` covers Frostbite's per-target
  cooldown, Bloodthirst and Deep Wounds.
- **In code (RLM-543): a proc's damage over time.** A fourth action, `DamageOverTime` (a passive's `damage_over_time`,
  Deep Wounds): a hit or crit proc gives the entity hit the holder's stack of a status effect with stacks
  ([11.4](#114-status-effects)), named after the passive spell, dealing a share of the hit's damage after its
  reductions (`CombatEvent.Hit#getInflictedDamage`, which `Procs` hands to a hit's and a crit's procs) over its
  duration. A stack the entity already has from the same passive is replaced, and what it had left
  (`StackTicks#remaining`) is added to the new one, so every crit's share is dealt. The stack carries the proc's
  origin, so its ticks fire no proc. `ArmsTreeGameTests` covers Deep Wounds' share and the roll.

## 13. Items, gear and loot

- **M1:** fixed-stat gear from YAML (RLM-172, RLM-197): an item's `gear` (`content/items/`) makes it a wand or a piece
  of armor, a plain `Item` with vanilla's components, so no gear class of our own exists:
  - durability (`Item.Properties#durability`, which stacks it to 1), enchantability (`enchantable`) and its repair
    material (the `REPAIRABLE` component, an item or a tag);
  - its fixed stats as vanilla attribute modifiers (`ATTRIBUTE_MODIFIERS`) in its slot's `EquipmentSlotGroup`, with
    per-slot ids from [8.2](#82-where-modifiers-come-from), so they count only in that slot and vanilla applies and
    removes them with the equipment. NeoForge's tooltip lists them under "When in Main Hand" or "When on Head", the
    base attack lines first in green and our stats after them in blue (`AttributeUtil`);
  - components that name registry entries (the attributes, a repair tag, an equip sound) are built once the
    registries exist (`Item.Properties#delayedComponent`, whose context is the full registry lookup), so generated
    code never depends on registration order;
  - a **wand** (`kind: wand`) adds a base attack damage and speed (vanilla's base modifier ids) and vanilla's `WEAPON`
    component, so a hit wears it by one as a sword's does; casting a spell wears the wand in the caster's main hand
    by one too, once per cast, when it begins (`spell/SpellCaster#wearWeapon`, through the item tag `realmforge:wands`
    the pipeline writes, so `spell` never names an item and needs no dependency on `item`). A wand is
    **two-handed** (`gear.two_handed`, item tag `realmforge:two_handed`; Matěj, 2026-10-26): while one is in a
    player's main hand, every shield (`c:tools/shield`) is locked, and stays locked for 3 minutes after it leaves the
    hand. `item/TwoHandedGear` keeps the lock per player (by UUID, since a respawn builds a new player), shows it as
    vanilla's item cooldown on every shield (which also refuses blocking), and puts a shield held in either hand
    while it lasts into the bag, with a message in the action bar: a free slot of the main inventory (9 to 35), never
    the hotbar, so it does not come back into a hand by itself, or, with the bag full, a plain drop at the player's
    feet, not thrown and not counted as the player's drop (RLM-461; Matěj, 2026-10-28), which is not picked up into the
    selected slot while the lock lasts and the bag is full (`ItemEntityPickupEvent.Pre`; a shield does not stack, so a
    pickup takes the first free slot, often the selected one, and would drop again at once; with a bag slot free, the
    tick's end stows it there). A death and a logout end the lock (`PlayerRespawnEvent`, `PlayerLoggedOutEvent`); a
    return from the End keeps it. A client rebuilds its player, and forgets its cooldowns, at every dimension change,
    so `PlayerChangedDimensionEvent` and the End's respawn put what is left of the lock on the shields' cooldown again.
    The lock is its own, not the cooldown, so a shield an axe disabled stays in hand. It is not Better Combat's
    two-handed weapons, which block with right click ([9.3](#93-blocking-with-two-handed-weapons));
  - a **melee weapon** (`kind: weapon`, RLM-617; [gear design](design/gear.md#our-melee-weapons-the-katana-the-hammer-and-the-rapier))
    names its `weapon_type`, `katana`, `hammer` or `rapier`, which says what the game makes of it
    (`schema/item.py` `WEAPON_TYPES`): its Better Combat preset ([9.2](#92-better-combat)), whether it takes both
    hands and whether it is sword-like. Like a wand it adds its base attack damage and speed and vanilla's `WEAPON`
    component (a hit wears it by one), and vanilla's `TOOL` component as a sword's: 2 wear for a block broken, no
    block broken in creative mode, and for the sword-like types the sword's rules (cobwebs, what swords cut at once
    and faster), read from the block tags when the components are built. It joins `realmforge:melee_weapons` (the
    melee spells' requirement), `realmforge:sword_like` when its type is (the Human's Sword Specialization: the
    Katana and the Rapier, never the Hammer), and `minecraft:enchantable/melee_weapon` (Sharpness, Fire Aspect,
    Looting, Knockback) but not `minecraft:swords`, so it takes no Sweeping Edge and no sword-only data of another
    mod. Its item model's parent is `minecraft:item/handheld`, so it is held like a tool. Its other numbers are
    plain modifiers: Armor Shred, and the Katana's reach as `minecraft:entity_interaction_range`. A two-handed type
    is two-handed to Better Combat alone: it is raised to block and empties the off hand while held
    ([9.3](#93-blocking-with-two-handed-weapons)), and takes no shield lock (`gear.two_handed` is a wand's field).
    To Apotheosis it is a `melee_weapon`, by its attack damage ([19.4](#194-optional-integrations));
  - **armor** (`head`, `chest`, `legs`, `feet`) gets vanilla's `EQUIPPABLE` component with its slot, equip sound and
    look: an equipment asset `assets/realmforge/equipment/<look>.json` with a body and a leggings layer, whose two
    textures the pipeline composes from the look's cloth and trim tiles (RLM-505, `generate/worn_armor.py`,
    [6.2](#62-what-each-content-type-becomes); a placeholder until a look has a cloth tile). It has no
    `humanoid_baby` layer, so a baby mob that picks a piece up shows none. Caster robes give no armor: magic shield,
    spell power, max mana and cooldown reduction;
  - gear joins vanilla's enchantable tags of its kind (`minecraft:enchantable/durability`, and armor its slot's tag and
    `enchantable/equippable`), not vanilla's armor tags, so robes take armor enchantments but no armor trims.

  Recipes come in vanilla's three kinds (shaped, shapeless, smithing upgrade), with vanilla item tags as ingredients.
  Vanilla's rarity (`Item.Properties#rarity`) comes with the first items that need it.
- **Netherite upgrades** (RLM-566; [gear design](design/gear.md#netherite-upgrades)): a Ruby, Sapphire or Topaz
  Upgrade (eight gems around a diamond) goes on one netherite piece at a smithing table with a Netherite Upgrade
  Smithing Template, at most one per piece and no set bonuses. `item/NetheriteUpgradeRecipe` is a smithing recipe of
  our own type (`realmforge:netherite_upgrade`, `item/ItemRecipes`), shaped as vanilla's armor trim recipe: template,
  a piece of `#realmforge:netherite_upgradable` and the upgrade's item make the same piece, enchantments, damage and
  name kept, with the data component `realmforge:netherite_upgrade` (`item/ItemComponents`) naming the upgrade's entry
  of the synced datapack registry `realmforge:netherite_upgrade`; a piece that already carries one matches no recipe,
  so the table shows nothing. The component names the entry instead of copying its bonus, so a rebalanced upgrade
  reaches the pieces already upgraded. While the piece is worn, `item/NetheriteUpgrades` adds the bonus of its
  archetype (`#realmforge:netherite_upgradable/melee`, vanilla's netherite armor; `/caster`, our Netherite robes) in its
  armor slot through `ItemAttributeModifierEvent` ([8.2](#82-where-modifiers-come-from)), reading the entry through
  NeoForge's `CommonHooks#resolveLookup` on the server and on a client alike; NeoForge's tooltip lists the bonus under
  the slot's heading, and `client/tooltip/NetheriteUpgradeTooltip` adds the upgrade's name in its gem's colour below
  the stats. `NetheriteUpgradeGameTests` cover the worn bonus, the one-upgrade rule, each archetype's values and the
  tooltip line.
- **Robes are no armor to Apotheosis** (RLM-546): every armor piece of ours is the caster's, so the pipeline files it
  under the robe loot category of its slot (`realmforge:robe_head`, `robe_chest`, `robe_legs`, `robe_feet`) in
  Apotheosis's data map `apotheosis:loot_category_overrides`; armor affixes and armor gem bonuses never reach it
  ([19.4](#194-optional-integrations)).
- **Enchantments** (RLM-537): `content/enchantments/` writes vanilla's data-driven enchantments
  (`data/realmforge/enchantment/<id>.json`), protections for now: points per level in vanilla's shared protection
  pool against one damage type tag, as Projectile Protection's. The pool stops at 20 points, 80 % (the pack's Apothic
  Attributes formula `1 - min(protPoints, 20) / 25`, vanilla's; Apothic Enchanting changes no cap). An enchantment's
  highest level with Apothic Enchanting goes into that mod's data map `apothic_enchanting:enchantment_info`, which
  NeoForge merges with its own (its default extends a level until the table's power reaches 200, past VIII for
  Projectile Protection's costs); vanilla's `max_level` counts where it does not reach.
  - **Magic Protection** (`realmforge:magic_protection`; Matěj's pick of 2026-11-01): 0.5 point per level against
    `#realmforge:is_magic` (every magic school and vanilla's magic, [9.1](#91-damage-pipeline)), up to VIII (IV in
    vanilla), Projectile Protection's weight and costs, in `#minecraft:non_treasure` (the table, random loot, mobs'
    and traders' gear). VIII on all four pieces is 16 points, 64 % against magic, Protection IV's twin; together they
    stop at the cap. It is no stat: the sheet's Resistances column reads the pool through
    `combat/EnchantmentProtection` (RLM-235), so it counts there.
  - **Two protections per piece** (Matěj, 2026-10-30): any two different of Protection, Fire, Blast, Projectile and
    Magic Protection, never a third. Vanilla can only exclude pairs, so `#minecraft:exclusive_set/armor` loses Fire,
    Blast and Projectile Protection (NeoForge's tag `remove`; Apothic Enchanting already takes Protection out) and
    `item/ProtectionLimit` counts `#realmforge:protections`: the anvil's result with a third protection added is
    refused (`AnvilUpdateEvent`, which carries vanilla's result); vanilla's enchantment selection (loot's
    `enchant_with_levels`, mobs' and traders' gear) and Apothic Enchanting's table pick one enchantment at a time and
    drop the candidates that do not combine with each pick, and after the second protection two mixins drop the
    other protections too, so a roll keeps its size ([19.3](#193-mixins-and-access-transformers)). Apothic
    Enchanting's library hands out books of one enchantment, which go through the anvil. `MagicProtectionGameTests`
    cover a frost hit (16 % off at VIII on one piece) and a physical one (untouched), the cap, the anvil, 300 loot
    and 300 table rolls, and the levels.
- **Item uses** (RLM-196): an item's `use` in content says what right-clicking it does, one item used up each time;
  a scroll's use comes after a 3 s charge ([10.2](#102-leveling), `character/Scrolls`).
  Each use is game code in the feature it belongs to, which finds its items through the item tag
  `realmforge:use/<use>` that the pipeline writes; the code never names the items, so `character` needs no
  dependency on `item`. A use and an item's `flavor` line are its tooltip: the vanilla lore component on the item's
  default components, the use as a green "Use:" line from `content/texts/item_use.yaml`, the flavor line in vanilla's
  lore style. The first use, `unlearn_stat_points`, is the Scroll of Oblivion's ([10.2](#102-leveling)).
- **Rarity, affixes, gems, reforging and enchanting (M1) come from Apotheosis**, Apothic Attributes and Apothic
  Enchanting, which are in the pack ([ADR 0038](decisions/0038-apotheosis-carries-gear-rarity-affixes-gems-and-enchanting.md)):
  its five rarities (mythic shown as Legendary), affixes, gems and sockets live in its own data components and data,
  and its tables reforge, salvage and augment. There is no rarity of our own (vanilla's `Rarity` stays as it is), no
  `realmforge:affixes` component and no item level. We fit it to our systems: its stats point at ours, its data is
  generated from `content/` (RLM-272), our wands get a loot category of their own (RLM-273; our curio slots' follow Curios, RLM-556), and its
  world tier follows our realms ([Apotheosis design](design/apotheosis.md)). Apotheosis takes any item whose
  `EQUIPPABLE` slot is an armor slot for armor, our robes too, so the [gear design](design/gear.md#loot-categories)
  proposes robe categories as well. Apothic Attributes' own crit and dodge are switched off
  ([19.4](#194-optional-integrations)).
- **Coins** (RLM-284; [ADR 0040](decisions/0040-coins-and-data-driven-merchant-trades.md),
  [ADR 0072](decisions/0072-a-fourth-coin-the-converter-by-use-and-coin-drops-by-level-and-rank.md);
  [coins design](design/coins.md)): Copper, Silver, Gold and Platinum Coin, items of `content/items/` with a `coin`
  block (its `value` in copper: 1, 100, 10000, 1000000), stacking to 99, in the item tag `realmforge:coins`. Money is
  an amount of copper, paid in the largest coins. The pipeline writes the chain into `GeneratedCoins` (smallest first),
  which `item/Coins`, the coins' public API, reads: `chain`, `indexOf`, `value` of a stack and `stacks` of an amount;
  the arithmetic is the pure `item/CoinMath` (`split`, `merges`, `rate`), which the pipeline computes too
  (`schema/coin.py`; a GameTest compares the two). No currency mod, no wallet and no balance: coins are plain items.
  - **The converter is using a coin** (`item/CoinConverter`, on `PlayerInteractEvent.RightClickItem`; no block, no
    screen, no crafting grid): a use merges every full hundred of that coin in the inventory (every slot, the hotbar
    last) into the next larger coin and leaves the rest below a hundred; sneaking while using it breaks one coin of
    the held stack into 100 of the next smaller. Merging is the plain use because it is the common and the harmless
    one. With fewer than a hundred a use fails, and the action bar says how many it takes; the smallest coin does not
    break and the largest does not merge (the use passes). Each conversion puts vanilla's item cooldown on that coin
    for 10 ticks, so a held button converts at a pace a player can follow (vanilla refuses a use during it before the
    event fires). The event runs on both sides and answers the same from the client's copy of the inventory, so the
    arm swings exactly when the server converts; only the server changes anything.
  - **Change that does not fit drops at the player's feet** (`Coins#give`): stacks of the coin first, then free slots,
    slot by slot (`Inventory#add(ItemStack)` would void the rest for a player in creative mode), and what is left as
    a plain drop without motion, as a locked shield's.
  - **The tooltip** names both uses in green where the chain has that neighbour: "Use: Merge every 100 Copper Coins
    into 1 Silver Coin", and the break with the sneak key as a keybind component, so it shows the player's own binding.
- **Mob coin drops** (RLM-286; ADR 0072): a hostile mob (vanilla's `Enemy`) a player killed drops coins next to its
  own loot. `loot/CoinDrops` adds them in `LivingDropsEvent`, from our own code rather than a loot table (Matěj,
  2026-10-21): the curve `realmforge:coin_drop` at the mob's level (`realmforge:level`,
  [14.1](#141-mob-levels)), times its rank (`stats/MobRanks`, its kill XP multiplier: 0.1 for a swarm mob, 1.5 strong,
  2 elite, 5 miniboss, 10 dungeon boss, 20 realm guardian), times a share between 50 and 150 % picked uniformly,
  rounded half up and at least 1 copper (`loot/CoinDropMath`, pure; the pipeline computes the same). The curve is
  e^(-0.2109 + 0.2113 L - 0.000458 L²): about 1 copper at level 1, 31 at 18, 1 gold at 50 and 5 gold at 60. A mob of
  rank 0 (the smallest slime) drops nothing. **Neither Looting nor any luck attribute is read**, so nothing raises
  it. A drop needs what vanilla's experience orbs need: a player's kill credit (`LivingDropsEvent#isRecentlyHit`, a
  hit of theirs within the last 5 seconds) and the gamerule `mob_drops`; a mob that falls to its death in a farm
  leaves none. Babies drop as their parents do, as with experience. `CoinGameTests` and `CoinDropGameTests` cover the
  chain, both conversions along it, a full inventory in survival and creative, the ranges at levels 1, 50 and 60,
  Looting III with a luck of 1024, the rank and who gets coins.
- **Loot:** loot tables generated from YAML, with our own loot functions (`Registries.LOOT_FUNCTION_TYPE`) where
  vanilla's and Apotheosis's are not enough, so other mods and data packs see ordinary loot tables. A vanilla mob's
  loot keeps its own table: an item's `dropped_by` adds a drop to it through NeoForge's loot modifier
  `neoforge:add_table`, conditioned on the mob's table (`neoforge:loot_table_id`) and rolling a table of ours
  (`data/realmforge/loot_modifiers/item_drops/<item>/<namespace>/<entity>.json`, which NeoForge 26.1 loads one file per
  modifier, without the old `global_loot_modifiers.json` list). Arcane Dust from witches, evokers and illusioners is
  the first (RLM-197). "No trash loot"
  is a validation rule: a denylist plus a minimum value per tier.
- **A player's first loot container** (RLM-319; Matěj, 2026-10-24): an item's `first_container` in YAML puts it into the
  first loot container each player opens, in any structure, whatever the loot table: the Wayfarer's Compass
  ([15.7](#157-the-wayfarers-compass)). It is a loot modifier of ours, `realmforge:first_container`
  (`loot/FirstContainerModifier`), on every table of the kind `minecraft:chest`. Lootr rolls a container for each player,
  so those who open one chest together all find their own. The player's attachment `realmforge:first_container_items`
  records it as the loot is made, whether they take the item or not. Two kinds of containers never count:
  `except_tables` (loot tables by the start of their id, a village's) and `except_structures` (containers inside these
  structures or structure tags, which covers the village mods' tables). Loot nobody opens (a hopper, a broken chest)
  never holds it, and a container whose own loot fills it leaves it to the next one: a chest with 27 stacks, or a
  decorated pot, which has one slot. `CompassGameTests` checks each.
- **Container loot by loot points** (RLM-289, [ADR 0041](decisions/0041-dungeon-containers-hold-loot-through-lootr.md),
  [container loot design](design/container-loot.md)): what a dungeon's chest or barrel holds comes from
  `content/container_loot/` (`normal`, `treasure`, and Undervault's own two, `undervault_normal` and
  `undervault_treasure`), which the pipeline writes as the loot tables `realmforge:containers/<id>`. A table may be
  `like` another and add its options (RLM-732); the loader resolves that once (`schema/container_loot.py`, `resolve`),
  so validation, the generator and the simulation see whole tables, and the game knows no `like`. Vanilla's pools roll each on their own and cannot share a budget, so a table is one
  pool with one entry of our own type, `realmforge:budget` (`loot/BudgetEntry`, a `LootPoolSingletonContainer`; in
  26.1 the registry `minecraft:loot_pool_entry_type` holds the entries' `MapCodec`s themselves):
  - **the budget** (`loot/LootBudget`): a roll's points lie between `min` and `medium` for half of all rolls and
    between `medium` and `max` for the other half, each half evenly, so the medium is the roll in the middle and a
    high roll is rare. They are multiplied by the percent of the opener's world tier and by 1 + luck ×
    `luck_percent` of a hundred, never below 0;
  - **the roll** (`loot/BudgetRoll`, pure): one of the options the remaining points can afford, by weight; its cost
    is paid; and so on until nothing is affordable (64 picks at most). A valuable option leaves little for the
    rest, and an option with a `limit` comes at most that often. JUnit covers it (`BudgetRollTest`), and
    `schema/container_loot.py` rolls the same way to simulate the tables;
  - **an option** has a weight, a cost, a limit, the world tiers it is for, and the loot entry a pick rolls, any
    entry a pool may hold. The pipeline writes vanilla's `minecraft:item` (with `set_count` and
    `enchant_with_levels` on the tag `#minecraft:on_random_loot`, which turns a book into an enchanted book) and
    three entries of ours: `realmforge:money` (`loot/MoneyEntry`: an amount of the smallest coin, given in the
    largest coins), `realmforge:tier_gem` and `realmforge:tier_affix_item` (`loot/TierLootEntry`). Equal stacks of a
    roll join before they reach the container;
  - **points are counted in kills:** a table's `kill_points` (150) are one mob kill, and a coins option costs its
    kills times that and gives 50 to 150 % of the curve `coin_drop` at the tier's level, as a mob drops. A kill's
    coins differ by tier, so the pipeline writes a coins option once per world tier. Every other option is priced
    against that by hand;
  - **the world tier is Apotheosis's** (Haven, Frontier, Ascent, Summit, Pinnacle;
    [Apotheosis design](design/apotheosis.md#world-tiers)). `loot` sits below `compat` ([4.4](#44-dependencies-between-features)),
    so it defines the provider `loot/WorldTiers` (the tier of a player, a gem and an affix item rolled for a loot
    context) and `compat/apotheosis/ApotheosisTiers` implements it when Apotheosis is loaded: the tier is
    `WorldTier#getTier` of the loot context's `THIS_ENTITY`, the opener (Lootr sets it), and the gem and the affix
    item come from Apotheosis's own loot entries without a filter, so purities and rarities follow the tier as in
    its chest loot (the gear design's rarity band per realm is not applied to containers yet, RLM-567); a gem of
    several `rolls` is the purest of them. Our tables never name Apotheosis's entries, so
    they load without it (the lean dev client), where every opener is at the first tier and the two entries give
    nothing. Apotheosis itself raises a player's luck with the tier (× 1.2 at Frontier up to × 2 at Pinnacle,
    its tier augments), which the budget's luck percent then counts;
  - **the realms raise the tier** (RLM-1011): `ApotheosisTiers` also listens for logins and dimension changes. A
    player who never activated a tier gets Haven through `WorldTier#setTier`, whose statistic ends the "Unidentified"
    affix items, and an arrival in a realm, by whatever way, raises them to the realm entry's `world_tier`, never
    down. Every arrival compares, not only the first, so a player who visited the realm before RLM-1011 catches up.
    The listeners live in `compat` because `world` may not use `loot`; `world` only carries the tier's name.
    Changes by hand are off in the pack's config (`config/apotheosis/apotheosis.cfg`);
    `ApotheosisTierGameTests` checks it all;
  - **outside `chests/`:** Apotheosis injects affix items and gems into loot tables under `chests/`; ours lie under
    `containers/`, so its items come only from the budget and the simulation sees everything a container holds
    (Matěj left the choice to Claude, 2026-10-21);
  - **validation:** every item exists; no progression item (a realm's signet, a dungeon's key) comes from a roll
    (research LE-1); at every tier the table has an option, its cheapest fits the least budget, so no container is
    empty, and none costs more than the most a roll there may have;
  - **checked:** `test_container_loot.py` simulates both tables at every tier against Matěj's kill-equivalents (a
    normal container about 2, 4 and 10 kills, a treasure chest 5, 10 and 20), and `ContainerLootGameTests` checks in
    the game the decoded tables against the pipeline's budgets, a roll at two tiers and with luck, the limit, the
    tiers' own options, money, Apotheosis's gem and affix item, the real tables at every tier and in the instance
    dimension, and real containers opened through Lootr at two tiers and with luck (10, 15 and 24 diamonds from a
    table of 1,000 points), which is the evidence that Lootr hands our entry the opener and their luck.
- **Loot containers** (RLM-288): `loot/LootContainers#place` puts a chest, a trapped chest or a barrel with a loot
  table as Lootr's own block, so each player gets their own roll ([15.5](#155-instances)).
- **Rewards:** quest choice rewards are pre-rolled stacks written into the quest files (ADR 0006). RNG item chests
  (M2) are items that roll a loot table when opened.
- **Curios (M3 or later, RLM-625)** supplies curio slots ([ADR 0004](decisions/0004-build-rpg-systems-in-house.md));
  M1 and M2 ship without curios. *Verify* its 26.1.2 API when adding it.

## 14. Mobs and bosses

### 14.1 Mob levels

Built in W1 (RLM-31): `world/DimensionRules`, `world/MobLevelRule` and `mob/MobLevels`, with the scaling in
`mob/MobScaling`. Since RLM-303 (part 1 of RLM-240) the level follows the nearest player instead of the distance
from the dimension's origin, since RLM-342 (part 4) a structure can raise the floor of the mobs it holds, and since
RLM-459 (part 5) a dungeon run gives the mobs in its plot its own level; the bosses' own campaign levels (RLM-304)
and open-world dungeons (RLM-305) come later, and the party lock with the party system (RLM-68).

- **Which mobs:** every hostile mob, vanilla's and later ours: a `Mob` that carries vanilla's `Enemy` marker
  (`MobLevels#getsLevel`). Animals, villagers and golems get none. Bosses take the fixed level from their definition
  (W5a: a `MobLevels.FixedLevel` mob, asked after the sources and before the dimension's rule), or in a dungeon run the
  run's (below).
- **The rule:** `realmforge:dimension_rules` (owned by `world`, server only) gives a dimension an optional mob level
  rule (`content/dimensions/`, [content README](../content/README.md)), which follows the nearest player (Matěj,
  2026-10-16, RLM-240): a mob is up to 3 levels below or above the player's level, each offset by its weight in
  `weights` (5, 10, 20, 30, 20, 10 and 5 % for −3 to +3), never below `entry_level`, the realm's floor (the level
  needed to enter it: Overworld 1, Undervault 6), nor above `max_level` (60). The floor and the cap drop offsets, and
  the rest share the chance by their weights (`MobLevelRule#chances`): a level 6 player in Undervault meets levels 6
  to 9 at 30, 20, 10 and 5 parts of 65. A player below the floor (a level set by command; the realm portal's level
  check is RLM-306) meets every mob at the floor; a player so far above the cap that no offset is left, every mob at
  the cap. So a level 5 zombie never meets a level 60 player, and exploring far punishes nobody. `MobLevelRule` is
  plain Java, and the pipeline computes the same (`MobLevelRuleDef.chances`); a GameTest compares the two at sample
  player levels around the floor, the middle and the cap. A dimension without a rule (the Nether, the End and the
  dungeon instances) gives no level, and its mobs read as level 1; in the instances a run's level takes its place.
- **Sources ahead of the rule:** a feature above `mob` can give the mobs of some places their levels
  (`MobLevels.Source`, added at mod construction with `MobLevels#addSource`; lower asks higher,
  [4.4](#44-dependencies-between-features)). `MobLevels#levelFor` asks every source in turn and falls back to the
  dimension's rule; the spawn and the join below level a mob through it. `dungeon` is the one source today.
- **Dungeon runs** (Matěj, 2026-10-16, RLM-240 section 2; RLM-459): a dungeon type names its base `level`, the level
  of its boss where the campaign places it ([15.2](#152-dungeon-types)). A run's level is that base raised to the
  highest level of its party members online when it opens (`InstanceManager#open`, the pure `RunLevels#runLevel`):
  the base is a minimum, so the level 18 boss of a story dungeon is 50 for a level 50 player. The plot saves it
  ([15.5](#155-instances)), and it holds for the whole run: a member's level-up or a restart changes nothing, and a
  lower level needs a new run. Every mob that gets its level in the plot's cell (spawner mobs, mobs placed with the
  rooms, seal mobs, a summoned mob) takes the run's level by its rank (`dungeon/instance/InstanceMobLevels`, a
  `MobLevels.Source`; `RunLevels#mobLevel`): a boss (NeoForge's `#c:bosses`) at it, a miniboss
  (`#realmforge:minibosses`, which W5 and W6 fill) one below, every other mob two or three below, as likely, never
  below 1: boss 40, minibosses 39, the rest 37 and 38. A run opened without a dungeon type (the QA tests' spike
  rooms) has no level, so its mobs get none. A boss-ending type's base taken from its boss's definition (W5, W6) is
  RLM-304. The party lock (while a run is active nobody joins its party) comes with the party system, RLM-68 (Matěj,
  2026-10-29: moved there from RLM-304).
- **Structure floors** (Matěj, 2026-10-19, RLM-342): the rule's optional `structure_floors` name a world generation
  structure or a structure tag (our own name for a place, `#realmforge:ancient_city`,
  [15.6](#156-world-structures-m2), or vanilla's `#minecraft:village`; read with vanilla's
  `ExtraCodecs.TAG_OR_ELEMENT_ID`), each with a floor above `entry_level` and at most `max_level`. A mob that gets its
  level inside one of such a structure's pieces takes the highest such floor instead of the realm's
  (`MobLevels#floorAt`, `MobLevelRule#chances(playerLevel, floor)`); the rest of the rule holds. Overworld's
  Ancient Cities are 40 and more, for a later questline's Warden (ADR 0044), so a Warden their shriekers call is too;
  one that a deep dark sculk patch outside a city calls (`SculkPatchFeature` places shriekers that can summon) follows
  the realm's floor. `floorAt` reads the spot's chunk at `STRUCTURE_REFERENCES` and each referenced start's chunk at
  `STRUCTURE_STARTS`, as `StructureManager#getStructureWithPieceAt` does, but through
  `ServerChunkCache#getChunk(x, z, status, false)`, which never loads a chunk: a mob of a new chunk is leveled in
  `EntityJoinLevelEvent`, which can fire while that chunk is still loading, where loading another one can deadlock
  (NeoForge's warning on the event). The read misses nothing there: a chunk on its way to full status holds the chunks
  within 8 at `STRUCTURE_STARTS` or later (`ChunkLevel`), and a reference never points farther. A structure that a
  mod adds is named by its id or tag the same way, once that mod is in the ID universe's snapshot of the pack
  ([6.1](#61-stages)); in the game, an id that no loaded mod registers matches nothing.
- **Whose level:** the nearest player in the mob's dimension who is not a spectator, at any distance, read from
  their `realmforge:level` (`MobLevels#levelAt`): vanilla spawns hostiles only near players, and a spawner needs one
  within 16 blocks. With no such player in the dimension (a mob summoned from the server console into an empty
  dimension), a mob gets the floor of its spot. A mob keeps the level it got: the player's later level, another player coming
  near, or a reload (which only rescales to the current curves) never changes it.
- **The scaling** (`MobScaling`) comes from three curves at the mob's level: `realmforge:mob_health` multiplies its
  maximum health, `mob_armor` adds armor points, and `mob_damage` multiplies the damage of every hit it causes. The
  first two are permanent attribute modifiers, `realmforge:mob_level/max_health` and `realmforge:mob_level/armor`
  ([8.2](#82-where-modifiers-come-from)), saved with the mob. The health modifier is `ADD_MULTIPLIED_BASE`: it
  multiplies the base plus every flat bonus, and other base multipliers add to its multiple instead of compounding
  with it (+10 % on a mob at 1.4 times makes 1.5 times, not 1.54); `ADD_MULTIPLIED_TOTAL` modifiers multiply the
  result. A flat bonus is scaled with the base: Health Boost's, or the 10 to 30 health an Apotheosis elite gets from
  the Frontier world tier on. Sophisticated Backpacks' monsters with backpacks, about 1 in 100 by default with a flat
  health bonus and at times Health Boost (RLM-485), are off in the pack (`entityBackpackAdditions.chance = 0.0`;
  Matěj, 2026-10-29, RLM-494). Whether the level's multiple should compound instead is settled with the first other
  multiplier of a mob's maximum health.
  Damage is a multiplier on `LivingIncomingDamageEvent` for every hit whose causing entity (`DamageSource#getEntity`)
  is a leveled mob, so arrows, explosions and thrown potions grow with the level too; only melee reads the attack
  damage attribute. It runs at `HIGH` priority, before the damage pipeline
  ([9.1](#91-damage-pipeline)), so the pipeline's steps see the scaled hit: a raised weapon compares that one with the
  hurt cooldown window's `lastHurt`, which vanilla set from a scaled hit too. The shipped curves add nothing at level 1, and a curve a data pack removed
  adds nothing.
- **A summon** (RLM-818, [11.3](#113-spell-entities)) has its owner's level, or the lowest of an owner without one:
  the first level source, so it comes before a dungeon run's.
- **At spawn:** in `FinalizeSpawnEvent`, `mob` rolls the level from its place (`MobLevels#levelFor`: a source's, or
  the rules of the mob's dimension and the player nearest the spawn position), writes it into `realmforge:level` and
  applies the scaling. A mob spawned with a new chunk
  (`NaturalSpawner#spawnMobsForChunkGeneration`, structure pieces such as a monument's guardians) is finalized on a
  world generation thread, in a `WorldGenRegion`; setting the synced level there would read the server's entity
  tracking (`ChunkMap#getPlayersWatching`) from that thread, so the event only marks such a mob, and its join, on
  the server thread, rolls the level and refills it.
- **Health refill on join:** the constructor filled health from the unscaled maximum, and raising the maximum does
  not refill it. NeoForge posts `FinalizeSpawnEvent` before vanilla's `Mob#finalizeSpawn`, which can still raise
  the maximum (the leader zombie bonus), so the event marks the mob (`realmforge:pending_refill`,
  [7](#7-player-state)) and `mob` sets its health to the maximum when it joins the level (`EntityJoinLevelEvent`),
  removing the mark. A mob loaded from disk or moving between dimensions carries no mark and is never refilled. The
  mark is saved because a mob spawned with a new chunk (`NaturalSpawner#spawnMobsForChunkGeneration`) waits in the
  chunk's data until the chunk is added to the world, and joins only then.
- **Rescaling keeps the share of health:** whenever `mob` changes a mob's scaling outside its spawn (a new level, a
  loaded mob, a conversion), the mob keeps its share of its maximum health (`MobLevels#applyScaling`).
- **Spawns without `finalizeSpawn`** skip the event: slime splits (`Slime#remove`), silverfish from infested
  blocks, `GameTestHelper#spawn`. Split children copy the parent's level and get its scaling in `MobSplitEvent`
  (`getParent`, `getChildren`). Any other mob that joins without a level (checked with `hasData`) is leveled in
  `EntityJoinLevelEvent` the same way: the level from its place (a source's, or the rules and the nearest player),
  and its scaling, keeping its share of health (a fresh mob's is all of it). So the default level never passes for an
  assigned one, and no mob carries a level without its scaling. A mob saved before W1 is leveled this way when it loads.
- **Conversions** (`Mob#convertTo`: a zombie drowns, a skeleton turns into a stray, a piglin or hoglin zombifies, a
  zombie villager is cured). In 26.1.2 every vanilla caller posts `LivingConversionEvent.Post` from the conversion's
  callback, which `convertTo` runs before it adds the new mob with `addFreshEntity`. NeoForge's own listener
  (`AttachmentInternals.onLivingConvert`, normal priority) copies the old mob's copy-on-death attachments onto the
  new one, `realmforge:level` included ([7](#7-player-state)); `mob` listens at `EventPriority.LOW`, after the copy:
  a new mob that gets a level keeps the level it now holds and gets that level's scaling, and is synced with
  `syncData` (which reaches nobody before the add, and matters for a caller that adds first); a new mob of a kind
  that gets none (a villager) loses the level through `removeData` and any scaling of ours. A new mob that holds no
  level, because the old one had none (a pig struck by lightning), is left to the join fallback, which levels it
  from the rules when the add follows. `Villager#thunderHit` calls `finalizeSpawn` on the witch first, and
  NeoForge's method-redirector coremod (its `finalize_spawn_targets.json` lists `Villager`) turns that call into
  `EventHooks.finalizeMobSpawn`: so `FinalizeSpawnEvent` levels and marks the witch, the villager has no level to
  copy, the conversion listener keeps the witch's level, and its join refills it. Attributes are never copied by a
  conversion (`ConversionType`), so the new mob starts with only the scaling `mob` gives it. W1's GameTests convert a
  leveled piglin (summoned outside the Nether with its time there at 300 ticks, it zombifies on its next tick) and
  check that the zombified piglin's level and scaling belong together.
- **Saved mobs follow changed curves:** when a mob loads from disk (`EntityJoinLevelEvent` with `loadedFromDisk`),
  `mob` reapplies the scaling from its stored level and the current curves, replacing its `realmforge:mob_level/`
  modifiers (removing any it no longer produces) and keeping its share of health. A release or data pack that changes
  a curve then reaches old mobs too.
- XP (`character`) and loot (`loot`) read the level from `realmforge:level`; armor reads no level, only the hit's
  size, which mob scaling raises with the level ([9.1](#91-damage-pipeline)). The level shows before the mob's
  name, in Neat's card above the mob and in Jade's tooltip (`Lv. 20 Zombie`, RLM-338; Matěj, 2026-10-20), never
  apart from them (Matěj, 2026-10-14, RLM-166), coloured by the mob's level against the viewing player's
  ([19.4](#194-optional-integrations)). The dev game also shows a mob's level, health, armor and damage multiple with
  `/qa mob` ([20](#20-tests-per-layer)), the boss bar a boss's.

### 14.2 Custom mobs

Built in W3 (RLM-33) and revised after Matěj's playtests (2026-10-23, 2026-10-24): `content/mobs/`, `mob/custom/`,
`mob/ai/` and `client/render/CustomMobRenderers`. The first two are the Hewn of Undervault (D11, [lore
outline](lore/outline.md)), its stone creatures (`#realmforge:stone_creatures`), each about 3 blocks tall: the Hewn
Sentinel (melee, of one of three gems: Sapphire, Ruby or Topaz) and the Hewn Chanter (caster, with its spell
Stoneform). The Rubble Slime joined them with RLM-350, and the Hewn Hound with
RLM-935: a melee mob on four legs, 1.3 blocks tall (the stated exception to the Hewn's height), which runs a little
faster than a player walks, comes in groups of two and pounces (`hound_pounce`, a melee ability that lunges).
The Boulder Lurker (RLM-936) is the fifth and no Hewn: living rock that lurks ("Lurking" below), the slowest of them, which spawns alone
and rolls again and again at a target up to 12 blocks away, right in front of it too (`lurker_roll`, a melee ability that
lunges and stuns its caster after). The roll is its main attack (Matěj, 2027-01-02, RLM-1054): its 4 s cooldown runs from
the end of the curl, so after the roll and the stun of 1.5 s it has a pause of about 2 s, in which it slams once at most.
`BoulderLurkerGameTests` counts five rolls or more in 30 s and holds the damage of a player who stands still to at most a
quarter more than before.

**Before designing or changing a custom mob, read the Realmforge Mobs Guideline**: Matěj's rules for every custom
mob and boss (size, textures, eyes, wandering, animations, caster behaviour, sounds, drops, bosses), collected from
his playtests. Its source of truth is its latest Jira copy, version 2.2 in RLM-491 comment 23008 (version 2.1 in RLM-33
comment 22481; a later version goes into a comment of the ticket that changed it); the [Confluence page](https://envelopment.atlassian.net/wiki/spaces/~712020b06cd5a60c92413493fad43098103a66/pages/10420261/Realmforge+Mobs+Guideline)
holds the same text. New feedback on a mob goes into both in the same run.

- **Entity types are static, data picks the behaviour** (principle 2). A mob in `content/mobs/<id>.yaml` picks an
  archetype, a Java class in `mob/custom/`: `melee` (`MeleeMob`) walks up to its target and hits it with its attack
  damage (`PacedMeleeAttackGoal`, vanilla's melee goal at the YAML's `melee.attack_interval_seconds`, which unlike
  vanilla's goes on while the mob stands at its target, so the interval holds to the tick, RLM-921); `caster`
  (`CasterMob`) casts its spells at its target and steps between its casts; `boss` is the body of a boss
  (`boss/BossMob`, [14.3](#143-bosses)), which names either `melee` or `ranged`. The `boss` feature
  sits above `mob`, so it provides that class through `mob/custom/Archetypes` when the mod is constructed, and `GeneratedMobs` creates such a mob through it, as
  `world/BlockKinds` does for block kinds ([4.4](#44-dependencies-between-features)); `slime` (`SlimeMob`) is vanilla's
  slime in our look ("Slimes" below). The rest is the mob's data: its
  name, hitbox, attributes at level 1 (health, attack damage, armor, speed, follow range, knockback resistance), how it
  idles and hits, its sounds, its death particles, its entity type tags (ours, or vanilla's since RLM-827:
  `minecraft:illager` makes every illager its ally, `Entity#isAlliedTo`; the pipeline checks a vanilla tag against the
  snapshot), a caster's spells and kiting, its loot, its
  variants and its look. A new archetype is Java; a new mob of an existing one is YAML.
- **Generated** (`generate/mobs.py`): `GeneratedMobs`, which belongs to `mob`, registers each entity type with its
  `CustomMobSpec` (idle, lurk, sounds, death particles, melee, ranged, spells, kiting, variants) and gives it its attributes
  (`EntityAttributeCreationEvent`). Its loot table is vanilla's default, `realmforge:entities/<id>`, with one pool per
  drop, so each drop rolls on its own, and Looting raises a drop as vanilla's are raised (`looting_count`: vanilla's
  `enchanted_count_increase`; `looting_chance_percent`: `random_chance_with_enchanted_bonus`); its tags are
  `data/realmforge/tags/entity_type/<tag>.json`; its name is `entity.realmforge.<id>`; `GeneratedMobExpectations`
  holds what the GameTests compare.
- **Variants:** a mob with `variants` rolls one by weight when it is created on the server, saves it
  (`realmforge:variant`) and syncs it, so clients draw its texture (`textures/entity/<id>_<variant>.png`); it drops
  its variant's loot table, `realmforge:entities/<id>/<variant>`, the mob's own drops and the variant's (a `DeathLootTable` a command set still wins).
- **Hostile:** every custom mob is a `Monster`, so it gets a level and its scaling like every hostile mob
  ([14.1](#141-mob-levels)), and a caster's spells grow with the level's damage multiple.
- **AI** (research BM-6, BM-22): a custom mob targets a player that hurts it or that it sees. Without a target,
  `idle: stroll`, every mob's default (Matěj's playtest, 2026-10-24), wanders as vanilla's mobs do, with the
  Zombified Piglin's goals and numbers: vanilla's `WaterAvoidingRandomStrollGoal` at priority 7 (it sets off on
  average every 6 seconds, to a spot up to 10 blocks away), `LookAtPlayerGoal` (8 blocks) and `RandomLookAroundGoal`
  at 8, at the Zombified Piglin's speed whatever the mob's own (`mob/ai/Wandering`: 0.23, a speed modifier below 1
  for a faster mob), so a mob fights faster than it wanders. `idle: guard`, which no mob of the content uses, stands
  at its post instead, the spot where it first stood on the ground (saved with the mob as `realmforge:post`), and
  walks back to it once it has no target (`ReturnToPostGoal`; a mob wider than a block counts as at its post a little
  farther away, as vanilla's paths put its corner on a path's block). `idle: lurk` lies still like a rock until a
  player comes near ("Lurking" below). A melee
  hit with `melee.knock_up_blocks` throws its target that high (`mob/ai/KnockUp`, from vanilla's gravity and drag),
  less the target's knockback resistance, on top of vanilla's push back. A caster (`CasterFightGoal`), as a Skeleton
  with spells:
  - **casting,** it stands still and faces its target (body, head and eyes); the spell ends the cast itself when the
    target leaves its sight or its range in the kept share of the cast ([11.2](#112-casting-server-authoritative));
  - **in reach and in sight** (the shortest reach of its spells), it stands and tries its spells in order every 5 ticks
    through `SpellCaster`, which refuses one on cooldown, out of range or out of sight, so the cooldowns pace it (mobs
    pay no cost);
  - **out of reach or out of sight,** it closes in (the pure `CasterTactics`) until its target is within 80 % of its
    reach and in sight;
  - **after a completed cast,** with `caster.kiting`, it takes one quick step (`mob/ai/KiteStep`): the pure
    `mob/ai/Kiting` offers places a step away, best first (straight away or turned 45 degrees while the step ends
    inside the range less half a block, then round the target on its circle, then a little toward it), and the step
    walks to the first one that a short path reaches and that keeps the target in sight, at the YAML's speed. Any
    mob's goal can kite with the same two classes and its own `KiteRules`.
  Validation lets a caster name only spells that target an enemy (`enemy`, `current_target`, `random_player`,
  `farthest_player`) and reach farther than one step of its kiting, or that help its kin: an area round itself with
  `kin` ([11.3](#113-effects-and-projectiles), RLM-754). Such a spell counts for no reach, and `CasterFightGoal` casts it
  only while a creature of that tag stands inside and in sight without the effect it gives (`SpellArea#hasKinToHelp`):
  the Hewn Chanter's Stone Ward, which it lists before Stoneform.
- **Abilities of a melee mob** (RLM-931): `melee.abilities` names at most 3 spells a melee mob casts between its hits,
  most important first, each with a range window (`min_range`, `max_range`) and a `cooldown_seconds` of its own beside
  the spell's (`CustomMobSpec.Ability`). Every 5 ticks, with a living target it sees and while it casts nothing,
  `MeleeMob` casts the first one that is off its cooldowns and in whose window its target stands, measured across the
  ground. While a cast runs the mob stands, in water too, and faces what the cast aims at, a ground spell's spot or its
  target (`CastHoldGoal`), and hits nothing; its next hit comes one attack interval after the cast's end at the earliest,
  finished or interrupted. A stun ends the cast and stops the AI, so a stunned mob casts nothing. Validation takes only
  `npc_only` spells at its target (`current_target`), at the spot its target stands on (`ground_point`) or on itself
  (`self`), no passive or aura, and a window that is not empty and ends where the spell reaches at the latest: its
  range, or the radius of an area round the mob; a spell on itself without such an area reaches nobody, so its ability
  names `max_range`. What a melee mob and a boss share lives once in `mob/custom`: `MobAbilities` (the aim, when a spell
  is worth casting, the cast) and `CastHoldGoal`, which `boss/BossHoldGoal` extends; a boss keeps its own ability
  list (its phase's) and its own pace of hits, and its hold goal also asks for the jump, which `FloatGoal` has in
  water, so a boss does not stand there. `MeleeAbilityGameTests` cover it with the test brawler and the test hurler;
  the Hewn Hound (RLM-935, `HewnHoundGameTests`) and the Boulder Lurker (RLM-936, `BoulderLurkerGameTests`) are the
  mobs of the game with one.
- **Lurking** (RLM-934): `idle: lurk` with `lurk` (`wake_range_blocks`, `wake_seconds`, `sleep_after_seconds`,
  `wake_sound`; `CustomMobSpec.Lurk`, `mob/custom/Lurking`) is the third idle. The Mobs Guideline (section 5) has
  every custom mob wander by default; another idle "exists only for a mob whose design asks for" it. A lurker spawns
  asleep, however it spawns, and sleeps curled up (`misc.curled`), so validation takes `lurk` only on a melee mob with
  the quadruped rig.
  - **Asleep** (`CustomMob#isAsleep`, synced, saved as `realmforge:asleep`) its whole AI step waits
    (`CustomMob#isImmobile`): it neither moves, turns, looks nor picks a target, and it makes no ambient sound. It takes
    damage as always, but nobody and no water pushes it, and a transient modifier gives it 100 % knockback resistance.
    Vanilla ages a mob towards despawning in the AI step, so `Lurking` does it instead: sleeping mobs far from every
    player would otherwise fill the monster cap.
  - **It wakes** when a player in survival or adventure mode is within `wake_range_blocks` in every direction, seen or
    not, or when a hit hurts it: its `wake_sound` plays and its `death_particles`' chips fly at its feet, and for
    `wake_seconds` it uncurls (GeckoLib's transition from `misc.curled`), planted as before, without moving or attacking.
  - **It sleeps again** where it stands once it has had no target for `sleep_after_seconds`. While a player who would
    wake it is near, it stays awake, or one behind a wall, whom it cannot target, would wake it over and over.

  Awake without a target it waits where it stands. The Boulder Lurker lurks (RLM-936, `BoulderLurkerGameTests`), and the
  test boulder (`LurkGameTests`).
- **Marked casts** (RLM-932; a boss's alone before): while any custom mob casts a spell whose first effect is an area, a
  ring of dark grey dust marks that area's edge where it will land, every 4 ticks (`CustomMob#landing`): round itself,
  round its target where the target stands now, or round the ground point the cast was aimed at when it began. While it
  casts one whose first effect is a lunge, the same dust marks the lunge's line on the ground every 5 ticks, one particle
  each half block from the mob to its end, with a ring round the end when the lunge has a `landing`
  (`CustomMob#lungePath`). The particles are forced, so they show whatever the Particles option says
  ([ADR 0073](decisions/0073-spell-visuals-are-reusable-parts-in-data.md)).
- **Lunging** (RLM-932, [11](#11-spells-and-status-effects)): while a custom mob lunges its whole AI step waits
  (`CustomMob#isImmobile`), so it neither hits, casts nor turns, and a melee mob with abilities hits again one attack
  interval after the lunge at the earliest. `CustomMob#isLunging` says so on the server and, synced, on clients.
- **Enraging** (RLM-754): `enrage` (`effect`, `level`, `below_health_percent`; `CustomMobSpec.Enrage`) gives a mob an effect
  without end once in its life, when its health falls below that share (the Hewn Sentinel's Enraged II below 30 %; saved
  as `realmforge:enraged`). A boss has phases instead.
- **Slimes** (RLM-350, the Rubble Slime): archetype `slime` is `SlimeMob`, a subclass of vanilla's `Slime` and so no
  `CustomMob`: jumping, hurting by touch, splitting, levels that a split keeps, and XP and coins by size are vanilla's and
  ours for every slime. `GeneratedMobs.SLIMES` lists them apart from `ALL`, each with a `SlimeMobSpec` (sounds,
  particles); what goes over every mob of ours reads both lists. The YAML's `size` is the smallest's, as vanilla
  registers it, and its `attributes` are the largest's (size 4): `SlimeMob#setSize` gives a smaller one vanilla's
  proportions of them. Its loot table's pools roll for size 1 only. It lands in its `death_particles`' chips, and when
  it dies it is gone the next tick, in smaller ones. It has pieces instead of limbs: every bone of its model beside the
  body is one, which the generated `misc.idle`, `move.jump` (they part, and stay apart in the air) and `move.land` (they
  clap together) move by where it sits. `SlimeMobRenderer` scales the model, drawn for size 2, to the slime's size.
- **Sounds:** a mob's YAML names its sound events, our own from `content/sounds/` (`realmforge:entity.<mob>.<name>`,
  vanilla's sounds remapped, [ADR 0007](decisions/0007-asset-pipeline.md)) or vanilla's; steps play at full volume, as
  the event carries its own, and `step: silent` walks without a sound. A melee mob's `attack` plays as it swings
  for a hit (`MeleeMob#swing`, RLM-621). Since RLM-445 and RLM-621 our spells, mobs and boss play our own files
  (`file:` in `content/sounds/`, [ADR 0079](decisions/0079-our-sounds-come-from-elevenlabs-through-its-api-and-ship-as-committed-mono-ogg.md)). Vanilla plays hurt and death sounds only for a
  hit that counts in full past the hurt cooldown, as for every mob.
- **Breaking apart:** a mob with `death_particles` bursts into that block's break particles from its whole hitbox
  when it dies, as a mined block does, and its body is gone the next tick instead of falling over (`tickDeath`).
- **Light does not matter to them:** vanilla's monsters prefer dark spots (`Monster#getWalkTargetValue`), which also
  keeps a spawner from spawning them in a lit room; a custom mob values every spot the same, so it stands in torchlit
  dungeons, where its spawner works too.
- **Natural spawning** (RLM-618): `MobFeature` registers every custom mob's spawn placement
  (`RegisterSpawnPlacementsEvent`): on the ground, by itself only in the dark and never on Peaceful, as vanilla's
  Zombie. Without one, a mob a biome lists would spawn in mid-air. Which biome spawns which mob, how often and in what
  groups is the biome's `spawners` in `content/worldgen/biome/`; Undervault's list the Hewn Sentinel, the Hewn
  Chanter, the Hewn Hound, the Rubble Slime and the Boulder Lurker, no other biome a mob of ours
  ([15.1](#151-dimensions)). GameTests run vanilla's natural spawner in the realm.
- **No trash loot** (principle 10): validation refuses the items of `TRASH_LOOT` (`schema/mob.py`: sticks, nuggets,
  rotten flesh, dirt, cobblestone and the like) in a mob's loot and its variants'.
- **Models and animations: GeckoLib** 5.5.2 ([ADR 0004](decisions/0004-build-rpg-systems-in-house.md), package
  `com.geckolib`), a required dependency on both sides, since the entity classes are its animatables (`GeoEntity`).
  `CustomMobRenderers` registers GeckoLib's `GeoEntityRenderer` for each mob, which reads
  `assets/realmforge/geckolib/models/entity/<id>.geo.json`, `geckolib/animations/entity/<id>.animation.json` and
  `textures/entity/<id>.png` (a variant's texture through its own model and render state). The animations carry
  GeckoLib's default names: `misc.idle` and `move.walk` (one of them always plays, but for a lurker asleep, and both turn the head with the mob's
  look through GeckoLib's molang queries), `attack.swing` for a melee hit, and while a cast-time or channelled spell
  runs the animation its `cast.animation` names (every custom mob's synced value, `CustomMob#castAnimation`):
  `attack.cast` (`raise`, the default; the arms raised forward and up, the hands in front of the forehead) or
  `attack.slam` (`slam`; both fists beating up and down at a medium pace, a slam every 0.75 s, so a channel of that
  interval hits as the fists come down: Astone's Quake, Matěj's playtest of 2026-10-29).
  `attack.swing` lasts half the mob's attack interval (0.6 s for the Sentinel, which hits every 1.25 s), a stone golem's heavy swing:
  `MeleeMob#swing` triggers it on the server (`triggerAnim`, synced to clients) and it plays to its end, since
  GeckoLib's own attack controller stops with vanilla's 6-tick arm swing. While a custom mob (a caster, or a boss such
  as Astone with her boulder) casts a spell that forms its projectile, the projectile's model grows in its hands, drawn
  by the forming renderer of every caster (`client/render/SpellForming`, RLM-640), at the point its spec places at the
  end of its arms in the cast pose (`CustomMobSpec.Hands`; Matěj's playtest of Astone, 2026-10-29)
  ([11.6](#116-client-side)). `rf gen` works that point out from the shoulder's pivot and from where the hands hang: the
  YAML's `model.art.hand_height`, or half an arm's thickness back from the end of a placeholder's arm.
  GeckoLib gives a visible mob's model no outline colour, so both renderers of ours submit the model once more into
  vanilla's outline target while the mob glows (`client/render/GlowOutline`, RLM-1008).
- **A mob on four legs** (RLM-933) has `model.rig: quadruped` and seven animations of its own
  (`generate/quadrupeds.py`): `misc.idle`, `move.walk` (diagonal pairs of legs), `attack.swing` (its head snaps down: a
  bite or a butt), `attack.crouch` and `attack.curl` for its casts, taken once and held until the cast ends
  (`SpellCast.Animation#held`), `move.lunge` while `CustomMob#isLunging` (a `hound` stretched out, a `boulder` rolling,
  one turn every 0.4 s) and `misc.curled`, the curl held, for a mob that lurks (RLM-934). `rf gen` works the poses
  out from the model, so its feet stay on the ground and its curled legs and head lie in its body.
  `CustomMobSpec.Rig#shown` picks what a rig plays for a spell: a spell that names no animation is `raise`, for which a
  quadruped crouches, and validation refuses one that names another rig's. It has no hands: what its spell forms grows
  at the middle of its head's front face. The Hewn Hound (RLM-935), the Boulder Lurker (RLM-936), the
  test hound and the test boulder are on this rig (`QuadrupedGameTests`).
- **A mob's look** is its own model and textures from `art/models/entity/` (`model.art`, `art/mob_models.py`,
  [ADR 0083](decisions/0083-a-mobs-texture-keeps-its-own-colours.md), [art/README](../art/README.md)), which `rf gen`
  writes as they are and checks for the bones the animations turn: its `model.rig`'s six (a slime's: its body and its
  pieces). The animations are generated for every mob. The
  Hewn Sentinel, the Hewn Chanter and Astone have theirs since RLM-743 (Matěj's picks of 2026-12-28): the Sentinel
  mossy bricks in two halves that its gem holds together, with cut gems for eyes; the Chanter pale stones joined by
  amethyst; Astone below. A mob without `art` has a placeholder from the YAML's `model`: a build that fills the hitbox
  (`humanoid`; `slim`, an enderman's long legs and arms and a tall head; `golem`, a broad body with shells on its front
  and back, long arms as thick as a player's and a big head, moss hanging off the shells; a quadruped's `hound`, lean, longer than its hitbox, its muzzle before its
  chest, and `boulder`, three stacked boxes on short thick legs, its small head low), arms of the build's
  thickness or the YAML's `arm_thickness`, a surface (`speckled`,
  `smooth`, or `mossy_bricks`: vanilla's brick layout of 8 by 4 pixels with grey mortar, every brick its own shade and
  lit on its top and left edges, moss in clumps of at least 5 pixels, and on each shell's outer face a long crack after
  Matěj's drawing, a dark grey rim round the variant's gem) and eyes (`dot`, `tall`, or `gem`: each 2x3, a white column
  outside and the variant's colour inside, two lighter pixels above a darker one).
  With `model.like` (RLM-822) a mob has another custom mob's look, for a boss's mirror images
  ([11.3](#113-spell-entities)): `rf gen` writes no model, animation or texture for it, and the renderer looks the other
  mob up in `GeneratedMobs.LOOKS`. That mob must have a look of its own, the same `size` and the same variants.
- **Neat's card** is filled only by `LivingEntityRenderer`'s extraction, which GeckoLib's renderer does not run, so
  `client/compat/neat/NeatCard` runs it for our mobs ([19.4](#194-optional-integrations)).
- Minimap icons for Xaero's maps are generated files, no code ([ADR 0002](decisions/0002-hybrid-core-mod-and-modpack.md));
  not yet.

### 14.3 Bosses

Built in W5a (RLM-490, part 1 of W5, RLM-35): the framework every boss runs on, tested with the test boss
`realmforge:test_titan`. The first real boss is W5b (RLM-491): Astone, the Unbroken, Undervault's guardian
(`content/bosses/astone.yaml`, [below](#astone-the-unbroken)). The second is Overworld's, Illusioner, the Ominous Chief
(RLM-827, [below](#illusioner-the-ominous-chief)).

```yaml
# content/bosses/test_titan.yaml (the format, schema/boss.py)
id: test_titan
entity: realmforge:test_titan          # its body: a mob of archetype boss in content/mobs/
level: 5                               # fixed; a dungeon run's level wins over it
arena: {radius: 12}                    # round its home, the spot where it first stood on the ground
bar_color: purple
phase_change_seconds: 1                # 3 by default (research BM-2); phase_change_sound names its sound, if any
phases:
  - id: awakening
    name: {en_us: Awakening}           # the boss bar: "Test Titan — Awakening"
    abilities:
      - {spell: realmforge:test_npc_target_bolt, cooldown_seconds: 2}
  - id: fury
    name: {en_us: Fury}
    enter_when: {type: realmforge:health_below, health_percent: 50}
    on_enter: [realmforge:test_titan_harden]
    abilities: [{spell: realmforge:test_npc_target_bolt, cooldown_seconds: 1}]
  - id: frenzy
    name: {en_us: Frenzy}
    enter_when: {type: realmforge:time_in_phase, after_seconds: 4}
    abilities: [{spell: realmforge:test_npc_target_bolt}]
```

- **Body and fight:** a boss's body is a custom mob of archetype `boss` (`content/mobs/`, [14.2](#142-custom-mobs)):
  its name, hitbox, attributes at level 1, melee or ranged, sounds, death particles, loot and placeholder model, in
  `c:bosses` by itself and seen from a vanilla boss's tracking range (10 chunks). Its fight is its entry in the server-only
  datapack registry `realmforge:boss` (`boss/Boss`, [5.2](#52-our-datapack-registries)), which names the body's entity
  type; `boss/Bosses#of` finds the entry of an entity type through an index built once per registry. The pipeline
  allows one boss per body and a boss for every body, and checks the phases' spells (any targeting but `ally`).
- **Phase machine:** pure Java (`boss/BossPhaseMachine`: the health share and the ticks in the phase go in, the phase
  it moves into comes out). The phases come in order: only the next phase's trigger counts, so a hit past two health
  thresholds enters the phase between them first. Triggers are entries of `realmforge:phase_trigger_type`
  (`boss/PhaseTriggerTypes`): `health_below` (a share of the maximum) and `time_in_phase` (the ticks in the phase
  before: an enrage timer); `adds_defeated` comes with a spell that summons adds. The pipeline refuses a trigger on the
  first phase, a later phase without one and health thresholds that do not decrease; JUnit (`BossPhaseMachineTest`)
  walks every generated boss through all its phases in order.
- **Boss entity** (`boss/BossMob`, a `MeleeMob`): every tick on the server, it follows its fight. Its phases move on and
  its time in a phase counts only once a fight has begun (it has had a target since its last reset), so a boss nobody
  has pulled stays in its first phase and an enrage timer starts with the fight. A new phase cancels the cast in
  progress, plays the boss's `phase_change_sound`, if it has one (RLM-827: an `on_enter` spell is cast without its
  sound), casts the phase's `on_enter` spells at once through `SpellCaster#castProc` (no cooldowns, no procs from
  their hits), and for `phase_change_seconds` the boss stands, casts nothing and takes no hurt; particles round it show
  it, and a refused hit sounds like a blocked shield (BM-18: no immunity without a tell). While it has a target, it
  tries its phase's abilities every 5 ticks through `SpellCaster`, the first that is off its own `cooldown_seconds`
  and that the engine lets it cast, so every attack is a readable cast; it aims at its target, unless the spell picks
  its own (`random_player`, `farthest_player`) or acts on itself (`self`). An area round itself (a spell on itself
  whose first effect is an area: a quake) it casts only while its target stands inside it, measured as the area
  measures (`SpellArea#reaches`: within its radius across the ground and within its height, half a block below its
  middle to 3 above, RLM-506), so a target on a ledge or in a pit never makes it channel for nothing. One that
  `affects: allies` (RLM-827: a Rallying Call) it casts only while an ally that is neither itself nor one of its summons
  stands inside (`SpellArea#hasAllyInside`), wherever its target is.
  Between casts it fights in melee or keeps its distance (below); while a cast runs it stands and faces its target (`BossHoldGoal`, [14.2](#142-custom-mobs)). Ground movement only: no flying bosses.
- **Melee or ranged** (RLM-821): a boss's body names exactly one of the two. With `melee` it walks up to its target and
  hits it, as Astone and the test titan do. With `ranged: {reach_blocks: 10}` (4 to 32, no farther than its abilities
  reach) it never hits in melee and so has no `sounds.attack`: `BossRangedGoal` takes the melee goal's place. It stands
  and faces its target while it sees it within `reach_blocks`, and walks towards one out of sight or farther away until
  that is within 80 % of its reach, as a caster closes in (`CasterTactics`); it takes no kiting steps. Its way ends at
  its arena's edge: a path is cut before its first spot outside. What moves it away from its enemies is a spell,
  `realmforge:blink` ([11.3](#113-spell-entities)).
- **Telegraphs** (research BM-2: heavy area attacks are telegraphed): every ability with a cast time is told by the
  cast (its sound, its animation, a projectile forming in its hands). A ring of dark grey dust marks where the area it
  casts will land, and a line where its lunge will go, as for every custom mob ([14.2](#142-custom-mobs), marked casts;
  `Spells#currentCastTarget`; a ground point never follows its target, [11.2](#112-casting-server-authoritative)), so a
  player who steps out of the ring dodges it. The spell engine's own
  spell visuals are C6 (RLM-29).
- **Immunities** (RLM-539): a boss's `immune_to` lists the status effects it never takes (`MobEffectEvent.Applicable`
  refuses them, `boss/BossFeature`), boss by boss, as ordinary mobs have no stun or root immunity (Matěj, 2026-10-24).
  An entry may name a status effect tag after `#` (RLM-601: `#realmforge:bleeds`, every bleed; `Boss#isImmuneTo`).
  The test titan is immune to Frozen and the bleeds; Astone to nothing.
- **Crowd control** (RLM-615; Matěj, 2026-11-04: a boss is never stun-locked or kept frozen, but Frost Nova and Ice
  Lance still count): on every boss, an effect with `on_bosses` ([11.4](#114-status-effects): Stunned and Frozen) lasts
  half as long, and when it ends, however it ends (it runs out, damage breaks a freeze), the boss gets that effect's
  immunity for 10 s, Stun Immunity or Frozen Immunity, which refuses a new one; each blocks only its own effect, so a
  stun never blocks a freeze. `boss/BossControl` does it: `BossMob#addEffect` shortens what lands and refuses one the
  boss still holds (vanilla's `MobEffectInstance#update` would only lengthen it, and one in the tick that broke it
  would land before its immunity: either would keep the boss stunned or frozen without an immunity), and every server
  tick after its effects ticked the boss compares the effects with `on_bosses` it holds with the last tick's and gives
  the immunity of each that ended. Its reset clears its effects and forgets them, so a reset leaves no immunity. A per-boss
  `immune_to` still refuses an effect for good. Players never see a mob's effects, so the **boss bar** shows each
  immunity after the phase with its time left, as vanilla formats an effect's: "Astone, the Unbroken — The Weighing ·
  Stun Immunity (00:10)" (`gui.realmforge.boss_bar_immunity`). `BossControlGameTests` cover a 4 s stun and freeze on
  Astone (2 s, then 10 s of immunity on the bar, a new one refused, the next one landing after it), each immunity
  blocking only its own effect, a broken freeze's immunity, a stun applied again while she is stunned and a freeze
  applied again in the tick it broke (both refused, the immunity following), a reset leaving none, and an ordinary mob
  keeping the full 4 s.
- **Arena:** its home is where its AI first finds it on the ground (a guard's post, [14.2](#142-custom-mobs)). It
  attacks only what stands within the arena's radius of home (`BossMob#canAttack`, which vanilla's target goals and
  `Mob#getTarget` ask, so a target that leaves the arena is let go and forgotten), and takes no hurt from an attacker
  outside it. Pulled out of its arena, it resets (`BossMob#reset`): back home, at full health, in its first
  phase, its effects, cast, cooldowns, target and attackers gone. A fight that is over resets it the same way, as in WoW: it had a
  target since its last reset, has none now, and is out of combat ([9.4](#94-in-combat)), so a player who died or left
  finds it whole again.
- **Its attackers** (RLM-713): it remembers the players who damaged it since its last reset (`BossMob#attackers`), by
  UUID and saved with it: whoever took health or absorption from it, themselves or through their summon or pet. Its
  death fires `realmforge:boss_defeated` for them ([16](#16-progression-and-quests)).
- **Its summons** (RLM-818, [11.3](#113-spell-entities)): what a boss summons appears only inside its arena, has its
  level and fights its target, and is gone when the boss resets or dies (`Summons#removeAll`).
- **Level:** the definition's fixed `level`, through `MobLevels.FixedLevel` ([14.1](#141-mob-levels)): the sources
  (a dungeon run's level) come first, the fixed level before the dimension's rule.
- **No flight in the arena** (RLM-559; Matěj, 2026-10-16 and 2026-10-29, RLM-232): creative flight, Apotheosis's
  Unbound or any other source of `neoforge:creative_flight`, is off in a living boss's arena (`boss/ArenaFlight`),
  and in Skyhearth too once it exists (Matěj, 2026-11-04, RLM-624).
  Every 5 ticks a boss with a home holds every player within its arena: a transient modifier zeroes the attribute, so
  `IPlayerExtension#mayFly` turns false and `ServerPlayer#tick` lands a flying player; creative mode keeps its own
  flight. A player who could fly on entering sees a title and a chat line (`message.realmforge.arena_no_flight*`)
  and gets Slow Falling for 5 s, so losing flight mid-air never kills. Flight returns on leaving the arena (another
  dimension, a death and a logout included: a respawned or relogged player has neither the transient modifier nor an
  entry) and when the boss dies, is removed (`onRemoval`, which its chunk unloading also goes through) or resets; a
  player still inside after a reset is held again at the next check. A boss lets go only while it ticks, and it stops
  ticking once nobody is near, so the player's own tick (`PlayerTickEvent.Post`, every 5 ticks) also lets go of every
  boss that is no longer a living boss in the player's level with the player in its arena: a teleport far away or to
  another dimension gives flight back there. The bosses holding a player are counted (weak identity keys per player object), so overlapping arenas give
  flight back only once the player left them all. Skyhearth, which turns flight off too, takes the same modifier once
  it exists. `ArenaFlightGameTests` cover entering flying (landed, Slow Falling, the warning), leaving, coming back,
  the boss's death, its reset and its removal, a player who leaves for Undervault (through the player tick listener
  and its gate, RLM-575), and a player without flight (held, no warning).
- **Persistence:** a boss never despawns, however far the players are (`requiresCustomPersistence`), as vanilla's
  bosses do not; the QA mod's test boss neither (RLM-482). It never goes through a portal either (`canUsePortal`, as
  the Wither), since its arena and home belong to the dimension it stands in.
- **Boss bar** (exists, RLM-173; Matěj, 2026-10-14): vanilla's big bar at the top of the screen, a `ServerBossEvent` the
  boss owns, the Wither's pattern, through the shared helper `boss/BossBar`. The boss builds it with its colour and
  hands it its tracking calls (`BossBar#startSeenBy` from `Entity#startSeenByPlayer`, `#stopSeenBy` from
  `#stopSeenByPlayer`), so a player sees the bar exactly while their client tracks the boss: within its entity type's
  client tracking range and the server's view distance, in its dimension, logged in. `BossBar#update`, every server
  tick, keeps the progress at the boss's share of health and the title at its name, or at the title the boss set
  (`BossBar#setTitle`: a `BossMob`'s name and phase, `gui.realmforge.boss_bar_title`, "Test Titan — Fury"); from the
  boss's death on, nobody sees it. A `BossMob`'s bar takes its definition's colour (`BossBar#setColor`).
  `ServerBossEvent` sends only changes, and the client draws the bar itself, so it needs no payload and no drawing of
  ours, and other mods treat it as the Wither's. Every boss's entity type goes into NeoForge's `c:bosses` tag (a
  `BossMob`'s body by its archetype; the QA mod's test boss by hand, [20](#20-tests-per-layer)), which Neat reads (its
  purple boss card stays above bosses, with their level: Matěj, 2026-10-21) and our levels read (bosses at a run's
  level, [14.1](#141-mob-levels)). Our own styled bar in the guide's look is RLM-174.
- **Level and lore** come from the same data as the quest texts.
- **QA:** `/qa boss` shows the nearest boss's phase, `/qa boss phase <phase>` puts it into a phase as the fight does,
  and `/qa boss reset` resets it ([20](#20-tests-per-layer)).
- **GameTests:** `BossGameTests` spawn the test titan and cover every phase change (the bar's title, the `on_enter`
  effect, the refused hit during the change), its ability cast at a target with its own cooldown, the reset outside the
  arena and after a fight, the refused hit from outside the arena, its fixed level, and that a boss summoned as
  `/summon` does it never despawns; `RangedBossGameTests` cover the ranged test boss, the test oracle;
  `AstoneGameTests` and `IllusionerGameTests` cover Astone and the Illusioner (below); `ContentBossGameTests` compare the registry with the generated expectations.

#### Astone, the Unbroken

W5b (RLM-491; [chapter 2, Part 10](lore/chapters/02-the-weight-of-stone.md), quest 14): Undervault's guardian, a
colossus of living stone (she/her) that the Gatewrights set at the stone arena's altar to weigh whoever comes for the
next signets; a trial, not a villain. Her body is `content/mobs/astone.yaml` (2 by 5 blocks, in
`#realmforge:stone_creatures`, breaking apart into Vaultstone), her look Matěj's pick of 2026-12-28 (RLM-743, a carved
statue of a woman under a stone ring like a gate, her three drops set into her as an orange, a gold and a light blue
stone), her fight
`content/bosses/astone.yaml`, her sounds `content/sounds/astone*.yaml`, and her kill XP rank is a realm guardian's 20
(RLM-192). Level 18, Undervault's highest, unless a run of the stone arena (RLM-36) gives her its level; an arena
of radius 20, a white bar, the default 3 s phase change. Matěj's playtest of 2026-10-29 shaped her look (thicker arms,
the boulder formed in her hands, a Quake that slams, grey rings) and passed her with placeholders: her own particles
and spell visuals and the stones breaking off her in the fight wait for RLM-502, and her balance against level-18 characters
with the finished stats, spells and gear for RLM-503, so her numbers stay proposals. Until then she is buffed for the M1 class checks (RLM-580; Matěj, 2026-11-03, after both
level-18 classes found her far too weak): 1,500 health at level 18 (it was 800), three times her damage (attack damage
21, her spells' amounts tripled), and her fists ignore 15 % of a player's armor and drain 15 % more of a magic shield
(`armor_shred_percent` and `magic_shield_damage_percent` in her mob data), her spells 30 % (15 % of their own on
hers). Her hits wear armor half as much (`armor_wear_reduction_percent`: 50, the mob-only stat
`realmforge:armor_wear_reduction`, `combat/ArmorWear` on NeoForge's `ArmorHurtEvent`; his playtest: she should ignore
armor, not destroy it). Magic spells deal her 10 % less (`spell_resistance_percent`: 10, `realmforge:spell_resistance`;
Matěj, 2026-11-04, RLM-616: a Mage in full netherite needed about 31 Frostbolts of about 48 damage, about 33 with it).

| Phase | Enters | `on_enter` | Abilities |
| --- | --- | --- | --- |
| The Weighing | at the start | - | Hurled Boulder: a 2 s cast that forms a boulder in her hands, then a dodgeable projectile (physical, a throw back) |
| Quaking Stone | below 60 % health | Shockwave: throws back every enemy within 8 blocks, no damage | Quake (a 3 s channel in which she slams her fists, every 0.75 s an area of 5 round her: damage and 2 s of the Weight of Stone, RLM-754, for whoever stays inside), Rockfall (a 2 s cast, an area of 3 where her target stood when she began), Hurled Boulder |
| Breaking Point | below 25 % health | Cracked Stone: her own effect `realmforge:cracked_stone` for 60 s, +30 % attack damage, +25 % speed, -50 % armor | Cracked Stone again before it wears off, Quake, Rockfall, Hurled Boulder |

She drops the Stone Heart, the Sun Signet Shard and the Ice Signet Shard at 100 % on every kill (Matěj, 2026-10-25
and 2026-10-27, RLM-432), fire-resistant materials whose recipes (the twins' signets, the Skyhearth Medallion) come
with their realms. The Gatewright Altar and the Weighing Stone that calls her there
exist since RLM-741 ([15.5](#155-instances)); the arena dungeon that ends in her lair is RLM-36's, and until then
`/summon realmforge:astone`. `AstoneGameTests` cover each phase change (the bar's title, the shockwave's push, the
cracks), each ability cast through the spell engine at a husk (the boulder formed in her hands, Quake only with its
target inside and hitting slam after slam, Rockfall where its target stood, dodged by a husk that left the ring,
Cracked Stone again as an ability), her buff's health, damage, armor shred, magic shield drain (a shield loses
1.15 times her fist's hit and 1.3 times her boulder's) and armor wear (`BossControlGameTests` her Spell Resistance: a
Frostbolt deals her 90 % of what it would without it), her three drops on three kills, and the playtest's commands
(`/summon`, `/qa boss phase`, `/qa boss reset`, `/kill`); `BossPhaseMachineTest` walks her definition through all three
phases.

#### Illusioner, the Ominous Chief

RLM-827 ([chapter 1, Part 6](lore/chapters/01-the-ominous-tale.md)): Overworld's final boss, the chief of the illagers
(he/him), a ranged boss who fights by deceiving, with no Blindness and no Darkness (the vision). He is our own mob, not
vanilla's Illusioner: body `content/mobs/illusioner.yaml` (0.6 by 1.95 blocks, `reach_blocks: 12`, in
`#minecraft:illager`, a placeholder look until RLM-951), fight `content/bosses/illusioner.yaml`, sounds
`content/sounds/illusioner.yaml` (vanilla's until RLM-834), kill XP rank 20. Level 8, 400 health, an arena of radius 12,
which holds the whole top room of his tower (9 x 9 x 6) although his spot is 3 blocks off its middle, a purple bar and a
1.5 s phase change. His numbers are those of Matěj's playtest (2027-01-01).

| Phase | Enters | `on_enter` | Abilities, most important first (own cooldown) |
| --- | --- | --- | --- |
| The Ominous Chief | at the start | - | Rallying Call, Vanish (10 s), Ominous Bolt (4.5 s) |
| Mirror Images | below 70 % health | Mirror Images, Vanish | Mirror Images (16 s), Rallying Call, Vanish (8 s), Ominous Bolt (4.5 s) |
| The Last Trick | below 30 % health | Mirror Images, Vanish | Hush, Mirror Images, Vanish, Ominous Bolt (each on its spell's cooldown alone) |

- **Ominous Bolt:** a 1.5 s cast, then a projectile of about 14 damage, slow enough to step aside from at 8 blocks. It
  drains 50 % more of a magic shield than it deals ([9.1](#91-damage-pipeline)) and passes his allies.
- **Vanish:** `realmforge:blink` with his images, 5 blocks or more from his target and inside his arena.
- **Rallying Call:** Rallied for 12 s on every illager within 10 blocks, and on him and his images, so the shout does not
  tell them apart. Only while another illager stands there.
- **Mirror Images:** two decoys ([11.3](#113-spell-entities), RLM-822) for 30 s, at most four:
  `content/mobs/illusioner_image.yaml`, a caster with his name, size, look and sounds, his bolt at a quarter of the
  damage, and no loot.
- **Hush:** a 1 s cast with a slam of its own and a ring that marks where it lands, then 3 s on every player within 10
  blocks: Silenced for a caster, Disarmed for a melee or ranged class, so no class gains from it (Matěj, 2027-01-01;
  `apply_effect`'s `roles`).

He drops the Stone Signet Shard on every kill (RLM-395). His tower, which puts him into the world, is RLM-833's; until
then `/summon realmforge:illusioner`. `IllusionerGameTests` cover each phase change, each spell in the fight, the images'
number and end, the illagers he rallies and how much faster they attack, the shard on three kills, the playtest's
commands, images that never appear behind a wall, and a whole fight in a closed 9 x 9 x 6 room without Blindness, Darkness or a reset.

### 14.4 Merchants

Built in RLM-285 and RLM-241 ([ADR 0040](decisions/0040-coins-and-data-driven-merchant-trades.md),
[ADR 0034](decisions/0034-ancient-merchants-and-the-wither-amend-the-nether-and-end-removal.md);
[merchants design](design/merchants.md)): `content/merchants/` and `mob/merchant/Merchants`. A merchant is a villager
profession of ours with a workstation block and a fixed list of trades, paid in coins
([13](#13-items-gear-and-loot)). The first two are the Ancient Builder (workstation: Ancient Casting) and the Ancient
Specialist (Ancient Workbench), which sell the Nether's and the End's materials.

- **Trades are vanilla data the pipeline writes** (Minecraft 26.1's `villager_trade` and `trade_set` registries,
  which load with the world, not on `/reload`, and are not sent to clients): one `villager_trade` file per trade
  (`data/realmforge/villager_trade/<merchant>/<nn>_<item>.json`), the merchant's one trade set
  (`trade_set/<merchant>/level_1.json`, its `amount` the number of trades, no duplicates) and its tag
  (`tags/villager_trade/<merchant>/level_1.json`). A trade's `price` is an amount of copper, paid in the largest
  coins: at most two coin types and a stack of each, since a trade has two cost slots (validation refuses more). A
  trade may name its `wants` instead, for a merchant that buys.
- **The profession and its job site are Java,** since `villager_profession` and `point_of_interest_type` are
  built-in registries: `Merchants` registers both per entry of the generated `GeneratedMerchants`. The point of
  interest is every state of the workstation block (one villager per block, within one block of it, as vanilla's);
  the pipeline adds it to `#minecraft:acquirable_job_site`, so a jobless villager near a workstation takes the job
  as with vanilla's. The profession names its trade set at level 1 only. A workstation is a `simple` block of
  `content/blocks/` with its recipe; it does nothing else.
- **No levels** (ADR 0034, ADR 0040): every trade sits in the level 1 set and gives the villager no XP (`xp: 0`), so
  it never levels. Vanilla lets a level 1 villager without XP lose its profession with its workstation
  (`ResetProfession`), so the first trade locks it: `TradeWithVillagerEvent` raises the villager's XP to 1, once
  (Matěj's correction on RLM-285, 2026-10-19). Before its first trade a merchant can still lose its job, as a
  vanilla villager can.
- **Fixed prices:** `reputation_discount: 0` is the offer's price multiplier, which scales demand and reputation, so
  neither changes a price. Hero of the Village is not data: vanilla's `Villager#startTrading` always calls the
  private `updateSpecialPrices`, which takes 30 % and more off every first cost. For a profession in
  `#realmforge:fixed_price` (every merchant, written by the pipeline) `VillagerSpecialPricesMixin` makes that method
  do nothing ([19.3](#193-mixins-and-access-transformers)). Everything else about clicking a merchant stays
  vanilla's: a name tag names it, and a sleeping or baby one does not trade.
- **The trade screen shows no level:** `MerchantScreen` draws the level name and the XP bar only while the offers
  packet says so, and the server takes that flag from `AbstractVillager#showProgressBar`, for the packet that opens
  the screen and for the one a restock sends while it is open. `MerchantProgressBarMixin` makes it false for a
  fixed-price profession. The villager's own data stays level 1.
- **The offers are listed in the written order:** vanilla draws a trade set's offers in a random order, so
  `Merchants#beforeTrading`, which the first mixin calls right before the screen opens, sorts them by the generated
  list (validation allows one trade per stack a merchant gives, which makes the order unambiguous).
- **Placeholder look:** a profession's layer is `assets/realmforge/textures/entity/villager/profession/<id>.png`, and
  `zombie_villager/profession/<id>.png` for a zombie villager, which keeps a zombified merchant's profession and
  takes a random one of the registry, ours included, when it spawns. The pipeline writes one checkered robe on the
  model's jacket to both until A1's art (RLM-645), and the workstations use the blocks' placeholder textures.
- `MerchantGameTests` cover the registration, the offers against the content, fixed prices with the best reputation
  and Hero of the Village V next to a vanilla armorer whose prices fall, the flag the screen is told when it opens
  and after a restock, a name tag on a merchant, a purchase of every trade through the trade screen's slots, the
  lock, and a jobless villager taking the job at a workstation.

## 15. Dimensions and dungeons

### 15.1 Dimensions

- Worldgen JSON in `content/worldgen/<registry>/<id>.json`
  ([ADR 0012](decisions/0012-procedural-dungeons-and-dimensions.md)), validated and copied unchanged to
  `data/realmforge/dimension/`, `dimension_type/` and `worldgen/<registry>/`. Python checks the location, the id,
  that the file is a JSON object, that a dimension's `type` names a known dimension type, and that no file clashes
  with the core mod's own resources; the game decodes the rest when a world loads.
- Gameplay rules in `realmforge:dimension_rules`: mob levels, the monster cap, the largest pack, the access requirements
  (`core/Requirement`, from the type registry `realmforge:requirement_type`: an advancement, a level, a chapter), flags
  later.
- **Monster cap** (RLM-937; Matěj, 2027-01-01, RLM-930): the rules' optional `monster_cap` (1 to 70) is how many
  monsters may stand around a player before no more spawn by themselves. `world/MonsterCap` fails NeoForge's
  `MobSpawnEvent.SpawnPlacementCheck` of a natural spawn of a `MobCategory.MONSTER` type once the level's last
  `NaturalSpawner.SpawnState` counts as many as vanilla's own formula allows with this number in place of 70: the cap
  times the chunks mobs may spawn in, divided by 289, one player's. Vanilla's second count, the monsters around each
  player (`LocalMobCapCalculator`, opened by an access transformer, [19.3](#193-mixins-and-access-transformers)), is
  held to the same number: a monster needs some player near its chunk with fewer than the cap around them. So players
  far apart have a cap each, never one of them both, and players together share one. Vanilla raises both counts with
  every mob it spawns, so a group stops at the cap too. Mobs that
  never despawn do not count, as in vanilla; spawners, eggs, commands and dungeon runs are not held back. It can only
  lower the number: vanilla stops trying at 70.
- **Largest pack** (RLM-1055; Matěj, 2027-01-02): the rules' optional `max_pack` (1 to 4) is how many monsters one
  natural spawn attempt brings at most, whatever their types. One attempt of vanilla's makes up to three groups round one
  spot, each of a type drawn anew, and stops at 4 mobs (`Mob#getMaxSpawnClusterSize`), so small groups in the biome's list
  alone still add up to a mixed pack. `world/MonsterCap` lowers that number in NeoForge's `SpawnClusterSizeEvent`, which
  only `NaturalSpawner` posts. A group of two may thus lose its second mob to one that spawned before it.
- **Realms** (W2a, RLM-32; the [realm portal spec](design/realm-portal.md)): a realm is a dimension of ours that an
  entry of `realmforge:realm` names, sealed until the player's own unlock, the advancement `realmforge:realm/<id>`
  (criterion `minecraft:impossible`), which its dimension rules require, and until the realm's entry level, which
  they require after it (RLM-306, [ADR 0076](decisions/0076-a-realm-is-entered-from-its-entry-level-on.md):
  `level_at_least`, kept equal to `mob_levels.entry_level` by validation). `world/realm/RealmAccess` enforces both:
  - **every way in:** every move into another level goes through `Entity#teleport(TeleportTransition)`, which posts
    NeoForge's cancellable `EntityTravelToDimensionEvent` first (portals, `/tp`, `/execute in ... run tp`, ender
    pearls, other mods' warps). At `HIGH` priority, a player who fails the target's access requirements is refused
    and stays where they are, with the centre-screen "You are not eligible to pass through the portal." and the
    hint of what they lack below it, at most once every 3 seconds. The first requirement they do not meet, in the
    rules' order, decides the hint (`RealmAccess#refusalHint`): what it says of itself (`Requirement#unmetHint`, a
    level's "Requires level 6."), otherwise the realm's hint, how to unlock it; a realm's rules name the unlock first,
    so a player with neither reads the unlock hint. `RealmRefusedPayload` carries the title and the hint as text
    components, and `client/hud/RealmRefusalHud` draws both like vanilla's title and subtitle, at 2x and 1x instead of
    vanilla's 4x and 2x (which run the sentence into a 1080p screen's edges, Matěj, 2026-10-19 and 2026-10-20), the
    title never wider than 80 % of the screen. A move within one level is left alone. There is no operator bypass;
  - **other entities only through a realm portal:** every other entity is refused a move into or out of a realm,
    except on a realm portal trip: the portal lets the entity that stepped in and its passengers through for that
    tick (`RealmAccess.allowPortalTrip`), and refuses a vehicle or mount that carries a player without access;
  - **shoulder entities stay behind:** at `LOWEST` priority, once nothing refused the trip, a player's shoulder
    entities are put down in the level they leave; the respawn listener does the same for a death in a realm. A
    helper recreates them as vanilla's `respawnEntityOnShoulder` does, because `removeEntitiesOnShoulder` waits 20
    ticks after a landing; the shoulder setters are opened by an access transformer ([19.3](#193-mixins-and-access-transformers));
  - **respawn in Overworld:** `PlayerRespawnPositionEvent` moves a respawn whose level is a realm to the world
    spawn (beds there set none: the dimension type's `bed_rule`). `world` listens before `dungeon`, so a death in
    an instance still respawns at the run's entrance ([15.5](#155-instances)).
- **Undervault** (`realmforge:stone`, W2a): a noise dimension 128 blocks high with one biome,
  `realmforge:undervault`, built from `content/worldgen/`. Its final density is one giant cave: a floor at about
  y 52 (a 2D noise moves it a few blocks; RLM-893, y 32 before), a ceiling at about y 100, and walls from floor to
  ceiling where a broad 2D noise is high, with narrow 3D tunnels through them; bedrock below and above. The walls cover
  a fifth to a quarter of the columns. About 10 % of all columns hold no air at all between y 62 and 84, and the open
  runs between two such full-height walls are about 180 blocks long on average; the noise's `xz_scale` sets how close
  the walls stand, its threshold how thick they are (Matěj, 2026-10-19: open areas "smaller, by like 33% maybe";
  RLM-893). Under the floor run **caves** (RLM-894; Matěj, 2026-10-20): the lower of a broad 3D noise (chambers) and the
  larger of two 3D noises' distances from zero (winding tunnels), joined to the floor's term with `min` inside
  `interpolated`, so walls still stand on top of it. They take about a sixth of the rock between y 10 and 40. Three
  guards bound them: nothing is carved at or below y 8; the floor's own rock reaches y 44 or so everywhere, where a rare
  low of its noise left a pit without a bottom before; and a roof gradient (y 36 to 42) closes them under the floor
  except where the 2D mask `undervault_cave_entrance` is above 0. There the roof is lifted and the cave noise lowered
  towards the floor's top, which opens a **cave entrance** with sloping sides; about 1.6 % of the open columns are
  entrances, and many, not all, can be walked down. Portals never end in a cave, as a realm's `arrival` heights (y 46 to
  90) lie above them, nor does `/qa realm enter`. **Free-standing pillars** (RLM-899; Matěj, 2026-10-19) join the density
  with `max`, beside the walls and outside `interpolated`, so no tunnel cuts one: `undervault_columns`, of our density
  function type `realmforge:free_pillars` (`world/FreePillars`). It cuts the world into cells of `spacing` blocks (56),
  puts one round pillar with a `radius` of 5 to 9 into each, its outline moved by up to a block by the noise of the same
  name, and leaves out those nearer than `clearance` (8) to what `clear_of` names: a wall (`undervault_walls`, the walls'
  term of its own) or a cave entrance. About three in ten are hollow, a closed ring 3 to 4 blocks thick round at least
  4 blocks of air. A threshold on a noise, as the walls have, would give every size down to one block and no even ring.
  They take about 1.5 % of the columns, and counted with the small pieces of wall that stand alone there are 3 solid ones
  for each hollow one (Matěj, 2026-12-31: "like 3:1"). A hollow one has no way out: `PortalSpots` takes a place in a
  closed shaft only when the search finds no other, and `/qa realm enter` never does. Mobs spawn inside them as in any
  dark place and count towards the cap. The surface rule lays siltstone (hardness 4) below y 42 to 48 and coreslate (5) in the ceiling (swapped,
  Matěj, 2026-12-31, RLM-901), vaultstone (6, twice deepslate's; RLM-450) is the default block, and features add
  mottlestone (4.5) patches, glowstone in the ceiling, vaultstone blobs in the siltstone under the floor (about a third
  of the two below y 40, so siltstone stays about twice as common), gravel and tuff blobs from y 6 to 60 (about 4.5 % of
  the rock at y 10 to 40; where they cut the floor they show as patches, RLM-895), ancient debris only in the siltstone
  and vaultstone under the floor (never exposed, at most y 46, two large and three small veins per chunk), our
  Vaultstone Iron, Gold and Emerald Ore at every height (RLM-897; no coal or diamond, RLM-449), the gem ores in veins
  of 1 to 3 (RLM-898, our feature `realmforge:small_vein` in `world/SmallVeinFeature` with the configuration of
  `minecraft:ore`, whose own veins of size 3 mostly place nothing and now and then 4 blocks), low **outcrops** on the
  floor (RLM-899, our feature `realmforge:floor_outcrop` in `world/FloorOutcropFeature`: 5 to 11 blocks wide, 2 high at
  the edge and 3 or 4 in the middle, of the vaultstone or mottlestone they stand on, about one in seven chunks), **pebbles** on the floor (RLM-900, below) and the
  Nether's bone fossils, whose walk down stops at
  the floor in the open cave but inside a wall may run on into a cave under it (accepted, RLM-894). The Vaulttree
  (RLM-909) is a configured feature, `vaulttree`, which saplings grow already, and a placed one, `vaulttree_checked`,
  which plants it only where its sapling stands; no biome names it until the groves (RLM-268). Its `minecraft:tree` has
  oak's straight trunk and crown with a base height of 5, and its `below_trunk_provider` turns a Vaultgrass Block into
  Vaultdirt and no other block. Its dimension type
  links at `coordinate_scale` 8 (the Nether's; Matěj, 2026-10-28), has no skylight, beds that set no spawn and do not explode,
  and no respawn anchors. The biome's feature steps run in vanilla's order: the outcrops in step 2 (local modifications),
  so the ores and blobs of step 6 (underground ores) cut them as they cut the floor; the pebbles in the last step, 10, when
  the chunk's floor is final. Twelve tries per chunk for each of the two stones look down from y 70 for the floor and lay
  pebbles where it is that stone: on 4.6 % of the floor's vaultstone and 4.0 % of its mottlestone (the goal is 3 to 7 %).
  A chunk beside it that is decorated later still changes that floor with its own ores and blobs, which left one in
  twenty on another stone; so each chunk ends with our feature `realmforge:match_pebbles` (`world/MatchPebblesFeature`),
  which looks at the floor 13 blocks into the chunks beside it and turns pebbles into those of the stone under them, or
  removes them where that has none. Our own feature and density function
  types are registered in `world/WorldgenTypes` and known to `rf validate` by `OWN_TYPES` in `schema/worldgen.py`. A
  GameTest samples the density function over 2,048 blocks (the floor, the ceiling and the walls) and generates the
  chunks at the origin, another counts their ores, `RealmStoneGameTests` measures the stones under the floor and the gem
  ores in 64 chunks, and `RealmCaveGameTests` measures the caves and the entrances, walks down one in generated chunks and enters the realm over them,
  `RealmPillarGameTests` measures the pillars block by block and enters the realm into hollow ones, and
  `FloorOutcropGameTests` places outcrops and finds them in generated chunks, and `PebblesGameTests` measures the
  pebbles and the ground under every one of them in 64 chunks. Its only hostile mobs (RLM-618,
  RLM-937) are our five, and no monster of vanilla's spawns there (Matěj, 2026-12-31):

  | Mob | Share of the spawns | Group | Weight |
  | --- | --- | --- | --- |
  | Hewn Sentinel | 30 % | 1 | 220 |
  | Hewn Hound | 22 % | 2 | 90 |
  | Hewn Chanter | 18 % | 1 | 105 |
  | Rubble Slime | 18 % | 1 | 125 |
  | Boulder Lurker | 12 % | 1 | 88 |

  The weights are tuned by measuring, not by arithmetic: a wide mob fits fewer spots than its weight says.
  `RealmSpawnGameTests` counts the mobs over 8,000 tries of vanilla's spawner, logs the shares and fails when one is more
  than 4 points off, so a new mob or a changed size means tuning the table again. The weights set the shares, not the
  number of mobs, which is the realm's monster cap, 47 (a third less than vanilla's 70): the realm is always dark, so it is
  always full. One spawn attempt brings at most two of them (`max_pack`), which the same GameTest counts.
- **The realm portal** (W2b, RLM-154; the [realm portal spec](design/realm-portal.md)), in `world/realm/`:
  - **blocks:** Gatewright Bricks (`GatewrightBricksBlock`), the sealstone (`SealstoneBlock`, with
    `SealstoneBlockEntity`) and the portal block (`RealmPortalBlock`), the block kinds of `RealmPortalBlocks`, which
    also registers the sealstone's block entity and its point-of-interest type `realmforge:gatewright_sealstone`. Frame
    blocks and the portal cannot be pushed;
  - **the frame:** `PortalFrame` is the check as plain Java over a block lookup: 5 by 6 around a 3x4 opening, along
    either axis, the 13 Gatewright Bricks and the sealstone in the bottom middle required, the corners decoration
    (JUnit `PortalFrameTest`);
  - **the sealstone** (`RealmPortals`): its block entity holds the entry of `realmforge:realm` it opens onto (a realm's,
    or Overworld's for a return portal), which counts only while the opening holds portal blocks, so a frame that
    went dark leads nowhere. A realm's signet opens a complete frame onto that realm for a player who may enter it
    (its unlock and its entry level; otherwise the action bar says which they lack), or switches a lit one, and the
    action bar names where it leads as a sentence names a realm ("The portal opens onto the Undervault", the entry's
    `in_sentence`, RLM-337); inside a realm that realm's own signet and the sneak gesture with an empty main hand open
    the frame onto Overworld (Matěj, 2026-10-28), another realm's signet is refused, and in Overworld the gesture
    closes the portal. A common
    `PlayerInteractEvent.RightClickBlock` listener sets `useBlock` to `TRUE` for that gesture, so an item in the off
    hand never blocks it (RLM-133). Dimensions without an entry (the instances, the Nether, other mods') refuse. An
    incomplete frame is marked with red dust for 3 seconds. Messages go to the action bar. The sealstone glows while
    a player holding a signet that lights it, in either hand, stands within 5 blocks of its centre (RLM-406): the
    signet of the realm its lit portal opens onto, or any signet while the portal is dark, in Overworld; inside a
    realm, that realm's own signet, dark or lit (`RealmPortals.lightsSealstone`); in a dimension without an entry,
    none (RLM-458). A server-side block entity
    ticker (`RealmPortals.tickSealstone`, which also keeps the frame's look and starts storm blinks, below) moves its
    `glow` one level a tick towards 15 or 0 (`tickGlow`), so it rises or fades over 15
    ticks; the block state is its light (`lightLevel`), so every player sees it, and it is set without shape updates;
  - **the portal block:** like vanilla's nether portal it has an axis and no collision, and checks its frame on every
    neighbour update, so a broken frame block takes the whole opening with it. It implements `Portal`: every entity
    that is no passenger steps in (a vehicle takes its passengers along), unless it or a player riding it has no
    access to the destination (then the realm refusal, so no trip starts); every entity's trip starts on its first
    tick inside, a player's too (RLM-335), with no vanilla overlay (`Transition.NONE`). Vanilla's portal cooldown
    after a trip (half a second for a player) starts again on every tick spent in a portal, so a player who arrives in
    the exit portal or steps straight back into it does not bounce back until they stepped out and in again. It
    refuses every fluid (`LiquidBlockContainer#canPlaceLiquid` and `canBeReplaced(BlockState, Fluid)` answer false);
  - **linking** (`RealmPortalLinker`): the source opening's centre times the dimension types' teleportation scale,
    clamped into the target's world border, as the nether portal does; the nearest lit portal leading back where the
    player came from within the search radius (point-of-interest data), or one built within the build radius: 128 and 16
    in Overworld, ⌊128 ÷ scale⌋ and one less in a realm (16 and 15 at 1:8), so a pair a trip built always links back. The
    spot (`PortalSpots`, plain Java over the terrain, JUnit `PortalSpotsTest`) is the one nearest the scaled position
    where the frame is set into the floor: its bottom row replaces solid floor, the frame's space above is free, and
    floor with two free blocks lies in front of the opening at its height on one side; at the realm entry's arrival
    heights, ties by the source portal's height. The terrain's top loads each column's chunk (`Level#getHeight` answers
    the lowest height for a chunk that is not fully loaded). Where nothing fits, the frame is carved out set into a
    floor of the arrival block with a pocket kept free of fluids and falling blocks. A built frame has Gatewright Bricks
    in its corners too, all `generated`, dropping nothing. The entity arrives in front of the exit portal, facing away
    from it (at the opening's height, or one step lower for a frame a player stood on top of the floor), or in the
    opening; the vanilla travel sound plays at the realm's pitch, and vanilla's portal ticket loads
    the exit's chunks for a short time;
  - **arrival** (`RealmArrivals`): on every arrival in a realm, a 2-second title with its name, element and level
    band (the realm entry's `levels`); the first arrival also shows its flavour line in chat (`realmforge:visited_realms`);
  - **look:** the portal's textures are greyscale and see-through (so the chunk mesher puts them in the translucent
    layer), tinted on the client with the destination's colour (`client/render/RealmPortalColors`, a
    `BlockTintSource`); the sealstone's block entity is synced, and a change re-renders the opening. `animateTick`
    shows dust in that colour, the realm's particle and the vanilla portal hum at its pitch.
  - **a look per realm in block states** (RLM-300, RLM-301): a realm entry's `portal` names the lit portal's
    `animation`, whether it has a `storm`, and its `frame`'s look. A block's states and textures are fixed when the
    game starts, so each is one of a fixed set (`PortalAnimation`, `FrameLook`; the pipeline's `PORTAL_ANIMATIONS`
    and `FRAME_LOOKS` in `schema/realm.py` name the same values, and a GameTest compares them). The server sets them
    as block states, which is all a client needs, and what a GameTest can read:
    - the portal block's `animation`, set by `RealmPortals.light`, picks one of its animated textures (a strip of
      frames with a `.png.mcmeta`, as vanilla's nether portal; `generate/portal_textures.py` draws them, because a
      frame has to join its neighbours and the last has to lead into the first);
    - the frame blocks' `look` (the Gatewright Bricks and the sealstone; `washed` while dark) is set on the frame by
      `RealmPortals.light` and taken back by `close`; the sealstone's ticker (`RealmPortals.tickLook`, every 10
      ticks) catches what they cannot see, a frame that went dark by a broken brick and a brick placed into a lit
      frame's corner, and breaking the sealstone washes out the bricks it leaves
      (`SealstoneBlock#affectNeighborsAfterRemoval`). A frame dresses only its own sealstone and Gatewright Bricks
      (`RealmPortals#dress`): another sealstone in a corner or a brick's place keeps its own look, or the two would
      wash and dress each other at every check. Every look's textures are made from the bricks' one approved
      tile (`art/frame_looks.py`, `generate/portal_frame.py`);
    - **a storm blink** cannot be a texture's loop, which is never random, so it is the tint: the sealstone's ticker
      rolls for it (`PortalStorm`, about every 15 seconds) and sends the block event `SealstoneBlockEntity.EVENT_STORM`
      (`Level#blockEvent`, which reaches the clients within 64 blocks); each client counts the blink down in the block
      entity's client ticker, which does not run while the game is paused or its ticks are frozen, redraws the
      opening when the darkness changes, and the tint source reads `SealstoneBlockEntity#stormDark`. Common code
      holds all of it but the tint, so nothing outside `client/` touches a client class.
- A technical dimension `realmforge:instances` (void, no natural spawning, fixed time) hosts dungeon instances. The
  code depends on it, so it lives in the core mod's resources (`data/realmforge/dimension/instances.json` and
  `dimension_type/instances.json`), not in `content/worldgen/`
  ([ADR 0019](decisions/0019-dungeon-instances-in-plots.md)).
- **No experimental-settings warning.** Vanilla calls every level stem other than the overworld, nether and end
  experimental (`WorldDimensions#checkStability` and `bake`), so each of our dimensions would make
  `WorldOpenFlows.confirmWorldCreation` show "These settings are using experimental features" for every new world,
  and a world created before Realmforge was added would ask for a backup once. The client-only pack mod Yeetus
  Experimentus ([ADR 0013](decisions/0013-modpack-composition.md)) skips both screens and the warning for
  experimental data packs in the create screen; nothing changes on servers. The dev client loads the same build
  with the rest of the pack ([ADR 0042](decisions/0042-the-dev-runs-load-the-whole-pack.md)). We add no mixin of
  our own for it ([19.3](#193-mixins-and-access-transformers)).
- The Nether and End are removed in M4 ([ADR 0025](decisions/0025-remove-the-nether-and-end.md)); M1 touches them
  only by switching vanilla strongholds off (PK3), which leaves the End without a portal
  ([ADR 0044](decisions/0044-third-party-mods-by-milestone.md)).
- **Nether portals are dead** from v0.1.0 on (RLM-773,
  [ADR 0089](decisions/0089-nether-portals-stay-dark-and-the-cap-after-chapter-2-is-20.md)). `world/NetherPortals`
  cancels every `BlockEvent.PortalSpawnEvent`, which `BaseFireBlock#onPlace` posts before any fire lights a frame,
  whatever made the fire, and tells the players within 8 blocks. `NetherPortalBlockMixin`
  ([19.3](#193-mixins-and-access-transformers)) keeps a portal that already stands from starting a trip for any entity.
  The line is `RealmRefusedPayload` with the title "The Nether is gone. Nothing answers." and no hint, under the realm
  refusal's limit of once every 3 seconds. Tested by `NetherPortalGameTests`.

### 15.2 Dungeon types

A dungeon type (`content/dungeons/<id>.yaml`, the registry `realmforge:dungeon_type`, W4a) names the room pool it is
built from, the rules of its layout ([15.3](#153-generation-pure-first-then-minecraft)), since W4d its key and how
long a portal to it stays open ([15.5](#155-instances)), since RLM-459 its base level
([14.1](#141-mob-levels)), since RLM-365 the chance tables that decide how many chests and barrels its rooms keep,
since RLM-290 what those hold, and since RLM-282 the set pieces its runs place:

```yaml
# content/dungeons/test_dungeon.yaml (exists)
id: test_dungeon
name: {en_us: Prisoner's Kingdom}
pool: realmforge:stone_vault          # the rooms whose sidecar lists this pool
layout:
  main_path: [38, 42]                 # [min, max] rooms between the entrance and the ending
  branches: [3, 4]                    # side branches off the main path's rooms
  branch_rooms: [2, 3]                # rooms in each branch, its dead end included
  ending: treasure                    # the role of the room that ends the main path: boss or treasure
  door: [3, 3]                        # [width, height] of every doorway of its rooms (RLM-823); 3 x 3 by default
  pacing:                             # the rhythm of the main path (RLM-364); optional
    corridors: [1, 2]                 #   corridors in a row before a feature or a fight, drawn binomially
    fights: [2, 4]                    #   rooms between two fights, drawn binomially: 2, 3, 3, 4
    repeat: 12                        #   rooms kept between two copies of a room that is no corridor, or two locks
  walls:                              # a wall may close a leftover doorway instead of a dead end (RLM-364); optional
    block: minecraft:stone_bricks
    weight: 4
key: realmforge:test_dungeon_key      # the item that opens a dungeon portal to it, one key per type (W4d)
containers:                           # how many chests and barrels a room keeps, by role (RLM-365); optional
  treasure:                           #   a role's tables; `default` for every role without its own
    chests: {2: 25, 3: 40, 4: 25, 5: 10}   # the chance in percent of each count, adding up to 100
    barrels: {0: 40, 1: 40, 2: 20}
  default:
    chests: {1: 85, 2: 15}
    barrels: {0: 60, 1: 30, 2: 10}
container_loot:                       # what they hold: a container loot table by role (RLM-290)
  default: realmforge:normal          #   every role without its own, and the containers of set pieces
  treasure: realmforge:treasure
set_pieces:                           # the set pieces its runs place (RLM-282); optional, none without it
  tags: [test]                        #   every piece with one of these tags
  density:                            #   patterns a room fills, by role: the chance in percent of each count;
    hallway: {0: 100}                 #   a role left out follows the default (none or one, each as likely;
    stairs: {0: 100}                  #   a combat room one or two)
    combat: {0: 80, 1: 20}
reward:                               # what the reward chest holds every time (RLM-744); optional, and only with
  - {item: realmforge:arena_key}      #   `ending: treasure` (the test dungeon has none; `count` is 1 by default)
boss: realmforge:astone               # the boss whose lair ends a run (RLM-741); only and always with `ending: boss`
summon:                               # how it is called at the lair's altar; without it, it is there from the start
  item: realmforge:weighing_stone     #   the item a player uses on the altar
  consume: false                      #   whether calling the boss uses it up (the default: no)
open_minutes: 60                      # how long that portal stays open (W4d)
level: 10                             # its base level, its boss's in the campaign; runs raise it to their party
```

`rf gen` resolves the pool into the entry: each room's template, size, role, weight and connectors, its sidecar's
`max_per_layout`, `near_start`, `explosion_breaks` and `entry` (as the index of the connector on that side) where it
sets them, and its `contents` (`plan/RoomContents`), what the planner goes by: the `spawners` and `chests` its template
holds where it has any (a `chest` or `reward` marker is a chest, RLM-736), and `hazard` where it holds lava a player
reaches from its doorways, TNT or a dispenser (RLM-364; lava sealed over the egg room's glass ceiling hurts nobody,
RLM-361), in room id order
(`generate/dungeons.py`), so the game plans a layout without loading a template, and JUnit
fuzzes the planner on the same files. A room with chests or barrels carries `containers` (RLM-365): its candidates
(`rooms/containers.py`: each single chest and barrel with the block it leaves behind, the full block most of its
neighbours are where it sits in a floor or a wall or carries another container, else air; each `chest` and
`reward` marker, which always leaves air, RLM-736, the latter with `"reward": true`; trapped and double chests always
stay) and, per kind, the chance table that decides how many stay, as weights by count. The table is the
sidecar's own for that kind, else the type's for the room's role, else the type's `default`; a kind without one lists
no candidates and keeps them all, and the type's own `containers` is left out of its entry. A room's `openings` go
into its entry as written, by side (RLM-412): per side of the template, the blocks a run turns to air there. A type
with `walls` gets
its wall last among the rooms: a template of the wall's block, as wide and high as the type's doorways
(`layout.door`, 3 x 3 unless the type says otherwise, RLM-823) and one deep, `rf gen` writes as `realmforge:dungeon_walls/<id>`, with one connector at
the middle of its bottom row, named as a doorway of that size, whose jigsaw turns into the same block, and the role `wall`, which only closes leftover
doorways ([15.3](#153-generation-pure-first-then-minecraft)). The entry leaves `door` out: the wall's size and the connectors'
names carry it. Every room carries its `container_loot` (RLM-290): the
loot table its chests, trapped chests and barrels get when a run is built, `realmforge:containers/<id>` of the type's
container loot table for the room's role, else its `default`; the type's own `container_loot` is left out of its
entry. A type with `set_pieces` (RLM-280, RLM-282) gets its rooms' set-piece spots ([15.4](#154-rooms)) as
`set_piece_spots`, for each room whose sidecar does not turn them off (`set_pieces: false`): a list of patterns, each
the pieces of the type's tags that may fill it and its spots (`pos`, the footprint's lowest corner at the height the
piece stands on; `facing`, the way the piece's front faces; `mirror`). The entry's `set_pieces` then holds `pieces`
(each piece's template, size, weight, whether it may be mirrored, and `variants`, the blocks of it that vary: where,
at what chance, and what they become, [ADR 0078](decisions/0078-a-set-pieces-variants-are-data-drawn-with-the-layout.md)),
`density` (how many patterns a room of each role fills, as weights by count: the type's chance table, else the
default) and `container_loot` (the type's default, which the pieces' containers get). Validation checks that a type
whose rooms or set pieces hold a chest or a barrel, or whose set pieces swap a block to one (RLM-664), names a
container loot table for them, so none stands empty
([ADR 0041](decisions/0041-dungeon-containers-hold-loot-through-lootr.md)), that its tables exist and that its tags
are tags some piece has. A type with a `reward` (RLM-744) gets the loot table of its reward chest,
`data/realmforge/loot_table/dungeon/<id>/reward.json`: a pool per item with its count, then the pools of the container
loot table its treasure rooms have; the entry's `reward` is that table's id. Validation allows it only with `ending:
treasure`, checks its items and wants exactly one `reward` marker in every treasure room of the pool, so a run always
has its one reward chest. A dungeon's key may be a reward though no container loot table may hold one: a reward is
never drawn. A type with `ending: boss` names its `boss` (RLM-741), an entry of `content/bosses/`, which the entry keeps
as an id, with the `summon` beside it where the type has one; any other ending refuses both. Validation wants exactly
one `boss` marker in every boss room of the pool and, with a `summon`, exactly one `altar` marker at least 6 blocks from
it, so that whoever calls the boss does not stand in it. A generated `arena` has no markers, so it ends no run yet: a
lair is a room we design. It also checks that the pool holds an entrance, rooms to pass through (two connectors, a third when
the rules always want a branch), a room for the ending and a dead end, that every room in it has exactly one role tag,
and that every connector of every room meets some connector of the pool, that its key is an item and no other type's
key. With a `pacing`, the rooms to pass through and the junctions that take branches must be corridors (`hallway`,
`stairs`), the pool needs a fight (a `combat` room with a spawner) and, without walls, a corridor's dead end. Every side connector of
the pool is named as a doorway of the type's `door` (`realmforge:door` for 3 x 3, `realmforge:door_5x4` for 5 x 4;
`door_name` in `rooms/connectors.py`), with or without walls, and two types on one pool have the same `door`
(RLM-823). With `walls`, the wall's block must be a full solid block (no pane, fence or air, RLM-419) and every doorway
of the pool must be one the wall closes: no open block beside, above or below the opening of the type's
door size at a side connector (`rooms/connectors.py`, `doorway_gap`; the corners do not count, as no player passes a gap that
only touches the doorway at a corner). The keys also form the item tag `realmforge:dungeon_key`, which the client reads to know which items a portal
takes, as the dungeon types stay on the server. `realmforge:test_dungeon` is test content like `realmforge:test_item`,
opened with the Prisoner's Kingdom Key, and W6 brings the real types. What later tasks add, as a sketch:

```yaml
# planned fields (names are examples)
placement: instance                  # world_structure later (v0.2.0, 15.6)
theme: realmforge:crypt              # block palette: a processor list (see below)
encounters: {budget_per_room: [2, 4], mobs: realmforge:crypt}           # W6
```

The ending is a rule of the type, so "not every dungeon ends with a boss" is just another ending type.

**How big a dungeon is** (RLM-363, Matěj's playtests of 2026-10-22 and 2026-10-24): a run of the test dungeon should
take 20 to 30 minutes. Its old layouts of 11.4 rooms on average (8 to 16), three in four of them fights or treasure,
took about 5 minutes, some 2. The first size (76 rooms, 17 % special, 3 to 5 corridors between fights and treasure
and long branches) had the right size but too many corridors and dead ends: twenty rooms and more to the first
spawner. Since the second playtest the shape is **one long main road with a few short branches**, about half of it
functional. At 70 rooms on average (6.2 times the old count) that road felt too long in the third playtest, so the
test dungeon's ranges now give **about 50 rooms** (51.7 on average; JUnit asserts 50 within a tenth): a main path of
40 with 10 fights, 8 features and 21 corridors, and 3 or 4 branches of 2 or 3 rooms. Its portal stays open 60
minutes, a placeholder until balance.

A theme is a vanilla processor list (`worldgen/processor_list`), so it needs no registry of our own. Its rules swap
the blocks rooms are built from for the dungeon's look; the builder applies it when placing rooms, and room
validation reads the themes' rules to check that a room uses only blocks they can swap. A theme that swaps only
blocks without states can be hand-written worldgen JSON (`content/worldgen/processor_list/crypt.json`, validated and
copied like the other worldgen JSON, [6.2](#62-what-each-content-type-becomes)); stairs, slabs and other blocks with
states need the generated rules below.

**Pitfall: block states.** A vanilla `rule` processor writes its rule's fixed `output_state` (`RuleProcessor` places
`ProcessorRule#getOutputState`), so a rule that swaps one kind of stairs for the theme's stairs loses their facing,
half and shape, and a slab loses its type. Two ways keep them:

- **One rule per block state** (a `blockstate_match` input and the same properties on the output), written by
  `rf gen` from a theme's table of roles and blocks, so nobody writes hundreds of rules by hand. Vanilla only, and
  every id stays inside the ID universe. This is the default: W4 adds the generator, whose output is then the
  theme's processor list. The tables exist since A4d: `content/room_themes/<id>.yaml` names a block for each role
  the room generator builds with, each role its own block, so a swap from the theme a room was built with to
  another can tell the roles apart ([15.4](#154-rooms)).
- **Lithostitched's `lithostitched:block_swap`** (in the pack), which copies the properties
  (`Block#withPropertiesOf`, checked in its 1.8.0 build for 26.1). It ties the themes to Lithostitched and names an
  id outside the ID universe (Lithostitched is not in the snapshot of [6.1](#61-stages)), so it is only the fallback.

### 15.3 Generation: pure first, then Minecraft

1. **Plan** (pure Java): seed + rules → room graph (start, main path, branches, what each room is for, ending).
2. **Layout** (pure Java): graph → room boxes placed so their connectors meet; backtracking, no overlaps.
3. **Build** (Minecraft): place the NBT templates (`StructureTemplate#placeInWorld`) with the theme's processors,
   each room with the set pieces the plan drew for it and its chests and barrels as loot containers; read data
   markers (structure blocks in data mode, as vanilla does) for spawns, chests and traps; spread the work over ticks
   within a time budget.
4. **Populate:** encounters from the budgets. Loot needs no step of its own: a container rolls its loot table for
   each player who opens it ([13](#13-items-gear-and-loot)).

Steps 1 and 2 exist since W4a (`dungeon/plan/`; `DungeonType#plan(seed)` → `DungeonPlan`):

- **The graph** (`RoomGraph`) is a tree in placement order: the entrance, a main path of rooms a player passes
  through (role `hallway`, `combat` or `stairs`), the ending (role `boss` or `treasure`), then the branches, each
  hanging off a different room of the main path while there are enough and ending in a dead end. Lengths and counts
  are drawn from the rules' ranges. With a `pacing` the graph is built around the fights, below.
- **The layout** (`DungeonPlanner`) places the nodes one by one, parent first, as a depth-first search: a room that
  fits the node's slot (by role and connector count), in a random order where a heavier room tends to come first,
  turned four ways about its origin corner, with one of its connectors taking a free connector of its parent by
  vanilla's jigsaw rules (`JigsawBlock#canAttach`: opposite fronts, the source's `target` is the other's `name`, an
  aligned vertical joint keeps its top). The new room's connector block sits right in front of the parent's, its box
  must lie inside the plot's reach (`PlotGrid#limits`) and overlap no placed room, and a node with no such placement
  sends the search back to the node before it. Once every node has a room, each connector still free meets a free
  connector of a neighbour right in front of it (a loop) or gets a dead end (slot `cap`, role `hallway`, `combat`,
  `stairs` or `treasure`), or a wall where the type has one; a connector neither closes sends the search back too. The
  positions and boxes come from `StructureTemplate.transform`, the builder's own math.
- **Pacing** (RLM-364, Matěj's playtest of 2026-10-24): every node asks for a **pace** (`Pace`), which a room has by
  its role and its spawners: hallways and stairs are **corridors**, a `combat` room with a spawner is a **fight** and
  one without a **feature** (a lock, a trap, a sight, a room of chests), a `treasure` room is **treasure**.
  - *Fights.* The first two rooms of the main path are its **approach**, corridors (the entrance shaft's falls and the
    lobby they end in, which the geometry forces). The stretch before the first fight and the gaps between fights are
    drawn from `fights`, as many as the pool can supply (each fight room's `max_per_layout`), then fitted to the main
    path exactly, one room at a time from a random gap: shorter while it is overshot, longer while rooms are left, up
    to the largest gap before any goes beyond it (only where the pool has too few fights). So the room before the
    ending is always a fight, its guard.
  - *Sections.* The main path falls into one more section than it has branches, each ending in the fight nearest its
    share of the path, its **climax**. Within a section the gaps run from the longest to the shortest, so the fights
    come ever closer up to the climax, and the corridor right after it, which opens the next section, is the junction
    its branch hangs off: the reward and the breather after the climax. A branch is corridors up to a treasure room.
  - *Between fights* a feature follows each run of corridors drawn from `corridors`, and a gap of three rooms or more
    ends in a corridor where the runs allow it (c c X becomes c X c, X c X becomes X c c), so players are not in a
    trap or a lock when the next fight's spawners wake.
  - *The deal* (`Deal`): before placing, each attempt deals rooms to nodes, which they try first, so the rooms spread
    over the run and vary between runs (a greedy choice from the entrance on used the easy rooms early and left the
    awkward ones, locks and three-door rooms, to the end). Branch ends get the richest rooms but the ending's (a
    treasure room's chests count twice, as they hold the better loot), the best for the last branch, so rewards rise
    along the run; the ending keeps the room of its role with the most chests. Fights: the guard first, the room with
    the most spawners (the library), then the others from the entrance on, in turn: none within `repeat` rooms of a copy
    while another fits, a climax the heaviest of those, then the room whose last copy lies farthest back (a rotation).
    Features: first the **hazards** (a room whose template holds lava a player reaches, TNT or a dispenser, `hazard` in
    the generated entry), then the locks, each to a random feature node at least half of `repeat` from the rooms of its kind that is
    neither the first feature after the lobby nor right before a fight, and for a hazard lies in neither the first
    section nor the last; then the other feature nodes with calm rooms first.
  - *Rooms per node.* A node takes rooms of its pace: its dealt room first (at the guard only while no copy of it lies
    within `repeat` rooms: at the end of a short road the last climax may have taken the library, and the guard then
    takes a fight from farther back), before the guard the guard's room after the others, rooms dealt to a later node
    last, right before a fight hazards and locks after the others, then rooms the layout does not hold yet, then rooms
    whose copies all lie at least `repeat` rooms nearer to or farther from the entrance, then the rest; a lock counts
    the other locks as copies. A climax takes the room with the most spawners first, any other fight the fewest; a
    branch's end takes treasure rooms and rooms with three chests or more (whose other doors get walls). A corridor with
    no door left over comes first, and a corridor the shape of the room before it last; in a branch a straight one
    first, so the treasure shows from the junction; at a junction the main path takes the door straight across from the
    one it came in by, the branch the side door. A cap takes the `near_start` room at the start, then a wall, and a
    corridor's dead end only where no wall fits, so no cap adds a fight, a feature or treasure the rhythm does not plan.
  - *Fallbacks.* The first eight attempts are **strict**: a node takes only rooms of its pace, no room near a copy of it
    (but the guard, which may repeat a room), and no corridor with more doors than it needs (a crossing where a corridor
    would do; the hall the entrance's shafts end in excepted). Later attempts may fall back where nothing else leads to
    a layout: a fight to a feature, then a corridor; a feature to a corridor; a branch's treasure to another dead end. A
    room the same shape (size, doors, entry) as one that just found no layout at a node is not tried there again, so the
    search moves on to another shape or back to the node before rather than retrying the same geometry.
  - *Loops* join two rooms only at most four rooms apart in the tree and past no fight, so no loop skips a stretch of
    the main path, and a doorway that could not loop must stay closable while the rooms around it are placed.

  `PacingReport` measures what a player meets over 1,000 seeds of the test dungeon and writes it, with three layouts
  written out room by room (climaxes, hazards and rooms of chests marked), to `mod/build/reports/dungeon-pacing.txt`:
  every gap between fights is 2 to 4 rooms (35, 45 and 20 %, near Matěj's 25, 50 and 25), the first fight comes after
  2 to 4 (25, 50 and 25 %), no more than two corridors come in a row, every layout has its guard fight (the library in
  half of all climaxes), every branch ends in treasure or a room of chests with rewards rising along the run, treasure
  comes at least every 15 rooms of the main path, a copy of a room lies within 10 rooms of another in 0.6 % of pairs
  (`repeat` is 12 on the 40-room road; at 15 the pool's five fight rooms ran out and 6.5 % lay that close), a hazard
  stands right before a fight in 0.08 runs of one and never first after the lobby, and neither a dead end nor a loop
  is needed in practice.
- **Entries** (RLM-362): a room with an `entry` takes the room before it only through that connector, so a lock is
  entered from its mechanism side, and a loop closes only where no room with an entry lies on the way from either end
  up to the room both hang from: such a loop would be a second way in, from behind.
- **Closable doorways** (RLM-363): a placement must leave every doorway that is still free closable. The space in
  front of it (the wall's box, as big as the type's doorways, when the pool has a wall, else the block in front, which any room that closes it holds)
  stays inside the limits and clear of other rooms and of the other free doorways' spaces, unless a connector there
  takes it and can close a loop, and a room has no more connectors that no dead end or wall can take (a shaft up) than
  rooms will hang off it, which take those first. Without these rules a room boxed a doorway in and the search only
  found out after the last node, then backtracked through unrelated rooms: at the test dungeon's new size one seed in
  a thousand found no layout in 64 attempts, and the slowest took almost a second.
- **Room rules** (RLM-256): a room the layout already holds as often as its `max_per_layout` allows is no candidate
  for another node or cap, and a `near_start` room is one only where it hangs off the entrance or the first room of
  the main path (node 1, which every graph has), with a pacing any room of its approach. Stonevaults' throne room
  (`treasure/mooshroom_king`, a dead end the planner used to cap two or three free doors of one room with; a player
  sees it through iron bars) is limited to one per layout, at the start: with a pacing it closes a side of the lobby.
- **Attempts:** an attempt that runs out of steps (5,000 placements) gives up, and the next draws a new graph from
  the same random source, up to 64; no layout in 64 attempts throws `PlanningException`. The entrance's origin
  corner is the plot's origin, so every room offset is relative to it.
- **Cost:** on the test dungeon (a pool of 56 rooms and its wall, layouts of about 50 rooms) planning takes 5 ms on
  average, 2 ms at the median, 32 ms at the 99th percentile and under 90 ms at worst over 1,000 seeds (RLM-364), most of
  it in strict attempts that give up; at about 70 rooms it took 8 ms on average and under 70 ms at worst, before the
  pacing 16 ms on average and 107 ms at worst with 20,000 steps an attempt, and the old layouts of 8 to 16 rooms 3.5 ms
  at the median. It reads no world, so it can move off the main thread if the portal's entry path (W4d) ever needs it;
  so far it runs on the server thread when a key opens a portal.

JUnit fuzzes steps 1 and 2 over thousands of seeds, on synthetic room sets and on the generated dungeon types
(`DungeonPlannerTest`, `PlanChecks`): every rule holds, no rooms overlap, every room is reachable from the entrance, no
connector stays open, no room appears more often than its limit or away from the start when it belongs there, a room
with an entry hangs off the room before it through that connector and nothing beyond its other connectors can be reached
without it, with a pacing fights keep the smallest gap, branches are corridors up to their end, caps are walls,
corridors' dead ends or the start's room and loops stay short and pass no fight, walls only close connectors, and the
same seed gives the same layout. On the test dungeon it also asserts that a layout holds six to eight times the old 11.4
rooms on average, and the rhythm above from `PacingReport`. `ContentDungeonTypeGameTests` checks in the game that every
room's connectors are the jigsaw blocks the game reads from its template in every rotation, and `DungeonPlanGameTests`
builds a layout of every type into a plot. `/qa dungeon plan <type> [<seed>]` names a layout's rooms by slot and writes
a top-down map and a legend to the server log; `/qa dungeon build <type> [<seed>]` builds it into a plot for a
fly-through, and `/qa dungeon enter <type> [<seed>]` builds it and moves you in at its entrance ([15.5](#155-instances),
[20](#20-tests-per-layer)); inside, `/qa dungeon room <name> [<n>]` moves you onto the floor of the run's `n`th room
of that name, for a playtest of one room (RLM-412), `/qa dungeon ending` onto that of the room that ends the run
(RLM-744), and
`/qa dungeon pieces` lists the rooms that hold set pieces, each with a link there (RLM-282).

Step 3 exists since W4b ([15.5](#155-instances)), with the **data markers**: a room marks spots with structure blocks in
data mode whose metadata names the marker (`DataMarker.Kind`):

| Marker | Where | Used by |
| --- | --- | --- |
| `entrance` | where players arrive; one at most, in an entrance room only | W4b |
| `exit` | where the way out stands | W4d |
| `mob` | a spot the dungeon's encounters put a mob on | W6 |
| `chest` | a chest spot, which counts like a chest block: a loot container that faces the room's middle, or air where the run drops it ([15.5](#155-instances), [ADR 0036](decisions/0036-room-lights-and-decorations-form-patterns.md)) | RLM-736 |
| `reward` | the reward chest's spot: in the room that ends the run, the chest that holds the dungeon type's `reward`, which every run keeps; in any other room a `chest` spot like the others ([15.5](#155-instances)) | RLM-744 |
| `boss` | in a boss's lair, where the boss stands, its feet in this cell; the cell stays air ([15.5](#155-instances)) | RLM-741 |
| `altar` | in a boss's lair, the altar that calls the boss; air in a dungeon whose boss nobody calls ([15.5](#155-instances)) | RLM-741 |

When a plot opens, the builder reads them from each room's template as vanilla's `SinglePoolElement#getDataMarkers`
does (`StructureTemplate#filterBlocks` with the room's placement settings, so they turn with the room), and the plot
keeps each one's kind, room and position relative to its origin. Placing a room leaves them out
(`BlockIgnoreProcessor.STRUCTURE_BLOCK`), so none stands in the world, and a `chest` or `reward` marker the run drops is
not among the plot's. None of the imported sources had a marker. The room generator puts them into its rooms: a treasure
room marks five chests, one of them the reward chest, but no such room is in a pool yet, so no run has a marked chest.

**What the plan hands the builder** (`DungeonPlan#toInstanceLayout`): besides each room's template, offset and turn,
everything a run draws, each kind from a stream of its own off the layout's seed, in room order, so a seed always
gives the same dungeon on any plot: the containers a room drops (RLM-365, [15.5](#155-instances)), the side it opens
(RLM-412), and its set pieces (RLM-282, [15.4](#154-rooms)). It also carries each room's role (RLM-713), which
`realmforge:dungeon_room_reached` reads ([16](#16-progression-and-quests)); a layout saved before that has none. The layout is saved with its plot, so a build that
resumes after a restart places what it had drawn.

### 15.4 Rooms

Rooms are generated or imported ([ADR 0028](decisions/0028-dungeon-rooms-generated-or-imported.md)), and the rooms that
tell a dungeon's story are designed as code ([ADR 0082](decisions/0082-agents-design-and-build-the-rooms-of-our-dungeons.md),
"Designed rooms" below). Nobody has to build one by hand.

- **Format:** structure NBT in `content/rooms/` with a small YAML sidecar (tags, pools, weight, the room's rules for
  dungeons, `max_per_layout`, `near_start`, `explosion_breaks`, `entry`, `containers` and `openings`
  ([15.2](#152-dungeon-types), [15.3](#153-generation-pure-first-then-minecraft), [15.5](#155-instances)), and the
  source of an imported room). A room joins the room pools its sidecar lists, and
  a dungeon type is built from one pool
  ([15.2](#152-dungeon-types)); its role tag says which slots it can take. Connectors are vanilla jigsaw blocks,
  so the same rooms work in world structures later. Rooms are the second exception to YAML-only content, after
  worldgen JSON (ADR 0014 amends [ADR 0005](decisions/0005-content-pipeline-yaml-single-source-of-truth.md)). A
  room's id is its path below `content/rooms/` (`third_party/stonevaults/hall_a`); `rf gen` writes the template,
  normalized, to `data/realmforge/structure/rooms/<id>.nbt`, so the game knows it as the structure
  `realmforge:rooms/<id>` (`tools/realmforge_tools/generate/rooms.py`). A template keeps the data version it was
  saved with, and vanilla upgrades it from there when it loads it (`TemplateSource#readStructure`), so imported
  rooms from older versions stay as they were saved. A template without one is refused: vanilla would read it as
  version 500 and run every upgrade since on it.
- **Generated rooms** (A4d): a room spec (`content/room_specs/<id>.yaml`: kind, a footprint up to 16×16, height,
  connector sides, features, the theme, pools and weight) and a seed become a structure template through the room
  generator (`rooms/generator.py`); every kept seed ships as `realmforge:rooms/generated/<spec>/seed_<n>`, written
  by `rf gen` and never edited by hand. The kind gives the role tag (`entrance`; the hallways `corridor`, `curve`,
  `t_junction`, `crossing`, `dead_end`; `combat`; `treasure`; `arena`, role `boss`) and the connectors the shape
  tag. A theme (`content/room_themes/<id>.yaml`) names the block of each neutral role (`floor`, `floor_border`,
  `wall_base`, `wall_body` and its cracked and mossy patches, `wall_cornice`, `ceiling`, `pillar`, `stairs`,
  `slab`, `rubble`, `wall_light`, `ceiling_light`, a hallway's `ceiling_web`, `wall_growth` and `storage`, ...),
  and a generated room holds nothing else besides air, its jigsaws and its markers. The style rules: walls one block thick in three layers (base, body with patches,
  cornice); a floor border along the walls and in the doorways and a seeded pattern in the middle; doorways three
  wide and high in the middle of each connector side, with a jigsaw `realmforge:door` at the foot like the
  imported rooms', so the two kinds join; three-wide paths from every doorway to the middle that pillars, rubble,
  niches and stairs keep clear of; profiles with their facing worked out (a moulding of upside-down stairs or top
  slabs under the ceiling, corbels under pillar capitals, the step around a pit, stairs up to a balcony's deck of
  top slabs, corner shapes by vanilla's `StairBlock` rule); lights in patterns that leave no cell dark where a mob
  could spawn (`rooms/lights.py`, [ADR 0036](decisions/0036-room-lights-and-decorations-form-patterns.md)): wall
  lights all at one height, two free blocks from a wall's ends and three apart, balanced on opposite walls, only on
  pilasters and pillars where a room has them, flanking all doorways or none, lanterns in big rooms, preferring
  combinations the room's symmetry maps onto themselves; and markers by kind: an `entrance` in the entrance's
  middle; `mob` in combat rooms and arenas, on full blocks of the floor (ground mobs, never on a step or the
  balcony), spread evenly (the middle of each spot's share of the floor, at least three blocks apart, a block clear
  of the walls and three of the doorways); five chest spots in a treasure room, mirrored across the doorway's line
  where the niches allow, in the niches or against the walls: a `reward` marker at the one nearest that line, at the
  far wall, and `chest` markers at the other four (RLM-744). Markers and lights draw the seed's last numbers, so
  changing them leaves the rest of a kept room as it was. The features are `pillars`, `alcoves` (niches in the
  walls without a doorway), `pit` (a sunken middle one block deep; the floor is then two blocks thick), `balcony`
  and `rubble`.
  The seed picks the variations (floor pattern, patches, moulding, pillar layout, niche rhythm, rubble, lights,
  markers, a hallway's dressing), and the same spec, theme and seed always give the same room. A change to the
  generator therefore changes the kept rooms too: `rf gen` shows it, and a change a player would see goes back to
  the gallery.
- **A hallway's dressing** (RLM-410; Matěj's playtest of 2026-10-24 found the generated corridors bare): every room
  of a hallway kind gets a few webs where a wall meets the ceiling (the theme's `ceiling_web`, a cobweb), a few
  strands of growth hanging from the top of the walls (`wall_growth`, a vine, two blocks long at the most) and one
  barrel on the floor against a wall (`storage`), never a chest. It is sparse: one web and one strand per twelve
  places under the ceiling beside a wall, at least one of each and three at the most, a column or more apart, where
  the import dressing gives its plainest rooms a cobweb per eight and a strand of up to three vines per six; each
  kept corridor holds one cobweb and one strand. It is built after everything else, from random streams of its own
  (the seed and the part's name), so the kept rooms stayed block for block as they were but for the air it takes,
  and rooms that are no hallway did not change. It stands nowhere on the middle line of a path (the column from a
  doorway to the room's middle, `path_middles`), keeps two blocks from every cell of a doorway, and keeps off the
  columns of the lights and markers and the one a wall light faces. A path is three wide, so its two outer columns
  run along the walls of a corridor three wide, which has no other place: there a web or one block of growth takes
  only the cell right under the ceiling (the ceiling, the moulding or a niche's lintel), above a walking player's
  head, and the barrel stands on such a column only where the room has no place for it off the paths. The barrel's
  places are tried in this order: off the paths first, a corner or a niche before a place with one wall, two free
  blocks to every doorway before one, the seed's order among equals; the first one takes it with which the room
  still passes the walk and light checks (a mob could stand on a barrel, and it stops light) and which a run that
  drops the barrel leaves as air (`rooms/containers.py` turns a container walled in on four sides into a block of
  the wall, which would fill a niche). A hallway with no such place is refused, like a room no light pattern lights
  (a crossing of 7 × 7, whose four corners touch its doorways). Of the 24 kept hallways, 13 have their barrel off
  the paths (the curves' outer corner, a corner of the crossings and of three T-junctions, the fourth's wall
  without a doorway, a paired niche of `corridor_niches` seed 4) and 11 on a path's outer column: `corridor_straight` (three wide), `dead_end` (rubble
  fills its one row off the path; the barrel stands in the row before it) and `corridor_niches` seeds 1 to 3 (all
  their niches are walled in on three sides). Half the barrels, by seed, lie on their side with the lid towards
  the room: away from a wall the barrel stands against, towards the side with the most free floor in front of it,
  so a corner barrel faces either open side and a barrel in a niche the corridor; the rest stand upright. **A run
  keeps the barrel a quarter of the time:** the room `rf gen` builds for a hallway spec carries its own container
  table, `containers: {barrels: {0: 75, 1: 25}}` (`spec_containers`), which wins over its dungeon type's table for
  barrels (RLM-365, [15.2](#152-dungeon-types)), so a run meets a lone barrel in about a quarter of its generated
  corridors, never two in one.
- **Imported rooms** (A4b, A4c): MIT, CC0 and LGPL-3.0 rooms from other mods, taken in by `rf rooms import` from
  `.nbt`, `.schem` or `.litematic` files with a rules file that remaps blocks, block entities, jigsaw names and
  pools, container loot tables and entities and picks the files that are rooms
  ([tools/README](../tools/README.md#rooms)); the rules of each source live in `art/rooms/<source>/rules.yaml`
  ([art/rooms](../art/rooms/README.md)). A4c imported 122 rooms from five sources (Stonevaults, DungeonZ and its
  Desert Dungeon addon, Dungeon Now Loading, Mo' Structures): only pieces that are rooms, hallways or stairs of a
  dungeon, with a connector, at most 32 blocks per axis, and no copy of a vanilla template, and only what Matěj's
  gallery review kept. The plainest sets are dressed on import (`rooms/dress.py`): mossy, cracked and gravel variants
  on surfaces with too few materials, vines, cobwebs and barrels, more the plainer the room. Barrels form patterns
  ([ADR 0036](decisions/0036-room-lights-and-decorations-form-patterns.md), RLM-262): on the room's main floor
  against its outer walls (a full block with no air behind it, so never on or beside a throne or pillar inside the
  room), never in a passage one block wide or where they would split the floor, as a corner barrel in a hallway, a
  pair in a corner, mirrored corners or pairs, or a pair or row in a wall's middle; a room no pattern fits gets
  none. Half the added barrels lie on their side (RLM-410, the same playtest: "on their side 50% / upright 50%,
  with the lid facing the room, not the wall"), the lid towards a cell a player reaches: away from an outer wall the
  barrel stands against, so a corner barrel faces either of its two open sides and a barrel of a pair never its
  neighbour; the rest stand upright. Each barrel draws for itself (a hash of the room's path and its position), so
  the patterns, the places and every other choice of the dressing stayed as they were. ADR 0036 decides where
  barrels stand and says nothing about how they face, so the facing needs no amending ADR. Both dressed sources
  were imported again for it ([art/rooms](../art/rooms/README.md#importing-a-source-again)): 17 of their 42 added
  barrels lie. Since Matěj's playtest of 2026-10-24 (RLM-364) the dressing changes nothing within a block of a room's
  mechanisms (redstone, levers, buttons, pressure plates, pistons, dispensers, tripwires, TNT, doors and the like,
  their own blocks included), where a cobweb had stopped a lock's TNT, and decorates only the air a player reaches from
  the room's doorways, so nothing goes inside a redstone build, and a room seen through bars, like Stonevaults' throne
  room, gets nothing. A source's `lever_hints` marks the levers a combination lock wants on: under each lever on a wall
  whose block has a redstone torch behind it, the floor block becomes the given stairs, tall half towards the room, so
  a notch runs along the wall under it (Stonevaults' `combination_lock`, stone brick stairs). A source's rules can
  also `place` a box of blocks into a room after the dressing: Stonevaults' `lobby_01`,
  where a drop down the entrance shaft always lands (the entrance and the stairway's fall rooms connect down only
  into each other and into it), gets a fall cushion set into its floor: waterlogged stone brick bottom slabs below
  its ceiling hole and a ring of waterlogged stairs one block past it, tall half outward and L-shaped in the
  corners, where a player who holds a direction drifts off the shaft's wall, so a fall of any height into it deals
  no damage (RLM-276). On import, jigsaws
  inside a room (props, mobs, sub-pieces the source pulls in) become the block they leave behind, every connector
  is named `realmforge:door` (sides) or `realmforge:shaft` (up, down) with the pool `minecraft:empty`, marker blocks
  the source's processors replace at generation (red wool for rock, stained glass for legs) become what those
  processors make of them, since our dungeons place templates without
  them, a source's own loot tables are dropped (the dungeon gives every chest and barrel its own table when it
  builds the room, RLM-290, [15.5](#155-instances)), only decorative entities stay,
  and the sidecar gets draft slot tags from its connectors and its name
  ([content/README](../content/README.md)). Each source has its own folder, `content/rooms/third_party/<source>/`,
  with its `LICENSE` and a `NOTICE`, except Dungeon Now Loading and Mo' Structures, which carry none
  ([ADR 0067](decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md): the rooms are All Rights
  Reserved like the rest of the mod, and the root `LICENSE` credits every source). The folder is not a pool, so the
  sidecars name the pools. The jar keeps the folder and carries the notices under `META-INF/third_party/<source>/`:
  `rf gen` copies them for every source with a room there. Vanilla templates are referenced by id, never
  copied.
- **Hand-built rooms** stay possible: built with structure blocks and saved as NBT with a sidecar like any other,
  or exported as a schematic and taken in by `rf rooms import --ours`, which marks the sidecar's `source` as ours.
  Validation keeps every other imported room in `third_party/<source>/`, where its notices are required.
- **Review:** the room gallery (A4e, `rf rooms gallery`) renders rooms headless through nucleation, with the client
  jar's models and textures read at runtime; Matěj keeps or rejects them in batches. Every data marker shows with
  its label, drawn in its label's colour (also above a cutaway's cut) and listed on the room's card under a legend,
  because where a room puts its markers is reviewed like its blocks
  ([ADR 0035](decisions/0035-room-galleries-show-every-marker-with-its-label.md)). `rf rooms review` records the
  decisions in a `review.yaml` in the reviewed folder: rejected imports are dropped. A reject decision stays after
  its room is dropped, and `rf rooms import` skips the rooms a review rejects, so importing the source again does
  not bring them back. Generated rooms are reviewed as candidates: `rf rooms candidates` builds the next seeds of
  each spec that no review decided on into `.cache/rooms/candidates/<spec>/seed_<n>.nbt`, and `rf rooms review`
  on that folder freezes the decisions into the specs (a kept seed joins `seeds`, a rejected one
  `rejected_seeds`, so the next candidates are new). With `--kept` it builds the kept seeds too, and refuses a kept
  seed a generator change broke instead of stopping, so its reject still reaches the spec (RLM-263). Folders inside
  the generated directories are not reviewed:
  `rf gen` would delete their `review.yaml`.
- **Set pieces** (RLM-280, RLM-281, [design](design/set-pieces.md),
  [ADR 0050](decisions/0050-set-pieces-hand-built-nbt-placed-at-dungeon-generation.md)): small hand-built dressing
  that the dungeon fits into rooms, `content/set_pieces/<id>.nbt` with a fit rule `<id>.yaml`
  (`schema/set_piece.py`): the mask in Matěj's notation (`W` wall, `.` the piece, `_` clearance, `?` anything; the
  first row the wall side, north), `height` (1 to 3), `builds_walls`, `walls` (theme roles, `wall` for the walls'
  base, body, patches and cornice, or block ids), `tags`, `roles` (default hallway and combat), `weight` and
  `variants` (`mirror`, `chance`, `swaps`). The template is built as the mask shows it and holds the piece's cells
  only; validation checks its size, cells, ids and that it holds no connector, marker, spawner, redstone, fluid,
  locked-looking door or container loot table. `rf gen` writes it normalized as `realmforge:set_pieces/<id>` and its
  variants as data into the dungeon type entries that place it (each block that varies: a chance block becomes air,
  a swap its state; [ADR 0078](decisions/0078-a-set-pieces-variants-are-data-drawn-with-the-layout.md)).
  **The matcher** (`rooms/set_pieces.py`) finds, for every pooled room, the spots of
  the pieces that reach its role: the mask turned four ways and mirrored (`StructureTemplate#transform`), on a floor
  block (no barrier), with air up to the piece's height, wall behind and beside where the mask says (a generated
  room's wall by its theme's roles, an imported room's any full block, never a barrier), clearance a player stands
  on and no other spot takes, two blocks or more from every connector and out of the whole opening of a wider doorway, clear of the room's entities, one block from
  every `mob` marker and off a generated room's paths from its doorways to its middle; with every spot filled, no
  doorway loses a doorway it reached, every clearance cell stays reachable, and no lit cell turns dark (a piece is
  solid up to its height and lights nothing). Spots come in patterns (ADR 0036): four that the room's mirrors map
  onto each other, a pair (one mirror or a half turn) or one centred on a mirror, bigger fits and patterns first,
  never overlapping; a mirrored spot of a mask that mirroring changes takes only pieces that may be mirrored, and
  a pattern with a spot at one of the room's `openings` is left out of the entry (the blocks an opening clears read
  as wall, and a piece there would stand at the hole a run opens to a hidden spawner, RLM-412). The
  entry of a dungeon type that places set pieces carries them ([15.2](#152-dungeon-types)) with its density (by
  default a hallway at most one pattern, a combat room one or two; treasure, boss and entrance rooms only for pieces
  that name the role), and the room cache keeps a room's patterns per set of fits. `uv run rf set-pieces report` counts the spots of the
  workshop jig's masks in every room, as the design's mask report did (`--game` adds the light check and the paths);
  the room gallery outlines each pattern and renders the room with a piece in each. **The workshop:**
  `/qa setpiece jig <mask> [<wall block>]` (QA mod, `qa/setpiece/SetPieceJig`) builds the frame for one of the
  report's masks north of the player, with a structure block in Save mode boxed to the piece's cells and named
  `realmforge_qa:set_piece/<mask>_<token>` (a random token, so no two jigs share a save), and
  `uv run rf set-pieces import <save> --id <id>` (or `--from-world <world>`)
  brings the save into `content/set_pieces/` with a drafted fit rule ([tools/README](../tools/README.md#set-pieces)).
  `ContentSetPieceGameTests` loads every piece; `SetPieceJigGameTests` runs the jig.
  **Placing them** (RLM-282, `dungeon/plan/SetPieces`, `dungeon/instance/PiecePlacement`): a dungeon type that names
  `set_pieces` places the pieces of its tags. When a run is planned, each room draws how many of its patterns it
  fills from the density of its role (a chance table like the containers'; by default a hallway none or one, a combat
  room one or two), picks those patterns at random, and fills each with one piece on every spot, picked by weight
  among the pieces that fit it, mirrored where the spot is and the piece allows it, or leaves the pattern empty. A
  piece's variants are drawn once per pattern, so the pieces of a pattern look alike
  ([ADR 0078](decisions/0078-a-set-pieces-variants-are-data-drawn-with-the-layout.md): the entry lists each block that
  varies, and the draw becomes swaps of the placement). The spot's `pos` is the lowest corner of the piece's turned
  and mirrored box in the room's template; vanilla places a template from its origin corner, mirrored and then turned
  about it, so `SetPieces#place` moves the origin back by where that corner ends up and adds the room's own turn
  (`StructureTemplate#transform` for both, the builder's math, checked in JUnit against every turn and mirror). The
  builder places a room's pieces with the room, in each chunk slice the part of every piece that lies in it
  (a piece stands inside its room's box, which `InstanceManager#open` checks, so cleanup clears it with the room),
  with its entities, its swaps and its containers as loot containers of the type's default table; a piece keeps the
  block shapes it was saved with, like a room. The theme's processors join with the themes (W6). A room whose sidecar
  says `set_pieces: false` gets none: Stonevaults' `jail` holds exactly its one chest and one barrel (Matěj,
  2026-10-25). The test dungeon places the test piece, a barrel that is a loot container, at a density far below the
  default (none in corridors, a pattern in one combat room of five: about five pieces a run), since set-piece
  containers come on top of the rooms' chance tables. `SetPiecesTest` (JUnit) checks the placement math, the draw
  and the generated entry; `DungeonSetPieceGameTests` checks over seeds that patterns are filled as a whole and that
  a seed repeats, and in a built dungeon that each piece stands as drawn with its back to a wall, its container a
  loot container, and that no doorway loses a doorway it reached.
- **Validation:** size limits (48 blocks per axis, a structure block's maximum), connectors on the room's boundary
  facing out, known markers, only blocks the themes can swap and only ids inside the ID universe (an imported
  room's own blocks are remapped, and a container's loot table must exist), and `LICENSE` and `NOTICE` next to
  third-party rooms, except the two sources that carry none (`COPYING` next to a new LGPL-3.0 source's). `rooms/check.py` checks the size, the data version, the
  ids, the loot tables, the connectors, each jigsaw's pool, which must be a vanilla template pool or a room
  pool some sidecar lists (it becomes a template pool for world structures, v0.2.0), and the data markers: every
  structure block is one, in data mode, naming a marker of [15.3](#153-generation-pure-first-then-minecraft), with one
  entrance marker at most. A room in a dungeon type's pool also holds no fluid (water, lava, a waterlogged block,
  kelp or seagrass) that can reach its sides or floor: a fluid flows down and sideways, and from there out of the
  room's box, past what cleanup clears ([15.5](#155-instances)). `fluid_edges` follows each fluid down and sideways
  through every cell a flowing fluid can enter (`FlowingFluid#canHoldFluid`), so a fluid beside a floor hole or a
  wall gap fails too, but not down out of a waterlogged bottom slab or bottom-half stair, whose whole underside holds
  the water (a fall cushion set into the floor layer, RLM-276), nor out of lava laid over a glass ceiling in a rim of
  full blocks (the egg room, RLM-361); leaving through a connector is fine, as the next room
  continues there (RLM-217), but only
  through the connector's own face: a step down out of a side connector in the floor layer, or sideways out of one
  on an edge, leaves beside the next room and fails (RLM-255). Python knows
  only block names, so a cell stops the fluid only when it surely does: a waterloggable block (it takes water only
  as a source), a door, a sign, a ladder, sugar cane, a portal, or a full block in `SOLID_BLOCKS` (a name or an
  ending such as `_bricks`). Anything else lets it through, an unknown block and a missing cell included; a room that
  fails on a solid block the list lacks gets the block added. A fluid on the roof of a closed room stays inside. A
  pooled room holds an entrance marker only if it is an entrance (`validate.py`). Thirteen imported rooms have fluids
  that can flow out and are in no pool. Generated rooms are also checked by `rooms/walk.py`: every connector's
  doorway has three blocks of headroom over a floor, every connector can be walked to from every other (steps of
  one block at most, three blocks of headroom all the way, no parkour), and no cell where a mob could spawn (a
  block below, two passable cells) is without block light, since the instances' dimension type lets monsters
  spawn only at block light 0. Light spreads one level less per step through passable cells; a stair or slab
  counts as blocking it, so the check errs on the dark side. A generated room also holds only its theme's blocks,
  air, jigsaws and markers. Validation checks every theme's blocks against the ID universe and against what their
  role needs (a full solid block, stairs, a slab, a wall torch, a lantern, and for a hallway's dressing a cobweb, a
  vine and a barrel: the blocks the walk check walks through and a dungeon's container tables count), and keeps
  `content/rooms/generated/` free for the generated rooms. Imported rooms are not held to the theme blocks yet: W4's themes decide how they
  are swapped. In the game, `ContentRoomGameTests` (QA mod) loads every room through
  the structure manager, which upgrades an imported room from its data version, and compares its size, jigsaws and
  air blocks with `GeneratedRoomExpectations`, and checks that every structure block in it is a data marker the
  builder knows.
- **Designed rooms** (RLM-781): `art/rooms/<dungeon>/<room>.py` builds a room with the room kit
  (`tools/realmforge_tools/rooms/kit/`), and `rf rooms build` writes its template and a `.json` (its cameras, the
  cut of the view from above, where players are not meant to walk, its spawners' first waves, and what a run draws its
  chests and barrels from when the room has chance tables of its own) beside it
  ([tools/README](../tools/README.md#the-room-kit)). A room whose script calls
  `Room.content` is in the game: the build also writes its template and its sidecar into `content/rooms/<dungeon>/`
  (RLM-825), as for the rooms of Prisoner's Kingdom, the catacombs and the stone arena, which are in no pool yet. The kit checks
  them more strictly than the rooms above: at most 48 blocks per axis, a closed shell but for the doorways, only
  vanilla's blocks and ours, no TNT, lava or dispensers, every floor lit and every floor reachable from the doorway
  unless the script names it as out of reach, and `rooms/check.py`'s rules. A spawner of the kit (RLM-819) carries
  `custom_spawn_rules` for any light, without which a monster's own rules keep it empty in a lit room, and must bring
  two mobs or more in its first wave on average, a number the kit works out from the room and the mob's size
  (`kit/spawners.py`) and `RoomKitGameTests` measures; every chest and barrel can be opened from its front, on a shelf up to three blocks above the player's feet. In the QA mod, `qa/room/QaRooms` shows one in the instance dimension far off the plots, with
  stand-ins for its markers, and saves it from there. A stand-in chest faces the middle of its room, by the rule of a
  run's chests at markers (`dungeon/instance/ChestFacing`, RLM-789, RLM-736): the open side that leads most towards the
  middle, with its back to the wall behind it. A template is placed without block updates, so the kit works out the
  states of stairs, walls, fences and panes itself (`rooms/block_states.py`); `RoomKitGameTests` compares them with the
  game's own for every room.
  **Templates** (RLM-816, [ADR 0091](decisions/0091-our-dungeons-rooms-come-from-shared-templates-with-a-look-each.md)):
  dungeons share shapes. A script in `art/rooms/templates/` builds one from the roles of a `Look` (`kit/look.py`), a
  dungeon's look in `art/rooms/<dungeon>/_look.py` names the block of each role, and the dungeon's room adds its own
  things on the template's spots. The game never sees a template or a look: each finished room is a file of its own. Their
  doorways may be 3 to 9 wide and 3 to 6 high; a doorway's jigsaw carries the size in its name and target
  (`realmforge:door_5x4`, `rooms/connectors.py`), so only doorways of one size join, and plain `realmforge:door` stays
  the 3 x 3 one of every other room. A dungeon type names the one size its pool's doorways have (`layout.door`,
  [15.2](#152-dungeon-types), RLM-823). In a template's preview `spot_chest`, `spot_barrel`, `spot_spawner` and `spot_prop` mark its spots, which
  `QaRooms` shows as a chest, a barrel, an empty spawner and a pot; no other room may hold them.
  **By hand:** Matěj changes a room in the game, `/qa room save` writes it to the world's folder (after a
  restart only while the room's file is still the one it was shown from, `ShownRoom`'s digest) and `rf rooms adopt`
  takes it in: its file counts from then on, also in `content/rooms/`, whose sidecar is then edited by hand, and the
  script is marked `RETIRED`. Only `out_of_reach` in its `.json` is edited by hand from then on.

### 15.5 Instances

Spike 3 built this and measured it; the numbers and the reasons are in
[ADR 0019](decisions/0019-dungeon-instances-in-plots.md), and W4b's changes to it in
[ADR 0031](decisions/0031-instance-builder-background-chunks-and-shared-budget.md). Code: `dungeon/DungeonFeature`,
`dungeon/DungeonAttachments` and `dungeon/instance/`.

- `InstanceManager` keeps a `SavedData` (`realmforge_instances`) in the instance dimension
  (`DimensionDataStorage#computeIfAbsent`): a grid of plots 1,024 blocks apart (`PlotGrid`; Compact Machines uses the
  same spacing), filled row by row, each plot's rooms within 256 blocks of its origin at y 64. Each plot has its
  state (building, ready, active, completed, closing, free), layout (its rooms and the block an arriving player looks
  at), its data markers, where players arrive, the boxes of its rooms and of blocks still to clear, its work
  progress, its party, the chunks it holds, and its run's level (RLM-459: its dungeon type's base raised to the
  party's highest level when it opened, held for the run, [14.1](#141-mob-levels)). The party is a list of players: solo in M2 (decision D8), parties
  later (RLM-68) without a data migration. Each player's run and return point live in the player's
  `realmforge:instance` attachment ([7](#7-player-state)), with the game mode entering took from them (W4c).
- **Entry:** a dungeon portal opened with a dungeon key (W4d, D8; below) → allocate a plot
  (`InstanceManager#open`: the rooms' boxes and data markers from their templates, lowest free plot first) → load
  its chunks in the background, then hold them → build over ticks → find where players arrive → teleport the online
  party members there (`ServerPlayer#teleportTo(ServerLevel, x, y, z, yaw, pitch)`), looking at the layout's way on:
  the entrance's connector to the next room of the main path (`InstanceLayout#lookAt`). Players arrive at the
  entrance room's entrance marker; without one, `SpawnFinder` takes the spot nearest the middle of the entrance room
  where a player stands on a sturdy floor with two free blocks (no collision, no fluid), the lowest of equally near
  ones, and the middle of its roof when there is none. A run opened through a portal does not move anyone: its owner
  enters through the portal once it is built. `/qa dungeon enter <type> [<seed>]` builds a planned dungeon and moves
  you in when it stands, without a portal or a timer, at the type's level raised to yours (its message names it);
  `/qa instance enter` builds the spike test rooms in a row, which have no level.
- **The run's biome** (RLM-409): every run lives in the one instance dimension, whose generator fills it with
  `minecraft:the_void`, so the run's rooms get their dungeon type's biome instead. `rf gen` writes a biome per
  dungeon type, `realmforge:dungeon_<id>` (`generate/instance_biomes.py`: the void's settings without its spawn
  platform, its name the type's `name`), and the plot remembers the type it was planned from (a portal's, or the one
  `/qa dungeon build` and `enter` name; a QA test layout has none). When the rooms stand, `InstanceBiomes` sets the
  type's biome in every 4 x 4 x 4 biome cell within 2 blocks of a room (vanilla's lookup at a block reads a cell up to
  2 blocks away, `BiomeManager#getBiome`, so a player beside a wall still reads it), as `/fillbiome` does, and sends
  the chunks' biomes to the players who see them; each slice cleanup clears gets the void back (the margin is 4), so
  a released plot stands in the void again. Xaero's Minimap shows the biome's name (`biome.realmforge.dungeon_<id>`)
  as the biome, and Xaero's Minimap and World Map show a dimension only by its id (`realmforge:instances`), as
  neither reads a name for it.
- **The arrival title** (RLM-409, `client/hud/InstanceArrivalTitle`): when the client has loaded the instance
  dimension (`ClientPacketListener#hasClientLoaded` turns true when the loading screen closes, and false again at
  every dimension change and respawn), and the player stands in a run's biome, the client shows the biome's name as a
  vanilla title, "Realmforge Instance" under it, for 3.5 seconds. Traveler's Titles' biome title cannot do it: it
  looks at the end of `LocalPlayer#tick`, which runs while the loading screen still covers the game and a dungeon's
  blocks keep it up longer than the title lasts, and it empties its list of recent biomes only from
  `Entity#teleportCrossDimension`, which a player never takes (`ServerPlayer#teleport`), so a second run shows
  nothing. The pack therefore keeps the dungeon biomes on its biome blacklist (a pytest checks every type's) and the
  instance dimension on its dimension blacklist, so the arrival title is the only one. `InstanceGameTests` checks the
  biome inside the rooms, beside a wall and beyond, after a build and after the release, and `PlotTest` that the type
  is saved.
- **The dungeon portal** (W4d, RLM-181; Matěj's decision of 2026-10-11 in RLM-34): a craftable, reusable block
  (`content/blocks/dungeon_portal.yaml`, kind `dungeon_portal`; code in `dungeon/portal/`). A dungeon type's key used
  on it (`DungeonPortals#useKey`) plans a layout of that type from a new seed and opens a run for the player who used
  it, alone (D8): `InstanceManager#openPortal` takes a plot as above and records on the plot its run id (unique in the
  world, so a later run in the same plot is never taken for it), the portal (`PortalLink`: the type and the block's
  position), the game time it closes at, the type's `open_minutes` from now, and the run's level, the type's `level`
  raised to the player's. The key is used up only once the run
  is open: inside a dungeon, on a portal already open, for a player who already has a run, or when the type has no
  layout that fits a plot, the player keeps it and is told why. The portal's block entity
  (`DungeonPortalBlockEntity`) remembers the plot and run id; the block is lit (`open=true`) while that run is being
  built or playable, checks once a second whether it still is, and goes dark when it is not. The portal used without
  a key takes the player who opened it in once the run is built (the builder tells them it is open); anyone else, or
  the owner while it is still being built, is told so. The block cannot be broken while open (`getDestroyProgress`
  is 0, and `BreakBlockEvent` is cancelled for creative players too) and explosions leave it; no portal is placed
  (`getStateForPlacement` returns null) or opened inside the instance dimension. Recipes have placeholder costs
  until balance. A run whose build fails (a unit throws, above) gives its key back: at once to a player online, at
  their next login otherwise (the manager's saved `refunds`).
- **The timer:** every run opened through a portal closes at its saved game time
  (`InstanceManager#runTimers`, each tick before the builder runs): its party reads "5 minutes until the
  instance closes." 5, 3 and 1 minutes and 30 seconds before and every second from 10 down to 1 (`PortalTimer`,
  RLM-744), then "The instance has been closed.", for a player inside with "You will be teleported...", and the run is
  released:
  every player inside goes back to their return point, which is where they stood at the portal when they entered,
  and the plot is cleared and freed, items left inside included. `/qa instance timer <seconds>` sets your run to close
  that many seconds from now. `DungeonPortalGameTests` open a portal with a key and enter it (a stranger can neither
  enter nor break it, and it takes no second key), let the timer send the player back and free the plot, leave by
  `/instance leave` and by the exit, complete a run with 1 minute left (10 minutes from then), give a key back after
  a failed build, and refuse a portal inside a dungeon; JUnit checks the warnings' times (`PortalTimerTest`) and the
  plot's saved run, portal and timer (`PlotTest`).
- **Room templates load when the server starts** and after a reload, which empties the structure manager's cache
  (`ServerStartedEvent`, `OnDatapackSyncEvent` without a player): every room of every dungeon type, so no run waits
  for a template to load and upgrade from its data version (up to 54 ms each in spike 3). A reload posts its sync
  event inside its server task before it empties the cache (`MinecraftServer#reloadResources`), so that loading is
  queued behind the task (`InstanceManager#preloadAfterReload`).
- **Building over ticks:** placing a room and clearing a box are cut into units of one chunk column each (`PlotWork`;
  placing uses `StructurePlaceSettings#setBoundingBox`, known shapes and update flag 2 like structure blocks, and
  `JigsawReplacementProcessor`, so every connector becomes its final state as in vanilla's jigsaw structures). **A
  room's containers** follow its dungeon's chance tables (RLM-365, [15.2](#152-dungeon-types),
  [design](design/container-loot.md#how-many-containers-a-room-keeps)): `DungeonPlan#toInstanceLayout` draws, room by
  room from the layout's seed (salted apart from the planner's draws), a count per kind from the room's table, at most
  as many as it holds, keeps that many candidates at random (`plan/RoomContainers#draw`) and gives the plot's
  `RoomPlacement` a swap for each other one: the block it leaves behind, which `BlockSwapProcessor` places instead
  of the container and its data. **A container with loot is Lootr's** (RLM-288,
  [ADR 0041](decisions/0041-dungeon-containers-hold-loot-through-lootr.md)): `loot/LootContainers#place` sets
  Lootr's own chest, trapped chest or barrel (`lootr:chest`, `lootr:trapped_chest`, `lootr:barrel`, looked up by id,
  so the core mod names no class of Lootr's) in the vanilla block's place, with the properties the two share and as
  a single chest, and gives it the loot table; Lootr then rolls the table once for every player who opens it, with
  that player as the loot context's `THIS_ENTITY` and their luck (`DefaultLootFiller`, read in Lootr 1.23.38.123's
  jar). Lootr also takes over a vanilla container that has a loot table by itself, a world structure's or one saved
  in a template, but only once the container's chunk and the 24 around it are fully loaded
  (`BlockEntityTicker$Entry#getChunkLoadStatus`); until then a player who opens it gets vanilla's one roll for
  everybody, and a dungeon is built before anyone stands in it, so the builder does not wait for that. A container
  without a loot table stays vanilla's, and so does everything without Lootr (the lean dev client). `LootrGameTests`
  checks all three; the tables themselves are RLM-289's. **Every chest and barrel of a run is such a container**
  (RLM-290): a room's entry names the loot table of its containers (its type's `container_loot` for its role,
  [15.2](#152-dungeon-types)), the plan hands it on in the `RoomPlacement`, and `LootContainerProcessor`, a structure
  processor that runs after the swaps, turns each chest, trapped chest and barrel being placed into Lootr's twin
  (`LootContainers#perPlayer`) and writes the table into its data, which `StructureTemplate#placeInWorld` loads into
  the block entity with a seed (Lootr's block entities read vanilla's `LootTable` key). It covers the imported rooms'
  chests and barrels, the import dressing's barrels, the generated corridors' barrel and the containers of set
  pieces, which get the type's default table; a container that names a table of its own keeps it. Validation
  refuses a type whose rooms or pieces hold a container without a table, so none of a run stands empty.
  `DungeonLootContainerGameTests` builds an imported room and opens its chest and its barrel as two players, and
  checks that no container of a whole built layout stays vanilla's or names another table than its room's.
  **A `chest` marker's chest** (RLM-736) is one of the room's candidates, so the same draw decides whether the run
  keeps it. The template holds a structure block there, which placing leaves out, so the cell is air until the build
  ends. Then `InstanceBuilder#placeChests` sets Lootr's chest with the room's table at every marker the plot kept,
  before the spot where players arrive is looked for, and turns them all towards the middle of their room
  (`ChestFacing`: the open side that leads most there, with its back to the wall behind it): a facing depends on the
  blocks round the chest, which must stand first. A room without a table gets no chest, and validation refuses a type
  with such a room. `ChestMarkerGameTests` builds the generated treasure rooms in every rotation, twice from one seed.
  **The reward chest** (RLM-744) is the one at the `reward` marker of the room that ends the run. The layout carries
  that room, its role and its dungeon type's reward table (`InstanceLayout.Ending`, saved with the plot):
  `RoomContainers#draw` always keeps the chest there, as one of the count it drew, and `placeChests` gives it the reward
  table instead of the room's, so every player finds the reward and treasure loot in it (Lootr's contents per player).
  At a `reward` marker anywhere else, and in a type without a reward, stands a chest like the room's others.
  **A room's openings** (RLM-412, [design](design/instance-block-rules.md#7-hidden-spawners))
  are drawn the same way from their own salt: `DungeonPlan#wayIn` names the connector each room is entered through
  (the one it hangs off the room before it by, the first link that reaches it from an earlier room), and
  `plan/RoomOpenings#draw` picks one listed side at random that is not that connector's side (any side for a room
  entered from above or below) and swaps its blocks for air, so a hidden spawner shows to the left, the right or
  across the room. The swaps are saved with the plot's layout, so a restart builds the same room. A room's
  entities (item frames with their items, paintings) are placed with it: a unit places those whose block lies in its
  column (`StructureTemplate#placeInWorld` with entities on adds only what is inside the box it places), so each comes
  once, with the block it hangs at moved to where the room puts it (`AttachedEntityProcessor`, through NeoForge's
  entity hook of a structure processor: a template keeps it as it was where it was saved, and vanilla logs an invalid
  position before moving the entity into place) and made invulnerable (Adventure mode protects blocks, not these
  entities: a hit or an arrow popped a frame's flower out and broke it, so the lock could no longer be solved; a frame
  still turns its item, and a creative player still breaks it). They stay vanilla's frames: Lootr turns every item
  frame a structure template places into its own, which hands each player the item, and the pack's config switches
  that off (`convert_structure_item_frames`, [pack README](../pack/README.md#configuration), RLM-288). The plot's
  chunks are held non-ticking, so none
  falls or wanders before players arrive (RLM-362: `item_combination_lock` had come without the item frames its lock
  reads). The
  builder runs in `LevelTickEvent.Post` of
  the instance level, so its time shows in the server's tick time. Each tick, every plot being built runs one unit
  whatever the budget, then the rest of 5 ms goes round the plots with work one unit at a time, starting after the plot
  served last; some unit always runs. Plots opened together build side by side, and clearing a closed plot never holds
  back a run's build. The unit list is a pure function of the saved plot, so a restart resumes at the saved step, and a
  unit whose chunk is still loading waits for a later tick instead of loading it on the main thread; one that places
  rooms or removes entities also waits for the chunk's entities (below, "Chunk loading"). A unit that throws
  (a room template that no longer resolves after a restart) releases a plot being built and is skipped by a closing one,
  and is logged, instead of failing the tick on every start. A test dungeon layout of 93 placements (RLM-363;
  `DungeonPlanGameTests` logs its `BuildReport`) took 198 units in 151 ticks, about 7.5 seconds at 20 ticks a second,
  and 131 ms of work: 0.6 ms per room at the median, 1.4 ms on average, 14 ms at worst, the longest unit 13 ms.
- **Chunk loading:** from opening until it is free, every chunk a plot touches (its rooms with the cleanup margin)
  is held by the NeoForge `TicketController` `realmforge:instance_plots` (registered in
  `RegisterTicketControllersEvent`, owner: the plot's origin, non-ticking). Its tickets survive restarts; its
  validation callback drops the tickets of plots that are free or unknown when the level loads.
  `TicketController#forceChunk` loads a chunk that is not loaded yet on the main thread (spike 3: 2-80 ms per plot,
  and 0.3-1 s the first time a plot cell is used, as vanilla generates and saves the neighbours of a forced chunk
  too, 3-4 MB per cell). So a plot first asks for its chunks with a background ticket of our own
  (`realmforge:instance_loading`: loading only, renewed every tick until the chunk has loaded and gone 20 ticks
  later, not saved), and the controller holds each chunk only once it has loaded, its entities included
  (`ServerLevel#areEntitiesLoaded`: the entity manager makes a chunk's entity sections accessible after its blocks, and a
  room's item frames placed before that stay hidden from every entity query, RLM-483). A build finishes, and its plot
  becomes playable, only once the plot holds every chunk it wants (RLM-651): a unit waits for the chunks it places in,
  but none places in a chunk that only the margin around the rooms reaches (the column west of a start room whose wall
  stands on the origin's chunk border), and its entities can load a tick or more after the last unit ran, above all
  in a cell that was just freed and taken again. After a restart, a plot asks again
  for the chunks it does not hold, and a build released before any of its units ran loads none. The GameTest server
  runs its ticks back to back, hundreds a second while little runs, so the background loading of a new plot cell
  (seconds) would outlast the tests' tick timeouts; there the QA mod loads the chunks plots wait for before each tick
  and waits for their entities too (`GameTestChunkLoads`). The entities are read by an IO thread, which opens a region
  file for a cell's first read, in real time that no tick waits for: on a busy disk 600 ticks passed within a second
  or two of one read, and whichever test waited for a plot timed out with it still building (RLM-677). The wait pumps
  the instance dimension's chunk tasks and the entity manager's pending loads, as vanilla's
  `ServerLevel#waitForEntities` does, for at most 30 s of real time a tick, after which it logs an error and never
  waits for those chunks again; it reads the entity manager itself, so a chunk a test holds back
  ([19.3](#193-mixins-and-access-transformers)) still reads as not loaded to the plots.
- **Completion:** a run whose goal is done is `completed` (`InstanceManager#complete`, the entry point for the treasury
  and the boss's lair below and for `/qa instance complete`): its players stay until
  they leave or the plot closes, which is now 10 minutes from then, however much time was left (`PortalTimer
  #COMPLETED_TICKS`), and they read "You completed the instance and will be automatically teleported out in 10 minutes.
  Use '/instance leave' to exit immediately." For each party member online it counts in the statistic
  `realmforge:dungeons_completed` and fires `realmforge:dungeon_completed` with the run's dungeon type, which quests
  read ([16](#16-progression-and-quests)). **A run that ends in a treasury** (`ending: treasure`) is completed when a
  player of its party opens a chest or barrel there (Matěj, 2026-12-28, RLM-730, RLM-744): any container inside the box
  of the room that ends the run, not in the treasure rooms its branches may have. `DungeonFeature` listens to
  NeoForge's `PlayerInteractEvent.RightClickBlock`, which fires before the container opens, and
  `InstanceManager#useContainer` decides; sneaking with something in hand opens nothing and completes nothing.
  `RewardChestGameTests` plays it as two party members and a stranger.
- **The boss's lair** (RLM-741): a run of a type with `ending: boss` is completed by the death of its boss. The plan
  hands the type's boss to the layout (`InstanceLayout.Ending#boss`, a `LairBoss`), and `dungeon/instance/BossLair` puts
  the lair's things in place once the rooms stand. With a `summon`, the Gatewright Altar stands at the `altar` marker
  (`content/blocks/gatewright_altar.yaml`, kind `boss_altar`: unbreakable, no recipe) and the boss's spot is empty. A
  party member of the active run who uses the type's item on it, from either hand, calls the boss
  (`InstanceManager#useAltar`): it appears at the `boss` marker in a burst of the floor's dust, looking at the altar, at
  the run's level, and never despawns. Without the item, outside a run or for a stranger the altar only says so in the
  action bar. **The item is kept, the altar is used up** (Matěj, 2026-12-28): the altar goes dark (`lit=false`) once it
  has called, and stays dark for the rest of the run, after the boss's death too. A boss that kills the whole party
  stays, resets as every boss does ([14.3](#143-bosses)) and waits for whoever comes back from the entrance; only the end
  of the run removes it, and another fight takes another run. `consume: true` uses up one item. Without a `summon`, the
  altar marker stays air and the boss stands in its lair from the start. The plot saves the boss's UUID (`Plot#boss`),
  which is what makes an altar spent, and `DungeonFeature` hands every death in the instance dimension
  (`LivingDeathEvent`, last, so a death something prevented does not count) to `InstanceManager#bossDied`, which
  completes the run of that boss alone. Loot and kill credit stay the boss framework's. On peaceful difficulty no boss
  comes, and the altar is not used up. `BossAltarGameTests` plays all of it in a QA lair with the test titan.
- **Rules inside: nobody edits the rooms** but for an allowlist (W4c, `dungeon/instance/InstanceRules`; the allowlist
  below). Survival players are switched to
  Adventure mode when they enter (creative operators keep theirs, and so do players in Adventure or spectator mode);
  their visit remembers survival, and leaving gives it back, unless something else changed the game mode since (an
  operator's `/gamemode`). Every way out restores it: `leave`, the respawn and teleport below, and the next login
  outside a live run, also after a crash. A login inside a live run switches a survival player to Adventure again,
  in case the server forces its default game mode.
  Vanilla then refuses every player edit, including buckets, flint and steel and tool edits such as stripping or
  tilling (`Player#mayUseItemAt`, `ItemStack#useOn`), and the client predicts the refusal, so there are no ghost
  blocks; doors, levers, chests and combat still work. Edits by anything else are stopped inside the instance
  dimension: entities placing blocks (`BlockEvent.EntityPlaceEvent`), fluids creating blocks
  (`BlockEvent.FluidPlaceBlockEvent`: its caller ignores cancelling and places the event's new state, so the guard
  sets that back to the block that was there), trampled farmland (`BlockEvent.FarmlandTrampleEvent`), mob griefing
  (`EntityMobGriefingEvent`) and explosions (the block list of `ExplosionEvent.Detonate`, which the explosion's fire
  uses too, and its entity list, which keeps no item frame, painting or other placed object, as its push alone breaks
  a frame; it still hurts and pushes players and mobs). The one exception is a room whose sidecar lists
  `explosion_breaks`
  (RLM-257): the plan hands the list to each `RoomPlacement`, the plot saves it with its layout, and the guard keeps
  an affected block only when it lies in such a room's box and is on that room's list (`Plot#explosionBreaks`), so
  Stonevaults' combination lock blows its way open and nothing else breaks; the cleanup restores the room anyway.
  `DungeonRoomGameTests` explodes TNT in that room and in a copy without the list. **Players break an allowlist**
  (RLM-412, [ADR 0056](decisions/0056-players-break-an-allowlist-of-blocks-in-instances.md),
  [design](design/instance-block-rules.md)): spawners, cobwebs and vines, the block tag
  `realmforge:breakable_in_instances` in the core mod's resources (`data/realmforge/tags/block/`), by hand or with any
  item, at vanilla's speed; iron bars stay off it, so the throne room stays behind its bars (Matěj, 2026-10-28).
  Adventure mode refuses a break in `Player#blockActionRestricted`, on the server and in the client's prediction, before
  `BreakBlockEvent`, so `mixin/PlayerBlockActionMixin` makes it return false for a player in Adventure mode inside the
  dimension when the block is in the tag (`InstanceRules#mayBreak`); the client knows its dimension and the synced
  tag, so it predicts the break. Nothing a player breaks inside the dimension drops an item (`BlockDropsEvent`'s
  drops are cleared; a spawner's experience stays), so cobwebs and vines are no string farm, even with shears; the
  blocks a room's `explosion_breaks` lets TNT break drop as in vanilla, since an explosion posts no such event. The
  block outline stays hidden on every block, as Adventure mode draws it only for an item with `can_break` or
  `can_place_on`; the cracks show while breaking. Adventure mode still lets an item with the `can_break` or `can_place_on` component (`DataComponents.CAN_BREAK`, `CAN_PLACE_ON`) edit
  matching blocks, and commands, data packs or other mods can hand out such items, so block breaks
  (`BreakBlockEvent`, posted on both sides, so the client predicts it) of blocks outside the allowlist and placements
  (`BlockEvent.EntityPlaceEvent`) by players who are not in creative mode are cancelled there too. Buckets get past
  both events: `BucketItem#use` (`MobBucketItem` included) checks
  `Level#mayInteract` (spawn protection, which covers only Overworld, and the world border) and
  `Player#mayUseItemAt`, which a matching `can_place_on` passes, then places or picks up the fluid with
  `Level#setBlock` and posts no block event, and `CommonHooks.onPlaceItemIntoWorld` captures no block snapshots for
  a `BucketItem`. So `PlayerInteractEvent.RightClickItem` is cancelled for a `BucketItem` used by a player who is
  not in creative mode inside the dimension. `BucketItem` has no `useOn`, so a bucket reaches `use` only through
  that event, and `RightClickBlock` stays alone: doors, levers and chests keep working with a bucket in hand. The
  event fires on the client too (`MultiPlayerGameMode#useItem`), so the same listener stops the client's
  prediction and no ghost fluid appears. `InstanceRulesGameTests` use a bucket (a plain one, and water, lava and
  empty buckets with `can_place_on` matching a room block, placing and picking up), flint and steel, an axe, a hoe, a
  tool with `can_break`, and place and break blocks inside an instance, and expect the room unchanged; break a
  spawner by hand, cobwebs with shears and a sword and a vine with shears inside one and find no drops, and the same
  spawner unbreakable outside the dimension; an explosion with fire, a fluid's block, a mob's placement and griefing,
  and trampling are checked inside and outside the dimension. A pytest keeps every spawner of the stone vault pool
  where a player reaches it from the room's doorways (`rooms/dress.py`'s `reach`).
- **Respawn at the entrance** (W4c, Matěj's decision of 2026-10-11): `PlayerRespawnPositionEvent` (posted by
  `PlayerList#respawn` before it makes the new player entity) moves a player who died in a playable run to its
  arrival spot, still inside and in the same run, looking along the way on; the visit is copied on death, and the
  respawned player keeps Adventure mode. Their bed or anchor stays their spawn point outside (vanilla still uses an
  anchor charge when the anchor was the original respawn target, as `findRespawnPositionAndUseSpawnBlock` runs before
  the event). A run released while its player lies dead does not move the body (`release` skips dead players, and so
  does their next login, RLM-258): the respawn takes them to their return point instead, which ends the visit.
  Leaving the End is no death and is left alone.
- **Also inside:** no natural spawns. **The way out** (W4d): the builder lays the Dungeon Exit
  (`content/blocks/dungeon_exit.yaml`, kind `dungeon_exit`: a plate one pixel high without collision) where players
  arrive and at every `exit` marker, where nothing stands, once the rooms stand (the test dungeon's ending room, the
  parrot treasury since the egg room keeps two chests, holds one in its open middle, RLM-363, RLM-361); using it leaves the run, as `/instance leave` does, the player
  command (`command/InstanceCommand`) that works at any time. Closing clears the exit with the rooms.
- **Leaving and disconnects:** leaving by command or exit, respawning outside the dimension (at the return point
  after the run was released, above; `PlayerEvent.PlayerRespawnEvent`) or being teleported out (`PlayerEvent.PlayerChangedDimensionEvent`) leaves the
  run; a run whose party is empty is released, built or still building. A party member who has not entered yet (the
  run is still being built, or built and waiting) can leave it too (`InstanceManager#leave`, `/instance leave`), and
  is never moved in; so the last player to leave a portal's run closes the portal. A disconnect keeps the run. On
  login (`PlayerEvent.PlayerLoggedInEvent`) a player inside the dimension stays if their run is still playable and is
  sent back to their return point otherwise, unless they lie dead: a run released while they lay dead leaves them for
  their respawn, which takes them to their return point (RLM-258), as the respawn above does. A player outside it
  drops out of a run they never entered (they disconnected while it was being built), unless a portal opened it:
  that run waits for them until its timer runs out. The portal's timer is the timeout for players who stay offline.
- **Cleanup and plot reuse: clear, then reuse** (spike 3). When a run is released, its blocks are cleared over the
  next ticks (containers emptied first so nothing drops, entities other than players removed), its rooms and 4 blocks
  around each (`PlotWork.MARGIN`) for what spreads past a wall while players are inside: fire, a vine, a creative
  operator's block beside a wall. Room validation keeps fluids from reaching the sides and floors of the
  rooms dungeons build ([15.4](#154-rooms)), so nothing flows further. Then its chunks are released and the plot becomes free for the next
  run; nobody waits for it. Overwriting on reuse doubled the next run's build time, and never reusing plots grew the
  world by 3 MB per run ([ADR 0019](decisions/0019-dungeon-instances-in-plots.md)); W4b removed both, and
  `/qa instance bench` measures clear then reuse.
- No dimensions are created at runtime (ADR 0012).

### 15.6 World structures (M2)

Moved from M4 to M2 on 2026-10-19 ([ADR 0044](decisions/0044-third-party-mods-by-milestone.md)). Other mods' world
structures come in M2's first step, v0.1.0: they are placed by realm through our data pack, Structurify and
Lithostitched processors (RLM-315, RLM-316). Our own dungeon types as world structures come in its second step, v0.2.0,
starting with Undervault's dwarf-like fortress (RLM-317,
[ADR 0086](decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)). The same dungeon type format with
`placement: world_structure`: the pipeline emits jigsaw `worldgen/structure`,
`structure_set`, `template_pool` and `processor_list` files. Vanilla 26.1.2 limits jigsaw to depth 20
(`JigsawStructure.MAX_DEPTH`) and 128 blocks from the start (`MAX_TOTAL_STRUCTURE_RANGE`); Lithostitched lifts the
depth limit.

**Our own names for places** (RLM-858, `content/structures/`, `generate/world_structures.py`). The structure mods may be
replaced later (Matěj, 2026-12-30, RLM-315), so nothing of ours names another mod's structure by its id. An entry gives
a place an id, a name for texts, its realm and the structures that are this place today, and the pipeline writes them as
the structure tag `realmforge:<id>`. A quest's place and structure tasks and a dimension's structure floors
([14.1](#141-mob-levels)) name `#realmforge:<id>`; a later replacement changes only the entry's list. A structure
belongs to one entry at most, so a place's name and floor stay unambiguous. Another mod's structure is
`"required": false` in the tag: the core mod also runs without the pack (the GameTest server, a lean dev client), where
a required entry that does not exist would drop the whole tag. The tickets that add structure mods add their places, and
`test_world_structures.py` fails for a structure of the pack that has no place, is not switched off by Structurify and
does not belong to the Nether or the End, so the Wayfarer's Compass misses none. A place also names its `group`, a group
of `content/structure_groups/`, and the client knows both as registry entries; the title in a list is the name without
its article (`schema/world_structure.py`, `title_of`).

### 15.7 The Wayfarer's Compass

RLM-319 (Matěj, 2026-10-23 and 2026-10-24): our own structure locator, in the spirit of Explorer's Compass and without
any of its code (CC BY-NC-SA). An item whose `use` is `find_places` (the tag `realmforge:use/find_places`) opens a
window; the player picks a place or the nearest of a whole group, and the needle points at it. The code is
`world/compass/`, its public API `WayfarersCompass`.

- **What can be found** (`CompassPlaces`): the places whose structures the dimension's own generator can place, read
  from its structure sets and its biomes. Nothing is listed by hand: a structure Structurify switches off is not in its
  set, and Undervault offers its fossil alone. A dimension without a place says so on the action bar.
- **The search** (`CompassSearches`): the nearest start within 10,000 blocks, in all searches together 5 ms of a server
  tick. Vanilla's `/locate` holds the server until it is done and understands only its own two placement types, so it
  never finds Dungeons Enhanced's places (Structure Gel's grid). `NearestScan` (pure, JUnit) hands out the chunks in
  which the wanted sets may start a structure, nearest first, whatever their spacings: per set a source, a grid with one
  chunk per cell for vanilla's random spread, every chunk for a placement type we do not know, and the list for
  concentric rings. Each chunk then gets vanilla's own check (`StructureManager#checkStructurePresence`) and, when that
  cannot rule it out, its structure starts. The height of a find is its first piece's, but the ground's for the pieces
  that vanilla sets onto the ground only as it places them (shipwrecks, ocean ruins, buried treasure, igloos, desert
  pyramids, jungle temples, witch huts). A player has one search at a time; leaving the dimension, dying or logging
  out ends it.
- **What the compass keeps** (`CompassTarget`, the data component `realmforge:compass_target`): the goal, the place found
  (a group's search finds one of many), its position and the last 64 finds of this goal, which "Find Another" passes
  over. The needle is vanilla's: the search also sets `minecraft:lodestone_tracker`, untracked, and the item model reads
  it. So two compasses in an inventory point at two places.
- **The client** sends `SearchPlace` and `ClearCompass` ([17.3](#173-first-payloads-m1)), and the server checks both: a
  compass in the inventory, a goal this dimension can hold. `client/screen/CompassScreen` filters by group and by what is
  typed (`CompassList`, pure: every word typed is in the place's or its group's title). `client/hud/CompassHud` shows the
  target, its distance and how far up or down it lies under the crosshair while the compass is in a hand, or the search
  that runs, and `client/tooltip/CompassTooltip` the target and its coordinates.
- **Where it comes from:** the player's first loot container ([13](#13-items-gear-and-loot)), or its recipe.
- **Checked:** `CompassGameTests` finds a place of every group in the GameTest server's `realmforge_qa:wilds`
  ([20](#20-tests-per-layer)) and Undervault's fossil; `REALMFORGE_QA_COMPASS_SHOTS` plays the window on a real client
  ([dev setup](dev-setup.md#33-in-wsl-quick-checks)).

## 16. Progression and quests

- `realmforge:chapter`: order and the level cap after completion. Content that a chapter unlocks (a dimension, a
  dungeon) names the chapter through the `chapter_completed` requirement.
- Quests stay in FTB Quests ([ADR 0006](decisions/0006-quests-ftb-quests-generated-from-data.md)) and connect only
  through its standard reward and task types. What the player sees is another matter: [the Journal](design/journal.md)
  and our quest tracker, both v0.2.0's, will read its client classes behind a guard
  ([ADR 0094](decisions/0094-the-journal-replaces-ftb-quests-window-and-reads-its-classes.md)). The connections:
  - **Quests → our mod:** the last quest of a chapter has an `AdvancementReward` that grants
    `realmforge:chapter/<id>` (an advancement whose only criterion is `minecraft:impossible`, so nothing else grants
    it). Leveling's `AdvancementProgressEvent` listener raises the level cap (C2, [10.2](#102-leveling)). Character XP rewards use a `CommandReward` that
    runs our operator command `/realmforge xp`, so the generator writes `permission_level: 2` (FTB Quests' default
    is 0). Nobody types the amount: the pipeline computes it from the quest's `level` and `type` (below).
  - **Every team member gets the chapter advancement** (checked in the FTB Quests 2101.1.36 jar, RLM-73, and again
    in 26.1.2.9, Q1-1). Quest progress belongs to the FTB Teams team, while advancements and level caps are per
    player. FTB Quests records a claimed reward under the claiming player, or under `Util.NIL_UUID` for a team reward
    (`QuestKey#forReward`),
    so a team reward is claimed once, by the player who completes the quest, and the other members never get the
    advancement. The chapter reward is therefore a per-player reward that claims itself: the generator writes
    `team_reward: false` and `auto: "enabled"` (any value but `disabled`, and never `default`, which defers to the
    quest file) on the `AdvancementReward`, and the quest file never sets `suppress_all_autoclaiming`. FTB Quests
    then claims it for every online member when the quest completes (`TeamData#checkAutoCompletion`) and for each
    other member at their next login (`ServerQuestFile#playerLoggedIn` runs the same check over every quest), a
    player who joins the team later included; `TeamData#claimReward` grants a reward once per player
    (`markRewardAsClaimed`). No FTB Quests API is needed, so decision 7 of
    [ADR 0014](decisions/0014-core-mod-architecture.md) stands. Q1's pytest checks that every generated chapter
    reward is per player and auto-claimed.
  - **Our mod → quests:** our criteria triggers (`Registries.TRIGGER_TYPE`, all in `progression/ProgressionTriggers`)
    complete advancements generated from content:
    - `realmforge:level_reached` (C2, `progression/LevelReachedTrigger`): fired with the character level whenever it
      changes and on login; a criterion names `"level": {"min": 5}`, as the cap can lift a player past an exact level;
    - `realmforge:dungeon_completed` (Q1-2, `DungeonCompletedTrigger`): fired by `InstanceManager#complete` for every
      party member online, with the run's dungeon type (a portal run's; a QA command's run has none); a criterion
      names `"dungeon"`, any when left out;
    - `realmforge:spell_cast` (Q1-2, `SpellCastTrigger`): fired by `SpellCaster` for a player's cast that goes off, an
      instant spell when it is cast and a cast time or channel when it ends `COMPLETED` (`Casting#end`), never an
      interrupted cast or a proc's spell; a criterion names `"spell"`, any when left out;
    - `realmforge:boss_defeated` (RLM-713, `BossDefeatedTrigger`): fired by a boss's death (`BossMob#die`) for every
      player online who damaged it since its last reset, wherever they are ([14.3](#143-bosses)), and every player
      inside its arena at that moment, spectators aside; a criterion names `"boss"`, any when left out;
    - `realmforge:portal_frame_built` (RLM-713, `PortalFrameBuiltTrigger`): fired for the player who places the block
      that completes a realm portal's frame with a free opening (`setPlacedBy` of the two frame blocks,
      `PortalFrame#with`), and for a player who lights a portal, so a frame raised before counts once they open it;
      the frames a trip builds fire nothing;
    - `realmforge:dungeon_room_reached` (RLM-713, `DungeonRoomReachedTrigger`): fired once a second by
      `InstanceManager#tick` for every party member who stands in a room of their run, with the run's dungeon type and
      the room's role; a criterion names `"dungeon"` and `"role"`, any when left out;
    - `realmforge:raid_wave_defeated` (RLM-717, `RaidWaveDefeatedTrigger`): fired when a wave of a raid is defeated, for
      the raid's heroes online (who killed a raider), wherever they are, and every player within the raid's radius (96
      blocks), spectators aside; a criterion names `"wave": {"min": 3}`, the third wave or a later one. No event tells
      of a wave, so `RaidWaves` looks at every active raid once a second, and `RaidWaveTracker`, one per raid, says
      when one is over: its raiders are gone, or the raid is won, and once per raid and wave. A raid that was just
      loaded has no raiders until their chunks load, so a wave counts only once the tracker saw it spawn or saw a
      raider of it alive. Raiders whose chunks unload leave the raid's list too, undefeated: their wave waits for them,
      and does not count when the raid moves on without them, except the last one at the victory;
    - `talent_learned` only if talents come (none as of v1.0.0, [12](#12-talents)).

    Custom statistics (`Registries.CUSTOM_STAT`, `progression/ProgressionStats`) count repeatable things:
    `realmforge:dungeons_completed` (Q1-2), awarded with `dungeon_completed`, and `realmforge:bad_omens_received`
    (RLM-717), awarded when a player gets Bad Omen while not having it. `Stats.CUSTOM` keeps a statistic by
    the identity of its registered `Identifier`, so the registry holds the instance `ProgressionStats` names, and
    common setup makes its `Stat` on both sides (vanilla's `Stats#makeCustomStat`), so the Statistics screen lists it
    under `stat.realmforge.<name>` (`content/texts/stat.yaml`). The pipeline names the same statistics
    (`schema/quest.CUSTOM_STATS`), so a stat task may name them. FTB Quests' `AdvancementTask` and `StatTask` read
    them and are retroactive.

    **Counted tasks** (RLM-716, `progression/QuestCounters`): what FTB Quests' tasks cannot count, kills inside a
    structure, broken blocks and a place inside a structure reached, each has a statistic of its own,
    `realmforge:quest_<quest>_<task key>` (every other character of the key than a-z, 0-9 and _ as _), which the
    pipeline lists in `GeneratedQuestStats` for `ProgressionStats`, and names in the lang file with the task's title. An
    entry of `realmforge:quest_counter` of the same name says what raises it:
    - `kill`: a mob of a type, a tag or the monster category dies (`LivingDeathEvent`), and it or the player who gets the
      credit (`getLastHurtByPlayer`) stands in a piece of one of the structures;
    - `block_break`: a player in Survival or Adventure mode breaks a block, or one of a tag (`BreakBlockEvent`), inside a
      piece of one of the structures, or anywhere when the counter names none;
    - `reach`: a player stands in a piece of one of the structures, `height` blocks or more above the structure's lowest
      block if it names a height; checked once a second while a quest has such a task, and counted once.

    A `piece` narrows a kill or a reach to the jigsaw pieces whose template's id contains the text. It works for jigsaw
    structures only, other mods' jigsaws that place vanilla's pool elements included. A place is "in the structure" when
    it lies in a piece's box, as for FTB Quests' structure task.
- **Pipeline** (exists since Q1-1, `generate/quests.py`): `content/chapters/` and `content/quests/` → advancements in
  the jar (a chapter's, a realm's unlock, one per task of ours) and the quest book in `pack/config/ftbquests/quests/`.
  Quest texts come from the same data (Q1-3, below; boss levels once W5 exists).
  - **The format:** FTB Quests 26.1.2.9 reads its quest book as JSON5, not 1.21.1's SNBT (`BaseQuestFile#readDataFull`):
    `data.json5` (the book's settings: file version 13, rewards per player and claimed by hand by default, linear
    progression), `chapter_groups.json5` (the groups of the quest pages, below), `chapters/<page>.json5` (a story chapter
    or a quest page with its quests, their tasks and rewards) and `lang/en_us/` (every text, split as FTB Quests
    saves it: chapter titles with their level range, "The Ominous Tale (Lv. 1 - 10)", from the band of the chapter's
    `realm` (RLM-334), and quest pages' titles and subtitles in `chapter.json5`, groups' titles in
    `chapter_group.json5`, quest titles, subtitles, descriptions and task titles in `chapters/<page>.json5`, reward titles in `reward.json5`, under the keys `<type>.<id>.<field>`). The generator
    writes JSON after a comment header, which JSON5 allows. A page is written once it has a quest. The
    first quests are chapter 1's opening (RLM-718). A GameTest server loaded a generated book of three quests without a problem
    (2026-10-25). FTB Quests rewrites any book it loads (`Chapter#addQuest` marks it changed), in its own JSON5 style
    and with its defaults added, keeping every id and value; packwiz-installer brings our files back at the next
    launch.
  - **Quest pages** (RLM-712, `content/quest_pages/`, `generate/quests.book_pages`): FTB Quests calls every page a
    chapter, but a story chapter of ours sets level caps, has an advancement and exactly one quest that completes it (none
    while it says `quests_unfinished`, below). A
    page for anything else (dungeons outside the main storyline, the quest shop, the basics) is therefore a content type
    of its own, which no code of the game reads. A quest names its `page` and keeps its `chapter`, by which everything
    but its place on a page is decided: its level check, the mandatory quests and the chapter's last quest. FTB Quests
    lists its default group first, which holds the story chapters in story order and then the pages without a group, then
    the groups in the file's order; `order_index` is a page's place within its group. A group has a title and nothing
    else in FTB Quests, so a line of text belongs into its page's subtitle.
  - **A guide before a chapter** (RLM-768; Matěj, 2026-12-28): a quest page with `before_chapter` stands right before
    that chapter's page (`book_pages`), and the chapter's first quests, those on its own page without dependencies, get
    every quest of the page as a dependency (`schema/quest.with_guides`, in `Content.book_quests` and the cycle check), so
    a quest added to the guide joins the lock by itself. Chapter 1's is `guide`, and since `QuestScreen` opens a new
    player's book on the first visible page of the first group, the book opens on it. **A finished quest with a new
    dependency stays finished** (checked in the 26.1.2.9 jar and by `QuestlineGameTests`): `TeamData#isCompleted` reads the
    stored completion alone, a reward needs only that, and `Quest#areDependenciesComplete` asks each direct dependency for
    its own. So a new guide quest locks the chapter's first quest again only for a character who has not finished it. A
    final boss quest's mandatory quests leave the guide's out, or a new one would hold characters far past the start.
  - **Stable ids:** FTB Quests keeps progress under 16-hex-digit ids (positive Java longs, not 0 or 1) and replaces
    an id it cannot read, or one that two objects share, with a random one, losing that progress. Every id is the
    first 63 bits of the SHA-256 of a key (`schema/quest.object_id`): `realmforge:chapter/<id>`,
    `realmforge:quest_page/<id>`, `realmforge:quest_page_group/<id>`, `realmforge:quest/<id>`, and the quest's key plus `/task/<key>` or `/reward/<key>`, where a task's or reward's key
    defaults to its type and target (`item:minecraft:cobblestone`). Reordering tasks or changing counts, positions or
    texts keeps every id; a new target gets a new id unless its `key` keeps the old one. Validation refuses a shared id.
  - **Tasks:** item (detected, or consumed with `consume`), advancement (or one criterion), custom statistic, kill (an
    entity type, or an entity type tag, which `KillTask` reads as `entityTypeTag`), structure (RLM-712: a player stands
    inside a piece of it, checked every second), dimension and checkmark, as FTB Quests' own task types, and our own (Q1-2): a character level, a dungeon (a type,
    or any), a spell (one, or any), a boss, a portal frame, a dungeon room (RLM-713) and a raid's wave (RLM-717). FTB Quests has no task type of ours (ADR 0006), so each becomes an advancement
    in the core mod's data, `realmforge:quest/<quest>/<key>` (the task's key with its colons as slashes, so it keeps
    its id as long as the task keeps its key), without a display (no toast, no advancement screen entry), with one
    criterion of the triggers above, and the quest's task is FTB Quests' advancement task on it. Its title comes from
    data: a text component (FTB Quests reads a title or description line that is JSON as one,
    `TextUtils#parseRawText`) of our `quest.realmforge.task_*` texts with the dungeon's or spell's name key. The counted
    tasks above (`structure_kill`, `block_break`, `structure_reach`) become FTB Quests' stat task on their statistic and
    need a `title`. Validation checks that no two share a statistic and that a `piece` is part of the id of a template
    of the mod that brings the structure, as far as the ID universe knows its templates. The QA mod has sample counters
    with statistics of its own (`generate/quests.sample_counters`), so the released jar holds none. **Rewards:** items, one of
    Apotheosis's gems (`gem`, RLM-768: FTB Quests' item reward whose stack carries the components `apotheosis:gem` and
    `apotheosis:purity`; the gem is checked against the Apotheosis snapshot), our own advancements (`team_reward: false`, `auto: "enabled"`) and character XP, which is
    never written in a quest's `rewards` (validation refuses it): the pipeline adds it after them (the `CommandReward`
    above, run quietly, titled like FTB Quests' own XP reward through its translation of "XP").
  - **Structure tasks and kills by tag** (RLM-712): FTB Quests' structure task names one structure or one tag, so for a
    list the pipeline writes the structure tag `realmforge:quest/<quest>` into the core mod's data. A structure of
    another mod is `"required": false` there, since the core mod also runs without the pack. FTB Quests' own titles for
    both would show raw ids, so a structure task is titled from the name of the quest's `place` ("Visit a mineshaft",
    `quest.realmforge.task_structure`), which an entry of `content/structures/` brings along (RLM-858), or by
    its own `title`, and a kill by tag needs a `title`.
  - **Repeatable quests** (RLM-712): `repeatable` writes FTB Quests' `can_repeat`. The quest starts over when a player
    has claimed its last reward (`Quest#resetProgressIfRepeatable`), which resets its tasks and takes its completion back
    (`Quest#areDependenciesComplete` then locks what depends on it). Validation therefore wants item tasks that consume
    (an advancement or a statistic would stay done, and with a place or a kept item the quest would pay again at once),
    a reward, and an explicit `xp`, which is paid every time; it refuses a quest that depends on one, and a final boss
    quest's mandatory quests leave them out.
  - **Quest XP** (RLM-189; Matěj's XP model of 2026-10-15): a quest has a `type`, `small` (× 0.5), `standard` (× 1,
    the default), `main` (a step of the chapter's main questline, × 1.5), `dungeon` (× 2) or `finale` (× 4), and
    gives `(10 + 0.25 × level)` kills of a normal mob of its `level` (the curve `kill_xp`) times that factor, rounded
    to the nearest 10 (`schema/quest.quest_xp`): 510 for a standard quest at level 1, 2,180 at 20, 8,630 at 60. A
    quest's `xp` replaces the computed amount for a special quest (0: none), and a quest without a level gives XP
    only through it. The reward runs `/realmforge xp quest {p} <amount> <level>`, so the game lowers it for a player
    far above the quest's level when it is paid ([10.2](#102-leveling)), or `/realmforge xp add {p} <amount>` for a
    quest without a level; the reward's title names the full amount.
  - **Buy quests** (Q1-4, RLM-424; the quest shop of the [realm portal design](design/realm-portal.md#realm-signets)):
    a quest with `buy` (`item`, `count`, a `price` in the smallest coin, a `limit` of 1 to 9 or `unlimited`) has no tasks, rewards
    or XP of its own and is optional. FTB Quests has no repeat limit (`Quest#readData` reads only a
    `repeat_cooldown`), so the book holds one quest per purchase (`schema/quest.book_quests`,
    `Content.book_quests`): `<id>`, `<id>_2`, `<id>_3`, each with item tasks that consume the price in our coins,
    largest first ([13](#13-items-gear-and-loot)), and the item as its reward. The first keeps the quest's
    dependencies, which lock the shop on another quest (a lost signet's on the realm's final boss quest); each later
    one depends on the purchase before it, stands a grid unit further right and is hidden until that one is bought
    (FTB Quests' `hide_until_deps_complete`, which any quest may set as `hide_until_dependencies_complete`). After
    the last purchase nothing is left to buy. A purchase's text says which of how many it is. The generator, the
    place check and the id check all read the book's quests, so a purchase can neither stand on another quest nor
    share an id with one.
  - **Purchases without a limit, rising prices, a free first one, and sales** (RLM-886): `limit: unlimited` writes the
    last purchase as FTB Quests' repeatable quest (`can_repeat`), which takes the coins again once the item is claimed.
    With a `price_factor` every purchase has a price of its own (`schema/quest.BuyDef.prices`:
    `price × price_factor^(n − 1)`, to the nearest copper, at most `price_cap`), so a rising price without a limit is a
    chain of one-time quests that ends in the repeatable one at the cap, at most 24 quests (`MAX_PRICE_CHAIN`).
    `first_free` puts a quest with a checkmark in place of the coins before them. A quest with `sell` (`item`, `count`,
    `pays`) becomes one repeatable quest with a consuming item task and the coins as item rewards, without XP. Bought
    purchases stay in their row: FTB Quests can hide a quest until something is done, but not once it is completed
    (`Quest#isVisible`). Validation refuses an item that costs no more per piece than a sale pays for it
    (`validate._check_shop_prices`; the free purchase does not count), a coin as the item sold, and a dependency on a
    quest that starts over (`QuestDef.starts_over`). **Progress is per FTB Quests team:** players who share a team share
    a purchase's prices and its limit, while each of them claims the item of a one-time purchase, the free one included. The pack
    turns FTB Teams' parties off (RLM-206), so every player is a team of their own.
  - **The signet source check** (RLM-424; [realm portal design](design/realm-portal.md#data-contentrealms)): a
    realm's signet that a quest hands out as a reward, which a player gets once, also needs a renewable source: its
    recipe, a quest that buys it or gives it repeatedly, or the drop at 100 % of a boss's mob. Until a quest gives a signet, it is not in
    play and is not checked. A chapter's last quest says
    `completes_chapter: true` and gets the chapter's advancement; validation wants exactly one per chapter with quests,
    or none while the chapter says `quests_unfinished: true`, because its last quest is not written yet (RLM-718; chapter
    1's comes with RLM-729, which removes the line: validation refuses both together). It also
    refuses dependency cycles and two quests on one place of a page, and checks every id against the ID universe.
  - **Realm, place, level and equipment** (Q1-3, [ADR 0090](decisions/0090-quests-colour-and-capitalize-their-words-by-kind.md)):
    every quest names its `realm` and may name a `place` (a world structure with the name its task's title gives it). An
    errand (any task but a checkmark, a level or a spell) needs a `level`, which lies in the realm's level band (v1 bands,
    RLM-188) and at most at the cap the quest's chapter leaves once completed. The book shows none of them: only a boss
    quest, one with `equipment`, ends with its recommended level and equipment (`generate/quests.boss_lines`), text
    components of our `quest.realmforge.*` texts and the items' names (ours from content; vanilla's
    `block.minecraft.<path>` for a block's item, except wheat, nether wart and resin clump, which `Items` registers as
    items, and `item.minecraft.<path>` otherwise, checked in the 26.1.2 sources). A realm's final boss quest must name
    its equipment. Levels come from data only: validation refuses a level typed into a quest's own text ("level 12",
    "Lv. 12").
  - **Coloured words** (RLM-718, ADR 0090, [style guide](lore/style.md#colours-and-capitals)): `content/quest_words/`
    holds the kinds of words with a colour, their names from our content and their listed words. `quest_words.py` finds
    them in a text (longest first, whole words, with the plural, the possessive and a key in brackets), the generator
    colours a description's story and hint paragraphs with them (`&a...&r`, or a component's `color` in a paragraph
    with a key), and validation refuses them in other capitals in every text of the book, as it does a typed colour
    code. A `note` paragraph is gray and italic as a whole.
  - **Placeholders in a description** (RLM-718): `{level}` is the level of the quest's one level task,
    `{level_cap}` the `level_cap` of its chapter, and
    `{key:<name>}` names a key mapping of `content/texts/key.yaml`, or one of the pack's (`schema/quest.PACK_KEYS`:
    `quests`), which validation checks. The generator writes that paragraph as a text component with a `keybind` part, which FTB Quests
    parses (`TextUtils#parseRawText`), so it shows the player's own binding, never a typed letter (lore style guide).
  - **Mandatory quests** (RLM-367): a realm's final boss quest says `requires_mandatory`, and its dependencies then
    include every mandatory (non-optional) quest of its realm in its chapter (`schema/quest.quest_dependencies`),
    except the quests that come after it and any other such quest, so the rule closes no cycle; the cycle check runs on
    these dependencies too. Killing the boss early still drops its items, but its quest, and with it the next realm and
    cap, waits.
  - **Checked in the game:** the pipeline writes `GeneratedQuestBookExpectations` (every group, page, quest, task and
    reward with its FTB Quests id and type, a kill or structure task's target, each reward's team flag and auto-claim as FTB Quests resolves them, an item
    reward's item and count, and our custom statistics) and, from sample tasks, advancements in the QA mod's data
    (`realmforge_qa:quest_task/<name>`; the spell sample is the first spell a bare caster casts at once: a player's,
    instant without a swing, on themselves, without a weapon or a window, free or for mana, RLM-472). `QuestGameTests` completes the samples through a level-up, a dungeon run, a
    room of one and casts (`BossGameTests` and `RealmPortalGameTests` complete the boss's and the frame's), counts the statistic, and compares the book FTB Quests loaded in the GameTest server (which gets the pack's
    config, `seedPackConfig`) with the expectations. A small sample
    book (`generate/quests.sample_book`: a grouped page, a repeatable quest, structure tasks, kills by tag and a quest shop,
    which no quest of ours uses yet), written by the same code into the QA mod's data, is read into a quest file of its
    own and compared the same way (RLM-712); `QuestGameTests` also buys from its shop and sells to it
    (`QuestBook.SampleShop`, RLM-886). `QuestlineGameTests` plays the story's quests through FTB Quests' team data: what
    opens each, what completes it, and that its rewards come once. The
    comparison's FTB Quests types live in `QuestBook`, out of every GameTest class: the QA mod lists those classes'
    methods when it is constructed, which resolves the types in their signatures, and the lean dev client has no FTB
    mod (a GameTest checks that no GameTest class names a `dev.ftb` or `dev.shadowsoffire` type there; Apotheosis's
    tests keep theirs in `ApotheosisLoot` the same way).
- Procedural contracts come later (M7), in our own `contract/` package.

## 17. Networking

### 17.1 Rules

- **One registration point, versioned by the mod version:** `network/RealmforgeNetwork` handles
  `RegisterPayloadHandlersEvent` with `event.registrar(version)`, where `version` is the mod's own version
  (`ModContainer#getModInfo().getVersion()`). The registrar's version check only covers our own payloads, but our
  codecs also travel inside NeoForge's and vanilla's packets (synced attachments, synced datapack registries).
  Tying the check to the mod version refuses any client whose Realmforge version differs from the server's when it
  connects, whatever changed on the wire, instead of letting it desync. Nobody has to remember to bump a number.
- **A payload** is a `record` implementing `CustomPacketPayload` with a `TYPE` and a `STREAM_CODEC`
  (`StreamCodec.composite(...)`), kept in its feature's `net/` package.
- **Client → server payloads are intents.** The server validates every field (the sender may act on it, range,
  cooldown, resource, rate limit) and never trusts numbers from the client.
- **Handlers run on the main thread** (the registrar's default, `HandlerThread.MAIN`) and hand over to the feature's
  system at once.
- **Client-bound handlers live in `client/network/`**
  ([ADR 0027](decisions/0027-client-bound-payload-handlers-through-the-client-event.md)). `RealmforgeNetwork`
  registers a client-bound payload without a handler, `registrar.playToClient(TYPE, STREAM_CODEC)`, and
  `client/network/ClientPayloadHandlers` registers its handler in NeoForge's client-only
  `RegisterClientPayloadHandlersEvent` (mod bus; `RealmforgeClient` adds the listener). A dedicated server loads only
  the payload's type and codec, and no common class refers to a client handler. NeoForge stops the client at startup
  when a client-bound payload has no client handler ("Some clientbound payloads are missing client-side handlers"),
  so a forgotten handler shows on the first launch, not on the first packet. A payload both sides handle registers
  its server handler in common code (`playBidirectional(type, codec, serverHandler)`) and its client handler through
  the event. The QA mod's test cast takes the same route (`castanim/QaCastAnimation`,
  `client/castanim/QaCastAnimationClient`).

### 17.2 What syncs how

| Data | Mechanism |
| --- | --- |
| datapack registries | NeoForge, at login, through each registry's network codec |
| character, spellbook | synced attachments, sent on every `setData` |
| effect sources | not synced: only the server reads who applied an effect |
| combat state | attachment synced explicitly and throttled |
| magic shield | synced attachment, to the owner, on every change (a hit, a refill) |
| entity level | synced attachment, to the player itself and everyone tracking the entity |
| boss phase | the boss bar's title (`ServerBossEvent#setName`) |
| events: cast started or ended, combat text, dungeon status | payloads, for example `PacketDistributor.sendToPlayersTrackingEntityAndSelf` |
| the sealstone's destination | its block entity's update tag with the chunk, and its update packet on every change (`Level#sendBlockUpdated`) |
| the sealstone's glow | its block state (`glow`), sent like any block change; each client lights it with its own light engine |

Cast bars and cooldowns are drawn from a start time and a duration, so they need no per-tick packets.

### 17.3 First payloads (M1)

- Client → server: `CreateCharacter` (exists: `character/net/CreateCharacterPayload`, sent by
  `client/screen/CharacterCreationScreen`), `SpendStatPoint` (exists: `character/net/SpendStatPointPayload`, sent by
  `client/screen/CharacterSheetScreen`), `CastSpell` (exists: `spell/net/CastSpellPayload`, sent by
  `client/spell/SpellBarInput`), `SetSpellBarSlot` (exists: `spell/net/SetSpellBarSlotPayload`, sent by
  `client/screen/SpellbookScreen`), `PickSpecialization` and `SpendSpellPoints` (exist:
  `character/net/PickSpecializationPayload` and `SpendSpellPointsPayload`, a whole plan of points, sent by
  `client/screen/SpellTreeTab`),
  `SearchPlace` and `ClearCompass` (exist: `world/compass/net/SearchPlacePayload`, a place or a group and whether to pass
  over what was found, and `ClearCompassPayload`, sent by `client/screen/CompassScreen`,
  [15.7](#157-the-wayfarers-compass)),
  `HighlightTarget` (exists: `spell/net/HighlightTargetPayload`, the Highlight Spell
  Target going on or off, sent by `client/spell/TargetCircle`), `CancelCast`, `ToggleNightVision` (exists:
  `world/net/ToggleNightVisionPayload`, sent by `client/input/NightVisionKey`).
- Server → client: `CastStarted` and `CastEnded` (exist: `spell/net/CastStartedPayload` and `CastEndedPayload`, kept by
  `client/spell/ClientCasts`, the local player's end also shown by `client/hud/CastBarHud`; a `CastStarted` marked
  `instant` is an instant spell's animation, RLM-641: played and never kept as a cast, with no `CastEnded`), `CastRefused` (exists:
  `spell/net/CastRefusedPayload`, the reason shown by `client/hud/CastBarHud`), `CastTarget` (exists:
  `spell/net/CastTargetPayload`, the mob under the target circle of the player's own cast, drawn by
  `client/spell/TargetCircle`), `HighlightedTarget` (exists: `spell/net/HighlightedTargetPayload`, the mob under the
  circle while the Highlight Spell Target is on, drawn by `client/spell/TargetCircle`), `CombatText` (exists:
  `combat/net/CombatTextPayload`, shown by `client/hud/CombatTextHud`), `HitDirection` (exists:
  `combat/net/HitDirectionPayload`, shown by `client/hud/HitDirectionHud`), `RealmRefused` (exists:
  `world/net/RealmRefusedPayload`, a title and the hint of what the player lacks, shown by `client/hud/RealmRefusalHud`,
  [15.1](#151-dimensions)), `OpenCompass` (exists: `world/compass/net/OpenCompassPayload`, the places the player's
  dimension can hold, which opens `client/screen/CompassScreen`), `CompassSearching` (exists:
  `world/compass/net/CompassSearchingPayload`, what is being searched for, or nothing once it ends, shown by
  `client/hud/CompassHud`),
  `DungeonStatus`.

## 18. Client code: rendering, GUI, input

- **Entry point:** `client/RealmforgeClient`, annotated `@Mod(value = Realmforge.MOD_ID, dist = Dist.CLIENT)`, which
  FML constructs only on the client. It registers HUD layers (`RegisterGuiLayersEvent`: spell bar, cast bar,
  resource bar, combat text, the magic shield's bar), key mappings (`RegisterKeyMappingsEvent`), entity renderers
  (`EntityRenderersEvent.RegisterRenderers`), particles (`RegisterParticleProvidersEvent`), menu screens
  (`RegisterMenuScreensEvent`), tooltip components (`RegisterClientTooltipComponentFactoriesEvent`) and the handlers
  of client-bound payloads (`RegisterClientPayloadHandlersEvent`, [17.1](#171-rules)).
- **Layout:** `client/hud`, `client/screen`, `client/input`, `client/render` (the spell entities' renderers, C3a-3),
  `client/particle` (the provider of our particle types, RLM-639),
  `client/tooltip`, `client/network`, `client/spell` (the casts in progress, C3a-2), `client/animation` (the PAL cast
  layer), and `client/compat/<mod>` for the client parts of integrations (JEI plugins, Jade tooltips).
- **A block's look from data** needs no client code when it is a block state: the realm portal's animation and its
  frame's look are states the server sets, and the blockstate files pick the models and the animated textures
  ([15.1](#151-dimensions), RLM-300, RLM-301). Only what a state cannot say is client code: the portal's colour, a
  tint from the synced realm registry, and its storm blink, which darkens that tint
  (`client/render/RealmPortalColors`). A tint is baked into the chunk mesh, so whatever changes it re-renders the
  blocks (`Level#sendBlockUpdated` on the client level).
- **Our woods' signs** (RLM-907) are drawn by vanilla's sign renderers, from the pictures
  `textures/entity/signs/<wood>.png` and `signs/hanging/<wood>.png`. `client/render/WoodSigns` adds our `WoodType`s to
  `Sheets` at client setup, as NeoForge asks for (`Sheets` may load before they exist), and gives each sign block the model it
  has in a block display (`RegisterBlockModelsEvent`).
- **The rule:** no class outside `client/` imports `net.minecraft.client.*`, `com.mojang.blaze3d.*`,
  `net.neoforged.neoforge.client.*` or a library's rendering classes. An automated import check enforces it
  (`tools/tests/test_client_isolation.py`, run by `uv run pytest`): it scans the main and generated sources of the
  core mod and of the QA mod (whose own `qa/client/` package is exempt) for those packages in imports and fully
  qualified names. A library's rendering packages join its list with the library (so far Player Animation
  Library's `com.zigythebird.playeranim` and `com.zigythebird.playeranimcore`,
  [ADR 0020](decisions/0020-cast-animations-and-melee-while-casting.md)). The GameTest
  server in CI runs as a dedicated server and is a second line of defence, but only for code the tests run, and
  NeoForge's own client classes are mostly not marked client-only, so only the import check catches those.
- **Thin screens:** screens and HUD layers draw from view models computed in common code (`CharacterSheetView`,
  `SpellTreeView`), so their logic is testable without rendering.
- **Layout helper** (`client/screen/layout/Flex`, RLM-560): a small flexbox-style layout, so a screen says what goes
  next to what instead of placing coordinates by hand. A node is a row or a column of children (a gap between them,
  padding inside, children aligned across the axis: start, centre, end or stretched) or a leaf with a size of its own
  (a line of text measured with the font); free space along the axis goes to the children that grow, by weight, from
  their basis (`basis(0)` and the same weight make equal columns), and otherwise sits where `Justify` puts it.
  Nothing shrinks: a screen sizes its panel from the root's preferred size and scales the panel down when the screen is
  smaller. Any node carries a payload, which the screen draws in the node's rectangle, a parent before its children
  (`forEach`), and finds under the mouse (`payloadAt`, filtered to what reacts: a button, a hover area). It is pure
  arithmetic without Minecraft classes, so JUnit covers it (`FlexTest`). The character sheet is its first user;
  RLM-225's frame and font and the Journal (RLM-1033) build on it.
- **What exists (F5, F4b, revised after Matěj's playtest of 2026-10-13):**
  - The combat text layer (`client/hud/CombatTextHud`) draws each `CombatTextPayload` over the entity it is about,
    popping in, rising and fading. A text keeps its entity's id and follows the entity every frame (its interpolated
    position) while the client has it, from where it was last seen once it is gone (dead, unloaded). It is projected
    onto the screen with `GameRenderer#projectPointToScreen` every frame, and its size follows its distance from the
    camera (`client/hud/CombatTextScale`: 1.75 times the font at 4 blocks, by the square root of the distance ratio,
    within 0.65 and 2.5, so it keeps shrinking up to about 29 blocks; Matěj's playtest, 2026-10-14: RLM-185). Texts
    spread at random around the entity in the world, up to 0.35 blocks sideways across the view and 0.25 upward, so
    hits close together do not cover each other. Every text is bold. A magic school's hit takes the school's colour,
    and its crit the school's darker crit colour (RLM-553: `crit_color` in `content/spell_schools/`, or else the
    combat text colour at 65 %, `SpellSchool#combatTextCritColor`), so a crit stands out as a melee crit does;
    every other hit (melee, ranged, the Physical school) takes the Physical school's orange, red on a crit; a tick of
    a damaging effect takes the effect's colour, dark green for poison (`combat/CombatText` picks it). A crit's
    number ends with "!", a heal reads "+4" in green, a dodged hit and a disarmed attacker's read "Miss!" in yellow, and the player's own
    dodge shows it beside the crosshair, at a fixed size. The player sees no numbers for damage taken.
  - The hit direction layer (`client/hud/HitDirectionHud`, after the MMM Indicators mod) draws a red arc around the
    crosshair toward each recent attacker for 1.5 s, turning with the camera and following the attacker.
  - The magic shield layer (`client/hud/MagicShieldHud`, RLM-160; Matěj, 2026-10-14) draws a faint bar (alpha 80 of
    255, about 31 % opaque, so the hearts stay readable) over the bottom row of hearts, inside a 1-pixel border with
    rounded corners: its straight edges stop 2 pixels short of each corner and one pixel closes the round, so the 3
    corner pixels outside it form an L. Every 10 shield points fill the bar once, in the next colour, layered over
    the tier below as Overflowing Bars layers hearts: light blue up to 10 points, then blue, purple, magenta, and red
    from 40 up (full from 50); 25 points show purple over the left half and blue over the rest. The border takes the
    top tier's colour, halfway to white (`MagicShieldBar`). Nothing shows while the shield is empty. A second layer,
    below vanilla's health layer, notes where that row goes (`Gui#leftHeight`), so the bar follows layers that raise
    the left column.
  - The character sheet (`client/screen/CharacterSheetScreen`, opened and closed by `client/input/CharacterSheetKey`,
    K by default) draws `character/CharacterSheetView`, laid out with `Flex`: the player's name and level in bold
    ("Steve · Lv. 12"), then three tabs (Matěj, 2026-10-30; a click, the number keys, Tab or the arrow keys switch
    them, and a Pet tab joins later, RLM-161). The heading and the selected tab are white, and gold marks the column
    headings. The panel is opaque, so the HUD never shows through it (RLM-560), and keeps the size of its largest tab.
    - **Character** (RLM-509): on the left the player's model, turning toward the mouse as in the inventory
      (`InventoryScreen#extractEntityInInventoryFollowsMouse`, drawn in screen pixels, as the entity's picture ignores
      the pose). On the right the identity line, race, specialization and class ("Human Frost Mage": the
      specialization with the most points, a tie alphabetically, none before the pick; C5, RLM-333), and after it one
      round `?` (our sprite `realmforge:icon/help`, drawn by `art/draw/sheet_icons.py`; RLM-626). The names show nothing
      when hovered; the `?` shows the race and the class in one tooltip (`CharacterSheetView.Identity#tooltip`): the
      race's name, description, what it gives and its racials, gold over yellow, then the class's name and description.
      What the race gives is indented by one space, as vanilla indents attribute lines, and a blank line stands above
      each racial's heading and the class. The tooltip wraps at the width that brings it closest to 4:3
      (`client/screen/layout/TooltipWidth`). Then the XP bar (`XpBarHud#drawBar` at the sheet's size) with "350 / 1200
      XP", or "Level cap reached"; and the primary stats, one compact row each: name, value, a mark for each milestone
      (10 and 25), gold once reached. For a player with a character the Primary Stats heading ends with "Unspent: 3",
      "Unspent:" white and the number yellow while any are left (Matěj, 2026-10-16), and while any are unspent a small
      green `+` ends each primary stat's row and spends one on it (`SpendStatPointPayload`, RLM-196). Hovered, it says
      "Spend a point on Strength" and beneath it, in the headings' yellow and aligned right under the stat's name
      (`client/tooltip/RightAlignedLines`, a tooltip component), what the point gives: each per-point bonus that still
      grows and the bonuses of a milestone it reaches. Below, an inner panel sets the other stats apart in two columns
      without a heading in two columns (Matěj, 2026-10-31): luck, Stamina right below it, entity reach and block reach;
      mining speed, movement speed, swimming speed, the XP multiplier, and any stat of ours no column names.
    - **Offense** (RLM-235; Matěj's layout of 2026-10-31, no stat shown twice, two columns on every stat tab so the
      panel stays narrow): Physical (attack damage and speed, armor pierce and shred, then Apothic Attributes' Arrow
      Damage, Draw Speed and Arrow Velocity while it is loaded: melee and ranged together, as a Warrior uses a bow and
      a Hunter a melee weapon) with Critical Hits under it
      (crit chance and damage, for melee hits, fully drawn shots and spells alike), and Magic (max mana, mana
      regeneration, spell power, Spell Penetration (RLM-535), cast time and cooldown reduction, then each school's
      power in the school's colour).
    - **Defense**: Mitigation (armor, armor toughness, magic shield, dodge, knockback resistance) with Health under it
      (max health, health regeneration, Apothic Attributes' Healing Received, lifesteal, overheal), and Resistances: a
      row per
      `combat/DamageKind` (Physical, Projectile, Explosion, Fall, Fire, Magic), each the share of such a hit the
      player does not take, 1 − (1 − stats) × (1 − enchantments) (Matěj, 2026-10-31). The stats are RLM-233's damage
      type resistances whose tag the kind's damage type is in (an arrow: Physical and Projectile Resistance), combined
      as the damage pipeline combines them ([9.1](#91-damage-pipeline)); the enchantments' part is
      `combat/EnchantmentProtection`, the game's own enchantment step for a hit of that type
      (`EnchantmentHelper#getDamageProtection`, then `CombatRules#getDamageAfterMagicAbsorb`, whose formula Apothic
      Attributes replaces), so Apothic Enchanting's levels and RLM-537's Magic Protection count without code of ours.
      The server works it out every half second and syncs it to the player (`realmforge:enchantment_protection`, [7](#7-player-state)).
      Armor is not in it, as what it blocks depends on the hit's size. The tooltip splits the value: from stats
      (where any count; Fire and Magic have none), from enchantments. Spell Resistance and the schools' resistances are
      mob-only stats (RLM-233, RLM-529), so the sheet never shows them, and the four damage type resistances have no
      rows of their own.

    Every stat has a tooltip: its name, then what it does from `content/texts/stat_tooltip.yaml`
    (`stat_tooltip.realmforge.<path of the attribute's id>`, one text per stat, which the guide can reuse); a primary
    stat's adds what its points give the player's class role (a player without a character sees the role-free
    bonuses, [8.3](#83-derived-stats-and-milestones)): the per-point totals in vanilla's yellow, then its milestones in
    vanilla's gold once reached and gray while ahead (Matěj, 2026-10-30: the green they had read badly). The names
    the sheet gives vanilla attributes (Mining Speed, Movement Speed, ...) apply on their rows and in the primary
    stats' bonuses. Values round for display only (RLM-530; Matěj, 2026-10-30): every value, percentages included,
    half up to one decimal without a trailing `.0` (`character/StatNumbers`: 0.5%, 13.5%, 120%, 52.8; 100.6% stays
    100.6%). All of it comes from the player's synced attributes, level and character and the synced registries.
  - The XP bar (`client/hud/XpBarHud`, C2) draws `character/XpBarView`: as wide as the hotbar, above the health and
    food rows and every other status row. NeoForge stacks those rows through `Gui#leftHeight` and `Gui#rightHeight`;
    the layer, registered above `VanillaGuiLayers.AIR_LEVEL`, reads them, so the bar rises with more heart rows, and
    raises them, so later layers (the selected item's name) stay above it. In creative, where no status row is
    drawn, it keeps clear of vanilla's experience level. It fills purple toward the next level and shows full and
    gold while the level cap holds the player, who then gains no XP; the level ("Lv. 5") sits on its middle,
    outlined like vanilla's experience level. Vanilla's experience bar keeps its place, as vanilla XP still pays for
    enchanting (D3). It shows only for a player with a character, never in spectator mode.
  - Character creation (`client/screen/CharacterCreationScreen`, C1) draws `character/CharacterCreationView`: the
    races on the left and the classes the chosen race allows on the right, as vanilla buttons with a gold outline on
    the chosen one, each with its description and what it gives ("+5 Strength"); a class also its resource and
    starting kit. It opens by itself and closes once the character exists ([10.1](#101-races-and-classes)).
  - The spell bar with the resource bar under it and the cast bar (`client/hud/SpellBarHud`, `ResourceBarHud`,
    `CastBarHud`) and the spellbook (`client/screen/SpellbookScreen`, P by default), C3b, with the spell bar's place
    and size and its drag mode (`SpellBarPositionScreen`, RLM-404): [11.6](#116-client-side). The spellbook's gear,
    a bar of its own under the book's right end (RLM-694; an icon instead of the word "Options", RLM-497), opens the
    config screen; "Options" is its tooltip. The gear is our sprite `realmforge:icon/gear`, drawn as pixel rows in
    palette colours by `tools/realmforge_tools/generate/gui_icons.py`, like the font's symbols.
  - The Realmforge config screen (`client/screen/RealmforgeConfigScreen`, RLM-495; Matěj, 2026-10-29), in the style of
    Better Combat's (Cloth Config's), behind the spellbook's gear button and the mod list's Config button
    (`IConfigScreenFactory`): the title "Realmforge", a search bar under it that filters the rows by name (ignoring
    case), and one flat list of the client options, a row each, with no sections until there are many options. A row
    has the option's name on the left (its tooltip on hover; in italics while changed and unsaved; grey while the
    option does not apply), its control on the right (Yes in green or No in red, a slider reading "Value: N", a cycle
    or a button) and Reset, which puts the option back to its default. Cancel (and Escape) and Save & Quit close it.
    The rows edit drafts (`OptionDraft`): Save & Quit writes the changed ones into the client config and its file,
    Cancel drops them. The rows, in order: Auto Shoot (RLM-496, [9.5](#95-auto-shoot)), Queue Spell Casts, Spells
    Queue Size (greyed out while queueing is off), Spellbar Position (a button that opens the drag mode), Spellbar
    Size (greyed out while Mirror Hotbar's Width is on), Mirror Hotbar's Width, Highlight Spell Target, Tab Display Names
    (Icon or Text, RLM-694). A new client
    option is another row. It is built on vanilla widgets (`ContainerObjectSelectionList`, `EditBox`, buttons and
    sliders), not on Cloth Config, so the core mod keeps no dependency on it (the lean dev client and CI run without
    it), and it is one screen for both entry points.
- **Minecraft 26.1 draws GUIs by render-state extraction:** a HUD layer (`GuiLayer`) and a screen
  (`Screen#extractRenderState`) receive a `GuiGraphicsExtractor` (`text`, `centeredText`, `fill`, `pose()` for
  scaling). A layer registered through `RegisterGuiLayersEvent` checks `options.hideGui` itself.
- **Little rendering code:** GeckoLib for animated entities, vanilla widgets for UI, no rendering mixins unless
  unavoidable, no shaders of our own (Iris and Complementary). Porting costs the most here
  ([ADR 0003](decisions/0003-platform-minecraft-1-21-1-neoforge.md)), so it stays small.
- **Client config** (`ModConfigSpec`, client type) holds UI preferences only: `client/ClientConfig` (C3b), Auto Shoot
  (RLM-496), the spell casting options, the spell bar's place and size (RLM-404), how the Highlight Spell Target key
  works (RLM-468) and whether tabs show icons or names (RLM-694).

## 19. Cross-cutting rules

### 19.1 World defaults

Implemented in the `world` feature (R1): `WorldDefaults`, `GriefingProtection`, `NightVision`.

- When a world is created, set the vision's gamerules once: `keepInventory` and `doImmediateRespawn` on;
  `blockExplosionDropDecay`, `mobExplosionDropDecay` and `tntExplosionDropDecay` off. The signal is
  `LevelEvent.CreateSpawnPosition` (listened to, never cancelled, since cancelling skips vanilla's spawn search; the
  listener also receives it when another mod cancelled it): the server posts it only while it sets up a world that
  is not yet initialized. A flag in our own `SavedData` could not tell a new world from an existing one that
  Realmforge is added to. Players may change the gamerules afterwards, and worlds that existed before Realmforge
  keep theirs. `mobGriefing` stays on: the next point replaces it.
- Destructive mobs (decision D6, RLM-56): targeted protection instead of `mobGriefing=false`, which the
  [research notes](research-notes.md#default-gamerules) advise against because it also stops villagers farming,
  piglins bartering and mobs picking up items. Mobs never damage blocks; players keep their own destruction (TNT,
  beds, respawn anchors). Four hooks:
  - **Explosions:** `ExplosionEvent.Detonate` clears the block list of every explosion a mob caused, that is whose
    `Explosion#getIndirectSourceEntity` is a living entity other than a player: a creeper, the ghast or wither
    that owns a projectile, the mob that lit a TNT. A ghast fireball or wither skull whose shooter died or unloaded
    in flight has no owner left (`Projectile#getOwner`) and still counts: only those mobs fire them, and a player
    who deflects one becomes its owner. Fire lands only where blocks were destroyed, so such an
    explosion lights none either. It also takes the objects a player placed off the entity list (item frames,
    paintings and leash knots, armor stands, boats and minecarts: `GriefingProtection#isPlacedObject`), so they
    survive with their contents; players and mobs are still hurt and pushed. TNT lit by redstone or a player, beds
    and respawn anchors keep breaking blocks.
  - **Per mob type:** `EntityMobGriefingEvent` names the entity but not the action, and every griefing check posts
    it, so denying it for a mob denies all of that mob's checks. It is denied only for mobs whose every check
    changes blocks (`GriefingProtection#TERRAIN_GRIEFERS`): endermen, ravagers, silverfish, the wither (also its
    wither roses), blazes (their fireballs' fire) and rabbits (carrot crops).
  - **Breaking blocks with their bodies:** `LivingDestroyBlockEvent` (posted by `CommonHooks#canEntityDestroy`) is
    cancelled for every entity but a player: zombies and vindicators breaking doors, the ender dragon flying
    through blocks, the wither breaking out. This is the action-specific hook for the zombie, whose griefing check
    also gates picking up items.
  - **Farmland:** `BlockEvent.FarmlandTrampleEvent` is cancelled for every entity but a player.

  Still allowed, as mixed or harmless cases: zombies breaking turtle eggs, a skeleton's arrows breaking decorated
  pots, chorus flowers or pointed dripstone, foxes picking sweet berries, sheep eating grass, snow golems leaving
  snow. Inside instances every mob is denied, which is intended there ([15.5](#155-instances)).
- Night Vision (called Dark Vision until RLM-295): a key (`client/input/NightVisionKey`, ¨ by default since the spell
  bar took H, "Toggle Night Vision" under Realmforge in the controls) sends `ToggleNightVisionPayload`; the server
  flips the sender's switch and confirms it on the action bar ("Night Vision On", "Night Vision Off"). Ours is
  vanilla's night vision effect, infinite and hidden (`MobEffectInstance.INFINITE_DURATION`, no particles, no icon),
  which tells it apart from a potion's, with its icon and its end; every player has it, switched on by default. The
  on/off state lives in the `realmforge:night_vision` attachment (copied on death) because effects do not survive
  death: the effect is reapplied on respawn and login. Milk and a totem of undying clear every effect
  (`LivingEntity#removeAllEffects`; NeoForge 26.1 has no effect cures any more), and each removal posts the
  cancellable `MobEffectEvent.Remove`: `NightVision` cancels it for ours while the switch is on, so only the switch
  removes it, `/effect clear` included. Switching on replaces a potion's night vision, which ours outlasts; switching
  off removes only infinite night vision, so a potion drunk while it is off stays. While the switch is on, every
  other night vision is refused: `LivingEntity#addEffect` would merge it into ours through
  `MobEffectInstance#update`, which copies the newcomer's particles and icon onto the infinite effect, so
  `NightVision` answers its `MobEffectEvent.Applicable` with `DO_NOT_APPLY` (a potion, a splash potion, a tipped
  arrow, suspicious stew, `/effect give`, any amplifier: night vision has no stronger level, and ours outlasts them
  all).

### 19.2 Configuration

`ModConfigSpec` only for operator and UI settings (instance limits, timeouts, debug flags, HUD options). Gameplay
numbers are content, so they are versioned, validated and tested. The client config exists (C3b): `client/ClientConfig`,
`config/realmforge-client.toml`, holds Auto Shoot ([9.5](#95-auto-shoot)), how the spell bar's presses wait, where the
spell bar goes and how big it is, and whether the Highlight Spell Target key toggles or is held
([11.6](#116-client-side)); the Realmforge config screen edits them ([18](#18-client-code-rendering-gui-input)). One exception: the
common config, `combat/CombatConfig`, `config/realmforge-common.toml`, holds the blocking rules
([9.3](#93-blocking-with-two-handed-weapons)), the in-combat window ([9.4](#94-in-combat), RLM-348, whose ticket
allowed content or config) and how little of a cast must be left for it to finish before the next spell
(`finishCastSeconds`, RLM-517, whose ticket asked for a config value, [11.6](#116-client-side)), because Matěj tunes
them while he plays (RLM-297) and NeoForge reloads the file when it changes. Once they settle they can move into
content.

### 19.3 Mixins and access transformers

Last resort, only where no event or API exists. Each one sits in `mixin/` (or the access transformer file) with a
comment saying why, and gets a test. A mod lists its mixins in `<modid>.mixins.json`, which `neoforge.mods.toml`
names under `[[mixins]]`. The core mod has sixteen: `RangedAttributeAccessor`, which raises attribute caps
([8.4](#84-caps)) and caps two of Apothic Attributes' down ([19.4](#194-optional-integrations)),
`PlayerBlockActionMixin`, which lets Adventure mode break the allowlist inside instances ([15.5](#155-instances)),
`PlayerExhaustionMixin`, which lowers a player's food exhaustion by their Stamina ([8.1](#81-the-attribute-set);
`StaminaGameTests`), `PlayerSprintMixin`, which keeps a player from sprinting under an effect with `no_sprint`
([11.4](#114-status-effects), RLM-754; `HindranceGameTests`), and `InventorySortingStacksMixin`, which keeps a stack that Inventory Sorting's sort would only
replace with an identical copy, so an open backpack stays open ([19.4](#194-optional-integrations), RLM-519;
`InventorySortingGameTests`). It targets another mod's class by name and is `@Pseudo`, so the core mod loads without
Inventory Sorting; with it, its injector is required, so a changed target fails at load. `MobStunMixin` skips a
stunned mob's AI step, as vanilla skips an immobile one's, so goals without control flags and brains wait too
([11.4](#114-status-effects), RLM-532; `StunGameTests`). `MeleeAttackGoalMixin`, `RangedCrossbowAttackGoalMixin`
and `CrossbowItemMixin` shorten the fixed waits of vanilla's melee and crossbow goals and a mob's crossbow draw by the attack speed our effects give the mob
([11.4](#114-status-effects), RLM-827; `IllusionerGameTests`). `NetherPortalBlockMixin` makes a standing Nether portal do
nothing with what stands in it ([15.1](#151-dimensions), RLM-773; `NetherPortalGameTests`): NeoForge's
`EntityTravelToDimensionEvent` comes only after vanilla built the exit portal on the other side.
Three keep at most two protection enchantments in a roll
([13](#13-items-gear-and-loot), RLM-537; `MagicProtectionGameTests`): `EnchantmentSelectionMixin` after vanilla's
`EnchantmentHelper#filterCompatibleEnchantments`, and `ApothicTableSelectionMixin` after Apothic Enchanting's
`ApothEnchantmentHelper#pickEnchantment` with `ArcanaEnchantmentDataAccessor` for its candidates' package-private
enchantment, the last two `@Pseudo` as above. `HolderSetNamedMixin` gives every named tag (`HolderSet.Named`) a
`CopyOnWriteArrayList` for the invalidation listeners that NeoForge patches in as a plain `ArrayList` (RLM-612;
`HolderSetListenersTest`). Vanilla parses a registry's entries on worker threads that share each tag through
`ConcurrentHolderGetter`, and every `neoforge:not`, `and` or `or` holder set they build adds a listener to the tag it
wraps, outside that getter's lock. Two structures whose biomes negate one tag raced on that list: a lost race threw
(`apotheosis:tower_sand` stayed unbound and the registry freeze failed the load, about one GameTest server start in
six), left a null that crashed the tag's bind, or dropped a listener. NeoForge's newest 26.1.2 build (26.1.2.126)
still has the plain list; once a pinned build fixes it, the mixin can be removed. `LivingEntityDeathSoundInvoker` reads any mob's protected
`LivingEntity#getDeathSound`, which a decoy plays as it bursts without dying ([11.3](#113-spell-entities), RLM-822;
`DecoyGameTests`): an access transformer would stop every subclass that overrides it from compiling.
Two keep our merchants' trading
fixed and level-free ([14.4](#144-merchants), RLM-285; `MerchantGameTests`): `VillagerSpecialPricesMixin` makes
`Villager#updateSpecialPrices`, private and called by every `startTrading`, do nothing for a profession in
`#realmforge:fixed_price` (Hero of the Village's discount is unconditional there), and `MerchantProgressBarMixin`
makes `AbstractVillager#showProgressBar` false for one, the flag of every offers packet. The QA mod has six, for dev
runs only: `GameTestServerMixin` gives the
GameTest world the data pack dimensions, which vanilla leaves out, and the wilds, `ChunkStatusTasksMixin` works out where
structures start in the wilds and the realms there ([20](#20-tests-per-layer)), `ServerLevelMixin`
makes `ServerLevel#areEntitiesLoaded` read false for a chunk a GameTest holds back (`HeldBackEntities`, with a
deadline, RLM-651), as while its entities still load on the entity manager's IO thread, which a test cannot otherwise
slow down, `ServerLevelAccessor` reads the level's private entity manager, so that the GameTest server can wait for
the entities of the chunks plots load with a limit of its own and past that held-back answer
([15.5](#155-instances), `GameTestChunkLoads`, RLM-677),
`MouseHandlerAccessor`, a client accessor (the config's `client` list), sets `MouseHandler`'s `xpos` and `ypos`, so
the QA mod's screenshot runs (`QaSpellTreeShots`, RLM-333) can put the cursor over a widget and a frame draws its
tooltip, since moving the real cursor under Xvfb reaches no window callback; it names its target by string, as the
package is outside `client/`, and
`MinecraftProfileLookupMixin`, a client mixin like it, retries the dev client's one profile
lookup at startup up to three times, 1 s and then 2 s apart (`ProfileLookupRetry`, RLM-570;
`ProfileLookupRetryGameTests`). Mojang's session server sometimes times out there, and vanilla then plays the whole
session with the account's default skin. It names `net.minecraft.client.Minecraft` by string and wraps an authlib
call, so it imports no client code; its target is the constructor's lambda `lambda$new$0`, and a Minecraft update
that renames it fails the dev client at load.

Access transformers live in `src/main/resources/META-INF/accesstransformer.cfg`, which ModDevGradle applies to the
Minecraft jar a project compiles against (its default location), and which `neoforge.mods.toml` lists under
`[[accessTransformers]]`, so FML applies it when the game loads: in a dev run (the runs live in `qa-mod/`, whose own
jar lacks the core mod's transforms), on the GameTest server and in the pack. The core mod's one opens
`LivingEntity#lastHurt` for the hurt cooldown ([9.1](#91-damage-pipeline)), `ServerPlayer#setShoulderEntityLeft`
and `Right` for the shoulder entities a realm trip leaves behind ([15.1](#151-dimensions)), `Holder.Reference#bindTags`
for the tag of raisable weapons ([9.3](#93-blocking-with-two-handed-weapons)), `Raids#raidMap` and `Raid#heroesOfTheVillage` for the raid waves
([16](#16-progression-and-quests), RLM-717; `RaidWaveGameTests`), vanilla's count of the monsters around each player
(`SpawnState#localMobCapCalculator` and `LocalMobCapCalculator`'s players and counts) for the monster cap
([15.1](#151-dimensions), RLM-937; `RealmSpawnGameTests`) and the client's
`LocalPlayer#sprintTriggerTime`, the double tap of forward that a cast which slows its caster clears
([11.2](#112-casting-server-authoritative); no GameTest reaches the client, so the playtest covers it, and
`CastGameTests` the server's half); the QA mod's opens `lastHurt` for `CombatGameTests` and `CombatStatGameTests`,
`damageContainers` for `CombatGameTests` and `WeaponBlockGameTests`, `Holder.Reference#bindTags` for
`WeaponBlockGameTests`, whose client rebinds the tag after its server's tag update, and
`SpawnState#localMobCapCalculator` for `RealmSpawnGameTests`, which fills up one player's count.

### 19.4 Optional integrations

`compat/<modid>/` (client parts in `client/compat/<modid>/`) runs only when `ModList.get().isLoaded(modid)`, with
an optional dependency in `neoforge.mods.toml`. Data-only integrations (Better Combat weapon files and its disable
tag, Xaero icons, FTB Quests files) need no code.

**The mob level in Neat and Jade** (RLM-338, RLM-166, RLM-340; Matěj, 2026-10-20). Both show a mob's level before
its name, `Lv. 20 Zombie`, from one function, `client/compat/MobLevelLabel`:

- **The colour** of the whole `Lv. 20` follows the mob's level minus the viewing player's: gray (`#AAAAAA`) from −4
  down, green (`#55FF55`) at −3, yellow (`#FFFF55`) from −2 to +2, orange (`#FF9933`, ours, not gold) at +3, red
  (`#FF5555`) at +4. From +5 the number gives way to a skull, `Lv.` in bold blood red (`#E02020`) and the skull glyph
  half a space after the dot, in the same blood red with black eyes (Matěj's playtest, 2026-10-22). The name is white
  and upright, a custom name too.
- **The text** `Lv. %1$s` is the XP bar's (`gui.realmforge.xp_bar_level`), so a mob's level reads like the player's
  own. The level comes from the mob's synced `realmforge:level` ([7](#7-player-state)); only a mob (`Mob`) with a level
  shows one, players and passive animals none. It is never written into a name, so death messages, name tags and other
  mods see the mob's own.
- **The skull** is our font `realmforge:symbols` (`assets/realmforge/font/symbols.json`) at the private-use code
  point U+E000 of its bitmap provider: a white skull with black eyes on the default font's 8×8 grid with palette
  colours, which the text colour tints (white takes it, black stays black). U+E001, a space of −3 pixels in its
  `space` provider, steps back into the bold space of `Lv. %1$s` (5 pixels), which halves the gap between the dot and
  the skull while the XP bar's text stays as it is. `rf gen` writes the font and its texture from
  `tools/realmforge_tools/generate/fonts.py`, and a JUnit test checks that the generated font holds the code points
  the label uses.
- **Neat** (`client/compat/neat/NeatCompat`, client only) has no API for it, but a usable hook: its mixin on
  `LivingEntityRenderer#extractRenderState` stores the card's name line in the render state (`NeatRenderState`,
  which it mixes into `LivingEntityRenderState`), and NeoForge runs the render state modifiers of
  `RegisterRenderStateModifiersEvent` after `extractRenderState` (`EntityRenderer#createRenderState`), so ours
  replaces that line. A card without a name line keeps Neat's. Neat hides vanilla's name tag while its card shows
  (its default `name_tag_render_behavior`, `WHEN_NO_HEALTHBAR`).
- **Neat's card above a custom mob** (W3, [14.2](#142-custom-mobs)): GeckoLib's renderer is no
  `LivingEntityRenderer`, so Neat's mixin never fills the card's state, though Neat draws a card after any
  renderer's `submit`. `client/compat/neat/NeatCard` runs `LivingEntityRenderer#extractRenderState` of an invisible
  living renderer (an empty model that never draws) on the mob's render state before GeckoLib's own extraction, so
  Neat fills the card as for any vanilla mob, and then sets the level line as above. Our renderers create it only
  while Neat is loaded.
- **Neat's card above a decoy** ([11.3](#113-spell-entities), RLM-822): Neat draws a mob of `#c:bosses` with a purple bar
  and a nether star, and any other hostile one with a red bar and the icon of its kind or none. So `NeatCompat` sets a
  decoy's bar colour, icon and whether the card shows from its owner; the rest of the card is equal already.
- **Jade** (`compat/jade/JadeCompat`, a `@WailaPlugin` that Jade finds itself, with its client part in
  `client/compat/jade/MobLevelTooltip`): an entity component provider replaces the name line that Jade's own provider
  adds (`JadeIds.CORE_OBJECT_NAME`, priority −10100), running after it at the default priority. It is required, so
  Jade's settings list no switch for it and it needs no text of ours.
- The core mod compiles against the pack's builds of both (`compileOnly` in `mod/build.gradle`, read from their
  `pack/mods/*.pw.toml`), so an update that changes a hook fails the build, not the game; `neoforge.mods.toml` names
  both as optional dependencies. Neat's is bounded, `[26.1.2-48,26.2)` (RLM-380): the core mod is also released on
  its own (ADR 0008), and a Neat build outside the range stops the game at load with a dependency error, where a
  changed `NeatRenderState` would fail with a `NoSuchMethodError` the first time an entity renders. The range is the
  smaller guard than catching a `LinkageError` in `NeatCompat`: one line, checked before any code runs, and Neat's
  builds for another Minecraft version need a recompile anyway. A later 26.1 build that changed the interface would
  still pass it; the pack's own Neat updates are caught at compile time.

**Better Combat and Sword Blocking Mechanics** (RLM-297, [9.3](#93-blocking-with-two-handed-weapons)):
`compat/bettercombat/TwoHandedWeapons` reads Better Combat's weapon registry (`WeaponRegistry#getAttributes`) to put
its two-handed weapons into Sword Blocking Mechanics' tag of raisable weapons, compiled against the pack's Better
Combat build like Neat and Jade. Sword Blocking Mechanics needs no code of ours: `combat/WeaponBlocks` names its tag by
id, and a data file in the core mod's resources, `data/swordblockingmechanics/tags/item/can_perform_sword_blocking.json`,
replaces its default (every sword) with an empty tag. That is a setting of another mod's data, not content, like the
Apothic Enchanting fix below; `neoforge.mods.toml` loads the core mod after Sword Blocking Mechanics, so our file
wins. Both are optional dependencies.

**Pick Up Notifier** (RLM-308; Matěj's playtest, 2026-10-23): its list of pickups starts at the middle of the
screen's right edge and grows downwards. The mod anchors the list at a corner or an edge's middle; a middle anchor
centres the whole list, which then grows both ways, and a top corner sits a fixed number of GUI pixels below the top
edge (`offset_y`), mid-screen at one window size and GUI scale only. So the pack's config picks the top right (pack
README, "Configuration"), and `client/compat/pickupnotifier/PickUpListPosition` sets that offset to half the GUI
height (`Window#getGuiScaledHeight`) every client tick (`ClientTickEvent.Post`), in the mod's loaded config object
(Puzzles Lib's `ConfigHolder`), which its renderer reads every frame; the file keeps its own value. It waits until
the config is loaded (`ConfigDataHolder#isAvailable`; earlier, Puzzles Lib logs an error and hands out a default copy)
and leaves any other corner alone. The core mod compiles against the pack's builds of Pick Up Notifier and Puzzles
Lib; `neoforge.mods.toml` names Pick Up Notifier as an optional client dependency.

**Inventory Sorting and Sophisticated Backpacks** (RLM-519,
[ADR 0065](decisions/0065-inventory-sorting-leaves-backpacks-in-their-slots.md)): with a backpack open from the
inventory, `;` over the player's slots sorts the inventory through Inventory Sorting, and a sort that moved the
backpack, or wrote it back as another stack object, closed its screen: Sophisticated Core closes a backpack opened from
a slot when that slot's stack is no longer the one it opened (`BackpackContainer#storageItemHasChanged`). Two parts keep
it open:

- `client/compat/inventorysorter/BackpacksStayInPlace` adds a sort priority rule, every backpack tier with the
  position `ignore` (`compat/inventorysorter/BackpackSortRule`), to Inventory Sorting's loaded client config on every
  join, on `ClientPlayerNetworkEvent.LoggingIn` at the highest priority, before Inventory Sorting's own listener sends
  the rules to the server, which sorts by them. Inventory Sorting writes its whole loaded config, our rule included,
  into the player's `config/inventorysorter.json` the next time it saves it (its config screen, the sort button's
  toggle, settings synced back from `/invsort`, the missing-server warning); the player's own rules stay, and
  `BackpackSortRule.isMissing` never adds ours twice (RLM-558). The pack ships no copy of that file, which would
  overwrite them. Like Pick Up Notifier's, it changes the mod's
  loaded config, compiled against the pack's build (`compileOnly`, read from `pack/mods/inventory-sorting.pw.toml`),
  and runs only while both mods are loaded; `neoforge.mods.toml` names Inventory Sorting as an optional client
  dependency.
- `mixin/InventorySortingStacksMixin` ([19.3](#193-mixins-and-access-transformers)): an ignored stack keeps its slot,
  but Inventory Sorting writes a copy of it back; the mixin leaves a slot alone whose sorted stack matches the stack
  there (`ItemStack#matches`), so the backpack keeps its very stack.

Which side a press of `;` sorts is the mods' own split ([ADR 0062](decisions/0062-backpack-keys-and-alt-k-amend-the-pack-defaults.md)):
Sophisticated Core over a backpack slot or no slot, Inventory Sorting (the 27 main slots, never the hotbar or the
armour) over the player's own. `InventorySortingGameTests` run the pack's Inventory Sorting with the rule (`/invsort
priority add`, `/invsort sortme`): both backpacks keep their slots and the same stacks while the rest sorts to the
front, and without the rule a lone backpack moves.

**FTB Teams' parties are off** (RLM-206,
[ADR 0053](decisions/0053-target-dummies-in-the-pack-worldedit-for-building-and-no-ftb-teams-parties.md)): FTB Quests
keeps quest progress per FTB Teams team ([16](#16-progression-and-quests)), so a party would hand its realm unlocks and
chapter advancements to everyone who joins. `compat/ftbteams/FtbTeamsParties` sets FTB Teams' own switch for packs with
parties of their own, `FTBTeamsAPI.api().setPartyCreationFromAPIOnly(true)`, at common setup (FTB Teams hands out its
API from its constructor): `/ftbteams party create` and the My Team screen's Create a Party refuse every player,
operators included, and only code through its API could create one, which nothing in the pack does. Without a party
nobody can invite anyone or join one, so progress stays per player until our own parties (RLM-68) share quests by
Matěj's rule (RLM-156). FTB Teams' server config has no such option. The core mod compiles against the pack's build
(CurseMaven, read from `pack/mods/ftb-teams-forge.pw.toml`) and loads after it, so our wording of its refusal
(`ftbteams.party_api_only`, below) replaces its own; `FtbTeamsGameTests` check the command, for a player and an
operator, the My Team screen's permission and an invite.

**Other mods' texts, fixed** (RLM-382, RLM-206): a text another mod lacks, or words wrongly for this pack, goes into
`mod/src/main/resources/assets/<mod id>/lang/en_us.json`. The game merges the language files of every namespace and
every pack, a later pack winning a key both define, so a file there adds a missing key, and replaces one when the core
mod loads after that mod (`ordering = "AFTER"` in `neoforge.mods.toml`). Like the data fixes below, it is no content of
ours, so it stays out of `content/` and the generated `lang/en_us.json`.

- **Key Binds headers:** since 1.21.9 a key category is a `KeyMapping.Category` whose header is the translation of
  `key.category.<namespace>.<path>` (`Category#label()`). Crafting Tweaks, Apotheosis and Placebo ship only the old
  `key.categories.*` keys, so Key Binds showed their raw keys; the core mod adds `key.category.craftingtweaks.default`,
  `key.category.apotheosis.keys` and `key.category.placebo.keys`. Just Zoom needs none: a mixin of its own labels its
  category. The QA mod's dev client checks every header at the title screen (`client/keybinds/QaKeyCategories`, which
  reads `label()` as the screen does) and logs an error for a raw one; `QaKeyBindShots` saves the screen page by page
  for an agent ([dev setup 3.3](dev-setup.md#33-in-wsl-quick-checks)).
- **FTB Teams' refusal:** `ftbteams.party_api_only`, which FTB Teams shows for the refused command and screen, reads
  "Parties are off in Realmforge: your quests and realm unlocks stay your own." instead of FTB Teams' "In this modpack
  you cannot create party teams directly!".

**Apothic Attributes** (RLM-271, [ADR 0038](decisions/0038-apotheosis-carries-gear-rarity-affixes-gems-and-enchanting.md))
is Apotheosis's attribute library, with a crit and a dodge of its own that would roll next to ours
([9.1](#91-damage-pipeline)). `compat/apothic_attributes/ApothicAttributesCompat` switches both off, looking its
attributes up by id, so the core mod has no compile-time dependency on it:

- every entity type gets its crit chance 0 and crit damage 1.0 as base values (it adds them at 5 % and 150 %),
  through `EntityAttributeModificationEvent` at LOW priority, a phase FML runs after every mod's NORMAL listeners;
- its crit damage is capped at 1.0 and its dodge chance at 0 at common setup (`RangedAttributeAccessor`,
  [8.4](#84-caps)), so nothing lifts them. Its crit adds damage only above a crit damage of 1, and its dodge rolls a
  random float against the dodge chance, which at 0 dodges only on a float of exactly 0 (once in 2^24 rolls). Since
  RLM-272 Apotheosis's own data grants our crit and dodge instead (below); the caps stay, as they cost nothing and
  guard against another mod's data or a later Apotheosis release that grants Apothic Attributes' again.

**Its Bleeding is not in the pack** (RLM-600; Matěj, 2026-11-03: Rend and Deep Wounds are the only bleeds, each an
effect of its own, RLM-601). Apotheosis's Bloodletting and Devilish affixes are off and its Tyrannical gem has no bow
bonus (below), so nothing gives `apothic_attributes:bleeding`; RLM-579's conversion of it into a stack of our Bleeding
is gone with them, and so is our Bleeding, split into Rend's and Deep Wounds' effects (RLM-601). An item that rolled Bloodletting before keeps the entry in its affixes and loads without an error,
but Apotheosis skips an affix its registry no longer has (`AffixHelper#getAffixesImpl`), so the item shows and does
nothing of it. `ApotheosisBleedGameTests` check every affix and gem bonus the game loads, the Tyrannical gem in a bow,
and such a sword's hit.

The pack's config (`pack/config/apotheosis/`) sets its protection and armor formulas to vanilla's and turns its
attributes panel off; Apothic Enchanting's inlined enchantment descriptions are on, because it replaces the
enchantment tooltip that Enchantment Descriptions hooks into, and shows Enchantment Descriptions' texts itself. The
QA mod's dev runs load them with the rest of the pack (ADR 0042) and copy `pack/config/` into their config folders
(`seedPackConfig`), and `ApothicAttributesGameTests` check that its crit and dodge never fire, also with its crit and
dodge modifiers on the attacker and the target.

**Their data, fixed and fitted** (RLM-271, RLM-272,
[ADR 0063](decisions/0063-apotheosis-data-is-fitted-from-a-pinned-snapshot.md)). The core mod declares an optional
dependency on Apotheosis and Apothic Enchanting with `ordering = "AFTER"`: FML sorts the mod files by those edges, and
NeoForge stacks the mods' data packs in that order, so a file of ours replaces theirs at the same path.

- **Apotheosis's data** starts from a snapshot of its own (`tools/id_universe/apotheosis-<version>.json`, written by
  `rf ids apotheosis` from the jar the pack pins), because Apotheosis reads our file instead of its own and merges
  nothing: every file we write holds a whole entry. `realmforge_tools/apotheosis.py` applies `content/`'s changes
  ([6.2](#62-what-each-content-type-becomes)): an entry of `apotheosis_affixes/`, `apotheosis_gems/`,
  `apotheosis_tier_augments/` or `apotheosis_rarities/` switches one entry off or replaces some of its top-level
  fields, then the stat remaps of `apotheosis_stat_remaps/` replace an Apothic Attributes stat with ours wherever an
  affix, a gem bonus (`attribute`, `multi_attribute`, `all_stats`) or a tier augment grants it, or switch it off
  there. Every entry that changed is written to Apotheosis's own path (`data/apotheosis/apotheosis/<kind>/<path>.json`);
  a switched-off one is a file whose `neoforge:never` condition makes Placebo, Apotheosis's data loader, skip it with
  a trace log only (`JsonUtil#checkConditions`). The first entry change is Lucky, whose `apotheosis:charm` loot
  category exists only with Curios: without it Apotheosis skipped the whole affix with an error on every load.
- **The stat remaps** (RLM-272): crit chance, crit damage, armor pierce, armor shred, lifesteal, overheal, dodge chance
  and cooldown reduction point at ours, in every affix, gem and tier augment; Warlord's crit damage, a share of Apothic
  Attributes' base of 1.5, becomes an `add_value` of 1.5 times it, as ours is the bonus over a hit (`source_base`).
  Protection pierce and shred are switched off (Runebreaking, Nullifying, the gems' bonuses with them, the monsters'
  Summit and Pinnacle augments): we have no protection pierce (RLM-159 rejected, RLM-170). Healing received (RLM-233), the ranged stats (RLM-235), the
  elemental damage stats and Experience Gained stay Apothic Attributes': vanilla XP pays for reforging, and our XP
  multiplier is character XP (Matěj, 2026-10-29). The monsters' tier augments give our armor pierce, which every mob
  has, with armor shred and lifesteal, for its gear too (`combat/MobCombatStats`, [8.1](#81-the-attribute-set)); a
  tier augment skips a mob without its attribute (`AttributeAugment#apply`).
- **Reduction affixes become our resistances** (RLM-233): Apotheosis's `damage_reduction` affixes are no attributes,
  so the sheet could not show them, and their damage-type matching is Apotheosis's own. Blast-Forged, Blockading,
  Deflective and Feathery become attribute affixes (`to_attribute` in `content/apotheosis_affixes/`) of our Explosion,
  Physical, Projectile and Fall Resistance, with Apotheosis's reduction shares as `add_value` amounts and its
  categories and slot kinds kept, so they roll on the same items, in the same slots, as often as before; the damage
  pipeline applies them by damage type tag ([9.1](#91-damage-pipeline)). Grounded and Runed are off (RLM-232).
- **Affixes of our own** (RLM-557): `apotheosis_new_affixes/` writes new entries, not changes, to
  `data/realmforge/apotheosis/affixes/<id>.json`, where Apotheosis's affix registry finds them as `realmforge:<id>`,
  since Placebo's data loader reads that folder in every namespace: `apotheosis:attribute` of the `stat` kind, a stat of
  ours as an `add_value`, loot categories of ours only, values per rarity (`{min, max, step}`, Placebo's bounds form of
  `StepFunction`, or a fixed number, which is what a range of no width must be: its constructor refuses zero steps).
  Apotheosis names an affix by `affix.<id>` before an item's name and `affix.<id>.suffix` after it (`Affix#getName`), so
  both go into our lang. The `basic_effect` and `ability` kinds need Java (RLM-562).
- **Gem bonuses for wands and robes** (RLM-547, RLM-548; Matěj's picks on RLM-536, 2026-10-30, decisions G2 and G3,
  [gear design](design/gear.md#gems)): a gem fits an item only with a bonus for the item's loot category
  (`GemInstance#isValid`), so until these no gem fit a wand or a robe. `apotheosis_gem_bonuses/` writes Apotheosis's
  own extra gem bonuses, `data/realmforge/apotheosis/extra_gem_bonuses/<id>.json` (`ExtraGemBonusRegistry`: the gem and
  a list of bonuses in its gem format), which `GemRegistry#onReload` appends to each gem after loading it, so no gem
  file of Apotheosis's is replaced. Both registries sync to clients through their codecs (Placebo's
  `RegistrySerializer.synced`), and a remote client appends them too; an integrated client shares the server's
  gems. A bonus for a category the gem already covers would fail with only a
  warning (`Gem#validateBonus`: "categories overlap"), so validation refuses one, against the fitted gem, and the
  GameTest log and the pack boot fail on that warning (`gamelog.APOTHEOSIS_FAILING_WARNINGS`). **Gem class names:** a gem's tooltip
  names each bonus's class by `gem_class.<key>`, and the sync's codec writes a class of one loot category as the
  category alone (`GemClass#toEither`), so a client of a dedicated server rebuilds its key from the category's path. A
  bonus for one category is therefore written as the category (`"gem_class": "realmforge:wand"`), keyed `wand` on
  every side, and the pipeline names it `gem_class.wand` by the loot category's plural ("Wands",
  `texts/loot_category.yaml`); one of Apotheosis's categories is named by its lang. A class of several categories keeps
  its key: ours are written as `{"key": "realmforge.<key>", "types": [...]}`, named by the texts
  `gem_class.realmforge.<key>` (`texts/gem_class.yaml`). `ApotheosisGemGameTests` run every loaded extra bonus's class
  through that codec and find its name in the game's language; RLM-672 looks at the tooltip on a dedicated server's
  client. A `like` bonus is a copy of the fitted gem's own bonus for another
  category with our gem class, which keeps the robes' bonuses the armor's through Apotheosis updates and the stat
  remaps, and gives a wand the "as its weapons" ones (Samurai's crit chance, Warlord's crit damage, Splendor's
  Experience Gained). A gem bonus's modifiers apply in the category's slots (`LootCategory#getSlots`): a wand's in the
  main hand, a robe's in its armor slot. The wand bonuses: 14 gems, spell stats in place of a weapon's (Ballast's flat
  Spell Power, Combatant's Spell Power %, Breach's, Verdant Ruin's and Molten Breach's Spell Penetration, Brawler's Cast
  Time Reduction, Lightning's Cooldown Reduction, Slipstream's Mana Regeneration, the schools' powers from Lunar, Solar
  and Tyrannical); Guardian, Earth, Royalty, Blood Lord, Inferno and Mageslayer have none, so they fit no wand, and
  Endersurge fits everything already. The robes take every armor bonus, copied, with Matěj's swaps (Armor and
  Toughness to Magic Shield, Toughness % to Magic Shield %, Attack Damage % to Spell Power %, Inferno's fire damage to
  Fire Power); max health stays as on armor (RLM-511, RLM-565). Slipstream gets a head bonus for helmets and the robe
  head (half its boots' Dodge Chance), and Royalty's helmet all-stats (through `apotheosis_gems/`) and its robe head
  copy add our caster stats, never a resistance (mob-only stats, RLM-233). Only attribute bonuses are new: Apotheosis's
  special bonuses fire on melee hits, arrows and being hurt, never on a spell; a robe's copy of one (Mageslayer's heal,
  Verdant Ruin's magic reduction) acts as on armor.
- **Removed recipes** come from `content/recipe_removals/`: a file at the recipe's own path with the `neoforge:never`
  condition, which NeoForge's recipe loader skips. Apotheosis's potion charms are the first (its crafting recipe and
  Apothic Enchanting's infusion; Matěj dislikes them by design, RLM-205). Apotheosis's client still marks a potion
  that could not become a charm with "Cannot be converted into a Potion Charm."; `client/compat/apotheosis/
  PotionCharmTooltip`, an `ItemTooltipEvent` listener at the lowest priority, drops that line (its key
  `misc.apotheosis.blacklisted_potion`) after Apotheosis added it, so no tooltip names the missing item (Matěj,
  2026-10-29).
- **Mythic shows as Legendary**: the rarity's name and the two texts that say mythic are in the core mod's
  `assets/apotheosis/lang/en_us.json` (texts of other mods, above).
- **The affix set of Matěj's review** (RLM-232, [the design](design/apotheosis.md#the-affix-set)): 33 affixes are off,
  the review's 29, Executing, Runed, and RLM-600's Bloodletting and Devilish; Giant Slaying and Acidic lose their Pinnacle-only weight; eight affixes roll
  from Rare; Rare gets a chanced ability slot, 25 %, next to its rules; every world tier's cap on Apothic
  Enchanting's max Eterna is off.
- **Rarity overrides** (RLM-232): Apotheosis rolls a rarity's rules for every loot category unless a rarity override
  names other rules for one, and a slot that finds no affix of its kind left for the item's category logs `Failed to
  execute AffixLootRule (no affixes available)` at ERROR and rolls nothing (`LootRule$AffixLootRule#execute`). An
  entry of `apotheosis_rarity_overrides/` caps a category's slots of each kind at the rarities it lists: their rules
  are the fitted rarity's (or those of Apotheosis's own override for the category, shears' the only one) with the
  surplus slots dropped, chanced ones first, at `data/apotheosis/apotheosis/rarity_override/<namespace>/<path>.json`,
  the path Apotheosis reads the category from (`RarityOverrideRegistry#validateItem`). The review left three
  categories short (Matěj, 2026-10-31: skip the slots they have nothing for): helmets keep no ability and one basic
  effect at Rare, Epic and Legendary (Runed and Blinding are off, Deflective is left), boots no ability at Rare
  (Unhurried rolls from Epic), shears one basic effect at Epic and Legendary (Gardening and Leaf-Forming are off,
  Radial is left). Validation also refuses an affix that stays on and names a switched-off one in its exclusive set,
  which Apotheosis logs at ERROR on every load: Unbound's no longer names Winged.
- **Apotheosis's license** (RLM-524): Apotheosis is MIT, its code and the data its generators write; the jar's
  metadata keeps its assets All Rights Reserved, and we copy none of them. MIT asks that its notice goes with every
  copy, so `rf ids apotheosis` records the license's text in the snapshot (the jar carries no license file: it comes
  from Apotheosis's repository at the release's commit, `SOURCE_COMMIT`), and `rf gen` writes it with a `NOTICE` of
  ours to `META-INF/third_party/apotheosis/`, next to the imported rooms' ([15.4](#154-rooms)). `ApotheosisNoticeTest`
  (JUnit) finds both in the built resources.

**Our loot categories** (RLM-273): `compat/apotheosis/ApotheosisCompat` registers `realmforge:wand` in Apotheosis's
category registry (`Apoth.BuiltInRegs.LOOT_CATEGORY`, a NeoForge registry) for `#realmforge:wands`, its stats in the
main hand (`ALObjects.EquipmentSlotGroups.MAINHAND`). Apotheosis files an item under the first category, by priority,
whose test it passes, unless its data map `apotheosis:loot_category_overrides` names one (`LootCategory#forItem`);
`melee_weapon` takes anything whose default modifiers give more than 1 attack damage in the main hand, our wands (2 to
5) too, so the wand category takes Apotheosis's default priority, 1000, before `melee_weapon`'s 2000. Its name and
plural, which gem tooltips and the reforging screens show, are `loot_category.realmforge.wand` and `.plural`
(`content/texts/loot_category.yaml`). No affix lists it yet, so a wand never rolls a melee affix; its own affixes are
RLM-562's, and the curios' categories RLM-556's.

**The robe categories** (RLM-546; Matěj, 2026-10-30, RLM-536 decision G2): Apotheosis files any item whose
`EQUIPPABLE` slot is an armor slot as armor, our robes too, so armor affixes and armor gem bonuses (Guardian's armor,
Tyrannical's toughness) would reach them against the caster rule of no armor, and a gem has one bonus per category,
so the robes' own bonuses (RLM-548) need categories of their own. `realmforge:robe_head`, `robe_chest`, `robe_legs`
and `robe_feet` take their armor slot's group (`ALObjects.EquipmentSlotGroups.HEAD` and so on) and a test that passes
nothing: the pipeline files every armor piece of ours, all of it the caster's, under its slot's robe category in the
data map, which NeoForge merges with Apotheosis's own file, so the order of the tests never matters. Their names and
plurals ("Caster Robes") are in `loot_category.yaml`; sockets come from the rarities' rules, which apply to every
category, and salvaging goes by rarity, not category. **The robes' affixes** (RLM-557, [the gear
design](design/gear.md#caster-robes-and-wands)) are data only: seven of ours (Sorcerous, Deep, Flowing, Warded, Fiery,
Frozen and Arcane-Touched, on all four categories) and every kept armor affix of Apotheosis's that gives no armor, whose
`categories` or `types` add the robe of each armor slot it lists (`apotheosis_affixes/`), Timekeeping on the head and
chest; Ironforged, Adamantine and Steel Touched stay off them. An effect affix fires on a robe as on any armor, as
Apotheosis's being-hurt hook walks the target's equipment whatever its category (`EnchantmentHelperMixin`), and Unbound's
flight is the attribute that arena flight reads, whichever piece grants it. **No empty slots:** a slot that finds no affix of its kind logs an error
and rolls nothing, so the robe head skips what a helmet skips (no ability, one basic effect at Rare and above) and the
robe feet every ability slot: Apotheosis hard-codes Unhurried, the boots' one ability, to its own boots category
(`AttributeToggleAffix#canApplyTo`). The chest and legs need no override. The wand has no affix yet, so its rarity
override (`content/apotheosis_rarity_overrides/`, `no_affixes`) drops every affix slot at every rarity: it reforges into
a rarity, sockets and durability, and Apotheosis logs no "no affixes available" error, which it did before. The core mod compiles against the pack's Apotheosis, Apothic
Attributes, Placebo and Apothic Enchanting (`compileOnlyApi` in `mod/build.gradle`, which hands them to the QA mod),
and registers the categories only when Apotheosis is loaded.

`ApotheosisGameTests` check the fitted data in the game, through Apotheosis's own commands and its ids, as a player or
a data pack reaches them: an Intricate sword raises our crit chance and nothing of Apothic Attributes', a switched-off
affix cannot be applied, a Summit monster gets our armor pierce and no protection pierce, every mob has the three
combat stats, a mob's lifesteal heals it, and no potion charm recipe loads. `ApotheosisLootGameTests` read
Apotheosis's registries and loot code through `ApotheosisLoot`, which holds every Apotheosis type out of the GameTest
classes, as `QuestBook` does for FTB Quests ([16](#16-progression-and-quests)), since the lean dev client runs without
Apotheosis: the review's affixes are off, its Rare rolls apply (Giant Slaying adds its Rare
value) and Magical stays Epic, about a quarter of Rare swords carry one ability, every loot category of Apotheosis's
rolls at every rarity at Haven and Pinnacle (the GameTest log then holds no `AffixLootRule` error) with no ability on a
helmet or a Rare boot and at most one basic effect on a helmet or shears, no tier caps max Eterna, every wand is
`realmforge:wand` with no affix to roll and rolls every rarity at Haven and Pinnacle with no affix and no error, every
robe piece is its slot's robe category and no armor (a Guardian gem fits only the robe chest and legs, through its robe
bonus), what can roll on each piece is the
gear design's list, exactly, and robes rolled at every rarity at Haven and Pinnacle fill their stat slots from it with no
armor affix and no error, while a worn robe's Sorcerous, Fiery and Warded add their stat, and held ones nothing.
`ApotheosisGemGameTests` (through `ApotheosisGems`) socket gems into a player's chestplate against our school hits
([9.1](#91-damage-pipeline)), and our extra bonuses into a wand (a Ballast's Spell Power and no Attack Damage, a
Samurai's crit chance, an Earth gem and a Guardian refused), a robe (a Guardian's Magic Shield and no Armor, a
Warlord's Spell Power %) and a helmet and a robe head (Slipstream's Dodge Chance, Royalty's all-stats on Spell Power).
- **Area mining** (RLM-559): Apotheosis's Radial and Super-Massive (`RadialUtil#breakExtraBlocks`) break the blocks
  around the one a player breaks through `ServerPlayerGameMode#destroyBlock`, so each posts `BreakBlockEvent` and
  meets Adventure mode, and an instance's protection refuses them ([15.5](#155-instances)). Vanilla checks
  `Level#mayInteract` (spawn protection and the world border) only for the block a player starts breaking, so
  `world/BlockBreakGuard` cancels every break event that fails it. `AreaMiningGameTests` break a stone with a Mythic
  Radial pickaxe outside an instance (3 by 3 breaks) and a cobweb inside one (no room block breaks), and post a break
  past the world border. The realm tool tiers (RLM-194, M4) cap every block it breaks once they exist, and Skyhearth
  refuses them all.
- **Apothic Enchanting's stale list of loot modifiers** (`data/neoforge/loot_modifiers/global_loot_modifiers.json`,
  the NeoForge 21.1 format) is replaced by a file in the core mod's resources whose `neoforge:never` condition makes
  NeoForge skip it quietly. NeoForge 26.1 reads every file in `loot_modifiers/` as a modifier and logged an error for
  that list; the warden tendril modifier it names loads on its own. It is a fix for another mod's data, not content,
  like the instances dimension the code needs ([15.1](#151-dimensions)).

The pack boot and the GameTest log allow none of these errors, so a mod update that brings one back fails them.

Checked against our systems (RLM-271), with nothing to fix:

- **Better Combat's reach** is the player's entity interaction range, which includes Apotheosis's reach affix,
  plus the weapon preset's range bonus; only bows and crossbows have a fixed range. Its swing timing reads the attack
  speed attribute, so attack speed affixes change it as they should.
- **Mob health:** Apotheosis keeps a mob's share of health when it adds tier augments on join, and W1 refills a
  new mob to its maximum on join ([14.1](#141-mob-levels)), so a fresh mob ends at full health in either order.
- **Damage-type tags:** Apotheosis adds tags to single damage sources (its Magical arrows and Thunderstruck count
  as magic or lightning and bypass armor). Our school check reads the damage type, not tags, so such a hit is no
  school hit; our armor formula honours `#minecraft:bypasses_armor`, and our dodge still applies to the arrow.
- **Wands with Better Combat** (RLM-273): Better Combat gives every item whose id matches `staff|wand|sceptre|stave|rod`
  its `bettercombat:wand` preset (a one-handed stab, `FallbackConfig`), our wands too, and times the swing by the
  attack speed attribute. With their own loot category no attack speed or reach affix reaches a wand, so nothing
  changes there.

### 19.5 Performance

- Event handlers exit early (side, entity type, dimension) before doing work.
- No per-tick loops over all entities; periodic checks are throttled.
- Derived values are cached and invalidated by events.
- Dungeon building runs under a per-tick time budget.
- The network carries changes, not full state every tick.
- A spark profile before every release; nightly profiles later ([ADR 0010](decisions/0010-testing-strategy.md)).

### 19.6 The welcome message and the version

On joining a world, once per login (`PlayerEvent.PlayerLoggedInEvent`, never on a respawn or a dimension change), a
player gets one chat line from `core/WelcomeMessage`: "Welcome to Realmforge v0.0.1 (Alpha)" (RLM-520, Matěj's format
of 2026-10-29), the same everywhere, the dev client included.

- **The version** is the mod's own, from its metadata (`IModInfo#getVersion`), without the jar's `+mc<minecraft>`
  suffix. Its source is `mod_version` in `gradle.properties`; the pack's version in `pack/pack.toml` names the same
  version, and `tools/tests/test_versions.py` keeps the two equal. The mod's version, not the pack's, because the
  server sends the line and only the mod's metadata is in the game. It changes only when the roadmap's
  next version is reached: 0.0.1 until v0.1.0, which is a step and not a release
  ([ADR 0086](decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)), each later milestone a
  minor version, the complete v1 1.0.0.
- **The phase** is `mod_phase` next to it: Alpha until the game is feature-complete, then Beta, then empty from v1.0.0,
  which leaves out the parentheses (`message.realmforge.welcome` instead of `welcome_phase`). `neoforge.mods.toml`
  hands it to the mod as the property `phase` (`[modproperties.realmforge]`, `IModInfo#getModProperties`).
- **FTB Library's "Hello from FTB Library!"** shows only in a development environment (its `Platform#isDev` is
  `!FMLEnvironment.isProduction()`), never in the pack, and has no config. The QA mod's dev client drops it
  (`qa/client/FtbLibraryGreetingFilter`, `ClientChatReceivedEvent.System`), so the dev client shows only our line too.
- `WelcomeGameTests` log a player in and read the chat lines it was sent: one welcome line with the mod's version and
  phase, none on a respawn, and FTB Library's greeting matched by the filter's check; `WelcomeMessageTest` checks the
  line's shape.

## 20. Tests per layer

| What | Where | M1 examples |
| --- | --- | --- |
| pure logic | JUnit in `mod/src/test` | damage formula, spell point rules, dungeon planner fuzzing, boss phase machine, XP curve |
| content | pytest in `tools/tests` | schemas, references, semantic rules, guardrails, spell tree validity |
| data against codecs | GameTest server start, data errors in its log (`uv run rf gametest-log`), generated expectations | every spell decodes; every generated loot table, recipe and advancement loads; ids and key fields match |
| behaviour in a world | GameTests in `qa-mod` | firebolt damages a dummy by the expected amount; the level stops at the cap; the chapter advancement raises it; the boss enters phase 2 at 70%; an instance is built, entered and cleaned up |
| client isolation | pytest import check (`tools/tests/test_client_isolation.py`); dedicated GameTest server | - |
| whole pack | `uv run rf pack-boot`: the CI jobs `pack-boot` and `pack-boot-client` boot the pack plus our jar with NeoForge's self tests ([ADR 0018](decisions/0018-pack-boot-tests.md)) | server and client load (with and without the optional mods, when the pack has any); no unexplained ERROR line |
| balance | Python simulation (M3) | time to kill per class and level, boss phase survival, time to item |

The QA mod grows with the features: `/qa` commands (level, class, spell points, gear presets, boss at phase N, enter an
instance with a given seed, reset cooldowns, god mode), a training dummy with a DPS meter, and a combat log file
that agents can read. So far:

- `/qa instance enter|leave|build|free|list|bench` from spike 3, `/qa instance complete` and
  `/qa instance timer <seconds>` from W4d (complete your run; set its portal to close that many seconds from now,
  [15.5](#155-instances)), and `/qa state show|reset [<entity>]` from F3, which prints or clears the player state
  attachments ([7](#7-player-state));
- `/qa dungeon plan|build|enter <type> [<seed>]` (W4a, W4b): plan a layout of a dungeon type, with a top-down map
  and a legend in the server log, build it into a plot for a fly-through, or build it and move in at its entrance
  without a portal or a timer; without a seed a random one is drawn and named
  ([15.3](#153-generation-pure-first-then-minecraft), [15.5](#155-instances)); inside a run, `/qa dungeon ending`
  (RLM-744) moves you into the room that ends it;
- `/qa room show <name> [markers|open|seed <n>]`, `next`, `list`, `enter`, `save` and `leave` (RLM-781): walk through a
  designed room in creative (one with chance tables of its own shows another draw of its chests and barrels each time,
  or the seed's), go on to the next one, come back to it as it was left, or save it with its changes
  ([15.4](#154-rooms));
- `/qa stats set <stat> <value> [<players>]`, `/qa stats reset|show` (F4b: points for a primary stat, percent for a
  share; `reset` puts the base value of every one of our stats, `GeneratedStats.ALL` with the primaries, back to its
  default and recomputes the stat rules, and leaves the gear and its modifiers, the race and class bonuses, vanilla's
  and Apothic Attributes' attributes, and the effects as they are, so a handoff's stat-dependent check starts its
  command block line with it, [flow: Reaching the state](ai-development-flow.md#reaching-the-state), RLM-577) and
  `/qa level <level> [<entity>]` (a player with a character gets exactly the character XP of the level, quietly, so
  the level follows up to the level cap, C2; another player or a mob gets the `realmforge:level` attachment, which XP
  and loot read; a hostile mob also gets the scaling of the level, W1, and a player's race and class bonuses follow
  it, C1). The core mod's operator command `/realmforge xp add|quest|set|query` ([10.2](#102-leveling)) gives, sets or shows
  character XP, and vanilla's `/advancement grant @s only realmforge:chapter/chapter_1` completes chapter 1;
- `/qa mob [<entity>]` (W1): a mob's level, health over its maximum with the multiple its level added, armor with the
  points its level added, and the damage multiple of its hits; without an argument, the nearest hostile mob within
  32 blocks. The training dummy joins at level 1, which adds nothing;
- `/qa character show|reset [<player>]` and `/qa character create <race> <class> [<player>]` (C1): reset removes the
  character, so the creation screen opens again (the starting kit's items stay), and since C4 also sets the level back
  to 1 and empties the spellbook (the stats recomputed, health capped at the new maximum); a character created after a
  reset gets no starting kit, which comes with the player's first character only (`realmforge:starting_kit`,
  [10.1](#101-races-and-classes)); create applies the same rules as the screen;
- `/qa dummy [<armor>]` (F5): a training dummy three blocks ahead that stands still and never dies, the QA mod's own
  mob `realmforge_qa:training_dummy` (RLM-528; a pillager before), drawn as a pillager. A fresh dummy is a clean
  target (Matěj, 2026-10-30): 100 health at every level, 0 armor and toughness (Apotheosis's world tier augments,
  which gave a pillager dummy the armor of the player's tier, skip it), no creature type (it is in no entity type tag,
  so no undead or illager rules and no icon in Neat's card), silent, named `Training Dummy`. It is not undead, so
  poison and harming hurt it and healing heals it: it takes damage and healing the way a player does (RLM-187).
  Neat's card above it is its only display (RLM-339): `Lv. 1 Training Dummy` and Neat's armor; the hitter sees each
  hit and the session's DPS on the action bar (a session ends after 5 s without a hit), `/qa dummy reset|remove`. Its
  defenses and effects (RLM-528), on the dummy the player looks at within 32 blocks or else the nearest:
  `armor|toughness|shield <points>` (the magic shield refills 5 s after the dummy's last damage, half a player's
  delay), `dodge <percent>`, `resistance <percent>` (Spell Resistance) and `resistance <school> <percent>` (the
  school's resistance stat, Physical Resistance for the Physical school), `effect <effect> [<strength>] [<seconds>]`
  (strength 1 is level I, for ever without seconds; a strength above the effect's maximum, 5 for Resistance and 256
  otherwise, fails with the range). Creature types and their `type` subcommand come with RLM-353. The dummy carries
  every stat of ours, so `/attribute @n[type=realmforge_qa:training_dummy] realmforge:lifesteal base set 0.1` reaches
  the rest; pillagers carry them too, for GameTests that use them as targets;
- `/summon realmforge_qa:test_boss` (RLM-173): the test boss, a zombie half again as big with 200 health at level 1,
  in `c:bosses`, that carries the core mod's boss bar ([14.3](#143-bosses)) without a fight of its own. It is always
  an adult on foot and never a zombie leader, it neither burns in daylight nor turns into a drowned, and it never
  despawns (RLM-482); `BossBarGameTests` test the bar on it. `/summon realmforge:test_titan` is the boss framework's
  test boss (W5a, `content/bosses/test_titan.yaml`), and `/summon realmforge:test_oracle` its ranged one (RLM-821);
- `/qa boss`, `/qa boss phase <phase>` and `/qa boss reset` (W5a): on the nearest boss within 64 blocks, show its phase,
  the time in it, a phase change in progress, its health and home; put it into a phase by id as the fight does (its
  `on_enter` spells and its phase change included), so a playtest reaches a late phase without the fight before it; or
  reset it as leaving its arena does ([14.3](#143-bosses));
- `/qa spell learn <spell> [<level>]`, `/qa spell cast <spell> [<target>]`, `/qa spell cancel`, `/qa spell resource
  <mana|rage|energy> <amount>`, `/qa spell reset` and `/qa spell show` (C3a-1, C3a-2): teach the executing player a spell,
  cast it (as a mob with `/execute as`; a refusal names its reason; a cast-time or channelled spell begins), cancel
  the cast in progress, set a resource pool, end every cooldown, and print the known spells, the pools, the running
  cooldowns, the cast in progress and how the last cast-time or channelled spell ended
  ([11.2](#112-casting-server-authoritative)); `/qa spell bar <slot> [<spell>]` (C3b) puts a known spell into a spell
  bar slot (1 to 8, 9 the racial slot) or empties it. `learn` skips the spell trees' rules, so on a character with a
  specialization a rank above the spell points the level earns, or in a row the level has not opened, lasts only until
  the next kill or relog: `SpellTrees#fit` then returns every point, only the tree's first spell stays at rank 1, and
  chat says "Your level fell" ([10.1](#101-races-and-classes)). A setup line that learns a bigger build (the Astone
  check's) keeps the character without a specialization, and its handoff says not to pick one (RLM-632);
- `/qa spec show|pick <specialization>|spend <spell>|reset` (C5, RLM-333): a character's specialization and spell
  points, through the spell trees window's rules: show the specialization, the level and the points earned, spent and
  unspent, pick a specialization of the class (its first spell free at rank 1), spend a point on a spell of the tree,
  or return every point (the Scroll of Respec's effect until it exists, RLM-226);
- `/qa resource <mana|rage|energy> autofill <true|false>` (C4's playtest, Matěj, 2026-10-30): keeps the player's pool full
  every tick, so rage needs no hits on the dummy; saved with the player (`realmforge_qa:resource_autofill`);
- `/qa inventory clear` (the same): empties the 27 main inventory slots and keeps the hotbar, the armor and the
  offhand;
- `/qa loot chest|barrel <table>` (RLM-289): places a loot container two blocks in front of the player with a table
  of `content/container_loot/` (`normal`, `undervault_treasure`, …), as the dungeon builder does; a player's world tier is
  Apotheosis's `/apoth set_world_tier <player> <tier>`;
- `/qa run <command>; <command>; ...`: runs the commands in order as its source, so a playtest's setup takes one line;
  chat cuts a line at 256 characters, so the line goes into an impulse command block as `execute as @p at @p run qa
  run ...` ([flow: Reaching the state](ai-development-flow.md#reaching-the-state));
- `/qa setpiece jig <mask> [<wall block>]` (RLM-281): the set-piece workshop's frame for a mask north of the player,
  with a structure block in Save mode boxed to the piece ([15.4](#154-rooms));
- `/qa puppet scroll` and `/qa puppet remove` (RLM-416): log in a fake player, Puppet, three blocks ahead and facing
  the player, in creative mode, charging a Scroll of Oblivion (`QaPlayers#loginAt`, its hand filled before any client
  tracks it), and log it out. Nothing ticks a fake player (`ServerPlayer#doTick`), so it stays in the middle of the
  charge, and one client shows how other players see a charging scroll ([10.2](#102-leveling)); running it again
  replaces it;
- `/qa realm enter <realm> [<x> <z>]`, `/qa realm unlock|lock <realm>` (W2a): take the player to a realm's floor at
  x, z (0, 0 by default) the way `/tp` does, so a player without the realm's unlock or below its entry level
  (`/qa level 6`) is refused, and grant or revoke the unlock advancement as
  `/advancement grant|revoke @s only realmforge:realm/<realm>` does
  ([15.1](#151-dimensions)); `/qa realm storm` starts a storm blink now on the nearest lit realm portal within 16
  blocks whose realm has one, which in play comes at random (RLM-300);
- the combat log, `logs/realmforge-combat.log` in the game directory (`run/client/`, `run/gametest/`, ...): one line
  per hit or dodge that involves a player or a dummy, with the damage type, school, crit, attacker level, the
  original damage, what armor blocked, and the damage dealt and taken from health. A new server starts a new file.

The vanilla GameTest server builds its world from the flat preset with an empty dimension registry, so our data pack
dimensions (`realmforge:instances`, the stone realm) exist in GameTests only through the QA mod's
`GameTestServerMixin`. It adds one more, `realmforge_qa:wilds` (`WildsDimension`, RLM-319): generated as a player's
Overworld is, with its biomes and the pack's structure sets, for tests that look for places. The GameTest world has
structures switched off, so `ChunkStatusTasksMixin` works out their starts in the wilds and the realms; their blocks are
never placed. A GameTest can log a fake player out and in again through the normal save and login path
(`PlayerList#remove`, `PlayerList#placeNewPlayer`) with `QaPlayers#login`, as `InstanceGameTests` does to test
reconnects; its connection goes through NeoForge's `NetworkRegistry#configureMockConnection`, so synced attachments
can be sent to it. `PlayerList#respawn(player, false, ...)` stands in for a respawn after death, which copies the
copy-on-death attachments (`PlayerStateGameTests`, and `WorldRulesGameTests` for Night Vision), and
`PlayerList#respawn(player, true, ...)` for leaving the End. The connection never ticks the player, so a test that
needs player ticks plays them with `ServerPlayer#doTick`, the call the network handler makes once per tick
(`StatsGameTests`). For the same reason a fake player tracks an entity (`Entity#startSeenByPlayer`) only when the test
plays its client's part every tick, as `BossBarGameTests` does: acknowledging the chunk batches the server sent
(`PlayerChunkSender#onChunkBatchReceivedByClient`; without an answer the server stops after one batch) and reporting
where it stands (`ServerChunkCache#move`, the call the network handler makes when a client's move arrives). A new
player logs in at the world spawn, where the GameTest server starts its grid of tests, so a
tick there can put it inside another test's blocks and suffocate it: tests log new players in with
`QaPlayers#loginOnPlatform`, which puts them on their own test's platform, and move a player a respawn puts back at
the spawn with `QaPlayers#onPlatform` before they tick it (RLM-242). `QaPlayers#login` alone is for a returning player,
who loads where it left, and for a test that teleports the player itself right after.

## 21. Decisions and open questions

The decisions this document makes are listed in [ADR 0014](decisions/0014-core-mod-architecture.md); changing one
of them needs a new ADR. Everything else here may change with the code, in the same PR.

The owner decisions the plan depended on ([roadmap](roadmap.md#open-decisions), D1 to D11) are all made: each
decision ticket's comments record what Matěj decided, and the task that needs one follows it. Griefing protection
(D6) is built ([19.1](#191-world-defaults)), and the Nether and End (D10) are removed in M4
([ADR 0025](decisions/0025-remove-the-nether-and-end.md)). Still open: M1's gear design decides how rarity works
([13](#13-items-gear-and-loot), RLM-198).
