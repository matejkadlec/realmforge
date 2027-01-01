"""Dungeon types: ``content/dungeons/<id>.yaml`` -> ``data/realmforge/realmforge/dungeon_type/<id>.json``, their
names for the lang files, the item tag ``realmforge:dungeon_key`` of their keys, and the QA mod's expectations.

A dungeon type names its room pool; the generated entry also carries the pool's rooms resolved, in room id order:
each room's template (the structure ``realmforge:rooms/<id>``), size, role, weight and connectors as the game reads
them (``rooms/connectors.py``). The game's planner lays out a dungeon from that alone (architecture 15.3), so
planning needs no template, and JUnit fuzzes the planner over the same files.

A room's ``entry`` side becomes the index of its connector there (RLM-362), and a room with mob spawners or chests
carries how many (``spawners``, ``chests``): a combat room with a spawner is a fight in a layout's pacing, and the
planner ends the main path and branches in the rooms with the most chests (RLM-364); a room with lava a player
reaches, TNT or a dispenser is a ``hazard``, which the planner keeps from the start, from right before a fight and from
other hazards (lava sealed away, as over the egg room's glass ceiling, hurts nobody: RLM-361). A
type with ``walls`` also gets its wall (RLM-364): ``rf gen`` builds a template of the wall's block, as wide
and high as the type's doorways (``layout.door``, 3 x 3 by default; RLM-823), written as the structure ``realmforge:dungeon_walls/<id>``, with one connector at the middle of its bottom row whose
jigsaw turns into the same block, and lists it last among the rooms with the role ``wall``: the planner may close a
doorway with it instead of a dead end.

A room with chests or barrels gets ``containers`` (RLM-365): its candidates (``rooms/containers.py``: each single
chest and barrel, with the block it leaves behind) and, for each kind, the chance table that decides how many stay,
as weights by count. The table is the sidecar's own for that kind, else the dungeon type's for the room's role, else
the type's ``default``; a kind without one keeps its containers and lists none. The type's own ``containers`` is
resolved into its rooms and left out of its entry.

A room's ``openings`` go into its entry as written, by side (RLM-412, ``rooms/openings.py``): the game opens one side
at random that is not the room's way in.

A room also carries its ``container_loot`` (RLM-290): the loot table its chests, trapped chests and barrels get when
a run is built, ``realmforge:containers/<id>`` of the container loot table the type names for the room's role, else
for ``default``. The type's own ``container_loot`` is resolved into its rooms and left out of its entry.

A type with ``set_pieces`` gets its rooms' set-piece spots (``rooms/set_pieces.py``, ADR 0050): for each room whose
sidecar does not turn them off, the patterns of spots that the pieces of the type's tags fit, each with the pieces
that may fill it. The entry's ``set_pieces`` lists those pieces (template, size, weight, whether they may be
mirrored, and the blocks that vary, ``generate/set_pieces.py``), how many patterns a room of each role fills as
weights by count (``density``: the type's chance table, else the default of ``rooms/set_pieces.py``), and the loot
table of the pieces' containers (``container_loot``, the type's default), so the game picks and places pieces
without reading a fit rule (RLM-282, ADR 0078).

A type with a ``reward`` (RLM-744) gets the loot table of its reward chest, ``data/realmforge/loot_table/dungeon/<id>/
reward.json``: a pool per reward item with its count, then the pools of the container loot table its ending rooms have
(``generate/container_loot.py``). Its entry's ``reward`` is that table's id. No container loot table holds a dungeon's
key or a realm's signet (``validate.py``): the reward is not drawn, so it may.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from realmforge_tools.content import Content, RoomEntry, SetPieceEntry
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate.container_loot import loot_table
from realmforge_tools.generate.datapack import data_dir, entry_data
from realmforge_tools.generate.javagen import header, java_file_path, string_literal
from realmforge_tools.generate.set_pieces import template_id, variants
from realmforge_tools.project import DATA_VERSION, MOD_ID, QA_JAVA_PACKAGE, RepoPaths
from realmforge_tools.rooms.connectors import Connector, connectors, door_name
from realmforge_tools.rooms.containers import KINDS, Candidate, Kind, candidates
from realmforge_tools.rooms.containers import chests as room_chests
from realmforge_tools.rooms.dress import reachable_hazards
from realmforge_tools.rooms.generator import EMPTY_POOL, GENERATED_DIR, paths
from realmforge_tools.rooms.openings import SIDES
from realmforge_tools.rooms.set_pieces import DENSITY, Fit, Pattern, RoomView, match, pattern_cells
from realmforge_tools.rooms.structure import (
    JIGSAW,
    BlockState,
    Structure,
    StructureBlock,
    count_spawners,
    write_structure,
)
from realmforge_tools.schema.coin import COIN_DROP
from realmforge_tools.schema.common import LocalizedText
from realmforge_tools.schema.container_loot import loot_table_id, reward_table_id, reward_table_path
from realmforge_tools.schema.dungeon import (
    DEFAULT_CONTAINERS,
    ROOM_ROLES,
    WALL_ROLE,
    DungeonTypeDef,
    WallsDef,
    room_role,
)
from realmforge_tools.schema.room import ROOMS_DIR

QA_GENERATED_PACKAGE = f"{QA_JAVA_PACKAGE}.generated"
REGISTRY = "dungeon_type"
# The item tag of every dungeon type's key: the client reads it to know which items a dungeon portal takes, as the
# dungeon types themselves stay on the server (architecture 15.5).
KEY_TAG = f"{MOD_ID}:dungeon_key"
# The structure folder of the dungeon types' walls: realmforge:dungeon_walls/<dungeon type id> (RLM-364).
WALLS_DIR = "dungeon_walls"


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    folder = data_dir(paths) / MOD_ID / REGISTRY
    files = {
        folder / f"{entry.model.id}.json": dump_json(dungeon_data(entry.model, content))
        for entry in content.dungeons
    }
    for entry in content.dungeons:
        walls = entry.model.layout.walls
        if walls is not None:
            files[data_dir(paths) / "structure" / WALLS_DIR / f"{entry.model.id}.nbt"] = write_structure(
                wall_structure(walls, entry.model.layout.door)
            )
        if entry.model.reward:
            files[data_dir(paths) / "loot_table" / f"{reward_table_path(entry.model.id)}.json"] = dump_json(
                reward_table(entry.model, content)
            )
    keys = sorted({entry.model.key for entry in content.dungeons})
    if keys:
        tag = KEY_TAG.split(":", 1)[1]
        files[data_dir(paths) / "tags" / "item" / f"{tag}.json"] = dump_json({"values": keys})
    expectations = java_file_path(
        paths.qa_generated / "java", QA_GENERATED_PACKAGE, "GeneratedDungeonTypeExpectations"
    )
    files[expectations] = _expectations(content)
    return files


def translations(content: Content) -> dict[str, LocalizedText]:
    """The name of every dungeon type, by translation key."""
    texts: dict[str, LocalizedText] = {}
    for entry in content.dungeons:
        texts.update(entry_data(entry.model, REGISTRY)[1])
    return texts


def pool_rooms(dungeon: DungeonTypeDef, content: Content) -> list[RoomEntry]:
    """The rooms of the dungeon type's pool, in room id order."""
    return [room for room in content.rooms if dungeon.pool in room.model.pools]


