"""What a hand-designed room must keep, whatever it looks like (RLM-781, RLM-750's rules for every room).

The rules of ``rooms/check.py`` (size, ids, connectors, markers) and of ``rooms/walk.py`` (no dark cell a mob could
spawn in), and the kit's own:

- only vanilla's blocks and ours, no TNT, lava or dispenser, and only decorations among the entities;
- at least one doorway with a floor under it and a wall round it, of the size its jigsaw's name gives
  (``connectors.door_size``);
- no hole: a run's rooms stand in the void, so nothing open on the inside reaches the room's outer faces but the
  doorway;
- every floor can be walked to from the doorway. A patch of ``ISLAND`` cells or more that cannot is a mistake unless
  the script names it (``Room.out_of_reach``), and every marker must be within a player's reach;
- every lantern has something to stand on or to hang from: the game drops one that has not;
- every chain hangs from a full block: under a slab or a stair a gap shows (Matěj's walk, RLM-816);
- every spot a template keeps for a dungeon (``Room.spot``) can be used: on a floor, beside a cell players reach, out of
  the doorways' way, and a spawner's far enough from them that nothing waits on the doorstep;
- every spawner (``Room.spawner``) spawns in the light, gets two mobs or more out in its first wave on average
  (``spawners.py``), stands as far from the doorways as its spot must, and can be broken by a player who gets next to it;
- every chest and barrel stands on something and can be opened from the front, one on a high shelf by a player who stands
  below it (``SHELF_REACH``).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from itertools import takewhile

from realmforge_tools.id_universe import IdUniverse
from realmforge_tools.rooms.block_states import DIRECTIONS, is_full
from realmforge_tools.rooms.check import ENTITY_REGISTRY, MARKERS, check_structure, markers
from realmforge_tools.rooms.connectors import Connector, connectors, door_cells, door_size, doorway_gap
from realmforge_tools.rooms.containers import BARREL, LOOT_CONTAINERS
from realmforge_tools.rooms.kit.cells import RoomCells
from realmforge_tools.rooms.kit.room import SPOT_KINDS, Room
from realmforge_tools.rooms.kit.shapes import box
from realmforge_tools.rooms.kit.spawners import first_wave_of, spawners
from realmforge_tools.rooms.set_pieces import DECORATIVE_ENTITIES
from realmforge_tools.rooms.structure import AIR, HAZARDS, STRUCTURE_VOID, BlockState, Pos, Structure
from realmforge_tools.rooms.walk import (
    HEADROOM,
    dark_cells,
    light_levels,
    reach,
    walkable,
)

# What ``preview`` puts on the spots of a template, in ``art/rooms/templates/`` alone.
SPOT_MARKERS = tuple(f"spot_{kind}" for kind in SPOT_KINDS)
# Blocks between a doorway and the nearest spot, and between a doorway and the nearest spawner's.
SPOT_CLEARANCE = 2
SPAWNER_CLEARANCE = 6
NAMESPACES = ("minecraft", "realmforge")
FORBIDDEN = HAZARDS
# The mobs a spawner's first wave must bring, on average (``spawners.first_wave``).
FIRST_WAVE = 2.0
# Blocks a player's feet may be below a chest or a barrel they open: theirs is the floor, the chest stands on a shelf.
SHELF_REACH = 3
# Unreachable cells side by side that count as a floor somebody forgot, not as the top of a tomb.
ISLAND = 9
# Full blocks one sees through: they close no wall against the void.
_CLEAR_SUFFIXES = ("_glass", "minecraft:glass", "minecraft:ice", "_leaves", "_grate", "minecraft:spawner")
_SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def light_of(cells: RoomCells) -> dict[Pos, int]:
    return light_levels(cells, cells.light_sources())


def check_room(room: Room, universe: IdUniverse, template: bool = False) -> list[tuple[str, str]]:
    """Everything wrong with the room, as (location, message) pairs. A ``template`` shown by itself may hold spot
    markers."""
    structure = room.structure()
    unreachable = [(part.low, part.high) for part in room.unreachable]
    return check_built(structure, universe, unreachable, template) + _spots(room, structure)


def check_built(
    structure: Structure,
    universe: IdUniverse,
    unreachable: Iterable[tuple[Pos, Pos]] = (),
    template: bool = False,
) -> list[tuple[str, str]]:
    """``check_room`` on the template alone: also for a room that came back from the game. ``unreachable`` holds the
    boxes nobody is meant to walk to, which the template cannot say (``scripts.check_retired`` reads them)."""
    problems = check_structure(structure, universe, (*MARKERS, *SPOT_MARKERS) if template else MARKERS)
    problems += _blocks(structure)
    cells = RoomCells.of(structure)
    found = connectors(structure)
    doors = [connector.pos for connector in found]
    if not doors:
        problems.append(("doorway", "the room has none: Room.doorway places one"))
    openings: set[Pos] = set()
    for connector in found:
        size = door_size(connector.name)
        if size is None or connector.vertical:
            problems.append(
                (
                    f"doorway {_fmt(connector.pos)}",
                    f"{connector.name} is no doorway's name: Room.doorway gives one",
                )
            )
            continue
        openings.update(door_cells(connector, *size))
        gap = doorway_gap(structure, connector, *size)
        if gap is not None:
            problems.append((f"doorway {_fmt(connector.pos)}", f"the wall round it is open at {_fmt(gap)}"))
        blocked = _blocked(cells, connector, size)
        if blocked is not None:
            problems.append(
                (f"doorway {_fmt(connector.pos)}", f"{cells.name(blocked)} stands in it at {_fmt(blocked)}")
            )
    problems += _holes(cells, doors, openings)
    problems += _reach(structure, cells, doors, {pos for low, high in unreachable for pos in box(low, high)})
    problems += _lanterns(cells)
    problems += _chains(cells)
    problems += _spawners(structure, cells, universe)
    problems += _containers(structure, cells)
    dark = dark_cells(cells, light_of(cells))
    if dark:
        shown = ", ".join(_fmt(pos) for pos in dark[:4])
        problems.append(("light", f"a mob could spawn in the dark in {len(dark)} cell(s): {shown}"))
    return problems


def check_content(structure: Structure) -> list[tuple[str, str]]:
    """What keeps a room that passes ``check_built`` out of the game (``Room.content``): a marker the game does not know,
    as one that only shows a template's spot."""
    return [
        (f"marker {name} at {_fmt(pos)}", f"the game does not know it, only {', '.join(MARKERS)}")
        for name, pos in markers(structure)
        if name not in MARKERS
    ]


