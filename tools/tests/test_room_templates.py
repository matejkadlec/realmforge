"""Room templates and dungeon looks (RLM-816, ADR 0091): looks, doorways of several sizes, spots, and the templates of
art/rooms/templates/ in every look there is."""

from __future__ import annotations

import inspect
import itertools
from dataclasses import fields, replace
from types import ModuleType

import pytest

from realmforge_tools.content import load_content
from realmforge_tools.id_universe import IdUniverse, load_vanilla
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.rooms.check import BLOCK_REGISTRY, STRUCTURE_BLOCK, fluid_edges
from realmforge_tools.rooms.connectors import (
    COMMON_DOOR,
    DOOR,
    DOOR_HEIGHTS,
    DOOR_WIDTHS,
    connectors,
    door_cells,
    door_name,
    door_size,
)
from realmforge_tools.rooms.kit import (
    QUARTZ,
    Family,
    Look,
    Mix,
    Room,
    box,
    door_frame,
    laid,
    load,
    preview,
    scripts,
)
from realmforge_tools.rooms.kit.cells import RoomCells
from realmforge_tools.rooms.kit.checks import SPOT_MARKERS, check_room
from realmforge_tools.rooms.kit.materials import block
from realmforge_tools.rooms.set_pieces import NAMED_MASKS, ReportRoom, mask_report
from realmforge_tools.rooms.structure import AIR, JIGSAW, Pos
from realmforge_tools.rooms.walk import reach, walkable
from realmforge_tools.validate import universe_with_content

STONE = "minecraft:stone"
TEMPLATES = (
    "bend_round",
    "corridor_broken",
    "corridor_cells",
    "corridor_vaulted",
    "crossing_dome",
    "dead_end_shrine",
    "entrance_gatehouse",
    "entrance_stairhead",
    "hall_bridge",
    "hall_cellblock",
    "hall_guardroom",
    "hall_pillars",
    "hall_pit",
    "hall_refectory",
    "junction_t",
    "lobby_gate",
    "stair_straight",
    "stair_turning",
    "treasure_strongroom",
)
LOOKS = sorted(
    path.relative_to(REPO_ROOT / scripts.ROOM_SCRIPTS).with_suffix("").as_posix()
    for path in (REPO_ROOT / scripts.ROOM_SCRIPTS).glob("*/_look*.py")
)
SPOTS = {
    "bend_round": {"prop": 1, "barrel": 1},
    "corridor_broken": {"prop": 3},
    "corridor_cells": {"prop": 4, "barrel": 1},
    "corridor_vaulted": {"prop": 2, "barrel": 1},
    "crossing_dome": {"prop": 5},
    "dead_end_shrine": {"chest": 1, "prop": 1},
    "entrance_gatehouse": {"prop": 2, "barrel": 1},
    "entrance_stairhead": {"prop": 2},
    "hall_bridge": {"spawner": 4, "chest": 2, "barrel": 2, "prop": 3},
    "hall_cellblock": {"spawner": 4, "chest": 2, "barrel": 2, "prop": 4},
    "hall_guardroom": {"spawner": 2, "chest": 2, "barrel": 2, "prop": 3},
    "hall_pillars": {"spawner": 4, "chest": 2, "barrel": 2, "prop": 4},
    "hall_pit": {"spawner": 3, "chest": 2, "barrel": 2, "prop": 5},
    "hall_refectory": {"spawner": 3, "chest": 2, "barrel": 2, "prop": 5},
    "junction_t": {"prop": 2},
    "lobby_gate": {"prop": 4, "barrel": 1},
    "stair_straight": {"prop": 2},
    "stair_turning": {"prop": 1, "chest": 1},
    "treasure_strongroom": {"chest": 7, "barrel": 1, "prop": 3},
}
FIGHTS = ("hall_bridge", "hall_cellblock", "hall_guardroom", "hall_pit", "hall_refectory")
SEEN_THROUGH = ("corridor_cells", "hall_cellblock", "hall_pit")
"""Templates whose bars must let the light through: the catacombs' stone screens would leave a cell dark."""


@pytest.fixture(scope="module")
def universe() -> IdUniverse:
    paths = RepoPaths()
    return universe_with_content(load_vanilla(paths), load_content(paths, read_templates=False))


def problems(room: Room, universe: IdUniverse, template: bool = False) -> str:
    return "\n".join(f"{where}: {what}" for where, what in check_room(room, universe, template))


