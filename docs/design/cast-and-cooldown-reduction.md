# Cast Time and Cooldown Reduction until level 60

> How large the two stats grow, from which sources, and why (RLM-769). Written on 2026-12-30 from Matěj's decisions of
> 2026-12-28 (RLM-765, questions 1 and 2); the numbers that carry them out are Claude's, as the ticket asks
> ([ADR 0086](../decisions/0086-cast-time-and-cooldown-reduction-last-until-level-60.md)). Their playtest is deferred
> to Astone's balance (RLM-503).

## The three goals

Matěj, 2026-12-28:

1. **Cast Time Reduction stops at 50 %.** Frostbolt (1.5 s) never takes less than 0.75 s, so Ice Lance stays the
   instant spell.
2. **The cast cap comes near level 60,** with the best gear, not at level 18.
3. **The best gear of level 18 gives about a third of Cooldown Reduction's cap,** about 25 %. The cap stays 75 %.

Before, a level 18 Mage with every point in Intellect and cast time gear had 74.5 % Cast Time Reduction, at its old cap
of 75 %, and 82 % Cooldown Reduction, over its cap: forty-two levels of both stats were worth nothing.

## The sources

| Source | Stat | Before | First proposal | Now |
| --- | --- | --- | --- | --- |
| The cap | Cast Time Reduction | 75 % | 50 % | **50 %** |
| Intellect, a point | Cast Time Reduction | 2 % | 0.5 % | **0.4 %** |
| Intellect, at 25 | Cooldown Reduction | 25 % | 10 % | **10 %** |
| Dexterity, a point (casters) | Cooldown Reduction | 1.5 % | 0.5 % | **0.5 %** |
| Dexterity, at 25 (casters) | Cooldown Reduction | 20 % | 10 % | **10 %** |
| Wands: wood, stone and copper, iron and gold, diamond, netherite | both | 3 / 5 / 8 / 10 / 15 % | 1–5 % | **1 / 2 / 3 / 4 / 5 %** |
| Arcane Silk, a piece | Cooldown Reduction | 3 % | 1 % | **1 %** |
| Netherite robes, a piece | Cooldown Reduction | 5 % | 2 % | **1.5 %** |
| Topaz Upgrade, a caster piece | Cooldown Reduction | 5 % | 2 % | **1.5 %** |
| Brawler's gem on a wand, Cracked to Perfect | Cast Time Reduction | 5–20 % | 2–8 % | **2 / 3 / 4 / 5 / 6 / 8 %** |
| Lightning gem on a wand, Cracked to Perfect | Cooldown Reduction | 5–20 % | 2–8 % | **2 / 3 / 4 / 5 / 6 / 8 %** |
| Timekeeping, Rare / Epic / Legendary | Cooldown Reduction | 1–5 / 5–7.5 / 5–10 % | not listed | **0.5–1 / 1–2 / 2–4 %** |

**Where it differs from the first proposal** (the ticket's table), which missed two goals:

- **Intellect 0.4 % instead of 0.5 %:** at 0.5 % the cap came at level 45, with Summit's gear.
- **Netherite robes and the Topaz Upgrade 1.5 % instead of 2 %, and Timekeeping scaled too:** at 2 %, and with
  Timekeeping at two fifths of its old values, level 18's best gear gave 31.5 %.

**What stays:** Royalty's all-stats raises both stats by 5 to 15 % of their total, so it scales by itself. No other stat
of these items, gems and points changes. Timekeeping also rolls on helmets, chestplates and shields, so a Warrior's
Cooldown Reduction from it falls the same way.

## Level by level

Both tables are computed from `content/` by `tools/tests/test_cast_and_cooldown_reduction.py`, which fails when a source
changes and a table does not. A bold value has reached its cap; the number in brackets is the sum without the cap.

**A Human Mage with every stat point in Intellect:**

| Level | Intellect / Dexterity | Cast Time Reduction | Frostbolt | Cooldown Reduction |
| --- | --- | --- | --- | --- |
| 10 | 15 / 2 | 13.0 % | 1.30 s | 14.0 % |
| 18 | 23 / 2 | 19.1 % | 1.20 s | 25.2 % |
| 30 | 35 / 2 | 32.8 % | 1.00 s | 43.3 % |
| 45 | 50 / 2 | 44.5 % | 0.85 s | 54.5 % |
| 60 | 65 / 2 | **50 %** (60.9) | 0.75 s | 65.7 % |

**The same Mage with half of the points in Dexterity:**

| Level | Intellect / Dexterity | Cast Time Reduction | Frostbolt | Cooldown Reduction |
| --- | --- | --- | --- | --- |
| 10 | 11 / 6 | 11.4 % | 1.35 s | 16.0 % |
| 18 | 15 / 10 | 15.8 % | 1.25 s | 29.4 % |
| 30 | 21 / 16 | 26.8 % | 1.10 s | 40.1 % |
| 45 | 28 / 24 | 34.8 % | 1.00 s | 66.6 % |
| 60 | 36 / 31 | 47.6 % | 0.80 s | **75 %** (93.9) |

- **The cast cap** needs the last realm's gear. The tables give it from level 52, where the main path reaches Unmade
  Isles ([leveling](leveling.md)), and with all of it at once the first table's Mage is at the cap there (at 48, if they
  enter as soon as the realm lets them). In play the set and its Perfect gems come one by one up to level 60. With one
  Brawler's instead of two, the cap comes at level 57. The split Mage ends just below it.