def dungeon_data(dungeon: DungeonTypeDef, content: Content) -> dict[str, Any]:
    data, _ = entry_data(dungeon, REGISTRY)
    generated = generated_rooms(content)
    type_pieces = dungeon_pieces(dungeon, content.set_pieces)
    rooms, used = [], set()
    for room in pool_rooms(dungeon, content):
        entry = _room(room)
        containers = container_data(room, dungeon)
        if containers is not None:
            entry["containers"] = containers
        loot = container_loot(dungeon, room_role(room.model.tags))
        if loot is not None:
            entry["container_loot"] = loot
        spots = (
            room_spots(room, type_pieces, *generated.get(room.id, (None, frozenset())))
            if room.model.set_pieces
            else []
        )
        if spots:
            entry["set_piece_spots"] = spots
            used |= {piece for pattern in spots for piece in pattern["pieces"]}
        rooms.append(entry)
    for key in ("containers", "container_loot", "set_pieces", "reward"):
        data.pop(key, None)
    if dungeon.reward:
        data["reward"] = reward_table_id(dungeon.id)
    del data["layout"]["door"]  # the rooms' connectors and the wall carry it
    walls = dungeon.layout.walls
    if walls is not None:
        del data["layout"]["walls"]
        rooms.append(_wall(dungeon, walls))
    data["rooms"] = rooms
    if used:
        pieces = {f"{MOD_ID}:{piece.id}": piece for piece in type_pieces}
        placed: dict[str, Any] = {"density": {role: density(dungeon, role) for role in ROOM_ROLES}}
        loot = container_loot(dungeon, None)
        if loot is not None:
            placed["container_loot"] = loot
        placed["pieces"] = {piece: _piece(pieces[piece]) for piece in sorted(used)}
        data["set_pieces"] = placed
    return data


