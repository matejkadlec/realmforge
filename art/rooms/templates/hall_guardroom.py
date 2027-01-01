"""A small guardroom, low under its beams: no place to stand back.

Four posts carry the ceiling round the middle of the room, and the guards' racks and their long table close the sides
between them like a pinwheel. So every way in leads past the end of a rack into the same few steps of floor, and the lane
round the outside is the only other place to be.
"""

from __future__ import annotations

import itertools

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    ring,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "hall_guardroom"
SIZE = (15, 8, 15)
FLOOR = WAYS.FLOOR
MIDDLE = 7
POSTS = (4, 10)
"""The posts' lines, both ways."""
BEAM = 5
SIDES = ("north", "south", "west")
RACKS = (((4, 5), (4, 6)), ((9, 4), (8, 4)), ((10, 9), (10, 8)), ((5, 10), (6, 10)))
"""The two cells of each rack, the one at its post first: each turns the same way round the middle."""


def template(look: Look, name: str = NAME, doors: int = 3) -> Room:
    """``doors``: 2 (north and south) or 3 (and west); the table stands towards the east, which has none."""
    if doors not in (2, 3):
        raise ValueError(f"{name}: a guardroom has 2 or 3 doorways, not {doors}")
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (13, 6, 13)))
    WAYS.courses(room, look, (BEAM,))
    ceiling(room, look)
    floor(room, look, SIDES[:doors])
    for x, z in itertools.product(POSTS, POSTS):
        room.put((x, FLOOR, z), look.trim.full)
        room.fill(box((x, FLOOR + 1, z), (x, BEAM - 1, z)), look.pillar.full)
    for near, far in RACKS:
        rack(room, look, near, far)
    table(room, look)
    WAYS.doorways(room, look, dict.fromkeys(SIDES[:doors], FLOOR))
    for x, z in ((2, 2), (12, 2), (2, 12), (12, 12)):
        hanging_lantern(room, (x, 3, z), look.lantern, look.chain)
    hanging_lantern(room, (MIDDLE, 4, MIDDLE), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 4
    return room


def ceiling(room: Room, look: Look) -> None:
    """Two beams from wall to wall on the posts, braced, and flat arches between them."""
    edges = (1.0, *(z + 0.5 for z in POSTS), 14.0)
    beam = look.ribs.laid("x")
    for z in POSTS:
        room.fill(box((1, BEAM, z), (13, BEAM, z)), beam.full)
        room.put((1, BEAM - 1, z), look.ribs.stair("west", "top"))
        room.put((13, BEAM - 1, z), look.ribs.stair("east", "top"))
        for x, towards in ((3, "east"), (5, "west"), (9, "east"), (11, "west")):
            room.put((x, BEAM - 1, z), look.ribs.stair(towards, "top"))
    cells = {c for c in box((1, BEAM, 1), (13, 6, 13)) if room.open(c)}
    room.sculpt(cells, lambda x, y, z: y > BEAM + 0.1 + WAYS.bays(edges, 1.7, z), look.vault, carve=False)
    room.fill(box((1, 7, 1), (13, 7, 13)), look.ceiling)


def floor(room: Room, look: Look, doors: tuple[str, ...]) -> None:
    field = tiles(["fs", "sf"], {"f": look.floor, "s": look.floor_alt})
    ends = {"north": (MIDDLE, 0), "south": (MIDDLE, 14), "west": (0, MIDDLE)}
    worn = path([(MIDDLE, MIDDLE), (MIDDLE, MIDDLE)], 2.4)
    for side in doors:
        worn = worn | path([ends[side], (MIDDLE, MIDDLE)], 1.8)
    room.fill(box((1, 0, 1), (13, 0, 13)), look.walked(field, worn * 0.6))
    room.fill(ring((POSTS[0], 0, POSTS[0]), (POSTS[1], 0, POSTS[1])), look.floor_border)


def rack(room: Room, look: Look, near: tuple[int, int], far: tuple[int, int]) -> None:
    """A rack for spears, as high as a man: a foot, rods to lean them on and a rail over them, held by a post."""
    for x, z in (near, far):
        room.put((x, FLOOR, z), look.trim.full)
        room.put((x, FLOOR + 1, z), look.bars)
        room.put((x, FLOOR + 2, z), look.trim.slabs())


def table(room: Room, look: Look) -> None:
    """The guards' table, which closes the east side, and their stools behind it."""
    for z in (5, 6, 7):
        room.put((10, FLOOR, z), look.trim.slabs("top") if z == 6 else look.trim.full)
    room.put((11, FLOOR, 5), look.trim.slabs())


def spots(room: Room) -> None:
    room.spot("middle", "spawner", (MIDDLE, FLOOR, MIDDLE))
    room.spot("behind_the_table", "spawner", (12, FLOOR, MIDDLE))
    room.spot("northeast", "chest", (13, FLOOR, 2), "west")
    room.spot("southwest", "chest", (1, FLOOR, 12), "east")
    room.spot("south_wall", "barrel", (12, FLOOR, 13), "north")
    room.spot("north_wall", "barrel", (2, FLOOR, 1), "south")
    room.spot("northwest", "prop", (1, FLOOR, 1), "south")
    room.spot("southeast", "prop", (13, FLOOR, 13), "north")
    room.spot("table", "prop", (10, FLOOR + 1, 7), "west")


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("way-in", (7.5, eye, 13.2), (7.2, 1.8, 2.0))
    room.camera("table", (6.2, eye, 8.6), (12.0, 1.6, 5.6))
    room.camera("lane", (2.0, eye, 12.6), (3.4, 2.0, 2.0))


def build() -> Room:
    return preview(template(QUARTZ))
