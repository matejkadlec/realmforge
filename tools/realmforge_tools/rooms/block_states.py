"""Block states that depend on their neighbours: the corner shapes of stairs and the connections of walls, fences and
panes, worked out as the game does (RLM-781).

The game places a template as it is, without asking a block for its shape, so a stair saved as ``straight`` stays
straight in a corner and a wall saved without connections stands as a row of posts. ``connect`` gives every such block
of a room the state vanilla would (``StairBlock#getStairsShape``, ``WallBlock#updateShape``,
``FenceBlock#connectsTo``, ``IronBarsBlock#attachsTo``); the QA mod's GameTest ``rooms/kit_states_match_the_game``
holds the result to the game's own answer.

Python knows block names, not shapes. A block is therefore seen as its eight half-block corners (``octants``): a full
block has all of them, a slab four and a stair the ones of its facing, half and shape. Everything else has none.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import cache

from realmforge_tools.rooms.check import is_solid
from realmforge_tools.rooms.structure import AIR, BlockState, Pos

DIRECTIONS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
CLOCKWISE = {"north": "east", "east": "south", "south": "west", "west": "north"}
COUNTER_CLOCKWISE = {value: key for key, value in CLOCKWISE.items()}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}

Octant = tuple[int, int, int]
"""A corner of a block: 0 or 1 on x (west, east), y (bottom, top) and z (north, south)."""
ALL_OCTANTS: frozenset[Octant] = frozenset((x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1))

# Blocks of ours that are no full cube, by name or by the shape their name ends with; every other block of
# content/blocks/ is one.
_OURS_OPEN = frozenset(
    {
        "realmforge:realm_portal",
        "realmforge:dungeon_exit",
        "realmforge:stone_grass",
        "realmforge:tall_stone_grass",
        "realmforge:stone_bush",
    }
)
_OURS_SHAPES = (
    "_stairs",
    "_slab",
    "_wall",
    "_fence",
    "_fence_gate",
    "_door",
    "_trapdoor",
    "_button",
    "_pressure_plate",
    "_sign",
    "_shelf",
    "_leaves",
    "_sapling",
    "_pebbles",
)
# What the game takes away before anybody sees the room: a data marker is named like a full block, and is none.
_NEVER_PLACED = "minecraft:structure_block"
# Full cubes a wall, a fence or a pane never joins (Block#isExceptionForConnection), beside every kind of leaves.
_NEVER_JOINED = frozenset(
    {
        "minecraft:barrier",
        "minecraft:carved_pumpkin",
        "minecraft:jack_o_lantern",
        "minecraft:melon",
        "minecraft:pumpkin",
    }
)
# Blocks above a wall that keep its post up: thin ones that stand on its middle, and the game's own tag
# (#minecraft:wall_post_override).
_POST_KEEPERS = (
    "_torch",
    "minecraft:torch",
    "_sign",
    "_banner",
    "_pressure_plate",
    "lantern",
    "_chain",
    "minecraft:candle",
    "_candle",
    "_skull",
    "_head",
    "minecraft:end_rod",
    "minecraft:flower_pot",
    "minecraft:decorated_pot",
)


def is_stairs(state: BlockState) -> bool:
    return state.name.endswith("_stairs")


def is_slab(state: BlockState) -> bool:
    return state.name.endswith("_slab")


def is_wall(state: BlockState) -> bool:
    return state.name.endswith("_wall")


def is_pane(state: BlockState) -> bool:
    return state.name.endswith(("_pane", "_bars"))


def is_fence(state: BlockState) -> bool:
    return state.name.endswith("_fence")


@cache
def is_full(name: str) -> bool:
    """Whether a block is a full cube with six whole faces: vanilla's by name (``rooms/check.py``) and ours. A
    marker's cell is as good as air."""
    if name == _NEVER_PLACED:
        return False
    if name.startswith("realmforge:"):
        return name not in _OURS_OPEN and not name.endswith(_OURS_SHAPES)
    # A copper grate is a full cube with holes one sees through; it holds water, so it is none of the solid ones there.
    return (is_solid(name) and not name.endswith("_leaves")) or name.endswith("_grate")


