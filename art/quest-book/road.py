"""Direction B's map: chapter 1's quests as stops on a road through the Overworld (RLM-991)."""

import math
from itertools import pairwise

import dwp
import land
from dwp import Along, Around, bezier
from kit import (
    EDGE,
    FAINT,
    GOLD,
    GREENS,
    INK,
    LINE,
    RUBRIC,
    SMALL,
    TITLE,
    dim,
    mark,
    metal,
    rule,
    tabs,
    width,
    window,
)
from quests import ARC, DONE, LEVELS, OPTIONAL, QUESTS
from sprites import all_items

X, Y, W, H = 12, 6, 456, 238  # the window
PLACES = (
    *((54, 92), (100, 84), (146, 92), (194, 84), (246, 92), (300, 86), (352, 92), (408, 104)),
    *((416, 150), (366, 158), (314, 150), (262, 158), (212, 150), (160, 158), (110, 150), (58, 160)),
    *((62, 210), (116, 217), (170, 209), (222, 216), (270, 209), (318, 216), (372, 207), (426, 212)),
)
ASIDE = ((202, 182), (230, 185), (344, 180))  # the optional quests
IRON = dwp.ramp("#15161a", "#2a2c32", "#454850", "#666a72", "#8c9098")
SIZES = {"small": 20, "standard": 24, "main": 26, "finale": 32}
RINGS = {"done": GREENS, "reward": GOLD, "open": GOLD, "locked": IRON}


def medal(quest, chosen=False):
    """A quest on the map: its item in a ring. The ring tells the state, as FTB Quests' outline does, the size and the
    points around it the type."""
    size = SIZES[quest.type]
    room = size + 14
    middle = room / 2
    ring = RINGS[quest.state]
    bright = quest.state != "locked"

    def halo(c):
        c.circle(middle, middle, size / 2 + 5, Around(middle, middle, size / 2 + 5, [0.9, 0.9, 0.6]))

    def points(c):
        count = 8 if quest.type == "finale" else 4
        for i in range(count):
            with c.moved(middle, middle, turn=i * 360 / count):
                reach = size / 2 + (4 if i % 2 == 0 or count == 4 else 2.4)
                c.polygon(
                    [(-3, -size / 2 + 2), (0, -reach), (3, -size / 2 + 2)],
                    0.8 if i * 360 / count in (0, 270, 315, 225) else 0.45,
                )

    def band(c):
        c.circle(
            middle,
            middle,
            size / 2,
            Along(
                (middle - size / 3, middle - size / 3),
                (middle + size / 3, middle + size / 3),
                [0.95, 0.66, 0.34],
            ),
        )

    def field(c):
        tones = [0.75, 0.45] if bright else [0.3, 0.15]
        c.circle(middle, middle, size / 2 - 2.2, Around(middle - 2, middle - 3, size / 2, tones))

    picture = dwp.blank(room, room)
    if quest.state in ("open", "reward") or chosen:
        glow = dwp.relief(room, room, halo, dwp.ramp("#fff2b8", "#ffd860"))
        glow[..., 3] = glow[..., 3] * (0.62 if quest.state != "locked" else 0.4)
        picture = dwp.paste(picture, glow)
    if quest.type in ("main", "finale"):
        picture = dwp.paste(picture, dwp.relief(room, room, points, ring, EDGE))
    picture = dwp.paste(picture, dwp.relief(room, room, band, ring, EDGE))
    ground = dwp.ramp("#2c1a10", "#4a2e1a", "#6b4726", "#8a6034")
    picture = dwp.paste(picture, dwp.relief(room, room, field, ground, "#1a0f08"))
    icon = all_items()[quest.icon]
    at = round(middle - 8)
    return dwp.paste(picture, icon if bright else dim(icon, 0.6), at, at)


def place(screen, quest, x, y, chosen=False):
    picture = medal(quest, chosen)
    half = picture.shape[0] // 2
    screen.put(picture, x - half, y - half)
    sign = {"done": "done", "reward": "reward", "locked": "locked"}.get(quest.state)
    if sign:
        reach = SIZES[quest.type] // 2
        screen.put(mark(sign), x + reach - 9, y + reach - 9 if sign != "reward" else y - reach - 1)


def _legs(places, middle):
    """The road from quest to quest, each leg a soft curve."""
    for i, (a, b) in enumerate(pairwise(places)):
        if abs(a[0] - b[0]) < 20:  # the road turns at the map's edge
            out = 22 if a[0] > middle else -22
            yield [a, *bezier(a, (a[0] + out, a[1] + 14), (b[0] + out, b[1] - 14), b)]
        else:
            bend = 7 if i % 2 else -7
            third = (b[0] - a[0]) / 3
            yield [a, *bezier(a, (a[0] + third, a[1] + bend), (b[0] - third, b[1] + bend), b)]


def _steps(line, gap):
    """Points at even distances along a line."""
    left = gap
    out = []
    for (x0, y0), (x1, y1) in pairwise(line):
        length = math.hypot(x1 - x0, y1 - y0)
        at = left
        while at <= length:
            out.append((x0 + (x1 - x0) * at / length, y0 + (y1 - y0) * at / length))
            at += gap
        left = at - length
    return out


