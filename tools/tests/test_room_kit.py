"""The room kit (RLM-781): block states, shapes, pictures, the checks, and the scripts of art/rooms/."""

from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import pytest

from realmforge_tools import cli
from realmforge_tools.content import load_content
from realmforge_tools.formats.png import encode_rgba
from realmforge_tools.generate.gametest import marker_room
from realmforge_tools.id_universe import IdUniverse, load_vanilla
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.rooms.block_states import connect, is_full
from realmforge_tools.rooms.kit import (
    BRICK,
    Ink,
    Mix,
    Picture,
    Room,
    arch,
    archway,
    barrel_vault,
    box,
    column,
    crack,
    hanging_chain,
    hanging_lantern,
    low,
    scripts,
    stairway,
)
from realmforge_tools.rooms.kit.cells import RoomCells, light_level
from realmforge_tools.rooms.kit.checks import check_room
from realmforge_tools.rooms.kit.materials import block
from realmforge_tools.rooms.kit.room import opposite
from realmforge_tools.rooms.set_pieces import transform_state
from realmforge_tools.rooms.structure import (
    AIR,
    BlockState,
    Pos,
    read_structure,
    write_structure,
)
from realmforge_tools.schema.room import RoomDef
from realmforge_tools.validate import universe_with_content
from realmforge_tools.yamlio import load_yaml

STONE = "minecraft:stone"
STAIRS = "minecraft:stone_brick_stairs"
WALL = "minecraft:stone_brick_wall"


def state(text: str) -> BlockState:
    return block(text, (0, 0, 0))


@pytest.fixture(scope="module")
def universe() -> IdUniverse:
    paths = RepoPaths()
    return universe_with_content(load_vanilla(paths), load_content(paths, read_templates=False))


def joined(blocks: dict[Pos, str]) -> dict[Pos, BlockState]:
    return connect({pos: state(text) for pos, text in blocks.items()})


# --- block states ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("neighbour", "shape"),
    [
        # A stair facing north; what stands behind it (north) or in front of it (south) bends it.
        ({(0, 0, -1): f"{STAIRS}[facing=east]"}, "outer_right"),
        ({(0, 0, -1): f"{STAIRS}[facing=west]"}, "outer_left"),
        ({(0, 0, 1): f"{STAIRS}[facing=east]"}, "inner_right"),
        ({(0, 0, 1): f"{STAIRS}[facing=west]"}, "inner_left"),
        ({(0, 0, -1): f"{STAIRS}[facing=north]"}, "straight"),
        ({(0, 0, -1): f"{STAIRS}[facing=east,half=top]"}, "straight"),
        ({(0, 0, -1): STONE}, "straight"),
    ],
)
def test_stairs_bend_at_corners(neighbour: dict[Pos, str], shape: str) -> None:
    result = joined({(0, 0, 0): f"{STAIRS}[facing=north,half=bottom]", **neighbour})
    assert result[0, 0, 0].get("shape") == shape


def test_a_stair_beside_its_like_stays_straight() -> None:
    # The neighbour on the side the corner would turn to continues the same flight.
    result = joined(
        {
            (0, 0, 0): f"{STAIRS}[facing=north,half=bottom]",
            (0, 0, -1): f"{STAIRS}[facing=east,half=bottom]",
            (-1, 0, 0): f"{STAIRS}[facing=north,half=bottom]",
        }
    )
    assert result[0, 0, 0].get("shape") == "straight"
    turned = {pos: transform_state(block, 1, False) for pos, block in result.items()}
    assert turned[0, 0, 0].get("facing") == "east"


def test_walls_join_and_keep_a_post_only_where_needed() -> None:
    row = joined({(x, 0, 0): WALL for x in range(3)})
    assert row[1, 0, 0].get("east") == "low" and row[1, 0, 0].get("west") == "low"
    assert row[1, 0, 0].get("up") == "false", "a wall between two others has no post"
    assert row[0, 0, 0].get("up") == "true", "the end of a row has one"
    corner = joined({(0, 0, 0): WALL, (1, 0, 0): WALL, (0, 0, 1): WALL})
    assert corner[0, 0, 0].get("up") == "true"


def test_a_wall_under_a_full_block_is_tall() -> None:
    result = joined({**{(x, 0, 0): WALL for x in range(3)}, (1, 1, 0): STONE})
    assert result[1, 0, 0].get("east") == "tall" and result[1, 0, 0].get("west") == "tall"
    lit = joined({**{(x, 0, 0): WALL for x in range(3)}, (1, 1, 0): "minecraft:lantern"})
    assert lit[1, 0, 0].get("up") == "true", "a lantern stands on a post"


