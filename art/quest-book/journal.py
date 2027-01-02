"""The Journal, one window for story, quests, merchants and guide, drawn as it could look (RLM-1026).

    uv run python art/quest-book/journal.py             # all pictures of journal/
    uv run python art/quest-book/journal.py 2-quest     # one of them

A picture is a whole screen of 1920 x 1080 at GUI scale 2, so 960 x 540 GUI pixels. Nothing here is in the game.
journal/README.md tells what each picture shows and what Matěj decided; docs/design/journal.md holds the plan.
"""

import re
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import dwp
import land
import road
from dwp import Along
from kit import (
    BLUE,
    FAINT,
    GREEN,
    INK,
    LINE,
    LINE_LIGHT,
    ROOT,
    RUBRIC,
    Screen,
    bar,
    button,
    corners,
    framed,
    item,
    leather,
    mark,
    paper,
    rule,
    scrollbar,
    width,
    wrap,
)
from quests import ARC, DONE, LEVELS, LOST, OPTIONAL, QUESTS, SALES, SCROLLS, xp
from screens import PURSE, in_hand, price, price_from
from sprites import all_items

HERE = Path(__file__).resolve().parent / "journal"
ITEMS = all_items()
WIDE, HIGH = 960, 540
MENU = 172


def measure(full=False):
    """Set the window's place and size: 85 % of the screen's width and 80 % of its height, or all of it."""
    global FULL, W, H, X, Y, RIM, LEFT, TOP, ROOM, LOW, MAP_W, LIST_X, LIST_W
    FULL = full
    W, H = (WIDE, HIGH) if full else (816, 432)
    X, Y = (WIDE - W) // 2, (HIGH - H) // 2
    RIM = 0 if full else 9  # the band of leather around the page, which a full screen leaves out
    LEFT, TOP = X + RIM + MENU + 16, Y + 54  # where a page's content starts
    ROOM, LOW = X + W - 24 - LEFT, Y + H - 22  # how wide it is, and where it ends
    MAP_W = round(ROOM * 0.645)
    LIST_X, LIST_W = LEFT + MAP_W + 12, ROOM - MAP_W - 12


measure()
TITLE, HEADING, TEXT, SMALL = 18, 14, 12, 10
CREAM, GOLD_LIGHT, DULL = "#ecd9b0", "#e4b654", "#a08a66"
LEVEL = 4  # the player's
CHOSEN = "Lay Them to Rest"
TRACKED = {CHOSEN, "The Spider Cave"}

# RLM-1002 put "Visit the Marketplace" in the place of the compass's quest.
STORY = tuple(
    replace(quest, title="Visit the Marketplace", icon="coins_sign", type="small")
    if quest.title == "The Wayfarer's Compass"
    else quest
    for quest in QUESTS
)
BY_TITLE = {quest.title: quest for quest in STORY}


# Small parts


def arrow(color, way="right"):
    """A small triangle that points right, left or down."""
    right = dwp.sprite(["#...", "##..", "###.", "####", "###.", "##..", "#..."], {"#": color})
    if way == "down":
        return dwp.sprite(["#######", ".#####.", "..###..", "...#..."], {"#": color})
    return right[:, ::-1] if way == "left" else right


