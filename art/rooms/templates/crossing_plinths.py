"""A round hall where the ways meet, and a plinth between every two of them.

A wide dome without a pillar under it. What one sees is a floor laid in rings, like a place made for two people to stand
in, and around it the plinths, each under the foot of a rib with its own light: room for four who are remembered.
"""

from __future__ import annotations

import itertools

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    disc,
    dome,
    hanging_lantern,
    load,
    path,
    preview,
    ribs,
    rings,
    skirt,
)
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "crossing_plinths"
SIZE = (19, 11, 19)
FLOOR = WAYS.FLOOR
MIDDLE = 9
RADIUS = 8.3
SPRINGING = 5
SIDES = ("south", "west", "east", "north")
"""The doorways, in the order a dungeon gets them."""
ENDS = {"north": (MIDDLE, 0), "south": (MIDDLE, 18), "west": (0, MIDDLE), "east": (18, MIDDLE)}


def template(look: Look, name: str = NAME, doors: int = 4) -> Room:
    """``doors``: 4, or 3 for a hall whose north side is a bare wall."""
    if doors not in (3, 4):
        raise ValueError(f"{name}: the hall has 3 or 4 doorways, not {doors}")
    room = Room(name, SIZE, look=look)
    space = disc((MIDDLE, MIDDLE), RADIUS, FLOOR, 9)
    sides = SIDES[:doors]
    room.carve(space)
    for side in sides:
        x, z = ENDS[side]
        reach = (
            box((7, FLOOR, z), (11, 4, abs(z - 1)))
            if x == MIDDLE
            else box((x, FLOOR, 7), (abs(x - 1), 4, 11))
        )
        room.carve({c for c in reach if 0 < c[0] < 18 and 0 < c[2] < 18})
    WAYS.courses(room, look, (SPRINGING,))
    roof(room, look, space)
    floor(room, look, sides)
    WAYS.doorways(room, look, dict.fromkeys(sides, FLOOR))
    plinths(room, look)
    for x, z in ((MIDDLE, 3), (MIDDLE, 15), (3, MIDDLE), (15, MIDDLE), (MIDDLE, MIDDLE)):
        hanging_lantern(room, (x, 5, z), look.lantern, look.chain, look.ribs.full)
    room.spot("northwest_side", "barrel", (3, FLOOR, 5), "south")
    cameras(room)
    room.cut = 5
    return room


def on_rib(x: float, z: float) -> bool:
    """Eight ribs: along both diagonals, and from over every doorway."""
    dx, dz = abs(x - 9.5), abs(z - 9.5)
    return abs(dx - dz) < 0.6 or min(dx, dz) < 0.6


def roof(room: Room, look: Look, space: set[Pos]) -> None:
    """The dome, its ribs, and the ring at the top they meet in."""
    shell = dome((9.5, 9.5), RADIUS + 0.9, SPRINGING + 0.4, 4.4)
    cells = {c for c in space if c[1] >= SPRINGING}
    under = {c for c in cells if abs(c[0] - MIDDLE) == abs(c[2] - MIDDLE) or MIDDLE in (c[0], c[2])}
    room.sculpt(under, ribs(shell, on_rib, 1), look.ribs, carve=False)
    room.sculpt(cells, shell, look.vault, only="air", carve=False)
    room.skin("ceiling", look.ceiling)
    room.fill(disc((MIDDLE, MIDDLE), 1.5, 9), look.ribs.full)
    room.put((MIDDLE, 9, MIDDLE), look.accent)


def floor(room: Room, look: Look, sides: tuple[str, ...]) -> None:
    pattern = rings(
        (MIDDLE, MIDDLE),
        [
            (0.5, look.accent),
            (2.6, look.floor_alt),
            (3.6, look.floor_border),
            (6.4, look.floor),
            (7.4, look.floor_alt),
        ],
        look.floor_border,
    )
    ways = path([ENDS["south"], (MIDDLE, 13)], 2.2)
    for side in sides[1:]:
        x, z = ENDS[side]
        ways = ways | path([(x, z), ((x + MIDDLE) // 2, (z + MIDDLE) // 2)], 2.2)
    room.skin("floor", look.walked(pattern, ways * 0.6), touched=True)


def plinths(room: Room, look: Look) -> None:
    """One step up all round, a block of the special stone in the middle, and a light over it."""
    for x, z in itertools.product((5, 13), (5, 13)):
        room.put((x, FLOOR, z), look.accent)
        skirt(room, (x, z, x, z), FLOOR, look.trim)
        side = ("north" if z < MIDDLE else "south") + ("west" if x < MIDDLE else "east")
        room.spot(side, "prop", (x, FLOOR + 1, z), "south" if z < MIDDLE else "north")
        hanging_lantern(room, (x, 5, z), look.lantern, look.chain, look.ribs.full)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("arrival", (9.5, eye, 17.0), (9.5, 4.2, 6.0))
    room.camera("plinth", (9.0, eye, 11.5), (5.0, 2.8, 4.5))
    room.camera("dome", (4.2, eye, 11.8), (10.5, 8.2, 8.5))


def build() -> Room:
    return preview(template(QUARTZ))
