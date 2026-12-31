"""A crossing under a small dome: four ways meet in an eight-sided room round a kerb with something on it.

The four doorways take the four long sides; the short ones between them are niches, each under the foot of one of the
dome's ribs, lit by a lantern of its own. The ribs climb to a ring at the top, and from the ring hangs the light over the
middle. What stands there - a well, a brazier, a statue - is the dungeon's, and it is what people remember the crossing by.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    disc,
    dome,
    door_frame,
    hanging_lantern,
    path,
    preview,
    ribs,
    rings,
)
from realmforge_tools.rooms.structure import Pos

NAME = "crossing_dome"
SIZE = (15, 10, 15)
FLOOR = 1
MIDDLE = 7
SPRINGING = 5
CORNERS = ((2, 2), (12, 2), (2, 12), (12, 12))
"""The niches between the doorways."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    space = {c for c in box((1, FLOOR, 1), (13, 8, 13)) if inside(c)}
    room.carve(space)
    walls(room, look)
    roof(room, look, space)
    floor(room, look)
    kerb(room, look)
    for side in ("north", "east", "south", "west"):
        room.doorway(side, FLOOR)
        door_frame(room, side, look.wall_trim, look.accent)
    niches(room, look)
    hanging_lantern(room, (MIDDLE, 6, MIDDLE), look.lantern, look.chain)
    cameras(room)
    room.cut = 5
    return room


def inside(cell: Pos) -> bool:
    """Eight sides: thirteen blocks from door to door, the corners cut off, and in each cut a niche one block deep."""
    dx, dz = abs(cell[0] - MIDDLE), abs(cell[2] - MIDDLE)
    return dx + dz <= 9 or (dx == dz == 5 and cell[1] <= 4)


def walls(room: Room, look: Look) -> None:
    room.skin("wall", look.wall)
    low = {c for c in box((0, FLOOR, 0), (14, FLOOR, 14)) if not room.open(c)}
    band = {c for c in box((0, SPRINGING, 0), (14, SPRINGING, 14)) if not room.open(c)}
    room.fill(low, look.wall_base)
    room.fill(band, look.wall_trim)


def roof(room: Room, look: Look, space: set[Pos]) -> None:
    shell = dome((7.5, 7.5), 7.6, SPRINGING + 0.4, 3.5)
    cells = {c for c in space if c[1] >= SPRINGING}

    def on_rib(x: float, z: float) -> bool:
        return abs(abs(x - 7.5) - abs(z - 7.5)) < 0.6

    diagonal = {c for c in cells if abs(c[0] - MIDDLE) == abs(c[2] - MIDDLE)}
    room.sculpt(diagonal, ribs(shell, on_rib, 1), look.ribs, carve=False)
    room.sculpt(cells, shell, look.vault, only="air", carve=False)
    room.fill({c for c in box((1, 9, 1), (13, 9, 13)) if inside((c[0], 5, c[2]))}, look.ceiling)
    # The ring the ribs meet in, and its boss, which the lantern hangs from.
    ring = disc((MIDDLE, MIDDLE), 1.5, 8) - {(MIDDLE, 8, MIDDLE)}
    room.fill(ring, look.ribs.full)
    room.put((MIDDLE, 8, MIDDLE), look.accent)


def floor(room: Room, look: Look) -> None:
    pattern = rings(
        (MIDDLE, MIDDLE),
        [(0.5, look.accent), (2.3, look.floor_alt), (3.3, look.floor_border), (5.4, look.floor)],
        look.floor_alt,
    )
    ways = path([(MIDDLE, 0), (MIDDLE, 4)], 2.2) | path([(MIDDLE, 14), (MIDDLE, 10)], 2.2)
    ways = ways | path([(0, MIDDLE), (4, MIDDLE)], 2.2) | path([(14, MIDDLE), (10, MIDDLE)], 2.2)
    room.skin("floor", look.walked(pattern, ways * 0.6), touched=True)


def kerb(room: Room, look: Look) -> None:
    """A low ring one steps over, and a plinth in it."""
    for x, y, z in disc((MIDDLE, MIDDLE), 2.3, FLOOR) - disc((MIDDLE, MIDDLE), 1.2, FLOOR):
        room.put((x, y, z), look.trim.slabs())
    room.put((MIDDLE, FLOOR, MIDDLE), look.accent)
    room.spot("middle", "prop", (MIDDLE, FLOOR + 1, MIDDLE), "north")


def niches(room: Room, look: Look) -> None:
    for x, z in CORNERS:
        facing = "south" if z < MIDDLE else "north"
        room.put((x, SPRINGING, z), look.ribs.full)
        hanging_lantern(room, (x, 3, z), look.lantern, look.chain)
        side = ("north" if z < MIDDLE else "south") + ("west" if x < MIDDLE else "east")
        room.spot(side, "prop", (x, FLOOR, z), facing)


def cameras(room: Room) -> None:
    eye = FLOOR + 1.62
    room.camera("niche", (7.0, eye, 9.8), (2.5, 2.2, 13.0))
    room.camera("across", (2.8, eye, 4.2), (12.0, 2.6, 11.0))
    room.camera("dome", (3.5, eye, 11.5), (8.0, 7.5, 6.5))


def build() -> Room:
    return preview(template(QUARTZ))