def test_fences_and_panes_join_solid_blocks() -> None:
    result = joined(
        {
            (0, 0, 0): "minecraft:oak_fence",
            (1, 0, 0): STONE,
            (0, 0, 1): "minecraft:iron_bars",
            (0, 0, 2): STONE,
        }
    )
    assert result[0, 0, 0].get("east") == "true" and result[0, 0, 0].get("south") == "false"
    assert result[0, 0, 1].get("south") == "true" and result[0, 0, 1].get("north") == "false"


# --- shapes, mixes and pictures -------------------------------------------------------------------------------------


def test_nothing_joins_a_marker() -> None:
    """A run never places a marker, so an arm towards one would end in the air (RLM-785)."""
    assert not is_full("minecraft:structure_block")
    assert is_full("realmforge:vaultstone") and is_full("realmforge:vaultwood_log")
    for shape in ("slab", "stairs", "fence", "fence_gate"):
        assert not is_full(f"realmforge:vaultwood_{shape}"), shape
    assert not is_full("realmforge:vaultstone_brick_wall")
    room = marker_room()
    states = {block.pos: block.state for block in room.structure().blocks}
    for pos, side in (((2, 1, 3), "east"), ((4, 1, 3), "west"), ((3, 1, 2), "south"), ((3, 1, 4), "north")):
        assert states[pos].get(side) in ("none", "false"), f"{states[pos]} reaches into the marker"
    under = states[1, 1, 1]
    assert (under.get("north"), under.get("west")) == ("low", "low"), "a marker covers no wall"


def test_a_marker_closes_no_wall(universe: IdUniverse) -> None:
    room = hall()
    room.put((4, 6, 4), AIR)
    room.marker("mob", (4, 7, 4))
    assert "1 hole(s) to the void outside: 4 7 4" in problems(room, universe)


def test_a_vault_is_smooth_and_the_same_on_both_sides() -> None:
    room = Room("vault", (17, 12, 7))
    room.carve(box((1, 1, 1), (15, 10, 5)))
    room.sculpt(box((1, 4, 1), (15, 10, 5)), barrel_vault(8.5, 4, arch(7.5, 5, "pointed")), BRICK)
    built = {placed.pos: placed.state for placed in room.structure().blocks}
    for y in range(4, 11):
        for x in range(1, 16):
            here, there = built[x, y, 3], built[16 - x, y, 3]
            assert here.name == there.name
            if here.get("facing"):
                assert here.get("facing") == opposite(there.get("facing") or "")
    kinds = {placed.name.rpartition("_")[2] for placed in built.values()}
    assert {"stairs", "slab"} <= kinds, "the curve is made of half blocks too"
    assert built[8, 7, 3].name == AIR and built[1, 9, 3].name == "minecraft:deepslate_bricks"


def test_an_arch_set_into_a_wall_leaves_no_slit_in_it() -> None:
    room = Room("arch", (11, 10, 5))
    room.carve(box((1, 1, 2), (9, 8, 3)))
    room.carve(box((4, 1, 1), (6, 3, 1)))
    before = {pos for pos in room.blocks if pos[2] == 1 and room.open(pos)}
    archway(room, (5.5, 0), 1, "z", 1.5, 2.5, arch(1.5, 1.5), 1, (1, 1), BRICK)
    for pos in room.blocks:
        if pos[2] == 1 and pos not in before:
            assert is_full(room[pos].name), f"the wall at {pos} became {room[pos].name}"


def test_a_crack_is_one_line() -> None:
    cells = crack([(2, 2), (20, 15)], seed=4)
    assert cells[0] == (2, 2) and cells[-1] == (20, 15)
    for a, b in itertools.pairwise(cells):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1, "every block of a crack touches the next one"
    assert cells == crack([(2, 2), (20, 15)], seed=4)


def test_a_mix_follows_its_field() -> None:
    mossy = Mix(STONE, ("minecraft:mossy_cobblestone", low(1, 4)), seed=3)
    room = Room("mix", (24, 12, 24), mossy)
    share = {
        y: sum(room[x, y, z].name == "minecraft:mossy_cobblestone" for x in range(24) for z in range(24))
        for y in (1, 3, 9)
    }
    assert share[1] > share[3] > share[9] == 0


ROWS = ["ab ", "abb"]
INKS = {"a": "minecraft:red_terracotta", "b": Ink("minecraft:white_terracotta", 1)}


