# 0089. Nether portals stay dark from v0.1.0 on, and the level cap after chapter 2 is 20 until chapter 3 exists

Date: 2026-12-28

Status: Accepted (amends [0025](0025-remove-the-nether-and-end.md))

## Context

The review of the whole modpack (RLM-762) found two loose ends in v0.1.0. Matěj decided both on 2026-12-28 (RLM-764,
questions 3 and 4) and asked for them in RLM-773.

- [0025](0025-remove-the-nether-and-end.md) removes the Nether in M4 and leaves it untouched until then. The story and
  every text say that the Nether was destroyed 700 years ago, yet a player of v0.1.0 could light a portal and walk in,
  past the merchants' prices and Undervault's netherite.
- Chapter 2 raised the level cap to 30, chapter 3's last level. Without chapter 3 there is nothing to do on levels 21
  to 30 but grind.

## Decision

- **No Nether portal lights, in any dimension,** whatever makes the fire. A portal that already stands in an old world
  lets nothing through, in either direction. The player reads "The Nether is gone. Nothing answers."
- **The Nether itself stays until M4 removes it** (0025). Strongholds are already off
  ([0044](0044-third-party-mods-by-milestone.md)), so neither dimension can be reached without a command.
- **Finishing chapter 2 raises the level cap from 18 to 20** until chapter 3 exists. The batch that adds chapter 3 sets
  it back to 30, the number of the realm layout.
- **A character above the cap keeps its level and gains no XP.** Until now every update cut the XP to the cap, which
  stays the rule for everyone at or below it, for a revoked chapter and for the commands that set XP.

## Consequences

- What only the Nether gave has other sources or none:
  [merchants.md](../design/merchants.md#where-the-nethers-items-come-from) lists both.
- A character left in the Nether of an old world gets out by dying or with `/tp`, not through a portal.
- Vanilla's Nether advancements stay visible and cannot be earned until M4 hides them (0025).
- Standing portals need a mixin ([architecture 19.3](../architecture.md#193-mixins-and-access-transformers)), which goes
  when M4 removes the dimension.
