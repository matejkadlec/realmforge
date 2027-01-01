"""The quest book of our own, drawn as it could look: every picture of this folder (RLM-991).

    uv run python art/quest-book/screens.py                # all of them
    uv run python art/quest-book/screens.py 2-chapters     # one of them

Nothing here is in the game. The README tells what each picture shows.
"""

import sys
from multiprocessing import Pool
from pathlib import Path

import dwp
import land
import road
from dwp import Along, bezier
from kit import (
    EDGE,
    FAINT,
    GOLD,
    GOLD_TEXT,
    GREEN,
    HEADING,
    HEIGHT,
    INK,
    LINE,
    LINE_LIGHT,
    RUBRIC,
    SMALL,
    STEEL,
    TEXT,
    TEXTURES,
    TITLE,
    WIDTH,
    Screen,
    bar,
    button,
    item,
    mark,
    metal,
    rule,
    scrollbar,
    sheet,
    tabs,
    width,
    window,
)
from quests import (
    ARC,
    DONE,
    LEVELS,
    LOST,
    QUESTS,
    SALES,
    SCROLLS,
    WELCOME,
    xp,
)
from sprites import COPPER, all_items, small_coin

HERE = Path(__file__).resolve().parent
ITEMS = all_items()
BY_TITLE = {quest.title: quest for quest in QUESTS}


# Parts that several screens share


def heading(screen, x, y, w, text, right=None):
    screen.text(x, y, text, HEADING, RUBRIC)
    if right:
        screen.text(x + w, y, right, SMALL, FAINT, "rs")
    screen.fill(x, y + 3, w, 1, LINE_LIGHT)


def close(screen, x, y):
    cross = dwp.sprite(["#...#", ".#.#.", "..#..", ".#.#.", "#...#"], {"#": RUBRIC})
    screen.put(cross, x, y)


def task(screen, x, y, w, icon, text, have, need, unit=""):
    """One task: its item, its words, and a bar with the count when there is something to count."""
    done = have >= need
    item(screen, ITEMS[icon], x, y)
    counted = need > 1
    screen.text(x + 28, y + (9.5 if counted else 14), text, TEXT, GREEN if done else INK)
    if counted:
        bar(screen, x + 28, y + 14, w - 62, min(1, have / need))
        screen.text(x + w, y + 19.5, f"{unit}{have} / {need}", TEXT, GREEN if done else INK, "rs")
    if done:
        screen.put(mark("done"), x + 13, y + 12)


def reward(screen, x, y, icon, text, count=None, small=None, color=INK):
    item(screen, ITEMS[icon], x, y, count=count, frame="#a87a34")
    screen.text(x + 28, y + (10 if small else 14), text, TEXT, color)
    if small:
        screen.text(x + 28, y + 19, small, SMALL, FAINT)


def quest_sheet(screen, x, y, w, h, title, subtitle=None, pinned=False):
    """A quest's page with its title; returns the line its text starts on."""
    sheet(screen, x, y, w, h)
    close(screen, x + w - 14, y + 9)
    if pinned is not None:
        screen.put(mark("pin") if pinned else _unpinned(), x + 9, y + 7)
    screen.text(x + w / 2, y + 18, title, TITLE, INK, "ms")
    top = y + 22
    if subtitle:
        screen.text(x + w / 2, y + 28, subtitle, SMALL, FAINT, "ms")
        top += 10
    screen.put(rule(w - 50), x + 25, top)
    return top + 16


def _unpinned():
    grey = mark("pin").copy()
    grey[..., :3] = grey[..., :3].mean(-1, keepdims=True) * 0.6 + 70
    return grey


def coins(copper):
    """An amount in the largest coins, as the game pays it: [(coin, count), ...]."""
    out = []
    for name, worth in (("gold", 10000), ("silver", 100), ("copper", 1)):
        count, copper = divmod(copper, worth)
        if count:
            out.append((name, count))
    return out


PURSE = 367  # the player's money: 3 Silver and 67 Copper Coins


def in_hand(copper):
    """Whether the purse holds the very coins of a price: FTB Quests takes those and never gives change."""
    purse = dict(coins(PURSE))
    return all(purse.get(name, 0) >= count for name, count in coins(copper))


COIN = {"gold": GOLD, "silver": STEEL, "copper": COPPER}