- **Cooldown Reduction** reaches its cap only with Dexterity, at level 47, in Summit's gear; all Intellect ends
  at 66 %.
- **At level 18** the split Mage has 29 %, a little over a third of the cap, for the eight points it put into
  Dexterity.

### The gear the tables assume

"Best gear" is every piece of the level's world tier ([gear](gear.md#loot-only-gear)) that raises one of the two stats,
at its highest roll. A real Mage gives some of it up for Spell Power.

| Level | World tier | Wand and robes | Topaz | Timekeeping (head, chest) | Wand sockets | Royalty |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | Haven | Diamond Wand, Arcane Silk | none | Rare | a Chipped Brawler's and a Chipped Lightning | none |
| 18 | Frontier | Netherite Wand, Netherite robes | on 4 pieces | Rare | a Flawed one of each | Flawed |
| 30 | Ascent | **assumed:** Netherite × 1.3 | on 4 pieces | Epic | two Normal Brawler's and a Normal Lightning | Normal |
| 45 | Summit | **assumed:** Netherite × 1.3² | on 4 pieces | Legendary | the same three, Flawless | Flawless |
| 60 | Pinnacle | **assumed:** Netherite × 1.3³ | on 4 pieces | Legendary | the same three, Perfect | Perfect |

**The gear above netherite is an assumption.** None of it exists yet. The tables raise the wand's and the robes' shares by
30 % a tier, the step of [gear.md](gear.md#the-rule), and assume that a later set takes an upgrade as large as the Topaz.
When a real set gets its numbers, the test's assumption gives way to its items.

**Not in the tables,** because nothing gives them yet. Each adds to the same sums, so its ticket picks numbers on this
scale and runs the test with them:

- the wand affixes Hastened and Timeless (RLM-562);
- the wand enchantment Swift Recovery (RLM-686);
- the bracelet's affixes (RLM-556).

## What it does to Astone

Astone stays as she is (Matěj, 2026-12-28); RLM-503 balances her. This is a calculation, not a playtest: a level 18 Mage in
the Netherite set and wand casts nothing but Frostbolt (rank 5, Improved Frostbolt 3) at her 1,500 health and 10 % Spell
Resistance, stands still, never freezes her and waits when the mana runs out.

| Mage | Frostbolts | Before: a cast / the fight | Now: a cast / the fight |
| --- | --- | --- | --- |
| Every point in Intellect | 30 | 0.6 s / 18 s | 1.3 s / 39 s |
| The same with a Flawed Brawler's and a Flawed Royalty | 30 | 0.5 s / 17 s | 1.2 s / 36 s |
| Half of the points in Dexterity | 34 | 0.85 s / 29 s | 1.35 s / 46 s |
| No stat points spent (`ASTONE_SETUP`) | 41 | 1.1 s / 89 s | 1.4 s / 90 s |

- **The Mage's fight takes about twice as long:** 18 to 21 s more casting for one with Intellect.
- **It lands on the old target.** RLM-503's model wanted 75 to 85 s of damage for 3,000 health, a fight of 2.5 to 3
  minutes with dodging. For the 1,500 health she has now, that is about 40 s of damage. Matěj set no newer time.
- **Without stat points mana sets the pace,** before and now, so `ASTONE_SETUP` shows next to nothing of this change. A
  playtest of it needs the 17 points spent.
- **Dodging** adds the same time to both columns, and Ice Lance, whose cast time was never shortened, gains weight
  next to Frostbolt.
