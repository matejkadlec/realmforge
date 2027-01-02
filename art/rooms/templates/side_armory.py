"""An armoury: deep bays in two walls for the racks, and two stands in the middle to work at.

The bays are tall, each under its own arch on piers, so what hangs in them is seen whole from across the room. The stands
stand in line with the south doorway: the way from there to the other one goes round them.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    load,
    niche,
    path,
    preview,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "side_armory"
SIZE = (13, 8, 15)
FLOOR = WAYS.FLOOR
WEST_BAYS = (4, 10)
"""The middle rows of the bays in the west wall."""
NORTH_BAY = 6
STANDS = (5, 9)
"""The middle rows of the stands."""
RIBS = (2, 7, 12)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((2, FLOOR, 2), (11, 6, 13)))
    for z in WEST_BAYS:
        niche(room, (1, FLOOR, z), "west", 3, 4, 1, look.trim)
    niche(room, (NORTH_BAY, FLOOR, 1), "north", 5, 4, 1, look.trim)
    WAYS.courses(room, look, (5,))
    piers(room, look)
    WAYS.tunnel(room, look, box((2, 4, 2), (11, 6, 13)), 7.0, 4.6, 5.0, 2.3, RIBS)
    room.skin("ceiling", look.ceiling)
    floor(room, look)
    for z in STANDS:
        stand(room, look, z)
    WAYS.doorways(room, look, {"south": FLOOR, "east": FLOOR})
    for x in (5, 9):
        for z in (5, 10):
            hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 4
    return room


def piers(room: Room, look: Look) -> None:
    """What the bays' arches stand on."""
    west = [(1, z) for bay in WEST_BAYS for z in (bay - 2, bay + 2)]
    for x, z in (*west, (NORTH_BAY - 3, 1), (NORTH_BAY + 3, 1)):
        room.put((x, FLOOR, z), look.trim.full)
        room.fill(box((x, 2, z), (x, 4, z)), look.pillar.full)


def stand(room: Room, look: Look, z: int) -> None:
    """A work block with a board to either side of it."""
    room.put((NORTH_BAY, FLOOR, z), look.trim.full)
    WAYS.shelf(room, look, [(NORTH_BAY, FLOOR, z - 1), (NORTH_BAY, FLOOR, z + 1)])


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    way = path([(6, 14), (8, 11), (9, 8), (12, 7)], 2.2) | path([(3, 3), (3, 11), (6, 13)], 1.5)
    room.skin("floor", look.walked(field, way * 0.6), touched=True)
    room.fill(box((1, 0, 3), (1, 0, 11)) | box((4, 0, 1), (8, 0, 1)), look.floor_border)
    room.fill(box((5, 0, 3), (7, 0, 11)), look.floor_border)


def spots(room: Room) -> None:
    room.spot("north_bay", "prop", (NORTH_BAY, FLOOR, 1), "south")
    room.spot("northwest_bay", "prop", (1, FLOOR, WEST_BAYS[0]), "east")
    room.spot("southwest_bay", "prop", (1, FLOOR, WEST_BAYS[1]), "east")
    room.spot("north_stand", "prop", (NORTH_BAY, FLOOR + 1, STANDS[0]), "east")
    room.spot("south_stand", "prop", (NORTH_BAY, FLOOR + 1, STANDS[1]), "east")
    room.spot("between_bays", "chest", (2, FLOOR, 7), "east")
    room.spot("northeast", "chest", (11, FLOOR, 2), "west")
    room.spot("northwest", "barrel", (2, FLOOR, 2), "south")
    room.spot("southeast", "barrel", (11, FLOOR, 12), "west")
    room.spot("before_the_bay", "spawner", (4, FLOOR, 7))
    room.spot("north", "spawner", (5, FLOOR, 3))


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("bays", (10.6, eye, 9.5), (1.0, 2.4, 6.0))
    room.camera("north-bay", (8.4, eye, 8.6), (6.0, 2.6, 1.0))
    room.camera("stands", (3.0, eye, 2.8), (8.0, 1.6, 10.0))


def build() -> Room:
    return preview(template(QUARTZ))
