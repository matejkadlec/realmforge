"""The chests and barrels of a room that a dungeon's chance tables draw from (RLM-365), and the block each leaves
behind when the draw drops it.

A candidate is a single chest or a barrel: a trapped chest can be part of a trap's redstone, and half of a double
chest cannot go alone, so both always stay. A dropped container becomes the block around it ("the surrounding floor
or wall block", Matěj): one set into a floor or a wall (four or more full blocks among its six neighbours) or one
another container stands on becomes the full block most of its neighbours are, so neither a hole nor a floating chest
is left; any other becomes air.

A ``chest`` data marker is a chest too (RLM-736): the builder puts one there, so it counts wherever a chest block does.
A room's design keeps its cell free, so a dropped one always leaves air. A ``reward`` marker (RLM-744) is such a spot
too, but in the room that ends a run it is the reward chest, which no draw drops.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from realmforge_tools.rooms.check import CHEST_MARKER, LOOT_TABLE, REWARD_MARKER, markers
from realmforge_tools.rooms.structure import AIR, BlockState, Pos, Structure, count_chests

CHEST = "minecraft:chest"
TRAPPED_CHEST = "minecraft:trapped_chest"
BARREL = "minecraft:barrel"
# The blocks a dungeon makes loot containers when it builds a room or places a set piece (RLM-290; the game's
# ``LootContainers``): every chest, a double chest's halves and trapped chests included, and every barrel.
LOOT_CONTAINERS = (CHEST, TRAPPED_CHEST, BARREL)
Kind = Literal["chest", "barrel"]
KINDS: tuple[Kind, ...] = ("chest", "barrel")
# A neighbour counts as full unless its name holds one of these (the dressing's own list, rooms/dress.py).
_NOT_FULL = (
    "slab", "stairs", "fence", "_wall", "pane", "bars", "carpet", "button", "plate", "rail", "torch", "lantern",
    "chain", "door", "sign", "banner", "leaves", "grass", "flower", "vine", "web", "snow", "water", "lava", "chest",
    "barrel", "spawner", "jigsaw", "glass", "candle", "pot", "skull", "head", "air", "structure",
)  # fmt: skip
# Below first: a container in a floor takes the floor's block when its neighbours tie.
_SIDES: tuple[Pos, ...] = ((0, -1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, 1, 0))
# Full neighbours from which a container counts as set into a floor or a wall.
_EMBEDDED = 4


@dataclass(frozen=True)
class Candidate:
    """A container the draw may drop: where it is in the template, its kind, the block it leaves behind, and whether
    it is the room's ``reward`` marker, which the room that ends a run always keeps."""

    pos: Pos
    kind: Kind
    instead: BlockState
    reward: bool = False


def candidates(structure: Structure) -> list[Candidate]:
    """The room's single chests, its ``chest`` and ``reward`` markers and its barrels, in template order (by y, x, z),
    each with the block it leaves."""
    blocks = {block.pos: block.state for block in structure.blocks}
    spots = chest_markers(structure)
    rewards = reward_markers(structure)
    found = []
    for pos, state in sorted(blocks.items(), key=lambda item: (item[0][1], item[0][0], item[0][2])):
        kind = _kind(state)
        if pos in spots:
            found.append(Candidate(pos, "chest", BlockState(AIR), pos in rewards))
        elif kind is not None:
            found.append(Candidate(pos, kind, _instead(pos, blocks, spots)))
    return found


def draw_data(found: Iterable[Candidate], tables: Mapping[Kind, Mapping[int, int]]) -> dict[str, Any]:
    """The candidates of the kinds that have a chance table, and the tables as weights by count, as the game reads them
    (``RoomContainers``): in a dungeon type's entry, and in a designed room's ``.json`` for ``/qa room show``."""
    data: dict[str, Any] = {
        "spots": [
            {
                "pos": list(candidate.pos),
                "kind": candidate.kind,
                "instead": block_state_data(candidate.instead),
            }
            | ({"reward": True} if candidate.reward else {})
            for candidate in found
            if candidate.kind in tables
        ]
    }
    for kind, table in tables.items():
        data[f"{kind}s"] = weights(table)
    return data


def weights(table: Mapping[int, int]) -> list[int]:
    """A chance table as the game reads it: the chance of each count, by count from 0."""
    return [table.get(count, 0) for count in range(max(table) + 1)]


def block_state_data(state: BlockState) -> dict[str, Any]:
    """A block state as vanilla's BlockState codec reads it."""
    data: dict[str, Any] = {"Name": state.name}
    if state.properties:
        data["Properties"] = dict(state.properties)
    return data


def chest_markers(structure: Structure) -> set[Pos]:
    """The cells of the room's chest spots: its ``chest`` markers and its ``reward`` markers."""
    return {pos for name, pos in markers(structure) if name in (CHEST_MARKER, REWARD_MARKER)}


def reward_markers(structure: Structure) -> set[Pos]:
    """The cells of the room's ``reward`` markers."""
    return {pos for name, pos in markers(structure) if name == REWARD_MARKER}


def chests(structure: Structure) -> int:
    """The room's chests as the planner counts them: its chest blocks, trapped ones included, and its ``chest``
    and ``reward`` markers."""
    return count_chests(structure) + len(chest_markers(structure))


def count(structure: Structure, kind: Kind) -> int:
    """How many candidates of ``kind`` the room holds: the most a chance table may ask it for."""
    return sum(candidate.kind == kind for candidate in candidates(structure))


def loot_containers(structure: Structure) -> int:
    """The chests, trapped chests and barrels of a room or a set piece that name no loot table of their own, and a
    room's ``chest`` and ``reward`` markers: the ones that get their dungeon type's container loot table when a run is
    built (RLM-290). Without one they would stand empty, which no container in a dungeon may (ADR 0041)."""
    return sum(
        block.state.name in LOOT_CONTAINERS and LOOT_TABLE not in (block.nbt or {})
        for block in structure.blocks
    ) + len(chest_markers(structure))


def _kind(state: BlockState) -> Kind | None:
    if state.name == BARREL:
        return "barrel"
    if state.name == CHEST and state.get("type") in (None, "single"):
        return "chest"
    return None


def _instead(pos: Pos, blocks: dict[Pos, BlockState], spots: set[Pos]) -> BlockState:
    x, y, z = pos
    full = []
    for dx, dy, dz in _SIDES:
        state = blocks.get((x + dx, y + dy, z + dz))
        if state is not None and not any(part in state.name for part in _NOT_FULL):
            full.append(state)
    above = blocks.get((x, y + 1, z))
    carries = (x, y + 1, z) in spots or (above is not None and _kind(above) is not None)
    if full and (len(full) >= _EMBEDDED or carries):
        return Counter(full).most_common(1)[0][0]
    return BlockState(AIR)
