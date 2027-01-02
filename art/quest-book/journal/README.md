# The Journal: mock-ups

One window of our own for the story, the quests, the merchants and the guide (RLM-1026, for v0.2.0). **Pictures only:
nothing here is in the game.** Matěj picks from them before anything is built. They follow direction B of the [first
mock-ups](../README.md) (RLM-991), which stay as they are.

```bash
uv run python art/quest-book/journal.py             # all pictures
uv run python art/quest-book/journal.py 2-quest     # one of them
```

Pictures 1 to 6 are a whole screen of 1920 x 1080 at GUI scale 2, so you see how much of it the Journal takes. Picture
7 shows details only.

## What is decided and what is proposed

**Decided by Matěj** (2027-01-02, RLM-1026):

- one window for story, quests, merchants and guide; FTB Quests stays underneath for the quests' data, progress,
  rewards and purchases;
- the guide (RLM-116) is a section of the Journal, and `J` opens the Journal on it; quests and guide entries link to
  each other, with a Back button;
- a vertical menu on the left with folding sections, content on the right like a web page;
- a chapter is its map (about two thirds) and a plain quest list (one third), without groups by place;
- `[4]` in front of a quest's name, added by the Journal and not written in the title; only boss quests keep their
  recommended level and equipment;
- most of the screen, but not all of it; the checkbox "Scale Journal to Match GUI Size" (off) and the input "Journal
  Scale" (50 to 250, default 100).

**Proposed, to judge in the pictures:**

- 85 % of the screen's width and 80 % of its height at scale 100 (pictures 1 to 6);
- the level number coloured by how hard the quest is for you (pictures 1 and 7);
- "Getting Started" as the name of the four guide quests (the menu);
- everything else that the list above does not name, such as the title "Journal", the dark leather menu beside the
  paper page, the guide's five subpages in the menu and the order of a page's parts.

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

The approved text of the [first chapter](../../../docs/lore/chapters/01-the-ominous-tale.md), as far as the quests
have opened it. The line at the end names the quest that opens the rest. Its quests and guide entries stand on the
right. Longer pages scroll.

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

The two settings, and a small picture of the result beside them.

### 7. Details

![Details](7-details.png)

- **A boss quest** has its level number like every quest and keeps its recommended level and equipment.
- **The colours**, with the limits proposed here:

| Colour | The quest's level compared with yours | Meaning |
| --- | --- | --- |
| red | 3 or more above | too hard for now |
| yellow | from 2 above to 2 below | right for you |
| green | 3 or 4 below | easy |
| grey | 5 or more below | gives less XP (the game's own limit, RLM-189) |

## How the scale works, as understood here

- **Checkbox off:** the Journal ignores Minecraft's GUI Scale. At 100 it takes 85 x 80 % of any 16:9 screen, and
  window, letters and pictures grow and shrink together with the number.
- **Above about 117** the window would be wider than the screen. It stops at the screen's edge, and from there only
  the contents grow, so pages scroll more and the map has to be dragged.
- **Checkbox on:** one Journal pixel is one GUI pixel. At GUI scale 2 on 1920 x 1080 that is the size in these
  pictures. At GUI scale 3 the same screen has only 640 x 360 GUI pixels, so the window takes the room there is and
  its contents scroll.
- **Sharpness:** the small pictures are sharp only at whole steps. On a 2560 x 1440 screen scale 100 falls between two
  steps, so the build has to draw them at the nearest whole step or accept slightly uneven pixels.

## What is real in the pictures

- **The quests** are the planned ones of chapter 1 with their levels and tasks, as in the first mock-ups, but with
  "Visit the Marketplace" where the compass's quest was (RLM-1002). Their names are working titles. The player is
  level 4.
- **The pictures of items and the Illusioner's portrait are stand-ins.** The game would show its own icons.
- **The World of Warcraft picture Matěj meant to attach did not arrive,** so the list follows his description alone.

## If it is built

How the window would read FTB Quests, and what an update can break, is in the [first
note](../README.md#if-it-is-built); it holds for the Journal too. New here are the guide's entries, the story pages,
the links between pages and the scale. That is more than the L of direction B alone: several tickets, the window with
its menu and the quests first, then the merchants, the story and the guide.

**What has to change first.** Named only; nothing of it is changed yet:

- **[ADR 0014](../../../docs/decisions/0014-core-mod-architecture.md), decision 7:** quests and the mod meet only
  through standard FTB Quests features. The Journal reads FTB Quests' own classes, so a new ADR has to amend it.
- **[ADR 0090](../../../docs/decisions/0090-quests-colour-and-capitalize-their-words-by-kind.md):** only a boss quest
  shows a level. The Journal shows `[4]` on every quest (the titles stay without it). Its colours for kinds of words
  are made for a dark ground, and paper needs darker ones.
- **[The guide's design](../../../docs/design/guide.md):** "Separate from the quest book", a screen of its own, tabs
  on top, the search at the top right and its own look all change.
- **[The roadmap](../../../docs/roadmap.md):** the guide (RLM-116) is planned for M4 as a screen of its own. Bringing
  it into v0.2.0 is a plan change, so it needs Matěj's word.
- [ADR 0006](../../../docs/decisions/0006-quests-ftb-quests-generated-from-data.md) stays: FTB Quests remains the
  quest system.

The same scale settings for the Character Sheet and the Spellbook are RLM-1027, which waits for Matěj.
