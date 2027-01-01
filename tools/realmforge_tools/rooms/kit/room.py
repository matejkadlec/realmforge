"""The canvas of a hand-designed room (RLM-781): a script fills it, the kit checks it and writes one ``.nbt``.

A room starts as a solid box of rock, and a script carves the space out of it. So a wall is never forgotten, and the
order is the one a room is designed in: the space first, then what its surfaces are made of (``skin``), then columns,
arches and pictures, then the small things. Coordinates are the template's: x to the east, y up, z to the south, from
0. "Inside" is everything a script carved.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from realmforge_tools.formats import nbt
from realmforge_tools.project import DATA_VERSION
from realmforge_tools.rooms.block_states import (
    ALL_OCTANTS,
    DIRECTIONS,
    OPPOSITE,
    Octant,
    connect,
    is_full,
    stair_octants,
)
from realmforge_tools.rooms.check import STRUCTURE_BLOCK
from realmforge_tools.rooms.connectors import COMMON_DOOR, door_name
from realmforge_tools.rooms.containers import BARREL, CHEST, TRAPPED_CHEST
from realmforge_tools.rooms.importer import SPAWNER, spawner_data
from realmforge_tools.rooms.kit.look import Look
from realmforge_tools.rooms.kit.materials import Family, Material, block
from realmforge_tools.rooms.kit.pictures import EMPTY, Picture
from realmforge_tools.rooms.kit.shapes import Solid
from realmforge_tools.rooms.set_pieces import transform, transform_state
from realmforge_tools.rooms.structure import (
    AIR,
    JIGSAW,
    BlockState,
    Pos,
    Structure,
    StructureBlock,
    StructureEntity,
)
from realmforge_tools.schema.room import RoomDef

EMPTY_POOL = "minecraft:empty"
_AIR = BlockState(AIR)
# What a room without a look is made of.
ROCK = "realmforge:vaultstone"
THRESHOLD = "realmforge:coreslate"
SPOT_KINDS = ("chest", "barrel", "spawner", "prop")
# What skin() calls a face of the rock, by the step from the rock to the open cell beside it.
FACES = {
    "floor": ((0, 1, 0),),
    "ceiling": ((0, -1, 0),),
    "wall": tuple((dx, 0, dz) for dx, dz in DIRECTIONS.values()),
    **{side: ((-dx, 0, -dz),) for side, (dx, dz) in DIRECTIONS.items()},
}
"""``floor``, ``ceiling`` and ``wall`` (all four sides), or the wall on one side of the room: ``north`` is the wall a
person sees who looks north."""


@dataclass(frozen=True)
class Camera:
    """A view of the room for the screenshots (``REALMFORGE_QA_ROOM_SHOTS``): from ``eye``, looking at ``at``."""

    name: str
    eye: tuple[float, float, float]
    at: tuple[float, float, float]
    fov: int = 70


@dataclass(frozen=True)
class OutOfReach:
    """A box of cells players see but cannot walk to, both corners included, and why that is meant."""

    low: Pos
    high: Pos
    why: str


@dataclass(frozen=True)
class Spot:
    """A place a template keeps for a dungeon: the cell a chest, a barrel, a spawner or a prop would take, and the way
    its front looks. A spot is empty until the dungeon's own script puts something there."""

    name: str
    kind: str
    pos: Pos
    facing: str | None = None


