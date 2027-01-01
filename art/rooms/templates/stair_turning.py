"""A stair that turns round a square pier, six blocks up from the south doorway to the east one.

From the doorway one sees the pier and the first steps, never what waits behind the corner: up three, a landing in the
corner, up three more. At the top the way comes out on a balcony over the hall it started in, and looks down on the
doorway below.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    barrel_vault,
    box,
    hanging_lantern,
    load,
    path,
    preview,
    tiles,
)
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "stair_turning"
SIZE = (13, 13, 13)
LOW, MID, TOP = 1, 4, 7
"""A player's feet in the hall below, on the landing in the corner and on the balcony."""
PIER = box((5, LOW, 5), (7, 11, 7))


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(space())
    WAYS.courses(room, look, (4, 10))
    room.fill(PIER, look.wall)
    for x in (5, 7):
        for z in (5, 7):
            room.fill(box((x, LOW, z), (x, 11, z)), look.pillar.full)
    vaults(room, look)
    lip(room, look)
    floor(room, look)
    WAYS.flight(room, look, (2, LOW, 7), "north", 3, range(1, 5))
    WAYS.flight(room, look, (5, MID, 2), "east", 3, range(1, 5))
    balcony(room, look)
    WAYS.doorways(room, look, {"south": LOW, "east": TOP})
    for at in ((3, 4, 10), (9, 4, 10), (3, 7, 3), (10, 10, 4)):
        hanging_lantern(room, at, look.lantern, look.chain)
    room.spot("landing", "prop", (1, MID, 1), "south")
    room.spot("balcony_end", "chest", (7, TOP, 8), "east")
    cameras(room)
    room.cut = 10
    return room


def space() -> set[Pos]:
    """The hall below with the open well at its east end, the two flights, the corner between them and the balcony."""
    hall = box((1, LOW, 9), (7, 5, 11)) | box((1, LOW, 8), (7, 5, 8))
    well = box((8, LOW, 9), (11, 11, 11)) | box((7, 6, 8), (7, 11, 11))
    first = box((1, LOW, 7), (4, 8, 7)) | box((1, LOW + 1, 6), (4, 8, 6)) | box((1, LOW + 2, 5), (4, 8, 5))
    corner = box((1, MID, 1), (4, 8, 4))
    second = (
        box((5, MID, 1), (5, 11, 4)) | box((6, MID + 1, 1), (6, 11, 4)) | box((7, MID + 2, 1), (7, 11, 4))
    )
    return hall | well | first | corner | second | box((8, TOP, 1), (11, 11, 8))


def vaults(room: Room, look: Look) -> None:
    """A tunnel over each part, along the way one walks; an arch where one begins."""
    curve = arch(2, 1.7)
    parts = (
        (box((1, 4, 8), (6, 5, 11)), "x", 10.0, 4.4, (6,)),
        (box((1, 7, 1), (4, 8, 7)), "z", 3.0, 7.4, (7, 4)),
        (box((5, 10, 1), (7, 11, 4)), "x", 3.0, 10.4, (5,)),
        (box((7, 10, 1), (11, 11, 11)), "z", 9.8, 10.4, (4, 8)),
    )
    for cells, axis, middle, springing, ribs in parts:
        along = 2 if axis == "z" else 0
        free = {c for c in cells if room.open(c)}
        on_ribs = {c for c in free if c[along] in ribs}
        beam = look.ribs.laid("x" if axis == "z" else "z")
        room.sculpt(on_ribs, barrel_vault(middle, springing - 0.9, curve, axis), beam, carve=False)
        room.sculpt(free - on_ribs, barrel_vault(middle, springing, curve, axis), look.vault, carve=False)
    room.skin("ceiling", look.ceiling)


def lip(room: Room, look: Look) -> None:
    """Where the lower flight comes down into the hall, the hall's vault opens upwards, so nobody walks down into its
    edge (Matěj's change in the game, RLM-826)."""
    room.carve(box((1, 5, 8), (4, 5, 8)))
    room.fill(box((1, 6, 8), (4, 6, 8)), look.vault.stair("south", "top"))


def balcony(room: Room, look: Look) -> None:
    """The top floor reaches a block out over the hall and ends at a rail of bars, which one sees through. In the
    nook beside the pier a chest may stand in place of the rail's last block."""
    edge = {(x, TOP - 1, 9) for x in range(7, 12)}
    room.fill(edge | {(7, TOP - 1, 8)}, look.trim.full)
    room.fill({(x, TOP, z) for x, _, z in edge}, look.bars)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (0, 0))
    way = path([(6, 12), (4, 9), (2, 8), (2, 2), (9, 2), (9, 6), (12, 6)], 1.8) * 0.6
    room.skin("floor", look.walked(field, way), touched=True)
    room.fill(box((1, 0, 8), (4, 0, 8)), look.floor_border)
    room.fill(
        box((4, MID - 1, 1), (4, MID - 1, 4)) | box((8, TOP - 1, 1), (8, TOP - 1, 4)), look.floor_border
    )


def cameras(room: Room) -> None:
    room.camera("foot", (6.5, LOW + WAYS.EYE, 11.4), (2.6, 3.4, 6.0))
    room.camera("corner", (2.4, MID + WAYS.EYE, 4.4), (8.0, 7.4, 2.0))
    room.camera("balcony", (9.6, TOP + WAYS.EYE, 8.3), (8.4, 1.0, 12.4))
    room.camera("way-down", (10.6, TOP + WAYS.EYE, 2.0), (4.0, 6.4, 2.6))


def build() -> Room:
    return preview(template(QUARTZ))
