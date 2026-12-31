"""A strongroom: one heavy vault from wall to wall, cut in two by a screen of bars whose gate stands open.

One comes in where the guards sat and sees the hoard at once, raised on a step behind three arches: the middle one is the
gate, the two beside it are barred. Somebody was here before, or somebody wants to be found.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    barrel_vault,
    box,
    checker,
    door_frame,
    hanging_lantern,
    path,
    preview,
    ring,
)

NAME = "treasure_strongroom"
SIZE = (15, 9, 15)
FLOOR = 1
SCREEN = 7
"""The row of the bars."""
STAGE = FLOOR + 1
"""A player's feet beside the hoard."""
MIDDLE = 7


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 2), (13, 7, 13)))
    walls(room, look)
    vault(room, look)
    floor(room, look)
    stage(room, look)
    screen(room, look)
    room.doorway("south", FLOOR)
    door_frame(room, "south", look.wall_trim, look.accent)
    for x in (4, 10):
        hanging_lantern(room, (x, 4, 11), look.lantern, look.chain)
    for x in (3, 11):
        hanging_lantern(room, (x, 4, 5), look.lantern, look.chain)
    hanging_lantern(room, (MIDDLE, STAGE + 2, 1), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 5
    return room


def walls(room: Room, look: Look) -> None:
    room.skin("wall", look.wall)
    for x in (0, 14):
        room.fill(box((x, FLOOR, 1), (x, FLOOR, 13)), look.wall_base)
        room.fill(box((x, 4, 1), (x, 4, 13)), look.wall_trim)
    for z in (1, 14):
        room.fill(box((1, FLOOR, z), (13, FLOOR, z)), look.wall_base)


def vault(room: Room, look: Look) -> None:
    """A tunnel over the whole room; its ribs come down on brackets, each before a pier that is flush with the wall."""
    cells = box((1, 3, 2), (13, 7, 13))
    room.sculpt(cells, barrel_vault(7.5, 4, arch(6.5, 3.9)), look.vault, carve=False)
    room.fill(box((1, 8, 1), (13, 8, 13)), look.ceiling)
    beam = look.ribs.laid("x")
    for z in (4, 10, 13):
        room.sculpt({c for c in cells if c[2] == z}, barrel_vault(7.5, 3, arch(6.5, 3.9)), beam, carve=False)
        for x, outer, wall in ((1, 0, "west"), (13, 14, "east")):
            room.fill(box((outer, FLOOR, z), (outer, 4, z)), look.pillar.full)
            room.put((x, 4, z), beam.full)
            room.put((x, 3, z), beam.stair(wall, "top"))


def floor(room: Room, look: Look) -> None:
    field = checker(look.floor, look.floor_alt)
    worn = path([(MIDDLE, 14), (MIDDLE, 6)], 2.0) * 0.6
    room.fill(box((1, 0, 2), (13, 0, 14)), look.walked(field, worn))
    room.fill(ring((1, 0, 8), (13, 0, 13)), look.floor_border)


def stage(room: Room, look: Look) -> None:
    """The step the hoard stands on, and behind it the niche of the best piece."""
    room.fill(box((1, FLOOR, 2), (13, FLOOR, 4)), look.floor)
    room.fill(ring((1, FLOOR, 2), (13, FLOOR, 4)), look.floor_border)
    for x in range(1, 14):
        room.put((x, FLOOR, 5), look.trim.stair("north"))
    room.carve(box((6, STAGE, 1), (8, STAGE + 2, 1)))
    room.put((MIDDLE, STAGE + 3, 1), look.accent)
    for x in (5, 9):
        room.fill(box((x, STAGE, 1), (x, STAGE + 2, 1)), look.pillar.full)
        room.put((x, STAGE + 3, 1), look.wall_trim)
    for x, side in ((6, "west"), (8, "east")):
        room.put((x, STAGE + 2, 1), look.pillar.stair(side, "top"))
        room.put((x, STAGE + 3, 1), look.wall_trim)


def screen(room: Room, look: Look) -> None:
    """Four piers and three arches under a wall that closes the vault: bars in the outer two, the gate in the middle."""
    room.fill(box((1, FLOOR, SCREEN), (13, 7, SCREEN)), look.wall, "air")
    for left, right in ((2, 4), (6, 8), (10, 12)):
        room.carve(box((left, FLOOR, SCREEN), (right, 4, SCREEN)))
        for x, side in ((left, "west"), (right, "east")):
            room.put((x, 4, SCREEN), look.pillar.stair(side, "top"))
    for x in (1, 5, 9, 13):
        room.put((x, FLOOR, SCREEN), look.trim.full)
        room.fill(box((x, 2, SCREEN), (x, 4, SCREEN)), look.pillar.full)
    room.fill(box((1, 5, SCREEN), (13, 5, SCREEN)), look.wall_trim)
    room.put((MIDDLE, 5, SCREEN), look.accent)
    for left in (2, 10):
        room.fill(box((left, FLOOR, SCREEN), (left + 2, 3, SCREEN)), look.bars)
    # The gate's leaves, swung in.
    for x in (5, 9):
        room.fill(box((x, FLOOR, SCREEN - 1), (x, 3, SCREEN - 1)), look.bars)


def spots(room: Room) -> None:
    room.spot("niche", "chest", (MIDDLE, STAGE, 1), "south")
    room.spot("hoard_west", "chest", (1, STAGE, 3), "east")
    room.spot("hoard_east", "chest", (13, STAGE, 3), "west")
    room.spot("guards", "chest", (1, FLOOR, 12), "east")
    room.spot("step_middle", "chest", (MIDDLE, STAGE, 3), "south")
    room.spot("back_west", "chest", (2, STAGE, 2), "south")
    room.spot("screen_west", "chest", (2, FLOOR, 8), "south")
    room.spot("guards_barrel", "barrel", (13, FLOOR, 12), "west")
    room.spot("niche_west", "prop", (4, STAGE, 2), "south")
    room.spot("niche_east", "prop", (10, STAGE, 2), "south")
    room.spot("screen_east", "prop", (12, FLOOR, 8), "south")


def cameras(room: Room) -> None:
    eye = FLOOR + 1.62
    room.camera("gate", (7.5, eye, 11.5), (7.5, 3.0, 2.0))
    room.camera("hoard", (10.5, eye, 6.3), (3.0, 2.8, 1.5))
    room.camera("guards", (4.5, eye, 9.0), (12.5, 2.6, 13.5))
    room.camera("from-the-hoard", (7.5, STAGE + 1.62, 2.6), (7.5, 3.0, 14.0))


def build() -> Room:
    return preview(template(QUARTZ))
