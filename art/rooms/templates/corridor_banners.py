"""A processional way: wide, tall and straight, with a buttress on both walls every four blocks.

Everything stands upright here. The buttresses step out of the walls and carry a rib each, and between every pair of them
the wall goes up bare to the vault: room for a banner that hangs from above the height of a door.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles

WAYS = load("templates/_ways")
NAME = "corridor_banners"
SIZE = (9, 9, 17)
FLOOR = WAYS.FLOOR
MIDDLE = 4
BUTTRESSES = (2, 6, 10, 14)
BAYS = (4, 8, 12)
"""The middle row of each bay."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (7, 7, 15)))
    WAYS.courses(room, look, (5,))
    buttresses(room, look)
    WAYS.tunnel(room, look, box((1, 5, 1), (7, 7, 15)), 4.5, 5.4, 3.5, 2.4, BUTTRESSES)
    room.fill(box((1, 8, 1), (7, 8, 15)), look.ceiling)
    for z in BUTTRESSES:
        room.put((MIDDLE, 7, z), look.accent)
    floor(room, look)
    WAYS.doorways(room, look, {"north": FLOOR, "south": FLOOR})
    for z in BAYS:
        hanging_lantern(room, (MIDDLE, 4, z), look.lantern, look.chain)
    for z, where in zip(BAYS, ("north", "middle", "south"), strict=True):
        room.spot(f"{where}_west", "prop", (1, FLOOR, z), "east")
        room.spot(f"{where}_east", "prop", (7, FLOOR, z), "west")
    room.spot("east_side", "barrel", (7, FLOOR, 9), "west")
    cameras(room)
    room.cut = 5
    return room


def buttresses(room: Room, look: Look) -> None:
    """Each on a foot a step wider than itself, up to where its rib springs."""
    for x, wall in ((1, "west"), (7, "east")):
        for z in BUTTRESSES:
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, 2, z), (x, 5, z)), look.pillar.full)
            inner = x + 1 if wall == "west" else x - 1
            room.put((inner, FLOOR, z), look.trim.stair(wall))


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (3, 3))
    worn = path([(MIDDLE, 0), (MIDDLE, 16)], 2.1) * 0.6
    room.fill(box((1, 0, 1), (7, 0, 15)), look.walked(field, worn))
    for x in (1, 7):
        room.fill(box((x, 0, 1), (x, 0, 15)), look.floor_border)
    for z in BUTTRESSES:
        room.fill(box((1, 0, z), (7, 0, z)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("along", (4.5, eye, 1.0), (4.5, 3.2, 15.0))
    room.camera("bay", (6.4, eye, 3.4), (1.0, 3.2, 8.5))
    room.camera("up", (5.9, eye, 12.6), (2.6, 6.4, 6.0))


def build() -> Room:
    return preview(template(QUARTZ))
