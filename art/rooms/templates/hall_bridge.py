"""A bridge over a flooded undercroft: who is knocked off it lands in the water.

The bridge is five wide between its parapets, and these have gaps. Four blocks below stands the water, two deep, round the
pier the bridge's two arches meet on. At each end a flight climbs from a ledge at the water's edge back up to the
bridgehead, on opposite sides, so nobody stays down there. Beside the far bridgehead a ledge looks along the whole bridge.
"""

from __future__ import annotations

import itertools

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
NAME = "hall_bridge"
SIZE = (15, 13, 27)
SURFACE = 2
"""The highest block of the water; it lies on the floor of the basin at 0 and touches the rock alone."""
LEDGE, DECK = 3, 7
"""A player's feet at the water's edge and on the bridge."""
MIDDLE = 7
ENDS = (5, 21)
"""The bridge's first and last row; the bridgeheads lie beyond."""
PARAPETS = (4, 10)
PIER = (12, 14)
GAPS = {4: (8, 9, 12, 13, 14, 18, 19, 20), 10: (7, 8, 11, 12, 13, 16, 17)}
"""Where each parapet is broken."""
RIBS = (1, 5, 9, 13, 17, 21, 25)


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((1, DECK, 1), (13, 11, 25)))
    room.carve(box((1, 1, ENDS[0]), (13, DECK - 1, ENDS[1])))
    WAYS.courses(room, look, (DECK - 1,))
    WAYS.tunnel(room, look, box((1, 9, 1), (13, 11, 25)), 7.5, 9.2, 6.5, 2.6, RIBS)
    room.fill(box((1, 12, 1), (13, 12, 25)), look.ceiling)
    bridge(room, look)
    ledges(room, look)
    floor(room, look)
    parapets(room, look)
    room.fill(box((1, 1, ENDS[0]), (13, SURFACE, ENDS[1])), look.water, only="air")
    WAYS.doorways(room, look, {"north": DECK, "south": DECK})
    lights(room, look)
    spots(room)
    cameras(room)
    room.cut = 10
    return room


def bridge(room: Room, look: Look) -> None:
    """The deck on two arches, which spring from a pier in the water and from the bridgeheads."""
    west, east = PARAPETS
    first, last = ENDS
    edges = (first + 0.0, PIER[0] + 0.0, PIER[1] + 1.0, last + 1.0)
    room.fill(box((west, DECK - 1, first), (east, DECK - 1, last)), look.trim.full)
    room.fill(box((west, 1, PIER[0]), (east, DECK - 2, PIER[1])), look.pillar.full)
    spans = {c for c in box((west, LEDGE, first), (east, DECK - 2, last)) if not PIER[0] <= c[2] <= PIER[1]}
    faces = {c for c in spans if c[0] in PARAPETS}
    room.sculpt(faces, lambda x, y, z: y > 2.7 + WAYS.bays(edges, 2.6, z), look.trim, carve=False)
    room.sculpt(spans - faces, lambda x, y, z: y > 3.1 + WAYS.bays(edges, 2.7, z), look.vault, carve=False)