def dungeon_pieces(dungeon: DungeonTypeDef, pieces: tuple[SetPieceEntry, ...]) -> tuple[SetPieceEntry, ...]:
    """The set pieces the type uses: those with one of its tags; none for a type without ``set_pieces``."""
    if dungeon.set_pieces is None:
        return ()
    wanted = set(dungeon.set_pieces.tags)
    return tuple(piece for piece in pieces if wanted & set(piece.model.tags))


def density(dungeon: DungeonTypeDef, role: str) -> list[int]:
    """How many spot patterns a room of ``role`` fills, as the game reads it: the chance of each count, by count from
    0. The type's own table, else the default (``rooms/set_pieces.py`` ``DENSITY``), each count of it as likely."""
    table = dungeon.set_pieces.density.get(role) if dungeon.set_pieces is not None else None
    if table is not None:
        return weights(table)
    low, high = DENSITY[role]
    return [0] * low + [1] * (high - low + 1)


def container_loot(dungeon: DungeonTypeDef, role: str | None) -> str | None:
    """The loot table of the containers in a room of ``role``: the type's container loot table for the role, else
    its default (None: the default alone, which the set pieces' containers get); None when it names neither."""
    for key in (role, DEFAULT_CONTAINERS):
        table = dungeon.container_loot.get(key) if key is not None else None
        if table is not None:
            return loot_table_id(table.split(":", 1)[1])
    return None


def reward_table(dungeon: DungeonTypeDef, content: Content) -> dict[str, Any]:
    """The loot table of the type's reward chest (RLM-744): each reward item with its count, every time, and what
    another container of the room that ends its runs would hold."""
    pools: list[dict[str, Any]] = []
    for reward in dungeon.reward:
        item: dict[str, Any] = {"type": "minecraft:item", "name": reward.item}
        if reward.count > 1:
            item["functions"] = [
                {"function": "minecraft:set_count", "count": float(reward.count), "add": False}
            ]
        pools.append({"rolls": 1.0, "bonus_rolls": 0.0, "entries": [item]})
    treasure = container_loot(dungeon, dungeon.layout.ending)
    coin_drop = next((entry.model for entry in content.curves if entry.model.id == COIN_DROP), None)
    for entry in content.container_loot:
        if loot_table_id(entry.model.id) == treasure:
            pools += loot_table(entry.model, coin_drop)["pools"]
    return {
        "type": "minecraft:chest",
        "pools": pools,
        "random_sequence": reward_table_id(dungeon.id),
    }


def container_table(room: RoomEntry, dungeon: DungeonTypeDef, kind: Kind) -> dict[int, int] | None:
    """The chance table of the room's ``kind`` of containers: its sidecar's, else the dungeon type's for its role, else
    the type's default; None keeps them all (RLM-365)."""
    field = f"{kind}s"
    own = room.model.containers
    if own is not None and getattr(own, field) is not None:
        return getattr(own, field)
    for key in (room_role(room.model.tags), DEFAULT_CONTAINERS):
        tables = dungeon.containers.get(key) if key is not None else None
        if tables is not None and getattr(tables, field) is not None:
            return getattr(tables, field)
    return None


def container_data(room: RoomEntry, dungeon: DungeonTypeDef) -> dict[str, Any] | None:
    """The room's ``containers`` in the entry: the candidates of each kind a table decides, and the tables as weights
    by count (index 0: none stays); None when no table decides any of them."""
    found: list[Candidate] = room.derived("container_candidates", candidates)
    tables = {}
    for kind in KINDS:
        table = container_table(room, dungeon, kind)
        if table is not None and any(candidate.kind == kind for candidate in found):
            tables[kind] = table
    if not tables:
        return None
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


def weights(table: dict[int, int]) -> list[int]:
    """A chance table as the game reads it: the chance of each count, by count from 0."""
    return [table.get(count, 0) for count in range(max(table) + 1)]


