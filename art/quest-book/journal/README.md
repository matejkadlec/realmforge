# The Journal: mock-ups

One window of our own for the story, the quests, the merchants and the guide (RLM-1026, for v0.2.0). **Pictures only:
nothing here is in the game.** Matěj approved them on 2027-01-02, and the plan is in the
[Journal's design](../../../docs/design/journal.md) (RLM-1032). They follow direction B of the [first
mock-ups](../README.md) (RLM-991), which stay as they are.

```bash
uv run python art/quest-book/journal.py             # all pictures
uv run python art/quest-book/journal.py 2-quest     # one of them
```

Every picture but 7 is a whole screen of 1920 x 1080 at GUI scale 2, so you see how much of it the Journal takes.
Picture 7 shows details only.

## What is decided

**Decided by Matěj** (2027-01-02, RLM-1026):

- one window for story, quests, merchants and guide; FTB Quests stays underneath for the quests' data, progress,
  rewards and purchases;
- the guide (RLM-116) is a section of the Journal, and `J` opens the Journal on it; quests and guide entries link to
  each other, with a Back button;
- a vertical menu on the left with folding sections, content on the right like a web page;
- a chapter is its map (about two thirds) and a plain quest list (one third), without groups by place;
- `[4]` in front of a quest's name, added by the Journal and not written in the title; only boss quests keep their
  recommended level and equipment;
- 85 % of the screen's width and 80 % of its height ("size look alright, we might polish that later");
- the checkbox "Scale Journal to Match GUI Size" (off) and the input "Journal Scale" from 50 to 100 (100), only to make
  the Journal smaller;
- "Full Screen" (off): the window reaches the screen's edges, and letters and pictures keep their size. It may become
  the default once he has seen it in the game;
- the level number coloured by how hard the quest is for you, with the limits below (pictures 1 and 7);
- "Getting Started" as the name of the four guide quests.

Everything else in the pictures, such as the title "Journal", the dark leather menu beside the paper page and the order
of a page's parts, is the agent's. He saw it and asked for no change.

## The pictures

### 1. The quests

![The quests](1-quests.png)

- **The map** shows where you are. The red road is walked, the dotted one lies ahead. Green ring: finished. Gold:
  open. Red mark: a reward waits. Lock: not open yet.
- **The list** has all 24 quests of the main path. The checkbox in front tracks a quest on the screen; a green check
  in its place means finished. A click on a row or on a stop of the map opens the quest.
- **The three optional quests** are on the map only. The list would have them below the main path, so it scrolls
  there.
- **The pin** at the top right puts the page into the menu's "Pinned". It is red while the page is pinned.

### 2. An open quest

![An open quest](2-quest.png)

The details take the list's place, and the map stays. "Back" returns to the list. "Read More" leads to the guide and
the story.

### 3. A story page

![A story page](3-story.png)

The approved text of the [first chapter](../../../docs/lore/chapters/01-the-ominous-tale.md), as far as the quests have
opened it. It is longer than the window, so it scrolls; picture 9 shows all of it. The line at the bottom stays in
its place and names the quest that opens the rest. The part's quests and guide entries stand on the right.

### 4. A merchant

![A merchant](4-merchant.png)

- **The rows** are the plan of RLM-407: the Wayfarer's Compass apart at the top, the first one free and every other
  one 50 copper, and the other rows once the free one is taken. The picture shows the shop after that.
- **"2 of 3 left"** is one row here and a chain of three quests in FTB Quests, as each purchase is a quest of its own.
- **"Buy" is lit only with the exact coins in hand,** since FTB Quests gives no change. "Sell" needs the full count.

### 5. A guide page

![A guide page](5-guide.png)

Opened from the quest, so "Back to The Ominous Chief" stands at the top. The facts are the game's own
(`content/bosses/illusioner.yaml`); the sentences are drafts.

### 6. The settings

![The settings](6-settings.png)

The three settings, and a small picture of the result beside them.

### 7. Details

![Details](7-details.png)

- **A boss quest** has its level number like every quest and keeps its recommended level and equipment.
- **The colours** and their limits:

| Colour | The quest's level compared with yours | Meaning |
| --- | --- | --- |
| red | 3 or more above | too hard for now |
| yellow | from 2 above to 2 below | right for you |
| green | 3 or 4 below | easy |
| grey | 5 or more below | gives less XP (the game's own limit, RLM-189) |

### 8. Full screen

![Full screen](8-full-screen.png)

The window without its frame, out to the screen's edges. Letters and pictures are as large as in picture 1. The map
spreads out, and the list holds the optional quests too, without scrolling.

### 9. A story page in full screen

![A story page in full screen](9-full-screen-story.png)

The same page as picture 3, here with all of its text.

## What is real in the pictures

- **The quests** are the planned ones of chapter 1 with their levels and tasks, as in the first mock-ups, but with
  "Visit the Marketplace" where the compass's quest was (RLM-1002). Their names are working titles. The player is
  level 4.
- **The pictures of items and the Illusioner's portrait are stand-ins.** The game would show its own icons.
- **The World of Warcraft picture Matěj meant to attach did not arrive,** so the list follows his description alone.

## How it gets built

In seven parts for v0.2.0: [the Journal's design](../../../docs/design/journal.md#parts) names them, with how the sizes
work and what is still open. How the window reads FTB Quests, and what an update can break, is in the [first
note](../README.md#if-it-is-built) and in
[ADR 0094](../../../docs/decisions/0094-the-journal-replaces-ftb-quests-window-and-reads-its-classes.md).
