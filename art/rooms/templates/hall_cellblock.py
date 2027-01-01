"""The cell block: two tiers of cells along both walls, and a fight on two floors.

Below, the hall runs nine wide between the bars. Above, a walkway two wide passes the upper cells on each side and looks
down into it. One flight climbs to each walkway, at opposite ends of the hall, and a footbridge joins the two in the middle,
so whoever shoots from up there can be reached from two sides. Most cells are shut for good. The others have an open door,
a front that came down or a hole in the wall to the next one, and only those are worth a look.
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
    speck,
    tiles,
)
from realmforge_tools.rooms.structure import Pos

WAYS = load("templates/_ways")
NAME = "hall_cellblock"
SIZE = (17, 11, 29)
LOW, HIGH = WAYS.FLOOR, 6
"""A player's feet in the hall and on the walkways."""
SLAB = HIGH - 1
"""The walkways' own layer."""
MIDDLE = 8
PIERS = range(2, 27, 4)
"""The piers between the cells; a cell is the three rows between two of them."""
SIDES = ("west", "east")
WALKWAYS = {"west": (4, 5), "east": (11, 12)}
FLIGHTS = {"west": (2, "south"), "east": (26, "north")}
"""The first step of each flight and the way it climbs, five steps along the wall."""
BRIDGE = (13, 15)
OPEN = {("west", LOW, 1), ("east", LOW, 4), ("east", LOW, 1), ("west", HIGH, 3), ("east", HIGH, 2)}
"""The cells whose door stands open: the side, the tier, and the number of the cell from the north."""
FALLEN = {("west", LOW, 4)}
"""The cells whose front came down."""
HOLES = {("east", LOW, 1), ("west", HIGH, 3)}
"""The cells with a hole in the wall to the next one south, whose own door is shut."""
Cell = tuple[str, int, int]


def first(index: int) -> int:
    return PIERS[index] + 1


def cells() -> list[Cell]:
    """Every cell there is. The pair in each corner is missing: a flight runs there, or a plain wall stands."""
    return [(side, tier, index) for side in SIDES for tier in (LOW, HIGH) for index in range(1, 5)]


def middle(cell: Cell) -> Pos:
    """The middle of a cell, against its back wall."""
    side, tier, index = cell
    return (1 if side == "west" else 15, tier, first(index) + 1)


def entered() -> set[Cell]:
    return OPEN | FALLEN | {(side, tier, index + 1) for side, tier, index in HOLES}


def shut() -> list[Cell]:
    """The cells nobody gets into: a dungeon puts only scenery there."""
    return [cell for cell in cells() if cell not in entered()]


def template(look: Look, name: str = NAME) -> Room:
    room = Room(name, SIZE, look=look)
    room.carve(box((4, LOW, 1), (12, 9, 27)))
    for side, tier, index in cells():
        near, far = (1, 3) if side == "west" else (13, 15)
        room.carve(box((near, tier, first(index)), (far, tier + 2, first(index) + 2)))
    WAYS.courses(room, look, (4, 9))
    for x in (3, 13):
        for z in PIERS:
            room.fill(box((x, LOW, z), (x, 9, z)), look.pillar.full)
    roof(room, look)
    floor(room, look)
    for side in SIDES:
        walkway(room, look, side)
        z, towards = FLIGHTS[side]
        climb(room, look, side, z, towards)
    bridge(room, look)
    for cell in cells():
        front(room, look, cell)
    for side, tier, index in HOLES:
        hole(room, look, side, tier, PIERS[index + 1])
    WAYS.doorways(room, look, {"north": LOW, "south": LOW})
    lights(room, look)
    spots(room)
    cameras(room)
    room.cut = 9
    return room


def roof(room: Room, look: Look) -> None:
    """Beams from wall to wall over the piers, and flat arches between them."""
    edges = (-1.0, *(z + 0.5 for z in PIERS), 30.0)
    beam = look.ribs.laid("x")
    for z in PIERS:
        room.fill(box((4, 9, z), (12, 9, z)), beam.full)
    free = {c for c in box((4, 9, 1), (12, 9, 27)) if room.open(c)}
    room.sculpt(free, lambda x, y, z: y > 9.0 + WAYS.bays(edges, 1.1, z), look.vault, carve=False)
    room.fill(box((4, 10, 1), (12, 10, 27)), look.ceiling)


def floor(room: Room, look: Look) -> None:
    field = tiles(["fsf", "sfs"], {"f": look.floor, "s": look.floor_alt}, (1, 1))
    ways = path([(MIDDLE, 0), (MIDDLE, 28)], 2.3) | path([(MIDDLE, 3), (4.5, 1)], 1.6)
    ways = ways | path([(MIDDLE, 25), (11.5, 27)], 1.6)
    room.skin("floor", look.floor_alt, touched=True)
    room.fill(box((4, 0, 1), (12, 0, 27)), look.walked(field, ways * 0.6))
    for z in PIERS:
        room.fill(box((4, 0, z), (12, 0, z)), look.floor_border)