def road(screen, places=PLACES, aside=ASIDE):
    legs = list(zip(_legs(places, screen.w / 2), QUESTS[1:], strict=True))
    walked = [line for line, quest in legs if quest.state != "locked"]
    ahead = [line for line, quest in legs if quest.state == "locked"]
    at = {quest.title: spot for quest, spot in zip(QUESTS, places, strict=True)}

    def red(c):
        for line in walked:
            c.line(line, 2.2, 0.5)

    def dashes(c):
        for line in ahead:
            for x, y in _steps(line, 5):
                c.circle(x, y, 1, 0.5)

    def side(c):
        for start, end in (
            (at["Bad Omen"], aside[0]),
            (aside[0], aside[1]),
            (at["Raise the Gate"], aside[2]),
        ):
            for x, y in _steps([start, end], 4):
                c.circle(x, y, 0.8, 0.5)

    def light(c):
        for line in walked:
            c.line(line, 4.6, 0.5)

    for draw, color, strength in (
        (light, "#f6e6b4", 0.8),
        (red, "#8e2a22", 1),
        (dashes, "#7a5a38", 1),
        (side, "#9a7a50", 1),
    ):
        screen.put(dwp.relief(screen.w, screen.h, draw, dwp.ramp(color), cover=0.4, detail=4), 0, 0, strength)


def country(screen):
    """The Overworld behind the road, each place above the quest that leads there."""
    pale = 0.85
    at = screen.put
    water = [(66, 64), (70, 90), (54, 118), (92, 120), (130, 122), (168, 104), (206, 118)]
    water += [(240, 130), (232, 150), (246, 176), (256, 196), (232, 210), (244, 236)]
    land.river(screen, water, 0.6)
    land.grasses(screen, 26, 66, 420, 156, 46)
    at(land.mountain(), 28, 36, pale)
    at(land.mountain(30, 22), 60, 44, pale)
    at(land.hill(), 104, 58, pale)
    at(land.raven(), 84, 56, pale)
    at(land.crypt(), 246 - 14, 52, pale)
    at(land.fortress(), 300 - 14, 46, pale)
    at(land.cave(), 352 - 18, 55, pale)
    at(land.dungeon(), 386, 74, pale)
    at(land.tall_tower(), 426, 98, pale)
    at(land.hideout(), 366 - 30, 125, pale)
    at(land.maze(), 314 - 20, 118, pale)
    at(land.outpost(), 262 - 4, 117, pale)
    for x, y in ((284, 130), (275, 136), (332, 116), (340, 120), (298, 110), (318, 108)):
        at(land.oak(), x, y, pale)
    for i, (x, y) in enumerate(((168, 126), (132, 124), (146, 136), (76, 128), (40, 130), (92, 120))):
        at(land.house(i % 2 == 1), x, y, pale)
    at(land.hill(26, 11), 184, 128, pale)
    at(land.fort(), 92, 180, pale)
    at(land.hall(), 144, 168, pale)
    at(land.frame(), 306, 180, pale)
    at(land.mountain(34, 24), 262, 180, pale)
    at(land.tall_tower(land.DUSK, True), 384, 160, pale)
    for x, y in (
        (30, 182),
        (40, 188),
        (72, 184),
        (82, 190),
        (28, 210),
        (200, 190),
        (246, 186),
        (410, 178),
        (420, 182),
        (434, 176),
        (444, 190),
        (200, 64),
        (210, 58),
        (188, 62),
        (172, 66),
        (160, 60),
    ):
        at(land.pine(), x, y, pale)


def header(screen, title=ARC, levels=LEVELS):
    middle = X + W // 2
    screen.text(middle, 36, title, TITLE, INK, "ms")
    screen.put(rule(170), middle - 85, 39)
    screen.text(middle, 52.5, f"{levels}    {DONE} of {len(QUESTS)} quests", SMALL, FAINT, "ms")
    for side, x in ((-1, middle - 98), (1, middle + 98)):
        arrow = dwp.sprite(["..#", ".##", "###", ".##", "..#"], {"#": LINE})
        screen.put(arrow if side < 0 else arrow[:, ::-1], x - 1, 30)


def label(screen, x, y, text, color=INK, size=SMALL):
    """A name on a slip of paper under a quest."""
    w = round(width(text, size)) + 8
    left = round(x - w / 2)
    screen.fill(left + 1, y + 1, w, 11, "#000000", 0.2)
    screen.fill(left, y, w, 11, LINE)
    screen.fill(left + 1, y + 1, w - 2, 9, "#fff4cc")
    screen.text(x, y + 8.2, text, size, color, "ms")


def below(screen, chosen=1):
    """The book's tabs under the window, the spellbook's: three pages on the left, its tools on the right."""
    items = all_items()
    low = Y + H
    tabs(screen, X + 38, low, [items["gate_lit"], items["road_map"], items["coins_sign"]], chosen)
    tabs(screen, X + W - 38 - 93, low, [items["gift"], items["glass"], items["gear"]], None, 29, badge={0})


def chapter(screen, chosen=None, title=True):
    """The whole screen; without its title where a quest's page lies over half of it."""
    window(screen, X, Y, W, H, seed=4)
    country(screen)
    road(screen)
    for quest, at in zip((*QUESTS, *OPTIONAL), (*PLACES, *ASIDE), strict=True):
        place(screen, quest, *at, chosen=quest.title == chosen)
    if title:
        header(screen)
    label(screen, 352, 107, "The Spider Cave")
    label(screen, 400, 119, "Lay Them to Rest", RUBRIC)
    metal(screen, X, Y, W, H)
    below(screen)