def names(material: object) -> set[str]:
    """Every block a role of a look can turn into."""
    if isinstance(material, Family):
        shapes = {name for name in (material.stairs, material.slab, material.wall) if name is not None}
        return names(material.full) | shapes
    if isinstance(material, Mix):
        return names(material.base).union(*(names(patch) for patch, _ in material.patches))
    return {str(material).split("[")[0]} if isinstance(material, str) else set()


def open_cells(room: Room) -> set[Pos]:
    return {pos for pos in box((0, 0, 0), tuple(n - 1 for n in room.size)) if room.open(pos)}


def template(name: str) -> ModuleType:
    return load(f"templates/{name}")


# --- doorways -------------------------------------------------------------------------------------------------------


def test_a_doorway_is_named_by_its_size() -> None:
    for size in itertools.product(DOOR_WIDTHS, DOOR_HEIGHTS):
        assert door_size(door_name(*size)) == size
    assert door_name(*COMMON_DOOR) == DOOR, "every room there is keeps its doorway's name"
    assert door_name(5, 4) == "realmforge:door_5x4"
    assert door_size("realmforge:door_4x4") is None and door_size("minecraft:door_5x4") is None
    for size in ((4, 4), (11, 4), (5, 7), (5, 2)):
        with pytest.raises(ValueError, match="doorway"):
            door_name(*size)


def hall(look: Look | None = None, width: int = 5, height: int = 4) -> Room:
    """A plain lit hall with one doorway in the south."""
    room = Room("hall", (15, 9, 15), look=look, rock=None if look else STONE)
    room.carve(box((1, 1, 1), (13, 6, 13)))
    room.doorway("south", 1, width=width, height=height)
    for x, z in itertools.product((4, 10), (4, 10)):
        room.put((x, 6, z), "minecraft:lantern[hanging=true]")
    return room


@pytest.mark.parametrize("size", [(3, 3), (5, 4), (7, 5), (9, 6)])
def test_a_wide_doorway_passes(size: tuple[int, int], universe: IdUniverse) -> None:
    room = hall(None, *size)
    assert problems(room, universe) == ""
    (door,) = connectors(room.structure())
    assert door.name == door.target == door_name(*size)
    cells = set(door_cells(door, *size))
    assert len(cells) == size[0] * size[1] and cells <= open_cells(room) | {door.pos}


def test_what_is_wrong_with_a_wide_doorway(universe: IdUniverse) -> None:
    beside = hall()
    beside.put((4, 2, 14), AIR)
    assert "the wall round it is open at 4 2 14" in problems(beside, universe)
    narrow = hall()
    narrow.put((9, 4, 14), STONE)
    assert "stands in it at 9 4 14" in problems(narrow, universe), "its name promises the whole opening"
    elsewhere = hall()
    elsewhere.put((2, 3, 14), AIR)
    assert "hole(s) to the void outside: 2 3 14" in problems(elsewhere, universe)


def test_a_frame_goes_round_the_opening() -> None:
    room = hall()
    door_frame(room, "south", "minecraft:polished_granite", "minecraft:chiseled_tuff_bricks")
    placed = {b.pos: b.state.name for b in room.structure().blocks}
    assert {pos for pos, name in placed.items() if name == "minecraft:polished_granite"} == (
        {(x, y, 14) for x in (4, 10) for y in (1, 2, 3, 4, 5)} | {(x, 5, 14) for x in (5, 6, 8, 9)}
    )
    assert placed[7, 5, 14] == "minecraft:chiseled_tuff_bricks"
    with pytest.raises(ValueError, match="no doorway on the north side"):
        door_frame(room, "north", STONE)


# --- spots ----------------------------------------------------------------------------------------------------------


def test_a_room_keeps_its_spots_and_a_preview_shows_them(universe: IdUniverse) -> None:
    room = hall()
    room.spot("corner", "chest", (1, 1, 1), "south")
    room.spot("middle", "spawner", (7, 1, 5))
    assert room.spots["corner"].facing == "south"
    assert problems(room, universe) == ""
    assert not {b.state.name for b in room.structure().blocks} & {STRUCTURE_BLOCK}
    shown = preview(room)
    marks = {
        b.pos: b.nbt["metadata"]
        for b in shown.structure().blocks
        if b.state.name == STRUCTURE_BLOCK and b.nbt
    }
    assert marks == {(1, 1, 1): "spot_chest", (7, 1, 5): "spot_spawner"}
    assert set(marks.values()) <= set(SPOT_MARKERS)
    assert problems(shown, universe, template=True) == ""
    assert "no marker" in problems(shown, universe), "no dungeon's room is left with one"


