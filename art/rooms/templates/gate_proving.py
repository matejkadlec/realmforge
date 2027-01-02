"""Where a run begins before a trial: a gatehouse, and behind the player the great gate, shut.

The gate takes the whole end of the hall, seven blocks wide and seven high, two leaves of the dungeon's special stone
under an arch. Through the grille over them a light shows from the other side, which nobody gets to. The hall before it
is high and empty, so that one turns round once and then goes on.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    archway,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    ring,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "gate_proving"
SIZE = (15, 11, 19)
FLOOR = WAYS.FLOOR
MIDDLE = 7
LEAVES = 2
"""The row of the gate's leaves; the arch before them stands in the next one."""
GRILLE = 5
"""The lowest row of the grille."""
RIBS = (5, 9, 13)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 4), (13, 9, 17)))
    WAYS.courses(room, look, (5,))
    piers(room, look)
    WAYS.tunnel(room, look, box((1, 5, 4), (13, 9, 17)), 7.5, 5.4, 6.5, 4.2, RIBS)
    room.skin("ceiling", look.ceiling)
    for z in RIBS:
        room.put((MIDDLE, 9, z), look.accent)
    floor(room, look)
    gate(room, look)
    WAYS.doorways(room, look, {"south": FLOOR})
    for x in (4, 10):
        for z in (6, 11, 16):
            hanging_lantern(room, (x, 5, z), look.lantern, look.chain)
    room.marker("entrance", (MIDDLE, FLOOR, 7))
    room.spot("gate_west", "prop", (2, FLOOR, 4), "south")
    room.spot("gate_east", "prop", (12, FLOOR, 4), "south")
    room.spot("facing_wall", "prop", (2, FLOOR, 16), "north")
    room.spot("east_wall", "barrel", (13, FLOOR, 11), "west")
    cameras(room)
    room.cut = 6
    return room


def piers(room: Room, look: Look) -> None:
    """Half a pier under each rib, a block out of the wall."""
    for x in (1, 13):
        for z in RIBS:
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, 2, z), (x, 5, z)), look.pillar.full)


def gate(room: Room, look: Look) -> None:
    """Two leaves framed in the ribs' stone, their panels of the special one set a block back, and a grille in the upper
    part with a light behind every gap. A bar stands alone between two gaps, so a look may make it of stone."""
    frame = look.ribs.full
    room.carve(box((4, FLOOR, 3), (10, 7, 3)))
    room.fill(box((4, FLOOR, LEAVES), (10, 7, LEAVES)), frame)
    for x in (4, 8):
        panel = box((x, 2, LEAVES), (x + 2, 3, LEAVES))
        room.carve(panel)
        room.fill({(px, y, LEAVES - 1) for px, y, _ in panel}, look.accent)
        opening = box((x, GRILLE, LEAVES), (x + 2, GRILLE + 1, LEAVES))
        room.carve(opening | {(px, y, LEAVES - 1) for px, y, _ in opening})
        room.fill(box((x + 1, GRILLE, LEAVES), (x + 1, GRILLE + 1, LEAVES)), look.bars)
        for gap in (x, x + 2):
            hanging_lantern(room, (gap, GRILLE, LEAVES - 1), look.lantern, look.chain)
    for x in (3, 11):
        room.put((x, FLOOR, 3), look.trim.full)
        room.fill(box((x, 2, 3), (x, 7, 3)), look.pillar.full)
        room.put((x, FLOOR, 4), look.trim.stair("north"))
    archway(room, (7.5, 0), 5, "z", 3.5, 5.2, arch(3.5, 2.6), 1.0, (3, 3), look.pillar)
    room.put((MIDDLE, 8, 3), look.accent)


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    way = path([(MIDDLE, 4), (MIDDLE, 18)], 2.8) * 0.6
    room.skin("floor", look.walked(field, way), touched=True)
    room.fill(ring((1, 0, 4), (13, 0, 17)), look.floor_border)
    for z in RIBS:
        room.fill(box((1, 0, z), (13, 0, z)), look.floor_border)
    room.fill(box((4, 0, 3), (10, 0, 3)), look.threshold)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("gate", (7.5, eye, 15.6), (7.5, 4.4, 3.0))
    room.camera("arrival", (7.5, eye, 7.5), (7.5, 3.6, 18.0))
    room.camera("side", (11.6, eye, 13.4), (4.0, 3.6, 3.0))


def build() -> Room:
    return preview(template(QUARTZ))
