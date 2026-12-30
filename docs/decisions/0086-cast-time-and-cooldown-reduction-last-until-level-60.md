# 0086. Cast Time and Cooldown Reduction last until level 60

Date: 2026-12-30

Status: Accepted

## Context

A Mage reached both caps at level 18: Intellect alone gave 46 % of the 75 % Cast Time Reduction, and wand, robes, gems and
upgrades more than the 75 % Cooldown Reduction. Frostbolt then took less time than the 0.5 s global cooldown, as fast
as the instant Ice Lance, and 42 levels of new gear had nothing to add to either stat. The numbers came one source at a
time (RLM-170, RLM-172, RLM-197, RLM-511, RLM-536) and were never added up over the levels.

Matěj decided on 2026-12-28 (RLM-765, questions 1 and 2; RLM-769): a cast cap of 50 %, less Cast Time Reduction per point
of Intellect, so that the cap comes near level 60 with the best gear, and smaller Cooldown Reduction on gear and gems, so
that the best gear of level 18 gives about a third of its 75 % cap. The ticket's numbers were a proposal to be changed where
they miss these goals.

## Decision

1. **Cast Time Reduction stops at 50 %.** Cooldown Reduction's cap stays 75 %.
2. **The two stats are sized over all levels, not per source.** The sum of every source at once, in the best gear of a
   level, decides what a single one may give. The numbers, level by level, are in
   [cast-and-cooldown-reduction.md](../design/cast-and-cooldown-reduction.md); Intellect gives 0.4 % a point there, not the
   proposed 0.5 %, and the Netherite robes, the Topaz Upgrade and Timekeeping less than proposed.
3. **A test holds the goals:** `tools/tests/test_cast_and_cooldown_reduction.py` adds the sources up from `content/`. It
   fails when the cast cap comes before the last realm's gear, when level 18 leaves its third, or when the design's table
   is out of date.
4. **A new source of either stat** (an affix, an enchantment, a curio, a later realm's set) joins that test and keeps its
   goals. Nothing else about the items, gems and points changes.

## Consequences

- A Mage's casts and cooldowns are much slower than before at every level, about twice as slow at level 18: 1.2 to 1.3 s
  for a Frostbolt instead of 0.5 to 0.6 s. Astone takes about 39 s of casting instead of 18 s; she stays unchanged, and
  RLM-503 judges both together.
- Blizzard has 12 waves at the cap instead of 14.
- Gear above netherite is assumed at +30 % a tier. The first real set replaces the assumption and may move the numbers.
- Planned sources were sized for the old scale (RLM-562's Hastened and Timeless, RLM-686's Swift Recovery, RLM-556's
  bracelet) and need smaller numbers.
