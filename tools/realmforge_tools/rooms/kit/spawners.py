"""How many mobs a spawner gets out: the first wave of a room's spawners, worked out before anybody plays (RLM-819).

A wave is ``SpawnCount`` tries (``BaseSpawner#serverTick``). Each one takes a point round the spawner, on x and z the
difference of two random numbers times ``SpawnRange`` (so near the spawner more often than far from it), on y the
spawner's own height or one block below or above it, and gives up when the mob's box meets a block there. Over a floor the
lower third of the tries is therefore always lost, and whatever stands round the spawner costs more. ``first_wave`` adds up
the rest. A wave also ends as soon as ``MaxNearbyEntities`` of its mobs stand near the spawner, so ``first_wave_of`` never
counts more than that. The mobs of a wave stand in each other's way too, which it leaves out, so a real wave is a little smaller:
by a twentieth to a tenth for zombies and skeletons, by up to a fifth for the broad Hewn Sentinel (``RoomKitGameTests``
measures it).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from typing import Any

from realmforge_tools.formats.nbt import NbtList
from realmforge_tools.project import REPO_ROOT
from realmforge_tools.rooms.block_states import ALL_OCTANTS, DIRECTIONS, is_fence, is_pane, is_wall, octants
from realmforge_tools.rooms.check import FLUID_BLOCKS
from realmforge_tools.rooms.kit.cells import RoomCells
from realmforge_tools.rooms.structure import SPAWNER, BlockState, Pos, Structure
from realmforge_tools.schema.mob import SLIME, SLIME_SIZES
from realmforge_tools.yamlio import load_yaml

# A person's box, which most of vanilla's monsters share (a skeleton is four hundredths taller, which no block notices).
PERSON = (0.6, 1.95)
# The boxes of vanilla's other monsters: width and height as ``EntityTypes`` registers them, a slime's at its spawn scale.
_VANILLA_SIZES = {
    "blaze": (0.6, 1.8),
    "breeze": (0.6, 1.77),
    "camel_husk": (1.7, 2.375),
    "cave_spider": (0.7, 0.5),
    "creaking": (0.9, 2.7),
    "creeper": (0.6, 1.7),
    "elder_guardian": (1.9975, 1.9975),
    "enderman": (0.6, 2.9),
    "endermite": (0.4, 0.3),
    "ghast": (4.0, 4.0),
    "giant": (3.6, 12.0),
    "guardian": (0.85, 0.85),
    "hoglin": (1.3965, 1.4),
    "magma_cube": (2.08, 2.08),
    "phantom": (0.9, 0.5),
    "ravager": (1.95, 2.2),
    "shulker": (1.0, 1.0),
    "silverfish": (0.4, 0.3),
    "slime": (2.08, 2.08),
    "spider": (1.4, 0.9),
    "vex": (0.4, 0.8),
    "warden": (0.9, 2.9),
    "wither": (0.9, 3.5),
    "wither_skeleton": (0.7, 2.4),
    "zoglin": (1.3965, 1.4),
    "zombie_horse": (1.3965, 1.6),
}
# Mobs that come in water too (``Mob#checkSpawnObstruction``); for any other a wave's point in water is lost.
_IN_WATER = frozenset({"minecraft:drowned", "minecraft:guardian", "minecraft:elder_guardian"})
# A box's low and high corner.
Box = tuple[tuple[float, float, float], tuple[float, float, float]]
# Steps of the grid of points in a block.
_STEPS = 4


@dataclass(frozen=True)
class Spawner:
    """A spawner of a room as its block entity says it: the mob, the tries of a wave and how far they reach, how many
    mobs near it end a wave, and whether the mob, and every one it turns to later, comes at any light
    (``custom_spawn_rules``)."""

    pos: Pos
    mob: str | None
    count: int
    spawn_range: int
    nearby: int
    any_light: bool


def spawners(structure: Structure) -> list[Spawner]:
    """The room's spawners, in template order. What the block entity does not say is vanilla's."""
    found = []
    for block in sorted(structure.blocks, key=lambda b: b.pos):
        if block.state.name != SPAWNER:
            continue
        data = block.nbt or {}
        first = data.get("SpawnData") or {}
        potentials = data.get("SpawnPotentials")
        later = [entry.get("data") or {} for entry in (potentials.items if potentials else ())]
        found.append(
            Spawner(
                block.pos,
                (first.get("entity") or {}).get("id"),
                _int(data.get("SpawnCount"), 4),
                _int(data.get("SpawnRange"), 4),
                _int(data.get("MaxNearbyEntities"), 6),
                all(_any_light(each) for each in (first, *later)),
            )
        )
    return found


def _int(value: Any, usual: int) -> int:
    return usual if value is None else int(getattr(value, "value", value))


def _any_light(spawn_data: dict[str, Any]) -> bool:
    """Whether spawn data lets its mob come at any light. A limit the rules leave out is vanilla's, 0 to 15."""
    rules = spawn_data.get("custom_spawn_rules")
    if rules is None:
        return False
    return all(_limit(rules.get(name)) == (0, 15) for name in ("block_light_limit", "sky_light_limit"))


