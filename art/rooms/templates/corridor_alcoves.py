"""A low passage between niches: three in each long wall, each as wide as a man is tall.

The vaulted corridor's brother for a place where something stands along the way. The piers between the niches carry the
ribs, so the walls are all arches, and a dungeon's things stand in them like people who watch the way.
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
NAME = "corridor_alcoves"
SIZE = (9, 7, 15)
FLOOR = WAYS.FLOOR
MIDDLE = 4
NICHES = (3, 7, 11)
"""The middle row of each pair of niches."""
PIERS = (1, 5, 9, 13)
RIBS = (5, 9)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((2, FLOOR, 1), (6, 5, 13)))
    for z in NICHES:
        niche(room, (1, FLOOR, z), "west", 3, 3, 1, look.trim)
        niche(room, (7, FLOOR, z), "east", 3, 3, 1, look.trim)
    WAYS.courses(room, look, (4,))
    for x in (1, 7):
        for z in PIERS:
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, FLOOR + 1, z), (x, 4, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((2, 3, 1), (6, 5, 13)), 4.5, 3.6, 2.5, 2.3, RIBS)
    room.fill(box((2, 6, 1), (6, 6, 13)), look.ceiling)
    for z in RIBS:
        room.put((MIDDLE, 5, z), look.accent)
    floor(room, look)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    for z in NICHES:
        hanging_lantern(room, (MIDDLE, 4, z), look.lantern, look.chain)
    for z, where in zip(NICHES, ("north", "middle", "south"), strict=True):
        room.spot(f"{where}_west", "prop", (1, FLOOR, z), "east")
        room.spot(f"{where}_east", "prop", (7, FLOOR, z), "west")
    room.spot("south_east_side", "barrel", (7, FLOOR, 10), "west")
    cameras(room)
    room.cut = 4
    return room


def floor(room: Room, look: Look) -> None:
    """A runner down the middle; the niches stand on the border's stone."""
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (3, 3))
    worn = path([(MIDDLE, 0), (MIDDLE, 14)], 1.9) * 0.65
    room.fill(box((2, 0, 0), (6, 0, 14)), look.walked(field, worn))
    for x in (1, 7):
        room.fill(box((x, 0, 1), (x, 0, 13)), look.floor_border)
    for z in RIBS:
        room.fill(box((2, 0, z), (6, 0, z)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("along", (4.5, eye, 1.0), (4.5, 2.3, 13.0))
    room.camera("niche", (5.9, eye, 4.4), (1.0, 2.2, 8.0))
    room.camera("back", (3.2, eye, 12.6), (7.0, 2.2, 5.0))


def build() -> Room:
    return preview(template(QUARTZ))