@cache
def octants(state: BlockState) -> frozenset[Octant]:
    """The half-block corners a block fills: a full block, a slab or a stair; none for any other block."""
    if is_stairs(state):
        return stair_octants(
            state.get("facing") or "north", state.get("half") or "bottom", state.get("shape") or "straight"
        )
    if is_slab(state):
        kind = state.get("type") or "bottom"
        return frozenset(o for o in ALL_OCTANTS if kind == "double" or o[1] == (kind == "top"))
    return ALL_OCTANTS if is_full(state.name) else frozenset()


@cache
def stair_octants(facing: str, half: str, shape: str) -> frozenset[Octant]:
    """A stair's corners: the whole bottom (or top) layer, and of the other one the half towards ``facing``, less a
    quarter for an outer corner and with one more for an inner one."""
    whole = 0 if half == "bottom" else 1

    def on(side: str) -> frozenset[tuple[int, int]]:
        dx, dz = DIRECTIONS[side]
        return frozenset((x, z) for x in (0, 1) for z in (0, 1) if (x if dx else z) == (max(dx, dz) > 0))

    step = on(facing)
    if shape != "straight":
        turn = COUNTER_CLOCKWISE if shape.endswith("left") else CLOCKWISE
        beside = on(turn[facing])
        step = step & beside if shape.startswith("outer") else step | beside
    return frozenset(o for o in ALL_OCTANTS if o[1] == whole or (o[0], o[2]) in step)


def sturdy(state: BlockState, side: str) -> bool:
    """Whether the face on ``side`` (a horizontal direction, ``up`` or ``down``) is whole (``isFaceSturdy``)."""
    filled = octants(state)
    if len(filled) < 4:
        return False
    if side in ("up", "down"):
        face = {(x, int(side == "up"), z) for x in (0, 1) for z in (0, 1)}
    else:
        dx, dz = DIRECTIONS[side]
        at = int(max(dx, dz) > 0)
        face = {(at, y, o) if dx else (o, y, at) for y in (0, 1) for o in (0, 1)}
    return face <= filled


def stair_shape(pos: Pos, state: BlockState, at: Callable[[Pos], BlockState | None]) -> str:
    """The shape of the stair ``state`` at ``pos`` among its neighbours, as ``StairBlock#getStairsShape`` finds it."""
    facing, half = state.get("facing"), state.get("half")
    if facing is None or half is None:
        raise ValueError(f"the stair at {pos} names no facing or half: {state}")

    def stair_at(direction: str) -> BlockState | None:
        dx, dz = DIRECTIONS[direction]
        other = at((pos[0] + dx, pos[1], pos[2] + dz))
        if other is not None and is_stairs(other) and other.get("half") == half:
            return other
        return None

    def can_take(direction: str) -> bool:
        other = stair_at(direction)
        return other is None or other.get("facing") != facing

    def across(other: str) -> bool:
        return (other in ("east", "west")) != (facing in ("east", "west"))

    behind = stair_at(facing)
    if behind is not None:
        behind_facing = behind.get("facing") or facing
        if across(behind_facing) and can_take(OPPOSITE[behind_facing]):
            return "outer_left" if behind_facing == COUNTER_CLOCKWISE[facing] else "outer_right"
    front = stair_at(OPPOSITE[facing])
    if front is not None:
        front_facing = front.get("facing") or facing
        if across(front_facing) and can_take(front_facing):
            return "inner_left" if front_facing == COUNTER_CLOCKWISE[facing] else "inner_right"
    return "straight"


def with_properties(state: BlockState, **properties: str) -> BlockState:
    """``state`` with these properties set, the others as they were."""
    return BlockState(state.name, tuple(sorted({**dict(state.properties), **properties}.items())))