def checkbox(screen, x, y, checked=False, faint=False, size=10):
    screen.fill(x, y, size, size, "#a89468" if faint else "#5c3a14")
    screen.fill(x + 1, y + 1, size - 2, size - 2, "#f3e6ba" if faint else "#fff6d2")
    if checked:
        check = [
            "......##",
            ".....##.",
            "##..##..",
            ".####...",
            "..##....",
        ]  # ink: the green check means finished
        screen.put(dwp.sprite(check, {"#": INK}), x + (size - 8) // 2, y + (size - 5) // 2)


def difficulty(level, player):
    """The colour of a quest's level: red, yellow, green or grey, as World of Warcraft's, in inks for paper."""
    above = level - player
    if above >= 3:
        return "#b3201a"
    if above >= -2:
        return "#a87200"
    return "#3a7a2a" if above >= -4 else "#8c8474"


def link(screen, x, y, icon, text, kind):
    """A way to another page of the Journal: its picture, its underlined name and what it is."""
    screen.put(ITEMS[icon], x, y)
    screen.text(x + 22, y + 9, text, TEXT, BLUE)
    screen.fill(x + 22, y + 10.5, width(text, TEXT), 1, BLUE, 0.5)
    screen.text(x + 22, y + 20.5, kind, SMALL, FAINT)


def heading(screen, x, y, w, text, right=None):
    screen.text(x, y, text, HEADING, RUBRIC)
    if right:
        screen.text(x + w, y, right, SMALL, FAINT, "rs")
    screen.fill(x, y + 4, w, 1, LINE_LIGHT)


def ribbon(screen, x, y, text, size=TITLE):
    """A page's title on a red ribbon, its middle at ``x``."""
    inner = round(width(text, size)) + 44
    w = inner + 44

    def tails(c):
        for flip in (False, True):
            tail = [(2, 7), (34, 7), (34, 29), (2, 29), (10, 18)]
            c.polygon([(w - a if flip else a, b) for a, b in tail], 0.25)

    def folds(c):
        for flip in (False, True):
            fold = [(22, 24), (34, 24), (34, 29)]
            c.polygon([(w - a if flip else a, b) for a, b in fold], 0.0)

    def band(c):
        c.rectangle(22, 2, inner, 22, Along((0, 2), (0, 24), [0.62, 0.5, 0.36]))

    red = dwp.ramp("#3a0c0c", "#5c1414", "#7c1d1d", "#96281f", "#b23c30")
    picture = dwp.relief(w, 32, tails, red, "#240606")
    picture = dwp.paste(picture, dwp.relief(w, 32, folds, red, "#240606"))
    picture = dwp.paste(picture, dwp.relief(w, 32, band, red, "#240606"))
    left = round(x - w / 2)
    screen.put(_shadow(picture), left + 1, y + 2, 0.25)
    screen.put(picture, left, y)
    for at in (4, 21):
        screen.fill(left + 24, y + at, inner - 4, 1, "#d8a648", 0.8)
    screen.text(x, y + 18.5, text, size, "#fff0ce", "ms", "#3a0c0c")


def _shadow(picture):
    dark = picture.copy()
    dark[..., :3] = 0
    return dark


# The window and its menu


class Entry:
    """A line of the menu. ``state`` is a sign of ``kit.mark``, ``note`` a count."""

    def __init__(self, name, note="", state=None, deep=0, folded=None):
        self.name, self.note, self.state, self.deep, self.folded = name, note, state, deep, folded


PINNED = (Entry(ARC), Entry("Lodge Merchant"))
TALE = (Entry("A Letter From the Sky"), Entry("The Open Crypts"))
CHAPTERS = (
    Entry("Getting Started", "4/4", "reward"),
    Entry(ARC, f"{DONE}/{len(QUESTS)}", "reward"),
    Entry("The Weight of Stone", state="locked"),
    Entry("Realmforge Trials", "0/7"),
)
SHOPS = (Entry("Lodge Merchant"), Entry("Lodge Builder"))
GUIDE = (
    Entry("Realms", folded=True),
    Entry("Dungeons", folded=True),
    Entry("Bosses", folded=False),
    Entry("The Illusioner", deep=1),
    Entry("Character", folded=True),
    Entry("Basics", folded=True),
)


def menu(screen, page, unfolded):
    """The vertical menu. ``page`` is ``(section, entry)``, ``unfolded`` the sections that show their entries."""
    x, y, h = X + RIM, Y + RIM, H - 2 * RIM
    screen.put(leather(MENU, h, 5), x, y)
    screen.fill(x, y, MENU, h, "#170d07", 0.45)
    for at, color in ((0, "#1a0f09"), (1, "#bc8830"), (2, "#5c3a14")):
        screen.fill(x + MENU + at, y, 1, h, color)
    left, room = x + 12, MENU - 22
    screen.text(x + MENU / 2, y + 22, "Journal", TITLE, GOLD_LIGHT, "ms", "#120a06")
    at = y + 32
    screen.fill(left, at, room, 18, "#8c5e20")
    screen.fill(left + 1, at + 1, room - 2, 16, "#1c110a")
    screen.put(ITEMS["glass"], left + 2, at + 1)
    screen.text(left + 22, at + 12.5, "Search", TEXT, DULL)
    at += 27
    for section, entries in (
        ("Pinned", PINNED),
        ("Story", (Entry(ARC, folded=False), *(Entry(e.name, deep=1) for e in TALE))),
        ("Quests", CHAPTERS),
        ("Merchants", SHOPS),
        ("Guide", GUIDE),
    ):
        open_now = section in unfolded
        screen.put(
            arrow(GOLD_LIGHT, "down" if open_now else "right"),
            left - 1 + (0 if open_now else 1),
            at + (6 if open_now else 4),
        )
        screen.text(left + 10, at + 12, section, HEADING, GOLD_LIGHT, shadow="#120a06")
        if section == "Quests" and not open_now:
            screen.put(mark("reward"), left + room - 12, at + 2)
        at += 18
        if open_now:
            for entry in entries:
                _entry(screen, left, at, room, entry, page == (section, entry.name))
                at += 15
        at += 4
    foot = y + h - 52
    if at > foot - 2:
        raise ValueError(f"the menu is {at - foot + 2} pixels too long: fold a section")
    screen.fill(left, foot, room, 1, "#8c5e20", 0.8)
    chosen = page == ("Settings", "")
    button(screen, left, foot + 8, room, "Settings", "hover" if chosen else "ready", TEXT)


def _entry(screen, left, at, room, entry, chosen):
    if chosen:
        screen.fill(left - 4, at, room + 8, 15, "#7c4e2a")
        screen.fill(left - 4, at, 2, 15, "#fad678")
    locked = entry.state == "locked"
    x = left + 10 + entry.deep * 12
    if entry.folded is not None:
        sign = arrow(CREAM, "right" if entry.folded else "down")
        screen.put(sign, x - 1 + (1 if entry.folded else 0), at + (4 if entry.folded else 6))
        x += 9
    color = DULL if locked else ("#fff4d4" if chosen else CREAM)
    screen.text(x, at + 11, entry.name, TEXT, color, shadow="#120a06")
    right = left + room
    if entry.state:
        screen.put(mark(entry.state), right - 11, at + 2)
    if entry.note:
        screen.text(right - 15, at + 10.5, entry.note, SMALL, DULL, "rs")


def journal(title, page, unfolded, back=None, pinned=False, seed=4):
    """The screen with the open window: its frame, its menu and the head of its page."""
    screen = Screen(WIDE, HIGH)
    if FULL:
        screen.put(paper(W, H, seed, rim=False), 0, 0)
    else:
        screen.fill(X + 4, Y + 6, W, H, "#000000", 0.35)
        screen.put(framed(W, H, seed, lines=False), X, Y)
    menu(screen, page, unfolded)
    ribbon(screen, LEFT + ROOM / 2, Y + 16, title)
    if back:
        screen.put(arrow(RUBRIC, "left"), LEFT, Y + 25)
        screen.text(LEFT + 9, Y + 33, f"Back to {back}", TEXT, RUBRIC)
    if pinned is not None:
        sign = mark("pin").copy()
        if not pinned:
            sign[..., :3] = sign[..., :3].mean(-1, keepdims=True) * 0.6 + 70
        screen.put(sign, LEFT + ROOM - 46, Y + 24)
    cross = ["##...##", "###.###", ".#####.", "..###..", ".#####.", "###.###", "##...##"]
    screen.put(dwp.sprite(cross, {"#": RUBRIC}), LEFT + ROOM - 26, Y + 26)
    if not FULL:
        corners(screen, X, Y, W, H)
    return screen


# The quests: a map and a list

SPOTS = (  # on the window's map of 384 x 356; a full screen's is larger and spreads them out
    *((34, 74), (98, 66), (162, 76), (226, 68), (290, 76), (350, 74)),
    *((352, 152), (294, 160), (228, 152), (164, 162), (100, 152), (34, 158)),
    *((34, 236), (98, 244), (162, 234), (226, 244), (290, 236), (350, 242)),
    *((352, 318), (294, 326), (228, 316), (164, 324), (102, 318), (36, 324)),
)
ASIDE = ((68, 198), (100, 196), (64, 284))


def _spread(points):
    """Places on the map, moved apart to fill it. The pictures keep their size."""
    return tuple((x * MAP_W / 384, y * (LOW - TOP) / 356) for x, y in points)


def _country(screen):
    """Chapter 1's places, each above the quest that leads there."""

    def stand(picture, x, y):
        screen.put(picture, x - picture.shape[1] / 2, y - picture.shape[0], 0.85)

    water = [(130, 0), (122, 30), (134, 60), (128, 100), (150, 124), (200, 112), (262, 110)]
    water += [(284, 110), (262, 160), (262, 190), (262, 230), (280, 290), (262, 352)]
    land.river(screen, _spread(water), 0.6)
    land.grasses(screen, 12, 20, MAP_W - 24, LOW - TOP - 36, 60)
    for picture, x, y in (
        (land.mountain(), 34, 54),
        (land.mountain(30, 22), 66, 56),
        (land.raven(), 92, 44),
        (land.house(), 210, 52),
        (land.house(True), 234, 48),
        (land.house(), 248, 56),
        (land.crypt(), 290, 62),
        (land.fortress(), 348, 60),
        (land.cave(), 350, 138),
        (land.dungeon(), 296, 146),
        (land.tall_tower(), 228, 140),
        (land.hideout(), 164, 148),
        (land.maze(), 100, 138),
        (land.outpost(), 36, 144),
        (land.house(True), 110, 222),
        (land.house(True), 170, 218),
        (land.hill(30, 12), 220, 228),
        (land.house(), 280, 222),
        (land.house(True), 294, 220),
        (land.fort(), 348, 228),
        (land.hall(), 342, 306),
        (land.mountain(34, 24), 294, 310),
        (land.hill(26, 11), 226, 302),
        (land.frame(), 164, 310),
        (land.tall_tower(land.DUSK, True), 126, 308),
        *((land.pine(), x, y) for x, y in ((18, 200), (28, 206), (194, 200), (184, 206))),
        *((land.pine(), x, y) for x, y in ((20, 290), (30, 284), (16, 300), (316, 206), (374, 288))),
        *((land.oak(), x, y) for x, y in ((182, 50), (306, 196), (324, 128), (198, 290), (134, 124))),
    ):
        stand(picture, *_spread([(x, y)])[0])


def chapter_map(screen, chosen=None):
    """The chapter's map in a thin frame, left of the list."""
    h = LOW - TOP
    chart = Screen(MAP_W, h, "#f0e2b4")
    chart.put(paper(MAP_W, h, 11), 0, 0)
    _country(chart)
    spots, aside = _spread(SPOTS), _spread(ASIDE)
    road.road(chart, spots, aside)
    for quest, at in zip((*STORY, *OPTIONAL), (*spots, *aside), strict=True):
        road.place(chart, quest, *at, chosen=quest.title == chosen)
    if chosen:
        x, y = spots[[quest.title for quest in STORY].index(chosen)]
        road.label(chart, x, y + 18, f"[{BY_TITLE[chosen].level}] {chosen}", RUBRIC, SMALL)
    screen.fill(LEFT - 2, TOP - 2, MAP_W + 4, h + 4, LINE)
    screen.fill(LEFT - 1, TOP - 1, MAP_W + 2, h + 2, LINE_LIGHT)
    screen.image.paste(chart.image, (LEFT * 2, TOP * 2))


def quest_row(screen, x, y, w, quest, player=LEVEL, tracked=False):
    """A quest in the list: its checkbox or check mark, its level, its name, and a sign at the end."""
    finished = quest.state == "done"
    if finished:
        screen.put(mark("done"), x, y)
    else:
        checkbox(screen, x, y + 1, tracked, faint=quest.state == "locked" and not tracked)
    number = f"[{quest.level}]"
    screen.text(x + 15, y + 9.5, number, TEXT, FAINT if finished else difficulty(quest.level, player))
    color = FAINT if finished or quest.state == "locked" else INK
    screen.text(x + 33, y + 9.5, quest.title, TEXT, color)
    if quest.state in ("reward", "locked"):
        screen.put(mark(quest.state), x + w - 11, y)


def _quests_page(back=None):
    screen = journal(ARC, ("Quests", ARC), {"Pinned", "Story", "Quests", "Merchants"}, back, pinned=True)
    return screen


def quests():
    screen = _quests_page()
    chapter_map(screen)
    x, w = LIST_X, LIST_W
    screen.text(x, TOP + 8, LEVELS, TEXT, FAINT)
    screen.text(x + w, TOP + 8, f"{DONE}/{len(QUESTS)}", HEADING, RUBRIC, "rs")
    screen.fill(x, TOP + 13, w, 1, LINE_LIGHT)
    step = 15.5 if FULL else 14.25
    for i, quest in enumerate(STORY):
        quest_row(screen, x, round(TOP + 18 + i * step), w, quest, tracked=quest.title in TRACKED)
    if FULL:
        at = TOP + 18 + len(STORY) * step
        heading(screen, x, at + 13, w, "Optional")
        for i, quest in enumerate(OPTIONAL):
            quest_row(screen, x, round(at + 21 + i * step), w, quest)
    return screen


def _task(screen, x, y, w, icon, text, have, need):
    done = have >= need
    item(screen, ITEMS[icon], x, y)
    screen.text(x + 29, y + (9 if need > 1 else 14.5), text, TEXT, GREEN if done else INK)
    if need > 1:
        bar(screen, x + 29, y + 15, w - 72, min(1, have / need))
        screen.text(x + w, y + 20, f"{have} / {need}", TEXT, GREEN if done else INK, "rs")
    if done:
        screen.put(mark("done"), x + 13, y + 12)


def _details(screen, x, y, w, quest, text, player=LEVEL, tracked=False, count=None):
    """The head of a quest's details: Back, its level and name, its text. Returns where its tasks start."""
    screen.put(arrow(RUBRIC, "left"), x, y + 2)
    screen.text(x + 9, y + 10, "Back", TEXT, RUBRIC)
    checkbox(screen, x + w - 38, y + 1, tracked)
    screen.text(x + w, y + 9, "Track", SMALL, FAINT, "rs")
    screen.fill(x, y + 14, w, 1, LINE_LIGHT)
    number = f"[{quest.level}] "
    lines = wrap(number + quest.title, HEADING + 2, w)
    at = y + 33
    for i, line in enumerate(lines):
        if i == 0:
            screen.text(x, at, number, HEADING + 2, difficulty(quest.level, player))
            screen.text(x + width(number, HEADING + 2), at, line.removeprefix(number), HEADING + 2, INK)
        else:
            screen.text(x, at, line, HEADING + 2, INK)
        at += 17
    return screen.paragraph(x, at + 2, w, text, TEXT, INK, 14)


def quest():
    screen = _quests_page()
    chapter_map(screen, CHOSEN)
    x, w = LIST_X, LIST_W
    at = _details(
        screen,
        x,
        TOP,
        w,
        BY_TITLE[CHOSEN],
        "The dead are behaving oddly. They stand in lines, bones stacked neatly by the door, as if someone had "
        "been tidying. Someone has.",
        tracked=True,
    )
    at += 10
    heading(screen, x, at, w, "Tasks")
    _task(screen, x, at + 11, w, "compass", "Find the Large Dungeon", 1, 1)
    _task(screen, x, at + 38, w, "grave", "Lay its dead to rest", 6, 10)
    at += 82
    heading(screen, x, at, w, "Rewards")
    item(screen, ITEMS["xp"], x, at + 11, frame="#a87a34")
    screen.text(x + 29, at + 25.5, f"{xp(BY_TITLE[CHOSEN])} XP", TEXT, INK)
    button(screen, x + w - 62, at + 13, 62, "Claim", "off", TEXT)
    at += 56
    heading(screen, x, at, w, "Read More")
    link(screen, x, at + 10, "chest", "Large Dungeon", "Guide, Dungeons")
    link(screen, x, at + 35, "book", "The Open Crypts", "Story")
    return screen


# The story


def _crypts():
    """The approved text of the first chapter's Part 2, as far as the quests have opened it, a paragraph each.
    Maren's words keep their "> "."""
    lore = ROOT / "docs/lore/chapters/01-the-ominous-tale.md"
    part = lore.read_text(encoding="utf-8").split("## Part 2: The Open Crypts")[1]
    part = part[: part.index("Someone has.") + len("Someone has.")]
    blocks = []
    for block in part.strip().split("\n\n"):
        text = " ".join(line.removeprefix("> ") for line in block.splitlines())
        text = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", text).replace("'", "\u2019")
        blocks.append("> " + text if block.startswith("> ") else text)
    return blocks


def story():
    screen = journal("The Open Crypts", ("Story", "The Open Crypts"), {"Pinned", "Story", "Quests"}, seed=6)
    column = ROOM - 203
    x = LEFT + 4
    picture = Screen(column, 84, "#f3e3b4")
    picture.fill(0, 0, column, 48, "#dfe3cc")
    wide = column / 392
    for shape, px, py in (
        (land.mountain(70, 50), 14, 34),
        (land.mountain(50, 34), 72, 46),
        (land.raven(), 150, 10),
        (land.hill(round(150 * wide), 34), 210, 52),
        (land.hill(round(170 * wide), 30), -20, 62),
        (land.hill(round(160 * wide), 26), 120, 66),
        (land.crypt(), 262, 32),
        (land.fortress(), 330, 42),
        *(
            (land.pine(), px, py)
            for px, py in ((120, 54), (132, 60), (180, 58), (192, 54), (238, 50), (310, 58))
        ),
        *((land.pine(), px, py) for px, py in ((20, 62), (40, 66), (372, 64))),
        (land.oak(), 158, 62),
    ):
        picture.put(shape, px * wide, py)
    screen.fill(x - 1, TOP - 1, column + 2, 86, LINE)
    screen.image.paste(picture.image, (x * 2, TOP * 2))
    foot = LOW - 14
    shown, whole = _tale(screen, x, TOP + 103, column - 10, foot - 6)
    if shown < whole:
        scrollbar(screen, x + column - 2, TOP + 94, foot - TOP - 98, 0, shown / whole)
    screen.put(rule(column), x, foot - 1)
    screen.put(mark("locked"), x, foot + 7)
    screen.runs(x + 16, foot + 16.5, (("The story goes on after ", FAINT), (CHOSEN, BLUE)), TEXT)
    start = x + 16 + width("The story goes on after ", TEXT)
    screen.fill(start, foot + 18, width(CHOSEN, TEXT), 1, BLUE, 0.5)

    x = x + column + 22
    w = LEFT + ROOM - x
    heading(screen, x, TOP + 10, w, "Quests")
    for i, title in enumerate(("The Open Crypts", "The Fortress of the Undead", "The Spider Cave", CHOSEN)):
        one = BY_TITLE[title]
        y = TOP + 22 + i * 18
        if one.state == "open":
            screen.put(arrow(RUBRIC), x + 4, y + 2)
        else:
            screen.put(mark(one.state), x, y)
        screen.text(x + 16, y + 9.5, title, TEXT, BLUE)
        screen.fill(x + 16, y + 11, width(title, TEXT), 1, BLUE, 0.5)
    heading(screen, x, TOP + 122, w, "In the Guide")
    link(screen, x, TOP + 133, "zombie_head", "Catacombs", "Dungeon")
    link(screen, x, TOP + 159, "skull", "Fortress of the Undead", "Dungeon")
    link(screen, x, TOP + 185, "cobweb", "Spider Cave", "Dungeon")
    return screen


def _tale(screen, x, y, w, low):
    """The story's text from ``y`` down to ``low``, the rest below the fold. Returns the lines shown and all lines."""
    lines = []  # (how far below the last line, how far in, text, size, colour)
    first, *rest = _crypts()
    screen.text(x, y + 15, first[0], 40, RUBRIC)
    beside = wrap(first[1:], TEXT, w - 28)[:2]
    lines += [(0, 28, beside[0], TEXT, INK), (15, 28, beside[1], TEXT, INK)]
    after = first[1:].removeprefix(" ".join(beside)).strip()
    lines += [(15, 0, line, TEXT, INK) for line in wrap(after, TEXT, w)]
    for block in rest:
        said = block.startswith("> ")
        size, inset, color = (TEXT + 1, 22, "#5c3a14") if said else (TEXT, 0, INK)
        for i, line in enumerate(wrap(block.removeprefix("> "), size, w - inset * 2)):
            lines.append((15 if i else 21, inset, line, size, color))
    shown = 0
    for step, inset, line, size, color in lines:
        y += step
        if y > low:
            break
        screen.text(x + inset, y, line, size, color)
        if inset == 22:
            screen.fill(x + 12, y - 10, 2, 14, RUBRIC, 0.7)
        shown += 1
    return shown, len(lines)


# A merchant


def merchant():
    screen = journal(
        "Lodge Merchant",
        ("Merchants", "Lodge Merchant"),
        {"Pinned", "Quests", "Merchants"},
        pinned=True,
        seed=12,
    )
    gap = 26
    w = (ROOM - gap) // 2
    x = LEFT
    start = price(screen, x + w, TOP + 8, PURSE)
    screen.text(start - 3, TOP + 8, "You have", SMALL, FAINT, "rs")
    at = TOP + 8
    heading(screen, x, at, 0, "Supplies")
    screen.fill(x, at + 4, w, 1, LINE_LIGHT)
    rows = (("compass", "Wayfarer's Compass", 1, 50, ""),)
    at = _goods(screen, x, at + 10, w, rows)
    at = _goods(screen, x, at, w, LOST, "Lost and Found")
    at = _goods(screen, x, at, w, SCROLLS, "Scrolls", "Each purchase doubles its price")
    screen.fill(x + w + gap // 2, TOP, 1, LOW - TOP, LINE_LIGHT, 0.8)
    x += w + gap
    heading(screen, x, TOP + 8, w, "The Merchant Buys")
    screen.text(x + w - 62, TOP + 8, "You have", SMALL, FAINT, "rs")
    for i, (icon, name, count, pays, have) in enumerate(SALES):
        y = TOP + 18 + i * 30
        enough = have >= count
        item(screen, ITEMS[icon], x, y, count=count if count > 1 else None)
        screen.text(x + 30, y + 9.5, name, TEXT, INK if enough else FAINT)
        price_from(screen, x + 30, y + 21, pays, INK if enough else FAINT)
        screen.text(x + w - 62, y + 15, str(have), TEXT, INK if enough else FAINT, "rs")
        button(screen, x + w - 50, y + 3, 50, "Sell", "ready" if enough else "off", TEXT)
    return screen


def _goods(screen, x, y, w, rows, title=None, note=None):
    if title:
        heading(screen, x, y + 8, w, title, note)
        y += 18
    for icon, name, _count, cost, state in rows:
        quest_first = BY_TITLE.get(state)
        item(screen, ITEMS[icon], x, y, faded=bool(quest_first))
        screen.text(x + 30, y + 9.5, name, TEXT, FAINT if quest_first else INK)
        if quest_first:
            end = screen.runs(x + 30, y + 20.5, (("After ", FAINT), (state, BLUE)), SMALL)
            begin = x + 30 + width("After ", SMALL)
            screen.fill(begin, y + 22, end - begin, 1, BLUE, 0.5)
            screen.put(mark("locked"), x + w - 31, y + 6)
        else:
            ends = price_from(screen, x + 30, y + 21, cost)
            if state:
                screen.text(ends + 8, y + 21, state, SMALL, FAINT)
            button(screen, x + w - 50, y + 3, 50, "Buy", "ready" if in_hand(cost) else "off", TEXT)
        y += 30
    return y + 10


# The guide


def guide():
    screen = journal(
        "The Illusioner",
        ("Guide", "The Illusioner"),
        {"Pinned", "Merchants", "Guide"},
        back="The Ominous Chief",
        seed=9,
    )
    x, w = LEFT + 4, 386
    size = 88
    screen.fill(x + 2, TOP + 3, size, size, "#000000", 0.25)
    screen.fill(x, TOP, size, size, "#1a0f09")
    screen.fill(x + 1, TOP + 1, size - 2, size - 2, "#bc8830")
    screen.fill(x + 3, TOP + 3, size - 6, size - 6, "#3b2c48")
    screen.put(dwp.scale(ITEMS["chief"], 5), x + 4, TOP + 4)
    tx = x + size + 16
    screen.text(tx, TOP + 12, "The Ominous Chief", HEADING, RUBRIC)
    screen.text(tx, TOP + 26, "Final boss of the Overworld", TEXT, FAINT)
    screen.paragraph(
        tx,
        TOP + 46,
        w - size - 16,
        "He leads the illagers, and nobody has seen the same face of his twice. He would rather fool you than fight"
        " you: he vanishes, and his images look just like him.",
        TEXT,
        INK,
        14,
    )
    at = TOP + size + 28
    heading(screen, x, at, w, "The Fight")
    for name, note, text in (
        (
            "The Ominous Chief",
            "from the start",
            "Bolts you can step aside from. He rallies the illagers at his side.",
        ),
        (
            "Mirror Images",
            "below 70 % health",
            "Two images appear, and all three change places. An image bursts at a hit.",
        ),
        (
            "The Last Trick",
            "below 30 % health",
            "He hushes you: a caster cannot cast, and a weapon does not hit.",
        ),
    ):
        at += 21
        end = screen.text(x, at, name, TEXT, INK) or x + width(name, TEXT)
        screen.text(end + 8, at, note, SMALL, FAINT)
        at = screen.paragraph(x, at + 13, w, text, TEXT, FAINT, 13) - 13
    at += 27
    heading(screen, x, at, w, "Loot", "Chance per kill")
    item(screen, ITEMS["shard"], x, at + 11, frame="#a87a34")
    screen.text(x + 30, at + 25.5, "Stone Signet Shard", TEXT, INK)
    screen.text(x + w, at + 25.5, "100 %", TEXT, INK, "rs")

    x = x + w + 24
    w = LEFT + ROOM - x
    h = 96
    screen.fill(x, TOP, w, h, LINE)
    screen.fill(x + 1, TOP + 1, w - 2, h - 2, "#fbeec2")
    for i, (name, value) in enumerate(
        (("Level", "8"), ("Health", "400"), ("Where", "Illusioner's Tower"), ("Biome", "Dark Forest"))
    ):
        y = TOP + 17 + i * 22
        screen.text(x + 9, y, name, TEXT, FAINT)
        screen.text(x + w - 9, y, value, TEXT, BLUE if name == "Where" else INK, "rs")
        if name == "Where":
            wide = width(value, TEXT)
            screen.fill(x + w - 9 - wide, y + 1.5, wide, 1, BLUE, 0.5)
        if i < 3:
            screen.fill(x + 7, y + 7, w - 14, 1, LINE_LIGHT, 0.5)
    at = TOP + h + 26
    heading(screen, x, at, w, "Quests")
    link(screen, x, at + 11, "chief", "The Ominous Chief", ARC)
    link(screen, x, at + 37, "signet", "The Signet of the Undervault", ARC)
    at += 82
    heading(screen, x, at, w, "See Also")
    link(screen, x, at + 11, "tower", "Illusioner's Tower", "Dungeon")
    link(screen, x, at + 37, "overworld", "Overworld", "Realm")
    return screen


# The settings


def settings():
    screen = journal("Settings", ("Settings", ""), {"Pinned", "Quests", "Merchants"}, pinned=None, seed=15)
    x, w = LEFT + 4, 340
    heading(screen, x, TOP + 12, w, "Size")
    y = TOP + 34
    checkbox(screen, x, y, size=14)
    screen.text(x + 22, y + 11, "Scale Journal to Match GUI Size", HEADING, INK)
    screen.paragraph(
        x + 22,
        y + 27,
        w - 22,
        "The Journal follows Minecraft's GUI Scale, and the scale below does not count.",
        TEXT,
        FAINT,
        14,
    )
    y += 62
    screen.text(x + 22, y + 13, "Journal Scale", HEADING, INK)
    field = x + w - 92
    for at, sign in ((field, "-"), (field + 74, "+")):
        screen.fill(at, y, 18, 18, "#1a0f09")
        screen.fill(at + 1, y + 1, 16, 16, "#bc8830")
        screen.fill(at + 2, y + 2, 14, 14, "#57341e")
        screen.fill(at + 5, y + 8, 8, 2, "#fff0ce")
        if sign == "+":
            screen.fill(at + 8, y + 5, 2, 8, "#fff0ce")
    screen.fill(field + 21, y, 50, 18, "#5c3a14")
    screen.fill(field + 22, y + 1, 48, 16, "#fff6d2")
    screen.text(field + 46, y + 13.5, "100", HEADING, INK, "ms")
    screen.text(x + 22, y + 33, "From 50 to 100. Less makes the Journal smaller.", TEXT, FAINT)
    y += 58
    checkbox(screen, x, y, size=14)
    screen.text(x + 22, y + 11, "Full Screen", HEADING, INK)
    screen.paragraph(
        x + 22,
        y + 27,
        w - 22,
        "The Journal reaches the screen's edges. Letters and pictures keep their size, so a page shows more.",
        TEXT,
        FAINT,
        14,
    )

    x, w = x + w + 32, ROOM - 376
    heading(screen, x, TOP + 12, w, "On Your Screen")
    h = round(w * 9 / 16)
    y = TOP + 28
    small = screen.image.resize((w * 2 - 4, h * 2 - 4))
    screen.fill(x, y, w, h, "#1a0f09")
    screen.image.paste(small, (x * 2 + 2, y * 2 + 2))
    screen.text(x + w / 2, y + h + 15, "85 % wide, 80 % high", SMALL, FAINT, "ms")
    return screen


# Two details beside each other


def details():
    """A boss quest's details, and the same quests in the list of a player of level 4 and of level 8."""
    board = Screen(692, 340, "#3a2c1e")
    w = LIST_W
    places = [(14, w + 20), (w + 46, 210), (w + 268, 210)]
    for (x, room), name in zip(
        places, ("A boss quest", "The list at level 4", "The same at level 8"), strict=True
    ):
        board.text(x + room / 2, 19, name, HEADING, "#f4e6c0", "ms", "#0c0806")
        board.fill(x, 28, room, 300, LINE)
        board.put(paper(room - 2, 298, 5), x + 1, 29)
    chief = replace(BY_TITLE["The Ominous Chief"], state="open")
    x = places[0][0] + 10
    at = _details(
        board,
        x,
        38,
        w,
        chief,
        "He hides among his own mirror images, at the top of his tower, beside a gate that never opened.",
        player=8,
    )
    board.runs(x, at + 5, (("Recommended level: ", FAINT), ("8", INK)), TEXT)
    at = board.paragraph(
        x, at + 20, w, "Recommended equipment: full diamond armor, a diamond weapon", TEXT, FAINT, 14
    )
    heading(board, x, at + 9, w, "Tasks")
    _task(board, x, at + 20, w, "tower", "Find the Illusioner's Tower", 1, 1)
    _task(board, x, at + 47, w, "chief", "Defeat the Illusioner", 0, 1)
    heading(board, x, at + 90, w, "Read More")
    link(board, x, at + 100, "chief", "The Illusioner", "Guide, Bosses")
    shown = [replace(one, state="open") for one in STORY if one.title in _SHOWN]
    for (x, room), player in zip(places[1:], (4, 8), strict=True):
        for i, one in enumerate(shown):
            quest_row(board, x + 10, 40 + i * 17, room - 20, one, player)
        names = (
            ("3 or more levels above you", 3),
            ("2 above to 2 below", 0),
            ("3 or 4 below", -3),
            ("5 or more below: less XP", -5),
        )
        for i, (text, off) in enumerate(names):
            if player + off < 1:
                continue
            y = 250 + i * 17
            number = f"[{player + off}]"
            board.text(x + 10, y, number, TEXT, difficulty(off, 0))
            board.text(x + 32, y, text, TEXT, INK)
        board.fill(x + 10, 228, room - 20, 1, LINE_LIGHT)
    return board


_SHOWN = {
    "First Steps",
    "The Open Crypts",
    "The Spider Cave",
    CHOSEN,
    "The Hideout's Heart",
    "The Monster Maze",
    "The First Wave",
    "Defend a Village",
    "The Ominous Chief",
    "Raise the Gate",
}

PICTURES = {
    "1-quests": quests,
    "2-quest": quest,
    "3-story": story,
    "4-merchant": merchant,
    "5-guide": guide,
    "6-settings": settings,
    "7-details": details,
    "8-full-screen": quests,
    "9-full-screen-story": story,
}


def draw(name):
    measure(full="full-screen" in name)
    PICTURES[name]().save(HERE / f"{name}.png")
    return name


if __name__ == "__main__":
    with Pool(4) as pool:
        for done in pool.imap(draw, sys.argv[1:] or PICTURES):
            print(f"{done}.png")
