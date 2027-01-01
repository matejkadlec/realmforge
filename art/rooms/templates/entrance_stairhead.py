"""Where a run begins at the top: a landing, and a broad stair down into the dungeon.

The first look goes down and out, over the steps to the doorway six blocks below. The hall keeps one vault over its whole
length, so the landing is a low room and the foot of the stair a tall one. Behind the landing is the gate people came in
by, barred and buried.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import QUARTZ, Look, Room, box, hanging_lantern, load, path, preview, tiles

WAYS = load("templates/_ways")
NAME = "entrance_stairhead"
SIZE = (11, 13, 19)
FLOOR = WAYS.FLOOR
STEPS = 6
LANDING = FLOOR + STEPS
"""A player's feet on the landing."""
CROWN = LANDING + 4
"""The highest open cell, in the middle of the vault: five blocks of room on the landing."""
MIDDLE = 5
FOOT = 11
"""The row of the lowest step."""
RIBS = (5, 11, 17)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, FOOT + 1), (9, CROWN, 17)) | box((1, LANDING, 1), (9, CROWN, FOOT)))
    for i in range(STEPS):
        room.carve(box((1, FLOOR + i, FOOT - i), (9, LANDING, FOOT - i)))
    WAYS.courses(room, look, (5, CROWN - 2))
    for x in (0, 10):
        for z in RIBS:
            bottom = LANDING if z == RIBS[0] else FLOOR
            room.fill(box((x, bottom, z), (x, CROWN - 2, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((1, CROWN - 2, 1), (9, CROWN, 17)), 5.5, CROWN - 1, 4.5, 2.2, RIBS)
    room.fill(box((1, CROWN + 1, 1), (9, CROWN + 1, 17)), look.ceiling)
    floor(room, look)
    WAYS.flight(room, look, (MIDDLE, FLOOR, FOOT), "north", STEPS, range(2, 9))
    WAYS.stringers(room, look, (MIDDLE, FLOOR, FOOT), "north", STEPS, (1, 9))
    gate(room, look)
    WAYS.doorways(room, look, {"south": FLOOR})
    hanging_lantern(room, (MIDDLE, LANDING + 3, 4), look.lantern, look.chain)
    for x in (3, 7):
        hanging_lantern(room, (x, 5, 15), look.lantern, look.chain)
    hanging_lantern(room, (MIDDLE, LANDING + 2, 9), look.lantern, look.chain)
    room.marker("entrance", (MIDDLE, LANDING, 3))
    room.spot("landing", "prop", (1, LANDING, 3), "east")
    room.spot("foot", "prop", (9, FLOOR, 13), "west")
    cameras(room)
    room.cut = 9
    return room


def gate(room: Room, look: Look) -> None:
    """A shut gate in the landing's back wall, flush with it, the fallen ground close behind the bars."""
    room.fill(box((1, LANDING, 1), (9, CROWN, 1)), look.wall, "air")
    for x in (2, 8):
        room.put((x, LANDING, 1), look.trim.full)
        room.fill(box((x, LANDING + 1, 1), (x, LANDING + 2, 1)), look.pillar.full)
    room.fill(box((2, LANDING + 3, 1), (8, LANDING + 3, 1)), look.wall_trim)
    room.put((MIDDLE, LANDING + 3, 1), look.accent)
    room.fill(box((3, LANDING, 0), (7, LANDING + 2, 0)), look.rubble)
    room.fill(box((3, LANDING, 1), (7, LANDING + 2, 1)), look.bars)


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (1, 0))
    ways = path([(MIDDLE, 2), (MIDDLE, 18)], 2.6) * 0.6
    room.skin("floor", look.walked(field, ways), touched=True)
    room.fill(box((1, LANDING - 1, 5), (9, LANDING - 1, 5)), look.floor_border)
    room.fill(box((1, 0, FOOT + 1), (9, 0, FOOT + 1)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("arrival", (5.5, LANDING + WAYS.EYE, 3.5), (5.5, 3.0, 17.0))
    room.camera("up", (7.0, eye, 16.6), (4.6, 7.6, 4.0))
    room.camera("gate", (6.2, LANDING + WAYS.EYE, 5.8), (5.0, LANDING + 1.4, 1.0))


def build() -> Room:
    return preview(template(QUARTZ))