def test_a_spot_that_cannot_be_used(universe: IdUniverse) -> None:
    room = hall()
    room.spot("door", "chest", (7, 1, 12))
    room.spot("guard", "spawner", (7, 1, 8))
    room.spot("air", "prop", (3, 3, 3))
    found = problems(room, universe)
    assert "spot door at 7 1 12: only 2 from a doorway" in found
    assert "spot guard at 7 1 8: only 6 from a doorway" in found
    assert "spot air at 3 3 3: stands on nothing" in found
    with pytest.raises(ValueError, match="air"):
        room.spot("air", "prop", (4, 1, 4))
    with pytest.raises(ValueError, match="throne"):
        room.spot("seat", "throne", (4, 1, 4))
    with pytest.raises(ValueError, match="the spot wall at"):
        room.spot("wall", "prop", (0, 1, 0))


# --- looks ----------------------------------------------------------------------------------------------------------


def test_a_look_gives_each_room_patches_of_its_own() -> None:
    wall = Mix(STONE, ("minecraft:gravel", lambda pos: 0.5), seed=4)
    look = replace(
        QUARTZ,
        wall=wall,
        pillar=Family(wall, "minecraft:stone_stairs", "minecraft:stone_slab"),
        floor_worn="minecraft:gravel",
    )
    cells = sorted(box((0, 0, 0), (11, 0, 11)))

    def drawn(look: Look, room: str) -> list[list[str]]:
        seeded = look.for_room(room)
        walked = seeded.walked(seeded.floor, lambda pos: 0.5)
        return [
            [block(material, pos).name for pos in cells]
            for material in (seeded.wall, seeded.pillar.full, walked)
        ]

    one, two = drawn(look, "one"), drawn(look, "two")
    assert one == drawn(look, "one")
    assert all(ours != theirs for ours, theirs in zip(one, two, strict=True))
    assert one[0] == one[1]
    assert set(one[2]) == {"minecraft:quartz_block", "minecraft:gravel"}
    assert drawn(QUARTZ, "one") == drawn(QUARTZ, "two"), "nothing to seed in it"


@pytest.mark.parametrize("name", TEMPLATES)
def test_two_rooms_from_one_template_wear_down_in_other_places(name: str) -> None:
    look = load("prisoners_kingdom/_look").LOOK

    def floor(room: str) -> dict[Pos, str]:
        built = template(name).template(look.for_room(room), room)
        walked = {0, *(door.pos[1] - 1 for door in connectors(built.structure()))}
        return {b.pos: b.state.name for b in built.structure().blocks if b.pos[1] in walked}

    def worn(cells: dict[Pos, str]) -> set[Pos]:
        return {pos for pos, name in cells.items() if name in names(look.floor_worn)}

    one, two = floor("one"), floor("two")
    assert one == floor("one")
    assert worn(one) and worn(two) and worn(one) != worn(two)


def test_a_block_that_lies() -> None:
    assert block(laid("minecraft:quartz_pillar", "x"), (0, 0, 0)).get("axis") == "x"
    assert block(laid(QUARTZ.pillar.full, "z"), (0, 0, 0)).get("axis") == "z"
    assert block(laid("minecraft:bricks", "z"), (0, 0, 0)).get("axis") is None, "it has no axis"


@pytest.mark.parametrize("path", LOOKS)
def test_a_dungeons_look_is_whole(path: str, universe: IdUniverse) -> None:
    look = load(path).LOOK
    assert look.door == (5, 4)
    blocks = set().union(
        *(names(getattr(look, f.name)) for f in fields(look) if f.name not in ("name", "door"))
    )
    unknown = {name for name in blocks if not universe.contains(BLOCK_REGISTRY, name)}
    assert unknown == set()


# --- the templates --------------------------------------------------------------------------------------------------


def test_every_template_is_tested_here() -> None:
    folder = REPO_ROOT / scripts.ROOM_SCRIPTS / scripts.TEMPLATES
    assert {p.stem for p in folder.glob("[!_]*.py")} == set(TEMPLATES)