class Room:
    """A room under construction. Everything a script does goes through ``put`` in the end. ``look`` is the dungeon's
    (``look.py``): it gives the rock and the size and threshold of the doorways."""

    def __init__(self, name: str, size: Pos, rock: Material | None = None, look: Look | None = None):
        self.name = name
        self.size = size
        self.look = look
        if rock is None:
            rock = look.rock if look is not None else ROCK
        sx, sy, sz = size
        self.blocks: dict[Pos, BlockState] = {}
        self.data: dict[Pos, dict[str, Any]] = {}
        self.entities: list[StructureEntity] = []
        self.cameras: list[Camera] = []
        self.unreachable: list[OutOfReach] = []
        self.markers: list[tuple[str, Pos]] = []
        self.doors: list[tuple[str, Pos]] = []
        self.spots: dict[str, Spot] = {}
        self.cut: int | None = None
        self.sidecar: RoomDef | None = None
        self.rock: set[Pos] = set()
        for y in range(sy):
            for x in range(sx):
                for z in range(sz):
                    self.blocks[x, y, z] = block(rock, (x, y, z))
                    self.rock.add((x, y, z))

    # --- single blocks ----------------------------------------------------------------------------------------------

    def inside(self, pos: Pos) -> bool:
        return all(0 <= c < s for c, s in zip(pos, self.size, strict=True))

    def __getitem__(self, pos: Pos) -> BlockState:
        return self.blocks.get(pos, _AIR)

    def open(self, pos: Pos) -> bool:
        """Whether a cell of the room is air."""
        return self.inside(pos) and self.blocks[pos].name == AIR

    def put(self, pos: Pos, material: Material, data: dict[str, Any] | None = None) -> None:
        if not self.inside(pos):
            raise ValueError(f"{self.name}: {pos} lies outside the room's size {self.size}")
        self.blocks[pos] = block(material, pos)
        self.rock.discard(pos)
        if data is None:
            self.data.pop(pos, None)
        else:
            self.data[pos] = data

    # --- many blocks ------------------------------------------------------------------------------------------------

    def fill(self, cells: Iterable[Pos], material: Material, only: str | None = None) -> None:
        """Puts ``material`` into ``cells``; with ``only`` just into the cells that are ``air``, ``rock`` (never
        touched yet) or ``solid`` (anything but air)."""
        for pos in sorted(cells):
            if only is not None and not self._is(pos, only):
                continue
            self.put(pos, material)

    def carve(self, cells: Iterable[Pos]) -> None:
        self.fill(cells, _AIR)

    def _is(self, pos: Pos, kind: str) -> bool:
        if not self.inside(pos):
            return False
        return {"air": self.open(pos), "rock": pos in self.rock, "solid": not self.open(pos)}[kind]

    def skin(
        self,
        face: str,
        material: Material,
        within: Collection[Pos] | None = None,
        touched: bool = False,
        depth: int = 1,
    ) -> set[Pos]:
        """Gives the rock behind a kind of surface (``FACES``) its material: the floor's top blocks, a wall's face,
        a ceiling. Only blocks no call has touched yet, unless ``touched``; ``depth`` blocks deep. Returns them."""
        found = set()
        for pos in within if within is not None else self.blocks:
            if self.open(pos) or not self.inside(pos) or not is_full(self.blocks[pos].name):
                continue
            for step in FACES[face]:
                if not self.open((pos[0] + step[0], pos[1] + step[1], pos[2] + step[2])):
                    continue
                for i in range(depth):
                    behind = (pos[0] - step[0] * i, pos[1] - step[1] * i, pos[2] - step[2] * i)
                    if self.inside(behind) and (touched or behind in self.rock):
                        found.add(behind)
        self.fill(found, material)
        return found

    def sculpt(
        self,
        cells: Iterable[Pos],
        solid: Solid,
        family: Family,
        *,
        only: str | None = None,
        carve: bool = True,
    ) -> None:
        """Shapes ``cells`` like ``solid``: each becomes the full block, slab or stair of ``family`` that fits the
        shape best at its eight corners, or air where little of it is stone. Without ``carve`` a cell the shape
        leaves open stays as it was, and a full block it takes only a part of becomes a full one of ``family``: an
        arch set into a wall opens no slits in it."""
        for x, y, z in sorted(cells):
            if only is not None and not self._is((x, y, z), only):
                continue
            filled = frozenset(
                (i, j, k)
                for i, j, k in ALL_OCTANTS
                if solid(x + 0.25 + i / 2, y + 0.25 + j / 2, z + 0.25 + k / 2)
            )
            shape = _fit(filled)
            if shape is not None and not carve and is_full(self.blocks[x, y, z].name):
                shape = "full"
            if shape is None:
                if carve:
                    self.put((x, y, z), _AIR)
            elif shape == "full":
                self.put((x, y, z), family.full)
            elif shape in ("bottom", "top"):
                self.put((x, y, z), family.slabs(shape))
            else:
                facing, half = shape.split()
                self.put((x, y, z), family.stair(facing, half))

    def copy(self, cells: Iterable[Pos], origin: Pos, to: Pos, turns: int = 0, mirror: bool = False) -> None:
        """Copies ``cells`` with their blocks: the block at ``origin`` lands at ``to``, the others turned about it
        ``turns`` times clockwise, after a flip of east and west when ``mirror``. Walls and stairs follow."""
        moved = []
        for pos in sorted(cells):
            dx, dz = transform(pos[0] - origin[0], pos[2] - origin[2], turns, mirror)
            state = transform_state(self.blocks[pos], turns, mirror)
            moved.append(((to[0] + dx, to[1] + pos[1] - origin[1], to[2] + dz), state, self.data.get(pos)))
        for pos, state, data in moved:
            self.put(pos, state, data)

    def mirrored(self, cells: Iterable[Pos], axis: str = "x") -> None:
        """Copies ``cells`` to the other half of the room: across its middle line, east to west for ``x``, north to
        south for ``z``."""
        sx, _, sz = self.size
        turns = 0 if axis == "x" else 2
        to = (sx - 1, 0, 0) if axis == "x" else (0, 0, sz - 1)
        self.copy(cells, (0, 0, 0), to, turns, mirror=True)

    def hang(self, picture: Picture, wall: str, at: Pos) -> set[Pos]:
        """Sets a picture into the wall on the ``wall`` side of the room (``north`` for the one a person sees who
        looks north). ``at`` is the wall block of its top left pixel, as that person sees it. An ink cut into the
        wall leaves air in front of it; one that stands out fills every cell from there to the wall. Returns the
        cells."""
        into = DIRECTIONS[wall]
        right = DIRECTIONS[{"north": "east", "east": "south", "south": "west", "west": "north"}[wall]]
        cells = set()
        for row, line in enumerate(picture.rows):
            for column, char in enumerate(line):
                if char == EMPTY:
                    continue
                ink = picture.inks[char]
                face = (at[0] + right[0] * column, at[1] - row, at[2] + right[1] * column)
                for depth in range(min(ink.depth, 0), max(ink.depth + 1, 0)):
                    pos = (face[0] + into[0] * depth, face[1], face[2] + into[1] * depth)
                    self.put(pos, _AIR if 0 <= depth < ink.depth else ink.material)
                    cells.add(pos)
        return cells

    # --- what the dungeon needs -------------------------------------------------------------------------------------

    def doorway(
        self,
        side: str,
        y: int,
        threshold: Material | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> Pos:
        """A doorway in the middle of the wall on ``side``, through the outermost layer, its floor at ``y`` (the cell
        feet are in), with the jigsaw that joins it to a room with a doorway of the same size (``connectors.py``).
        Its size and the floor in it are the look's; a room without a look has doorways three wide and high. Returns
        the jigsaw's cell. The script carves the way behind it."""
        look = self.look
        usual = look.door if look is not None else COMMON_DOOR
        width, height = width or usual[0], height or usual[1]
        name = door_name(width, height)
        if threshold is None:
            threshold = look.threshold if look is not None else THRESHOLD
        sx, _, sz = self.size
        cx, cz = (sx - 1) // 2, (sz - 1) // 2
        if (sx if side in ("north", "south") else sz) % 2 == 0:
            raise ValueError(f"{self.name}: a doorway needs a middle block, so its wall an odd length")
        x, z = {"north": (cx, 0), "south": (cx, sz - 1), "west": (0, cz), "east": (sx - 1, cz)}[side]
        dx, dz = DIRECTIONS[side]
        for across in range(-(width // 2), width // 2 + 1):
            at = (x + across * abs(dz), z + across * abs(dx))
            self.put((at[0], y - 1, at[1]), threshold)
            for up in range(height):
                self.put((at[0], y + up, at[1]), _AIR)
        pos = (x, y, z)
        self.put(
            pos,
            BlockState(JIGSAW, (("orientation", f"{side}_up"),)),
            {
                "id": JIGSAW,
                "final_state": AIR,
                "joint": "aligned",
                "name": name,
                "pool": EMPTY_POOL,
                "target": name,
            },
        )
        self.doors.append((side, pos))
        return pos

    def marker(self, name: str, pos: Pos) -> None:
        """A data marker in the cell the thing will take (architecture 15.3): ``chest``, ``boss``, ``altar``, ..."""
        self.put(
            pos,
            BlockState(STRUCTURE_BLOCK, (("mode", "data"),)),
            {"id": STRUCTURE_BLOCK, "metadata": name, "mode": "DATA"},
        )
        self.markers.append((name, pos))

    def spot(self, name: str, kind: str, pos: Pos, facing: str | None = None) -> Spot:
        """Names a place where a dungeon may put something (``SPOT_KINDS``); the cell is open and stays so. The name
        says where it is, not what a dungeon does with it."""
        if kind not in SPOT_KINDS:
            raise ValueError(f"{self.name}: a spot is one of {', '.join(SPOT_KINDS)}, not {kind}")
        if name in self.spots:
            raise ValueError(f"{self.name}: two spots are named {name}")
        if not self.open(pos):
            raise ValueError(f"{self.name}: the spot {name} at {pos} is no open cell, but {self[pos]}")
        self.spots[name] = Spot(name, kind, pos, facing)
        return self.spots[name]

    def _place(self, at: str | Pos) -> tuple[Pos, str | None]:
        """The cell of a spot or a position, and the way the spot's front looks."""
        if not isinstance(at, str):
            return at, None
        if at not in self.spots:
            raise ValueError(f"{self.name}: no spot {at}; there are: {', '.join(self.spots) or 'none'}")
        return self.spots[at].pos, self.spots[at].facing

    def spawner(
        self,
        at: str | Pos,
        mob: str,
        *,
        count: int = 4,
        nearby: int = 6,
        delay: int = 20,
        min_delay: int = 200,
        max_delay: int = 800,
        player_range: int = 16,
        spawn_range: int = 4,
    ) -> None:
        """A spawner of ``mob`` at a spot (its name) or a position, with vanilla's settings unless told otherwise: a wave
        is ``count`` tries within ``spawn_range`` blocks, the first one ``delay`` ticks after a player comes within
        ``player_range`` and the next ones ``min_delay`` to ``max_delay`` ticks apart. A wave ends, and none
        comes, while ``nearby`` of its mobs stand round it, so a wave never brings more than ``nearby``. Many tries
        fail, so a higher ``count`` helps until the expected wave reaches ``nearby``; only then ``nearby`` has to rise.
        Its mobs come at any light. The checks want two or more in the first wave (``spawners.py``); against a wall
        that takes a higher ``count``."""
        pos, _ = self._place(at)
        settings = {
            "Delay": delay,
            "MinSpawnDelay": min_delay,
            "MaxSpawnDelay": max_delay,
            "SpawnCount": count,
            "MaxNearbyEntities": nearby,
            "RequiredPlayerRange": player_range,
            "SpawnRange": spawn_range,
        }
        self.put(pos, SPAWNER, spawner_data(mob, DATA_VERSION, settings=settings, any_light=True))

    def chest(self, at: str | Pos, facing: str | None = None, trapped: bool = False) -> None:
        """A single chest at a spot (its name) or a position; its front looks to ``facing``, or the way its spot's does.
        A run drops a chest by the chance table of its dungeon type (``containers.py``), a trapped one never."""
        pos, usual = self._place(at)
        facing = facing or usual
        if facing not in DIRECTIONS:
            raise ValueError(f"{self.name}: which way does the chest at {pos} face? Not {facing}")
        name = TRAPPED_CHEST if trapped else CHEST
        self.put(pos, f"{name}[facing={facing},type=single,waterlogged=false]", {"id": name})

    def barrel(self, at: str | Pos, facing: str = "up") -> None:
        """A barrel at a spot (its name) or a position: upright, or on its side with the lid towards ``facing``. A run
        drops one like a chest."""
        pos, _ = self._place(at)
        if facing not in (*DIRECTIONS, "up", "down"):
            raise ValueError(f"{self.name}: which way does the barrel at {pos} face? Not {facing}")
        self.put(pos, f"{BARREL}[facing={facing},open=false]", {"id": BARREL})

    def entity(
        self, id_: str, pos: tuple[float, float, float], data: Mapping[str, Any] | None = None
    ) -> None:
        """A decoration that is no block: an item frame, a painting, an armor stand or a display."""
        at = tuple(math.floor(c) for c in pos)
        self.entities.append(StructureEntity(pos, (at[0], at[1], at[2]), {"id": id_, **(data or {})}))

    def skull(self, pos: Pos) -> None:
        """A skull that looks at the middle of the room, never at the wall it lies by (Matěj, RLM-826)."""
        east, south = (self.size[0] - 1) / 2 - pos[0], (self.size[2] - 1) / 2 - pos[2]
        # A skull looks north at rotation 0, east at 4, south at 8 and west at 12.
        rotation = round(math.atan2(east, -south) / math.tau * 16) % 16
        self.put(pos, f"minecraft:skeleton_skull[rotation={rotation}]", {"id": "minecraft:skull"})

    def pot(self, pos: Pos, facing: str, *sherds: str) -> None:
        """A decorated pot with the pattern of up to four sherds (back, left, right, front)."""
        names = [f"minecraft:{sherd}_pottery_sherd" for sherd in sherds]
        data: dict[str, Any] = {"id": "minecraft:decorated_pot"}
        if names:
            data["sherds"] = nbt.NbtList(
                nbt.TAG_STRING, tuple([*names, *["minecraft:brick"] * (4 - len(names))])
            )
        self.put(pos, f"minecraft:decorated_pot[facing={facing}]", data)

    def content(
        self,
        pools: list[str],
        tags: list[str],
        *,
        weight: int = 1,
        max_per_layout: int | None = None,
        near_start: bool = False,
        entry: str | None = None,
        containers: Mapping[str, Mapping[int, int]] | None = None,
        set_pieces: bool = True,
        explosion_breaks: Collection[str] = (),
    ) -> None:
        """Puts the room into the game: ``rf rooms build`` also writes it into ``content/rooms/``, with these fields as
        its sidecar (``RoomDef``). ``tags`` are its role and its shape (``["combat", "straight"]``); without a pool the
        jar holds the room and no dungeon uses it yet. ``containers`` is ``{"chests": {1: 100}, "barrels": ...}``."""
        if self.sidecar is not None:
            raise ValueError(f"{self.name}: content() was called before; a room has one sidecar")
        self.sidecar = RoomDef.model_validate(
            {
                "pools": pools,
                "tags": tags,
                "weight": weight,
                "max_per_layout": max_per_layout,
                "near_start": near_start,
                "entry": entry,
                "containers": containers,
                "set_pieces": set_pieces,
                "explosion_breaks": list(explosion_breaks),
            }
        )

    # --- how it is looked at ----------------------------------------------------------------------------------------

    def camera(
        self, name: str, eye: tuple[float, float, float], at: tuple[float, float, float], fov: int = 70
    ) -> None:
        self.cameras.append(Camera(name, eye, at, fov))

    def out_of_reach(self, low: Pos, high: Pos, why: str) -> None:
        """Says that players are not meant to walk in the box from ``low`` to ``high`` (a cornice, the top of a tomb)."""
        self.unreachable.append(OutOfReach(low, high, why))

    # --- the result -------------------------------------------------------------------------------------------------

    def structure(self) -> Structure:
        """The room as a template, every stair, wall, fence and pane joined to its neighbours."""
        states = connect(self.blocks)
        blocks = tuple(StructureBlock(pos, states[pos], self.data.get(pos)) for pos in sorted(states))
        return Structure(self.size, DATA_VERSION, blocks, tuple(self.entities))


def _shapes() -> list[tuple[str, frozenset[Octant]]]:
    shapes: list[tuple[str, frozenset[Octant]]] = [
        ("full", ALL_OCTANTS),
        ("bottom", frozenset(o for o in ALL_OCTANTS if o[1] == 0)),
        ("top", frozenset(o for o in ALL_OCTANTS if o[1] == 1)),
    ]
    for half in ("bottom", "top"):
        for facing in ("north", "east", "south", "west"):
            shapes.append((f"{facing} {half}", stair_octants(facing, half, "straight")))
    return shapes


_SHAPES = _shapes()
_FITS: dict[frozenset[Octant], str | None] = {}


def _fit(filled: frozenset[Octant]) -> str | None:
    """The shape closest to ``filled``: the one with the fewest corners wrong, a missing corner counting a little
    more than one too many, so a curve has no holes. None when leaving the cell open is closest."""
    if filled not in _FITS:
        best, best_cost = None, len(filled) * 1.1
        for name, corners in _SHAPES:
            cost = len(filled - corners) * 1.1 + len(corners - filled)
            if cost < best_cost - 1e-9:
                best, best_cost = name, cost
        _FITS[filled] = best
    return _FITS[filled]


def preview(room: Room) -> Room:
    """The room with a marker on every spot (``spot_chest``, ...), for a template that is looked at by itself:
    ``/qa room show`` puts a chest, a barrel, an empty spawner or a pot there. Only rooms in ``art/rooms/templates/`` may
    hold these markers."""
    for spot in room.spots.values():
        room.marker(f"spot_{spot.kind}", spot.pos)
    return room


Step = Callable[[int], Pos]


def opposite(side: str) -> str:
    return OPPOSITE[side]