@pytest.mark.parametrize(
    ("wall", "at", "right", "into"),
    [
        ("north", (1, 4, 1), (1, 0, 0), (0, 0, -1)),
        ("east", (7, 4, 1), (0, 0, 1), (1, 0, 0)),
        ("south", (7, 4, 7), (-1, 0, 0), (0, 0, 1)),
        ("west", (1, 4, 7), (0, 0, -1), (-1, 0, 0)),
    ],
)
def test_a_picture_reads_from_left_to_right_on_every_wall(wall: str, at: Pos, right: Pos, into: Pos) -> None:
    room = Room("picture", (9, 7, 9))
    room.carve(box((2, 1, 2), (6, 5, 6)))
    room.hang(Picture.drawn(ROWS, INKS), wall, at)

    def cell(column: int, row: int, depth: int = 0) -> str:
        return room[
            tuple(at[i] + right[i] * column + into[i] * depth - (row if i == 1 else 0) for i in range(3))
        ].name

    assert cell(0, 0) == "minecraft:red_terracotta"
    assert cell(1, 0) == AIR and cell(1, 0, 1) == "minecraft:white_terracotta", "cut one block into the wall"
    assert cell(2, 0) == "realmforge:vaultstone", "an empty pixel leaves the wall"
    assert cell(2, 1, 1) == "minecraft:white_terracotta"


def test_a_raised_pixel_leaves_no_gap_behind_it() -> None:
    room = Room("relief", (9, 7, 9))
    room.carve(box((2, 1, 2), (6, 5, 6)))
    inks = {"a": Ink(STONE, -1), "b": Ink(STONE, -2)}
    cells = room.hang(Picture.drawn(["ab"], inks), "north", (3, 4, 1))
    assert cells == {(3, 4, 2), (4, 4, 2), (4, 4, 3)}
    assert {room[pos].name for pos in cells} == {STONE}
    assert room[3, 4, 1].name == room[4, 4, 1].name == "realmforge:vaultstone", "the wall behind them stays"
    assert room[3, 4, 3].name == room[4, 4, 4].name == AIR


def test_a_picture_from_a_png(tmp_path: Path) -> None:
    red, clear = (200, 0, 0, 255), (0, 0, 0, 0)
    file = tmp_path / "small.png"
    file.write_bytes(encode_rgba(2, 1, [red, clear]))
    room = Room("png", (5, 5, 5))
    room.hang(Picture.from_png(file, {"#C80000": STONE}), "north", (1, 3, 1))
    assert room[1, 3, 1].name == STONE and room[2, 3, 1].name == "realmforge:vaultstone"
    with pytest.raises(ValueError, match="which the palette lacks"):
        Picture.from_png(file, {"#ffffff": STONE})


def test_a_picture_names_what_is_wrong() -> None:
    with pytest.raises(ValueError, match="equally long"):
        Picture.drawn(["ab", "a"], INKS)
    with pytest.raises(ValueError, match="no ink"):
        Picture.drawn(["ax"], INKS)


# --- the checks -----------------------------------------------------------------------------------------------------


def hall() -> Room:
    """A plain lit hall that passes every check."""
    room = Room("hall", (13, 8, 13))
    room.carve(box((2, 1, 2), (10, 5, 10)))
    room.carve(box((5, 1, 11), (7, 3, 11)))
    room.doorway("south", 1)
    room.put((6, 5, 6), "minecraft:lantern[hanging=true]")
    return room


def problems(room: Room, universe: IdUniverse) -> str:
    return "\n".join(f"{where}: {what}" for where, what in check_room(room, universe))


def test_a_plain_hall_passes(universe: IdUniverse) -> None:
    assert problems(hall(), universe) == ""


def test_a_hole_in_the_shell_is_found(universe: IdUniverse) -> None:
    room = hall()
    room.put((4, 6, 4), AIR)
    assert problems(room, universe) == "", "one block of rock is still left"
    room.put((4, 7, 4), AIR)
    assert "1 hole(s) to the void outside: 4 7 4" in problems(room, universe)
    room.put((4, 7, 4), "minecraft:tinted_glass")
    assert "hole" in problems(room, universe), "glass shows the void"


