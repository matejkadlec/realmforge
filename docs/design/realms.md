# Realms

> The realm progression structure (RLM-40): which realms Realmforge has, how a player moves through them, and what
> fills them. Written on 2026-10-12 from Matěj's decisions of 2026-10-11 and 2026-10-12 (Jira RLM-40 and RLM-47) and
> the reference-game research ([reference-games.md](../research/reference-games.md), cited by item ID such as
> RE-9). Updated on 2026-10-16 with the v1 realm layout (RLM-188): Matěj's decisions of 2026-10-14 to 2026-10-16 on
> level bands, chapters and caps, realm names, new and dropped realms and realm tool tiers. Updated on 2026-10-20 with
> two renames: Olympus became Asgard, opened from about level 15 (RLM-245), and Prestoria became Atlantis, a water
> realm (RLM-265). Updated on 2026-10-27 with Matěj's names of 2026-10-22 (RLM-357,
> [ADR 0054](../decisions/0054-skyhearth-and-deepholm-amend-asgard-and-atlantis.md)): Asgard is Skyhearth, its king
> Taveth, and Atlantis Deepholm; and with his chapter 2 decisions of 2026-10-25 to 2026-10-27 (RLM-432): Astone, the
> Unbroken and her drops, Cairnfolk houses, and no tool speed rule. It is a first version: Matěj expects to change
> it after playing, so it sets rules and direction,
> not every detail. Realm names are the names players read, approved by Matěj with the
> [lore outline](../lore/outline.md) (RLM-139, RLM-188); mob and
> place names are working names. The [Void realm](#the-void-realm) section is RLM-95's design, which waits for his
> approval (RLM-164). Plan: [roadmap](../roadmap.md); the XP model that fills the bands:
> [leveling.md](leveling.md); the Nether and End: [ADR 0025](../decisions/0025-remove-the-nether-and-end.md), amended
> by [ADR 0032](../decisions/0032-v1-realm-layout-amends-the-nether-and-end-removal.md).
>
> **Stages:** the world of chapters 1 and 2 is M2, in two steps: v0.1.0, where both chapters can be played from start to
> end, and v0.2.0, which adds the parts the quest book only tells until then
> ([roadmap](../roadmap.md#m2-in-two-steps), [ADR 0086](../decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)).

## At a glance

v1 has eight realms on the main path and one hub (Matěj, 2026-10-14 and 2026-10-15, RLM-188; the hub opens earlier
since 2026-10-17, RLM-245). Bands overlap, as in WoW Classic: each realm starts 2–6 levels before the previous one
ends, and bands are 8–14 levels wide, so some realms are deeper than others and a player can come back for a harder
optional dungeon.

| Realm | Name | Levels | Chapter | Milestone | Identity | Signature content |
| --- | --- | --- | --- | --- | --- | --- |
| [Overworld](#overworld) | Overworld | 1–10 | 1 | M2 | home | the first story realm; realm portals built anywhere |
| [Stone realm](#the-stone-realm) | Undervault | 6–18 | 2 | M2 | earth and stone | one giant cave, the mine of the whole game, Cairnfolk houses and the Hewn's Mine, catacombs, a boss arena, ancient debris |
| [Desert realm](#the-desert-realm) | Sunwastes | 16–24 | 3 (twin of 4) | M4 | sun and sand | dunes and big oases, pyramid and sphinx dungeons |
| [Tundra realm](#the-tundra-realm) | Everwinter | 20–30 | 4 (twin of 3) | M4 | frost | frozen lakes with something beneath, a nordic fortress, an ice castle |
| [Hub realm](#the-hub-realm) | Skyhearth | from about 15 | none | later | the heavens | a celestial city and palace full of NPCs, the centre of the game: quests into Sunwastes, Everwinter and every later realm, trading |
| [Water realm](#the-water-realm) | Deepholm | 26–40 | 5 | later | water | under water up to about y 128: sand hills, coral reefs, kelp and shipwrecks on the seabed, an underwater city, the Ocean Monument |
| [Swamp realm](#the-swamp-realm) | Quagmire | 36–44 | 6 | later | slime | slime-block biomes, several kinds of slime, a slime dungeon |
| [Fire realm](#the-fire-realm) | Ashfire | 40–52 | 7 | later | fire | black and red plains, burnt trees, lava lakes, volcanoes, grounded dragons |
| [Void realm](#the-void-realm) | Unmade Isles | 48–60 | 8, the last of v1 | later | void | islands joined by bridges and chains, guard towers, the Void Cathedral and the finale, malachite gear |

**Names** (Matěj, RLM-139 and RLM-188): the names players read, from the
[lore outline](../lore/outline.md#the-realms). **A realm's name has no article** (Matěj, 2026-10-15 and 2026-10-16):
Overworld, Undervault, Sunwastes, Everwinter, Skyhearth, Deepholm, Quagmire, Ashfire, Unmade Isles, in every text and
every document, as a name, a label or a title. **A sentence that refers to the realm takes "the" almost everywhere,**
as with the Nether ("Enter the Nether", "I was at the Nether"), the Overworld too ("back to the Overworld"; Matěj,
2026-10-31, RLM-337), and **every realm's entry quest is titled "Enter the {realm}"** (Matěj, 2026-10-19, RLM-265,
refining RLM-188's "never 'the', anywhere"; [style guide](../lore/style.md#text-types)). Where a player first meets
one (the guide, the arrival title), it carries a plain subtitle with its element, such as "Undervault — Stone Realm".
This document keeps "stone realm", "desert realm" and so on as plain descriptions, and so does the refusal at the
realm portal's sealstone: "You are not eligible to open a portal to the stone realm." (Matěj, 2026-10-20). Renamed on
2026-10-15: the Rimefields became Everwinter, the Forgefire Ashfire, and the Brink Unmade Isles (RLM-188). Renamed
later: Olympus became Asgard (2026-10-17, RLM-245), and the prehistoric Prestoria became the water realm Atlantis
(2026-10-19, RLM-265); on 2026-10-22 Asgard became Skyhearth and Atlantis Deepholm, to drop borrowed mythology
(RLM-357, [ADR 0054](../decisions/0054-skyhearth-and-deepholm-amend-asgard-and-atlantis.md)).

## Progression rules

### Realms

- **A realm is a custom dimension built around one style of biome**, not one biome: a desert with big oases, a
  tundra with frozen lakes. Each realm splits into sub-regions of rising level, like a Hytale zone with its three
  regions (RE-3). The level ranges this document gives them are the old area model: since RLM-240, mob levels
  follow the player, floored at the realm's entry level.
- **v1 has the realms of [At a glance](#at-a-glance); more may follow.** Not every realm has to be on the main path:
  some exist only for gear or a specific item, and progress may run through two realms at once (FTB Architect's Exodus
  is the reference; the twins of chapters 3 and 4 do). An optional side realm takes its level from the realms a player
  must visit to reach it (PR-15).
- **The Void realm is always the last realm on the main path** (Matěj, RLM-95). A new main-path realm joins the
  chain before it, never after it, so its chapter is always the last one and its level band the game's highest.
  Its place is data, not code: adding a realm before it moves its level band (its realm entry's `levels` and its
  `dimension_rules`' `entry_level`) and its signet's recipe down the chain ([The Void realm](#the-void-realm)).
- **Portals start in Overworld** (Matěj, RLM-188): a portal in Overworld opens onto any realm the player has
  unlocked, and a portal built inside a realm opens only back to Overworld, so a trip between realms goes through
  Overworld ([realm portal spec](realm-portal.md#edge-cases)).
- **Every realm feels full**, like a well-modded Overworld (Regions Unexplored, Better Villages, random structures
  and dungeons), never empty like the vanilla End: neutral mobs, animals, small structures, vegetation and landmarks.
  That is measured, not guessed (WF-1, WF-2):
  - small sites (camps, ruins, mine entrances) every 12–16 chunks, medium sites every 18–42 chunks, landmarks every
    40–80 chunks, checked by a GameTest that counts structures per area;
  - spawn tables per biome with passive, ambient and hostile mobs, so no realm has only hostile life (WF-14);
  - a friendly or neutral faction next to a hostile one, each with its own settlements (WF-3);
  - one identity element visible on the realm's mobs and drops (RE-5), and music and ambience from the start (RE-8);
  - Skyhearth is the exception: a small, passive realm of NPCs ([The hub realm](#the-hub-realm)).
- **No horror realm with limited visibility** (RE-18). Every realm has its own light (glowstone, crystals, a sky),
  so Night Vision is a comfort, not a requirement.

### Chapters and levels

- **A realm is a chapter, the story's eight** (Matěj, RLM-188; the twins as two chapters since 2026-10-30, RLM-466):
  chapter 1 is Overworld, chapter 2 Undervault, chapter 3 Sunwastes, chapter 4 Everwinter, then Deepholm, Quagmire,
  Ashfire and Unmade Isles as chapters 5 to 8, the numbers the quest book, the guide and the story share. Skyhearth is
  no chapter. The twins share one level cap and run side by side: each has dungeons across its own band, and the player
  alternates between them (waystones make that easy). The old rule "10 levels per chapter" is gone; Matěj expects to
  change the numbers at least once after playing.
- **A chapter's level cap is its last level:** 10, 18, 30, 30, 40, 44, 52 and 60, raised by the chapter's main
  questline (Matěj, 2026-10-15; C2 implements it, [architecture 10.2](../architecture.md#102-leveling)). The twins
  share cap 30, so chapter 3's end raises no cap and chapter 4's raises it to 40 (RLM-367). Until chapter 3
  exists, chapter 2's end raises the cap to 20 instead of 30 (Matěj, 2026-12-28, RLM-773). XP stops at the cap, so a
  finished chapter brings no level by itself ([leveling.md](leveling.md#chapters-and-caps)).
- **What is mandatory:** every realm's main questline and its signet, for both twins too (the twin seal needs both
  shards). Not every dungeon or boss is. Levels can also come from repeatable instanced dungeons.
- **A main questline ends at about two thirds of its band,** so the next realm opens at the start of its own band,
  and the top of a band holds harder optional content a player comes back for.
- **Levels 1–10 are Overworld's, and Undervault opens at about level 6.** The old "levels 1–5 in Overworld" is gone.
  Mob levels follow the player, never below a realm's entry level (Matěj, 2026-10-16, RLM-240;
  [apotheosis.md](apotheosis.md#mob-levels-and-loot)). A realm is entered from its entry level on, beside its unlock
  (RLM-306, [ADR 0076](../decisions/0076-a-realm-is-entered-from-its-entry-level-on.md), which replaces the earlier
  "no hard level lock"). Undervault opens through chapter 1's main questline, whose final boss quest, against the
  Illusioner, is the realm's unlock quest ([realm portal spec](realm-portal.md#access-and-unlocks); Matěj, 2026-10-16;
  [Overworld](#overworld)). The item rule of [Opening the next realm](#opening-the-next-realm) (RE-9) covers
  Undervault too, since that boss comes in v0.1.0: the Illusioner drops the Stone Signet Shard, crafted with diamonds,
  Overworld's most precious gem, and stone into the Signet of the Undervault (RLM-395).
- 1 stat point (Matěj, 2026-10-15, RLM-196) and about 1 skill point per level; spell limits per chapter as in D4
  (RLM-54), only a rough guide for active spells since 2026-11-04 (RLM-624): the real guide is the tree's shape, 2–3
  spells a row, a row for every 5 points spent in the tree (RLM-631; it was a row every 6 levels), about 5–6 spells
  (active and passive) a chapter.
- Each chapter ends in a short main quest chain whose last step opens the next band (PR-1); everything else is
  optional.

<a id="realm-tool-tiers"></a>

### Tool tiers and gated ores

**No tool speed rule** (Matěj, 2026-10-26, RLM-194, RLM-450): every pickaxe mines every realm's blocks at its normal
speed. This drops the realm tool rule of 2026-10-15 in every form, both its reduced efficiency for an earlier realm's
tool (a first guess of 25 %) and its "Undervault is the exception: every pickaxe is 100 % effective there", which
Matěj never meant as an exception (2026-10-25). His reasons: vanilla's and other mods' blocks fill the realms (sand in
Sunwastes, structures of vanilla blocks, gravel and tuff in Undervault), a per-block rule cannot work as intended, and
he likes a per-dimension rule less than none. Undervault's own blocks are harder than vanilla's instead
([The stone realm](#the-stone-realm), RLM-450).

What stays (RLM-194, M4, where the first pickaxe above netherite comes):

- **The tiers follow Apotheosis's world tiers, not realms** (Matěj, 2026-10-26; [apotheosis.md](apotheosis.md)):
  Haven, vanilla pickaxes from wood to diamond; Frontier, netherite, unlocked in Undervault; Ascent, unlocked in
  Everwinter; Summit, unlocked in Quagmire; Pinnacle, unlocked in Unmade Isles, perhaps malachite. Sunwastes, Deepholm
  and Ashfire add no tier, and Skyhearth has nothing to mine. This replaces the tier per realm of 2026-10-15 and the
  twins' two tiers.
- **Gated ores** (Matěj, 2026-10-15 and 2026-10-16): some of Undervault's ores drop nothing for a pickaxe below their
  tier, like obsidian mined with an iron pickaxe, so players come back for them. There is one per world tier from
  Ascent on, each needing that tier's pickaxe; they spawn from the start, so a first visitor sees ores they cannot
  mine yet, and they are probably curio materials, not gear. The recipes of the pickaxes above netherite are open
  ([open question 13](#open-questions)).
- **In M2** nothing is gated: no pickaxe above netherite exists yet. M2 keeps Undervault's harder blocks (RLM-450), its
  ancient debris (W2a) and the netherite templates in its dungeon loot (W6).

### Gear archetypes

Matěj's direction for armour (2026-10-15), designed step by step as sets, weapons and curios are needed:

- **Melee:** vanilla armour (armour and armour toughness).
- **Caster:** robes in leather, iron, diamond and netherite tiers, made mainly from a magic cloth, with magic shield,
  spell power and mana, and no armour. A full diamond-tier caster set costs about as much effort as a full diamond
  set (24 diamonds). The cloths keep half of their tier's base material (an iron ingot in Spellweave, a diamond in
  Arcane Silk; Claude's decision, 2026-10-15), and the netherite step is vanilla's smithing upgrade (Matěj). The sets
  are Apprentice's (wool), Spellweave, Arcane Silk and Netherite (RLM-197); a caster's weapon is a wand in vanilla's
  seven materials, wood to netherite (RLM-172), made from an amethyst shard over the material over a stick. A wand
  takes both hands: no shield while it is held, and every shield stays locked for 3 minutes after (Matěj,
  2026-10-26). A shield taken in hand during the lock goes into the bag, never the hotbar, and drops at the feet only
  when the bag is full; the lock ends at a death or a logout (Matěj, 2026-10-28, RLM-461).
- **Ranged and rogue:** less armour than melee, dodge chance and movement speed; partly base materials plus an
  advanced leather from animals that are hard to kill and spawn only in some biomes (that leather plus diamonds
  makes the diamond-tier set).
- Claude's first proposal for Overworld and Undervault:
  [Realmforge: gear v1 – Overworld a Undervault (návrh)](https://claude.ai/code/artifact/bbef7300-4ccc-4901-8cac-4e18005d2f22)
  (Czech), which Matěj tuned on 2026-10-15.

**Piece names by archetype** (Matěj, 2026-10-23, RLM-377): the default names of armour pieces follow the archetype,
the play style rather than the class (a Warrior plays melee). They apply to every set crafted from shared core
materials (Spellweave, Arcane Silk, netherite robes, the Twins set of Sunsteel and Icesteel); unique and loot-only
items may have names of their own. The set's name goes in front: "Spellweave Cap", "Twins Robes". Item ids may keep
older names (the Apprentice's `apprentice_hat` is the Apprentice's Cap).

| Slot | Melee | Caster | Ranged |
| --- | --- | --- | --- |
| Head | Helmet | Cap | Hood |
| Chest | Chestplate | Robes | Tunic |
| Legs | Leggings | Pants | Greaves |
| Feet | Boots | Sandals | Tabi |

Melee keeps vanilla's names.

### Dungeons

- **2–4 dungeons per realm**, some procedural, some instanced. An instance portal can sit in a structure that spawns
  in the realm.
- **0–3 bosses per dungeon:** trash and loot only; one boss; or miniboss → miniboss → boss.
- **Completion rule: only instanced dungeons have one, killing the final boss.** A wave-survival instance (waves in
  an instance, like Hytale's wave fights) completes when its last wave is cleared. Open-world dungeons (like a Nether
  fortress) have no defined completion.
- **Endings vary** by dungeon type ([ADR 0012](../decisions/0012-procedural-dungeons-and-dimensions.md)): a boss
  lair, a treasury, waves, an escape, a mounted run, ruins to explore.
- **Every progression item has a guaranteed source:** keys and chain items drop at 100% (LE-1), and an NPC sells the
  keys of dungeons already done (LE-2), so a failed or repeated run never needs luck.
- **Before every realm's final boss** stands an optional "Prepare" quest with recommended gear and items (Matěj,
  2026-10-16, RLM-224).
- **Open-air instances** (Matěj, 2026-10-19, RLM-264): instanced dungeons may also lie under the sky, like WoW's
  Stratholme or Hytale's dungeons, an open area closed in by mountains or cliff walls with void beyond. They need a
  second instance dimension with sky light and daylight (M4, RLM-327).
- **Realmforge Trials** (Matěj, 2026-10-19): every realm's non-story dungeons and bosses sit in one quest chapter
  group, with no dependencies between them except that the realm is unlocked.

### Structures from other mods

World-generated dungeons and their mobs may come from other mods, placed into our realms with their blocks swapped
for the realm's (Lithostitched processors, Structurify), with boss-like mobs only if they are lightweight (Matěj,
2026-10-18 and 2026-10-19, RLM-264, [ADR 0044](../decisions/0044-third-party-mods-by-milestone.md); every mod and
its milestone in the [research note](../research/third-party-mods.md)). **Each structure appears only in its realm,
never also in Overworld.** Vanilla strongholds are off from M1.

| Realm | Structures | Milestone |
| --- | --- | --- |
| Overworld | Dungeons Enhanced: Large Dungeon, Tower of the Undead, Druid Circle, Pillager Camp, Pirate Ship, Fishing Ship, Monster Maze (dark, pale), Jungle Monument, Stables, Ruined Building, Mushroom House, Tree House, Miners House; YUNG's suite, Dungeons and Taverns, MVS, Battle Towers, Underground Worlds; the illager mods and the villages (CTOV with Village Taverns) | M2 (RLM-315, RLM-318) |
| Overworld, late | Ancient Cities through Dungeons and Taverns' Ancient City Overhaul, with a Warden of level 40 and more for a later questline (Overworld's structure floor of 40 for Ancient Cities, RLM-342); Golem Dungeons' Sculk Factory beside them | later |
| Undervault | Dungeons Enhanced: Deep Crypt, Dungeon Variant (set into the cave walls); Golem Dungeons: Abandoned Factory | M2 (RLM-316) |
| Sunwastes | Dungeons Enhanced: Desert Tomb, Desert Temple, Hay Storage; YUNG's Cave Biomes: Lost Caves | M4 (RLM-325) |
| Everwinter | Dungeons Enhanced: Castle, Ice Pit, Witch Tower, Watch Tower; YUNG's Cave Biomes: Frosted Caves; The Lost Castle in the tundra | M4 (RLM-325) |
| Deepholm | Dungeons Enhanced: Elders Temple, Sunken Shrine, Flying Dutchman (a ghost ship 20–40 blocks above the seabed, through a start-height override); the vanilla Ocean Monument, through YUNG's Better Ocean Monuments (RLM-265) | with the realm |
| Quagmire | Dungeons Enhanced: Tall Witch Hut; Grim Kingdoms (a ruined castle in the swamp) | with the realm |
| Ashfire | Dungeons Enhanced: Black Citadel; Golem Dungeons: Piglin Factory | with the realm |
| Unmade Isles | MSS – Moog's Soaring Structures | with the realm |

YUNG's Cave Biomes generates in neither Overworld nor Undervault. The Ocean Monument leaves Overworld for Deepholm, so
prismarine, and with it Apothic Enchanting's seashelves, comes only from Deepholm: Matěj accepts that, since he finds
seashelves unbalanced for the pack's early game (2026-10-19, RLM-265). Dungeons Enhanced's Pirate Ship and Fishing
Ship stay in Overworld. Paintings in a dungeon come from its theme's
own set, never random across themes (RLM-322).

### Puzzles and traps

Puzzles are welcome under these rules (Matěj, 2026-10-12, replacing the earlier "almost no puzzles"):

- **Visible progress is the dealbreaker.** A puzzle shows progress while the player works on it. Pressing random
  buttons and levers without knowing whether anything happened is the anti-pattern (the Ancient Remnant dungeon in
  L_Ender's Cataclysm). Plain levers and pressure plates are not interesting.
- **Liked:**
  - **light beams and crystals** (the favourite): rotate crystal blocks, made from the stone realm's crystal, that
    emit beams until they form a given shape or hit a given block;
  - **spells as keys:** Slam breaks a cracked wall, Frostbolt freezes water into a bridge, fire lights braziers.
    Every class always has a way through, never one spell school only;
  - **lore riddles:** inscriptions hint which of several sarcophagi to open; a wrong choice spawns mobs;
  - **a golem at the gate** that lets the player through when given the ore its glyph shows (ties into mining);
  - **sokoban-lite:** push 2–3 statues onto marks in a few moves, with a reset button.
- **Matěj's own ideas** (between puzzle and trap): fake rooms that look normal but hold nothing; a chest that is a
  mimic (it wakes on right-click); disappearing blocks; portals inside a dungeon that move the player ahead or back
  (at most about 3 rooms); the key to a door hidden in a chest, a vase or another container.
- **Also wanted, not a puzzle:** an NPC inside the dungeon asks for an item and gives a progress item or a hint in
  return.
- **Rejected:** a miniboss shield that only the environment breaks; statues that move only while nobody looks.
- **Rules:**
  - a pure puzzle takes about 5–10 minutes, never 30; mixed with combat or NPC interaction, a section may take up to
    about 30 minutes;
  - failure means a fight where possible, otherwise a small setback (a teleport a few rooms back);
  - clear visual hints where they are needed (the in-dungeon portals need none, though a hint for which is which is
    fine);
  - on the main path to the boss: 1 bigger puzzle, 2–3 smaller ones, or 1 bigger and 1 smaller; anything more is
    optional, with a bonus chest;
  - no parkour.

### Opening the next realm

- **A realm has no completion flag of its own.** The main path runs through its instanced dungeons and the chapter's
  quest chain.
- **The next realm's item comes from the realm the player leaves:** its signet is crafted around the shard that the
  realm's final boss drops, with the recipe shown in the quest log (RE-9). The item is never consumed, and the player
  keeps it: no quest takes, cuts or sends it. It opens the portal onto its own realm only, and there is no master
  signet; the realm itself unlocks for each player through the realm's unlock quest (Matěj, RLM-128). The portal
  itself, the item per realm and the access rules are the [realm portal spec](realm-portal.md)'s job (RLM-41).
- **Final bosses drop shards, never signets** (Matěj, 2026-10-23 and 2026-10-24, RLM-395). Each realm's final boss
  drops, at 100% and on every kill, the unique material the next signet's recipe needs, so the boss is always a
  source. Every signet takes its realm's shard in the middle, 4 of the previous realm's ore or gem on the sides and 4
  of the new realm's theme block in the corners: the Signet of the Undervault the Illusioner's Stone Signet Shard, 4
  diamonds and 4 stone.
- **The twins' signets** (Matěj, 2026-10-26, RLM-432) keep the shard in the middle and take two of each ingredient:
  the Signet of the Sunwastes 2 Rubies at the top and bottom, 2 Netherite Scraps left and right, 2 Sand in the top left
  and bottom right corners and 2 Red Sand in the other two; the Signet of the Everwinter 2 Sapphires, 2 Netherite
  Scraps, 2 Snow Blocks and 2 Ice in the same places. Undervault's final boss, **Astone, the Unbroken**, drops their
  two shards, the Sun Signet Shard and the Ice Signet Shard, with the Stone Heart for the Skyhearth Medallion
  ([The hub realm](#the-hub-realm)): all three at 100%, on every kill (Matěj, 2026-10-25 and 2026-10-27, RLM-432).
- **A quest shop sells a lost signet:** after a realm's final boss quest, the quest journal's shop (the Lodge Merchant
  tab, RLM-407) sells the signet of the realm that boss unlocks, whole, up to 3 times, for a price relative to the
  signet's level that never rises: 50 copper coins for the Signet of the Undervault. After that only the boss is left.

### Travel

The layout of every realm assumes cheap travel; nobody walks 1,000–10,000 blocks to get somewhere.

- Waystones are easy to get, sit at the hub and in settlements (TR-1, TR-7), and generate near main sites.
- Early flight: a flying mount from chapter 2 (our own mounts, tiers 1 to 3 in M4, RLM-115), or a long-range teleport
  spell. Elytra are no drop: an NPC in Skyhearth sells them, with End Stone, the Dragon Head and the Dragon Egg (Matěj,
  2026-11-03, RLM-568, [ADR 0068](../decisions/0068-elytra-are-bought-in-skyhearth.md), which supersedes RLM-138's boss
  source); faster in the air than any mount, while a mount wins on overall speed, utility and combat (RLM-115). The v1
  layout moved both chapters under these rules ([open question 15](#open-questions)).
- Dungeon portals and hubs are marked on the map once found (TR-11), and every quest target has a locator or a
  vendor fallback (PR-17).

## The realms

<a id="the-overworld"></a>

### Overworld

Chapter 1, The Ominous Tale (levels 1–10), the realm of M2. Identity: home.

- **The first story realm** (Matěj, 2026-10-16), kept close to vanilla plus the pack's world mods. The Nether and End
  are removed ([ADR 0025](../decisions/0025-remove-the-nether-and-end.md)); from v0.1.0 on no Nether portal
  lights ([ADR 0089](../decisions/0089-nether-portals-stay-dark-and-the-cap-after-chapter-2-is-20.md)).
- **Its own dungeons, final boss and loot** come in M2's first step, v0.1.0 (Matěj, 2026-10-19, RLM-264): a main
  questline of 2–3 zombie, skeleton or spider dungeons, then pillagers, illagers and evokers to the chapter's end, with
  raid quests on the way (RLM-320). The final boss is an elite Illusioner at level 8 in an Illusioner tower, a world
  structure, with the tower's other mobs at about level 6 and no Blindness (RLM-321). His death is what opens
  Undervault (Matěj, 2026-10-16), and he drops the Stone Signet Shard the player crafts the signet from. The boss
  exists since RLM-827, Illusioner, the Ominous Chief (`realmforge:illusioner`, [architecture
  14.3](../architecture.md#illusioner-the-ominous-chief)); his tower is RLM-833's. RLM-224's
  "Prepare" quest stands before the quest that enters Undervault. The other world dungeons come from mods
  ([Structures from other mods](#structures-from-other-mods)).
- **What v0.2.0 adds** (Matěj, 2026-12-27, RLM-688): the arena of Maren's Trial (RLM-745), the Lodge's great hall over
  the breach with Maren's memory (RLM-408, RLM-726), Maren's Image (RLM-738), and the Bastille with its quest
  (RLM-398).
- **The Lodge's hall and the first gate without the hall** (v0.1.0, RLM-688). The Lodge is a voice in the quest book,
  and so is the hall. After the illager quests one quest, "The Hall Over the Breach", tells it as something that has
  happened, and the player only checks it off: the great hall, the breach under it, the five cracked gates,
  the empty vault, the stolen signet, and the chisel marks on all five gates, the stone gate hit the hardest, as
  chapter 1's Part 4 has them.
  Nothing sends the player to look for a hall that is not there. The first gate a player sees is their own: the quests
  after it teach the Gatewright Bricks and the sealstone, and the player raises a realm portal, which stays dark,
  because the Ominous Chief still has the signet. Once he is dead and the signet is forged, it lights. When the hall
  exists, the same quest sends the player to it, and nothing else in the questline changes
  ([realm portal spec](realm-portal.md#the-first-gate-without-the-hall),
  [chapter 1](../lore/chapters/01-the-ominous-tale.md#in-v010)).
- **The hub.** Every realm's way back leads to Overworld. [Realm portals](realm-portal.md) link like the
  Nether's (Matěj, RLM-128), so players build as many as they like, anywhere, and waystones they place make
  Overworld the node between realms (TR-7). With cheap waystones the hub costs no walking. As a place, the hub
  waits (Matěj, RLM-139): in v0.1.0 the Wayfarers' Lodge is a voice in the quest book, and a Lodge house in a village,
  with NPCs and services that grow each chapter (WF-8), may come with the M4 village overhaul
  ([lore outline](../lore/outline.md#decisions)). Skyhearth, from about level 15, is the second hub: the place of
  quests, not of portals ([The hub realm](#the-hub-realm)).

### The stone realm

Name: **Undervault**. Chapter 2, The Weight of Stone (levels 6–18), the realm of M2. Identity: earth and stone. Mining is its main
profession: it is the mine of the whole game, in the spirit of Stoneblock (Matěj, RLM-188). As the first sealed realm
it offers most of what the Nether offered ([ADR 0025](../decisions/0025-remove-the-nether-and-end.md)).

- **Shape: one giant cave** (Matěj, 2026-10-15): a bedrock floor and ceiling around a single walkable floor level,
  give or take a few blocks, with narrower caves in the walls. The floor lies at about y 52 and the ceiling at about
  y 100 (Matěj, 2026-10-20: "ceiling stays as-is, floor ~20 blocks more up"), and the full-height walls stand closer
  than in the first version, so the open areas are smaller (Matěj, 2026-10-19; RLM-893). The rock under the floor has
  caves, as Overworld's has, and some of them open onto the floor as cave entrances (Matěj, 2026-10-20: "we add
  underground caves to Undervault, so it's not all just solid blocks", "caves can be exposed on the floor, with like
  cave entrance"; RLM-894; the first version had neither caves nor chasms). The entrances are few
  and a few blocks wide, so the floor stays open space that is easy to cross, unlike the Nether. Round pillars 8 to 20
  blocks across stand alone on the open floor and reach the ceiling (Matěj, 2026-10-19: "a big pillar wall, that is like
  open space from each sides"); some are solid rock and some hollow, a closed ring to mine into, about 3 to 1 (Matěj,
  2026-12-31: "both A and B, with A being more present, like 3:1"). Low outcrops of the floor's own stone, 2 blocks high
  at the edge and up to 4 in the middle, lie on the floor here and there (Matěj, 2026-10-19; RLM-899), and so do pebbles, one to three small stones to a block
  in the colour of the stone under them (Matěj, 2026-10-19; RLM-900). No second floor level
  and no floating islands. Sub-regions of rising level from the realm's origin
  outwards (about 6–10, 10–14 and 14–18), with a crystal grotto as one sub-zone (RE-11). Portals arrive near the
  origin: they link at 1:8, as the Nether does (Matěj, 2026-10-28; 1:16 before), so every Overworld portal within
  10,000 blocks of Overworld's origin arrives within 1,250 blocks of it
  ([realm portal spec](realm-portal.md#the-coordinate-scale)).
- **No weather and no environmental rule** (wind, sandstorm): it is an enclosed cave (Matěj, 2026-10-15).
- **Stone:** many custom stone types (no vanilla stone; variants in the spirit of diorite, granite and andesite)
  mixed on floor, walls and ceiling, with Y-range rules (this ore or gem only at Y 10–30, that stone only near the
  ceiling). **Undervault's own blocks are harder than vanilla's** (Matěj, 2026-10-26, RLM-450; it replaces his
  slower stone of 2026-10-15 and any tool-tier rule): every pickaxe mines them at its normal speed, and nothing breaks
  them instantly, but for the pebbles and the groves' plants, which a bare hand breaks at once.
  - **Vaultstone**, the common stone, and Vaultstone Bricks: hardness 6, twice deepslate's 3. A diamond pickaxe
    takes about 1.15 s a block, 0.4 s with Efficiency IV.
  - **The other stones** between 3 and 6: Coreslate 5, Mottlestone 4.5, Siltstone 4.
  - **Where they lie:** Vaultstone in the walls and the floor, with patches of Mottlestone; Coreslate, the darkest, in
    the ceiling; Siltstone, the brightest, below the floor (Matěj, 2026-12-31, RLM-901: with their drawn textures the
    pale Siltstone ceiling made the realm too bright, so the two swapped places).
  - **The mix under the floor** (Matěj, 2026-10-19, RLM-895): the rock is not all Siltstone. Vaultstone lies in it in
    blobs, about half as common as the Siltstone; Gravel and Tuff lie in smaller amounts from the bedrock up to the
    floor, where they show as patches.
  - **Every custom stone has Bricks** (Matěj, 2026-11-04, RLM-619), named after it as Vaultstone Bricks are, with the
    whole Stone Bricks family of vanilla: stairs, slab, wall, chiseled, cracked and mossy, by vanilla's recipes and as
    hard as the stone. It goes for every later stone too.
  - **The ores set in Vaultstone** (RLM-896): Vaultstone Iron, Gold and Emerald Ore, 3 (deepslate's), and the gem ores,
    Vaultstone Ruby, Sapphire and Topaz Ore, 3 as well (RLM-898). The gem ores alone need a diamond pickaxe or better
    (Matěj, 2026-12-31, RLM-892).
  - **Pebbles** (RLM-900): Vaultstone Pebbles and Mottlestone Pebbles, on about one in twenty of the floor's blocks of
    their stone and on no other. One walks through them, builds over them, and gets them by hand. Their drawn item icons
    (RLM-912) are still to come.
  - **Vaultwood** (RLM-905), the wood of the Vaulttrees: log, wood, both stripped, planks, slab, stairs, fence and fence
    gate, door, trapdoor, button and pressure plate (RLM-906), sign, hanging sign and shelf (RLM-907), crafted as oak's and twice as hard as their oak counterparts (Matěj, 2026-10-26, RLM-450). It behaves as the
    Nether's wood (Matěj, 2026-12-31, RLM-892): it never burns, lava does not light it, a furnace takes none of it as
    fuel, and it makes no boat.
  - **The Vaulttree** (RLM-909): an oak a log taller, a straight trunk of 5 to 7 logs without branches, with Vaultwood
    Leaves, twice as hard as oak's, which drop a Vaulttree Sapling or sticks now and then, but no apple. The sapling
    grows in any light, by itself or with bone meal, and only on the groves' two soils (Matěj, 2026-12-31, RLM-892); a
    trunk on a Vaultgrass Block turns it into Vaultdirt, as an oak does with grass. Leaves and sapling burn as little
    as the wood. Their textures (RLM-915) and the groves themselves (RLM-268) are still to come.
  - **The groves' ground and plants** (RLM-908): the Vaultgrass Block and Vaultdirt, twice as hard as vanilla's grass
    block and dirt (Matěj, 2026-10-26, RLM-450) and to each other what those two are, but apart from them: the grass
    spreads to Vaultdirt alone, in any light, no hoe tills either, and no Overworld plant grows on them. Stone Grass,
    Tall Stone Grass and the Stone Bush, a stony dead bush that gives sticks, grow on those two alone, and bone meal
    brings up only the two grasses. Their textures (RLM-915) and the groves themselves (RLM-268) are still to come.
  - **Vanilla's and other mods' blocks** that generate in Undervault keep their own hardness: glowstone, ancient
    debris, gravel and tuff.
- **Light and life:** glowstone near the ceiling, as in the Nether; grassy pockets where things grow; special oases
  with water.
- **Materials:**
  - **the ore table** (Matěj, 2026-10-25, RLM-449):

    | Ore | Where | Frequency |
    | --- | --- | --- |
    | Iron, Gold, Emerald | anywhere, below the walkable floor too | high to medium |
    | Ruby, Sapphire, Topaz | anywhere, below the walkable floor too | medium to low (RLM-898) |
    | Ancient Debris | only below the walkable floor | medium |
    | Coal, Diamond | none: they stay Overworld's | |

    Iron, gold and emerald lie in Vaultstone alone, as its own ores (Matěj, 2026-12-31: ores "only for Vaultstone
    now"; RLM-897): in the walls, the floor, the blobs of Vaultstone under the floor and the lowest part of the
    ceiling, and none in Siltstone, Mottlestone or Coreslate. The same goes for the gems.

    The numbers, per chunk (`content/worldgen/`): iron 56 veins of up to 9, gold and emerald 36 each, at every height.
    Only the part of a vein that meets Vaultstone becomes ore, so they give about as many blocks as the 16, 10 and 10
    veins of vanilla's ores did that replaced every stone: about 64, 40 and 40. Ruby, Sapphire and Topaz: 11 veins of 1
    to 3 each, from 6 blocks above the bottom to 6 below the top, which give about 4 blocks of each, and about one gem
    of any kind per chunk that touches the cave (an agent's reading of "medium to low", until Matěj's playtest). Ancient
    debris: three small and two large veins (RLM-895: a third small one, because more of them now meet a cave, keeps the
    amount), about twice the Nether's rate: beds don't explode here, so nobody farms it with them;
  - **Vaultstone copies the netherite template** (Matěj, 2026-10-25, RLM-447): 7 diamonds, 1 Vaultstone and 1
    Netherite Upgrade Smithing Template make 2 templates, in vanilla's shape, with Vaultstone in netherrack's place;
  - at least 3 new ores or gems for gear, weapons and curios, one of them the crystal the light-beam puzzles use
    (no refining or reforging materials: Apotheosis's salvaging supplies those,
    [apotheosis.md](apotheosis.md#the-materials-loop), RLM-199);
  - **gem ores** (Matěj, 2026-10-15): Ruby and Sapphire, in veins of at most 3, and Topaz with them (RLM-898). Each
    drops its gem, with Fortune and the experience of vanilla's diamond ore, and smelts into it. Quests count them through
    the block and item tags `realmforge:ruby_ores`, `sapphire_ores` and `topaz_ores`; `realmforge:gem_ores` holds all
    three. Eight gems around one base item
    (3×3) craft an upgrade for netherite armour: defense, offense or utility, at most one per piece and no set
    bonuses, so players combine them freely. **Topaz** is for curios. All three also go into other recipes of
    Undervault's tier or higher, so the armour upgrade is never a gem's only use;
  - **ancient debris** (Matěj, 2026-10-15): netherite is Undervault's tier, so the debris generates here, in the
    Siltstone and Vaultstone under the floor, never exposed and never in walls or ceilings (RLM-895);
  - **gated ores** that drop only for a pickaxe of a later world tier
    ([Tool tiers and gated ores](#tool-tiers-and-gated-ores)), so players come back to mine; probably materials for
    curios and the like, not gear;
  - quartz set in stone (quartz early, because other mods expect it);
  - glowstone near the ceiling;
  - no nether wart: the Ancient Specialist sells it (RLM-241,
    [ADR 0034](../decisions/0034-ancient-merchants-and-the-wither-amend-the-nether-and-end-removal.md));
  - ore bands in the walls and pillars of the walkable floor, and a treasure ore with its own loot table (PF-5).
- **Mobs:** stone-looking mobs and animated statues, each variant with one clear role (BM-11); a rock mob that climbs
  and a timid critter that flees into the rock; animals too, such as a "Stoneshroom" stone cow; shulkers with grey as
  their default colour (the source of shulker shells). The Hewn Sentinel and the rarer Hewn Chanter spawn all over the
  cave, and none of vanilla's monsters do, which did not feel right there (Matěj, 2026-12-31, RLM-618); more mobs of
  the realm's own join them, the Rubble Slime first (RLM-350): a slime's cube of living rock that jumps, splits and
  crumbles; then the **Hewn Hound** (RLM-935), the pack runner: a stone hound in groups of two, a little faster
  than a walking player but slower than a sprint, with little health and no armor, which crouches and pounces at the
  spot its target stands on from 4 to 8 blocks away, so a step aside dodges it; and the **Boulder Lurker** (RLM-936),
  the ambusher: living rock of Mottlestone, always alone, which lies curled up like a boulder until a player comes within
  5 blocks, so the ground is worth a look. It is the slowest mob there. Its roll is its main attack, which it repeats for
  the whole fight (Matěj, 2027-01-02, RLM-1054): at a target up to 12 blocks away, right in front of it too, it curls up
  for a second and rolls in a straight line through the spot the target stood on; a step aside dodges the roll, and it lies
  stunned after it, longer when it hit a wall. About every 5 seconds the next roll begins, and it slams only in between. Of the mobs that spawn, about 30 % are Sentinels, 22 % Hounds, 18 %
  Chanters, 18 % Rubble Slimes and 12 % Lurkers (RLM-937): the Sentinel stays the mob a player meets most. At most 47
  monsters stand around a player, a third fewer than vanilla's 70, because the realm is always dark and therefore always
  full, and they spawn in packs of at most two, whatever their kinds: Hounds as two, the others alone or beside one other
  monster (Matěj, 2027-01-02, RLM-1055: "I'd rather have the mobs spawn more often but in smaller groups"; the first
  answer was a cap of 50, 2027-01-01, RLM-930).
- **Natural structures:** the **Hewn's Mine** (v0.2.0, RLM-429), hostile: Hewn Miners dig the Gatewrights' ore and Hewn
  Overseers guard it; **Cairnfolk houses** (M4, RLM-448), friendly, cut into the cave walls, sometimes 2–3 together as
  a hamlet, each with a generated **Keykeeper** who trades the realm's ores for a dungeon's key, like a villager with a
  profession. The two look nothing alike (Matěj, 2026-10-25, RLM-432: Cairnfolk houses replace the mines with friendly
  NPCs). Also mineshafts like vanilla's but larger and more structured (Matěj, RLM-188); bone structures like the
  Nether's fossils, which suit a giant cave; Stonehenge-like rings and big boulders as landmarks. The Cairnfolk houses
  are the realm's friendly settlements next to danger (WF-9).
- **Dungeons:**

  | Dungeon | Kind | Ending | Bosses |
  | --- | --- | --- | --- |
  | Catacombs, an open catacomb like the interior part of Mine Cells | instanced, procedural | a treasury | none, or minibosses |
  | Stone arena with an altar, a procedural run whose end room is the altar arena | instanced, procedural | the boss, summoned at the altar | 1 |
  | Dwarf-like fortress in the rock, the Cairnfolk's old hold (RLM-317) | open-world structure | none (no completion) | 0–2 minibosses: one is **Rubia**, an optional boss of living ruby and stone, who drops the Living Ruby (M3 or later, RLM-253; the fortress itself is v0.2.0) |

  The netherite upgrade smithing template is a fairly common item in every Undervault dungeon's loot (Matěj,
  2026-10-15).
- **The chain:** a Cairnfolk Keykeeper trades 16 Emeralds and 8 Ancient Debris for the catacombs key (Matěj,
  2026-10-27; a quest in the quest book until M4's houses, RLM-448); the catacombs' treasury holds the arena key at
  100%; inside the arena instance an NPC gives the item that summons the boss at the altar; the boss, **Astone, the
  Unbroken** (she/her), drops, at 100% and on every kill, the Sun Signet Shard and the Ice Signet Shard for the twins'
  signets and the Stone Heart for the Skyhearth Medallion (RE-9, [Opening the next realm](#opening-the-next-realm)),
  and finishes the chapter's main chain. The Keykeepers sell the keys again for repeat runs (LE-2). The catacombs are
  a dungeon type of their own (W6), separate from Prisoner's Kingdom, a real Overworld dungeon (Matěj, 2026-10-25 and
  2026-10-27, RLM-456).
- **What v0.1.0 takes from this:** W2a's dimension is this realm's worldgen (the one-floor cave, the stone types and
  their hardness, the ancient debris, the sub-regions); W3's 1–2 custom mobs (D11) are two animated statues (a melee
  and a caster archetype); W6's type A (ends in the boss's lair) is the stone arena and type B (ends in a treasury)
  the catacombs, both with netherite templates in their loot; W5's boss fights in the arena. The Hewn's Mine
  (RLM-429), Halcyar's Chamber (RLM-451), the fortress (RLM-317) and the catacombs' vault, traps and riddles (RLM-752)
  come in v0.2.0, the Cairnfolk houses in M4 (RLM-448), and the gems and the full material set grow as later tasks
  need them.

### The desert realm

Name: **Sunwastes**. Chapter 3 (levels 16–24), M4, the twin of Everwinter (chapter 4); both are needed for further
progress. Identity: sun and sand.

- **Landscape:** dunes, sand mountains, big oases (sunken basins with water and fauna found nowhere else, RE-12),
  abandoned towns that are empty or hold friendly NPCs; a savanna biome too, badlands maybe later (Matěj,
  2026-10-19, RLM-264).
- **Dungeons:** a pyramid, a sphinx, an abandoned desert town or village.
- **Materials:** structures full of suspicious sand and red sand whose reworked brushing loot holds a little trash,
  desert-themed gems and enchanted books (no longer for refining: reforging takes Apotheosis's own materials,
  [apotheosis.md](apotheosis.md#the-materials-loop), RLM-199). Ancient debris and netherite scrap moved to Undervault (Matěj,
  2026-10-15, [ADR 0032](../decisions/0032-v1-realm-layout-amends-the-nether-and-end-removal.md)); what Sunwastes
  gets instead is open ([open question 16](#open-questions)). It adds no tool tier
  ([Tool tiers and gated ores](#tool-tiers-and-gated-ores)).

### The tundra realm

Name: **Everwinter**. Chapter 4 (levels 20–30), M4, the twin of Sunwastes (chapter 3). Identity: frost (no temperature
mechanic: the vision rules it out).

- **Landscape:** big frozen lakes with something beneath them (under-ice content), ice spikes, frozen shipwrecks;
  Hytale's frozen zone adds glacier lakes, hot-spring plains, stilt villages and coastal ice camps (RE-13). Snow and
  ice plus a tundra with spruce forests, where The Lost Castle stands (Matěj, 2026-10-19, RLM-264).
- **Dungeons:** a nordic fortress, a big igloo or a group of igloos, an ice castle.
- **Visual hints:** ice spikes and a campfire mark a cave worth entering (WF-5).
- **Tools:** it unlocks Apotheosis's Ascent world tier and its pickaxe
  ([Tool tiers and gated ores](#tool-tiers-and-gated-ores)).

### The hub realm

Name: **Skyhearth**, and its king is **Taveth** (Matěj, 2026-10-22, RLM-357; it was Olympus, then Asgard with Odin
from 2026-10-17, RLM-245). Open from about
level 15, no chapter. Identity: the heavens. Matěj's rules (2026-10-15, RLM-188, and 2026-10-17, RLM-245):

- **The centre of the whole game** (2026-10-17): the hub matters for progress, story and items, so players reach it
  much earlier than the old level 30, with many stories, quests, trades, dialogues and relationships.
- **The way in: the Skyhearth Medallion,** crafted, not a quest reward. Undervault's final boss, Astone, the
  Unbroken, drops the **Stone Heart** directly, so in practice Skyhearth opens when she falls, at about level 15. Recipe
  (shaped; Ruby, Sapphire, Topaz and netherite are all Undervault materials, so it is craftable once the boss dies):

  | | | |
  | --- | --- | --- |
  | Ruby | Sapphire | Topaz |
  | Diamond | **Stone Heart** | Emerald |
  | Iron Ingot | Gold Ingot | Netherite Ingot |

  RLM-245 decided this recipe for a "Sigil of Asgard"; on 2026-10-20 Matěj made the item the Asgard Medallion
  (the Skyhearth Medallion since 2026-10-22) instead of a sigil, with its own portal of Holy Stone bricks (RLM-302), so
  the recipe carries over as a proposal ([open question 17](#open-questions)).

- **Chapter 2's way in differs** (RLM-465; RLM-302's design is not rewritten here). Chapter 2's approved text says:
  "You craft the Skyhearth Medallion from the Stone Heart and the three Undervault gems, build the platform, stand in
  its middle, and rise" ([chapter 2](../lore/chapters/02-the-weight-of-stone.md#later-m3-or-later-rise-to-skyhearth)).
  Against this section and RLM-302 that is two differences: the player builds a platform and rises from it, where
  RLM-302 has a portal of Holy Stone bricks; and the text names only the Stone Heart and the three gems, where the
  recipe above also takes a diamond, an emerald, an iron, a gold and a netherite ingot (the text may simply leave
  them out). Both wait for RLM-302.

- **A small, finite, passive realm in the heavens,** built like one giant dungeon: a celestial city and palace full
  of NPCs, inspired by Hytale's Forgotten Temple and WoW's Dalaran (also a flying city). Technically a dimension, but
  more like a dungeon.
- **Nothing can be broken or built there,** it is bounded, and there is no flight. The only ways out are the portal
  the player came through, or a jump into the void (death).
- **What it offers:** quests into Sunwastes and Everwinter (Matěj, 2026-10-17) and every later realm, Deepholm,
  Quagmire, Ashfire and Unmade Isles (sometimes into lower realms or dungeons), a share of those realms' quests
  ([leveling.md](leveling.md#content-budget-per-realm)); trading, profession levelling, dialogues, and campaign hints
  the guide leaves out (the guide only says something like "… the citizens of Skyhearth could know more about this
  realm."). Players keep coming back until level 60.
- **Unique NPCs live only in Skyhearth.** They matter to the story and give unique quests. One of them sells keys to
  late-game dungeons (early dungeon keys stay craftable, RLM-181): **Torva Flintmark**, a Cairnfolk ("it can be
  Torva", Matěj; RLM-188, part 3). She is no longer chapter 2's forewoman: in Undervault the generated Cairnfolk
  Keykeepers sell the catacomb keys (Matěj, 2026-10-25, RLM-432, RLM-448; [The stone realm](#the-stone-realm)).
- **Everywhere else** (RLM-147): NPCs generated in structures, with random names and simple quests ("do a task, get
  a reward"). A few important campaign NPCs keep one title-like name in every structure, as bosses do (for example
  "The Wanderer"), like Twilight Forest's Questing Ram, who sets a task the campaign needs.
- **No custom NPCs in v0.1.0.** The first is Maren's Image, in v0.2.0 (RLM-738).

### The water realm

Name: **Deepholm** (Matěj, 2026-10-22, RLM-357; Atlantis from 2026-10-19). Chapter 5 (levels 26–40), later. Identity:
water. It replaced Prestoria, the prehistoric realm of dinosaurs, on 2026-10-19 (Matěj, RLM-265): Prestoria was the
one realm whose theme he was unsure of, a water realm is truly unique, and this band is short, so players need not
stay long if they don't want to. The level band and the world tier stay. Themes he weighed for the slot: prehistoric,
giants, sculk and water; not wanted: a forest realm. This reverses RLM-188's "underwater realm dropped, an underwater
instanced dungeon instead" ([Candidate realms](#candidate-realms)). "The rest will be refined later."

- **Shape** (Matěj): mostly under water. Water up to about y 128, and above it an empty surface: no islands, just
  water. No bedrock ceiling ("it wouldn't look good").
- **The seabed:** sand hills, coral reefs, kelp and coral blocks, and shipwrecks; an underwater city fits the name.
- **Structures:** Dungeons Enhanced's Sunken Shrine and Elders Temple, the Flying Dutchman as a ghost ship floating
  through the water 20–40 blocks above the seabed ("like in Pirates of the Caribbean"; our data pack overrides its
  start height), and the vanilla Ocean Monument through YUNG's Better Ocean Monuments, all moved out of Overworld
  ([Structures from other mods](#structures-from-other-mods)). Other mods' underwater dungeons may be used, and a
  surface dungeon can be adapted and moved under water.
- **Prismarine comes only from here,** and with it Apothic Enchanting's seashelves; Matěj accepts that, since he
  finds seashelves unbalanced for the pack's early game.
- **The entry quest "Enter the Deepholm"** is read-only: it explains the realm and rewards the **Breath of Deepholm**,
  a charm-slot curio that gives infinite breath (like the Aether's), with an enchanted book of **Depth Strider IV** and
  one of **Aqua Affinity** (Matěj, 2026-10-19).
- **Seeing under water:** Night Vision (Matěj, 2026-10-19). Vanilla's underwater fog is short; whether the realm's
  biome and dimension environment attributes also widen it (Lithostitched's `set_biome_attributes` and
  `set_dimension_attributes`) is for the task that builds the realm.
- **Swimming faster than Depth Strider III:** since 1.21 Depth Strider adds `minecraft:water_movement_efficiency`,
  about a third per level, and the attribute caps at 1.0, which level III already reaches. Apothic Enchanting raises
  the enchantment's max level but not its effect, so levels IV–X swim no faster by default. Matěj expects higher
  levels to be better. Proposal (Claude, from Apothic Enchanting's 26.1 source): our data pack overrides vanilla's
  `minecraft:depth_strider` enchantment file (enchantments are data since 1.21), so each level above III also adds
  swim speed, for example through NeoForge's swim speed attribute; the numbers are tuned in a playtest.
- **Poseidon's Bow,** the ranged answer, made for Deepholm (Matěj, 2026-10-19): "Arrows shot by this bow ignore
  water collision." It is not anti-gravity: its arrows fly the normal arc, as if shot out of water.
  - **Recipe:** an Everwinter boss drop, 2 Everwinter ores and 3 Reinforced Sticks; the boss drop and the ore are
    still open.
  - **Reinforced Stick:** a common material, made at the smithing table from a Reinforced Smithing Template, a stick
    and a steel ingot.
  - **Reinforced Smithing Template:** loot from Undervault's dungeons, used with steel ingots to reinforce various
    items, the stick among them. Both are general materials of Undervault's gear, not only Deepholm's.
  - **Steel:** probably an ore from Undervault.
- **Still open** ([open questions 18–21](#open-questions)): the portal's arrival on the seabed, mounts, the realm's
  mobs, and whether vanilla shipwrecks generate here too.

### The swamp realm

Name: **Quagmire**. Chapter 6 (levels 36–44), later. Identity: slime (Matěj, RLM-188).

- **Landscape:** swamp, with biomes of slime blocks.
- **Mobs:** several kinds of slime.
- **Dungeons:** a slime dungeon among them.

### The fire realm

Name: **Ashfire**. Chapter 7 (levels 40–52), later. It comes deliberately late: it has dragons, and weak dragons make
no sense. **It does not replace the Nether and is not inspired by it** (Matěj, 2026-10-16): a fire realm much further
into the game than the vanilla Nether, with no Nether structures and no Nether look; it may share some of its mobs
([ADR 0032](../decisions/0032-v1-realm-layout-amends-the-nether-and-end-removal.md)).

- **Landscape:** plains-like terrain of dark black and red blocks, burnt trees, lava lakes and volcanoes (Matěj,
  RLM-188), with dragons; passable, not blocked. A volcano the player climbs down into, with a dragon arena at the
  bottom (RE-14).
- **Dragons fight on the ground:** the vision allows no flying bosses.
- **Materials:** quartz; blazes drop blaze rods.

### The Void realm

Name: **Unmade Isles** (renamed from the Brink on 2026-10-15, RLM-188), shown as "Unmade Isles — Void Realm" where a
player first meets it. Chapter 8 (levels 48–60), the last chapter of v1, on the main path: the story's finale is here
(Matěj, RLM-139). Identity: the Void. This section is RLM-95's design from Matěj's points of 2026-10-12, and its
gameplay proposals wait for his approval in RLM-164 ([open questions 9–12](#open-questions)). The mood images he
shared (a purple void world behind a portal arch, and two images of a void zone from WoW) are inspiration only: no
art or assets of other games.

- **Place in the chain: always last** ([Realms](#realms)). Its signet is crafted like every later main-path signet
  (RE-9), from the chapter before it: an ore of that chapter's realm and its guardian's guaranteed drop (Ashfire's).
  When that chapter has two realms, the recipe takes both guardians' drops, as the
  [realm portal spec](realm-portal.md#realm-signets) requires after every shared chapter, so finishing one branch
  never opens the Void realm.
  - **Built early:** Matěj may have it built before other realms. Then it follows the last chapter that exists at
    the time (for example Sunwastes and Everwinter after M4, with both drops), and each realm added before it
    moves its signet recipe and its level band down the chain.
  - **Worlds that already reached it:** the unlock is permanent (RLM-128), so a player who has it keeps it. A realm
    added before it opens through its own quest, and the player can go back for it.
- **Shape:** large floating islands over the Void, at different heights, joined by bridges of dark stone with chain
  railings and held by great chains that hang down into the Void. Big islands close together (RE-15): about 100–300
  blocks across, with gaps of about 10–30 blocks, and no mini islands or clouds.
  - **Walkable:** every island is reachable on foot from the one a player arrives on, because bridges join each
    island to at least one neighbour nearer the realm's origin. Ramps and stairs lead between heights; there is no
    parkour.
  - **How it could generate** (for the task that builds it, which checks the APIs in the 26.1.2 sources first): one
    island per cell of a jittered grid. An island's centre and size then follow from the seed and its cell alone,
    and either chunk can place the bridge between two neighbouring cells in any generation order (RE-22).
    Probably a density function of our own for the islands, plus a structure for the bridges and chains.
- **Sub-regions** of rising level outwards from the origin, as in the stone realm (RE-3), named by their distance
  from it. Portals arrive in the first:
  1. **the near islands:** violet groves (dark wood with purple and dark-purple leaves, purple grass), dusk meadows
     with herds, and the Chainkeepers' link-houses;
  2. **the middle islands:** crystal shelves of purple and indigo spires along the island rims, thickets of twisted
     dark-blue growths with glowing orbs, and fields of floating rune obelisks;
  3. **the far islands:** dead woods on grey-violet stone, malachite scars, and the island of the Void Cathedral,
     farthest from where portals arrive.
- **Light, sky and sound:**
  - the Void below glows violet and lights the islands from beneath, and crystals and the growths' orbs glow;
  - the sky is magenta and violet, with a pale moon; a day and night cycle keeps it from freezing (RE-17);
  - it is never dark and never horror (RE-18), so Night Vision stays a comfort;
  - music and ambience come with the realm (RE-8): low choirs, the creak of the chains.
- **Landmarks** (WF-1, WF-5): dark Roman-style Gatewright gates (arches) where bridges meet the islands; the great
  chains, anchored on the island rims; rune obelisks floating above the guard towers, the link-houses and the
  Cathedral, so a player sees from far away where something is.
- **Materials:**
  - **malachite,** green bands in dark-purple stone: the realm's ore. It grows where the Void touches forged stone
    (the [lore](../lore/outline.md#the-void-realm-unmade-isles)): on island rims and undersides, and in the
    malachite scars. Mining it means working along the edges, which the fall rule (below) keeps safe;
  - the realm's purple crystal, for building and for the Cathedral's light-beam puzzle;
  - dark wood from the violet groves;
  - **voidglass** (working name), the guard tower captain's guaranteed drop, which malachite gear needs.
- **Mobs:**
  - **the Unforged** (hostile) copy the hostile peoples of earlier realms, such as a Hewn or a Gilded, with a violet
    sheen and one detail out of place that is their tell: a mirrored swing, a blow that lands a beat late. Each
    variant has one clear role (BM-11), and earlier realms' models with new textures keep them cheap (BM-15).
    Their hits carry **unmaking**, a short, stacking loss of armour. Their kill XP rank is "tough normal", 1.25
    ([leveling.md](leveling.md#ranks));
  - **no flying hostile mob,** and none whose main attack is knockback: on islands, knockback is the worst attack
    there is, as AoA's void realms show
    ([research notes](../research/notes/aoa-dimensions-h-to-z.md));
  - **passive and ambient life** (WF-2, WF-14): grazing herds on the dusk meadows (food and leather), glowing
    drifters that float between the islands and light the gaps, and a timid, crystal-shelled critter that hides in
    the crystal shelves;
  - **the Chainkeepers** (friendly, WF-3): their link-houses stand where a great chain is anchored (WF-9), with
    traders and quest-givers.
- **The fall rule: the Void pulls you back.** A player who falls below the islands returns to the last solid ground
  they stood on, with no damage, nothing lost and no fall damage on landing.
  - A fall costs a few seconds, never the run. A player always respawns in Overworld (RLM-128), so a death here
    would cost the whole way back.
  - It is the rescue DU-4 recommends for dungeon instances, so one rule can serve both.
  - Mobs and items that fall are gone, as in vanilla.
  - It is the realm's environmental rule ([open question 3](#open-questions)), and it needs no counter item because
    it costs nothing (RE-19).
- **Flight** works here as anywhere (flying mounts from chapter 2, elytra bought in Skyhearth). The bridges
  keep the realm walkable for a player on foot, and the fall rule covers missteps and knockback.
- **Dungeons:**

  | Dungeon | Kind | Ending | Bosses |
  | --- | --- | --- | --- |
  | Guard tower: the Unforged that climbed out of the Void hold it; small groups on its floors, stairs up, no parkour | open-world structure, a medium site | the captain at the top (no completion) | 1 miniboss |
  | Broken gate: a ruined Gatewright gate the Unforged still pour through; optional | instanced, waves (DU-8) | the last wave; pays by the last wave reached (DU-9) | a captain in the last wave |
  | The Void Cathedral, the finale | instanced; its entrance is the door of the Cathedral, a landmark on the far islands | the First Wright's lair | miniboss → miniboss → the First Wright |

  Towers refill by the open-world respawn rule
  ([research open question 6](../research/reference-games.md#open-questions-for-matěj)), so voidglass never runs
  out. The broken gates give players who prefer fights to mining another source of malachite and voidglass.
- **The chain** (the realm's main path):
  1. the Chainkeepers trade supplies for malachite and point the way;
  2. each guard tower's captain drops voidglass at 100%;
  3. the Chainkeepers trade voidglass for the Cathedral's key, and sell the key again for repeat runs (LE-2);
  4. in the Cathedral, two minibosses drop the keys to the nave (DU-7). One bigger light-beam puzzle with the
     realm's crystal lies on the way ([Puzzles and traps](#puzzles-and-traps)), and a Sealbound Gatewright opens
     the nave, as the Stonebound does in the stone realm;
  5. the First Wright fights on the ground, in phases, with no flying phase (vision);
  6. **the last seal** (proposed, [open question 10](#open-questions)): at the Cathedral's heart the player shows
     every main-path signet, which is never consumed ("a signet is shown, not paid"), and forges the last seal. That
     step finishes the main story; the realms, their dungeons and later the contracts stay.
- **Malachite gear** (proposed, [open question 11](#open-questions)): the best craftable gear.
  - **The set:** helmet, chestplate, leggings and boots, plus one weapon per play style that exists when the realm
    is built: a sword, a bow once a ranged class exists, and a caster's weapon if casters use one by then. Malachite
    tools are perhaps the top world tier's, Pinnacle ([Tool tiers and gated ores](#tool-tiers-and-gated-ores);
    Matěj, 2026-10-15 and 2026-10-26, superseding "no malachite tools: netherite stays the best tool tier").
  - **Single pieces** are about as strong as the best boss drops of the chapter before, and the First Wright's drops
    are better. A player who swaps in a boss piece gives up the full set's bonus, so a full set is the strongest
    choice for most players and strongly endgame (Matěj).
  - **Set bonus:** with 2 pieces, the wearer is immune to unmaking (the Void cannot unmake malachite); with 4, a
    permanent damage reduction against every source. Numbers live in data and are tuned in playtests; set bonuses
    use the talent effect types ([architecture 5.2](../architecture.md#52-our-datapack-registries)).
  - **Cost:** malachite (mining), voidglass (fighting) and the Chainkeepers' forge (trading), so a full set takes
    a few sessions of varied play, never one long grind (vision). How crafted gear rolls (fixed stats or affixes)
    is M2's to decide, and malachite follows it.
- **Portals built here:** the realm entry's `arrival.y` covers the islands' heights, so a portal built on the way
  in stands on an island where one is near. Where none is, its frame stands on a small platform of the arrival
  floor ([realm portal spec](realm-portal.md#building-a-portal)), and the player bridges across or goes back.

### Candidate realms

Themes Matěj described for later realms, to pick from if v1 grows. What the v1 layout took or dropped (Matěj,
RLM-188):

- **Taken:** the sky islands' celestial palace and Olympus-like theme of gods became the hub realm, now
  [Skyhearth](#the-hub-realm); **underwater** (a coral reef, sunken ships, an Atlantis-like city), dropped by RLM-188
  for an underwater instanced dungeon, became the water realm (Matěj, 2026-10-19, RLM-265), now
  [Deepholm](#the-water-realm).
- **Dropped:**
  - **the dense forest** (a giant tree as a dungeon, varied tree biomes): too close to Overworld;
  - **a labyrinth realm** (AoA's realm made of rooms): perhaps a dungeon instead.
- **Still open:**
  - **prehistoric:** Advent of Ascension's dinosaur theme, which was Prestoria until the water realm took its slot
    (RLM-265); giants and sculk, the other themes Matěj weighed for that slot;
  - **sky islands** as a realm of their own: large, well-connected islands (no mini islands, no clouds), a whole
    island as one dungeon with paths woven vertically and horizontally; a void rescue keeps a fall from being a lost
    run (RE-15);
  - **from Advent of Ascension:** flower, clown and space realms. Only the themes transfer, never AoA's assets.

## Milestones

- **M2, first step (v0.1.0):** Overworld (chapter 1, levels 1–10) and Undervault (chapter 2, levels 6–18), playable
  from start to end: Overworld's dungeons, questline and final boss, Undervault with its two instanced dungeons and
  Astone, and other mods' world structures in both
  (RLM-264, [ADR 0044](../decisions/0044-third-party-mods-by-milestone.md)).
- **M2, second step (v0.2.0):** the arena of Maren's Trial, the Lodge's hall, Maren's Image and the Bastille in
  Overworld; the Hewn's Mine, Halcyar's Chamber, the fortress and the catacombs' vault, traps and riddles in Undervault
  (RLM-688, [ADR 0086](../decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)). v0.1.0 is no release:
  the [first published version](../roadmap.md#the-first-published-version) has both realms in full.
- **M4:** Sunwastes and Everwinter (dimensions 2 and 3, chapters 3 and 4), with their world structures, the gated ores
  (RLM-194), and the removal of the Nether and End.
- **Later:** Skyhearth, Deepholm, Quagmire, Ashfire, and the Void realm as the
  last one. The Void realm may be built earlier than other realms, and still stays last on the main path
  ([Realms](#realms)).

## Open questions

For Matěj; each has a proposal so the design can go on.

1. **Respawn in a realm** (research question 1, RE-16). **Decided 2026-10-13 (Matěj, RLM-128): never in a
   realm.** A player always respawns in Overworld, at their bed or at the world spawn; a "Return to last death"
   scroll (RLM-155) takes them back ([realm portal spec](realm-portal.md#respawn)).
2. **Finished realms** (research question 2, RE-4): a harder "enraged" band once later chapters raise the cap, or
   their own levels forever? **Decided 2026-10-16 (Matěj, RLM-240): neither.** Mob levels follow the player, floored
   at the realm's entry level, and dungeons rise to their highest player, so players keep returning to lower realms
   ([apotheosis.md](apotheosis.md#mob-levels-and-loot)).
3. **One environmental rule per realm** (research question 15, RE-6), such as wind gusts on high ground or a
   sandstorm in the desert, each with a cheap counter item that arrives with the realm. Proposal: yes, from M4.
   Undervault has none (Matěj, 2026-10-15).
4. **Completing an instance without a boss.** The rule says an instance completes when its final boss dies, but the
   catacombs (W6's type B) end in a treasury without one. **Decided 2026-10-15 (Matěj, RLM-36): a catacombs run
   completes when its treasury opens** (DU-6); that moment calls W4d's completion entry point (RLM-181).
   **Made exact on 2026-12-28 (Matěj, RLM-730):** the run is finished when a player opens a chest in the treasury, and
   the arena key lies in the treasury's reward chest every time. Both exist since RLM-744, the key itself comes with
   the catacombs.
5. **The realm for chapter 3.** **Decided 2026-10-15 (Matěj, RLM-188):** chapter 3 is the twin chapter, Sunwastes
   and Everwinter (levels 16–30); the forest and underwater realms are dropped (the underwater realm came back as
   Atlantis on 2026-10-19, RLM-265, now Deepholm). Since 2026-10-30 (RLM-466) the twins are two chapters, 3 and 4,
   under one cap.
6. **The fire realm's chapter.** **Decided 2026-10-15 (Matěj, RLM-188):** chapter 6 of the seven, chapter 7 of the
   story's eight since RLM-466 (levels 40–52), late, so its dragons can be strong (then after the elytra's boss source,
   which [ADR 0068](../decisions/0068-elytra-are-bought-in-skyhearth.md) replaced with a vendor).
7. **Elytra or flying mounts first?** Asked once, in the mount decision RLM-115, question 4
   ([Chococraft research](../research/chococraft.md#questions-the-decision-answers)), which ADR 0025's consequence
   "Elytra and flying mounts" also waited for. **Decided 2026-10-13 (Matěj, RLM-115): elytra are faster in the air,
   mounts win on everything else.** Elytra use up rockets and leave their wearer unable to fight; a mount uses
   nothing, gives buffs and lets its rider fight from it, which is a new requirement for the mounts. The vision,
   ADR 0025 and the M6 outline say the same
   ([Chococraft research, decision](../research/chococraft.md#decision-rlm-115)).
8. **Elytra between the M4 removal and chapter 4** (the chapter numbers of 2026-10-13, before RLM-188 and RLM-466). ADR
   0025 ships the removal of the End and the new sources together in M4, but the elytra's source was chapter 4, which no
   milestone names yet. **Decided 2026-10-13 (Matěj, RLM-138): elytra stay unobtainable until the end of chapter 3, and
   chapter 3's final boss gives them**, as its drop or in an item frame in its room (like the End ship). Chapter 3
   arrives in M4, so the source ships with the removal (the M4 outline in the
   [roadmap](../roadmap.md#m4-the-world-grows)), and the "every item is obtainable" check lists elytra as a known
   exception only until that boss exists. **Replaced 2026-11-03 (Matěj, RLM-568):** elytra are no drop; an NPC in
   Skyhearth sells them, with End Stone, the Dragon Head and the Dragon Egg
   ([ADR 0068](../decisions/0068-elytra-are-bought-in-skyhearth.md), superseding ADR 0037). The price and from when
   the NPC sells them are open ([open question 22](#open-questions)).
9. **The Void realm** (RLM-95). Approve [its section](#the-void-realm): islands on a grid joined by bridges and
   chains, three sub-regions, the Chainkeepers and the Unforged, the guard towers, the broken gates and the Void
   Cathedral, and how your "always last" rule works when a realm is added before it. Proposal: as written.
10. **The last seal from the main-path signets.** The finale's last step asks the player to show every main-path
    signet, which is never consumed. Proposal: yes. It ties the chain together and costs nothing, since a player keeps
    every signet and can replace a lost one. Alternative: defeating the First Wright alone ends the story.
11. **Malachite gear.** Proposal: four armour pieces and one weapon per play style, plus the top tier of tools
    (Matěj, 2026-10-15); single pieces as strong as the previous chapter's best boss drops and below the First
    Wright's; with 2 pieces immunity to unmaking, with 4 a permanent damage reduction against every source.
    Alternative: every malachite piece better than every boss drop.
12. **The fall rule.** Proposal: the Void pulls a falling player back to their last solid ground at no cost.
    Alternatives: the same with a cost in health that never kills, or vanilla's void damage (death and a respawn in
    Overworld).
13. **The recipes of the pickaxes above netherite** ([Tool tiers and gated ores](#tool-tiers-and-gated-ores)): some
    like vanilla's diamond tools, some unique, some at the smithing table, to discuss with Matěj (RLM-188). Proposal: a
    world tier's tools take the main ore or gem of the realm that unlocks it in the vanilla tool shapes, and a
    smithing-table upgrade from the previous tier for the pickaxe. The tiers themselves are decided (Matěj,
    2026-10-26): Apotheosis's world tiers, Haven (wood to diamond), Frontier (netherite), Ascent, Summit and Pinnacle.
14. **The reduced efficiency** of an earlier realm's tool. **Dropped 2026-10-26 (Matěj, RLM-194, RLM-450): no tool
    speed rule at all**; Undervault's own blocks are harder than vanilla's instead.
15. **Knock-on of the v1 layout** (to check with Matěj, not changed here): mount tiers unlock by chapter quests
    (RLM-115), so tier 2's flight now comes from Undervault's chapter while mounts are planned for M4; spell unlocks
    per chapter (research PR-8; no talents as of v1.0.0, RLM-586) follow the new chapters. The elytra part is
    settled: no boss gives them, a Skyhearth NPC sells them (Matěj, 2026-11-03, RLM-568,
    [ADR 0068](../decisions/0068-elytra-are-bought-in-skyhearth.md)). So is tier 2: the first flying tier, planned with
    chapter 2, waits for the mount system, and nothing is built for it before then (Matěj, 2026-11-04, RLM-624).
16. **Sunwastes' material** now that ancient debris and netherite scrap moved to Undervault (Matěj,
    2026-10-15). Proposal: a desert gem or metal of its own for its gear (it adds no tool tier, RLM-194), and the
    brushing loot keeps its gems and books.
17. **How a player reaches Skyhearth.** **Decided 2026-10-17 (Matěj, RLM-245): a crafted item** from the Stone
    Heart, the guaranteed drop of Undervault's final boss, so Skyhearth opens at about level 15
    ([The hub realm](#the-hub-realm)). On 2026-10-20 the item became the Asgard Medallion, now the Skyhearth Medallion
    (RLM-357), with the hub's own portal of Holy Stone bricks (RLM-302); chapter 2's text has a platform the player
    rises from instead, which RLM-302 settles.
    Proposal: the medallion takes RLM-245's recipe unchanged. Open on RLM-302: how Holy Stone, "findable in
    Everwinter" (chapter 4, levels 20–30), fits a portal a player builds at about level 15.
18. **Arriving in Deepholm.** The realm portal links to the seabed, so a player arrives under water. Proposal: an air
    dome around the arrival, as AoA 1.21 does for L'Borean
    ([research notes](../research/notes/aoa-dimensions-h-to-z.md)); alternative: a platform.
19. **Mounts in Deepholm.** Ground mounts don't swim, and flying mounts can only cross the empty surface. No proposal
    yet: it belongs to the mount design (RLM-115).
20. **Deepholm's mobs.** Proposal: drowned and guardians at first, our own sea mobs later.
21. **Vanilla shipwrecks in Deepholm.** The seabed has shipwrecks (Matěj); whether they are vanilla's, generating
    here too (and still in Overworld), is open. Proposal: yes, in both.
22. **The Skyhearth vendor of elytra** (Matěj, 2026-11-03, RLM-568,
    [ADR 0068](../decisions/0068-elytra-are-bought-in-skyhearth.md)): an NPC there sells the elytra, End Stone, the
    Dragon Head and the Dragon Egg. **Who and for what, answered** (Matěj, 2026-11-04, RLM-624; Edric's trades,
    RLM-244): Edric, the Explorer sells them; the elytra cost the Ice Queen's Frost Crown (repeatable), the Dragon
    Head the Molten Heart (repeatable), the Dragon Egg Netherius's skull (once per world), End Stone coins. Open: from
    when the elytra are on sale. Skyhearth opens at about level 15, so elytra could come long before the twins.
    Proposal: the elytra are on sale once a player has finished chapter 4 (both twins), so flight from elytra keeps the
    place the boss source gave it, after the first flying mounts; End Stone and the two dragon items are on sale from
    the start.
23. **Spell limits by the eight chapters.** **Answered** (Matěj, 2026-11-04, RLM-624): "4 × N spells by the end of
    chapter N" is only a rough guide for active spells, so validation warns instead of failing (RLM-627). The real
    guide is the tree's shape: 2–3 spells a row, a row every 6 levels, about 5–6 spells (active and passive) a chapter;
    the Arms tree has 11 spells and the Frost tree 10 across chapters 1 and 2. (Since RLM-631 a row opens for every 5
    points spent in the tree instead of every 6 levels, Matěj's decision of the same day.) The question as it stood: validation's
    D4 rule allows 4 × N active spells by the end of chapter N
    (`_check_class_spells`, RLM-333). With the twins as chapters 3 and 4, both ending at level 30, the limit at level 30
    stays 12 (chapter 3's), but every later chapter allows 4 more than under the seven: 20 by level 40 instead of 16,
    up to 32 by level 60 instead of 28. Only chapters 1 and 2 exist, so nothing validates differently yet. Proposal:
    the rule counts the twins as one chapter, so the limits by level stay those of the seven (12 by 30, 16 by 40, 20
    by 44, 24 by 52, 28 by 60); the batch that adds chapter 3 changes the check.