def price(screen, right, y, copper, color=INK):
    """An amount of money that ends at ``right``."""
    for name, count in reversed(coins(copper)):
        right -= 9
        screen.put(small_coin(COIN[name]), right, y - 8)
        screen.text(right - 1, y, str(count), TEXT, color, "rs")
        right -= width(str(count), TEXT) + 4
    return right


def price_from(screen, left, y, copper, color=INK):
    """An amount of money that starts at ``left``; returns where it ends."""
    right = round(left + sum(10 + width(str(count), TEXT) + 4 for _, count in coins(copper)) - 4)
    price(screen, right, y, copper, color)
    return right


# Direction B, the recommended one: the Wayfarer's map


def map_quest(screen=None):
    screen = screen or Screen()
    road.chapter(screen, chosen="Lay Them to Rest", title=False)
    x, y, w, h = 26, 16, 232, 224
    at = quest_sheet(screen, x, y, w, h, "Lay Them to Rest", pinned=True)
    at = screen.paragraph(
        x + 14,
        at,
        w - 28,
        "The dead are behaving oddly. They stand in lines, bones stacked neatly by the door, as if someone had been tidying. Someone has.",
    )
    at += 5
    heading(screen, x + 14, at, w - 28, "Tasks")
    task(screen, x + 14, at + 9, w - 28, "compass", "Find the Large Dungeon", 1, 1)
    task(screen, x + 14, at + 35, w - 28, "grave", "Lay its dead to rest", 6, 10)
    at += 73
    heading(screen, x + 14, at, w - 28, "Rewards")
    reward(screen, x + 14, at + 8, "xp", f"{xp(BY_TITLE['Lay Them to Rest'])} XP")
    button(screen, x + w - 90, at + 10, 76, "Claim", "off")
    foot = y + h - 8
    screen.fill(x + 14, foot - 11, w - 28, 1, LINE_LIGHT)
    _way(screen, x + 14, foot, "The Spider Cave", back=True)
    _way(screen, x + w - 14, foot, "The Tower of the Undead", back=False)
    return screen


def _way(screen, x, y, text, back):
    """A step to the quest before or after this one."""
    arrow = dwp.sprite(["..#", ".##", "###", ".##", "..#"], {"#": RUBRIC})
    if back:
        screen.put(arrow, x, y - 5)
        screen.text(x + 6, y, text, SMALL, FAINT)
    else:
        screen.put(arrow[:, ::-1], x - 3, y - 5)
        screen.text(x - 6, y, text, SMALL, FAINT, "rs")


def map_chapter():
    screen = Screen()
    road.chapter(screen)
    return screen