@pytest.mark.parametrize(
    ("holder", "hanging", "holds"),
    [
        ("minecraft:stone_brick_stairs[facing=north,half=bottom]", False, False),
        ("minecraft:stone_brick_stairs[facing=north,half=top]", False, True),
        ("minecraft:stone_brick_stairs[facing=north,half=bottom]", True, True),
        ("minecraft:stone_brick_slab[type=top]", True, False),
        ("minecraft:iron_chain[axis=y]", True, True),
        (AIR, True, False),
    ],
)
def test_a_lantern_needs_something_that_holds_it(
    holder: str, hanging: bool, holds: bool, universe: IdUniverse
) -> None:
    room = hall()
    room.put((4, 3, 4), f"minecraft:lantern[hanging={str(hanging).lower()}]")
    room.put((4, 4 if hanging else 2, 4), holder)
    assert ("lantern at 4 3 4" not in problems(room, universe)) == holds


@pytest.mark.parametrize(
    ("holder", "holds"),
    [
        (STONE, True),
        ("minecraft:iron_chain[axis=y]", True),
        ("minecraft:stone_brick_slab[type=top]", False),
        ("minecraft:stone_brick_slab[type=bottom]", False),
        ("minecraft:stone_brick_stairs[facing=north,half=top]", False),
        ("minecraft:iron_chain[axis=x]", False),
        (AIR, False),
    ],
)
def test_a_chain_hangs_from_a_full_block(holder: str, holds: bool, universe: IdUniverse) -> None:
    room = hall()
    room.put((4, 4, 4), "minecraft:iron_chain[axis=y]")
    room.put((4, 5, 4), holder)
    assert ("chain at 4 4 4" not in problems(room, universe)) == holds
    level = hall()
    level.put((4, 4, 4), "minecraft:iron_chain[axis=x]")
    assert problems(level, universe) == "", "a chain that lies level hangs from nothing"


def test_a_hanging_chain_brings_its_full_block(universe: IdUniverse) -> None:
    room = hall()
    room.put((4, 5, 4), "minecraft:stone_brick_slab[type=top]")
    hanging_lantern(room, (4, 2, 4), "minecraft:lantern", holder=STONE)
    assert [room[4, y, 4].name for y in (2, 3, 4, 5)] == [
        "minecraft:lantern",
        "minecraft:iron_chain",
        "minecraft:iron_chain",
        STONE,
    ]
    hanging_chain(room, (4, 3, 4), "minecraft:waxed_copper_chain", holder=STONE)
    assert room[4, 4, 4].name == "minecraft:waxed_copper_chain", (
        "it takes the place of a chain that hangs there"
    )
    rock = room[8, 6, 8]
    hanging_chain(room, (8, 4, 8), holder=STONE)
    assert room[8, 6, 8] == rock, "a full block stays what it is"
    assert problems(room, universe) == ""


def test_dark_corners_are_found(universe: IdUniverse) -> None:
    room = hall()
    room.put((6, 5, 6), AIR)
    assert "spawn in the dark" in problems(room, universe)
    assert light_level(state("minecraft:candle[candles=3,lit=true]")) == 9
    assert light_level(state("minecraft:candle[candles=3,lit=false]")) == 0


def test_a_banner_is_cloth(universe: IdUniverse) -> None:
    """One walks past it and light falls through its cell, and nothing stands on it."""
    banner = "minecraft:red_wall_banner[facing=east]"
    room = hall()
    room.put((1, 4, 6), banner)
    room.put((1, 1, 3), banner)
    assert problems(room, universe) == ""
    cells = RoomCells.of(room.structure())
    for pos in ((1, 4, 6), (1, 1, 3)):
        assert cells.passable(pos) and cells.lets_light(pos) and not cells.holds(pos)


def test_a_floor_nobody_reaches_is_found(universe: IdUniverse) -> None:
    room = hall()
    room.fill(box((2, 1, 2), (10, 2, 4)), STONE)
    room.put((2, 3, 2), "minecraft:lantern[hanging=false]")
    assert "cannot be walked to" in problems(room, universe)
    room.out_of_reach((2, 3, 2), (10, 3, 4), "a gallery")
    assert problems(room, universe) == ""
    stairs = hall()
    stairs.fill(box((2, 1, 2), (10, 2, 4)), STONE)
    stairs.put((2, 3, 2), "minecraft:lantern[hanging=false]")
    stairway(stairs, (6, 1, 6), "north", 2, 3)
    stairs.put((6, 5, 7), "minecraft:lantern[hanging=true]")
    assert problems(stairs, universe) == "", "a flight of stairs leads up"


def test_the_marker_stands_where_players_get(universe: IdUniverse) -> None:
    room = hall()
    room.marker("boss", (6, 1, 6))
    room.marker("reward", (4, 1, 4))
    assert problems(room, universe) == ""
    room.marker("altar", (4, 3, 4))
    assert "marker altar at 4 3 4: stands on nothing" in problems(room, universe)
    room.marker("throne", (3, 1, 3))
    assert "'throne', which is no marker" in problems(room, universe)