def _blocks(structure: Structure) -> list[tuple[str, str]]:
    problems = []
    foreign: dict[str, Pos] = {}
    for block in structure.blocks:
        name = block.state.name
        if name.partition(":")[0] not in NAMESPACES or name in FORBIDDEN:
            foreign.setdefault(name, block.pos)
    for name, pos in sorted(foreign.items()):
        why = "a room holds none" if name in FORBIDDEN else "only vanilla's blocks and ours"
        problems.append((f"at {_fmt(pos)}", f"{name}: {why}"))
    for entity in structure.entities:
        if entity.id not in DECORATIVE_ENTITIES:
            problems.append(
                (
                    f"entity at {_fmt(entity.block_pos)}",
                    f"{entity.id}: a room holds only decorations, no mob or item",
                )
            )
    return problems


def _lanterns(cells: RoomCells) -> list[tuple[str, str]]:
    """Lanterns the game would drop, by ``Block.canSupportCenter``: the middle of the face they touch must be there."""
    problems = []
    for (x, y, z), state in sorted(cells.states.items()):
        if not state.name.endswith("lantern") or state.get("hanging") is None:
            continue
        hangs = state.get("hanging") == "true"
        holder = cells.states.get((x, y + 1 if hangs else y - 1, z))
        # Half a block, a stair's step included, leaves the middle of its cut side open.
        cut = "top" if hangs else "bottom"
        open_side = holder is not None and (
            (holder.name.endswith("_stairs") and holder.get("half") == cut)
            or (holder.name.endswith("_slab") and holder.get("type") == cut)
        )
        if holder is None or holder.name in (AIR, STRUCTURE_VOID) or open_side:
            by = "nothing" if holder is None else holder.name
            problems.append(
                (f"lantern at {_fmt((x, y, z))}", f"{'hangs from' if hangs else 'stands on'} {by}")
            )
    return problems


def _chains(cells: RoomCells) -> list[tuple[str, str]]:
    """Upright chains whose upper end no full block holds."""
    problems = []
    for (x, y, z), state in sorted(cells.states.items()):
        if not _upright_chain(state):
            continue
        holder = cells.states.get((x, y + 1, z))
        if holder is None or not (_upright_chain(holder) or is_full(holder.name)):
            by = "nothing" if holder is None else holder.name
            problems.append((f"chain at {_fmt((x, y, z))}", f"hangs from {by}, not from a full block"))
    return problems


