"""A passage somebody closed: a wall across it, and in the wall a shrine.

It ends a way the dungeon did not go on with, and gives whoever looked into it something for the trouble: one step up, a
niche under an arch with a light in it. The profile is the vaulted corridor's, so from outside it is a corridor.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles

WAYS = load("templates/_ways")
NAME = "dead_end_shrine"
SIZE = (7, 7, 9)
FLOOR = WAYS.FLOOR
MIDDLE = 3
RIB = 6
STEP = FLOOR + 1
"""The height of the niche's floor."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 3), (5, 5, 7)) | box((2, STEP, 1), (4, 4, 2)))
    WAYS.courses(room, look, (4,))
    for x in (0, 6):
        room.fill(box((x, FLOOR, RIB), (x, 4, RIB)), look.pillar.full)
    WAYS.tunnel(room, look, box((1, 3, 3), (5, 5, 7)), 3.5, 3.6, 2.5, 2.3, (RIB,))
    room.fill(box((1, 6, 3), (5, 6, 7)), look.ceiling)
    shrine(room, look)
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (2, 3))
    worn = path([(MIDDLE, 8), (MIDDLE, 3)], 1.8) * 0.6
    room.fill(box((1, 0, 3), (5, 0, 7)), look.walked(field, worn))
    room.fill(box((1, 0, RIB), (5, 0, RIB)), look.floor_border)
    WAYS.doorways(room, look, {"south": FLOOR})
    hanging_lantern(room, (MIDDLE, 4, 5), look.lantern, look.chain)
    room.spot("niche", "chest", (MIDDLE, STEP, 2), "south")
    room.spot("beside", "prop", (1, FLOOR, 4), "east")
    cameras(room)
    room.cut = 5
    return room


def shrine(room: Room, look: Look) -> None:
    """The niche: its frame and arch in the piers' stone, a sill to step on, the light in its back."""
    for x, side in ((1, "west"), (5, "east")):
        room.fill(box((x, FLOOR, 2), (x, 4, 2)), look.pillar.full)
        inner = x + 1 if side == "west" else x - 1
        room.fill([(inner, 4, z) for z in (1, 2)], look.pillar.stair(side, "top"))
    room.fill(box((1, 5, 2), (5, 5, 2)), look.wall_trim)
    room.put((MIDDLE, 5, 2), look.accent)
    room.fill(box((2, FLOOR, 1), (4, FLOOR, 2)), look.trim.full)
    for x in (2, 3, 4):
        room.put((x, FLOOR, 3), look.trim.stair("north"))
    hanging_lantern(room, (MIDDLE, 4, 1), look.lantern, look.chain)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("shrine", (3.5, eye, 7.6), (3.5, 2.8, 1.0))
    room.camera("back", (4.4, eye, 3.8), (2.2, 2.6, 8.0))


def build() -> Room:
    return preview(template(QUARTZ))