def ledges(room: Room, look: Look) -> None:
    """At each end a ledge at the water's edge, a step under water before it and the flight up; beside the far bridgehead
    the ledge high over them."""
    for xs, rows, step, foot, towards in (
        (range(1, 4), (5, 11), 12, 8, "north"),
        (range(11, 14), (15, 21), 14, 18, "south"),
    ):
        low, high = xs[0], xs[-1]
        room.fill(box((low, 1, rows[0]), (high, SURFACE, rows[1])), look.trim.full)
        room.fill(box((low, 1, step), (high, 1, step)), look.trim.full)
        WAYS.flight(room, look, (0, LEDGE, foot), towards, 4, xs)
    room.put((2, SURFACE, 12), look.pillar.full)
    room.put((12, SURFACE, 14), look.pillar.full)
    room.fill(box((11, DECK - 1, ENDS[0]), (13, DECK - 1, 10)), look.trim.full)
    for z in (ENDS[0], 7, 9):
        room.put((13, DECK - 2, z), look.ribs.stair("east", "top"))
    WAYS.railing(room, look, [(x, DECK, 11) for x in (11, 12, 13)], "north")


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (1, 0))
    ways = (
        path([(MIDDLE, 0), (MIDDLE, 26)], 2.2)
        | path([(2, 4), (MIDDLE, 2)], 1.5)
        | path([(12, 22), (MIDDLE, 24)], 1.5)
    )
    decks = box((1, DECK - 1, 1), (13, DECK - 1, 4)) | box((1, DECK - 1, 22), (13, DECK - 1, 25))
    way = box((5, DECK - 1, ENDS[0]), (9, DECK - 1, ENDS[1]))
    high = box((11, DECK - 1, ENDS[0]), (13, DECK - 1, 9))
    room.fill(decks | way | high, look.walked(field, ways * 0.6))
    for z in (4, 22):
        room.fill(box((1, DECK - 1, z), (13, DECK - 1, z)), look.floor_border)
    room.fill(
        box((1, SURFACE, 9), (3, SURFACE, 10)) | box((11, SURFACE, 16), (13, SURFACE, 17)), look.floor_alt
    )
    bed = {(x, 0, z) for x, y, z in box((1, 0, ENDS[0]), (13, 0, ENDS[1])) if room.open((x, 1, z))}
    room.fill(bed, look.rubble)


def parapets(room: Room, look: Look) -> None:
    """Broken where the gaps are; a post ends each piece that is left."""
    for x in PARAPETS:
        whole = [z for z in range(ENDS[0], ENDS[1] + 1) if z not in GAPS[x]]
        for z in whole:
            ends = z - 1 not in whole or z + 1 not in whole
            room.put((x, DECK, z), look.trim.full if ends else look.trim.wall)
            if z in ENDS:
                room.put((x, DECK + 1, z), look.trim.slabs())


def lights(room: Room, look: Look) -> None:
    for x, z in (*itertools.product((3, 11), (2, 24)), *itertools.product((2, 12), (8, 18))):
        hanging_lantern(room, (x, DECK + 2, z), look.lantern, look.chain)
    for x in (2, 12):
        hanging_lantern(room, (x, 6, 13), look.lantern, look.chain)
    for z in (8, 18):
        hanging_lantern(room, (MIDDLE, 4, z), look.lantern, look.chain)


def spots(room: Room) -> None:
    room.spot("high_ledge", "spawner", (12, DECK, 8))
    room.spot("west_stump", "spawner", (2, LEDGE, 12))
    room.spot("east_stump", "spawner", (12, LEDGE, 14))
    room.spot("mid_bridge", "spawner", (MIDDLE, DECK, 13))
    room.spot("west_ledge", "chest", (1, LEDGE, 10), "east")
    room.spot("east_ledge", "chest", (13, LEDGE, 16), "west")
    room.spot("southwest", "barrel", (1, DECK, 24), "east")
    room.spot("northwest", "barrel", (1, DECK, 2), "east")
    room.spot("northeast", "prop", (13, DECK, 1), "south")
    room.spot("southeast", "prop", (13, DECK, 25), "north")
    room.spot("mid_parapet", "prop", (5, DECK, 13), "east")


def cameras(room: Room) -> None:
    eye = DECK + WAYS.EYE
    room.camera("bridge", (7.5, eye, 25.4), (7.8, 7.2, 4.0))
    room.camera("over-the-edge", (4.7, eye, 14.6), (1.5, 2.0, 11.0))
    room.camera("below", (1.5, LEDGE + WAYS.EYE, 10.6), (12.0, 3.4, 7.4))
    room.camera("water", (12.4, LEDGE + WAYS.EYE, 17.0), (11.4, 2.6, 8.0))
    room.camera("way-up", (2.4, LEDGE + WAYS.EYE, 11.4), (2.4, 6.0, 4.0))
    room.camera("from-the-ledge", (12.4, eye, 6.4), (6.0, 5.4, 20.0))


def build() -> Room:
    return preview(template(QUARTZ))