@pytest.mark.parametrize("name", ["minecraft:tnt", "minecraft:lava", "minecraft:dispenser"])
def test_no_hazard(name: str, universe: IdUniverse) -> None:
    room = hall()
    room.put((3, 0, 3), name)
    assert f"{name}: a room holds none" in problems(room, universe)


def test_only_decorations_among_the_entities(universe: IdUniverse) -> None:
    room = hall()
    room.entity("minecraft:armor_stand", (3.5, 1, 3.5))
    assert problems(room, universe) == ""
    room.entity("minecraft:zombie", (3.5, 1, 3.5))
    assert "minecraft:zombie: a room holds only decorations" in problems(room, universe)


def test_a_room_that_is_too_large(universe: IdUniverse) -> None:
    room = Room("large", (49, 6, 13))
    assert "48" in problems(room, universe)


# --- copies ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("at", "rotation"),
    [((1, 1, 1), 6), ((9, 1, 1), 10), ((1, 1, 9), 2), ((9, 1, 9), 14), ((1, 1, 5), 4), ((5, 1, 9), 0)],
)
def test_a_skull_looks_into_the_room(at: Pos, rotation: int) -> None:
    """Matěj, RLM-826: at the middle of the room, not at the wall. It looks north at 0, east at 4."""
    room = Room("skull", (11, 6, 11))
    room.carve(box((1, 1, 1), (9, 4, 9)))
    room.skull(at)
    assert room[at].get("rotation") == str(rotation)


def test_a_mirrored_half_follows_with_its_stairs() -> None:
    room = Room("mirror", (11, 6, 11))
    room.carve(box((1, 1, 1), (9, 4, 9)))
    column(room, (2, 2, 2, 2), 1, 4, STONE)
    room.mirrored(box((1, 1, 1), (4, 4, 4)))
    built = {placed.pos: placed.state for placed in room.structure().blocks}
    assert built[8, 2, 2].name == STONE
    assert built[1, 1, 2].get("facing") == "east" and built[9, 1, 2].get("facing") == "west"
    assert built[1, 1, 1].get("shape") != "straight" and built[9, 1, 1].get("shape") != "straight"


# --- the scripts ----------------------------------------------------------------------------------------------------

SCRIPTS = scripts.scripts(REPO_ROOT)
ROOMS = [script for script in SCRIPTS if not scripts.is_template(script)]


@pytest.mark.parametrize("script", SCRIPTS, ids=[script.stem for script in SCRIPTS])
def test_every_room_passes_and_its_files_are_current(script: Path, universe: IdUniverse) -> None:
    if scripts.retired(script):
        assert scripts.check_retired(script, universe) == []
        for path, data in scripts.retired_files(script).items():
            assert path.read_bytes() == data, f"{path.name} is out of date: run uv run rf rooms build"
        return
    first, second = scripts.build(script, universe), scripts.build(script, universe)
    assert first.problems == []
    assert first.files == second.files, "a second run writes other bytes"
    for path, data in first.files.items():
        assert path.read_bytes() == data, f"{path.name} is out of date: run uv run rf rooms build"


SCRIPT = '''"""A test room."""

from realmforge_tools.rooms.kit import Room, box


def build() -> Room:
    room = Room("tiny", (13, 8, 13))
    room.carve(box((2, 1, 2), (10, 5, 10)))
    room.carve(box((5, 1, 11), (7, 3, 11)))
    room.doorway("south", 1)
    room.put((6, 5, 6), "minecraft:lantern[hanging=true]")
    return room
'''


def test_a_room_changed_in_the_game_retires_its_script(tmp_path: Path, universe: IdUniverse) -> None:
    script = tmp_path / "art" / "rooms" / "samples" / "tiny.py"
    script.parent.mkdir(parents=True)
    script.write_text(SCRIPT, encoding="utf-8")
    assert scripts.find(tmp_path, "tiny") == script and not scripts.retired(script)
    built = scripts.build(script, universe)
    assert built.problems == []

    room = built.room
    room.put((3, 1, 3), "minecraft:gold_block")
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(room.structure()))
    assert scripts.adopt(script, saved, universe, 'he put "gold" there') == []
    assert scripts.retired(script)
    text = script.read_text(encoding="utf-8")
    assert 'RETIRED = "he put \\"gold\\" there"' in text and text.index("import") < text.index("RETIRED")
    kept = read_structure(script.with_suffix(".nbt").read_bytes())
    assert any(placed.state.name == "minecraft:gold_block" for placed in kept.blocks)
    compile(text, str(script), "exec")