def block_state_data(state: BlockState) -> dict[str, Any]:
    """A block state as vanilla's BlockState codec reads it."""
    data: dict[str, Any] = {"Name": state.name}
    if state.properties:
        data["Properties"] = dict(state.properties)
    return data


def wall_structure(walls: WallsDef, door: Sequence[int]) -> Structure:
    """The wall of a dungeon type whose doorways are ``door`` (width, height): that many blocks, one deep, with its
    connector facing north at the middle of its bottom row, named as a doorway of that size. Placed against a doorway,
    it fills the blocks behind the opening; its jigsaw turns into the wall's block like the rest."""
    width, height = door
    name = door_name(width, height)
    block = BlockState(walls.block, ())
    jigsaw = (width // 2, 0, 0)
    blocks = []
    for y in range(height):
        for x in range(width):
            if (x, y, 0) == jigsaw:
                blocks.append(
                    StructureBlock(
                        jigsaw,
                        BlockState(JIGSAW, (("orientation", "north_up"),)),
                        {
                            "id": JIGSAW,
                            "final_state": walls.block,
                            "joint": "aligned",
                            "name": name,
                            "pool": EMPTY_POOL,
                            "target": name,
                        },
                    )
                )
            else:
                blocks.append(StructureBlock((x, y, 0), block, None))
    return Structure((width, height, 1), DATA_VERSION, tuple(blocks))


def wall_template(dungeon: DungeonTypeDef) -> str:
    return f"{MOD_ID}:{WALLS_DIR}/{dungeon.id}"


def _wall(dungeon: DungeonTypeDef, walls: WallsDef) -> dict[str, Any]:
    wall = wall_structure(walls, dungeon.layout.door)
    return {
        "template": wall_template(dungeon),
        "size": list(wall.size),
        "role": WALL_ROLE,
        "weight": walls.weight,
        "connectors": [_connector(connector) for connector in connectors(wall)],
    }


def entry_index(room: RoomEntry) -> int | None:
    """The index of the room's connector on its ``entry`` side, or None without one; validation makes sure the side
    has exactly one."""
    if room.model.entry is None:
        return None
    found = [i for i, c in enumerate(room.derived("connectors", connectors)) if c.front == room.model.entry]
    return found[0] if len(found) == 1 else None


def generated_rooms(content: Content) -> dict[str, tuple[dict[str, str] | None, frozenset[tuple[int, int]]]]:
    """What the set-piece matcher knows of a generated room, by room id: its theme's block of every role (the blocks
    it reads as walls) and its paths (which pieces keep off, ``rooms/generator.py``)."""
    themes = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.room_themes}
    specs = {entry.model.id: entry.model for entry in content.room_specs}
    found = {}
    for room in content.rooms:
        if room.id.startswith(f"{GENERATED_DIR}/"):
            spec = specs[room.id.split("/")[1]]
            theme = themes.get(spec.theme)
            found[room.id] = (
                theme.blocks.model_dump() if theme is not None else None,
                frozenset(paths(spec)),
            )
    return found


def room_fits(role: str | None, pieces: tuple[SetPieceEntry, ...]) -> list[tuple[Fit, list[SetPieceEntry]]]:
    """The fits of the pieces that reach a room of ``role`` (any piece for None), each with its pieces, by key."""
    groups: dict[str, tuple[Fit, list[SetPieceEntry]]] = {}
    for piece in pieces:
        if role is None or role in piece.model.roles:
            fit = piece.model.fit()
            groups.setdefault(fit.key, (fit, []))[1].append(piece)
    return [groups[key] for key in sorted(groups)]


def room_patterns(
    room: RoomEntry,
    fits: list[tuple[Fit, list[SetPieceEntry]]],
    theme_blocks: dict[str, str] | None,
    room_paths: frozenset[tuple[int, int]] = frozenset(),
) -> list[Pattern]:
    """The room's patterns for ``fits``, cached with the room's template under a kind that names everything else
    they depend on (the fits, which of them may be mirrored, the room's theme and paths)."""
    if not fits:
        return []
    mirrorable = [any(piece.model.variants.mirror for piece in group) for _, group in fits]
    source = [[fit.key for fit, _ in fits], mirrorable, theme_blocks, sorted(room_paths)]
    kind = f"set_pieces_{hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest()[:16]}"
    only_fits = [fit for fit, _ in fits]
    return room.derived(
        kind,
        lambda structure: match(
            RoomView(structure, theme_blocks, room_paths), only_fits, mirrorable=mirrorable
        ),
    )