def _upright_chain(state: BlockState) -> bool:
    return state.name.endswith("_chain") and state.get("axis") in (None, "y")


def closes(name: str) -> bool:
    """Whether a block closes a wall against the void: a full one nobody sees through."""
    return is_full(name) and not name.endswith(_CLEAR_SUFFIXES)


def _blocked(cells: RoomCells, connector: Connector, size: tuple[int, int]) -> Pos | None:
    """The first cell of a doorway that something stands in, or None: its name promises the whole opening."""
    return next((pos for pos in door_cells(connector, *size) if not cells.passable(pos)), None)


def _spots(room: Room, structure: Structure) -> list[tuple[str, str]]:
    """What keeps a dungeon from using a template's spots."""
    if not room.spots:
        return []
    problems = []
    cells = RoomCells.of(structure)
    reached, entries = _reached(structure, cells), _entries(structure)
    for spot in room.spots.values():
        x, y, z = spot.pos
        where = f"spot {spot.name} at {_fmt(spot.pos)}"
        if not cells.holds((x, y - 1, z)):
            problems.append((where, "stands on nothing"))
        if not _beside(spot.pos) & reached:
            problems.append((where, "no player gets next to it"))
        clearance = SPAWNER_CLEARANCE if spot.kind == "spawner" else SPOT_CLEARANCE
        problems += _clearance(where, spot.kind, _nearest(spot.pos, entries), clearance)
    return problems


def _clearance(where: str, kind: str, nearest: int, clearance: int) -> list[tuple[str, str]]:
    if nearest > clearance:
        return []
    return [(where, f"only {nearest} from a doorway: a {kind} keeps more than {clearance} away")]


def _reached(structure: Structure, cells: RoomCells) -> set[Pos]:
    """The standing cells a player gets to from the first doorway nothing stands in."""
    stands = walkable(cells)
    start = next((door.pos for door in connectors(structure) if door.pos in stands), None)
    return set() if start is None else reach(cells, start, stands)


def _entries(structure: Structure) -> list[Pos]:
    """The cells of every doorway's opening."""
    return [
        pos
        for connector in connectors(structure)
        for pos in door_cells(connector, *(door_size(connector.name) or (1, 1)))
    ]


def _beside(pos: Pos) -> set[Pos]:
    """The cells a player stands in who is next to ``pos``: on its four sides, a block higher or lower at most."""
    x, y, z = pos
    return {(x + dx, y + dy, z + dz) for dx, dz in _SIDES for dy in (-1, 0, 1)}


def _spawners(structure: Structure, cells: RoomCells, universe: IdUniverse) -> list[tuple[str, str]]:
    """What keeps a spawner from being a fight: vanilla lets one stand in a lit room and do nothing."""
    placed = spawners(structure)
    if not placed:
        return []
    problems = []
    reached, entries = _reached(structure, cells), _entries(structure)
    for spawner in placed:
        where = f"spawner at {_fmt(spawner.pos)}"
        if spawner.mob is None:
            problems.append((where, "spawns nothing: Room.spawner names its mob"))
            continue
        if not universe.contains(ENTITY_REGISTRY, spawner.mob):
            problems.append((where, f"there is no entity type {spawner.mob}"))
            continue
        if not spawner.any_light:
            problems.append(
                (
                    where,
                    "its first wave fails in a lit room: SpawnData and every one of SpawnPotentials need "
                    "custom_spawn_rules for light 0 to 15 (Room.spawner writes them)",
                )
            )
        if not _beside(spawner.pos) & reached:
            problems.append((where, "no player gets next to it to break it"))
        wave = first_wave_of(structure, spawner)
        if wave < FIRST_WAVE:
            capped = spawner.nearby < FIRST_WAVE
            remedy = "a higher nearby" if capped else "more open floor or a higher count"
            problems.append(
                (
                    where,
                    f"its first wave brings {wave:.2f} {spawner.mob} on average, fewer than {FIRST_WAVE:g}: "
                    f"give it {remedy}",
                )
            )
        problems += _clearance(where, "spawner", _nearest(spawner.pos, entries), SPAWNER_CLEARANCE)
    return problems