@pytest.mark.parametrize("name", TEMPLATES)
def test_a_template_names_no_block(name: str) -> None:
    """In quartz it holds the quartz look's blocks alone: a block of its own would follow it into every dungeon."""
    allowed = set().union(
        *(names(getattr(QUARTZ, f.name)) for f in fields(QUARTZ) if f.name not in ("name", "door"))
    )
    room = preview(template(name).template(QUARTZ))
    assert {b.state.name for b in room.structure().blocks} <= allowed | {AIR, JIGSAW, STRUCTURE_BLOCK}
    assert "minecraft:" not in inspect.getsource(template(name))


@pytest.mark.parametrize("name", TEMPLATES)
def test_a_template_has_its_spots(name: str) -> None:
    kinds = [spot.kind for spot in template(name).template(QUARTZ).spots.values()]
    assert {kind: kinds.count(kind) for kind in kinds} == SPOTS[name]


@pytest.mark.parametrize("path", LOOKS)
@pytest.mark.parametrize("name", TEMPLATES)
def test_a_template_keeps_its_shape_in_every_look(name: str, path: str, universe: IdUniverse) -> None:
    look = load(path).LOOK.for_room("a_room")
    if name in SEEN_THROUGH:
        look = replace(look, bars="minecraft:iron_bars")
    room = template(name).template(look, "a_room")
    assert room.name == "a_room"
    assert open_cells(room) == open_cells(template(name).template(QUARTZ))
    assert problems(room, universe) == ""


@pytest.mark.parametrize("name", TEMPLATES)
def test_a_template_takes_common_doorways(name: str, universe: IdUniverse) -> None:
    room = template(name).template(replace(QUARTZ, door=(3, 3)))
    assert {door.name for door in connectors(room.structure())} == {DOOR}
    assert problems(room, universe) == ""


@pytest.mark.parametrize("length", [9, 17])
def test_a_corridor_of_another_length(length: int, universe: IdUniverse) -> None:
    room = template("corridor_vaulted").template(QUARTZ, length=length)
    assert room.size == (7, 7, length) and problems(room, universe) == ""


def test_a_corridor_has_whole_bays() -> None:
    with pytest.raises(ValueError, match="blocks long, not 12"):
        template("corridor_vaulted").template(QUARTZ, length=12)


@pytest.mark.parametrize("doors", [2, 3, 4])
@pytest.mark.parametrize("ruin", [None, (4, 16)])
def test_a_hall_with_other_doorways(doors: int, ruin: tuple[int, int] | None, universe: IdUniverse) -> None:
    room = template("hall_pillars").template(QUARTZ, doors=doors, ruin=ruin)
    assert len(connectors(room.structure())) == doors and problems(room, universe) == ""


@pytest.mark.parametrize("length", [11, 13, 15, 19, 21])
def test_a_passage_of_cells_of_another_length(length: int, universe: IdUniverse) -> None:
    cells = template("corridor_cells")
    room = cells.template(QUARTZ, length=length)
    assert room.size == (13, 7, length) and problems(room, universe) == ""
    assert cells.opened(length) == {"west": 0, "east": cells.count(length) - 1}


def test_a_passage_of_cells_has_a_doorway_in_its_middle() -> None:
    for length in (9, 12):
        with pytest.raises(ValueError, match=f"blocks long, not {length}"):
            template("corridor_cells").template(QUARTZ, length=length)


@pytest.mark.parametrize("length", [11, 17])
def test_nothing_worth_having_lies_in_a_shut_cell(length: int, universe: IdUniverse) -> None:
    """Matěj, RLM-814: no chest or barrel behind bars that cannot be crossed. The check knows a shut cell from an open
    one: a barrel put into any of them is a problem."""
    cells = template("corridor_cells")
    shut = cells.shut(length)
    assert shut
    for at in shut:
        room = cells.template(QUARTZ, length=length)
        room.barrel(at)
        assert "no player gets next to it" in problems(room, universe)