@pytest.mark.parametrize("name", [script.stem for script in ROOMS])
def test_a_room_saved_as_it_was_built_is_taken_in_without_problems(
    name: str, tmp_path: Path, universe: IdUniverse
) -> None:
    """Also one with places nobody walks to: its script names them, and a retired script is not run."""
    source = scripts.find(REPO_ROOT, name)
    script = tmp_path / source.name
    for suffix in (".py", ".json"):
        script.with_suffix(suffix).write_bytes(source.with_suffix(suffix).read_bytes())
    assert scripts.adopt(script, source.with_suffix(".nbt"), universe, "he liked it") == []


CONTENT = (
    'room.content(pools=["realmforge:a_pool"], tags=["treasure", "dead_end"], weight=3, max_per_layout=1, '
    'near_start=True, entry="south", containers={"chests": {0: 25, 1: 75}}, set_pieces=False, '
    'explosion_breaks=["minecraft:gravel"])'
)


def room_script(root: Path, *lines: str, folder: str = "gaol") -> Path:
    """The tiny room with ``lines`` before its return, in a checkout of its own."""
    script = root / "art" / "rooms" / folder / "tiny.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    added = "".join(f"    {line}\n" for line in lines)
    script.write_text(SCRIPT.replace("    return room\n", f"{added}    return room\n"), encoding="utf-8")
    return script


def shelf(height: int) -> Room:
    """The hall with a chest on a board at the north wall, its feet ``height`` blocks over the floor."""
    room = hall()
    room.put((6, height, 2), f"{STONE}_slab[type=top]")
    room.chest((6, height + 1, 2), "south")
    return room


def test_a_chest_on_a_shelf_opens_from_below(universe: IdUniverse) -> None:
    """RLM-1052: a player reaches three blocks up, unless something is in the way."""
    assert problems(shelf(1), universe) == ""
    assert problems(shelf(3), universe) == ""
    assert "no player gets in front of it, on its south side" in problems(shelf(4), universe)
    blocked = shelf(3)
    blocked.put((6, 3, 3), STONE)
    assert "no player gets in front of it" in problems(blocked, universe)


def test_a_rooms_own_chance_tables_stand_in_its_json(tmp_path: Path, universe: IdUniverse) -> None:
    """So ``/qa room show`` draws as a run does; a room taken in keeps its tables and gets its new places."""
    script = room_script(tmp_path, 'room.chest((2, 1, 2), "south")', CONTENT)
    built = scripts.build(script, universe)
    for path, data in built.files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    drawn = json.loads(script.with_suffix(".json").read_text(encoding="utf-8"))["containers"]
    place = {"pos": [2, 1, 2], "kind": "chest", "instead": {"Name": "minecraft:air"}}
    assert drawn == {"spots": [place], "chests": [25, 75]}
    room = scripts.run(script)
    room.chest((3, 1, 2), "south")
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(room.structure()))
    assert scripts.adopt(script, saved, universe, "one more") == []
    drawn = json.loads(script.with_suffix(".json").read_text(encoding="utf-8"))["containers"]
    assert drawn == {"spots": [place, {**place, "pos": [3, 1, 2]}], "chests": [25, 75]}


def rooms_build(root: Path, *options: str, monkeypatch: pytest.MonkeyPatch, universe: IdUniverse) -> int:
    monkeypatch.setattr(cli, "_room_universe", lambda paths: universe)
    args = argparse.Namespace(rooms=[], check="--check" in options)
    return cli._rooms_build(args, RepoPaths(root))