def walkway(room: Room, look: Look, side: str) -> None:
    """Two blocks of floor along the upper cells from the head of the flight to the far wall, on brackets, with a railing
    that is broken in places."""
    wall, lip = WALKWAYS[side] if side == "west" else WALKWAYS[side][::-1]
    rows = range(7, 28) if side == "west" else range(1, 22)
    worn = look.walked(look.floor, path([(wall, rows[0]), (wall, rows[-1])], 1.6) * 0.5)
    for z in rows:
        room.put((wall, SLAB, z), worn)
        room.put((lip, SLAB, z), look.trim.full)
        if z in PIERS:
            room.put((wall, SLAB - 1, z), look.ribs.stair(side, "top"))
    over = lip + (1 if side == "west" else -1)
    whole = [z for z in rows if not BRIDGE[0] <= z <= BRIDGE[1] and speck((over, z // 2), 5) < 0.72]
    WAYS.railing(room, look, [(over, HIGH, z) for z in whole], side)


def climb(room: Room, look: Look, side: str, start: int, towards: str) -> None:
    """A flight up to a walkway: stone steps on a wall like the hall's own."""
    columns = WALKWAYS[side]
    WAYS.flight(room, look, (0, LOW, start), towards, 5, range(columns[0], columns[1] + 1))
    step = 1 if towards == "south" else -1
    for i in range(2, 5):
        for x in columns:
            room.put((x, LOW, start + step * i), look.wall_base)
            room.fill([(x, y, start + step * i) for y in range(LOW + 1, LOW + i - 1)], look.wall)


def bridge(room: Room, look: Look) -> None:
    """The footbridge between the walkways, two blocks of floor between its railings and a beam under each edge."""
    low, high = WALKWAYS["west"][1] + 1, WALKWAYS["east"][0] - 1
    room.fill(box((low, SLAB, BRIDGE[0]), (high, SLAB, BRIDGE[1])), look.ribs.laid("x").full)
    room.fill(box((low, SLAB, 14), (high, SLAB, 14)), look.floor)
    WAYS.railing(room, look, [(x, HIGH, BRIDGE[0] - 1) for x in range(low, high + 1)], "south")
    WAYS.railing(room, look, [(x, HIGH, BRIDGE[1] + 1) for x in range(low, high + 1)], "north")


def front(room: Room, look: Look, cell: Cell) -> None:
    """Bars from pier to pier. An open cell keeps one row of them, and its door stands against the wall inside; of a front
    that came down a stump is left, and the heap."""
    side, tier, index = cell
    north = first(index)
    x, inside = (3, 2) if side == "west" else (13, 14)
    if cell in FALLEN:
        room.fill([(x, tier, north), (x, tier + 1, north), (x, tier + 2, north + 2)], look.bars)
        WAYS.heap(room, look, (x + (1 if side == "west" else -1), north + 2.6), 1.9, 0.8, 3)
        room.carve(box((min(x, inside) - 1, tier, north + 1), (max(x, inside) + 2, tier + 2, north + 1)))
        return
    if cell not in OPEN:
        room.fill(box((x, tier, north), (x, tier + 2, north + 2)), look.bars)
        return
    for at in (x, inside):
        room.fill(box((at, tier, north), (at, tier + 2, north)), look.bars)


def hole(room: Room, look: Look, side: str, tier: int, z: int) -> None:
    """A hole in the wall between two cells, wide enough for one man, with what fell out of it."""
    near, far = (2, 1) if side == "west" else (14, 15)
    room.carve(box((near, tier, z), (near, tier + 2, z)) | {(far, tier + 1, z)})
    room.put((far, tier, z), look.rubble)
    room.put((far, tier, z + 1), look.pillar.slabs())


def lights(room: Room, look: Look) -> None:
    """Under the walkways one before every cell, and over the hall a row that lights both upper tiers; its first and its
    last hang low, for the doorways and the feet of the flights."""
    for z in PIERS[:-1]:
        for x in (WALKWAYS["west"][1], WALKWAYS["east"][0]):
            if room.open((x, SLAB - 1, z + 2)) and not room.open((x, SLAB, z + 2)):
                hanging_lantern(room, (x, SLAB - 1, z + 2), look.lantern, look.chain)
        over = {4: (SLAB, 2), 24: (SLAB, 26)}.get(z + 2, (HIGH + 1, z + 2))
        hanging_lantern(room, (MIDDLE, *over), look.lantern, look.chain)


def spots(room: Room) -> None:
    room.spot("west_cell_below", "spawner", (2, LOW, first(1) + 1))
    room.spot("east_cell_below", "spawner", (14, LOW, first(4) + 1))
    room.spot("west_walkway", "spawner", (4, HIGH, 18))
    room.spot("east_walkway", "spawner", (12, HIGH, 10))
    room.spot("west_cell_above", "chest", middle(("west", HIGH, 4)), "east")
    room.spot("east_cell_above", "chest", middle(("east", HIGH, 2)), "west")
    room.spot("fallen_cell", "barrel", middle(("west", LOW, 4)), "east")
    room.spot("through_the_hole", "barrel", (15, LOW, first(2) + 2), "west")
    room.spot("west_cell_back", "prop", (1, LOW, first(1) + 2), "east")
    room.spot("open_cell_above", "prop", (1, HIGH, first(3)), "east")
    room.spot("northeast", "prop", (12, LOW, 4), "west")
    room.spot("southwest", "prop", (4, LOW, 24), "east")


def cameras(room: Room) -> None:
    low, high = LOW + WAYS.EYE, HIGH + WAYS.EYE
    room.camera("hall", (8.5, low, 27.4), (8.0, 4.4, 6.0))
    room.camera("walkway", (5.0, high, 26.4), (6.6, 5.6, 6.0))
    room.camera("from-above", (12.2, high, 20.6), (3.5, 1.6, 9.0))
    room.camera("way-up", (7.4, low, 1.6), (3.6, 5.4, 9.0))
    room.camera("fallen-front", (7.6, low, 17.6), (2.0, 1.6, 20.6))
    room.camera("hole", (13.2, low, 7.6), (14.8, 1.9, 12.4))


def build() -> Room:
    return preview(template(QUARTZ))