def test_a_cell_block_has_shut_cells_and_ways_into_the_others(universe: IdUniverse) -> None:
    """Every cell somebody gets into takes a barrel, by an open door, a front that came down or a hole in the wall; in a
    shut one it is a problem (Matěj, RLM-814)."""
    hall_cellblock = template("hall_cellblock")
    assert len(hall_cellblock.cells()) == 16 and len(hall_cellblock.shut()) == 8
    for cell in hall_cellblock.cells():
        at = hall_cellblock.middle(cell)
        room = hall_cellblock.template(QUARTZ)
        room.barrel(at)
        said = f"barrel at {' '.join(map(str, at))}: no player gets next to it"
        assert (said in problems(room, universe)) == (cell in hall_cellblock.shut()), cell


def test_a_cell_block_has_two_ways_up() -> None:
    """Each walkway keeps its own flight when the other one and the footbridge are gone."""
    hall_cellblock = template("hall_cellblock")
    for side, other in (("west", "east"), ("east", "west")):
        room = hall_cellblock.template(QUARTZ)
        low, high = hall_cellblock.WALKWAYS[other]
        room.carve(box((low, 1, 1), (high, 9, 27)) | box((6, 5, 13), (10, 5, 15)))
        cells = RoomCells.of(room.structure())
        reached = reach(cells, (8, 1, 0), walkable(cells))
        assert {(x, 6, 14) for x in hall_cellblock.WALKWAYS[side]} <= reached


def test_a_guardroom_has_two_doorways_or_three(universe: IdUniverse) -> None:
    guardroom = template("hall_guardroom")
    for doors in (2, 3):
        room = guardroom.template(QUARTZ, doors=doors)
        assert len(connectors(room.structure())) == doors and problems(room, universe) == ""
    with pytest.raises(ValueError, match="2 or 3 doorways, not 4"):
        guardroom.template(QUARTZ, doors=4)


def test_the_water_under_the_bridge_stays_in_its_basin() -> None:
    """Two deep, four blocks under the bridge, and nowhere to flow: a run's rooms stand in the void."""
    hall_bridge = template("hall_bridge")
    structure = hall_bridge.template(QUARTZ).structure()
    water = {b.pos for b in structure.blocks if b.state.name == QUARTZ.water}
    assert {y for _, y, _ in water} == {1, 2} and len(water) > 100
    assert hall_bridge.DECK - (max(y for _, y, _ in water) + 1) == 4
    assert fluid_edges(structure) == []


@pytest.mark.parametrize("name", FIGHTS)
def test_a_hall_keeps_walls_for_set_pieces(name: str) -> None:
    """Two stretches of plain wall or more, three blocks wide with free floor before them (docs/design/set-pieces.md)."""
    room = ReportRoom(name, "all", template(name).template(QUARTZ).structure())
    (row,) = mask_report([room], [NAMED_MASKS["wall_3x1"]])
    assert row.total[1] >= 2


@pytest.mark.parametrize("name", ["entrance_stairhead", "stair_straight", "stair_turning"])
def test_a_stair_climbs_six_blocks(name: str) -> None:
    room = template(name).template(QUARTZ)
    heights = {door.pos[1] for door in connectors(room.structure())}
    heights |= {y for marker, (_, y, _) in room.markers if marker == "entrance"}
    assert max(heights) - min(heights) == 6


@pytest.mark.parametrize("name", ["entrance_gatehouse", "entrance_stairhead"])
def test_a_run_begins_in_an_entrance(name: str) -> None:
    assert [marker for marker, _ in template(name).template(QUARTZ).markers] == ["entrance"]


@pytest.mark.parametrize(
    ("name", "floors"),
    [
        ("entrance_stairhead", {3: (7, 5)}),
        ("stair_straight", {16: (1, 6), 10: (4, 6), 3: (7, 5)}),
    ],
)
def test_a_stair_leaves_room_over_the_head(name: str, floors: dict[int, tuple[int, int]]) -> None:
    """Matěj's playtest (RLM-826): the landings felt low. In the middle, each row z has a floor and blocks of room."""
    room = template(name).template(QUARTZ)
    middle = room.size[0] // 2
    for z, (feet, high) in floors.items():
        assert not room.open((middle - 1, feet - 1, z))
        assert all(room.open((middle - 1, y, z)) for y in range(feet, feet + high)), (z, high)
        assert not room.open((middle - 1, feet + high, z))


def test_the_turning_stair_opens_upwards_into_the_hall() -> None:
    room = template("stair_turning").template(QUARTZ)
    for x in range(1, 5):
        assert room.open((x, 5, 8))
        assert (room[(x, 6, 8)].get("facing"), room[(x, 6, 8)].get("half")) == ("south", "top")
