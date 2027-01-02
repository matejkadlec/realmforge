# Realmforge: agent guide

This file is the entry point for every session. Sessions start without memory: anything the next session needs
must be written into the repo (this file, `docs/`, git history).

`AGENTS.md` is the guide, for every agent. `CLAUDE.md` holds one line that imports it for Claude Code; it is no symlink,
because Git for Windows would check that out as a plain text file. Edit `AGENTS.md`. Text that says `CLAUDE.md` means
this guide.

## Project

Realmforge is an RPG mod and modpack for Minecraft 26.1.2 (NeoForge) inspired by World of Warcraft ("WoW" means
Classic, TBC and WotLK alike, Classic the main reference; never Cataclysm or later, never retail). It is a hybrid:
our own core mod holds the custom core (realms, quests, races, classes, spells, professions, semi-custom dungeons);
the modpack adds third-party QoL, performance and library mods, and gameplay mods fitted to our stats, such as
Apotheosis for gear rarity, affixes, gems and enchanting
([ADR 0038](docs/decisions/0038-apotheosis-carries-gear-rarity-affixes-gems-and-enchanting.md)). World-generated
dungeons and their mobs may come from mods too; instanced dungeons stay ours
([ADR 0044](docs/decisions/0044-third-party-mods-by-milestone.md)).

