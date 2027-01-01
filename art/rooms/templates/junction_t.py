"""A T: the stem comes in from the south, and opposite it a guard sat in his niche and saw all three ways.

The long way runs east and west under one tunnel; the stem's tunnel cuts into it, so whoever walks the long way sees the
branch's doorway beside them under an arch of its own, and nobody passes it by. Both long walls stay plain at their ends.
"""

from __future__ import annotations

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
    tiles,
)

WAYS = load("templates/_ways")
NAME = "junction_t"
SIZE = (13, 7, 11)
FLOOR = WAYS.FLOOR
STEM = 6
WAY = 5
"""The middle lines of the two tunnels, by x and by z."""
RIBS = (3, 9)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 3), (11, 5, 7)) | box((4, FLOOR, 8), (8, 5, 9)))
    room.carve(box((5, FLOOR, 1), (7, 4, 2)))
    WAYS.courses(room, look, (4,))
    for x in RIBS:
        room.fill(box((x, FLOOR, 2), (x, 4, 2)) | box((x, FLOOR, 8), (x, 4, 8)), look.pillar.full)
    vault(room, look)
    niche(room, look)
    floor(room, look)
    WAYS.doorways(room, look, {"west": FLOOR, "east": FLOOR, "south": FLOOR})
    for x, z in ((2, WAY), (10, WAY), (STEM, WAY + 1)):
        hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    room.spot("niche", "prop", (7, FLOOR, 1), "south")
    room.spot("north_wall", "prop", (4, FLOOR, 3), "south")
    cameras(room)
    room.cut = 4
    return room


def vault(room: Room, look: Look) -> None:
    curve = arch(2.5, 2.3)

    def height(x: float, z: float) -> float:
        return max(curve(z - WAY - 0.5), curve(x - STEM - 0.5) if z > WAY + 0.5 else 0.0)

    cells = {c for c in box((1, 3, 3), (11, 5, 9)) if room.open(c)}
    along = {c for c in cells if c[0] in RIBS and c[2] <= 7}
    across = {c for c in cells if c[2] == 8}
    for beams, axis in ((along, "z"), (across, "x")):
        room.sculpt(beams, lambda x, y, z: y > 2.7 + height(x, z), look.ribs.laid(axis), carve=False)
    room.sculpt(cells - along - across, lambda x, y, z: y > 3.6 + height(x, z), look.vault, carve=False)
    room.fill(box((1, 6, 3), (11, 6, 9)), look.ceiling)


def niche(room: Room, look: Look) -> None:
    """Two blocks deep under an arch, with the guard's bench along its back."""
    for x, side in ((5, "west"), (7, "east")):
        room.fill([(x, 4, z) for z in (1, 2)], look.pillar.stair(side, "top"))
    for x in (4, 8):
        room.fill(box((x, FLOOR, 2), (x, 4, 2)), look.pillar.full)
    for x in (5, 6):
        room.put((x, FLOOR, 1), look.trim.stair("north"))


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt})
    ways = path([(0, WAY), (12, WAY)], 1.9) | path([(STEM, WAY), (STEM, 10)], 1.9)
    room.skin("floor", look.walked(field, ways * 0.6), touched=True)
    for x in RIBS:
        room.fill(box((x, 0, 3), (x, 0, 7)), look.floor_border)
    room.fill(box((4, 0, 8), (8, 0, 8)) | box((5, 0, 2), (7, 0, 2)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("stem", (6.5, eye, 9.8), (6.5, 2.4, 1.0))
    room.camera("branch", (1.4, eye, 4.6), (7.5, 2.4, 9.0))
    room.camera("along", (11.6, eye, 6.2), (2.0, 2.4, 3.4))


def build() -> Room:
    return preview(template(QUARTZ))
