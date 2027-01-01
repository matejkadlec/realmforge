"""Where a run begins: just inside the outer gate, which is shut.

A portal as wide as the gate fills the north wall. Behind its bars the way out is buried, so the only way leads on. The
hall before it is broad, calm and empty in the middle, with benches where people once waited to be let in or out: a place
for a party to gather.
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
NAME = "entrance_gatehouse"
SIZE = (13, 9, 15)
FLOOR = WAYS.FLOOR
MIDDLE = 6
GATE = 3
"""The row of the bars."""
RIBS = (4, 8, 12)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 4), (11, 7, 13)) | box((4, FLOOR, 1), (8, 5, GATE)))
    WAYS.courses(room, look, (4,))
    for x in (0, 12):
        for z in RIBS:
            room.fill(box((x, FLOOR, z), (x, 4, z)), look.pillar.full)
    WAYS.tunnel(room, look, box((1, 4, 4), (11, 7, 13)), 6.5, 4.5, 5.5, 3.2, RIBS)
    room.fill(box((1, 8, 4), (11, 8, 13)), look.ceiling)
    floor(room, look)
    gate(room, look)
    benches(room, look)
    WAYS.doorways(room, look, {"south": FLOOR})
    for x in (4, 8):
        for z in (6, 11):
            hanging_lantern(room, (x, 5, z), look.lantern, look.chain)
    room.marker("entrance", (MIDDLE, FLOOR, GATE + 3))
    room.spot("gate_west", "prop", (1, FLOOR, 5), "east")
    room.spot("gate_east", "prop", (11, FLOOR, 5), "west")
    room.spot("east_wall", "barrel", (11, FLOOR, 10), "west")
    cameras(room)
    room.cut = 5
    return room


def gate(room: Room, look: Look) -> None:
    """The portal: an arch on two piers, the bars in it, and the ground that came down outside."""
    for x in (3, 9):
        room.put((x, FLOOR, GATE), look.trim.full)
        room.fill(box((x, 2, GATE), (x, 5, GATE)), look.pillar.full)
    archway(room, (6.5, 0), 4, "z", 2.5, 4.2, arch(2.5, 1.6), 1.0, (GATE, GATE), look.pillar)
    room.put((MIDDLE, 6, GATE), look.accent)
    hanging_lantern(room, (7, 4, 2), look.lantern, look.chain)
    room.fill([c for c in box((4, FLOOR, GATE), (8, 5, GATE)) if room.open(c)], look.bars)
    WAYS.heap(room, look, (MIDDLE - 0.6, 0.4), 4.4, 1.0, 13)
    room.out_of_reach((4, FLOOR, 1), (8, 5, 2), "outside the gate, which stays shut")


def benches(room: Room, look: Look) -> None:
    for z in (9, 10, 11):
        room.put((1, FLOOR, z), look.trim.stair("west"))
    for z in (7, 8):
        room.put((11, FLOOR, z), look.trim.stair("east"))


def floor(room: Room, look: Look) -> None:
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    way = path([(MIDDLE, GATE), (MIDDLE, 14)], 2.6) * 0.6
    room.skin("floor", look.walked(field, way), touched=True)
    room.fill(ring((1, 0, 4), (11, 0, 13)), look.floor_border)
    room.fill(box((1, 0, 8), (11, 0, 8)), look.floor_border)


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("gate", (6.5, eye, 12.0), (6.5, 3.4, 3.0))
    room.camera("arrival", (6.5, eye, 6.5), (6.5, 2.8, 14.0))
    room.camera("bench", (9.5, eye, 5.5), (2.0, 2.4, 11.5))


def build() -> Room:
    return preview(template(QUARTZ))