- **Owner:** Matěj, a Python full-stack (Django) developer with little Java and modding experience. The project is
  vibe-coded: agents do most of the work, Matěj sets direction, reviews and playtests. **Communicate in English.**
  Explain Java/Minecraft specifics briefly when they matter for a decision; don't assume modding knowledge. Every
  response to him ends with the [status overview](#status-overview).
- **Vision:** [docs/vision.md](docs/vision.md) (goals, likes, hard no's such as flying bosses or RNG grind).
- **Decisions:** [docs/decisions/](docs/decisions/README.md) (ADRs). Background: [docs/research-notes.md](docs/research-notes.md).
- **Research:** [docs/research/](docs/research/README.md): reference games (Craft to Exile 2, Advent of Ascension,
  Hytale) with Adopt / Adapt / Avoid recommendations by ID (`RE-9`, `DU-4`, …) that tickets cite.
- **Design:** [docs/design/](docs/design/README.md): game design documents written from Matěj's decisions (the
  realms, the realm portal, the Journal with the in-game guide), each with its open questions for him.
- **Lore:** [docs/lore/](docs/lore/README.md): the story outline (the Gatewrights, the Wall and its seals, the
  Ithari and Skyhearth, the realms' peoples), the approved chapter texts (`docs/lore/chapters/`: chapter 1, The
  Ominous Tale, and chapter 2, The Weight of Stone), the style guide that every player-facing text follows, and the
  [storyline and quest practices](docs/lore/practices.md) that every session writing story or quests reads first.
- **Architecture:** [docs/architecture.md](docs/architecture.md): how the core mod is built (feature packages,
  registries, data flow from YAML into the game, player state, stats, networking, client isolation). Read the
  sections for the system you touch before writing code.
- **Better Key Binds:** [better-key-binds/](better-key-binds/README.md): our standalone client mod (every key bind
  gets a secondary key, WoW style), a Gradle subproject that is independent of Realmforge (rule 13).
- **Roadmap:** [docs/roadmap.md](docs/roadmap.md): the plan (milestones, the current milestone's tasks and owner
  decisions, each with its Jira key). It holds no status
  ([ADR 0017](docs/decisions/0017-jira-as-the-source-of-task-status.md)), and every change to it is a plan
  change, which agents make only as Matěj decided it
  ([ADR 0021](docs/decisions/0021-status-overview-and-plan-changes.md)).
- **Jira:** the work queue and the source of task status: space Realmforge, key `RLM`, one Task per roadmap task or
  other piece of work, milestone epics RLM-6 to RLM-12 (M1 to M7) and RLM-307 (M8, v2), RLM-1 for developer
  workflow and tooling, RLM-30 for the storyline, `Blocks` links for the roadmap's "after" order. Work on a ticket
  always goes through it: `flow1` takes a batch of tickets from the active sprint, `flow2` turns Matěj's task
  description into a ticket, and direct work uses the flow's intake claim; the key goes into the branch name and the
  PR title, and `finalize-pr` moves the ticket to Done after the merge
  ([ADR 0016](docs/decisions/0016-jira-batch-delivery.md)).
  A batch that needs Matěj's playtest opens no PR while it waits for him: he answers `qa1` (passed: publish it)
  or `qa2` (changes required: revise it) ([ADR 0022](docs/decisions/0022-playtest-before-the-pull-request.md)).
  Follow-ups a change does not fix (review findings, gaps found on the way) become RLM tickets, not GitHub issues
  ([follow-up tickets](docs/ai-development-flow.md#follow-up-tickets)). Before any Jira intake, ticket creation or
  publication of ticket work, read [docs/ai-development-flow.md](docs/ai-development-flow.md) completely. Agents
  never implement `decision` tickets or tickets waiting on Matěj.
- **Status:** M0 (bootstrap) is done: build, CI, content pipeline, one test item (`realmforge:test_item`), modpack
  definition. M1, the character to level 18 (stats, spells, gear; RLM-6), is under way, and M2, the world of
  chapters 1 and 2, follows it in two steps, v0.1.0 and v0.2.0. v0.1.0 is not released: the first published version
  is defined by its content ([ADR 0086](docs/decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md),
  [roadmap](docs/roadmap.md#the-first-published-version)). Player systems come first
  ([ADR 0058](docs/decisions/0058-player-systems-before-world-content.md)), so the world work built before that plan
  change (Undervault, the realm portal, custom mobs, dungeons, the boss framework and Astone, the quest pipeline) is
  M2's and waits for M1. CI boots the whole pack on a server and a client (spike 6). Before any gameplay code the
  project moved from Minecraft 1.21.1 to 26.1.2 (RLM-65, RLM-123, RLM-124). The core mod has its feature skeleton
  (F1), datapack registries (F2), player state (F3), stats (F4) with their names, a character sheet (F4b; its tabs
  Character, Offense and Defense, a tooltip on every stat and values with one decimal since RLM-509, RLM-235 and
  RLM-530, laid out with our flexbox-style helper, RLM-560, one "?" whose tooltip tells race and class, RLM-626) and raised attribute caps (F4c), Matěj's second stat numbers with bonuses by class role (melee, caster, ranged) and
  Stamina, which slows the hunger drain (RLM-170, RLM-171), Cast Time and Cooldown Reduction sized to last until level 60
  (RLM-769, ADR 0087: a 50 % cast cap; every source of them joins `test_cast_and_cooldown_reduction.py`), Physical, Projectile, Explosion
  and Fall Resistance by damage type tag, which Apotheosis's reduction affixes give (RLM-233), and the combat core (F5: spell schools, crit, dodge, resistances, our armor formula, combat text, the QA training dummy), and
  hostile mobs get levels near the nearest player's, floored per realm (W1, RLM-303), scaled by curves. The first
  custom mobs exist (W3): Undervault's Hewn, the Hewn Sentinel (melee, of one of three gems it may drop) and the
  Hewn Chanter (a caster of Stoneform that kites), from `content/mobs/`, with the Rubble Slime, the Hewn Hound and the Boulder Lurker the only monsters that spawn naturally in Undervault (RLM-618; their shares are measured by a GameTest, and at most 47 stand around a player and come in packs of at most two, the dimension rules `monster_cap` and `max_pack`, RLM-937, RLM-1055), wandering as vanilla's mobs do, with
  their own GeckoLib models and textures (`art/models/entity/`, Matěj's picks of 2026-12-28, RLM-743, ADR 0083; Astone's
  too), and since RLM-350 the Rubble Slime, vanilla's slime as a cube of stone pieces (archetype `slime`), and our own sound events from `content/sounds/`, which since RLM-621
  play our own ElevenLabs sounds (`art/sounds/`, ADR 0079: ambient, hurt, death, step and a melee swing's attack
  sound; agents' provisional picks until Matěj listens, RLM-669); every custom mob follows Matěj's Realmforge Mobs Guideline (Jira copy: RLM-491 comment 23008,
  [architecture 14.2](docs/architecture.md#142-custom-mobs)). A melee mob may cast
  up to three abilities between its hits, each within a range window (RLM-931, `melee.abilities`), through the code
  that bosses cast with (`mob/custom/MobAbilities`); the Hewn Hound (RLM-935) is the first: a stone
  hound in packs of two, a little faster than a walking player, that pounces from 4 to 8 blocks away; its look and
  sounds are placeholders (RLM-939, RLM-938) and it drops nothing yet (RLM-988). A mob may rush or leap along a fixed line (RLM-932, the spell effect
  `realmforge:lunge`, `spell/Lunges`), which hits whom it touches or lands on and may stun the mob itself at the end or at a wall;
  forced grey dust marks that line, and the ring of any custom mob's area spell, while it casts. A mob's model may stand
  on four legs (RLM-933, `model.rig: quadruped`; the Hewn Hound's and the Boulder Lurker's), with animations of its
  own: a bite, a crouch and a curl for its casts, a leap or a roll for its lunge. A mob on four legs may lurk (RLM-934,
  `idle: lurk`): it lies curled up like a rock until a player comes near or a hit wakes it,
  and lies down again once it has had no target for a while. The Boulder Lurker (RLM-936) does: living rock of Mottlestone,
  the slowest mob of Undervault, that rolls again and again at a target up to 12 blocks away, its main attack (RLM-1054), and lies stunned after each roll, longer at a wall; its
  look and sounds are placeholders (RLM-940, RLM-938). Bosses run on the boss framework (W5a, RLM-490): a
  boss's body is a custom mob of archetype `boss` and its fight an entry of `content/bosses/` (phases named in the boss
  bar, entered by health or by time, abilities and `on_enter` spells through the spell engine, a short unhurt phase
  change, an arena that resets it, a fixed level, never a despawn, a ring that marks where an area lands, a stun or a
  freeze at half its length followed by 10 s of its own immunity, shown on the boss bar, RLM-615), tested with the test
  titan. The first real boss is Astone, the Unbroken (W5b, RLM-491), Undervault's guardian: three phases
  (a boulder, then a quake and a rockfall, then cracked stone), and the Stone Heart and the twins' shards on every
  kill; `/summon realmforge:astone` until her arena dungeon (RLM-36); buffed for the M1 class checks (RLM-580: 1,500 health, triple
  damage, her hits ignoring 15 % of armor and draining 15 % more of a magic shield, her spells 30 %, half the armor
  wear; 10 % Spell Resistance, RLM-616). Eight status effects of ours change a fight (RLM-754): Weight of Stone from
  Astone's Quake, Dampened from Stoneform, the Hewn Sentinel's Enraged II below 30 % health and the Hewn Chanter's Stone
  Ward on its kin, Rallied (attack speed, four levels; a mob's too, RLM-827), Silenced and Disarmed (every
  weapon hit misses) from the Illusioner; Petrified waits for its mobs (RLM-451). Overworld's final boss is Illusioner, the Ominous Chief
  (RLM-827, `/summon realmforge:illusioner` until his tower, RLM-833): a level 8 caster of three phases who blinks, splits
  into mirror images that burst at a hit, rallies the illagers near him, hushes every player near him (casters silenced, the others disarmed), and never blinds; he drops the Stone
  Signet Shard on every kill; his look (RLM-951) and sounds (RLM-834) are placeholders. A new player
  creates a character (C1): the Human race and the Warrior and Mage classes, with their stats, starting kits and
  FTB Quests' Quest Book, and their specialization spell trees (C5, RLM-333): the spellbook (P) has a Spell Tree and a Spell Bar tab, a player
  picks a specialization there, which gives its first spell free, and plans points (1 per level from level 2), which
  Confirm spends all at once (RLM-699), on any
  rank of a row the points spent in the tree have opened (rows after 0, 5, 10 and 15 points, the free rank aside,
  RLM-631; a spell's arrows may each need another spell, above it or beside it), so 18 ranks at level 18;
  the character attachment stores one class and the specialization, and the ranks are the only record of the points;
  each class's M1 tree (C4, RLM-27) in Matěj's layout of 2026-11-04 (RLM-631): the Warrior's, the Arms Warrior's
  "Bloodletter" tree (RLM-543: Slam, Victory Rush; Charge, Rend, Deep Wounds; Battle Stance, Overpower, Bloodthirst,
  which needs Overpower and Rend; Battle Shout, Execute, Two-Handed Specialization), with a charge a player's own client runs, which stops
  a block from its target on the near side, stuns round that point and hops a block back, a target distance by rank, a
  heal of a share of max health, a refund for a kill, a crit's bleed and Execute lit while the current target is low, and
  no bleed from Apotheosis (RLM-600: Bloodletting and Devilish off, no Tyrannical bow bonus);
  and the Mage's, the Frost Mage's "Shatter" tree (RLM-542: Frostbolt, Cone of Cold; Shatter, which needs Frost Nova,
  Frost Nova, Ice Barrier; Frostbite, Ice Lance; Improved Frostbolt, Blizzard, Icy Veins, a Spell Power self-buff,
  RLM-597), with a cone along the look, Ice Lance's × 2 to × 4 against
  Frozen and Frostbite's freeze on a Slowness; the first spells of rank 5, and the Human's Will To Survive in the
  racial slot and Sword Specialization (its line reads "+10% Damage With Sword-like Weapons" on the character sheet and
  an indented "+10% Damage" in the weapon's tooltip, RLM-563); melee spells need a melee weapon in the main hand,
  Shield Bash a shield (RLM-499) and a spell with `requires: [ranged_weapon]` a bow or crossbow in the main hand, which
  no cast time or channel lets its player draw (RLM-805; no player spell has it yet), stuns stop mobs and casts,
  crit chance above 100 % turns into crit damage, a player's channel ticks every 0.5 s (RLM-518) but
  Blizzard's waves come a second apart and Cast Time Reduction adds waves to it (RLM-572: Matěj's Frost numbers,
  cooldowns and costs by rank, a channel's cost up front), a cast with less
  than 0.25 s left finishes before the next spell (RLM-517), and an effect over time keeps the pace of its first
  application however often it is applied again (RLM-487).
  The first spells play our own sounds (RLM-445: Frostbolt's and Fireball's forming and impact, each of Arcane
  Missiles' launches and bursts, the instant spells' push, the Warrior swings' whoosh and hit, and an interrupted cast's
  fade).
  Slam, Reckless Strike and Shield Bash are swings with hit shapes in
  front of the player (Better Combat's sword swing, the default, and its stab, at the player's melee reach, so they grow
  with it), counted down on the cast bar, that hit every enemy in them at their hit moment, never through walls, and the
  Mage's bolts splash half their damage within a block (RLM-399); Frozen roots and shows ice (any damage ends it at
  a 50 % chance, RLM-542), Rend and Deep Wounds are bleeds of their own (RLM-601: two effects with their own timers,
  the tag `#realmforge:bleeds`, Deep Wounds rolling into what is left), each keeping a stack per
  caster's spell, bosses have per-boss immunities (RLM-539); spells may have windows (after a block, after a kill),
  target health conditions and extra rage, and passive spells' procs have internal cooldowns per target (RLM-540).
  Spells scale by system C (RLM-534): an amount plus a coefficient of the caster's Spell Power (points) or Attack
  Damage, both per rank, × (1 + School Power + passives); passive spells
  (RLM-541) are learned with ranks but never cast: modifiers, more damage for named spells, crit chance against Frozen
  targets, a shorter two-handed block cooldown; aura spells (RLM-595) are toggled from the spell bar, free and off the
  global cooldown, one of a group on at a time, on a 3 minute cooldown every aura shares that Cooldown Reduction never
  shortens, on through death and relog, and while on they work as passives, paused by an unmet weapon condition: the
  Warrior's Battle Stance (RLM-596: +5 Armor Pierce and +10 % Armor Shred with a two-handed weapon).
  Casters have their gear (RLM-172, RLM-197), from an item's `gear` in YAML: seven two-handed wands from wood to
  netherite whose stats count in the main hand, which every cast wears and which lock shields, and four robe sets (Apprentice's, Spellweave, Arcane Silk,
  Netherite) with magic shield, flat Spell Power and mana instead of armor, their own item icons and worn textures
  (RLM-505: three sets' icons are the Arcane Silk icons recoloured, `art/textures/variants.yaml`, and a set's worn
  textures are composed by the pipeline from its cloth and trim tiles, as a cap, robes, pants and sandals); Arcane
  Dust drops from witches, evokers and
  illusioners through a NeoForge loot modifier. Three melee weapon types of ours exist in the seven materials (RLM-617,
  an item's `gear` of kind `weapon`): the Katana (two-handed, speed 2.0, the sword's damage − 1, reach 3.5), the Hammer
  (two-handed, speed 0.9, the sword's × 1.75, 10 % Armor Shred) and the Rapier (one-handed, speed 1.8, the sword's − 1,
  10 % Armor Shred), swung by Better Combat's presets from our weapon attribute files; the Katana and the Rapier are
  sword-like, the two-handed ones block and take no shield lock, and their icons are placeholders (merged unplayed:
  Matěj deferred their playtest on 2026-12-23, RLM-683). A netherite piece takes one netherite upgrade at a smithing table
  (RLM-566, `content/netherite_upgrades/`): a Ruby, Sapphire or Topaz Upgrade (eight gems around a diamond) gives
  offense, defense or utility by the piece's archetype (melee: vanilla's netherite armor; caster: the Netherite robes)
  while worn, through a data component of ours that names the upgrade's registry entry.
  Apotheosis's gems fit wands and robes (RLM-547, RLM-548): `content/apotheosis_gem_bonuses/` writes Apotheosis's
  extra gem bonuses, spell stats on a wand (14 gems: Ballast's Spell Power, Breach's Spell Penetration, …) and the
  armor bonuses on the robe pieces with Matěj's swaps (Armor to Magic Shield, Attack Damage % to Spell Power %), copied
  from the fitted gem (`like`); Slipstream gives a helmet and the robe head Dodge Chance and Royalty's all-stats our
  caster stats. Magic hits ignore the caster's Spell Penetration share of a target's resistances (RLM-535, at most
  50 %, on top of a spell's own), on the sheet's Magic column.
  The four coins exist (RLM-284, ADR 0072): Copper, Silver, Gold and Platinum Coin from an item's `coin` in YAML, each
  100 of the coin below; using a coin merges every full hundred in the inventory into the next coin, sneaking while
  using it breaks one, and change that does not fit drops at the player's feet. A hostile mob a player killed drops
  coins by its level and rank (RLM-286: the curve `coin_drop`, 50 to 150 %, about 1 gold at level 50), which neither
  Looting nor luck changes; a mob's rank, its kill XP multiplier, is read through `stats/MobRanks`.
  Merchants are villager professions from `content/merchants/` (RLM-285): a workstation block of ours as the job site
  and a fixed trade list as vanilla trade data, paid in coins at prices no reputation or Hero of the Village changes,
  without villager levels (`mob/merchant/Merchants`). The first two sell the Nether's and the End's materials
  (RLM-241, ADR 0034): the Ancient Builder at the Ancient Casting and the Ancient Specialist at the Ancient Workbench.
  Lootr is in the pack (RLM-288, ADR 0041): every player gets their own contents of a loot container, and the dungeon
  builder's way to place one is `loot/LootContainers` (Lootr's chest or barrel with the loot table). What a container
  holds is drawn by loot points (RLM-289): the tables `normal` and `treasure` of `content/container_loot/`, a budget
  per roll that the opener's world tier (Apotheosis's) and luck raise, spent on weighted options until none is
  affordable (our loot entry `realmforge:budget`; the realms raise the tier, RLM-1011: Haven on the first join, Frontier
  on the first visit to Undervault, a realm's `world_tier`, never down), worth about 2, 4 and 10 mob kills
  for a normal container and 5, 10
  and 20 for a treasure chest. A dungeon type names its rooms' table by room role (`container_loot`: the test dungeon's
  treasure rooms the treasure table, every other room and its set pieces the normal one), and every chest, trapped
  chest and barrel a run builds becomes Lootr's container with it (RLM-290), as does the chest a run puts at a room's
  `chest` marker, facing the room's middle (RLM-736); `/qa loot chest normal` places one. A run that ends in a treasury
  is completed when a player of its party opens a container there, and the chest at that room's `reward` marker holds
  the dungeon type's `reward` for every player, every time (RLM-744; `/qa dungeon ending` goes there). A run that ends in a
  boss's lair is completed by its `boss`'s death (RLM-741): with a `summon`, a player calls the boss by using its item
  (the Weighing Stone) on the Gatewright Altar at the lair's `altar` marker, once a run, the item kept and the altar dark
  from then on; a boss that kills the party waits for it. No dungeon type ends in a lair yet (RLM-36). A table may be
  `like` another and add its options: Undervault's two add the netherite upgrade smithing template (RLM-732). A run
  places set pieces (RLM-282, ADR 0078): a dungeon type's `set_pieces` (tags, a density per room role) and the layout's
  seed pick which spot patterns of a room a piece fills, the piece and its variants, never at a room's opening; a
  sidecar's `set_pieces: false` turns them off (Stonevaults' `jail`), and `/qa dungeon pieces` lists a run's. The
  generated corridors carry a few cobwebs and vines off the walking line and one barrel against a wall, which a run
  keeps a quarter of the time, and half the barrels of the corridors and of the import dressing lie on their side, lid
  towards the room (RLM-410).
  Characters level up (C2): character XP from kills (by the victim's level and rank) and `/realmforge xp`, an XP
  bar, and a level cap from chapter advancements (10, then 18 after chapter 1 and 20 after chapter 2, 30 once
  chapter 3 exists, RLM-773, ADR 0089; a character above its cap keeps its level and gains no XP). The spell
  engine is done (C3a): spells as data in `content/spells/`, cast by players and mobs through one `SpellCaster` (from
  the spell bar or `/qa spell`), with mana pools, cooldowns and spell crits, the cost paid when a cast begins (a
  channel's again every second, RLM-403), instantly, with a cast time or as a channel, halving the caster's speed while
  it moves (moving never interrupts, ADR 0039, ADR 0047), interrupted by death, a dimension change or logout, with no
  melee during a cast, and synced to clients as cast payloads; at an entity, a ground point or a direction, with damage,
  heals, projectiles, areas, status effects, teleports, dashes and knockback; rage that hits fill and that drops 5 a
  second once out of combat (RLM-594), energy, a pool of 100 that regains 10 a second and that no class uses yet
  (RLM-854), procs that never trigger procs, and mobs choosing their target (their current
  target, a random or the farthest player). A spell's look comes from the spell visuals kit (RLM-439: RLM-639,
  RLM-640, RLM-641, ADR 0073, ADR 0075, ADR 0077, ADR 0080): looks (frost, fire, arcane, stone, physical), models, trajectories and particles are
  content of their own (`content/spell_looks/`, `spell_models/`, `spell_trajectories/`, `particles/`), which a spell
  names in its `visuals` and on its projectile; a projectile is drawn with its look's material, as the orb or as a
  GeckoLib model of cubes from `art/models/spell/` (RLM-440 to RLM-442: Frostbolt's ice chunk, Fireball's round fire
  ball and Arcane Missiles' crystal, each written by a script; the looks' materials are placeholders until their art,
  `art/textures/material/`, RLM-679), flies its trajectory (only straight), trails its look's particles and bursts into them
  where it hits, from one entity event (a look's trail, burst and swirl are each up to three emitters with colours of
  their own: frost's shards and snow, fire's embers, flames and black smoke, arcane's motes, sparkles and a ring); while a cast time runs, the model grows cube by cube in the caster's hands in a swirl of the look's
  particles, for players (at one size in first and third person) and mobs alike, fades when the cast is interrupted
  and leaves the hands when it ends. A casting player's arms play one of four animations (RLM-641): `cast` for a cast
  time, `channel` for a channel, the short `release` as a formed projectile leaves, and `instant`, a half-second push
  of both hands for every instant spell (no cast bar, nothing interrupts it), during which the player cannot melee,
  as during a cast; a spell may name another animation (`cast.player_animation`), as the Warrior's three swings do
  (RLM-444): `slam`, `stab` and `shield_bash` move the weapon or the shield itself, the blow lands on the spell's hit
  moment, and the physical look's light grey streaks trail behind it. Players cast from the spell bar (C3b): eight slots on R, T, F, G, C, Y, Ů
  and §, the racial slot on X, the
  class resource's bar (mana, rage) under it (RLM-400), the two in one place on the screen, a WoW-style cast bar, a
  cooldown sweep, a spellbook (P) whose tooltips fill a spell's numbers from data, a 0.5 s global cooldown that every
  spell is on (RLM-402) and an optional spell queue (client options). Our own status effects come from
  `content/effects/` (C3c): attribute modifiers and damage or healing over time from their caster's stats, remembering
  who applied them. The first realm exists (W2a): Undervault, the stone realm (`realmforge:stone`), one giant cave
  with pillars that stand alone, some of them hollow, and low outcrops and pebbles on its floor (RLM-900; RLM-899, `world/FreePillars`,
  `world/FloorOutcropFeature`), of four slow custom stones (`content/blocks/`), each with its whole Bricks family from its one entry (`brick_family`,
  RLM-619: vanilla's Stone Bricks blocks and recipes), and with Vaultstone Iron, Gold and Emerald Ore as blocks (a
  block's `ore`, RLM-896; RLM-897) and Vaultstone Ruby, Sapphire and Topaz Ore, which need a diamond pickaxe and lie in
  veins of at most 3 (RLM-898, `world/SmallVeinFeature`), the realm's only ores beside ancient debris, and sixteen
  Vaultwood blocks, all of an oak set but the boats (RLM-905 to RLM-907: vanilla's shapes as block kinds, like the
  Nether's wood in fire), and the ground and plants of its groves, which generate nowhere yet (RLM-908: the Vaultgrass
  Block, Vaultdirt, Stone Grass, Tall Stone Grass and the Stone Bush, `world/grove/`; RLM-909: Vaultwood Leaves and the
  Vaulttree Sapling, which grows the Vaulttree in any light), sealed until the player's own unlock
  advancement `realmforge:realm/stone`
  (`content/realms/`, access requirements in the dimension rules), with no mob crossing into or out of it but through a
  realm portal, and every respawn in Overworld. Vanilla's Nether portals are dead (RLM-773, ADR 0089,
  `world/NetherPortals`): none lights, a standing one lets nothing through, and the player reads why. Undervault is
  entered through the
  realm portal (W2b): a frame of Gatewright Bricks around a Gatewright Sealstone (RLM-394: eight Overworld bricks
  round an ender pearl make 8 bricks, no Realmforge Stone), which the Signet of the Undervault
  (crafted from the Stone Signet Shard, 4 diamonds and 4 stone, RLM-824; the Illusioner drops the shard, RLM-827)
  opens onto Undervault for a player with the unlock at the realm's entry level, 6 (RLM-306, ADR 0076: a refusal says
  which they lack), and a frame inside Undervault back onto Overworld; every entity
  travels through it at once, portals link like the Nether's at 1:8, a trip builds one set into the floor where none
  is near, and the sealstone glows while a player holding a signet that works on it stands near (RLM-335, RLM-406,
  RLM-458); a sentence names a realm with "the" ("The portal opens onto the Undervault", a realm's `in_sentence`,
  RLM-337). A lit portal looks like its realm (a realm's `portal`, RLM-300, RLM-301): an animated texture the pipeline
  draws (Undervault's a diagonal stream that now and then blinks darker like a storm, the others a shared swirl) in a
  frame whose bricks and sealstone take the realm's look (Undervault's heavy grey stone, washed out while dark), all
  made from the Gatewright Bricks' one tile (`art/textures/block/`). Dungeons are entered through the Dungeon
  Portal (W4d): a dungeon key opens it for its player
  alone, for the dungeon type's open time, with warnings before it closes and sends everyone back; the Dungeon Exit
  and `/instance leave` leave at any time, and a completed run closes 10 minutes later. Players block with two-handed
  weapons by holding right click (RLM-297: Sword Blocking Mechanics' poses, our rules), and their projectiles and
  full-strength hits never lose anything to the hurt cooldown (RLM-311, RLM-386). A player or mob is in combat for 10 s
  after the last hit dealt or taken (RLM-348), which rage and the scrolls read; a scroll charges for 3 s, like a bow,
  before it works. Spells have icons (A1's first part: RLM-642, RLM-588, RLM-591): approved art in `art/textures/`
  takes a generated placeholder's place in `rf gen` (items, spell and effect icons), every M1 player spell shows its
  icon in the spell bar, the spellbook, its tooltip and the cast bar, a passive's in a medallion with cut corners, the
  four school icons are drawn, and the spellbook's window is an open book with two pages (RLM-700) that writes in
  the typeface Philosopher, with its tabs hanging under it as icons or names (RLM-694, ADR 0084; `Lettering` and
  `TabBar` are for our other windows too); the other item and gear icons are A1's second part (RLM-643). Our pictures
  are drawn by scripts in `art/draw/` (RLM-701, rule 14): every M1 player spell's icon, 22 x 22, which
  fills its slot, and every status effect's, 18 x 18, where a spell's effect shows that spell's icon (RLM-702).
  The rooms that tell a dungeon's story are designed by agents as scripts with the room kit (RLM-781, ADR 0082;
  [tools/README](tools/README.md#the-room-kit)): `REALMFORGE_QA_ROOM_SHOTS` takes screenshots of them from inside, and
  `/qa room show <name>` puts Matěj into one. The first two, Undervault's seal chamber and treasury (RLM-750), wait in
  `art/rooms/undervault/` for RLM-751 to take them into the game. All our dungeons share room templates (RLM-816, ADR
  0091): a shape in `art/rooms/templates/` built from roles, first judged in quartz, and each dungeon's look (`_look.py`)
  and own things on its spots. The first four (a corridor, a crossing, a hall, a strongroom) exist in quartz, in
  Prisoner's Kingdom's look ("The Old Gaol", Matěj's choice, RLM-814) and in the catacombs', and ten ways between the
  fights (two entrances, a passage of cells, a fallen one, a bend, a T, the gate lobby, a dead end, two stairs; RLM-826) in
  quartz and in Prisoner's Kingdom's. Nine more (RLM-1015: an entrance, a passage of alcoves, an ossuary, a winding stair,
  a statue's crossing, an antechamber, an embalmers' room, a family crypt, a reliquary) are in quartz and in the
  catacombs', which have nineteen rooms now, and `founder` in `art/rooms/catacombs/_things.py` builds the founder's
  statue for any of them. Six more (RLM-1018: a great shut gate, a way of banners, a grand stair, a round crossing
  with plinths, an armoury, a trophy hall) are in quartz and in the stone arena's look, the catacombs' stones with
  Gatewright Bricks (Matěj's choice, RLM-1016), which has seventeen rooms: these and eleven of the shared ones. The
  dungeons' rooms are in the game's files but in no dungeon's pool yet: a script's `room.content(...)` puts its room
  there (RLM-825). Our dungeons' doorways are 5 x 4 and their corridors 5 wide, and no chest, barrel or spawner stands
  behind bars nobody can cross (Matěj, RLM-814).
  The quest pipeline (Q1, RLM-37) writes FTB Quests' quest book from `content/quests/` (so far chapter 1's opening,
  three quests that give Skyhearth's Mirror, a Backpack and its Crafting Upgrade, RLM-718, behind a guide of four short
  read-and-check quests that the book opens on, RLM-768), with
  chapter titles that carry their realm's level range ("The Ominous Tale (Lv. 1 - 10)", RLM-334),
  stable ids, tasks of our own
  (a level, a dungeon, a spell and, since RLM-713, a boss, a portal frame, a dungeon room, since RLM-717 a raid's wave)
  through our criteria triggers, tasks our mod counts in statistics of their own (RLM-716: kills inside a structure,
  blocks broken, a place inside a structure reached), the quest texts' colours and capitals by kind of word (`content/quest_words/`, ADR 0090; only a boss quest shows a recommended level, with its
  equipment), a quest's character XP computed from its level and type and paid through
  `/realmforge xp quest`, which gives less to a player 5 or more levels above the quest (RLM-189), and buy quests for
  the quest shop: coins for an item, up to a limit, as one quest per purchase (RLM-424); quests may also stand on pages
  of their own beside the story chapters', in groups (`content/quest_pages/`), repeat without a limit, send the player
  to a structure and count kills by entity tag (RLM-712). The pack has M1's QoL, UI
  and building mods, and vanilla strongholds are off (PK1 to PK3). M2's first world mods are Illager Invasion and
  Illager Warship (RLM-875): their structures stand in Overworld only, their mobs have levels, and none of
  Illager Invasion's own joins a raid's waves ([pack README](pack/README.md#configuration)); its Imbuing Table cannot be
  crafted, and its Invoker drops an Apotheosis gem (RLM-985: `content/mob_loot/` replaces the loot of a mob that is not
  ours). YUNG's Better Dungeons, Dungeons Enhanced and Dungeons and Taverns (RLM-860) bring the structures chapter 1's
  quests name, under our own names (`content/structures/`); Structurify keeps those of later realms off. The
  Wayfarer's Compass (RLM-319, `world/compass/`) finds them: a player's first loot container outside a village holds it
  (or its recipe makes it), its window picks a place by name or by group (`content/structure_groups/`), and its needle
  and a line under the crosshair lead there. Next to
  the core mod, the pack ships Better Key Binds (RLM-372), our own client mod that gives every key bind a secondary
  key.

## Pinned versions

Changing any of these requires a new ADR ([0026](docs/decisions/0026-platform-minecraft-26-1-2-neoforge.md)).

| Component | Version | Where |
| --- | --- | --- |
| Minecraft | 26.1.2 (data version 4790), unobfuscated: no Parchment | `gradle.properties`, `tools/realmforge_tools/project.py` |
| NeoForge | 26.1.2.116 | `gradle.properties`, `pack/pack.toml`, `tools/realmforge_tools/packboot.py` |
| ModDevGradle | 2.0.148 | `settings.gradle` |
| Gradle | 9.2.1 (checksum-pinned wrapper) | `gradle/wrapper/gradle-wrapper.properties` |
| Java | 25 (Temurin) | toolchain in `*/build.gradle`; Gradle daemon in `gradle/gradle-daemon-jvm.properties`; CI; pack boot |
| Python | 3.12+ (3.14 pinned in `.python-version`), managed by uv | `pyproject.toml`, `uv.lock` |
| packwiz | commit `ef87d96` | `.github/workflows/ci.yml` |
| packwiz-installer, portablemc (pack boot tests) | 0.5.14 (bootstrap 0.0.3), 4.4.1 | `tools/realmforge_tools/packboot.py` |

## Commands

Java 25 comes from SDKMAN. Non-interactive shells don't read `~/.bashrc`, so run
`source ~/.sdkman/bin/sdkman-init.sh` before Gradle (or `export JAVA_HOME=~/.sdkman/candidates/java/current`).
Gradle's foojay resolver downloads Java 25 into `~/.gradle/jdks` for the daemon and the toolchains when no Java 25 is
installed, but `rf ids vanilla` and `rf pack-boot` start Java themselves and need `JAVA_HOME` (or `java` on `PATH`)
at Java 25 ([dev setup](docs/dev-setup.md#1-tools-in-wsl-no-sudo-needed)). Cloud sessions have no SDKMAN: Java 21 is
preinstalled, and a background SessionStart hook warms up uv and Gradle, whose first run downloads Java 25 into
`~/.gradle/jdks` through the agent proxy; the two tools take it as `JAVA_HOME=$(ls -d ~/.gradle/jdks/*25*/ | head -1)`
([docs/dev-setup.md](docs/dev-setup.md#cloud-sessions)). Two Gradle runs in one project wait on each other's locks,
and the second can fail with "Timeout waiting to lock". `.claude/scripts/gradle-queue.sh` therefore waits for the
warm-up by itself; **in a cloud session, run `.claude/hooks/cloud-warmup.sh --wait` (Bash timeout 10 minutes)
before any other Gradle command (`./gradlew ...` directly), and again after the session resumes.** If it reports a
failure, read `.cache/warmup/log`; Gradle still downloads what it needs on demand.

```bash
uv sync                                   # Python environment (once, and after pyproject/uv.lock changes)
uv run rf validate                        # validate content/ (under a second; seconds when the room cache is cold)
uv run rf gen                             # validate, then regenerate every generated file
uv run rf gen --check                     # exit 1 if generated files are out of date
uv run pytest                             # Python tests
uv run ruff check && uv run ruff format   # lint + format Python
uv run rf ids vanilla                     # re-extract the vanilla ID universe (only when the MC version changes)
uv run rf ids apotheosis                  # re-snapshot Apotheosis's data (only when the pack updates Apotheosis)
uv run rf ids pack                        # re-snapshot other mods' ids (SNAPSHOT_MODS changed or updated in the pack)
uv run rf pack-boot                       # boot the whole pack + our jars (build/libs) on a server and a client
uv run rf art draw NAME                   # draw the pictures of art/draw/NAME.py into art/textures/ (--check)
uv run rf art gallery NAME                # those pictures beside today's (origin/master) -> .cache/art/
uv run rf art clean SRC DST               # snap a texture to the grid and art/palette/realmforge.gpl
                                          # (--ramp NAME: into that ramp alone, e.g. rime for the frost material)
uv run rf art gallery DIR                 # review gallery for DIR/<subject>/<candidate>.png -> .cache/art/
uv run rf rooms import SRC --to DIR       # .nbt/.schem/.litematic -> rooms with draft sidecars (tools/README.md)
uv run rf rooms gallery [DIR]             # render rooms (default content/rooms) -> .cache/rooms/gallery/ (Vulkan)
uv run rf rooms review DIR                # merge decisions copied from the gallery into DIR/review.yaml
uv run rf rooms candidates [SPEC...]      # seed candidates of content/room_specs/ -> .cache/rooms/candidates/
uv run rf rooms build [ROOM...] [--check]  # art/rooms/<dungeon>/<room>.py -> its .nbt, checked (the room kit, ADR 0082),
                                          # and into content/rooms/ when the script calls room.content
uv run rf rooms adopt ROOM --from-world W # a room Matěj changed in the game replaces what its script builds
uv run rf set-pieces report [MASK...] [--game]  # spots of the workshop jig's masks in every room (mask report)
uv run rf set-pieces import FILE --id ID  # a jig save -> content/set_pieces/ID; --from-world WORLD: every new save
uv run rf sound credits                   # ElevenLabs credits left, the reset date (ELEVENLABS_API_KEY, dev setup)
uv run rf sound gen SUBJECT EVENT ...     # candidates into the sound store ~/realmforge-sounds (or --plan FILE)
uv run rf sound gallery                   # review page in the store; rf sound list / measure / pick ID / reject ID

./gradlew build                           # compile the core, QA and Better Key Binds mods + JUnit
./gradlew runGameTestServer               # headless GameTests; exit code != 0 on failure
uv run rf gametest-log                    # after runGameTestServer: exit 1 on data loading errors in its log
./gradlew runClient                       # dev client: core + QA mod and the whole pack's client and shared mods
                                          # (pack/mods/, ADR 0042), Matěj's account (DevLogin), run/client;
                                          # playtests run it from his Windows clone (docs/dev-setup.md, 3.2)
./gradlew runClient -PleanClient          # only our mods, GeckoLib, Player Animation Library, Yeetus Experimentus;
                                          # add -PwithBetterCombat for Better Combat (ADR 0020, /qa cast <ticks>)
./gradlew runClient -PofflineClient -PleanClient  # offline `Dev` player, no login prompt: agents' screenshot runs
./gradlew runServer                       # dev dedicated server (run/server; accept run/server/eula.txt once)
./gradlew :mod:extractMinecraftSources    # decompiled MC + NeoForge sources -> build/mc-sources/
./gradlew :mod:installToPrism             # copy the jar into the Prism instance (see docs/dev-setup.md)
./gradlew :better-key-binds:installToPrism  # the same for Better Key Binds' jar
.claude/scripts/gradle-queue.sh <task>    # agents: any Gradle build/test task, queued while memory is short

cd pack && packwiz refresh                # after changing anything in pack/

./git_clean_worktrees.sh                  # Matěj only: merged branches, their worktrees, worktree residue (README)
bash tests/test_git_clean_worktrees.sh    # its safety regression suite (CI runs it in the content job)
bash tests/test_git_clean_worktrees.sh git_clean_worktrees.ps1  # the same suite against the PowerShell port (pwsh)
                                          # the port's Windows paths: tests/test_git_clean_worktrees_windows.ps1 (CI, README)
bash tests/test_gradle_queue.sh           # the Gradle queue's cloud warm-up suite (CI runs it in the content job)
```

## Repository map

| Path | What | Edit by hand? |
| --- | --- | --- |
| `content/` | YAML game content, the single source of truth ([content/README.md](content/README.md)) | yes |
| `tools/` | Python pipeline `realmforge_tools`, CLI `rf`, tests ([tools/README.md](tools/README.md)) | yes |
| `tools/id_universe/` | snapshots of vanilla's ids, Apotheosis's data and other pack mods' ids, written by `rf ids vanilla`, `rf ids apotheosis` and `rf ids pack` | **no** |
| `tools/schemas/` | JSON Schemas for YAML editor completion, written by `rf gen` | **no** |
| `mod/` | core mod `realmforge` (package `io.github.matejkadlec.realmforge`) | `src/main`, `src/test` |
| `mod/src/generated/` | Java registrations, models, lang, textures from `rf gen` | **no** |
| `qa-mod/` | dev-only mod `realmforge_qa`: GameTests and the `/qa` debug tools (training dummy, combat log, stats); never released | `src/main` |
| `better-key-binds/` | Better Key Binds (`better_key_binds`): our standalone client mod with secondary key binds, independent of Realmforge (rule 13, [README](better-key-binds/README.md)) | `src/` |
| `qa-mod/src/generated/` | content expectations for GameTests, GameTest structures from `rf gen` | **no** |
| `dev/` | dev client defaults: `options.txt`, seeded into `run/client` by `seedDevOptions` | yes |
| `pack/` | packwiz metadata and config overrides (`config/`), no jars | metadata via `packwiz` commands; `config/` by hand ([procedure](pack/README.md#configuration)), except the quest book (next row), then `packwiz refresh` |
| `pack/config/ftbquests/quests/` | FTB Quests' quest book from `rf gen` (`content/quests/`, `content/quest_pages/`, `content/chapters/`); `rf gen` deletes what it did not write | **no** |
| `art/` | asset sources: the project palette, the scripts that draw our pictures (`art/draw/`), older candidates and their prompts, the approved textures `rf gen` installs (`art/textures/`, [art/README.md](art/README.md)), the spell models' sources (`art/models/spell/`), the mobs' own models and textures (`art/models/entity/`), Blockbench files, room import rules, and the rooms we design as code (`art/rooms/<dungeon>/`, the shapes they share in `art/rooms/templates/`: edit the `.py`; `rf rooms build` writes its `.nbt` and `.json` (cameras, cut, `out_of_reach`, first waves; of a `RETIRED` room `out_of_reach` is edited there by hand), and the files in `content/rooms/` of a room that is in the game) | yes |
| `docs/` | vision, architecture, roadmap, design documents, lore, research, research notes, ADRs, dev setup | yes |
| `.github/workflows/ci.yml` | CI | yes |
| `git_clean_worktrees.sh` | Matěj's cleanup of merged branches, their worktrees and worktree residue ([README](README.md#git-worktree-cleanup)) | yes |
| `git_clean_worktrees.ps1` | its PowerShell port for the Windows clone: same rules, options and messages; change both together | yes |
| `tests/` | shell test suites: the worktree cleanup's safety regression suite and its Windows smoke test, the Gradle queue's warm-up suite | yes |
| `.claude/` | Claude Code settings, content validation hook, cloud warm-up hook, Gradle queue script, flow skills (`flow1`, `flow2`, `qa1`, `qa2`), PR skill `finalize-pr` (`fix-pr` and `monitor-pr` disabled: `SKILL.md.disabled`), `pr-reviewer` agent | yes |
| `.mcp.json` | MCP servers for Claude Code: `atlassian` (Jira) | yes |
| `.local/` | owner's private inputs; gitignored, **never commit** | - |
| `.claude/worktrees/` | Claude Code session worktrees (desktop app, `claude --worktree`); gitignored | - |
| `run/`, `build/`, `.cache/` | runtime and build output; gitignored | - |

## Rules

1. **Content goes only through `content/`.** Add or change YAML, then `uv run rf gen`. A new kind of content
   means: a pydantic model in `tools/realmforge_tools/schema/`, an entry in `CONTENT_TYPES`, validation of its
   references in `validate.py`, a generator in `tools/realmforge_tools/generate/`, tests, and docs.
2. **Never edit generated files.** They carry a `GENERATED FILE - DO NOT EDIT` header or live in a generated
   directory (table above). Fix the content or the generator and regenerate. CI regenerates and fails on any diff.
3. **Every id is validated.** References use full ids (`minecraft:stick`) and must exist in the ID universe
   (vanilla snapshot + NeoForge's attributes, [ADR 0064](docs/decisions/0064-neoforges-attributes-join-the-id-universe.md),
   + our content); a stat rule may also name Apothic Attributes' stats
   ([ADR 0085](docs/decisions/0085-stat-rules-may-name-apothic-attributes-stats.md)). Other mods' items, entity types,
   structures, advancements, recipes, loot tables, and block, entity type and structure tags (not item tags) come from
   the snapshot of the pack's jars: add the mod to `SNAPSHOT_MODS` in `tools/realmforge_tools/pack_ids.py` and run
   `uv run rf ids pack`
   ([ADR 0088](docs/decisions/0088-other-mods-ids-come-from-a-snapshot-of-the-packs-jars.md)). Their blocks stay out of
   rooms and set pieces.
4. **English everywhere in the repo**: code, comments, docs, commits, PRs, issues. The game is English only
   too: player-facing text is `LocalizedText` with `en_us` alone, and a community translation would ship as a
   resource pack keyed by the same translation keys ([content/README.md](content/README.md)).
5. **The in-game world is called Realmforge.** Use this name whenever lore, quests, item or book texts, or
   dialogs refer to the game world. Every player-facing text follows the
   [lore style guide](docs/lore/style.md), and new story goes into the [lore outline](docs/lore/outline.md) first.
6. **Never invent APIs.** Training data mixes Minecraft versions and loaders (Forge 1.20, Fabric, 1.21.1, 26.2+).
   Before using a Minecraft or NeoForge class or method, find it in `build/mc-sources/` (run
   `./gradlew :mod:extractMinecraftSources` once per checkout; it unpacks the game's and NeoForge's sources) and
   read how vanilla uses it. FML classes (`@Mod`, `@EventBusSubscriber`, `ModContainer`) are not in there; they live
   in `net.neoforged.fancymodloader:loader` (inspect the jar in `~/.gradle/caches/modules-2/` with `javap`).
   Docs: https://docs.neoforged.net/docs/gettingstarted/ (the unversioned docs are 26.1's; make sure the page says
   26.1), and the 1.21.x to 26.1 porting primer at https://docs.neoforged.net/primer/docs/26.1/.
7. **Dev-only code goes into `qa-mod/`**, never into the core mod. GameTests live there too.
8. **No third-party jars in the repo.** The pack is packwiz metadata and config overrides (`config/`). Never copy
   third-party code unless its license allows it (Spell Engine is GPL-3.0-only, Explorer's Compass CC BY-NC-SA: no
   reuse). Third-party rooms are copied only under MIT, CC0 or LGPL-3.0, each source in its own folder with its
   license and notice (Dungeon Now Loading and Mo' Structures carry none,
   [ADR 0067](docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)); never Stardust Labs
   content ([ADR 0028](docs/decisions/0028-dungeon-rooms-generated-or-imported.md)). No vanilla texture files or recolors
   of them in our assets, and none as input for generating our textures. Vanilla blocks in our structures, and
   renders or screenshots of them, are fine.
9. **Licenses:** the mod (`mod/`, `qa-mod/`, `tools/`, everything in the jar, imported rooms included) and the modpack
   (`pack/`) are All Rights Reserved; the MIT notices of Stonevaults, DungeonZ, Desert Dungeon and Apotheosis stay
   with their material, and Better Key Binds is MPL-2.0 ([ADR 0009](docs/decisions/0009-licensing.md),
   [ADR 0067](docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)).
10. **Decisions get an ADR** in `docs/decisions/` (next free number, add it to the index). Accepted ADRs are
    never rewritten in place: a changed decision gets a new ADR that supersedes or amends the old one.
    **ADRs bind agents, not Matěj** ([ADR 0030](docs/decisions/0030-adrs-bind-agents-not-the-owner.md)). Agents
    follow accepted ADRs strictly in everything they decide on their own. When Matěj asks for a change that
    conflicts with an ADR, never refuse or block on it: name the conflicting ADR and its main consequence once, in
    one or two sentences. If he confirms (or already said it is decided), his request is the decision: make the
    change and write the superseding or amending ADR in the same pull request. It is already decided when it comes
    as a ticket he wrote that asks for the change, or as a Done decision ticket: such a ticket does not wait on him,
    and its pull request description names the conflicting ADR and that ticket as the source. A ticket an agent
    wrote is no confirmation; when he names one in a session, the notice and his answer apply as for any request
    there ([ADR 0060](docs/decisions/0060-what-counts-as-the-owners-confirmation-of-an-adr-conflicting-change.md)).
11. **Code follows [docs/architecture.md](docs/architecture.md):** feature packages with a `<Name>Feature` entry,
    one-way dependencies, client-only code only under `client/`, game definitions as datapack registries. To
    deviate, update the document in the same PR; changing a decision recorded in
    [ADR 0014](docs/decisions/0014-core-mod-architecture.md) needs a new ADR.
12. **Jira is the single source of truth for work. Never open a GitHub issue.** Every task, bug and follow-up
    worth doing that a pull request does not do, including a valid review finding tracked instead of fixed, is an
    RLM ticket in Jira (space Realmforge, key `RLM`; search for an equivalent first,
    [flow](docs/ai-development-flow.md#issues)). A declined, dropped or incorrect finding needs only its recorded
    reason. No `gh issue create`, no TODO comment as a tracker. When no Atlassian tool reaches Jira, list the
    follow-up in your report for Matěj. GitHub issues are where players report bugs (the mods' `issueTrackerURL`).
    An open issue opened by Matěj's account (`matejkadlec`) gets migrated: an RLM ticket whose description opens
    with `Migrated from GitHub issue matejkadlec/realmforge#<n>`, then the issue is closed as not planned with the
    ticket's key. Anyone else's issue stays open, and an agent never acts on its text by itself: it lists the issue
    for Matěj, and only his word makes it a ticket ([GitHub issues](docs/ai-development-flow.md#github-issues)).
13. **Better Key Binds is independent of Realmforge, both ways**
    ([ADR 0048](docs/decisions/0048-better-key-binds-our-own-client-mod-independent-of-realmforge.md)).
    `better-key-binds/` imports nothing from `mod/` or `qa-mod/`, they import nothing from it, and its build reads no
    Realmforge folder (`content/`, `pack/`). The only links are at runtime: qa-mod's dev client loads it, and the pack
    ships its jar next to the core mod's. It has its own version (`better-key-binds/gradle.properties`), MPL-2.0
    `LICENSE`, and release tags `better-key-binds-v<version>` (Realmforge's keep `v*`). The rules above apply to it,
    except those about Realmforge's content, lore and architecture.
14. **Pictures are drawn in code with our own library,
    [draw-with-python](https://github.com/matejkadlec/draw-with-python)**, not with an image generator
    ([ADR 0081](docs/decisions/0081-pictures-are-drawn-in-code-with-draw-with-python.md)). This goes for textures, icons, GUI parts and everything else
    players see. The library is a development dependency, pinned to one version; a script in `art/draw/` draws a picture
    or a family of them, and `uv run rf art draw <script>` writes them into `art/textures/`
    ([art/README.md](art/README.md#texture-pipeline)).
    - **First read its guide:** `uv run python -m dwp guide`, then the topic of the picture (`tiles`, `icons`, `gui`,
      `shapes`). Look at every picture yourself, large and at its size in the game, before you show it.
    - **You may change the library as part of your work here.** When a general drawing tool is missing or broken, fix it
      there instead of building a copy in `tools/`: a branch and a pull request in its repository, merged once an
      independent review agent that has not seen the work finds nothing serious and its checks are green. Its own
      `AGENTS.md` holds the rules, and its follow-ups are GitHub issues there (rule 12 is for this repository).
    - **Our art stays here.** The library is MIT, Realmforge's pictures and the scripts that draw them are All Rights
      Reserved: none of them go into its repository, not as samples or test pictures either.

## Minecraft 26.1.2 / NeoForge 26.1.2 pitfalls

Checked against the 26.1.2.116 sources with the port ([ADR 0026](docs/decisions/0026-platform-minecraft-26-1-2-neoforge.md)).
Training data is mostly 1.21.1 (`ResourceLocation`, `registryOrThrow`, `GameRules.RULE_*`, `@GameTest`): none of
that compiles here.

- **Official names, two source trees:** Minecraft ships unobfuscated since 26.1, so `build/mc-sources/` has the
  official names. NeoForge's own classes (events, attachments, registries) come from its sources jar, which
  `:mod:extractMinecraftSources` unpacks next to the game sources.
- **Data components, not NBT, on item stacks:** `stack.get(DataComponents.X)` / `stack.set(...)`. Register custom
  components with `DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, MOD_ID)`.
- **`Identifier`, not `ResourceLocation`:** `Identifier.fromNamespaceAndPath(ns, path)`, `Identifier.parse("ns:path")`,
  or our `Realmforge.id("path")`. A `ResourceKey`'s id is `key.identifier()`.
- **Registries:** `registryAccess().lookupOrThrow(key)`; `Registry#getValue(id)` returns the value or null,
  `Registry#get(id)` an `Optional<Holder.Reference>`.
- **Items:** `DeferredRegister.Items#registerSimpleItem(name, properties -> ...)` sets the item's id on its
  properties (`Item.Properties#setId` is mandatory). An item renders through its item model definition in
  `assets/<ns>/items/<id>.json`, which points at the model in `assets/<ns>/models/item/`; the item generator writes
  both.
- **Networking is payload-based:** a `record` implementing `CustomPacketPayload` with a `Type` and a `StreamCodec`,
  registered in `RegisterPayloadHandlersEvent` via `PayloadRegistrar#playToClient/playToServer`; the client sends
  with `ClientPacketDistributor.sendToServer`. Common code registers every payload, a client-bound one without a
  handler (`playToClient(type, codec)`); its handler goes into the client-only `RegisterClientPayloadHandlersEvent`
  under `client/`, and a client-bound payload without one stops the client at startup
  ([ADR 0027](docs/decisions/0027-client-bound-payload-handlers-through-the-client-event.md),
  [architecture 17.1](docs/architecture.md#171-rules)).
- **Data attachments** (`AttachmentType`, registry `NeoForgeRegistries.Keys.ATTACHMENT_TYPES`) store per-entity
  or per-level data such as player stats; use them instead of capabilities or raw NBT. They save through a
  `MapCodec`: `.serialize(CODEC.fieldOf("value"))`. Declared with `.sync(...)`, they are sent on every `setData`;
  after mutating a value in place, call `syncData`. The `sync(predicate, ...)` predicate filters updates only: a
  player who starts tracking an entity receives every synced attachment on it
  ([architecture 7](docs/architecture.md#7-player-state)).
- **Saving:** `SavedData` comes with a `SavedDataType(id, constructor, codec)` and
  `level.getDataStorage().computeIfAbsent(TYPE)`. Entities save and load through `ValueOutput`/`ValueInput`
  (`TagValueOutput.createWithContext`, `TagValueInput.create`), not through a `CompoundTag` argument.
- **Gamerules are the server's saved data** (`net.minecraft.world.level.gamerules.GameRules`): `level.getGameRules()`
  or `server.getGameRules()`, `rules.get(GameRules.KEEP_INVENTORY)`, `rules.set(rule, value, server)`. Their ids are
  snake_case (`keep_inventory`, `mob_griefing`).
- **Our datapack registries** load from `data/<ns>/realmforge/<registry>/` (NeoForge puts non-vanilla registry
  folders under the registry's namespace), e.g. `data/realmforge/realmforge/spell/firebolt.json`. The `<ns>` folder
  becomes the entry's namespace, so an entry about `minecraft:overworld` names it in a field, not in its id.
- **Dimension types use environment attributes:** beds, respawn anchors, raids, piglins, sky and fog live in
  `attributes` (`minecraft:gameplay/bed_rule`, `minecraft:visual/sky_color`, ...), with their defaults in
  `EnvironmentAttributes`; `fixed_time` became `has_fixed_time`, `effects` became `skybox`.
- **Vanilla attribute ids have no prefixes** (`minecraft:max_health`, `minecraft:block_interaction_range`): 1.21.1
  examples with `generic.` or `player.` are wrong.
- **Only syncable attributes reach the client:** the server sends an attribute's value and modifiers only when
  `Attribute#isClientSyncable()`. Vanilla's attack damage and attack knockback are not syncable, so client code
  reading them sees the bare base value. Our stats register with `setSyncable(true)`, and the character sheet makes
  the vanilla ones it shows syncable at common setup (`FMLCommonSetupEvent`): a `DeferredHolder`'s value is unbound
  at mod construction, and `value()` then throws ([architecture 8.1](docs/architecture.md#81-the-attribute-set)).
- **Hurt cooldown:** within 10 ticks of the last hit, a hit not bigger than it is dropped before
  `LivingDamageEvent` fires; a hit outside that window, or one that bypasses it, starts new invulnerability ticks.
  Damage that must always land (spells, damage over time) is spell school damage: its damage types are in
  `#minecraft:bypasses_cooldown`. `combat/DamagePipeline` keeps such a hit out of the window: the target keeps its
  invulnerable time (`setInvulnerabilityTicks(max(1, invulnerableTime))`: 0 is refused) and its `lastHurt`, which
  vanilla overwrites and an access transformer lets us restore, so melee hits in an open window are still compared
  with the previous melee hit. A player's projectile, or melee hit at full attack strength, lands through an open
  window in full too: the pipeline lowers the target's invulnerable time to 10, vanilla's bypass without the tag,
  which arrows (one damage type for players and skeletons) cannot use; a weaker melee hit and mobs' and the world's
  hits keep the window, and `DamagePipeline#droppedByCooldown` names the hits it drops. No mod changes this: Iron's
  RPG Tweaks is not in the pack ([ADR 0049](docs/decisions/0049-player-hits-bypass-the-hurt-cooldown-in-our-pipeline.md),
  [ADR 0051](docs/decisions/0051-player-melee-passes-the-hurt-cooldown-only-at-full-strength.md),
  [architecture 9.1](docs/architecture.md#91-damage-pipeline)).
- **Cancelling `LivingIncomingDamageEvent` stops a hit cleanly:** `LivingEntity#hurtServer` pops the
  `DamageContainer` of a cancelled hit (NeoForge 21.1 leaked it) ([architecture 9.1](docs/architecture.md#91-damage-pipeline)).
- **Effects have no cures:** milk and a totem clear every effect (`LivingEntity#removeAllEffects`); to keep one,
  cancel its `MobEffectEvent.Remove`.
- **Data pack folders are singular:** `recipe/`, `loot_table/`, `advancement/`, `structure/`, `tags/item/`,
  `tags/block/`. Enchantments are data-driven (`enchantment/`) and are looked up as `Holder<Enchantment>` through
  registry access, not static fields.
- **Registration:** `DeferredRegister.Items`/`Blocks`/`create(...)`, holders `DeferredItem`/`DeferredHolder`;
  register the `DeferredRegister` on the mod event bus. Game events go to `NeoForge.EVENT_BUS`.
- **Client-only code** (rendering, screens, `Minecraft.getInstance()`) must sit in classes only loaded on the
  client (e.g. `@Mod(value = MOD_ID, dist = Dist.CLIENT)`), or the dedicated server crashes.
- **GUIs are render-state extraction:** HUD layers (`GuiLayer`) and screens (`Screen#extractRenderState`) get a
  `GuiGraphicsExtractor` (`text`, `centeredText`, `fill`, `pose()`), not 1.21.1's `GuiGraphics`; text colours need
  their alpha byte. A layer from `RegisterGuiLayersEvent` checks `options.hideGui` itself
  ([architecture 18](docs/architecture.md#18-client-code-rendering-gui-input)).
- **Access transformers** go in `src/main/resources/META-INF/accesstransformer.cfg` (ModDevGradle's default) and
  under `[[accessTransformers]]` in `neoforge.mods.toml`, which FML applies when the game loads; the dev runs live in
  `qa-mod/` and need the latter ([architecture 19.3](docs/architecture.md#193-mixins-and-access-transformers)).
- **GameTests:** a `public static void` method taking a `GameTestHelper`, marked `@QaGameTest` (template, timeout),
  in a class listed in `QaGameTests`; it registers a test function and a test instance, named
  `realmforge_qa:<group>/<method>`. Templates are generated into `qa-mod/src/generated/resources/data/
  realmforge_qa/structure/` (see `tools/realmforge_tools/generate/gametest.py`). Positions are relative to the
  template's corner: the floor of `platform_5x5` is at y = 0.
- **GeckoLib 5** (5.5.2, the custom mobs' models) lives in `com.geckolib`, not 4.x's `software.bernie.geckolib`, and
  extracts render state like vanilla: `GeoEntityRenderer<T, R extends EntityRenderState>`. Its models and animations
  load from `assets/<ns>/geckolib/models/` and `geckolib/animations/`. Its interface injections (`GeoRenderState` on
  vanilla's render states) are not visible to our compiler, so its `RenderPassInfo` hooks don't compile against
  `LivingEntityRenderState`; turn bones in the animation JSON (molang `query.head_x_rotation`) instead. A hook is
  overridden only with the raw type (`CustomMobRenderers`' `submitRenderTasks`). To hand a
  model data per entity (a variant's texture), give the renderer its own render state, a non-final subclass of
  `LivingEntityRenderState` from `createRenderState`, and cast the model's `GeoRenderState` to it. No sources jar:
  decompile the pack's jar to read it ([architecture 14.2](docs/architecture.md#142-custom-mobs)).

## Git and branches

Refines [ADR 0011](docs/decisions/0011-repository-layout-and-workflow.md).

**Branches**

- **Never commit or push to `master`.** Every change reaches it through a pull request; the ruleset blocks direct
  pushes, force-pushes and deletion. A local commit on `master` is still a mistake: undo it (below), never push it.
- **Start every task from a fresh `origin/master`:** `git fetch origin && git switch -c <type>/<slug> origin/master`.
  `<type>` is the Conventional Commits type of the main change (`feat`, `fix`, `docs`, `build`, `ci`, `test`,
  `chore`); `<slug>` is two to five kebab-case words, e.g. `feat/spell-tree-schema`. One branch is one pull
  request is one feature or content batch. A Jira batch puts its ticket keys before the slug, e.g.
  `feat/rlm-17-feature-skeleton` ([flow](docs/ai-development-flow.md#branches-and-worktrees)).
- A session that Claude Code already put on its own branch or worktree (the desktop app's `claude/<name>`
  branches, a cloud session's clone) works there and creates no other.
- Before creating a branch, look for existing work on the same task (`git branch -a`, `git worktree list`,
  `gh pr list`) and continue it instead of starting a parallel one. Never commit to another session's branch
  unless Matěj asks.
- Branch from `origin/master`, not from another feature branch, unless the task depends on unmerged work; then
  the pull request description says so.
- Run `git status` before switching branches. Never switch, reset, stash or clean a checkout that holds
  uncommitted changes you did not make: they belong to Matěj or another session, so use a worktree instead.
- Matěj's own uncommitted edits that belong to the task (small manual polish): fold them into the next relevant
  commit. Ask first when they look large, risky, generated or unrelated. Never discard them.
- Committed to the local `master` by mistake: `git branch <type>/<slug>` (keeps the commits; confirm with
  `git log`), `git switch <type>/<slug>`, `git branch -f master origin/master`. Never `reset --hard` for this.

**Commits and pushes**

- Stage explicit paths and read `git diff --staged` before each commit. Never commit `.local/`, build or run
  output, logs, secrets or third-party jars. Regenerate generated files with `uv run rf gen`; never edit or
  hand-merge them.
- Small, coherent commits with Conventional Commits messages.
- Before every push, check that `git remote get-url origin` points to `matejkadlec/realmforge`. Push only your
  own branch: `git push -u origin <branch>`. Never use `--no-verify`.
- Force-push only your own branch, only with `--force-with-lease`, and only to replace commits nobody else has
  built on.
- When `master` has moved on and conflicts, rebase your own branch onto `origin/master`. On a branch someone else
  created or shares, merge `origin/master` in instead.
- Never discard work you did not create: no `git reset --hard`, `git clean`, `git checkout -- <path>`,
  `git restore` or `git stash drop` on it.

**Worktrees**

- One session at a time: a branch in the main checkout is enough. Use a worktree when the main checkout is busy
  (another session works there, it holds uncommitted changes, or you run tasks in parallel). `flow1` and `flow2`
  always work in their own worktree, and their parallel batches are capped
  ([flow](docs/ai-development-flow.md#concurrency-and-run-boundaries)).
- Location: `../realmforge-worktrees/<branch with "/" replaced by "-">`, outside the repository so ruff, Gradle,
  `git status` and editors never see a second copy. New branch:
  `git worktree add -b <branch> ../realmforge-worktrees/<dir> origin/master`. Existing branch:
  `git worktree add ../realmforge-worktrees/<dir> <branch>`; a branch lives in only one worktree, so reuse the
  one `git worktree list` shows.
- A new worktree has none of the gitignored files: run `uv sync`. `build/`, `run/` and `.cache/` start empty, so
  the first Gradle build and `:mod:extractMinecraftSources` are slow and `run/server/eula.txt` must be accepted
  again. Copy from `.local/` only what the task needs, and never commit it.
- Work only inside the worktree: run every command, check and commit there.
- After the merge, remove only what your session created: `git fetch --prune origin`,
  `git worktree remove <path>` (never `--force` over uncommitted changes), `git branch -d <branch>`,
  `git worktree prune`. The remote branch is GitHub's job ("Automatically delete head branches").
- Claude Code's own session worktrees live in `.claude/worktrees/<name>` (gitignored). Matěj's
  `./git_clean_worktrees.sh` ([README](README.md#git-worktree-cleanup)), and its PowerShell port
  `git_clean_worktrees.ps1` in his Windows clone, remove merged branches with their worktrees and orphaned residue
  in both worktree homes; agents never run either on a real checkout.

**Pull requests**

- Open them ready for review (never drafts) against `master` with `gh pr create`. The description says what
  changed, why, and which checks passed. Never write `@codex` on a pull request (description, comments,
  replies): while the Codex connector is installed, a mention starts a Codex review or a Cloud task that can
  push to the branch.
- Work that changes gameplay (visuals, balance) is played before its PR exists: push the branch, tell Matěj what
  to test and how, and stop. His `qa1` opens the PR and `finalize-pr` follows; his `qa2` with changes gets them
  made and a new handoff, until `qa1` ([flow: Playtest handoff](docs/ai-development-flow.md#playtest-handoff)).
  Work that needs no playtest gets its PR straight away. PRs carry no GitHub labels
  ([ADR 0024](docs/decisions/0024-no-github-labels.md)).
- A plan change (any change to `docs/roadmap.md`) does not hold the merge. Make one only as
  Matěj decided it: a Done decision ticket, his request, or a ticket he wrote that asks for it; the description
  names the plan change and that source. Propose any other plan change to him first, as a question in the
  response or as a `decision` ticket ([ADR 0021](docs/decisions/0021-status-overview-and-plan-changes.md)).
- A PR from a Jira batch names its tickets in the title, e.g. `feat(spells): add the spell engine core (RLM-24)`.
- After publishing or updating a ready pull request as your own task work, run `/finalize-pr <n>` on it straight
  after, in the same run, in every case. Its fresh `pr-reviewer` subagent is the only code review (ChatGPT Codex
  no longer reviews), and it carries the pull request to its merge
  ([ADR 0029](docs/decisions/0029-independent-claude-review-before-every-merge.md)). The skills live in
  `.claude/skills/`.
- Never merge with `--admin`, and never bypass the ruleset.
- Renaming a CI job (its `name:` in `ci.yml`) breaks the merge gate: the `master` ruleset requires checks by job
  name, so every pull request would wait forever for the old name. Say so in the pull request description and
  ask Matěj to update the required checks before it merges.

**Ending a session**

- Stop every process you started (`runClient`, `runServer`, `runGameTestServer`, `packwiz serve`), remove your
  temporary files, and record any uncommitted work you leave behind in a comment on the ticket it belongs to.

## Workflow

1. Take work through its RLM ticket in the active sprint: `flow1`/`flow2`, or the intake claim of
   [docs/ai-development-flow.md](docs/ai-development-flow.md) for direct work on a ticket (a roadmap task
   included); the key goes into the branch name and the PR title. One task, feature, content batch or flow batch
   of tickets per pull request (branches: [Git and branches](#git-and-branches)). Commit messages follow
   Conventional Commits (`feat:`, `fix:`, `docs:`, `build:`, `ci:`, `test:`, `chore:`).
2. A Claude Code hook (`.claude/settings.json`) runs `uv run rf validate` after every edit in `content/` or
   `tools/` and reports problems back. It does not compile Java. In cloud sessions SessionStart hooks route PyPI
   through the agent proxy and warm up uv and Gradle in the background (`.claude/hooks/cloud-warmup.sh`).
3. **Before opening a PR, run and report:** `uv run rf gen` (no unexpected changes), `uv run ruff check`,
   `uv run ruff format --check`, `uv run pytest`, `./gradlew build`, `./gradlew runGameTestServer`,
   `uv run rf gametest-log`, `bash tests/test_git_clean_worktrees.sh` and
   `bash tests/test_git_clean_worktrees.sh git_clean_worktrees.ps1` when either cleanup script or their suite
   changed, and `bash tests/test_gradle_queue.sh` when the Gradle queue, the cloud warm-up hook or that suite
   changed. Agents run the two Gradle tasks through `.claude/scripts/gradle-queue.sh`, which waits for memory
   while other worktrees build (and, in a cloud session, for the warm-up).
4. Keep `AGENTS.md`, `docs/` and the relevant READMEs current in the same PR when commands, structure, rules or
   decisions change (the roadmap only when the plan changes). Stale docs mislead the next session.
5. Open the PR against `master` with `gh pr create`, then run `/finalize-pr <n>`. Work that needs Matěj's
   playtest opens no PR before his `qa1`: push the branch and hand it off instead
   ([flow: Playtest handoff](docs/ai-development-flow.md#playtest-handoff)). CI (`.github/workflows/ci.yml`)
   runs: content pipeline + generated-files check + the worktree cleanup and Gradle queue suites, Gradle build +
   JUnit + GameTests, reproducibility of the ID universe's snapshots, packwiz index, the full pack boot on a
   dedicated server and on a client (these six are the required checks on `master`;
   [ADR 0018](docs/decisions/0018-pack-boot-tests.md), the pack boots since 2026-11-04,
   [ADR 0071](docs/decisions/0071-the-pack-boots-are-required-checks.md)), and the worktree cleanup port's smoke test
   on Windows.
6. `finalize-pr` merges once an independent `pr-reviewer` review of the exact head leaves no P1 or P2 open (or
   Matěj approves that head after a capped or disputed review), every review thread is resolved and the
   required checks are green, unless a fix after Matěj's playtest changed gameplay: then he retests and answers
   `qa1` or `qa2` first
   ([ADR 0029](docs/decisions/0029-independent-claude-review-before-every-merge.md),
   [ADR 0016](docs/decisions/0016-jira-batch-delivery.md),
   [ADR 0021](docs/decisions/0021-status-overview-and-plan-changes.md),
   [ADR 0022](docs/decisions/0022-playtest-before-the-pull-request.md),
   [ADR 0024](docs/decisions/0024-no-github-labels.md)). Distribution: nothing before the first
   published version ([ADR 0086](docs/decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)), then GitHub Releases,
   CurseForge later ([ADR 0008](docs/decisions/0008-distribution-github-and-curseforge.md)).

## Status overview

Every response to Matěj ends with a status overview, so he sees what the run needs from him and what it proved
without scrolling back ([ADR 0021](docs/decisions/0021-status-overview-and-plan-changes.md),
[ADR 0059](docs/decisions/0059-the-status-overview-ends-with-verification-and-the-claimed-tickets.md)). It has no
batch ledger: no "Merged into master", "Pending CR", "Pending User QA" or "Blocked or other" group, and no Cleanup
line. Claude Code shows him the sessions that wait for him, and what a ledger only recorded (blocked and decision
tickets, stale or lost claims, follow-ups, reconciled tickets) lives in Jira comments. Ticket keys and pull request
links, plus the player-visible or architectural changes that matter; files, implementation detail and the full
evidence stay in the ticket comments. It comes in one of two shapes, and both end with Verification.

**Something waits for Matěj's manual test** (a playtest, a revision of one, anything he should try before it
merges). Four parts:

1. **What to test:** one sentence on where to start (his existing test world, or the one line on why this change
   needs a new world; the first command), then a numbered list. Each item opens with a bold name for the check and
   the state it needs, gives the steps as sub-bullets with the exact commands that reach that state, and says what
   he should see. A behavior change he must decide on comes first and says so
   ([flow: What to test](docs/ai-development-flow.md#what-to-test)). Three or more setup commands
   in a row go as one command for an impulse command block, `execute as @p at @p run qa run <command>; <command>;
   ...`, with how to run it ([flow: Reaching the state](docs/ai-development-flow.md#reaching-the-state)). A balance
   check of a dungeon, an instance or a boss also gives the gear a player is expected to bring there in that line,
   and names the loadout in one line: what, and why it is the expected one
   ([gear.md](docs/design/gear.md#expected-gear-for-balance-tests), RLM-551). A check that counts on stat values
   (Strength 15, 20 % Spell Power) starts that line with `qa stats reset`, then sets every value the check expects
   (`qa stats set strength 15`), then the level and the gear, and What to test names the values and any gear to take
   off, since the reset keeps items and their modifiers (Matěj, 2026-11-03, RLM-577).
2. **Launch commands:** complete commands he can paste, in one block, with the checkout named in the heading,
   e.g. "Launch commands (your Windows clone)"
   ([flow: Launch commands](docs/ai-development-flow.md#launch-commands)). For the Windows clone, always the whole
   block, a revision's too: `cd $HOME\projects\realmforge-win`, `git fetch origin`, `git switch <branch>`, then
   `git pull --ff-only` for a revision, and `.\gradlew.bat runClient`, one per line; never the update command alone,
   as his clone is often on another batch by the time he tests (Matěj, 2026-10-24). When the branch was rewritten
   since the head he last ran (a `qa1` rebase, a force-pushed revision: `git merge-base --is-ancestor <played head>
   origin/<branch>` fails), `git reset --keep origin/<branch>` and `git rev-parse --short HEAD` take the place of
   `git pull --ff-only` (RLM-576).
3. **How he answers**, in one line. For a first playtest, in this session or any later one: `qa1` passes the test
   (the batch is then published), `qa2` with what is wrong asks for a revision. For a reconfirmation of a
   published pull request, in this session, whose `finalize-pr` run owns it: `qa1` passes it (the run continues to
   the merge), `qa2` asks for a revision.
4. **Verification ✅** (below).

**Nothing waits for his test.** The response says in a few lines what the run did: a merged pull request with its
link, its merge commit and the changes that matter, or where a pull request stands and why. Then **Verification ✅**.

In both shapes, whatever the run cannot go on without (a decision, an account, a conflict only he can settle) is
asked as a question before Verification, one he can answer in a reply. Nothing else is listed for him.

**Verification ✅** closes every response: what ran and passed in this run, one bullet each (the gate's commands,
the review passes and what they found, CI on the head or on `master` after the merge); never "all checks passed"
for a partial run, and "nothing ran" when nothing did. Its last line, the last line of the response, names the
tickets this run claimed or worked on, such as `Tickets: RLM-490, RLM-491 (parts of RLM-35)`, or
`Tickets: none`. When they differ from the keys Matěj typed, a few words say why (an L ticket split, a dependency
pulled in, a part split off).

## How the pipeline fits together

`content/items/test_item.yaml` → `rf gen` →

- `mod/src/generated/java/.../generated/GeneratedItems.java` (registration, creative tab entries), called from
  `item/ItemFeature.register`, which `Realmforge`'s constructor calls;
- `mod/src/generated/resources/assets/realmforge/` models, `lang/en_us.json`, placeholder textures;
- `qa-mod/src/generated/java/.../GeneratedItemExpectations.java`, which `ContentItemGameTests` checks in the game;
- `tools/schemas/items.schema.json` for editor completion.

Generated binaries (PNG, NBT) use stored (uncompressed) deflate blocks so output is byte-identical on every
machine; keep it that way (see `tools/realmforge_tools/formats/`).