def _limit(limit: Any) -> tuple[int, int]:
    """The lowest and the highest light of a limit, in each form the game reads (``ExtraCodecs.intervalCodec``): with
    both ends named, as ``Room.spawner`` writes it, or as the game saves it, a list of the two or one number for both."""
    if limit is None:
        return 0, 15
    if isinstance(limit, dict):
        return _int(limit.get("min_inclusive"), 0), _int(limit.get("max_inclusive"), 15)
    if isinstance(limit, NbtList):
        low, high = limit.items
        return _int(low, 0), _int(high, 15)
    return _int(limit, 0), _int(limit, 15)


@cache
def mob_size(mob: str) -> tuple[float, float]:
    """A mob's width and height: ours from ``content/mobs/``, vanilla's from the table, and a person's for any other."""
    namespace, _, name = mob.partition(":")
    if namespace == "minecraft":
        return _VANILLA_SIZES.get(name, PERSON)
    file = REPO_ROOT / "content" / "mobs" / f"{name}.yaml"
    if namespace != "realmforge" or not file.is_file():
        return PERSON
    mob = load_yaml(file)
    size = mob["size"]
    if mob["archetype"] == SLIME:  # its YAML has the smallest's, and it may come as the largest
        return size["width"] * max(SLIME_SIZES), size["height"] * max(SLIME_SIZES)
    return float(size["width"]), float(size["height"])


def first_wave(
    structure: Structure,
    pos: Pos,
    count: int,
    spawn_range: int,
    size: tuple[float, float] = PERSON,
    in_water: bool = False,
) -> float:
    """How many mobs of ``size`` (width, height) the spawner at ``pos`` gets out in its first wave, on average:
    ``count`` times the share of its points where the box is free, over a grid of a quarter block. A block that is
    neither passable nor a slab, a stair, a pane, bars or an open trapdoor counts as a full one, so a room full of candles
    gets out a little more. Water is full as well, but not for a mob that comes ``in_water``."""
    filled = _filled(structure, in_water)
    width, height = size
    # Along one axis: the middle of every step of the grid, and how likely the difference of two random numbers is there.
    steps = [(i + 0.5) / _STEPS for i in range(-spawn_range * _STEPS, spawn_range * _STEPS)]
    weights = [spawn_range - abs(step) for step in steps]
    free = 0.0
    for up in (-1, 0, 1):
        for dx, wx in zip(steps, weights, strict=True):
            for dz, wz in zip(steps, weights, strict=True):
                low = (pos[0] + 0.5 + dx - width / 2, pos[1] + up, pos[2] + 0.5 + dz - width / 2)
                if _is_free(filled, structure.size, low, (width, height, width)):
                    free += wx * wz
    return count * free / (3 * sum(weights) ** 2)


@dataclass(frozen=True)
class _Filled:
    """What a mob's box meets: the half blocks something stands in, by their place on a grid twice as fine as the blocks',
    and the boxes of what is thinner than that, by cell."""

    halves: set[Pos]
    thin: dict[Pos, tuple[Box, ...]]


