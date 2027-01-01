# Apotheosis in Realmforge

> How Apotheosis's progression fits our realms and mob levels (RLM-204), and how its reforging works without the
> Nether and End (RLM-199). Written on 2026-10-17 from Matěj's decisions on both tickets (2026-10-15 to 2026-10-17).
> Matěj adopted Apotheosis, Apothic Attributes and Apothic Enchanting on 2026-10-15 (RLM-201); that ticket holds
> the research this document builds on, read in the 26.1 sources (Apotheosis 9.1.0 `f2e7686`). RLM-205 brings the
> mods into the pack with [ADR 0038](../decisions/0038-apotheosis-carries-gear-rarity-affixes-gems-and-enchanting.md),
> which amends [ADR 0004](../decisions/0004-build-rpg-systems-in-house.md), in three parts (RLM-271 the mods with
> Apothic Attributes' crit and dodge off, RLM-272 the data from our YAML, RLM-273 the loot categories); RLM-232
> carries the affix set, RLM-198 the rest of the Apotheosis data, RLM-240 the mob levels and RLM-241 the merchants
> that sell Nether and End materials. Numbers are Apotheosis 9.1.0's defaults unless a line says otherwise.

## At a glance

- **The world tier belongs to the player** and applies in every dimension, as in Apotheosis. It rises on the first
  visit to the realm that unlocks the next tier, and a player always plays at their highest tier.
- **Apotheosis's defaults stay**: rarity weights, gem purities, chest and mob loot, tier augments, elites and
  invaders. Only `max_eterna` is off. They get tuned after playtests.
- **Mob levels follow the player** (RLM-240), so lower realms stay worth a visit, and loot needs no gating by mob
  level.
- **Reforging is Apotheosis's own loop**: salvaging affix items gives each rarity's material and gems give gem
  dust. No realm has reforging materials of its own.
- **Apotheosis's recipes stay at their defaults.** The Nether and End materials they need come from two villager
  merchants (RLM-241) and the summonable Wither.

## World tiers

### Who has a tier

Apotheosis has five tiers, fixed in Java: Haven, Frontier, Ascent, Summit and Pinnacle. Each player has one, and
loot, mob buffs and stations read the tier of the player who loots, of the nearest player, or of the player at the
station (RLM-201, section 5).

**Decided (Matěj, 2026-10-16 late evening):** the tier is the player's in every dimension, and the realms unlock
it. That replaces two earlier models of the same day, "the tier follows the realm" and "instances one tier above
their realm". Matěj does not want "finish a realm and never come back": players return to lower realms for ores,
mob and boss drops and recipe materials, as in FTB Architect's Exodus, and Apotheosis assumes a Pinnacle player
meets Pinnacle mobs.

| Realm | Tier |
| --- | --- |
| Overworld | Haven |
| Undervault | unlocks Frontier |
| Sunwastes | no change |
| Everwinter | unlocks Ascent |
| Deepholm | no change |
| Skyhearth | no change (no hostile mobs) |
| Quagmire | unlocks Summit |
| Ashfire | no change |
| Unmade Isles | unlocks Pinnacle |

### Rules

In the game since RLM-1011 ([architecture 13](../architecture.md#13-items-gear-and-loot)): a realm names the tier it
unlocks as `world_tier` in `content/realms/`, so far Undervault (Frontier); each later realm brings its own.

- **The tier rises on the first visit** to the realm that unlocks it. Our mod sets it (`WorldTier.setTier`), so
  Apotheosis's own unlock advancements (five slots of rarer gear, plus the Wither and the Ender Dragon) play no
  part; without the End, Pinnacle could not be reached through them anyway.
- **Twins:** Everwinter, the harder twin, unlocks Ascent and Sunwastes changes nothing, whichever twin a player
  visits first (Matěj's corrected order of 2026-10-16).
- **Always the highest tier:** "Enable Manual World Tier Changes" is off, so the Ctrl+T screen never lowers it.
- **First join:** our mod sets Haven on a player's first join. Until a player first activates a tier, affix items
  show as "Unidentified" and hide their stats; `setTier` awards the stat that ends that.
- **Stations use the same tier:** reforging, augmenting, gem cutting and our enchant reroll (RLM-207) roll at the
  player's tier wherever the station stands (RLM-232).

### What the tier changes

Everything below is Apotheosis data and stays at its defaults until a playtest says otherwise (Matěj, 2026-10-15:
"Apotheosis's numbers are tuned, ours are not yet").

**Rarity weights** of affix items (`rarities/*.json`; mythic shows as Legendary):

| Tier | Common | Uncommon | Rare | Epic | Legendary |
| --- | --- | --- | --- | --- | --- |
| Haven | 60 % | 36 % | 4 % | 0 | 0 |
| Frontier | 29 % | 60 % | 10 % | 1 % | 0 |
| Ascent | 10 % | 30 % | 50 % | 10 % | 0 |
| Summit | 0 | 12 % | 29 % | 54 % | 5 % |
| Pinnacle | 0 | 0 | 10 % | 65 % | 25 % |

These answer RLM-204's question on Haven's 4 % Rare: it stays. RLM-198's rarity bands per realm (Common–Uncommon
in Overworld and Undervault up to Epic–Legendary in Ashfire and Unmade Isles) now describe what a player at that
realm's tier mostly finds, not a cap; our own dungeon chests can still name a rarity set
(`apotheosis:reforge_item` with `rarities`, [gear.md](gear.md#where-an-items-rarity-comes-from)), whose pick the tier
then weights (RLM-198).

**Gem purities** (`purity_weights`): Summit gives 58 % normal, 2 % flawless and 1 % perfect gems; Pinnacle 33 %
normal, 47 % flawless and 10 % perfect.

**Pinnacle-only content:** 8 affixes, of which RLM-232 turns off Steadfast, Omniscient, Deathbound and Galvanizing
and opens Giant Slaying and Acidic to lower rarities; Unbound and Super-Massive stay Pinnacle-only. The elite Craig
and the strongest tier augments are Pinnacle's too.

**What a kill gives** (the corrected numbers of 2026-10-16):

- 12 % of natural hostile spawns (not from spawners) wear an affix item, which always drops: at Pinnacle about 3 % of
  kills give a Legendary.
- Gems drop from 4 % of kills by a player (0.5 % otherwise); at Pinnacle about 0.4 % of kills give a perfect gem.

**Chests:** Apotheosis's injection into vanilla chests stays, 35 % affix items and 25 % gems in `minecraft:chests/*`
(30 % and 20 % in other `chests/*`), at the looting player's tier. Matěj (2026-10-16): with so many gems and
purities, one specific perfect gem takes a lot of grinding anyway, and gearing up anywhere, villages included, is
fine.

**Tier augments** stay as Apotheosis ships them, for players and for mobs:

- players: more XP and luck (luck also feeds our own loot tables, which need `quality` / `bonus_rolls` entries to
  use it);
- mobs near a player, at spawn and never removed: armor, toughness, armor pierce and protection pierce, and 10–15 %
  damage reduction in Summit and Pinnacle;
- **only `max_eterna` is off** (RLM-232): Apothic Enchanting's shelves gate enchanting power instead.

## The affix set

Matěj reviewed all 99 affixes of Apotheosis 9.1.0 on 2026-10-16 (RLM-232) and changed his calls on 2026-10-29,
2026-10-30 and 2026-10-31; the data comes from `content/apotheosis_affixes/`, `apotheosis_rarities/`,
`apotheosis_tier_augments/` and `apotheosis_rarity_overrides/` ([architecture 19.4](../architecture.md#194-optional-integrations)).

- **33 affixes off:** the review's 29, Executing (too strong as shipped, too weak nerfed, and it skips a boss's last
  phase), Runed (Spell Resistance is a mob-only stat, RLM-233), and Bloodletting and Devilish (RLM-600, 2026-11-03:
  the Apotheosis bleed leaves the pack, and Rend and Deep Wounds are the only bleeds, each an effect of its own). 66
  stay. Shields keep two basic effects, Reinforcing and Venomous, enough for Legendary's two slots, and the Tyrannical
  gem has no bow bonus any more ([gem catalogue](../research/apotheosis-gems.md)).
- **Opened to Rare:** Giant Slaying (5–10 %, and no longer Pinnacle-only) and Acidic (2–4 s, Epic 3–6 s, no longer
  Pinnacle-only), Thunderstruck (2–4), Blighted (Wither I–II for 8–10 s; Epic becomes I–III), Spectral (10–30 %),
  Catalyzing (5–15 s), Psychic (40–60 %) and Retreating.
- **Timekeeping is smaller** (RLM-769): Rare 0.5–1, Epic 1–2, Legendary 2–4 % Cooldown Reduction instead of 1–5 / 5–7.5
  / 5–10 %, so that the stat lasts until level 60 ([design](cast-and-cooldown-reduction.md)).
- **Rare's chanced ability slot:** Apotheosis rolls abilities on Epic and Legendary only; Rare gets a 25 % chance of one
  (Matěj, 2026-10-29), so the 4 % of Rare drops in Haven and 10 % in Frontier can carry an ability early. Magical
  stays Epic and Legendary.
- **A category skips the slots it has nothing left for** (Matěj, 2026-10-31): helmets keep no ability (Runed was their
  only one) and one basic effect (Blinding is off, Deflective is left) at Rare, Epic and Legendary; boots no ability
  at Rare (Unhurried rolls from Epic); shears one basic effect at Epic and Legendary (Gardening and Leaf-Forming are
  off, Radial is left). Without that, Apotheosis would log an error and roll one affix fewer. The robe head and feet
  skip theirs too ([gear](gear.md#caster-robes-and-wands), RLM-557).
- **Caster robes join every kept armor affix that gives no armor** (RLM-557, [gear](gear.md#caster-robes-and-wands)),
  next to seven affixes of our own; the armor and toughness ones stay off them.
- **Damage reduction becomes our stats** (Matěj, 2026-10-16, RLM-233): Blast-Forged, Blockading, Deflective and
  Feathery give our Explosion, Physical, Projectile and Fall Resistance, at Apotheosis's values, on the same items and
  in the same slots. The character sheet shows them, and they work against every source by damage type tag, other
  mods' mobs included ([architecture 9.1](../architecture.md#91-damage-pipeline)).
- **Executing and Giant Slaying** are no longer exclusive: Executing is off.
- **RLM-232's rules for kept affixes** (RLM-559): Unbound (creative flight, Pinnacle only) is off in boss arenas
  (Matěj, 2026-10-29: a warning by title and chat, Slow Falling, flight back on leaving and when the boss dies or
  resets; [architecture 14.3](../architecture.md#143-bosses)), and in Skyhearth too once it exists (Matěj,
  2026-11-04, RLM-624: not only in boss arenas). Super-Massive and
  Radial break no block a player could not break by hand: an instance's protection already refused their extra
  blocks, and a guard adds the spawn protection and world border check vanilla made only for the first block
  ([architecture 19.4](../architecture.md#194-optional-integrations)). The realm tool tiers (RLM-194, M4) apply to
  every block they break once those exist.

## Mob levels and loot

Mob levels follow the player (RLM-240): an open-world mob spawns within 3 levels of the nearest player, never below
its realm's entry level, and a dungeon rises to its highest player. A level 5 zombie never meets a level 60 player,
so:

- **Loot rarity follows only the player's tier**, never the mob's level.
- **No drop gating by mob level** and no loot reduction for low-level dungeons: both were proposed on 2026-10-16
  and dropped.

## Mob difficulty layers

A hostile mob meets up to five layers. Matěj (2026-10-15): keep Apotheosis's mob buffs at first and tune them
later, because many systems make the player stronger and only the levels make mobs stronger.

| Layer | What it adds | Owner |
| --- | --- | --- |
| Our level curves (W1) | health, damage, armor by level | `content/curves/`, RLM-240 |
| Tier augments | armor, toughness, armor and protection pierce, damage reduction | Apotheosis data, kept |
| Affix gear | 12 % of natural spawns wear one affix item | Apotheosis data, kept |
| Elites | 4 elite kinds converted from natural spawns | Apotheosis data, kept; RLM-240 levels them |
| Invaders | bosses in affix gear, 0–3 % of natural spawns by tier, only in listed dimension types | Apotheosis data; our realms to be listed |

- **Stats point at ours** (RLM-272): an augment, affix or gem that grants an `apothic_attributes:` stat is remapped
  to ours (crit chance and damage, armor pierce and shred, lifesteal, overheal, dodge, cooldown reduction) or switched
  off (protection pierce and shred). Healing received (RLM-233), the ranged stats (RLM-235), the elemental damage
  stats and Experience Gained stay Apothic Attributes': **XP bonuses stay on vanilla XP**, which pays for reforging,
  not our character XP (Matěj, 2026-10-29). **Every mob has our armor pierce, armor shred and lifesteal** (Matěj,
  2026-10-29, open question 2), so the monsters' armor pierce augments and the affix weapons mobs wear work through
  our damage pipeline.
- **Apotheosis's default elites, invaders and gems** cover Overworld, the Nether and the End. Without the Nether and
  End ([ADR 0025](../decisions/0025-remove-the-nether-and-end.md)) only Overworld's apply; each realm adds its own
  through constraints and the invader spawn rules data map as it ships (open question 3).

## Reforging

### The materials loop

**Decided (Matěj, 2026-10-16):** Apotheosis already solves the materials, so no realm has reforging materials of
its own.

- Salvaging an affix item at the Salvaging Table gives its rarity's material: Mysterious Scrap Metal (Common),
  Timeworn Fabric (Uncommon), Luminous Crystal Shard (Rare), Arcane Sands (Epic), Godforged Pearl (Legendary).
- Gems give gem dust at the Gem Cutting Table.
- Affix items drop in every realm at the player's tier, so the tier is the only link between reforging and the
  realms.
- **Dropped with it:** the realm design's refining materials (Undervault's ores or gems for refining, Sunwastes'
  desert gems for refining) and Overworld's reforging ore (RLM-200).

### Costs

Apotheosis's defaults until a playtest says otherwise. Reforging costs vanilla XP levels, which stay a currency
until M5 (D3).

| Rarity | XP levels | Materials | Sigils of Rebirth | Table |
| --- | --- | --- | --- | --- |
| Common | 2 | 1 | 0 | Simple Reforging Table or Reforging Table |
| Uncommon | 5 | 2 | 1 | Simple Reforging Table or Reforging Table |
| Rare | 15 | 2 | 2 | Simple Reforging Table or Reforging Table |
| Epic | 30 | 2 | 4 | Reforging Table |
| Legendary | 50 | 3 | 5 | Reforging Table |

The Augmenting Table upgrades one affix for 2 sigils and 225 levels, and rerolls one for 1 sigil and 175 levels
(`config/apotheosis/apotheosis.cfg`).

### Recipes without the Nether and End

**Decided (Matěj, 2026-10-17): Apotheosis's recipes stay at their defaults**, with no recipe overrides, so they
match JEI and the wikis. The approved swap of nether bricks for Undervault's stone bricks (2026-10-16) is dropped
with it. The materials ADR 0025 left without a source come from these sources, which
[ADR 0034](../decisions/0034-ancient-merchants-and-the-wither-amend-the-nether-and-end-removal.md) records:

| Material | Needed by | Source |
| --- | --- | --- |
| Nether bricks | Reforging Table | the Ancient Builder (RLM-241) |
| Polished blackstone (from blackstone) | Augmenting Table | the Ancient Builder |
| Basalt | Gem Case | the Ancient Builder |
| Nether star | Augmenting Table | the Wither, summoned with skulls from the Ancient Specialist and soul sand from the Ancient Builder; it spawns at level 20 or higher (RLM-240, RLM-241) |
| Blaze rods | Sigil of Withdrawal; blaze powder for the eye of ender | the Ancient Specialist |
| Ender pearls | Sigil of Withdrawal; the eye of ender for the Gem Case's ender chest | the Ancient Specialist; Overworld's endermen |

The other stations (Simple Reforging Table, Salvaging Table, Gem Cutting Table), the other sigils, gem-fused slate
and the upgrade templates need only Overworld materials, Apotheosis's materials and gem dust. Netherite, which the
Reforging Table also takes, is Undervault's tier. The merchants replace the Blaze Rod repeatable quest once planned
for this. Apothic Spawners and Gateways to Eternity, whose recipes need quartz and nether stars, are not in the
pack (RLM-201).

## Dropped

Kept here so a later session does not bring them back unasked:

- the tier following the realm, instances one tier above their realm, and Pinnacle only in Unmade Isles' instances
  (2026-10-16, superseded the same evening);
- drop gating by mob level, limiting chest injection to our own structures, and the loot reduction for low-level
  dungeons;
- turning off the player-side tier augments (2026-10-15; only `max_eterna` goes);
- per-realm reforging materials, the reforging ore and Lucky Gem Ore (RLM-200: area mining would break the gem
  economy);
- recipe overrides for the Apotheosis stations, the Undervault bricks swap included.

Kept from the dropped models: Unmade Isles gets about five long instances with a minimum room count (RLM-164), and
the quest shop sells a Random Perfect Gem, priced so a player affords it in about 30–60 minutes of Ashfire's
earnings and 5–10 minutes of Unmade Isles' (coins: RLM-222).

## Open questions

For Matěj; each has a proposal so the integration can go on.

1. **Apotheosis's progression advancements.** With our mod setting the tier, the tab's goals (the Wither, the
   Ender Dragon, five slots of rarer gear) no longer unlock anything, and the Ender Dragon's cannot be reached.
   Proposal: hide the tab by overriding the advancements with a false condition (RLM-272).
2. **Our stats on mobs, and mob crits.** Decided (Matěj, 2026-10-29, RLM-272): every mob has our armor pierce, armor
   shred and lifesteal. Mob crits, with our crit only (never Apothic Attributes'), wait for their own ticket after a
   playtest of the layers above.
3. **Elites and invaders per realm.** Proposal: each realm's dimension type joins the invader spawn rules when the
   realm ships, with Apotheosis's default invaders first and realm-themed ones as the realm's content grows;
   Undervault joins with RLM-272.
4. **Armor from both the curve and the augments.** Our level curve and the tier augments both add armor, and
   RLM-204 asked that no stat be counted twice. Proposal: keep both as Matěj asked, and retune the armor curve if
   the playtest shows mobs too tanky; the augments' armor stays within vanilla's formula since RLM-223.
5. **The Wither flies**, and the [vision](../vision.md) wants no flying bosses
   ([ADR 0034](../decisions/0034-ancient-merchants-and-the-wither-amend-the-nether-and-end-removal.md)). Proposal:
   an exception for the vanilla Wither, which a player summons by choice for nether stars; the vision's rule keeps
   covering the bosses of our realms and dungeons. Alternatives: a Wither kept on the ground, or another nether
   star source.
