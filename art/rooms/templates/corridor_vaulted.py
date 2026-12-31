"""A barrel-vaulted passage, five blocks wide: the way between two rooms, and most of a dungeon's length.

Broad enough that three can fight side by side. What keeps it from being a tube is its rhythm: every four blocks a rib
crosses the vault on brackets, a strip of the piers' stone in the wall and a band in the floor answer it, and a lantern
hangs in the bay between two ribs. A dungeon puts its things into the bays, against the walls.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    barrel_vault,
    box,
    door_frame,
    hanging_lantern,
    path,
    preview,
    tiles,
)

NAME = "corridor_vaulted"
WIDTH, HEIGHT = 7, 7
FLOOR = 1
BAY = 4
"""From one rib to the next."""


def template(look: Look, name: str = NAME, length: int = 13) -> Room:
    """``length``: 4 blocks a bay and 1 over, so the ribs lie alike from both ends: 9, 13, 17, 21, ..."""
    if length < 9 or length % BAY != 1:
        raise ValueError(f"{name}: a vaulted corridor is 9, 13, 17, ... blocks long, not {length}")
    room = Room(name, (WIDTH, HEIGHT, length), look=look)
    last = length - 1
    ribs = range(2, last, BAY)
    room.carve(box((1, FLOOR, 1), (5, 5, last - 1)))
    walls(room, look, ribs)
    vault(room, look, ribs, last)
    floor(room, look, ribs, last)
    for side in ("north", "south"):
        room.doorway(side, FLOOR)
        door_frame(room, side, look.wall_trim, look.accent)
    for z in range(4, last, BAY):
        hanging_lantern(room, (3, 4, z), look.lantern, look.chain)
    spots(room, last)
    cameras(room, last)
    room.cut = 4
    return room


def walls(room: Room, look: Look, ribs: range) -> None:
    room.skin("wall", look.wall)
    end = room.size[2] - 1
    for x in (0, 6):
        room.fill(box((x, FLOOR, 0), (x, FLOOR, end)), look.wall_base)
        room.fill(box((x, 4, 0), (x, 4, end)), look.wall_trim)
        for z in ribs:
            room.fill(box((x, FLOOR, z), (x, 4, z)), look.pillar.full)


def vault(room: Room, look: Look, ribs: range, last: int) -> None:
    """A tunnel that curves in from a man's height, and the ribs under it, each with a foot and a bracket: between
    two of them the wall lies back like a shallow niche."""
    cells = box((1, 3, 1), (5, 5, last - 1))
    tunnel = arch(2.5, 2.3)
    beam = look.ribs.laid("x")
    on_ribs = {c for c in cells if c[2] in ribs}
    room.sculpt(on_ribs, barrel_vault(3.5, 2.7, tunnel), beam, carve=False)
    room.sculpt(cells - on_ribs, barrel_vault(3.5, 3.6, tunnel), look.vault, carve=False)
    room.fill(box((1, 6, 1), (5, 6, last - 1)), look.ceiling)
    for z in ribs:
        room.put((3, 5, z), look.accent)
        for x, wall in ((1, "west"), (5, "east")):
            room.put((x, FLOOR, z), look.trim.stair(wall))


def floor(room: Room, look: Look, ribs: range, last: int) -> None:
    """A worn runner of tiles between two borders, a band of the border under every rib."""
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (2, 3))
    worn = path([(3, 0), (3, last)], 1.9) * 0.6
    room.fill(box((1, 0, 0), (5, 0, last)), look.walked(field, worn))
    for x in (1, 5):
        room.fill(box((x, 0, 1), (x, 0, last - 1)), look.floor_border)
    for z in ribs:
        room.fill(box((1, 0, z), (5, 0, z)), look.floor_border)


def spots(room: Room, last: int) -> None:
    """Turn about, west and east, each against its wall in the middle of a bay or in a rib's corner: four of the five
    blocks stay free to walk."""
    room.spot("west_first", "prop", (1, FLOOR, 4), "east")
    room.spot("east_last", "prop", (5, FLOOR, last - 4), "west")
    room.spot("east_corner", "barrel", (5, FLOOR, last - 5), "west")


def cameras(room: Room, last: int) -> None:
    eye = FLOOR + 1.62
    room.camera("along", (3.5, eye, 1.0), (3.5, eye, last))
    room.camera("bay", (4.8, eye, 2.0), (1.0, 2.0, 5.5))
    room.camera("back", (2.2, eye, last - 1.5), (4.5, 2.4, 3.0))


def build() -> Room:
    return preview(template(QUARTZ))