def test_a_room_goes_into_the_game_with_its_sidecar(
    tmp_path: Path, universe: IdUniverse, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = room_script(tmp_path, 'room.chest((2, 1, 2), "south")', CONTENT)
    assert rooms_build(tmp_path, "--check", monkeypatch=monkeypatch, universe=universe) == 1
    assert not (tmp_path / "content").exists(), "--check writes nothing"
    assert rooms_build(tmp_path, monkeypatch=monkeypatch, universe=universe) == 0
    assert rooms_build(tmp_path, "--check", monkeypatch=monkeypatch, universe=universe) == 0

    sidecar = tmp_path / "content" / "rooms" / "gaol" / "tiny.yaml"
    assert sidecar.with_suffix(".nbt").read_bytes() == script.with_suffix(".nbt").read_bytes()
    assert sidecar.read_text(encoding="utf-8").splitlines()[:2] == [
        "# yaml-language-server: $schema=../../../tools/schemas/rooms.schema.json",
        "# Written by `rf rooms build` from art/rooms/gaol/tiny.py: edit the script",
    ]
    read = RoomDef.model_validate(load_yaml(sidecar))
    asked = scripts.run(script).sidecar
    assert asked is not None and read.model_copy(update={"source": None}) == asked
    assert read.containers is not None and read.containers.chests == {0: 25, 1: 75}
    assert read.source is not None and read.source.ours and read.source.file == "tiny.nbt"
    assert read.source.data_version == read_structure(script.with_suffix(".nbt").read_bytes()).data_version

    sidecar.write_text(
        sidecar.read_text(encoding="utf-8").replace("weight: 3", "weight: 9"), encoding="utf-8"
    )
    capsys.readouterr()
    assert rooms_build(tmp_path, "--check", monkeypatch=monkeypatch, universe=universe) == 1
    assert "content/rooms/gaol/tiny.yaml is out of date" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("folder", "lines", "problem"),
    [
        ("templates", (CONTENT,), "only a dungeon's room goes into the game, none of templates/"),
        ("samples", (CONTENT,), "only a dungeon's room goes into the game, none of samples/"),
        (
            "gaol",
            ('room.marker("spot_chest", (6, 1, 6))', CONTENT),
            "marker spot_chest at 6 1 6: the game does not know it",
        ),
    ],
)
def test_a_room_that_may_not_go_into_the_game(
    folder: str, lines: tuple[str, ...], problem: str, tmp_path: Path, universe: IdUniverse
) -> None:
    built = scripts.build(room_script(tmp_path, *lines, folder=folder), universe)
    assert problem in "\n".join(f"{where}: {what}" for where, what in built.problems)
    assert {path.suffix for path in built.files} == {".nbt", ".json"}, "it can still be looked at"


def test_a_room_says_once_what_it_is() -> None:
    room = hall()
    room.content(pools=[], tags=["combat"])
    with pytest.raises(ValueError, match="one sidecar"):
        room.content(pools=[], tags=["treasure"])
    with pytest.raises(ValueError, match="weight"):
        hall().content(pools=[], tags=["combat"], weight=0)


