# The Journal

> One window for the story, the quests, the merchants and the guide. Written on 2027-01-02 from Matěj's decisions of that
> day (RLM-1026, RLM-1032). **Approved for v0.2.0**, built in seven parts ([Parts](#parts)). Pictures:
> [the mock-ups](../../art/quest-book/journal/README.md). Why it may read FTB Quests:
> [ADR 0094](../decisions/0094-the-journal-replaces-ftb-quests-window-and-reads-its-classes.md). The guide's own content
> and rules: [guide.md](guide.md).

## What it is

- **One window of our own** instead of FTB Quests' window, a shop window and a guide screen. FTB Quests stays underneath
  for the quests' data, progress, rewards and purchases.
- **Like a website:** a menu on the left, a page on the right, links between pages and a Back button. A quest leads to
  the guide's entry of its dungeon, and the entry leads back to the quest.
- **Two ways in:** `J` opens it on the Guide; FTB Quests' key and the Quest Book open it on the quests.

The Ancient Builder and the Ancient Specialist are villagers and keep vanilla's trade window ([merchants.md](merchants.md)).

## The menu

Dark leather, with the search at the top and folding sections. A red mark stands where a reward waits, a lock on what is
not open yet.

| Section | Pages |
| --- | --- |
| Pinned | any page the player pinned |
| Story | the written chapters, part by part, which open with the quests |
| Quests | Getting Started (the four guide quests), the story chapters with a count such as 7/24, Realmforge Trials |
| Merchants | the Lodge Merchant and the Lodge Builder |
| Guide | Realms, Dungeons, Bosses, Character, Basics |
| Settings | a single button at the bottom |

The search covers every page the player may read.

## The pages

**A chapter's quests.** About two thirds map, one third list; the title on a ribbon, the count at the top of the list.

- **The map** shows the road from quest to quest and where the player stands on it.
- **The list** is plain, without groups by place. Each row has a checkbox that tracks the quest on the screen, its level
  and its name; finished quests have a green check in the checkbox's place.
- **The level,** `[4]`, is added by the Journal and not written in the title. Its colour compares it with the player's:

| Colour | The quest's level compared with the player's |
| --- | --- |
| red | 3 or more above |
| yellow | from 2 above to 2 below |
| green | 3 or 4 below |
| grey | 5 or more below, where a quest gives less XP (RLM-189) |

- **A clicked quest** shows its text, tasks, rewards and links in place of the list, with Back. There is no "suggested
  level"; only a boss quest names its recommended level and equipment.

**A story page** holds the approved text of a part ([chapters](../lore/chapters/01-the-ominous-tale.md)) as far as the
player's quests have opened it, and names the quest it goes on after. The full texts come with v0.2.0, not "much later",
as decided on 2026-11-04.

**A merchant's page** has what it sells on the left, what it buys on the right and the player's coins at the top. A
limited purchase is one row with what is left. Buy is lit only with the exact coins in hand, since FTB Quests gives no
change.

**A guide page** has a summary, the text, the facts from the game's data and links ([guide.md](guide.md)).

## Size

| Setting | Values | Default |
| --- | --- | --- |
| Scale Journal to Match GUI Size | on, off | off |
| Journal Scale | 50 to 100 | 100 |
| Full Screen | on, off | off |

- **At 100** the window takes 85 % of the width and 80 % of the height of a 16:9 screen, whatever Minecraft's GUI Scale
  is. Matěj may still polish this size.
- **Below 100** the window, its letters and its pictures shrink together. There is nothing above 100: the setting is for
  players who want the Journal smaller.
- **Full Screen:** the window reaches the screen's four edges, without its frame and corners. Letters and pictures keep
  their size, so a page shows more: the map spreads out and the list holds more quests. If Matěj likes it better in the
  game, it becomes the default and the window the second option.
- **The checkbox** makes one Journal pixel one GUI pixel, and the scale does not count. Where the window would be larger
  than the screen, it takes the room there is and its pages scroll.

Proposed by the agent, to judge in the game:

- In full-screen the scale changes only the letters and pictures; the window stays at the edges.
- **Sharpness:** small pictures are sharp only at whole steps of the screen's pixels. Between two steps the build
  compares the nearest whole step for pictures with slightly uneven pixels, and shows Matěj both.

## Parts

Every part is a ticket of its own and is played before it merges.

| Part | Ticket | What it brings | After |
| --- | --- | --- | --- |
| 1 | RLM-1033 | the window: menu, pages, Back, pins, settings | |
| 2 | RLM-1034 | the quests, in place of FTB Quests' window | 1, RLM-861 |
| 3 | RLM-1035 | the drawn maps | 2, RLM-38 |
| 4 | RLM-1036 | the merchants | 2, RLM-407, RLM-1002 |
| 5 | RLM-1037 | the story pages | 2, RLM-38 |
| 6 | RLM-1038 | the guide with its entries, unlock rule and the search | 1, for its links to quests 2 |
| 7 | RLM-1039 | the guide's ores and loot | 6 |

## Open questions

1. **The same settings for the Character Sheet and the Spellbook** (RLM-1027, not to be built before Matěj says so):
   whether "match GUI size" is on by default there, as both windows follow it today (recommended), and what 100 means
   there (recommended: today's size at GUI scale 2).
