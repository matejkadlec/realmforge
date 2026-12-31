"""A hall of nine piers under groin vaults: the common fight, among columns that hide who stands behind them.

The piers stand on the doorways' middle lines, so whoever comes in sees a pier and two aisles, never the whole room. The
four bays in the middle are wide enough for a melee; the narrow ones along the walls are the way round it. One pier has
come down (``ruin``): its stump and the heap round it are the only things in the hall that are not in a row, and what one
finds the way by.
"""

from __future__ import annotations

import itertools
import math
from bisect import bisect_right

from realmforge_tools.rooms.kit import (
    QUARTZ,
    Look,
    Room,
    arch,
    box,
    column,
    disc,
    door_frame,
    hanging_lantern,
    laid,
    path,
    preview,
    ring,
    speck,
    tiles,
)

NAME = "hall_pillars"
SIZE = (21, 10, 21)
FLOOR = 1
LINES = (4, 10, 16)
"""The piers' lines, both ways; the doorways lie on the middle one."""
BAYS = (2, 7, 13, 18)
"""The middle of each bay between them."""
SPRINGING = 5
SIDES = ("north", "south", "west", "east")


def template(look: Look, name: str = NAME, doors: int = 2, ruin: tuple[int, int] | None = (16, 4)) -> Room:
    """``doors``: 2 (north and south), 3 (and west) or 4. ``ruin``: the pier that fell, by its x and z, or None."""
    if doors not in (2, 3, 4):
        raise ValueError(f"{name}: a hall has 2, 3 or 4 doorways, not {doors}")
    room = Room(name, SIZE, look=look)
    room.carve(box((1, FLOOR, 1), (19, 8, 19)))
    walls(room, look)
    responds(room, look, SIDES[:doors])
    vaults(room, look)
    floor(room, look, SIDES[:doors])
    for x in LINES:
        for z in LINES:
            if (x, z) != ruin:
                pier(room, look, x, z)
    if ruin is not None:
        fallen(room, look, *ruin)
    for side in SIDES[:doors]:
        room.doorway(side, FLOOR)
        door_frame(room, side, look.wall_trim, look.accent)
    lights(room, look)
    spots(room)
    cameras(room)
    room.cut = 5
    return room


def walls(room: Room, look: Look) -> None:
    room.skin("wall", look.wall)
    room.fill(ring((0, FLOOR, 0), (20, FLOOR, 20)), look.wall_base)
    room.fill(ring((0, SPRINGING, 0), (20, SPRINGING, 20)), look.wall_trim)


def responds(room: Room, look: Look, doors: tuple[str, ...]) -> None:
    """Where a row of piers meets a wall: half a pier, or over a doorway a bracket for the arch to land on."""
    for side in SIDES:
        for line in LINES:
            x, z = {"north": (line, 1), "south": (line, 19), "west": (1, line), "east": (19, line)}[side]
            if side in doors and line == LINES[1]:
                room.put((x, SPRINGING, z), look.pillar.stair(side, "top"))
                continue
            room.put((x, FLOOR, z), look.trim.full)
            room.fill(box((x, FLOOR + 1, z), (x, SPRINGING - 1, z)), look.pillar.full)
            room.put((x, SPRINGING, z), look.trim.full)


def spring(line: float) -> float:
    """How high a tunnel of the vaults rises at a distance along x or z: up over each bay, down on the piers' lines."""
    edges = (0.5, *(at + 0.5 for at in LINES), 20.5)
    index = min(len(edges) - 2, max(0, bisect_right(edges, line) - 1))
    left, right = edges[index], edges[index + 1]
    return arch((right - left) / 2, 3.4)(line - (left + right) / 2)


def vaults(room: Room, look: Look) -> None:
    cells = box((1, SPRINGING, 1), (19, 8, 19))
    base = SPRINGING + 0.5

    def arches(x: float, y: float, z: float) -> bool:
        """The arches from pier to pier, a block deeper than the vaults they carry."""
        if math.floor(x) in LINES:
            return (y > base - 1 + spring(z) and math.floor(z) not in LINES) or y > base
        return y > base - 1 + spring(x) or y > base + 2.4

    on_lines = {c for c in cells if c[0] in LINES or c[2] in LINES}
    room.sculpt(on_lines, arches, look.ribs, only="air", carve=False)
    room.sculpt(
        cells - on_lines, lambda x, y, z: y > base + max(spring(x), spring(z)), look.vault, carve=False
    )
    room.fill(box((1, 9, 1), (19, 9, 19)), look.ceiling)


def pier(room: Room, look: Look, x: int, z: int) -> None:
    column(room, (x, z, x, z), FLOOR, SPRINGING, look.pillar.full, look.trim)


