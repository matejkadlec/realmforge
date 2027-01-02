# 0094. The Journal replaces FTB Quests' window, and the mod may read FTB Quests' own classes for it

Date: 2027-01-02

Status: Accepted (amends [0014](0014-core-mod-architecture.md), decision 7, and
[0090](0090-quests-colour-and-capitalize-their-words-by-kind.md))

## Context

Matěj wants one window of our own for the story, the quests, the merchants and the guide, in the look of our other
windows. He picked its direction from mock-ups (RLM-991, RLM-1026), and on 2027-01-02 he decided to build it for v0.2.0
(RLM-1032), after he was told what it conflicts with:

- [0014](0014-core-mod-architecture.md), decision 7: "Quests and the mod meet only through standard FTB Quests
  features". A window of our own has to read FTB Quests' classes on the client and send its messages. They are not its
  public API, which knows no progress of a task, so any update may change them.
- [0090](0090-quests-colour-and-capitalize-their-words-by-kind.md): only a boss quest shows a level. In the Journal a
  player sees from the list which quest suits them.

The quest tracker needs the same: on 2027-01-01 Matěj chose one of our own for v0.2.0, and for v0.1.0 a small rule that
turns FTB Quests' auto-pin on at a player's first join (RLM-859, answers 1D and 4A).

## Decision

1. **FTB Quests stays the quest system** ([0006](0006-quests-ftb-quests-generated-from-data.md)): quests, progress,
   rewards and purchases are its own, generated from `content/`. The Journal replaces only what the player sees.
2. **Three uses of FTB Quests' own classes are allowed,** and nothing else:
   - the client reads its quest book and the player's progress, for the Journal and the tracker;
   - the client sends its messages that submit a task, claim a reward and pin a quest. The server checks each one as it
     does for FTB Quests' window;
   - the server turns auto-pin on once per player.
3. **They stay behind a guard.** Only `compat/ftbquests/` and `client/compat/ftbquests/` import `dev.ftb.mods.ftbquests`.
   The mod is compiled against the pack's version and allows only a range that starts there. When something does not fit
   while the game runs, one warning is logged and FTB Quests' own window and tracker take over.
4. **What connects the two systems stays as it was:** chapters, levels and unlocks still go through advancements, our
   criteria triggers and statistics, and never through these classes.
5. **The Journal writes a quest's level in front of its name,** `[4]`, for every quest, coloured by how far it is from
   the player's level. Titles and texts in `content/quests/` stay without it, and FTB Quests' window does not show it.
   Only a boss quest names a recommended level and equipment, as before.
6. **The kinds of words keep their colours' names, not their values,** in the Journal: it draws them in darker inks,
   because 0090's are made for a dark ground.

Rejected: a restyle of FTB Quests' window through its theme file (its layout and its way of buying would stay), and a
quest system of our own (task types, progress, teams and saving again, for nothing a player would see).

## Consequences

- An update of FTB Quests can break the build or switch the Journal's quests off. It is then our work to follow it, and
  until then players have FTB Quests' window.
- FTB Quests' window stays reachable through an option, and for editing the quest book in the game.
- The guide becomes a section of the Journal and moves from M4 to v0.2.0 ([journal.md](../design/journal.md),
  [guide.md](../design/guide.md)).
- FTB Quests gives no change, so a purchase needs the exact coins. Change would be work of ours on the server.
