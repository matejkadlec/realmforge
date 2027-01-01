"""A bend round one thick corner pier: a blind corner.

The passage keeps its width through the turn. Its outer wall is a quarter of a circle, so the way reads as one curve and
not as two corridors that meet; the pier on the inside is as thick as three men and hides the other doorway until one
is halfway round. A lantern stands in a hole in its edge, and another light hangs over the niche everybody looks into.
"""

from __future__ import annotations

import math

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    rings,
)
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "bend_round"
SIZE = (11, 7, 11)
FLOOR = WAYS.FLOOR
TURN = (10.5, 10.5)
"""The middle of the curve, in the corner between the two doorways."""
INNER, OUTER = 2.9, 8.9
"""From the turn to the pier's face and to the outer wall."""
LAMP = (8, FLOOR + 1, 8)
"""The hole in the corner of the pier where a lantern stands, seen from both ways."""
RIBS = (18, 45, 72)
"""Degrees, from the south doorway to the east one."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    space = {c for c in box((1, FLOOR, 1), (9, 5, 9)) if INNER < distance(c) < OUTER or in_niche(c)}
    room.carve(space)
    WAYS.courses(room, look, (4,))
    pier = {c for c in box((7, FLOOR, 7), (10, 5, 10)) if distance(c) <= INNER}
    room.fill(pier, look.pillar.full)
    room.fill({c for c in pier if c[1] == FLOOR}, look.trim.full)
    room.put(LAMP, look.lantern)
    vault(room, look, space)
    floor(room, look)
    WAYS.doorways(room, look, {"south": FLOOR, "east": FLOOR})
    hanging_lantern(room, (4, 4, 4), look.lantern, look.chain)
    for at in ((3, 4, 8), (8, 4, 3)):
        hanging_lantern(room, at, look.lantern, look.chain)
    room.spot("niche", "prop", (2, FLOOR, 2), "south")
    room.spot("outer_wall", "barrel", (2, FLOOR, 7), "east")
    cameras(room)
    room.cut = 4
    return room


def distance(cell: Pos) -> float:
    return math.dist((cell[0] + 0.5, cell[2] + 0.5), TURN)


def in_niche(cell: Pos) -> bool:
    """A niche behind the curve where the turn is sharpest, as high as a man."""
    return cell in box((2, FLOOR, 2), (4, 3, 4))


def vault(room: Room, look: Look, space: set[Pos]) -> None:
    middle, half = (INNER + OUTER) / 2, (OUTER - INNER) / 2
    curve = arch(half, 2.3)

    def height(x: float, z: float) -> float:
        return curve(math.dist((x, z), TURN) - middle)

    def on_rib(x: int, z: int) -> bool:
        dx, dz = TURN[0] - x - 0.5, TURN[1] - z - 0.5
        return any(abs(dx * math.sin(math.radians(a)) - dz * math.cos(math.radians(a))) < 0.5 for a in RIBS)

    cells = {c for c in space if c[1] >= 3 and not in_niche(c) and room.open(c)}
    ribs = {c for c in cells if on_rib(c[0], c[2])}
    room.sculpt(ribs, lambda x, y, z: y > 2.7 + height(x, z), look.ribs, carve=False)
    room.sculpt(cells - ribs, lambda x, y, z: y > 3.6 + height(x, z), look.vault, carve=False)
    room.fill({(x, 6, z) for x, _, z in space}, look.ceiling)


def floor(room: Room, look: Look) -> None:
    bands = [(3.9, look.floor_border), (5.0, look.floor_alt), (6.6, look.floor), (7.7, look.floor_alt)]
    pattern = rings((TURN[0] - 0.5, TURN[1] - 0.5), bands, look.floor_border)
    way = path([(5, 10), (5.5, 7.5), (7.5, 5.5), (10, 5)], 2.0) * 0.65
    room.skin("floor", look.walked(pattern, way), touched=True)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("turn", (5.5, eye, 9.6), (4.2, 2.6, 2.0))
    room.camera("pier", (3.6, eye, 3.6), (9.0, 2.2, 9.0))
    room.camera("other-way", (9.6, eye, 5.5), (2.0, 2.6, 4.6))


def build() -> Room:
    return preview(template(QUARTZ))
