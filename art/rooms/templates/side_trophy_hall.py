"""A hall of trophies: six low plinths in two rows, each before the pier of a rib, and a place of honour in the east wall.

One walks between what was won as between people. The place of honour lies between the second pair and the third, a step
up under an arch of its own, so it is found in passing and not seen from a doorway; the wall across from it is bare.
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
NAME = "side_trophy_hall"
SIZE = (13, 10, 21)
FLOOR = WAYS.FLOOR
MIDDLE = 6
PLINTHS = (4, 10, 16)
"""The rows of the plinths, the piers and the ribs."""
HONOUR = 13
STEP = FLOOR + 1
"""A player's feet in the place of honour."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((2, FLOOR, 1), (10, 8, 19)))
    niche(room, (11, STEP, HONOUR), "east", 5, 4, 1, look.trim)
    WAYS.courses(room, look, (6,))
    for x in (2, 10):
        for z in PLINTHS:
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, 2, z), (x, 6, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((2, 6, 1), (10, 8, 19)), 6.5, 6.2, 4.5, 2.6, PLINTHS)
    room.skin("ceiling", look.ceiling)
    for z in PLINTHS:
        room.put((MIDDLE, 8, z), look.accent)
    floor(room, look)
    for z in PLINTHS:
        room.fill([(3, FLOOR, z), (9, FLOOR, z)], look.trim.full)
    for z in range(11, 16):
        room.put((10, FLOOR, z), look.trim.stair("east"))
    room.fill(box((11, FLOOR, 11), (11, FLOOR, 15)), look.trim.full)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    for z in (2, 7, HONOUR, 18):
        hanging_lantern(room, (MIDDLE, 4, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 6
    return room


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (5, 0))
    way = path([(MIDDLE, 0), (MIDDLE, 20)], 2.2) | path([(MIDDLE, HONOUR), (9, HONOUR)], 1.5)
    room.skin("floor", look.walked(field, way * 0.6), touched=True)
    for x in (2, 3, 9, 10):
        room.fill(box((x, 0, 1), (x, 0, 19)), look.floor_border)
    for z in PLINTHS:
        room.fill(box((2, 0, z), (10, 0, z)), look.floor_border)


def spots(room: Room) -> None:
    for z, where in zip(PLINTHS, ("north", "middle", "south"), strict=True):
        room.spot(f"{where}_west", "prop", (3, FLOOR + 1, z), "east")
        room.spot(f"{where}_east", "prop", (9, FLOOR + 1, z), "west")
    room.spot("honour", "prop", (11, STEP, HONOUR), "west")
    room.spot("east_wall", "chest", (10, FLOOR, 7), "west")
    room.spot("bare_wall", "chest", (2, FLOOR, HONOUR), "east")
    room.spot("west_wall", "barrel", (2, FLOOR, 8), "east")
    room.spot("north_half", "spawner", (5, FLOOR, 7))
    room.spot("south_half", "spawner", (6, FLOOR, 12))


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("along", (6.5, eye, 1.4), (6.5, 3.0, 18.0))
    room.camera("honour", (3.2, eye, 12.2), (11.5, 3.2, 13.7))
    room.camera("plinths", (8.6, eye, 18.6), (3.0, 2.4, 8.0))


def build() -> Room:
    return preview(template(QUARTZ))