def _filled(structure: Structure, in_water: bool) -> _Filled:
    cells = RoomCells.of(structure)
    halves, thin = set(), {}
    for pos, state in cells.states.items():
        if cells.passable(pos) or (in_water and state.name in FLUID_BLOCKS):
            continue
        boxes = _thin(state)
        if boxes:
            thin[pos] = tuple(
                (
                    tuple(c + v for c, v in zip(pos, low, strict=True)),
                    tuple(c + v for c, v in zip(pos, high, strict=True)),
                )
                for low, high in boxes
            )
            continue
        for x, y, z in octants(state) or ALL_OCTANTS:
            halves.add((2 * pos[0] + x, 2 * pos[1] + y, 2 * pos[2] + z))
        if _tall(state):
            halves.update((2 * pos[0] + x, 2 * pos[1] + 2, 2 * pos[2] + z) for x in (0, 1) for z in (0, 1))
    return _Filled(halves, thin)


def _thin(state: BlockState) -> list[Box]:
    """The boxes of a pane, of bars and of an open trapdoor inside their cell (``IronBarsBlock``: a post two sixteenths
    thick and an arm to every side it joins; ``TrapDoorBlock``: three sixteenths on the side it faces away from)."""
    if is_pane(state):
        sides = [DIRECTIONS[side] for side in DIRECTIONS if state.get(side) == "true"]
        return [_slab((0, 0), 1 / 16, 1 / 16), *(_slab(side, 1 / 2, 1 / 16) for side in sides)]
    if state.name.endswith("_trapdoor") and state.get("open") == "true":
        dx, dz = DIRECTIONS[state.get("facing") or "north"]
        return [_slab((-dx, -dz), 3 / 16, 1 / 2)]
    return []


def _slab(side: tuple[int, int], deep: float, half: float) -> Box:
    """An upright box as high as its cell: from the edge on ``side`` ``deep`` into the cell and ``half`` to both sides of the
    middle line, or round the middle for no side."""
    spans = []
    for along in side:
        if along:
            spans.append((1 - deep, 1.0) if along > 0 else (0.0, deep))
        else:
            spans.append((0.5 - half, 0.5 + half))
    return (spans[0][0], 0.0, spans[1][0]), (spans[0][1], 1.0, spans[1][1])


def _tall(state: BlockState) -> bool:
    """Whether a block stops a mob for half a block above it."""
    return is_wall(state) or is_fence(state) or state.name.endswith("_fence_gate")


def _is_free(
    filled: _Filled, room: Pos, low: tuple[float, float, float], size: tuple[float, float, float]
) -> bool:
    """Whether a box meets nothing. Outside the room is no free place, though the game finds the void there."""
    high = tuple(start + length for start, length in zip(low, size, strict=True))
    spans = []
    for start, stop, end in zip(low, high, room, strict=True):
        first, last = _floor(2 * start), _ceil(2 * stop)
        if first < 0 or last > 2 * end:
            return False
        spans.append(range(first, last))
    if any((x, y, z) in filled.halves for x in spans[0] for y in spans[1] for z in spans[2]):
        return False
    cells = [range(span.start // 2, (span.stop + 1) // 2) for span in spans]
    return not any(
        all(a < d and c < b for a, b, c, d in zip(low, high, *box, strict=True))
        for x in cells[0]
        for y in cells[1]
        for z in cells[2]
        for box in filled.thin.get((x, y, z), ())
    )


def _floor(value: float) -> int:
    return int(value // 1)


def _ceil(value: float) -> int:
    return -int(-value // 1)


def spawner_views(structure: Structure) -> list[dict[str, object]]:
    """What a room's ``.json`` says about its spawners."""
    return [
        {
            "at": list(spawner.pos),
            "mob": spawner.mob,
            "first_wave": round(first_wave_of(structure, spawner), 2),
        }
        for spawner in spawners(structure)
    ]


def first_wave_of(structure: Structure, spawner: Spawner) -> float:
    """``first_wave`` of a spawner as it stands in the room: for its own mob, and never more than may stand near it."""
    size = PERSON if spawner.mob is None else mob_size(spawner.mob)
    in_water = spawner.mob in _IN_WATER
    wave = first_wave(structure, spawner.pos, spawner.count, spawner.spawn_range, size, in_water)
    return min(wave, float(spawner.nearby))
