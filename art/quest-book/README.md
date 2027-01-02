# A quest book of our own: mock-ups

Pictures of how our own quest book window could look (RLM-991). **Nothing here is in the game**, and nothing is decided:
Matěj picks a direction from the pictures, or none, before anything is built. It is about the book's window, not the
quest tracker on the screen's edge (RLM-859).

**Matěj took direction B further:** the newer mock-ups are [the Journal](journal/README.md) (RLM-1026), one window for
the story, the quests, the merchants and the guide. He approved it on 2027-01-02, and its plan is in
[the Journal's design](../../docs/design/journal.md). What follows is the first round, as it was.

Every picture is drawn in code with draw-with-python, in the style of the spellbook and the character sheet, with the
typeface Philosopher. They show a game window of 480 x 270 GUI pixels, two picture pixels each. The pictures of single
pages (6 and 7) show only the pages.

```bash
uv run python art/quest-book/screens.py              # all pictures, about 20 seconds
uv run python art/quest-book/screens.py 5-shop       # one of them
```

`rf art draw` writes only pictures that the game takes, so these scripts run by themselves. `screens.py` puts the
screens together, `road.py` and `land.py` draw the map, `sprites.py` the items, `kit.py` the window, its letters and
its buttons, and `quests.py` holds the quests.

## What is real in them

- **The quests** are chapter 1's. The first three and the guide's four are in the game; the rest are the planned ones of
  RLM-724, RLM-727, RLM-728 and RLM-729 with their working titles, levels and tasks. Their XP follows the game's rule.
- **The shop** has the planned rows and prices of RLM-407, RLM-354 and RLM-867.
- **The item pictures are stand-ins** in our style. In the game the window would show the items' real icons.
- **The player** is level 4: six quests done, one with its reward waiting (The Spider Cave), one open and pinned (Lay
  Them to Rest), the rest locked.

## Three directions

![The three directions](1-directions.png)

| | Idea | Good | Less good |
| --- | --- | --- | --- |
| **A: the open book** | The spellbook's own book: the chapters left, the chosen one's quests right | One family with the spellbook; its frame exists already | The right page holds 20 quests, so a chapter scrolls; a quest's text covers a whole page |
| **B: the Wayfarer's map** (recommended) | The chapter is a map, its quests are stops on a road through the realm | The whole chapter at a glance; closest to FTB Quests' map; each realm gets a look of its own | Every chapter needs its map drawn and its quests placed by hand |
| **C: the quest log** | World of Warcraft's log: a list left, the quest right | The least work; the text is always in view | It loses the map, which is what players know from FTB Quests |

**Why B:** it keeps what makes FTB Quests easy (you see where you are, what is next and what is still ahead) and looks
like nothing any other pack has.

## The screens in direction B

The tabs under the window lead everywhere: on the left all pages, the current map and the shop, on the right the waiting
rewards, the search and the settings.

### All pages

![All pages](2-chapters.png)

- **As in FTB Quests:** every chapter and page with its progress, and a mark where a reward waits.
- **Different:** a page of its own with a picture per chapter, not a narrow list at the side. A locked chapter says what
  opens it. Later realms do not show before the story names them.

### A chapter

![A chapter](3-chapter.png)

- **As in FTB Quests:** quests are icons joined by lines, a click opens one, and the ring's colour tells its state.
- **Different:** the chapter fits the window, so nobody has to drag or zoom. The road is red where you have walked and
  dotted ahead. Places on the map match the quests next to them. Main quests have points round their ring, and the
  final boss is the largest stop.
- **States:** green ring and check: finished. Gold with a glow: open. Gold with a red seal: a reward waits. Grey with a
  lock: locked.

### A quest

![A quest](4-quest.png)

- **As in FTB Quests:** title, text, tasks, rewards, the pin, and the way to the quests before and after it.
- **Different:** it is a loose page over one half of the map, on the side away from the quest, so you still see where you
  are. Every task has its name and a bar with its count, not only an icon.

### The shop

![The shop](5-shop.png)

- **As in FTB Quests:** each row is a quest of today's shop, with its limits and what opens it.
- **Different:** it looks like a shop: one click buys or sells, where FTB Quests needs the quest opened, its coins
  handed in and the reward claimed. Your money stands at the top. A button is lit only when you hold the exact coins or
  items it takes (_A purchase_, below). The arrows lead to the Lodge Builder, whose page looks the same.

### A quest's other states

![A quest's other states](6-quest-states.png)

Finished with its reward waiting, locked with the quest to finish first, and a boss quest with its recommended level and
equipment (the only kind that shows them, ADR 0090).

### Rewards, search, names

![Rewards, search and names](7-rewards-search-names.png)

All waiting rewards in one list with Claim All, the search over every page, and what shows under the mouse on the map.

## What is left out, and why

- **Editing** (edit mode, undo, reward tables): our quests are written in `content/`. FTB Quests' own window stays for it.
- **Dragging and zooming the map:** a chapter fits the window.
- **Choice, random and loot rewards, FTB's money shop, emergency items:** we do not use them.
- **The list of items a task accepts:** no quest needs it so far. A task that takes any item of a tag would.
- **Teams, the wiki button, the key reference:** not part of our story. The settings hold auto-pin and the way back to
  FTB Quests' window.

## If it is built

Read from the sources of FTB Quests 26.1.2.9, without copying anything; none of it is tried out.

**Can our window use FTB Quests for everything but the picture? Yes.** FTB Quests keeps the quests, the progress, the
rewards and the purchases; ours only shows them and sends the same requests as its own window.

- **Reading:** the client already has the whole book and the player's progress: `client/ClientQuestFile`,
  `quest/TeamData`, `quest/Chapter`, `quest/Quest`, `quest/task/Task`, `quest/reward/Reward`.
- **Acting:** the records of `net/`: `SubmitTaskMessage`, `ClaimRewardMessage`, `ClaimAllRewardsMessage` and
  `TogglePinnedMessage`. The server checks each one again, so our window can do nothing that FTB's cannot.
- **A purchase** is one submit per kind of coin in its price, then the reward's claim. FTB Quests takes exactly these
  coins: a silver coin does not pay 50 copper. With too few it takes what is there and keeps it as progress, without
  giving the item. So the window lights "Buy" only when every coin of the price is there, and "Sell" likewise. If the
  shop should give change, our mod has to change the coins on the server first, which is extra work.
- **Opening:** the key, the Quest Book item and `/ftbquests open_book` all end in FTB's `QuestScreen`. NeoForge's
  `ScreenEvent.Opening` can put ours in its place, and an option brings FTB's back.

**What an update of FTB Quests can break:** none of these classes belong to its public API (`api/`), so any update may
rename them. The guards: build against the pack's exact version, allow only that version range, and fall back to FTB's
own window when something does not fit. The tracker (RLM-861) reads the same classes, so the two should share that code.

**Conflict:** [ADR 0014](../../docs/decisions/0014-core-mod-architecture.md), decision 7: quests and the mod meet only
through standard FTB Quests features. Building this needs an ADR that amends it. FTB Quests stays the quest system
([ADR 0006](../../docs/decisions/0006-quests-ftb-quests-generated-from-data.md)).

**Size: L for B**, in several tickets: the window with its tabs and states, the map, the shop (without change),
then a map per chapter.
A chapter's map also needs its quests placed (each has an `x` and `y` already) and its places drawn. A and C are M to L:
the same code without the maps. The quest texts' colours (ADR 0090) are made for a dark window and need darker inks on
paper.

**A cheaper way, S to M:** FTB Quests reads a theme file, `ftb_quests_theme.txt`, from a resource pack. It can give FTB's
own window our colours, backgrounds, icons and quest shapes, without any code and without the conflict above. The layout,
the letters and the way the shop works stay FTB's.
