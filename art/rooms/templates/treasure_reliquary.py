"""A chapel of five niches: each keeps one thing, and a wall no higher than the knee keeps people at a distance.

The front half is a plain vaulted room. Behind the low wall the vault becomes an eight-sided half dome, and the niches
stand round under it: three in the back wall, the widest in the middle, and one on each side. The wall is open in the
middle, between two posts with a light on each. Nothing here is locked: one is meant to step in quietly.
"""

from __future__ import annotations

import itertools

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    box,
    dome,
    hanging_lantern,
    load,
    niche,
    path,
    preview,
    ribs,
    ring,
    tiles,
)

WAYS = load("templates/_ways")
NAME = "treasure_reliquary"
SIZE = (13, 9, 15)
FLOOR = WAYS.FLOOR
MIDDLE = 6
RAIL = 7
"""The row of the low wall."""
SILL = FLOOR + 1
"""The height of what stands in a niche."""
CENTRE = (6.5, 4.5)
"""The middle of the dome."""
NARROW = (((3, 1), "north"), ((9, 1), "north"), ((1, 4), "west"), ((11, 4), "east"))
"""The four narrow niches, by x and z, and the wall each is in."""


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((2, FLOOR, 2), (10, 7, RAIL - 1)) | box((1, FLOOR, RAIL), (11, 7, 13)))
    niche(room, (MIDDLE, SILL, 1), "north", 3, 3, 1, look.trim)
    for (x, z), wall in NARROW:
        niche(room, (x, SILL, z), wall, 1, 2, 1, look.trim)
    WAYS.courses(room, look)
    floor(room, look)
    frames(room, look)
    vaults(room, look)
    rail(room, look)
    WAYS.doorways(room, look, {"south": FLOOR})
    for at in ((3, 4, 11), (9, 4, 11), (MIDDLE, 5, 4)):
        hanging_lantern(room, at, look.lantern, look.chain)
    spots(room)
    cameras(room)
    room.cut = 5
    return room


def frames(room: Room, look: Look) -> None:
    """Posts between the niches, a band over them, and the sill they stand on."""
    for x in (2, 4, 8, 10):
        room.fill(box((x, FLOOR, 1), (x, 4, 1)), look.pillar.full)
    for x, z in itertools.product((1, 11), (3, 5)):
        room.fill(box((x, FLOOR, z), (x, 4, z)), look.pillar.full)
    for (x, z), _ in NARROW:
        room.put((x, FLOOR, z), look.trim.full)
        room.put((x, SILL + 2, z), look.accent)
    room.fill(box((5, FLOOR, 1), (7, FLOOR, 1)), look.trim.full)
    room.fill(
        box((2, 5, 1), (10, 5, 1)) | box((1, 5, 2), (1, 5, 6)) | box((11, 5, 2), (11, 5, 6)), look.wall_trim
    )
    room.put((MIDDLE, 5, 1), look.accent)
    for x in (0, 12):
        room.fill(box((x, 4, RAIL), (x, 4, 13)), look.wall_trim)


def vaults(room: Room, look: Look) -> None:
    """A tunnel over the front, an arch over the low wall, and the half dome with its ribs behind it."""
    WAYS.tunnel(room, look, box((1, 3, RAIL), (11, 7, 13)), 6.5, 4.3, 5.5, 3.5, (RAIL, 10, 13))
    shell = dome(CENTRE, 5.4, 4.6, 3.3, 8)
    cells = box((2, 5, 2), (10, 7, RAIL - 1))

    def on_rib(x: float, z: float) -> bool:
        return abs(abs(x - CENTRE[0]) - abs(z - CENTRE[1])) < 0.6

    diagonal = {c for c in cells if abs(c[0] - MIDDLE) == abs(c[2] - 4)}
    room.sculpt(diagonal, ribs(shell, on_rib, 0.9), look.ribs, carve=False)
    room.sculpt(cells - diagonal, shell, look.vault, carve=False)
    room.skin("ceiling", look.ceiling)
    room.put((MIDDLE, 7, 4), look.accent)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fs", "sf"], {"f": look.floor, "s": look.floor_alt})
    way = path([(MIDDLE, 14), (MIDDLE, 3)], 2.0) | path([(3, 4), (9, 4)], 1.5)
    room.skin("floor", look.walked(field, way * 0.55), touched=True)
    room.fill(ring((1, 0, RAIL + 1), (11, 0, 13)) - box((4, 0, 13), (8, 0, 13)), look.floor_border)
    room.fill(box((1, 0, RAIL), (11, 0, RAIL)), look.floor_border)
    room.fill(box((5, 0, 3), (7, 0, 5)), look.floor_alt)
    room.put((MIDDLE, 0, 4), look.accent)


def rail(room: Room, look: Look) -> None:
    room.fill(box((1, FLOOR, RAIL), (3, FLOOR, RAIL)) | box((9, FLOOR, RAIL), (11, FLOOR, RAIL)), look.bars)
    for x in (4, 8):
        room.put((x, FLOOR, RAIL), look.trim.full)
        room.put((x, FLOOR + 1, RAIL), look.standing_lantern)


def spots(room: Room) -> None:
    room.spot("middle", "chest", (MIDDLE, SILL, 1), "south")
    room.spot("back_west", "chest", (3, SILL, 1), "south")
    room.spot("back_east", "chest", (9, SILL, 1), "south")
    room.spot("west", "chest", (1, SILL, 4), "east")
    room.spot("east", "chest", (11, SILL, 4), "west")
    room.spot("front_west", "barrel", (1, FLOOR, 9), "east")
    room.spot("front_east", "barrel", (11, FLOOR, 12), "west")
    room.spot("corner_west", "prop", (2, FLOOR, 2), "south")
    room.spot("corner_east", "prop", (10, FLOOR, 2), "south")
    room.spot("front_wall", "prop", (1, FLOOR, 12), "east")


def cameras(room: Room) -> None:
    eye = FLOOR + WAYS.EYE
    room.camera("chapel", (6.5, eye, 11.5), (6.5, 3.0, 1.0))
    room.camera("side", (4.0, eye, 9.4), (10.5, 2.8, 3.0))
    room.camera("niches", (6.5, eye, 5.8), (2.0, 2.6, 1.6))
    room.camera("back", (6.5, eye, 2.6), (6.5, 2.8, 14.0))


def build() -> Room:
    return preview(template(QUARTZ))
