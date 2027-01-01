"""The Wayfarer's Compass, 16 x 16, once per step of its needle's turn (RLM-319).

A round golden case with a dark blue face, and a needle that is bright teal where it points and dull grey behind: it
is no vanilla compass at a glance, and which end points is clear at the item's real size. ``_00`` points straight up
and the others follow clockwise, 32 to a turn, which the item model definition picks between as vanilla's compass does
(``generate/items.py``).

    uv run rf art draw wayfarers_compass
"""

import math

import dwp
from dwp import Along, Around

from realmforge_tools.art.draw import ramp
from realmforge_tools.schema.item import needle_frames

SIZE = 16
MIDDLE = SIZE / 2
GOLD, FACE, TEAL, STONE = ramp("gold"), ramp("slate"), ramp("teal"), ramp("stone")
EDGE = "#0e0808"  # the palette's "icon edge"
# How far the needle reaches from the middle, before and behind it, and how wide it is.
POINT, TAIL, WIDTH = 4.0, 2.8, 1.7


def case():
    """The case: a golden rim lit from the upper left, and the face sunk into it."""

    def rim(c):
        c.circle(MIDDLE, MIDDLE, 6.9, Along((3, 2), (13, 14), [1, 0.62, 0.22]))

    def face(c):
        c.circle(MIDDLE, MIDDLE, 5.1, Around(9.5, 10, 7, [0.3, 0.12, 0]))

    return dwp.paste(dwp.relief(SIZE, SIZE, rim, GOLD, EDGE), dwp.relief(SIZE, SIZE, face, FACE))


def needle(turn):
    """The needle, ``turn`` of a full turn clockwise from straight up."""
    angle = 2 * math.pi * turn

    def at(along):
        return MIDDLE + along * math.sin(angle), MIDDLE - along * math.cos(angle)

    def half(reach, tones):
        return lambda c: c.line([at(0), at(reach)], WIDTH, Along(at(0), at(reach), tones))

    behind = dwp.relief(SIZE, SIZE, half(-TAIL, [0.5, 0.5]), STONE, cover=0.4)
    before = dwp.relief(SIZE, SIZE, half(POINT, [0.62, 1]), TEAL, cover=0.4)
    return dwp.paste(behind, before)


def draw():
    empty = case()
    frames = needle_frames("wayfarers_compass")
    return {f"item/{name}": dwp.paste(empty, needle(step / len(frames))) for step, name in enumerate(frames)}
