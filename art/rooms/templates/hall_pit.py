"""A walk round a sunken yard: one fights downhill from it, or is fought from above.

The walk is four wide and runs under a vault of its own, the yard lies three blocks lower under the one wide dome. Both
doorways open onto the walk, beside each other, and the corner across from them is the farthest one gets from either. Two
flights lead down, on opposite sides, so nobody in the yard is cornered, and the railing is open in the middle of each
side for those who would rather jump.
"""

from __future__ import annotations

import itertools
import math

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    dome,
    hanging_lantern,
    load,
    path,
    preview,
    ring,
    rings,
    skirt,
    tiles,
)
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "hall_pit"
SIZE = (23, 11, 23)
YARD, WALK = 1, 4
"""A player's feet in the yard and on the walk round it."""
MIDDLE = 11
CENTRE = (MIDDLE + 0.5, MIDDLE + 0.5)
HALF = 6
"""From the yard's middle to its walls."""
CORNERS = (5, 17)
"""The piers' lines, both ways: a pier stands in each corner that is cut off the yard."""
CAPITAL = 7
NICHE = range(10, 13)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, WALK, 1), (21, 9, 21)))
    room.carve(yard())
    for at in NICHE:
        room.carve(box((2, YARD, at), (4, 2, at)) | box((at, YARD, 2), (at, 2, 4)))
    WAYS.courses(room, look, (CAPITAL + 1,))
    vaults(room, look)
    for x, z in itertools.product(CORNERS, CORNERS):
        room.put((x, WALK, z), look.trim.full)
        room.fill(box((x, WALK + 1, z), (x, CAPITAL - 1, z)), look.pillar.full)
        room.put((x, CAPITAL, z), look.trim.full)
    responds(room, look)
    floor(room, look)
    edge(room, look)
    WAYS.flight(room, look, (0, YARD, 15), "south", 3, range(7, 10))
    WAYS.flight(room, look, (0, YARD, 7), "north", 3, range(13, 16))
    for at in NICHE:
        room.fill([(4, y, at) for y in (YARD, 2)] + [(at, y, 4) for y in (YARD, 2)], look.bars)
    post(room, look)
    WAYS.doorways(room, look, {"south": WALK, "east": WALK})
    for at in itertools.product((3, 19), (7,), (3, 19)):
        hanging_lantern(room, at, look.lantern, look.chain)
    for x, y, z in (
        (3, 7, 11),
        (11, 7, 3),
        (19, 7, 11),
        (11, 7, 19),
        (7, 4, 11),
        (11, 4, 7),
        (15, 4, 11),
        (11, 4, 15),
    ):
        hanging_lantern(room, (x, y, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 7
    return room


def yard() -> set[Pos]:
    """A square with its corners cut off."""
    low, high = MIDDLE - HALF, MIDDLE + HALF
    return {
        c
        for c in box((low, YARD, low), (high, WALK - 1, high))
        if abs(c[0] - MIDDLE) + abs(c[2] - MIDDLE) < 11
    }


def vaults(room: Room, look: Look) -> None:
    """Arches from pier to pier and back to the walls, a tunnel over the walk, and a dome of eight sides over the yard."""
    low, high = CORNERS
    cells = box((1, 6, 1), (21, 9, 21))
    wide, narrow = (5.5, 17.5), (1.0, 5.5)

    def arches(x: float, y: float, z: float) -> bool:
        along = z if math.floor(x) in CORNERS else x
        across = min(along, 23 - along)
        if across < 5.5:
            return y > 6.4 + WAYS.bays(narrow, 1.6, across)
        return y > 6.3 + WAYS.bays(wide, 2.5, along)

    def walk(x: float, y: float, z: float) -> bool:
        wall = min(x - 1, 22 - x, z - 1, 22 - z)
        return y > 7.4 + WAYS.bays((0.0, 4.0), 1.6, wall)

    lines = {c for c in cells if c[0] in CORNERS or c[2] in CORNERS}
    inner = {c for c in cells - lines if low < c[0] < high and low < c[2] < high}
    room.sculpt(lines, arches, look.ribs, carve=False)
    room.sculpt(cells - lines - inner, walk, look.vault, carve=False)
    room.sculpt(inner, dome(CENTRE, 6.9, 7.3, 2.6, sides=8), look.vault, carve=False)
    room.fill(box((1, 10, 1), (21, 10, 21)), look.ceiling)


def responds(room: Room, look: Look) -> None:
    """Half a pier at the wall across from each pier's two sides, where the arches over the walk land."""
    for line in CORNERS:
        for x, z in ((line, 1), (line, 21), (1, line), (21, line)):
            room.put((x, WALK, z), look.trim.full)
            room.fill(box((x, WALK + 1, z), (x, CAPITAL - 1, z)), look.pillar.full)
            room.put((x, CAPITAL, z), look.trim.full)


def floor(room: Room, look: Look) -> None:
    """Tiles on the walk, worn between the doorways and the flights; rings in the yard round the post."""
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (1, 1))
    ways = path([(11, 22), (11, 20), (8, 19), (8, 18)], 2.2) | path(
        [(22, 11), (20, 11), (19, 5), (14, 4)], 2.2
    )
    ways = ways | path([(11, 20), (20, 20), (20, 11)], 1.8)
    walk = {
        c
        for c in box((1, WALK - 1, 1), (21, WALK - 1, 21))
        if room.open((c[0], WALK, c[2])) and not room.open(c)
    }
    room.fill(walk, look.walked(field, ways * 0.6))
    bands = [(1.9, look.floor_border), (3.4, look.floor), (4.4, look.floor_alt), (5.6, look.floor)]
    trodden = path([(8, 15), (8, 8), (14, 7), (14, 14), (8, 15)], 1.9) * 0.75
    ground = {(x, 0, z) for x, y, z in yard() if y == YARD}
    room.fill(ground, look.walked(rings((MIDDLE, MIDDLE), bands, look.floor_border), trodden))
    for at in NICHE:
        room.fill(box((2, 0, at), (4, 0, at)) | box((at, 0, 2), (at, 0, 4)), look.floor_alt)


def edge(room: Room, look: Look) -> None:
    """The kerb round the yard, and the railing over it, open in the middle of each side and where the flights go."""
    low, high = MIDDLE - HALF, MIDDLE + HALF
    inside = {(x, z) for x, _, z in yard()}
    for x, _, z in ring((low - 1, 0, low - 1), (high + 1, 0, high + 1), 2):
        beside = {(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)} & inside
        if (x, z) not in inside and beside:
            room.put((x, WALK - 1, z), look.trim.full)
    for at in (7, 8, 14, 15):
        WAYS.railing(room, look, [(low, WALK, at)], "west")
        WAYS.railing(room, look, [(high, WALK, at)], "east")
    WAYS.railing(room, look, [(at, WALK, low) for at in (7, 8, 12)], "north")
    WAYS.railing(room, look, [(at, WALK, high) for at in (10, 14, 15)], "south")


def post(room: Room, look: Look) -> None:
    """The post in the middle of the yard, on two steps."""
    room.put((MIDDLE, YARD, MIDDLE), look.trim.full)
    skirt(room, (MIDDLE, MIDDLE, MIDDLE, MIDDLE), YARD, look.trim)
    room.fill(box((MIDDLE, YARD + 1, MIDDLE), (MIDDLE, YARD + 2, MIDDLE)), look.trim.wall)
    room.put((MIDDLE, YARD + 3, MIDDLE), look.trim.slabs())


def spots(room: Room) -> None:
    room.spot("yard_northwest", "spawner", (8, YARD, 8))
    room.spot("yard_southeast", "spawner", (14, YARD, 14))
    room.spot("yard_southwest", "spawner", (7, YARD, 13))
    room.spot("far_corner", "chest", (1, WALK, 2), "east")
    room.spot("yard_wall", "chest", (17, YARD, 12), "west")
    room.spot("north_walk", "barrel", (14, WALK, 1), "south")
    room.spot("yard_west", "barrel", (5, YARD, 8), "east")
    room.spot("between_the_doorways", "prop", (21, WALK, 21), "north")
    room.spot("southwest", "prop", (1, WALK, 21), "north")
    room.spot("west_walk", "prop", (1, WALK, 9), "east")
    room.spot("northeast", "prop", (21, WALK, 1), "south")
    room.spot("yard_south", "prop", (12, YARD, 17), "north")


def cameras(room: Room) -> None:
    eye = WALK + WAYS.EYE
    room.camera("from-the-doorway", (11.5, eye, 21.0), (10.6, 2.2, 8.0))
    room.camera("across", (19.6, eye, 19.6), (3.0, 3.4, 3.0))
    room.camera("yard", (14.6, YARD + WAYS.EYE, 15.6), (4.6, 3.4, 8.4))
    room.camera("walk", (2.8, eye, 20.4), (3.2, 5.0, 2.0))
    room.camera("far-corner", (5.4, eye, 3.6), (1.0, 4.4, 2.0))


def build() -> Room:
    return preview(template(QUARTZ))
