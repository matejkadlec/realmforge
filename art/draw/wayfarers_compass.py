"""The Wayfarer's Compass, 16 x 16, once per step of its hand's turn (RLM-319; Matěj's picks of 2027-01-01 and -02).

A wooden bowl with a golden rim, seen from above at a slant as a compass lies in a hand, so it is no clock; the wood
and the ember hand tell it from vanilla's compasses. The hand is two pixels thick and glows only towards the end that
points, so the direction is clear at the item's real size. The case is 14 x 12, as big as vanilla's compass, with free
space all around (RLM-1046); its even width puts its middle between two pixels and keeps the hand centred. ``_00``
points straight up and the others follow clockwise, 32 to a turn, which the item model definition picks between as
vanilla's compass does (``generate/items.py``).

    uv run rf art draw wayfarers_compass
"""

import math

import dwp
import numpy as np
from dwp import Along

from realmforge_tools.art.draw import ramp
from realmforge_tools.schema.item import needle_frames

SIZE = 16
GOLD, WOOD, EMBER = ramp("icon gold"), ramp("icon wood"), ramp("icon fire")[2:]
EDGE = "#0e0808"  # the palette's "icon edge"
# The bowl's first column and the one after its last, its dark outline aside.
LEFT, RIGHT = 2, 14
# By the distance from the middle line, 0 for the column next to it: the rim's first row and its last one.
TOP, FRONT = (3, 3, 3, 4, 4, 5), (10, 10, 10, 9, 9, 8)
# The face's rows, and how many columns each has on either side of the middle line.
FACE = {4: 3, 5: 5, 6: 5, 7: 5, 8: 5, 9: 3}
# The tone of the gold by column, lit from the left, and how much darker each row of the wooden wall is than it.
LIGHT, WALL = (4, 5, 5, 4, 4, 4, 3, 3, 3, 2, 2, 1), (2, 1)
GLINT = ((5, 3), (6, 3))
# The hand turns about this point; the face is seen at a slant, so up and down are shorter than sideways.
MIDDLE, SLANT = (8, 6.8), 0.7
# How far the hand reaches from the middle, before and behind it, and how wide it is.
POINT, START, TAIL, WIDTH = 4.1, -0.9, -2.5, 2.1


def put(picture, x, y, colour):
    picture[y, x] = (*dwp.rgb(colour), 255)


def case():
    """The bowl: the golden rim, the two rows of wall under its front, and the face sunk into it."""
    picture = dwp.blank(SIZE, SIZE)
    for x in range(LEFT, RIGHT):
        d, light = column(x), LIGHT[x - LEFT]
        for y in range(TOP[d], FRONT[d] + 1):
            tone = light
            if y == FRONT[d]:
                tone = min(5, light + (x < 11))
            elif d < 5:
                tone = max(2, light - 1)
            put(picture, x, y, GOLD[5 if (x, y) in GLINT else tone])
        for row, darker in enumerate(WALL, FRONT[d] + 1):
            put(picture, x, row, WOOD[min(4, max(0, light - darker))])
    for y, reach in FACE.items():
        for x in range(8 - reach, 8 + reach):
            sunk = column(x) >= FACE.get(y - 1, 0)
            put(picture, x, y, WOOD[1 if sunk else 0])
    return dwp.outline(picture, EDGE)


def column(x):
    """How far a column is from the middle line."""
    return x - 8 if x >= 8 else 7 - x


def hand(turn):
    """The hand, ``turn`` of a full turn clockwise from straight up: an ember before the middle, dull wood behind."""
    angle = 2 * math.pi * turn

    def at(along):
        return MIDDLE[0] + along * math.sin(angle), MIDDLE[1] - along * math.cos(angle) * SLANT

    def strip(first, last, width, tones, colours):
        (x0, y0), (x1, y1) = at(first), at(last)
        size = math.hypot(x1 - x0, y1 - y0)
        u, v = (y0 - y1) / size * width / 2, (x1 - x0) / size * width / 2
        corners = [(x0 + u, y0 + v), (x1 + u, y1 + v), (x1 - u, y1 - v), (x0 - u, y0 - v)]
        light = Along(at(first), at(last), tones)
        return dwp.relief(SIZE, SIZE, lambda c: c.polygon(corners, light), colours, cover=0.5)

    behind = strip(TAIL, 0, 2, [0.5, 0.5], np.array([dwp.rgb(WOOD[2])] * 2))
    return dwp.paste(behind, strip(START, POINT, WIDTH, [0, 0.45, 1], np.array([dwp.rgb(c) for c in EMBER])))


def draw():
    empty = case()
    frames = needle_frames("wayfarers_compass")
    return {f"item/{name}": dwp.paste(empty, hand(step / len(frames))) for step, name in enumerate(frames)}
