"""What a hand-designed room must keep, whatever it looks like (RLM-781, RLM-750's rules for every room).

The rules of ``rooms/check.py`` (size, ids, connectors, markers) and of ``rooms/walk.py`` (no dark cell a mob could
spawn in), and the kit's own:

- only vanilla's blocks and ours, no TNT, lava or dispenser, no spawner, and only decorations among the entities;
- at least one doorway with a floor under it and a wall round it, of the size its jigsaw's name gives
  (``connectors.door_size``);
- no hole: a run's rooms stand in the void, so nothing open on the inside reaches the room's outer faces but the
  doorway;
- every floor can be walked to from the doorway. A patch of ``ISLAND`` cells or more that cannot is a mistake unless
  the script names it (``Room.out_of_reach``), and every marker must be within a player's reach;
- every lantern has something to stand on or to hang from: the game drops one that has not;
- every chain hangs from a full block: under a slab or a stair a gap shows (Matěj's walk, RLM-816);
- every spot a template keeps for a dungeon (``Room.spot``) can be used: on a floor, beside a cell players reach, out of
  the doorways' way, and a spawner's far enough from them that nothing waits on the doorstep.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence

from realmforge_tools.id_universe import IdUniverse
from realmforge_tools.rooms.block_states import is_full
from realmforge_tools.rooms.check import MARKERS, check_structure
from realmforge_tools.rooms.connectors import Connector, connectors, door_cells, door_size, doorway_gap
from realmforge_tools.rooms.kit.room import SPOT_KINDS, Room
from realmforge_tools.rooms.kit.shapes import box
from realmforge_tools.rooms.set_pieces import DECORATIVE_ENTITIES
from realmforge_tools.rooms.structure import AIR, HAZARDS, SPAWNER, STRUCTURE_VOID, BlockState, Pos, Structure
from realmforge_tools.rooms.walk import (
    HEADROOM,
    LIGHT_SOURCES,
    Cells,
    dark_cells,
    light_levels,
    reach,
    walkable,
)

# Markers a designed room may hold beside the ones the game knows today: the altar and the boss come with RLM-741.
KIT_MARKERS = (*MARKERS, "boss", "altar")
# What ``preview`` puts on the spots of a template, in ``art/rooms/templates/`` alone.
SPOT_MARKERS = tuple(f"spot_{kind}" for kind in SPOT_KINDS)
# Blocks between a doorway and the nearest spot, and between a doorway and the nearest spawner's.
SPOT_CLEARANCE = 2
SPAWNER_CLEARANCE = 6
NAMESPACES = ("minecraft", "realmforge")
FORBIDDEN = (*HAZARDS, SPAWNER)
# Unreachable cells side by side that count as a floor somebody forgot, not as the top of a tomb.
ISLAND = 9
# Full blocks one sees through: they close no wall against the void.
_CLEAR_SUFFIXES = ("_glass", "minecraft:glass", "minecraft:ice", "_leaves", "_grate")
# Blocks nothing stands on: too thin, or only a decoration.
_THIN_SUFFIXES = (
    "_chain",
    "lantern",
    "_bars",
    "_pane",
    "candle",
    "_skull",
    "_head",
    "_pot",
    "amethyst_cluster",
    "_amethyst_bud",
    "pointed_dripstone",
    "end_rod",
    "_button",
    "_carpet",
    "glow_lichen",
    "minecraft:lever",
    "minecraft:tripwire_hook",
    "minecraft:soul_fire",
)
# Of those, the ones a player walks through.
_WALKED_THROUGH = ("_button", "_carpet", "glow_lichen", "minecraft:lever", "minecraft:tripwire_hook")
_SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


class RoomCells(Cells):
    """A room's cells with the thin blocks a designed room is dressed with: nothing stands on a chain or a candle,
    and light passes them."""

    def __init__(self, size: Pos, states: dict[Pos, BlockState]):
        super().__init__(size, {pos: state.name for pos, state in states.items()})
        self.states = states

    @classmethod
    def of(cls, structure: Structure) -> RoomCells:
        return cls(structure.size, {block.pos: block.state for block in structure.blocks})

    def passable(self, pos: Pos) -> bool:
        return super().passable(pos) or (self.inside(pos) and self.name(pos).endswith(_WALKED_THROUGH))

    def holds(self, pos: Pos) -> bool:
        return super().holds(pos) and not self.name(pos).endswith(_THIN_SUFFIXES)

    def lets_light(self, pos: Pos) -> bool:
        return super().lets_light(pos) or self.name(pos).endswith(_THIN_SUFFIXES)

    def light_sources(self) -> list[tuple[Pos, int]]:
        """The room's light blocks with their level: by name, and for candles, campfires, lamps and copper bulbs by
        their state too."""
        found = []
        for pos, state in self.states.items():
            level = light_level(state)
            if level:
                found.append((pos, level))
        return found


def light_level(state: BlockState) -> int:
    """The block light a block gives off, as ``Blocks`` registers it."""
    name, lit = state.name, state.get("lit") == "true"
    if name in LIGHT_SOURCES:
        return LIGHT_SOURCES[name]
    if name == "minecraft:light":
        return int(state.get("level") or 15)
    if name.endswith("candle"):
        return 3 * int(state.get("candles") or 1) if lit else 0
    if name == "minecraft:campfire":
        return 15 if state.get("lit") != "false" else 0
    if name == "minecraft:soul_campfire":
        return 10 if state.get("lit") != "false" else 0
    if name == "minecraft:redstone_lamp":
        return 15 if lit else 0
    if name == "realmforge:gatewright_sealstone":
        return int(state.get("glow") or 0)
    return 0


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
    problems = check_structure(
        structure, universe, (*KIT_MARKERS, *SPOT_MARKERS) if template else KIT_MARKERS
    )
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
    dark = dark_cells(cells, light_of(cells))
    if dark:
        shown = ", ".join(_fmt(pos) for pos in dark[:4])
        problems.append(("light", f"a mob could spawn in the dark in {len(dark)} cell(s): {shown}"))
    return problems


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
    stands = walkable(cells)
    found = connectors(structure)
    starts = [connector.pos for connector in found if connector.pos in stands]
    reached = reach(cells, starts[0], stands) if starts else set()
    entries = [
        pos for connector in found for pos in door_cells(connector, *(door_size(connector.name) or (1, 1)))
    ]
    for spot in room.spots.values():
        x, y, z = spot.pos
        where = f"spot {spot.name} at {_fmt(spot.pos)}"
        if not cells.holds((x, y - 1, z)):
            problems.append((where, "stands on nothing"))
        beside = {(x + dx, y + dy, z + dz) for dx, dz in _SIDES for dy in (-1, 0, 1)}
        if not beside & reached:
            problems.append((where, "no player gets next to it"))
        clearance = SPAWNER_CLEARANCE if spot.kind == "spawner" else SPOT_CLEARANCE
        nearest = _nearest(spot.pos, entries)
        if nearest <= clearance:
            problems.append(
                (where, f"only {nearest} from a doorway: a {spot.kind} keeps more than {clearance} away")
            )
    return problems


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