def test_a_room_that_leaves_the_game_leaves_no_files(
    tmp_path: Path, universe: IdUniverse, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = room_script(tmp_path, 'room.content(pools=[], tags=["combat", "dead_end"])')
    assert rooms_build(tmp_path, monkeypatch=monkeypatch, universe=universe) == 0
    assert scripts.orphans(tmp_path) == []
    room_script(tmp_path)
    assert "no longer calls Room.content" in str(scripts.build(script, universe).problems)
    script.unlink()
    assert rooms_build(tmp_path, "--check", monkeypatch=monkeypatch, universe=universe) == 1
    assert "content/rooms/gaol/tiny.yaml: its script is gone" in capsys.readouterr().err


def test_no_room_in_the_game_has_lost_its_script() -> None:
    assert scripts.orphans(REPO_ROOT) == []


def test_a_room_of_the_game_that_was_changed_there(
    tmp_path: Path, universe: IdUniverse, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = room_script(tmp_path, 'room.content(pools=[], tags=["combat", "dead_end"], weight=2)')
    assert rooms_build(tmp_path, monkeypatch=monkeypatch, universe=universe) == 0
    sidecar = tmp_path / "content" / "rooms" / "gaol" / "tiny.yaml"
    before = sidecar.read_text(encoding="utf-8")
    room = scripts.run(script)
    room.put((3, 1, 3), "minecraft:gold_block")
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(room.structure()))
    assert scripts.adopt(script, saved, universe, "he put gold there") == []
    template = sidecar.with_suffix(".nbt")
    assert template.read_bytes() == script.with_suffix(".nbt").read_bytes() == saved.read_bytes()
    text = sidecar.read_text(encoding="utf-8")
    assert text.splitlines()[1] == "# Edited by hand: its script is retired (art/rooms/gaol/tiny.py)"
    assert text.splitlines()[2:] == before.splitlines()[2:]

    # From now on the sidecar is a person's, and the template follows the one beside the script.
    text = text.replace("weight: 2", "weight: 5")
    sidecar.write_text(text, encoding="utf-8")
    template.write_bytes(b"old")
    assert rooms_build(tmp_path, "--check", monkeypatch=monkeypatch, universe=universe) == 1
    assert rooms_build(tmp_path, monkeypatch=monkeypatch, universe=universe) == 0
    assert template.read_bytes() == saved.read_bytes() and sidecar.read_text(encoding="utf-8") == text

    room.marker("spot_chest", (6, 1, 6))
    saved.write_bytes(write_structure(room.structure()))
    assert "marker spot_chest" in str(scripts.adopt(script, saved, universe, "a spot")), (
        "the game cannot take it"
    )


def test_a_template_is_not_taken_in(tmp_path: Path, universe: IdUniverse) -> None:
    """Every dungeon's rooms are built by its script, so what was changed in the game goes into the script."""
    script = tmp_path / "templates" / "tiny.py"
    script.parent.mkdir()
    script.write_text(SCRIPT, encoding="utf-8")
    with pytest.raises(scripts.RoomScriptError, match=r"put the change into tiny\.py"):
        scripts.adopt(script, tmp_path / "saved.nbt", universe, "he moved a pier")
    assert not scripts.retired(script)


def test_scripts_share_what_they_load() -> None:
    look = scripts.load("prisoners_kingdom/_look")
    assert look.LOOK.name == "prisoners_kingdom" and scripts.load("prisoners_kingdom/_look") is look
    with pytest.raises(
        scripts.RoomScriptError, match=r"no art/rooms/templates/hall_pilars\.py.*templates/hall_pillars"
    ):
        scripts.load("templates/hall_pilars")
    with pytest.raises(scripts.RoomScriptError, match="nowhere/ holds no script"):
        scripts.load("nowhere/_look")


# --- the rooms' own promises ----------------------------------------------------------------------------------------


def built(name: str) -> tuple[dict[Pos, BlockState], dict[str, list[Pos]]]:
    """A committed room of Undervault: its blocks, and its markers by name."""
    structure = read_structure((REPO_ROOT / "art" / "rooms" / "undervault" / f"{name}.nbt").read_bytes())
    markers: dict[str, list[Pos]] = {}
    for placed in structure.blocks:
        name_ = (placed.nbt or {}).get("metadata")
        if isinstance(name_, str):
            markers.setdefault(name_, []).append(placed.pos)
    return {placed.pos: placed.state for placed in structure.blocks}, markers


def test_the_seal_chamber_leaves_astone_her_arena() -> None:
    """RLM-750: 14 blocks free round the boss but for broken pillars lower than 5 blocks, none within 8, and 12 blocks
    of air over the floor; the altar on the way in, at least 6 blocks from her."""
    blocks, markers = built("boss_seal_chamber")
    assert {name: len(at) for name, at in markers.items()} == {"boss": 1, "altar": 1, "exit": 1}
    (x0, y0, z0), (ax, _, az) = markers["boss"][0], markers["altar"][0]
    assert math.hypot(ax - x0, az - z0) >= 6 and az > z0, "the altar lies between the doorway and the arena"
    for (x, y, z), placed in blocks.items():
        distance = math.hypot(x - x0, z - z0)
        if distance > 14 or not y0 <= y < y0 + 12 or placed.name in (AIR, "minecraft:structure_block"):
            continue
        assert distance > 8, f"{placed.name} stands {distance:.1f} blocks from the boss at {(x, y, z)}"
        lantern = placed.name == "minecraft:soul_lantern"
        assert "deepslate" in placed.name or lantern, f"{placed.name} at {(x, y, z)} is no broken pillar"
        assert y - y0 < (5 if lantern else 4), f"the pillar at {(x, y, z)} is five blocks high or more"
    ground = {(x, z) for x, y, z in blocks if y == y0 - 1 and math.hypot(x - x0, z - z0) <= 14}
    assert all(blocks[x, y0 - 1, z].name != AIR for x, z in ground), "the arena's floor has no hole"


def test_the_treasury_holds_its_chests() -> None:
    blocks, markers = built("treasure_treasury")
    assert len(markers["reward"]) == 1 and len(markers["exit"]) == 1 and 4 <= len(markers["chest"]) <= 8
    x, y, z = markers["reward"][0]
    door = next(pos for pos, placed in blocks.items() if placed.name == "minecraft:jigsaw")
    between = [
        (round(door[0] + (x - door[0]) * i / 60), round(door[1] + 1 + (y - door[1] - 1) * i / 60), at)
        for i in range(1, 58)
        for at in [round(door[2] + (z - door[2]) * i / 60)]
    ]
    assert all(blocks[pos].name == AIR for pos in between), "the reward is seen from the doorway"