def room_spots(
    room: RoomEntry,
    pieces: tuple[SetPieceEntry, ...],
    theme_blocks: dict[str, str] | None,
    room_paths: frozenset[tuple[int, int]] = frozenset(),
) -> list[dict[str, Any]]:
    """The room's set-piece patterns as the dungeon type entry carries them: each with the pieces that may fill it
    and its spots. A pattern with a spot at one of the room's openings is left out: the matcher reads the blocks an
    opening clears as wall, and a piece there would stand against the hole a run opens, or in front of it, where
    players reach the spawner the room hides (RLM-412)."""
    fits = room_fits(room_role(room.model.tags), pieces)
    opened = {tuple(pos) for positions in room.model.openings.values() for pos in positions}
    found = []
    for pattern in room_patterns(room, fits, theme_blocks, room_paths):
        candidates = pattern_pieces(fits, pattern)
        if not candidates or at_opening(fits[pattern.fit][0], pattern, opened):
            continue
        found.append(
            {
                "pieces": [f"{MOD_ID}:{piece.id}" for piece in candidates],
                "spots": [
                    {"pos": list(spot.pos), "facing": spot.facing, "mirror": spot.mirror}
                    for spot in pattern.spots
                ],
            }
        )
    return found


def at_opening(fit: Fit, pattern: Pattern, opened: set[tuple[int, int, int]]) -> bool:
    """Whether a cell of one of the pattern's spots, the piece's or its clearance, is a block an opening clears or
    touches one (on a side, above or below)."""
    if not opened:
        return False
    near = ((0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    for spot in pattern.spots:
        filled, clear = pattern_cells(fit, spot)
        for x, y, z in filled | clear:
            if any((x + dx, y + dy, z + dz) in opened for dx, dy, dz in near):
                return True
    return False


def pattern_pieces(fits: list[tuple[Fit, list[SetPieceEntry]]], pattern: Pattern) -> list[SetPieceEntry]:
    """The pieces that may fill a pattern: those of its fit, but a mirrored spot of a mask that mirroring changes
    takes only pieces that may be mirrored."""
    fit, group = fits[pattern.fit]
    mirrored = any(spot.mirror for spot in pattern.spots) and not fit.mask.mirror_symmetric
    return [piece for piece in group if piece.model.variants.mirror or not mirrored]


def _piece(piece: SetPieceEntry) -> dict[str, Any]:
    data: dict[str, Any] = {
        "template": template_id(piece),
        "size": list(piece.structure.size),
        "weight": piece.model.weight,
        "mirror": piece.model.variants.mirror,
    }
    varying = variants(piece.model, piece.structure)
    if varying:
        data["variants"] = varying
    return data


def _room(room: RoomEntry) -> dict[str, Any]:
    data: dict[str, Any] = {
        "template": f"{MOD_ID}:{ROOMS_DIR}/{room.id}",
        "size": list(room.size),
        "role": room_role(room.model.tags),
        "weight": room.model.weight,
        "connectors": [_connector(connector) for connector in room.derived("connectors", connectors)],
    }
    if room.model.max_per_layout is not None:
        data["max_per_layout"] = room.model.max_per_layout
    if room.model.near_start:
        data["near_start"] = True
    if room.model.explosion_breaks:
        data["explosion_breaks"] = list(room.model.explosion_breaks)
    entry = entry_index(room)
    if entry is not None:
        data["entry"] = entry
    contents = {"spawners": spawners(room), "chests": chests(room), "hazard": hazard(room)}
    if any(contents.values()):
        data["contents"] = {name: value for name, value in contents.items() if value}
    if room.model.openings:
        data["openings"] = opening_data(room)
    return data


def opening_data(room: RoomEntry) -> dict[str, list[list[int]]]:
    """The room's ``openings`` in the entry, by side in the order the game draws from (RLM-412)."""
    openings = room.model.openings
    return {side: [list(pos) for pos in openings[side]] for side in SIDES if side in openings}


def spawners(room: RoomEntry) -> int:
    """The mob spawners in the room's template."""
    return room.derived("spawners", count_spawners)


def chests(room: RoomEntry) -> int:
    """The chests, trapped ones included, and the ``chest`` and ``reward`` markers in the room's template."""
    return room.derived("chests", room_chests)


def hazard(room: RoomEntry) -> bool:
    """Whether the room's template holds lava a player reaches, TNT or a dispenser: the planner spaces such rooms out
    (RLM-364)."""
    return room.derived("reachable_hazards", reachable_hazards) > 0


def _connector(connector: Connector) -> dict[str, Any]:
    return {
        "pos": list(connector.pos),
        "front": connector.front,
        "top": connector.top,
        "name": connector.name,
        "target": connector.target,
        "joint": connector.joint,
    }


def _expectations(content: Content) -> bytes:
    rows = []
    for entry in content.dungeons:
        dungeon = entry.model
        layout = dungeon.layout
        name_key = entry_data(dungeon, REGISTRY)[0]["name"]
        data = dungeon_data(dungeon, content)
        by_template = {room["template"]: room for room in data["rooms"]}
        expected = [
            _room_expectation(room, dungeon, by_template[f"{MOD_ID}:{ROOMS_DIR}/{room.id}"])
            for room in pool_rooms(dungeon, content)
        ]
        placed = data.get("set_pieces", {})
        pieces = ", ".join(string_literal(piece) for piece in placed.get("pieces", {}))
        if layout.walls is not None:
            expected.append(_wall_expectation(dungeon, layout.walls))
        rooms = ",\n".join(expected)
        pacing = layout.pacing
        rhythm = (
            f"{pacing.corridors[0]}, {pacing.corridors[1]}, {pacing.fights[0]}, {pacing.fights[1]}, {pacing.repeat}"
            if pacing is not None
            else "0, 0, 0, 0, 0"
        )
        rows.append(
            "            new DungeonTypeExpectation(\n"
            f"                    {string_literal(f'{MOD_ID}:{dungeon.id}')},\n"
            f"                    {string_literal(name_key)},\n"
            f"                    {string_literal(dungeon.pool)},\n"
            f"                    {layout.main_path[0]}, {layout.main_path[1]}, {layout.branches[0]}, "
            f"{layout.branches[1]}, {layout.branch_rooms[0]}, {layout.branch_rooms[1]},\n"
            f"                    {string_literal(layout.ending)}, {rhythm},\n"
            f"                    {string_literal(dungeon.key)}, {dungeon.open_minutes}, {dungeon.level},\n"
            f"                    List.of({pieces}), {string_literal(placed.get('container_loot', ''))},\n"
            f"                    {string_literal(data.get('reward', ''))},\n"
            f"                    {string_literal(dungeon.boss or '')}, "
            f"{string_literal(dungeon.summon.item if dungeon.summon else '')}, "
            f"{str(dungeon.summon is not None and dungeon.summon.consume).lower()},\n"
            f"                    List.of(\n{rooms}))"
        )
    entries = "List.of(\n" + ",\n".join(rows) + ")" if rows else "List.of()"
    source = (
        header(Path(__file__), "content/dungeons/, content/rooms/") + f"package {QA_GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "\n"
        "/**\n"
        " * What {@code content/dungeons/} says about every dungeon type, with its pool's rooms resolved, so GameTests can\n"
        " * check that the game agrees.\n"
        " */\n"
        "public final class GeneratedDungeonTypeExpectations {\n"
        "    /** A connector as written: its position in the template, front, top, jigsaw names and joint. */\n"
        "    public record ConnectorExpectation(int x, int y, int z, String front, String top, String name,\n"
        "            String target, String joint) {\n"
        "    }\n"
        "\n"
        "    /** What the planner goes by in a room: its spawners, its chests (chest markers too), and any hazard. */\n"
        "    public record ContentsExpectation(int spawners, int chests, boolean hazard) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * A room of the pool, or the type's wall: its structure id, size, role, weight, connectors, how often a layout\n"
        "     * may hold it (0: no limit), whether it stays at the start, the blocks an explosion may break in it, and the\n"
        "     * connector it is entered through (-1: any), what the planner goes by in it, the chests, chest markers and\n"
        "     * barrels a chance table decides and the tables, as weights by count (empty: none; RLM-365), the blocks\n"
        '     * each side\'s opening clears, as "side x y z" (RLM-412), the loot table of its containers (empty: none;\n'
        "     * RLM-290), and its set-piece patterns and their spots (RLM-282).\n"
        "     */\n"
        "    public record RoomExpectation(String template, int sizeX, int sizeY, int sizeZ, String role, int weight,\n"
        "            List<ConnectorExpectation> connectors, int maxPerLayout, boolean nearStart,\n"
        "            List<String> explosionBreaks, int entry, ContentsExpectation contents, int containerSpots,\n"
        "            List<Integer> chestTable, List<Integer> barrelTable, List<String> openings,\n"
        "            String containerLoot, int setPiecePatterns, int setPieceSpots) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * One dungeon type: its id, its name's translation key, its pool, its layout rules (a pacing of zeros: none),\n"
        "     * its key, how many minutes a portal to it stays open, its base level, the set pieces its runs place and the\n"
        "     * loot table of their containers (empty: none), its reward chest's loot table (empty: none), its\n"
        "     * boss and the item that calls it at the altar (empty: none), whether that uses the item up, and its rooms, its\n"
        "     * wall last.\n"
        "     */\n"
        "    public record DungeonTypeExpectation(String id, String name, String pool, int mainPathMin, int mainPathMax,\n"
        "            int branchesMin, int branchesMax, int branchRoomsMin, int branchRoomsMax, String ending,\n"
        "            int corridorsMin, int corridorsMax, int fightsMin, int fightsMax, int repeat, String key,\n"
        "            int openMinutes, int level, List<String> setPieces, String setPieceLoot, String reward,\n"
        "            String boss, String summonItem, boolean summonConsumes, List<RoomExpectation> rooms) {\n"
        "    }\n"
        "\n"
        f"    public static final List<DungeonTypeExpectation> DUNGEON_TYPES = {entries};\n"
        "\n"
        "    private GeneratedDungeonTypeExpectations() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _connector_expectations(found: list[Connector]) -> str:
    rows = [
        f"new ConnectorExpectation({c.pos[0]}, {c.pos[1]}, {c.pos[2]}, {string_literal(c.front)}, "
        f"{string_literal(c.top)}, {string_literal(c.name)}, {string_literal(c.target)}, {string_literal(c.joint)})"
        for c in found
    ]
    return "List.of(\n" + ",\n".join(f"                                    {c}" for c in rows) + ")"


def _room_expectation(room: RoomEntry, dungeon: DungeonTypeDef, data: dict[str, Any]) -> str:
    x, y, z = room.size
    connector_list = _connector_expectations(room.derived("connectors", connectors))
    breaks = ", ".join(string_literal(block) for block in room.model.explosion_breaks)
    entry = entry_index(room)
    containers = container_data(room, dungeon) or {}
    tables = [", ".join(map(str, containers.get(f"{kind}s", []))) for kind in KINDS]
    openings = ", ".join(
        string_literal(f"{side} {x} {y} {z}")
        for side, positions in opening_data(room).items()
        for x, y, z in positions
    )
    patterns = data.get("set_piece_spots", [])
    return (
        f"                            new RoomExpectation({string_literal(f'{MOD_ID}:{ROOMS_DIR}/{room.id}')}, "
        f"{x}, {y}, {z}, {string_literal(room_role(room.model.tags) or '')}, {room.model.weight},\n"
        f"                                    {connector_list},\n"
        f"                                    {room.model.max_per_layout or 0}, "
        f"{'true' if room.model.near_start else 'false'}, List.of({breaks}), {-1 if entry is None else entry}, "
        f"new ContentsExpectation({spawners(room)}, {chests(room)}, {'true' if hazard(room) else 'false'}),\n"
        f"                                    {len(containers.get('spots', []))}, List.of({tables[0]}), "
        f"List.of({tables[1]}), List.of({openings}),\n"
        f"                                    {string_literal(data.get('container_loot', ''))}, {len(patterns)}, "
        f"{sum(len(pattern['spots']) for pattern in patterns)})"
    )


def _wall_expectation(dungeon: DungeonTypeDef, walls: WallsDef) -> str:
    wall = wall_structure(walls, dungeon.layout.door)
    width, height, depth = wall.size
    connector_list = _connector_expectations(connectors(wall))
    return (
        f"                            new RoomExpectation({string_literal(wall_template(dungeon))}, "
        f"{width}, {height}, {depth}, {string_literal(WALL_ROLE)}, {walls.weight},\n"
        f"                                    {connector_list},\n"
        "                                    0, false, List.of(), -1,\n"
        "                                    new ContentsExpectation(0, 0, false), 0, List.of(), List.of(), List.of(),\n"
        '                                    "", 0, 0)'
    )