def _overworld_scene(w, h):
    """A chapter's card: morning over the Overworld's hills, in the map's ink."""
    scene = Screen(w, h, "#f3e3b4")
    scene.fill(0, 0, w, h // 2, "#dfe3cc")
    scene.put(land.mountain(56, 40), 8, h - 46)
    scene.put(land.mountain(44, 30), 46, h - 38)
    scene.put(land.raven(), 92, 6)
    scene.put(land.hill(90, 22), 78, h - 20)
    scene.put(land.hill(84, 18), -14, h - 14)
    scene.put(land.fortress(), w - 52, h - 40)
    for i, (x, y) in enumerate(((84, 22), (96, 17), (72, 16), (138, 20), (150, 15), (126, 15))):
        scene.put(land.pine() if i % 2 else land.oak(), x, h - y)
    scene.put(land.house(), 106, h - 19)
    return scene


def _undervault_scene(w, h):
    """The stone realm's cave behind its gate, which nobody has opened yet."""
    scene = Screen(w, h, "#4a463f")
    rock = dwp.ramp("#2a2724", "#3a3632", "#4c4741", "#625b52", "#7c7466")

    def back(c):
        c.polygon(
            [(0, h), (0, 22), (18, 14), (40, 26), (70, 12), (104, 24), (140, 10), (172, 24), (w, 14), (w, h)],
            Along((0, 10), (0, h), [0.55, 0.3]),
        )

    def front(c):
        for x, reach, r in ((10, 20, 6), (30, 12, 5), (54, 26, 7), (122, 16, 5), (150, 28, 8), (176, 14, 5)):
            c.polygon([(x - r, 0), (x + r, 0), (x, reach)], Along((x - r, 0), (x + r, 0), [0.85, 0.35]))
        c.polygon(
            [(0, h), (0, h - 9), *bezier((0, h - 9), (50, h - 18), (110, h - 2), (w, h - 12)), (w, h)],
            Along((0, h - 14), (0, h), [0.75, 0.35]),
        )
        for x, top, r in ((26, h - 26, 7), (w - 34, h - 30, 8)):
            c.polygon(
                [(x - r, h - 6), (x - 2, top), (x + 2, top + 2), (x + r, h - 6)],
                Along((x - r, 0), (x + r, 0), [0.85, 0.35]),
            )

    scene.put(dwp.relief(w, h, back, rock), 0, 0)
    scene.put(dwp.relief(w, h, front, rock, "#1c1a18"), 0, 0)
    gate = dwp.scale(ITEMS["gate"], 2)
    scene.put(gate, w // 2 - 16, h - 40)
    scene.fill(0, 0, w, h, "#241c14", 0.25)
    return scene


def _card(screen, x, y, w, scene, icon, title, levels, done, total, state, note=None):
    """A chapter of the story: its picture, its name and how far the player is."""
    h = 104
    screen.fill(x + 2, y + 3, w, h, "#000000", 0.25)
    screen.fill(x, y, w, h, EDGE)
    screen.fill(x + 1, y + 1, w - 2, h - 2, "#bc8830" if state == "open" else "#7c6c50")
    screen.fill(x + 2, y + 2, w - 4, h - 4, "#fbeec2" if state == "open" else "#dccda2")
    screen.image.paste(scene.image, ((x + 2) * 2, (y + 2) * 2))
    screen.fill(x + 2, y + 60, w - 4, 1, "#7a5430")
    color = INK if state == "open" else FAINT
    screen.put(ITEMS[icon] if state == "open" else road.dim(ITEMS[icon], 0.9), x + 8, y + 66)
    screen.text(x + 29, y + 73, title, HEADING, color)
    screen.text(x + 29, y + 82, levels, SMALL, FAINT)
    if note:
        screen.put(mark("locked"), x + 8, y + 88)
        screen.text(x + 22, y + 96.5, note, SMALL, FAINT)
    else:
        bar(screen, x + 10, y + 91, w - 52, done / total)
        screen.text(x + w - 9, y + 96.5, f"{done} / {total}", SMALL, color, "rs")


def _page_card(screen, x, y, w, icon, title, note, color=FAINT, sign=None):
    screen.fill(x + 1, y + 2, w, 34, "#000000", 0.2)
    screen.fill(x, y, w, 34, "#7a5430")
    screen.fill(x + 1, y + 1, w - 2, 32, "#fbeec2")
    item(screen, ITEMS[icon], x + 5, y + 6)
    screen.text(x + 32, y + 15.5, title, TEXT, INK)
    screen.text(x + 32, y + 25.5, note, SMALL, color)
    if sign:
        screen.put(mark(sign), x + w - 13, y + 2)


def map_overview():
    screen = Screen()
    x, y, w, h = road.X, road.Y, road.W, road.H
    window(screen, x, y, w, h, seed=9)
    screen.text(x + w / 2, 36, "Quests", TITLE, INK, "ms")
    screen.put(rule(170), x + w // 2 - 85, 39)
    heading(screen, 34, 56, 412, "Story")
    for side, at in ((False, 24), (True, 453)):
        arrow = dwp.sprite(["..#", ".##", "###", ".##", "..#"], {"#": LINE})
        screen.put(arrow[:, ::-1] if side else arrow, at, 110)
    card = 200
    _card(
        screen,
        34,
        64,
        card,
        _overworld_scene(card - 4, 58),
        "overworld",
        ARC,
        LEVELS,
        DONE,
        len(QUESTS),
        "open",
    )
    seal = mark("reward")
    screen.put(seal, 34 + card - 15, 68)
    _card(
        screen,
        246,
        64,
        card,
        _undervault_scene(card - 4, 58),
        "undervault",
        "The Weight of Stone",
        "Lv. 6 - 18",
        0,
        15,
        "locked",
        "After The Signet of the Undervault",
    )
    heading(screen, 34, 183, 412, "More Pages")
    at = 34
    for icon, title, note, color, sign, room in (
        ("guide", "Guide", "4 / 4", GREEN, "done", 78),
        ("trials", "Realmforge Trials", "0 / 7", FAINT, None, 112),
        ("merchant", "Lodge Merchant", "Buy and sell", FAINT, None, 104),
        ("builder", "Lodge Builder", "Buy and sell", FAINT, None, 100),
    ):
        _page_card(screen, at, 191, room, icon, title, note, color, sign)
        at += room + 6
    metal(screen, x, y, w, h)
    road.below(screen, 0)
    return screen


def map_shop():
    screen = Screen()
    x, y, w, h = road.X, road.Y, road.W, road.H
    window(screen, x, y, w, h, seed=12)
    middle = x + w // 2
    screen.text(middle, 36, "Lodge Merchant", TITLE, INK, "ms")
    screen.put(rule(170), middle - 85, 39)
    for side in (-1, 1):
        arrow = dwp.sprite(["..#", ".##", "###", ".##", "..#"], {"#": LINE})
        screen.put(arrow if side < 0 else arrow[:, ::-1], middle + side * 98 - 1, 30)
    start = price(screen, 438, 36, PURSE)
    screen.text(start - 2, 36, "You have", SMALL, FAINT, "rs")

    left, room = 34, 204
    at = 58
    at = _shelf(screen, left, at, room, None, (WELCOME,))
    at = _shelf(screen, left, at, room, "Lost and Found", LOST)
    _shelf(screen, left, at, room, "Scrolls", SCROLLS)

    left, room = 252, 186
    heading(screen, left, 56, room, "The Merchant Buys", "You have")
    for i, (icon, name, count, pays, have) in enumerate(SALES[:7]):
        top = 63 + i * 24
        enough = have >= count
        item(screen, ITEMS[icon], left, top, count=count if count > 1 else None)
        screen.text(left + 28, top + 9.5, name, TEXT, INK if enough else FAINT)
        price_from(screen, left + 28, top + 20, pays, INK if enough else FAINT)
        screen.text(left + 138, top + 14, str(have), SMALL, FAINT, "rs")
        button(screen, left + 145, top + 3, 41, "Sell", "ready" if enough else "off", TEXT)
    scrollbar(screen, 443, 63, 166, 0, 7 / len(SALES))
    metal(screen, x, y, w, h)
    road.below(screen, 2)
    return screen


def _shelf(screen, x, y, w, title, rows):
    """Things to buy, one quest a row."""
    if title:
        heading(screen, x, y, w, title)
        y += 7
    else:
        y -= 7
    for icon, name, _count, cost, state in rows:
        locked = state in BY_TITLE
        item(screen, ITEMS[icon], x, y, faded=locked)
        screen.text(x + 28, y + 9.5, name, TEXT, FAINT if locked else INK)
        if locked:
            screen.text(x + 28, y + 19, f"After {state}", SMALL, FAINT)
            screen.put(mark("locked"), x + w - 27, y + 6)
        else:
            ends = price_from(screen, x + 28, y + 20, cost)
            if "left" in state:
                screen.text(ends + 6, y + 20, state, SMALL, FAINT)
            button(screen, x + w - 41, y + 3, 41, "Buy", "ready" if in_hand(cost) else "off", TEXT)
        y += 24
    return y + 12


def map_states():
    """A quest's page in its other states: ready to claim, locked, and a boss quest."""
    w = 232
    screen = Screen(3 * w + 40, 262, "#3a2c1e")
    for i, name in enumerate(("Finished, its reward waiting", "Locked", "A boss quest")):
        screen.text(10 + i * (w + 10) + w / 2, 16, name, HEADING, "#f4e6c0", "ms", "#0c0806")
    h, y = 226, 24
    x = 10
    at = quest_sheet(screen, x, y, w, h, "First Steps", "Strength comes quickly to you")
    at = screen.paragraph(
        x + 14,
        at,
        w - 28,
        "The old gate stones are cracking, and the Lodge needs someone to walk them. First show me that you can look after yourself.",
    )
    at += 5
    heading(screen, x + 14, at, w - 28, "Tasks")
    task(screen, x + 14, at + 9, w - 28, "oblivion", "Cast a Spell", 1, 1)
    task(screen, x + 14, at + 35, w - 28, "experience", "Reach Level 2", 1, 1)
    at += 73
    heading(screen, x + 14, at, w - 28, "Rewards")
    reward(screen, x + 14, at + 8, "backpack", "Backpack")
    reward(screen, x + 112, at + 8, "xp", f"{xp(BY_TITLE['First Steps'])} XP")
    button(screen, x + 56, at + 37, w - 112, "Claim")

    x += w + 10
    at = quest_sheet(screen, x, y, w, h, "The Sealstone", pinned=None)
    screen.put(mark("locked"), x + 9, y + 7)
    screen.text(x + w / 2, at + 2, "Finish this quest first:", TEXT, FAINT, "ms")
    first = road.medal(BY_TITLE["Bricks of Eight Stones"])
    screen.put(first, x + w // 2 - first.shape[1] // 2, at + 6)
    screen.text(x + w / 2, at + 54, "Bricks of Eight Stones", HEADING, RUBRIC, "ms")
    at += 74
    heading(screen, x + 14, at, w - 28, "Tasks")
    task(screen, x + 14, at + 9, w - 28, "sealstone", "Gatewright Sealstone", 0, 1)
    at += 47
    heading(screen, x + 14, at, w - 28, "Rewards")
    reward(screen, x + 14, at + 8, "xp", f"{xp(BY_TITLE['The Sealstone'])} XP", color=FAINT)

    x += w + 10
    at = quest_sheet(screen, x, y, w, h, "The Ominous Chief", pinned=True)
    at = screen.paragraph(
        x + 14,
        at,
        w - 28,
        "He hides among his own mirror images, at the top of his tower, beside a gate that never opened.",
    )
    at += 1
    screen.runs(x + 14, at, (("Recommended level: ", FAINT), ("8", GOLD_TEXT)))
    at = screen.paragraph(
        x + 14, at + 10, w - 28, "Recommended equipment: full diamond armor, a diamond weapon", color=FAINT
    )
    at += 4
    heading(screen, x + 14, at, w - 28, "Tasks")
    task(screen, x + 14, at + 7, w - 28, "tower", "Find the Illusioner Tower", 0, 1)
    task(screen, x + 14, at + 31, w - 28, "chief", "Defeat the Illusioner", 0, 1)
    at += 67
    heading(screen, x + 14, at, w - 28, "Rewards")
    reward(screen, x + 14, at + 7, "xp", f"{xp(BY_TITLE['The Ominous Chief'])} XP")
    reward(screen, x + 112, at + 7, "undervault", "Undervault", small="opens for you")
    return screen


def map_helpers():
    """What opens over the map: all rewards at once, the search, and the name under the mouse."""
    screen = Screen(700, 218, "#3a2c1e")
    for x, name in ((115, "Rewards"), (355, "Search"), (585, "Under the mouse")):
        screen.text(x, 16, name, HEADING, "#f4e6c0", "ms", "#0c0806")

    x, y, w, h = 10, 24, 210, 184
    sheet(screen, x, y, w, h, 15)
    close(screen, x + w - 14, y + 9)
    screen.text(x + w / 2, y + 18, "Rewards Waiting", TITLE, INK, "ms")
    screen.put(rule(w - 50), x + 25, y + 22)
    for i, (icon, title, gives, count) in enumerate(
        (
            ("xp", "The Spider Cave", f"{xp(BY_TITLE['The Spider Cave'])} XP", None),
            ("coin", "Coins", "10 Copper Coins", 10),
            ("steak", "Levels", "8 Steaks", 8),
        )
    ):
        top = y + 36 + i * 36
        item(screen, ITEMS[icon], x + 14, top, count=count, frame="#a87a34")
        screen.text(x + 42, top + 9.5, title, TEXT, INK)
        screen.text(x + 42, top + 19.5, gives, SMALL, FAINT)
        button(screen, x + w - 62, top + 3, 48, "Claim", size=TEXT)
        screen.fill(x + 14, top + 28, w - 28, 1, LINE_LIGHT, 0.6)
    button(screen, x + 45, y + h - 32, w - 90, "Claim All")

    x, w = 236, 236
    sheet(screen, x, y, w, h, 17)
    close(screen, x + w - 14, y + 9)
    screen.text(x + w / 2, y + 18, "Search", TITLE, INK, "ms")
    screen.put(rule(w - 50), x + 25, y + 22)
    screen.fill(x + 14, y + 34, w - 28, 17, "#5c3a14")
    screen.fill(x + 15, y + 35, w - 30, 15, "#fff6d2")
    screen.text(x + 20, y + 46, "undead", TEXT, INK)
    screen.fill(x + 21 + round(width("undead")), y + 37, 1, 11, INK)
    for i, title in enumerate(("The Fortress of the Undead", "The Tower of the Undead")):
        quest = BY_TITLE[title]
        top = y + 59 + i * 28
        item(screen, ITEMS[quest.icon], x + 14, top, faded=quest.state == "locked")
        screen.text(x + 42, top + 9.5, title, TEXT, INK)
        screen.text(x + 42, top + 19.5, ARC, SMALL, FAINT)
        screen.put(mark(quest.state), x + w - 27, top + 6)
    for i, title in enumerate(("More Undeads?", "Even MORE Undeads?")):
        top = y + 115 + i * 28
        item(screen, ITEMS["trials"], x + 14, top)
        screen.text(x + 42, top + 9.5, title, TEXT, INK)
        screen.text(x + 42, top + 19.5, "Realmforge Trials", SMALL, FAINT)

    x, w = 488, 200
    sheet(screen, x, y, w, h, 21)
    tower = BY_TITLE["The Tower of the Undead"]
    road.place(screen, BY_TITLE["Lay Them to Rest"], x + 40, y + 36)
    _tooltip(screen, x + 62, y + 22, ("Lay Them to Rest", "Lay its dead to rest: 6 / 10"), (RUBRIC, FAINT))
    road.place(screen, tower, x + 40, y + 88)
    _tooltip(screen, x + 62, y + 74, (tower.title, "After Lay Them to Rest"), (INK, FAINT))
    road.place(screen, BY_TITLE["The Spider Cave"], x + 40, y + 140)
    _tooltip(screen, x + 62, y + 126, ("The Spider Cave", "Click to see your reward"), (INK, GREEN))
    return screen


def _tooltip(screen, x, y, lines, colors):
    w = round(max(width(lines[0], TEXT), width(lines[1], SMALL))) + 12
    screen.fill(x + 1, y + 2, w, 27, "#000000", 0.25)
    screen.fill(x, y, w, 27, "#5c3a14")
    screen.fill(x + 1, y + 1, w - 2, 25, "#fff4cc")
    screen.text(x + 6, y + 11.5, lines[0], TEXT, colors[0])
    screen.text(x + 6, y + 21.5, lines[1], SMALL, colors[1])


# Direction A: the open book


def open_book(screen=None):
    """The spellbook's own book: the chapters on the left page, the chosen one's quests on the right."""
    screen = screen or Screen()
    x, y = 14, 2
    low = y + 239
    tabs(screen, x + 38, low, [ITEMS["gate_lit"], ITEMS["road_map"], ITEMS["coins_sign"]], 1)
    tabs(screen, x + 452 - 38 - 93, low, [ITEMS["gift"], ITEMS["glass"], ITEMS["gear"]], None, 29, badge={0})
    screen.put(dwp.load(TEXTURES / "gui" / "spellbook_book.png"), x, y)
    left, room = x + 37, 160
    screen.text(left + room / 2, y + 41, "Quests", TITLE, INK, "ms")
    screen.put(rule(140), left + 10, y + 47)
    at = y + 56
    for icon, title, note, state in (
        ("overworld", ARC, f"{LEVELS}   {DONE} / {len(QUESTS)}", "chosen"),
        ("undervault", "The Weight of Stone", "Lv. 6 - 18", "locked"),
        ("guide", "Guide", "4 / 4", "done"),
        ("trials", "Realmforge Trials", "0 / 7", ""),
        ("merchant", "Lodge Merchant", "Buy and sell", ""),
        ("builder", "Lodge Builder", "Buy and sell", ""),
    ):
        if state == "chosen":
            screen.fill(left - 3, at - 2, room + 6, 26, "#a32924")
            screen.fill(left - 2, at - 1, room + 4, 24, "#f2dcae")
        item(screen, ITEMS[icon], left, at, faded=state == "locked")
        color = {"chosen": RUBRIC, "locked": FAINT}.get(state, INK)
        screen.text(left + 28, at + 10, title, HEADING, color)
        screen.text(left + 28, at + 19.5, note, SMALL, FAINT)
        if state in ("locked", "done"):
            screen.put(mark(state), left + room - 12, at + 6)
        at += 27
    left = x + 256
    screen.text(left + room / 2, y + 41, ARC, TITLE, INK, "ms")
    screen.put(rule(140), left + 10, y + 47)
    spots = []
    for i in range(20):
        line, column = divmod(i, 4)
        column = column if line % 2 == 0 else 3 - column
        spots.append((left + 20 + column * 38, y + 69 + line * 33))
    for spot, after, quest in zip(spots, spots[1:], QUESTS[1:], strict=False):
        walked = quest.state != "locked"
        across = spot[1] == after[1]
        a, b = sorted((spot, after))
        color = "#8e2a22" if walked else "#a88a5c"
        screen.fill(a[0], a[1], b[0] - a[0] if across else 2, 2 if across else abs(b[1] - a[1]), color)
    for quest, spot in zip(QUESTS, spots, strict=False):
        road.place(screen, quest, *spot)
    scrollbar(screen, left + 163, y + 56, 158, 0, 20 / 24)
    return screen


# Direction C: the quest log


def quest_log(screen=None):
    """A list and a page side by side, as World of Warcraft's quest log, in the character sheet's frame."""
    screen = screen or Screen()
    x, y, w, h = road.X, road.Y, road.W, road.H
    window(screen, x, y, w, h, seed=21, lines=True)
    left, room = 38, 172
    screen.text(left, 38, ARC, TITLE, INK)
    screen.text(left + room, 38, f"{DONE} / {len(QUESTS)}", SMALL, FAINT, "rs")
    screen.fill(left, 42, room, 1, LINE)
    at, part = 47, None
    for quest in QUESTS[:12]:
        if quest.part != part:
            part = quest.part
            at += 9
            screen.text(left, at, part, TEXT, RUBRIC)
            at += 3
        chosen = quest.title == "Lay Them to Rest"
        if chosen:
            screen.fill(left, at, room, 12, "#8c3700", 0.18)
        if quest.state != "open":
            screen.put(mark(quest.state), left + 2, at)
        color = {"locked": FAINT, "open": INK, "reward": INK}.get(quest.state, GREEN)
        screen.text(left + 17, at + 9.3, quest.title, TEXT, color)
        screen.text(left + room - 4, at + 9.3, str(quest.level), SMALL, FAINT, "rs")
        at += 12
    scrollbar(screen, left + room + 4, 48, 176, 0, 12 / 24)
    screen.fill(224, 34, 1, 190, LINE_LIGHT)
    left, room = 236, 206
    screen.text(left, 38, "Lay Them to Rest", TITLE, INK)
    screen.put(mark("pin"), left + room - 12, 28)
    screen.fill(left, 42, room, 1, LINE)
    at = screen.paragraph(
        left,
        55,
        room,
        "The dead are behaving oddly. They stand in lines, bones stacked neatly by the door, as if someone had been tidying. Someone has.",
    )
    at += 6
    heading(screen, left, at, room, "Tasks")
    task(screen, left, at + 9, room, "compass", "Find the Large Dungeon", 1, 1)
    task(screen, left, at + 35, room, "grave", "Lay its dead to rest", 6, 10)
    at += 74
    heading(screen, left, at, room, "Rewards")
    reward(screen, left, at + 9, "xp", f"{xp(BY_TITLE['Lay Them to Rest'])} XP")
    button(screen, left + room - 80, at + 11, 80, "Claim", "off")
    metal(screen, x, y, w, h)
    road.below(screen, 1)
    return screen


def directions():
    """The three directions of one screen, side by side."""
    gap, top = 14, 24
    board = Screen(3 * WIDTH + 4 * gap, HEIGHT + top + gap, "#1e1812")
    for i, (name, make) in enumerate(
        (
            ("A: the open book", open_book),
            ("B: the Wayfarer's map (recommended)", map_chapter),
            ("C: the quest log", quest_log),
        )
    ):
        x = gap + i * (WIDTH + gap)
        board.image.paste(make().image, (x * 2, top * 2))
        board.text(x + WIDTH / 2, 17, name, TITLE, "#f4e6c0", "ms")
    return board


PICTURES = {
    "1-directions": directions,
    "2-chapters": map_overview,
    "3-chapter": map_chapter,
    "4-quest": map_quest,
    "5-shop": map_shop,
    "6-quest-states": map_states,
    "7-rewards-search-names": map_helpers,
}


def draw(name):
    PICTURES[name]().save(HERE / f"{name}.png")
    return name


if __name__ == "__main__":
    with Pool(4) as pool:
        for done in pool.imap(draw, sys.argv[1:] or PICTURES):
            print(f"{done}.png")
