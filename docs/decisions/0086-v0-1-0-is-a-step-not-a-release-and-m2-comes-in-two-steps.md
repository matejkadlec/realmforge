# 0086. v0.1.0 is a step, not a release, and M2 comes in two steps

Date: 2026-12-30

Status: Accepted (amends [0008](0008-distribution-github-and-curseforge.md): nothing is published before the first
published version; and [0058](0058-player-systems-before-world-content.md): v0.1.0 at the end of M2, M2's content)

## Context

[0008](0008-distribution-github-and-curseforge.md) publishes releases on GitHub now and on CurseForge later, and
[0058](0058-player-systems-before-world-content.md) made v0.1.0 the first release, at the end of M2, the world of
chapters 1 and 2. M2 has grown since: its epic holds far more than two chapters need to be played from start to end.

Matěj changed this plan in three steps (RLM-7, RLM-688, RLM-746):

- **2026-12-27 and 2026-12-28:** chapters 1 and 2 become playable from start to end first, and a named list of parts
  follows. v0.1.0 was then to be a first version to play, on GitHub only: a pack with little to do in it is not worth
  publishing on CurseForge.
- **2026-12-29, the newest decision:** v0.1.0 is not released at all, neither on CurseForge nor on GitHub. He would
  rather put in more work than publish something that is not done.

## Decision

- **v0.1.0 is an internal step, not a release.** It is the state in which chapters 1 and 2 can be played from start to
  end. It is uploaded nowhere: no GitHub Release, no CurseForge file.
- **M2 comes in two steps.**
  - **The first step, v0.1.0:** everything of M2 that the list below does not name. Chapter 2 has 12 main quests in it.
  - **The second step, v0.2.0** (the Jira label `v0.2.0`): the arena of Maren's Trial (part of RLM-397; RLM-745), the
    Lodge's great hall with Maren's memory (RLM-408, RLM-726) and Maren's Image (RLM-738); the Bastille (RLM-398) and
    Undervault's dwarf-like fortress (part of RLM-317); Halcyar's Chamber (RLM-451) and the Hewn's Mine with its two
    mobs (RLM-429, RLM-428); the catacombs' vault, traps and riddles (RLM-752) and the re-skinned imported rooms
    (RLM-753); paintings (RLM-322), mimics (RLM-366), creature types (RLM-353) and the autowalk key (RLM-355).
    The label holds the current list; tickets that join it later need no new ADR.
- **The first published version is defined by its content.** It holds:
  - the full Overworld and the full Undervault, somewhat playable;
  - three classes, the Warrior, the Mage and the Hunter, each with one specialization tree. The Hunter is new
    here; it was a candidate for a later class.

  Every other class and specialization must wait for a later version. Maren's Image and other systems of chapter 1 that
  are not core can wait.
- **Two things stay open for Matěj:** the number of the first published version, and which parts of the second step must
  be in it. The label `v0.2.0` says only that a part comes after the first step, never that the first published version
  may lack it.
- **How a version is published stays as 0008 has it:** tags `v*`, the version format, GitHub Releases first and
  CurseForge later, no Modrinth. It starts with the first published version. The release workflow (RLM-44) is needed
  only then.
- **0058's reading aid for older documents ends:** the world and lore documents name the two steps themselves since
  RLM-514.

## Consequences

- Players see nothing before three classes and two full realms work, so the first thing published is worth playing. In
  return the project gets no feedback from outside until then: Matěj's playtests are the only ones.
- The first published version needs M1, both steps of M2 as far as Matěj picks them, and the part of M3 that makes the
  Hunter (the [roadmap](../roadmap.md#m3-classes-and-combat-depth) names it).
- The version numbers v0.1.0 and v0.2.0 are both M2's; M3 to M7 keep theirs until they are planned.
- Saved player data may still change shape until the first published version, since only our own test worlds hold any
  ([architecture 7](../architecture.md#7-player-state)).
- The quest book tells what the first step has no place for: the Lodge's hall and the first gate are told in chapter 1's
  quest texts until the hall exists ([realm design](../design/realms.md#overworld)).
