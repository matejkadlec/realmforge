"""The hall behind the gate: four ways, each under a raised portcullis, and the guards' corner that watched them all.

The first choice of a run is made here. Four piers mark the crossing; each way runs out under a vault of its own to a
gate that hangs in its slot over the doorway, its teeth showing. Three corners are alike and plain. In the fourth the
guards had their table on a step, where they saw every gate.
"""

from __future__ import annotations

import itertools
import math

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    column,
    hanging_lantern,
    load,
    path,
    preview,
    rings,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "lobby_gate"
SIZE = (17, 9, 17)
FLOOR = WAYS.FLOOR
MIDDLE = 8
LINES = (5, 11)
"""The piers' lines, both ways."""
EDGES = (0.5, 5.5, 11.5, 16.5)
SPRINGING = 5
STEP = FLOOR + 1
"""A player's feet in the guards' corner."""
GATE = range(6, 11)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (15, 7, 15)))
    WAYS.courses(room, look, (SPRINGING,))
    vaults(room, look)
    floor(room, look)
    for x, z in itertools.product(LINES, LINES):
        column(room, (x, z, x, z), FLOOR, SPRINGING, look.pillar.full, look.trim)
    guards(room, look)
    WAYS.doorways(room, look, dict.fromkeys(("north", "south", "west", "east"), FLOOR))
    gates(room, look)
    for x, z in itertools.product((3, 13), (3, 13)):
        hanging_lantern(room, (x, 5, z), look.lantern, look.chain)
    for x, z in ((MIDDLE, 4), (MIDDLE, 12), (4, MIDDLE), (12, MIDDLE)):
        hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    room.spot("guards_corner", "prop", (15, STEP, 1), "south")
    room.spot("northwest", "prop", (1, FLOOR, 2), "east")
    room.spot("southwest", "prop", (2, FLOOR, 15), "north")
    room.spot("southeast", "prop", (15, FLOOR, 14), "west")
    room.spot("west_wall", "barrel", (1, FLOOR, 13), "east")
    cameras(room)
    room.cut = 5
    return room


def vaults(room: Room, look: Look) -> None:
    """Groin vaults over nine bays, the one in the middle widest, and the arches from pier to pier and to the walls."""
    cells = box((1, SPRINGING, 1), (15, 7, 15))
    base, rise = SPRINGING - 0.3, 3.1

    def bay(at: float) -> float:
        return WAYS.bays(EDGES, rise, at)

    def arches(x: float, y: float, z: float) -> bool:
        over = bay(z) if math.floor(x) in LINES else bay(x)
        return y > base - 0.9 + over or y > base + 2.4

    on_lines = {c for c in cells if c[0] in LINES or c[2] in LINES}
    room.sculpt(on_lines, arches, look.ribs, carve=False)
    room.sculpt(cells - on_lines, lambda x, y, z: y > base + max(bay(x), bay(z)), look.vault, carve=False)
    room.fill(box((1, 8, 1), (15, 8, 15)), look.ceiling)


def gates(room: Room, look: Look) -> None:
    """A portcullis over each doorway, drawn up into the vault: whole bars above the opening, every second one a tooth
    that hangs a block into it. Its slot runs down both sides."""
    for at in GATE:
        for x, z in ((at, 1), (at, 15), (1, at), (15, at)):
            room.fill([(x, y, z) for y in range(5, 8) if room.open((x, y, z))], look.bars)
            if (at - GATE.start) % 2 == 0:
                room.put((x, 4, z), look.bars)
    for line in LINES:
        for x, z in ((line, 1), (line, 15), (1, line), (15, line)):
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, STEP, z), (x, 4, z)), look.pillar.full)
            room.put((x, SPRINGING, z), look.trim.full)


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (1, 1))
    ways = path([(MIDDLE, 0), (MIDDLE, 16)], 2.4) | path([(0, MIDDLE), (16, MIDDLE)], 2.4)
    room.fill(box((1, 0, 1), (15, 0, 15)), look.walked(field, ways * 0.5))
    for line in LINES:
        room.fill(box((line, 0, 1), (line, 0, 15)) | box((1, 0, line), (15, 0, line)), look.floor_border)
    bands = [(0.5, look.accent), (1.5, look.floor_alt), (2.3, look.floor_border)]
    middle = {c for c in box((6, 0, 6), (10, 0, 10)) if math.dist((c[0], c[2]), (MIDDLE, MIDDLE)) <= 2.3}
    room.fill(middle, rings((MIDDLE, MIDDLE), bands, look.floor))


def guards(room: Room, look: Look) -> None:
    """A step up, a rail towards the way, and a table with a bench behind it."""
    room.fill(box((12, FLOOR, 1), (15, FLOOR, 4)), look.floor)
    room.fill([(12, FLOOR, z) for z in range(1, 5)], look.trim.full)
    for x in (13, 14, 15):
        room.put((x, FLOOR, 5), look.trim.stair("north"))
    room.fill([(12, STEP, z) for z in (1, 2, 3, 4)], look.trim.wall)
    for z in (2, 3):
        room.put((13, STEP, z), look.trim.slabs("top"))
        room.put((14, STEP, z), look.trim.stair("east"))


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("gate", (8.5, eye, 9.5), (8.5, 4.2, 0.0))
    room.camera("guards", (9.4, eye, 3.4), (14.5, 2.5, 2.4))
    room.camera("from-the-step", (14.2, STEP + WAYS.EYE, 4.4), (4.0, 2.8, 13.0))
    room.camera("diagonal", (2.2, eye, 14.4), (12.0, 4.4, 4.0))


def build() -> Room:
    return preview(template(QUARTZ))