def fallen(room: Room, look: Look, x: int, z: int) -> None:
    """A pier that broke at the height of a man: its stump, its drums where they rolled, towards the middle of the
    hall, the heap that came down after them and the hole it left in the vault."""
    dx, dz = (1 if at < LINES[1] else -1 for at in (x, z))
    for cx, cy, cz in box((x - 2, SPRINGING - 1, z - 2), (x + 2, 8, z + 2)):
        torn = math.dist((cx, cy * 0.8, cz), (x, 5.6, z)) + 1.1 * speck((cx, cy, cz), 3)
        if torn < 2.3 and 0 < cx < 20 and 0 < cz < 20:
            room.carve([(cx, cy, cz)])
    room.fill({(cx, 9, cz) for cx, _, cz in disc((x, z), 2.2, 9)}, look.rubble)
    room.put((x, FLOOR, z), look.trim.full)
    room.put((x, FLOOR + 1, z), look.pillar.full)
    room.put((x, FLOOR + 2, z), look.pillar.stair("east" if dx < 0 else "west"))
    for across, along, axis in ((1, 2, "z"), (1, 3, "z"), (2, 5, "z"), (4, 2, "x")):
        room.put((x + dx * across, FLOOR, z + dz * along), laid(look.pillar.full, axis))
    heap = (x + 0.7 * dx, z + 0.6 * dz)
    for cx, _, cz in sorted(disc(heap, 3.4, FLOOR)):
        height = 2.35 - 0.72 * math.dist((cx, cz), heap) + 0.9 * (speck((cx, cz), 8) - 0.5)
        cell = (cx, FLOOR, cz)
        if height < 0.4 or not room.open(cell):
            continue
        whole = int(height)
        for up in range(whole):
            if room.open((cx, FLOOR + up, cz)):
                room.put((cx, FLOOR + up, cz), look.rubble)
        if height - whole >= 0.4 and room.open((cx, FLOOR + whole, cz)):
            room.put((cx, FLOOR + whole, cz), look.pillar.slabs())


def lights(room: Room, look: Look) -> None:
    """A lantern in every wide bay, one in every corner, and one in the middle of each side, where the doorways are:
    bright enough for the weakest of them, soul fire."""
    wide, corners = BAYS[1:3], (BAYS[0], BAYS[3])
    for at in itertools.product(wide, wide):
        hanging_lantern(room, (at[0], 5, at[1]), look.lantern, look.chain)
    for at in itertools.product(corners, corners):
        hanging_lantern(room, (at[0], 4, at[1]), look.lantern, look.chain)
    for x, z in ((10, 2), (10, 18), (2, 10), (18, 10)):
        crown = next(y for y in range(SPRINGING, 10) if not room.open((x, y, z)))
        room.put((x, crown, z), look.ribs.full)
        hanging_lantern(room, (x, 5, z), look.lantern, look.chain)


def floor(room: Room, look: Look, doors: tuple[str, ...]) -> None:
    """Squares of tiles between bands that run from pier to pier, and the way through worn into them."""
    field = tiles(["ff", "fs"], {"f": look.floor, "s": look.floor_alt}, (1, 1))
    middle = (10.0, 10.0)
    ends = {"north": (10.0, 0.0), "south": (10.0, 20.0), "west": (0.0, 10.0), "east": (20.0, 10.0)}
    turn = {"north": (7.0, 5.0), "south": (13.0, 15.0), "west": (5.0, 7.0), "east": (15.0, 13.0)}
    ways = path(
        [ends["north"], turn["north"], (7.0, 10.0), middle, (13.0, 10.0), turn["south"], ends["south"]], 2.0
    )
    for side in doors[2:]:
        ways = ways | path([ends[side], turn[side]], 2.0)
    room.fill(box((1, 0, 1), (19, 0, 19)), look.walked(field, ways * 0.55))
    for line in LINES:
        room.fill(box((line, 0, 1), (line, 0, 19)) | box((1, 0, line), (19, 0, line)), look.floor_border)


def spots(room: Room) -> None:
    for name, x, z in (
        ("bay_northwest", 7, 7),
        ("bay_southwest", 7, 13),
        ("bay_southeast", 13, 13),
        ("between_east_piers", 13, 10),
    ):
        room.spot(name, "spawner", (x, FLOOR, z))
    room.spot("behind_the_fall", "chest", (19, FLOOR, 2), "west")
    room.spot("far_corner", "chest", (1, FLOOR, 18), "east")
    room.spot("north_wall", "barrel", (3, FLOOR, 1), "south")
    room.spot("south_wall", "barrel", (17, FLOOR, 19), "north")
    room.spot("west_respond", "prop", (1, FLOOR, 5), "east")
    room.spot("east_respond", "prop", (19, FLOOR, 15), "west")
    room.spot("south_respond", "prop", (5, FLOOR, 19), "north")
    room.spot("north_respond", "prop", (5, FLOOR, 1), "south")


def cameras(room: Room) -> None:
    eye = FLOOR + 1.62
    room.camera("aisle", (7.5, eye, 1.4), (8.5, 3.4, 18.0))
    room.camera("fall", (12.2, eye, 8.8), (17.0, 1.8, 3.5))
    room.camera("diagonal", (2.4, eye, 17.6), (13.0, 4.0, 6.0))
    room.camera("wall", (6.5, eye, 9.5), (1.0, 3.2, 14.0))


def build() -> Room:
    return preview(template(QUARTZ))
