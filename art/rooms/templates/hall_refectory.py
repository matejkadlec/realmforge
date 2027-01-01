"""The refectory: two tables as long as the hall, and a hatch at its end through which the food came.

The tables part the hall into three lanes. They are as high as a man's waist, so one shoots over them and hides behind
them, and a bench on each side is the step up: whoever wants the height walks along the plates. In the thick wall at the
end is the serving hatch, lit from inside, the first thing seen from the doorway across from it.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "hall_refectory"
SIZE = (19, 9, 27)
FLOOR = WAYS.FLOOR
TOP = FLOOR + 1
"""A player's feet on a table, and the hatch's counter."""
MIDDLE = 9
NORTH, SOUTH = 3, 25
"""The hall's first and last row; the hatch lies north of it."""
TABLES = ((5, 6), (12, 13))
ENDS = (6, 22)
"""The tables' first and last row."""
BEAM = 6
BEAMS = (5, 9, 13, 17, 21)
HATCH = (6, 12)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, NORTH), (17, 7, SOUTH)))
    room.carve(box((HATCH[0], TOP, 1), (HATCH[1], TOP + 2, 2)))
    WAYS.courses(room, look, (5,))
    roof(room, look)
    floor(room, look)
    hatch(room, look)
    for columns in TABLES:
        table(room, look, columns)
    WAYS.doorways(room, look, {"south": FLOOR, "west": FLOOR, "east": FLOOR})
    for z in (*BEAMS, 24):
        out = 1 if z == 13 else 0  # the two between the side doorways hang closer to them
        for x in (TABLES[0][0] - out, TABLES[1][1] + out):
            hanging_lantern(room, (x, 4, z), look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 5
    return room


def roof(room: Room, look: Look) -> None:
    """A wide flat vault, and under it a beam from wall to wall every four blocks, with a post up to the crown."""
    WAYS.tunnel(room, look, box((1, 5, NORTH), (17, 7, SOUTH)), MIDDLE + 0.5, 5.2, 8.5, 2.7)
    room.fill(box((1, 8, NORTH), (17, 8, SOUTH)), look.ceiling)
    beam = look.ribs.laid("x")
    for z in BEAMS:
        room.fill(box((1, BEAM, z), (17, BEAM, z)), beam.full)
        room.fill([(MIDDLE, 7, z)], look.ribs.full, only="air")
        for x, side in ((1, "west"), (17, "east")):
            inwards = x + (1 if side == "west" else -1)
            room.put((x, BEAM - 1, z), look.ribs.full)
            room.put((inwards, BEAM - 1, z), look.ribs.stair(side, "top"))
            if z != BEAMS[2]:
                room.put((x, BEAM - 2, z), look.ribs.stair(side, "top"))


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (1, 1))
    ways = path([(0, 13), (2, 13), (2, 4), (16, 4), (16, 13), (18, 13)], 1.7)
    ways = ways | path([(MIDDLE, 26), (MIDDLE, 4)], 1.9) | path([(2, 13), (2, 24), (MIDDLE, 24)], 1.4)
    room.fill(box((1, 0, NORTH), (17, 0, SOUTH)), look.walked(field, ways * 0.6))
    for x in (4, 7, 11, 14):
        room.fill(box((x, 0, ENDS[0]), (x, 0, ENDS[1])), look.floor_border)


def hatch(room: Room, look: Look) -> None:
    """The counter in the wall, an arch over it, and a shelf and a light in the recess behind."""
    low, high = HATCH
    room.fill(box((low, FLOOR, 1), (high, FLOOR, 2)), look.trim.full)
    for x, side in ((low, "west"), (high, "east")):
        room.put((x, TOP + 2, 2), look.trim.stair(side, "top"))
        room.fill(
            box(
                (x + (-1 if side == "west" else 1), FLOOR, 2), (x + (-1 if side == "west" else 1), TOP + 3, 2)
            ),
            look.pillar.full,
        )
    room.fill(box((low, TOP + 3, 2), (high, TOP + 3, 2)), look.wall_trim)
    room.put((MIDDLE, TOP + 3, 2), look.accent)
    for x in (low, low + 1, high - 1, high):
        room.put((x, TOP + 1, 1), look.trim.slabs("top"))
    hanging_lantern(room, (MIDDLE, TOP + 2, 1), look.lantern, look.chain)


def table(room: Room, look: Look, columns: tuple[int, int]) -> None:
    """A table two wide on trestles, with a bench along both sides that is half its height."""
    first, last = ENDS
    for z in range(first, last + 1):
        trestle = (z - first) % 4 == 0
        for x in columns:
            room.put((x, FLOOR, z), look.trim.full if trestle else look.trim.slabs("top"))
    for x in (columns[0] - 1, columns[1] + 1):
        room.fill(box((x, FLOOR, first + 1), (x, FLOOR, last - 1)), look.trim.slabs())


def spots(room: Room) -> None:
    room.spot("west_table_end", "spawner", (5, FLOOR, 4))
    room.spot("east_table_end", "spawner", (13, FLOOR, 4))
    room.spot("centre", "spawner", (MIDDLE, FLOOR, 12))
    room.spot("hatch", "chest", (8, TOP, 2), "south")
    room.spot("southeast", "chest", (17, FLOOR, 23), "west")
    room.spot("west_wall", "barrel", (1, FLOOR, 7), "east")
    room.spot("east_wall", "barrel", (17, FLOOR, 18), "west")
    room.spot("northwest", "prop", (1, FLOOR, 3), "south")
    room.spot("northeast", "prop", (17, FLOOR, 3), "south")
    room.spot("southwest", "prop", (1, FLOOR, 25), "north")
    room.spot("west_table", "prop", (5, TOP, 9), "west")
    room.spot("east_table", "prop", (13, TOP, 18), "east")


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("down-the-hall", (9.5, eye, 25.4), (9.5, 3.2, 2.0))
    room.camera("hatch", (11.4, eye, 8.4), (8.6, 2.6, 1.0))
    room.camera("on-the-table", (6.0, TOP + WAYS.EYE, 21.0), (7.5, 2.0, 3.0))
    room.camera("from-the-side", (1.6, eye, 13.5), (17.0, 2.2, 9.0))


def build() -> Room:
    return preview(template(QUARTZ))