def connect(blocks: Mapping[Pos, BlockState]) -> dict[Pos, BlockState]:
    """``blocks`` with every stair, wall, fence and pane in the state the game gives it among its neighbours. A
    position without a block counts as air. A stair that names no facing or half gets vanilla's (north, bottom)."""
    air = BlockState(AIR)
    result = {
        pos: with_properties(state, **{"facing": "north", "half": "bottom", **dict(state.properties)})
        if is_stairs(state)
        else state
        for pos, state in blocks.items()
    }
    shapes = {pos: stair_shape(pos, state, result.get) for pos, state in result.items() if is_stairs(state)}
    for pos, shape in shapes.items():
        result[pos] = with_properties(result[pos], shape=shape)

    def at(pos: Pos) -> BlockState:
        return result.get(pos, air)

    # Panes and fences before walls, whose height asks what stands above them; walls from the top down for the same
    # reason. A side joins by the neighbour's block and its shape, never by the neighbour's own connections.
    for pos, state in blocks.items():
        if is_pane(state) or is_fence(state):
            joins = _joins_fence(state) if is_fence(state) else _joins_pane
            result[pos] = with_properties(
                state, **{side: _bool(joins(other, OPPOSITE[side])) for side, other in _around(pos, at)}
            )
    walls = sorted((pos for pos, state in blocks.items() if is_wall(state)), key=lambda p: -p[1])
    for pos in walls:
        result[pos] = _wall_state(pos, blocks[pos], at)
    return result


def _around(pos: Pos, at: Callable[[Pos], BlockState]) -> list[tuple[str, BlockState]]:
    x, y, z = pos
    return [(side, at((x + dx, y, z + dz))) for side, (dx, dz) in DIRECTIONS.items()]


def _joinable(other: BlockState, face: str) -> bool:
    return sturdy(other, face) and other.name not in _NEVER_JOINED


def _joins_gate(other: BlockState, face: str) -> bool:
    """Whether a fence gate runs in line with a neighbour on its ``face`` (``FenceGateBlock#connectsToDirection``)."""
    if not other.name.endswith("_fence_gate"):
        return False
    return ((other.get("facing") or "north") in ("east", "west")) != (face in ("east", "west"))


def _joins_pane(other: BlockState, face: str) -> bool:
    return _joinable(other, face) or is_pane(other) or is_wall(other)


def _joins_wall(other: BlockState, face: str) -> bool:
    return _joinable(other, face) or is_pane(other) or is_wall(other) or _joins_gate(other, face)


def _joins_fence(fence: BlockState) -> Callable[[BlockState, str], bool]:
    nether = fence.name == "minecraft:nether_brick_fence"

    def joins(other: BlockState, face: str) -> bool:
        same = is_fence(other) and (other.name == "minecraft:nether_brick_fence") == nether
        return _joinable(other, face) or same or _joins_gate(other, face)

    return joins


def _wall_state(pos: Pos, state: BlockState, at: Callable[[Pos], BlockState]) -> BlockState:
    """A wall's sides (``none``, ``low``, or ``tall`` under a block that covers them) and whether its post shows."""
    above = at((pos[0], pos[1] + 1, pos[2]))
    sides = {}
    for side, other in _around(pos, at):
        joined = _joins_wall(other, OPPOSITE[side])
        sides[side] = "none" if not joined else ("tall" if _covers_side(above, side) else "low")
    return with_properties(state, up=_bool(_post_shows(sides, above)), **sides)


def _covers_side(above: BlockState, side: str) -> bool:
    """Whether the block above a wall covers its arm to ``side`` (``WallBlock#isCovered`` with the arm's test
    shape, a strip that reaches just past the middle)."""
    if is_wall(above):
        return above.get(side) not in (None, "none")
    if is_fence(above) or is_pane(above):
        return above.get(side) == "true"
    return sturdy(above, "down")


def _post_shows(sides: Mapping[str, str], above: BlockState) -> bool:
    if is_wall(above) and above.get("up") != "false":
        return True
    none = {side: height == "none" for side, height in sides.items()}
    straight = none["north"] == none["south"] and none["west"] == none["east"]
    if not straight or all(none.values()):
        return True
    if sides["north"] == sides["south"] == "tall" or sides["east"] == sides["west"] == "tall":
        return False
    if is_wall(above):
        return any(above.get(side) not in (None, "none") for side in DIRECTIONS)
    return is_fence(above) or is_pane(above) or above.name.endswith(_POST_KEEPERS) or sturdy(above, "down")


def _bool(value: bool) -> str:
    return "true" if value else "false"