def _containers(structure: Structure, cells: RoomCells) -> list[tuple[str, str]]:
    """Chests and barrels a player cannot open, or that hang in the air."""
    placed = [(pos, state) for pos, state in sorted(cells.states.items()) if state.name in LOOT_CONTAINERS]
    if not placed:
        return []
    problems = []
    reached = _reached(structure, cells)
    for (x, y, z), state in placed:
        kind = state.name.partition(":")[2].replace("_", " ")
        where = f"{kind} at {_fmt((x, y, z))}"
        if not cells.holds((x, y - 1, z)):
            problems.append((where, "stands on nothing"))
        facing = state.get("facing") or ""
        if facing in DIRECTIONS:
            if not _in_front(cells, (x, y, z), facing) & reached:
                problems.append((where, f"no player gets in front of it, on its {facing} side"))
        elif not _beside((x, y, z)) & reached:
            problems.append((where, "no player gets next to it"))
        above = cells.name((x, y + 1, z))
        if state.name != BARREL and is_full(above) and not above.endswith(_CLEAR_SUFFIXES):
            problems.append((where, f"cannot be opened under {above}"))
    return problems


def _in_front(cells: RoomCells, pos: Pos, facing: str) -> set[Pos]:
    """The cells a player opens a container from: the one before its front and, as long as nothing is in the way, up to
    ``SHELF_REACH`` below that."""
    dx, dz = DIRECTIONS[facing]
    front = (pos[0] + dx, pos[1], pos[2] + dz)
    below = [(front[0], front[1] - down, front[2]) for down in range(SHELF_REACH + 1)]
    return {front, *takewhile(cells.passable, below)}


def _nearest(pos: Pos, entries: Sequence[Pos]) -> int:
    """How far the nearest of ``entries`` is over the floor, along the longer of x and z."""
    return min((max(abs(pos[0] - x), abs(pos[2] - z)) for x, _, z in entries), default=99)


def _holes(cells: RoomCells, doors: list[Pos], openings: set[Pos]) -> list[tuple[str, str]]:
    """Cells of the outer faces that the inside reaches through anything but full blocks, the doorways' own apart
    (``openings``)."""
    if not doors:
        return []
    sx, sy, sz = cells.size
    seen = set(doors)
    todo = deque(doors)
    holes = []
    while todo:
        x, y, z = todo.popleft()
        if (x in (0, sx - 1) or y in (0, sy - 1) or z in (0, sz - 1)) and (x, y, z) not in openings:
            holes.append((x, y, z))
        for step in (
            (x + 1, y, z),
            (x - 1, y, z),
            (x, y + 1, z),
            (x, y - 1, z),
            (x, y, z + 1),
            (x, y, z - 1),
        ):
            if step not in seen and cells.inside(step) and not closes(cells.name(step)):
                seen.add(step)
                todo.append(step)
    if not holes:
        return []
    shown = ", ".join(_fmt(pos) for pos in sorted(holes)[:4])
    return [("shell", f"{len(holes)} hole(s) to the void outside: {shown}")]


def _reach(
    structure: Structure, cells: RoomCells, doors: list[Pos], unreachable: set[Pos]
) -> list[tuple[str, str]]:
    problems: list[tuple[str, str]] = []
    if not doors:
        return problems
    stands = walkable(cells)
    for door in doors:
        if door not in stands:
            problems.append((f"doorway {_fmt(door)}", f"has no {HEADROOM} blocks of headroom over a floor"))
    start = next((door for door in doors if door in stands), None)
    if start is None:
        return problems
    reached = reach(cells, start, stands)
    for door in doors:
        if door in stands and door not in reached:
            problems.append((f"doorway {_fmt(door)}", f"cannot be walked to from the one at {_fmt(start)}"))
    left = stands - reached - unreachable
    while left:
        island = reach(cells, min(left), left)
        left -= island
        if len(island) >= ISLAND:
            problems.append(
                (
                    f"floor at {_fmt(min(island))}",
                    f"{len(island)} cells cannot be walked to from the doorway: open a way, or name them with "
                    "Room.out_of_reach (a retired room: out_of_reach in its .json)",
                )
            )
    for block in structure.blocks:
        name = (block.nbt or {}).get("metadata")
        if (block.nbt or {}).get("mode") != "DATA" or not isinstance(name, str):
            continue
        x, y, z = block.pos
        around = {(x + dx, y + dy, z + dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)}
        if not around & reached:
            problems.append((f"marker {name} at {_fmt(block.pos)}", "no player gets next to it"))
        if cells.name((x, y - 1, z)) in (STRUCTURE_VOID, AIR):
            problems.append((f"marker {name} at {_fmt(block.pos)}", "stands on nothing"))
    return problems


def _fmt(pos: Pos) -> str:
    return " ".join(str(c) for c in pos)
