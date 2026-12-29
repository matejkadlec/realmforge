"""The character sheet's help icon, 11 x 11: a question mark on a round stone button (RLM-626).

It stands after "Human Frost Mage" on the sheet's identity line, and hovering it tells what the race and the class are
and give. ``help_hover`` is the same button while the mouse is on it, a step brighter. The mark is set pixel by pixel:
a letter of seven rows has no room for a drawn curve.

    uv run rf art draw sheet_icons
"""

import dwp
from dwp import Along

from realmforge_tools.art.draw import ramp

SIZE = 11
STONE, GOLD = ramp("stone"), ramp("gold")
MARK = (
    ".###.",
    "##.##",
    "...##",
    "..##.",
    "..#..",
    ".....",
    "..#..",
)
MARK_LEFT, MARK_TOP = 3, 2


def button(tones, mark, edge):
    """A round button lit from the upper left, with the mark on it."""
    light = Along((2, 2), (9, 9), tones)
    icon = dwp.relief(SIZE, SIZE, lambda c: c.circle(SIZE / 2, SIZE / 2, SIZE / 2 - 1, light), STONE, edge)
    for y, row in enumerate(MARK):
        for x, pixel in enumerate(row):
            if pixel == "#":
                icon[MARK_TOP + y, MARK_LEFT + x] = (*mark, 255)
    return icon


def draw():
    return {
        "gui/help": button([0.62, 0.4, 0.2], GOLD[4], STONE[5]),
        "gui/help_hover": button([0.8, 0.58, 0.36], GOLD[5], GOLD[4]),
    }
