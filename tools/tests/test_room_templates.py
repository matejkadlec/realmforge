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
from realmforge_tools.rooms.check import BLOCK_REGISTRY, STRUCTURE_BLOCK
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
from realmforge_tools.rooms.containers import candidates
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
from realmforge_tools.rooms.kit.checks import SPOT_MARKERS, check_room
from realmforge_tools.rooms.kit.materials import block
from realmforge_tools.rooms.structure import AIR, JIGSAW, BlockState, Pos
from realmforge_tools.validate import universe_with_content

STONE = "minecraft:stone"
TEMPLATES = (
    "bend_ossuary",
    "bend_round",
    "corridor_alcoves",
    "corridor_banners",
    "corridor_broken",
    "corridor_cells",
    "corridor_vaulted",
    "crossing_dome",
    "crossing_plinths",
    "crossing_statue",
    "dead_end_shrine",
    "entrance_gatehouse",
    "entrance_old_stair",
    "entrance_stairhead",
    "gate_proving",
    "hall_pillars",
    "junction_t",
    "lobby_antechamber",
    "lobby_gate",
    "side_armory",
    "side_embalmers_room",
    "side_family_crypt",
    "side_trophy_hall",
    "stair_grand",
    "stair_spiral",
    "stair_straight",
    "stair_turning",
    "treasure_reliquary",
    "treasure_strongroom",
)
LOOKS = sorted(
    path.relative_to(REPO_ROOT / scripts.ROOM_SCRIPTS).with_suffix("").as_posix()
    for path in (REPO_ROOT / scripts.ROOM_SCRIPTS).glob("*/_look*.py")
)
SPOTS = {
    "bend_ossuary": {"prop": 3},
    "bend_round": {"prop": 1, "barrel": 1},
    "corridor_alcoves": {"prop": 6, "barrel": 1},
    "corridor_banners": {"prop": 6, "barrel": 1},
    "corridor_broken": {"prop": 3},
    "corridor_cells": {"prop": 4, "barrel": 1},
    "corridor_vaulted": {"prop": 2, "barrel": 1},
    "crossing_dome": {"prop": 5},
    "crossing_plinths": {"prop": 4},
    "crossing_statue": {"prop": 5},
    "dead_end_shrine": {"chest": 1, "prop": 1},
    "entrance_gatehouse": {"prop": 2, "barrel": 1},
    "entrance_old_stair": {"prop": 4, "barrel": 1},
    "entrance_stairhead": {"prop": 2},
    "gate_proving": {"prop": 3},
    "hall_pillars": {"spawner": 4, "chest": 2, "barrel": 2, "prop": 4},
    "junction_t": {"prop": 2},
    "lobby_antechamber": {"prop": 4, "barrel": 1, "chest": 1},
    "lobby_gate": {"prop": 4, "barrel": 1},
    "side_armory": {"chest": 2, "barrel": 2, "prop": 5, "spawner": 2},
    "side_embalmers_room": {"chest": 2, "barrel": 2, "prop": 4, "spawner": 2},
    "side_family_crypt": {"chest": 2, "barrel": 1, "prop": 4, "spawner": 2},
    "side_trophy_hall": {"chest": 2, "barrel": 1, "prop": 7, "spawner": 2},
    "stair_grand": {"prop": 4},
    "stair_spiral": {"prop": 2},
    "stair_straight": {"prop": 2},
    "stair_turning": {"prop": 1, "chest": 1},
    "treasure_reliquary": {"chest": 5, "barrel": 2, "prop": 3},
    "treasure_strongroom": {"chest": 7, "barrel": 1, "prop": 3},
}
SEEN_THROUGH = ("corridor_cells",)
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
        return {b.pos: b.state.name for b in built.structure().blocks if b.pos[1] == 0}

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


@pytest.mark.parametrize("doors", [3, 4])
def test_a_round_hall_with_other_doorways(doors: int, universe: IdUniverse) -> None:
    room = template("crossing_plinths").template(QUARTZ, doors=doors)
    assert len(connectors(room.structure())) == doors and problems(room, universe) == ""
    with pytest.raises(ValueError, match="3 or 4 doorways, not 2"):
        template("crossing_plinths").template(QUARTZ, doors=2)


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


@pytest.mark.parametrize(
    "name",
    [
        "entrance_old_stair",
        "entrance_stairhead",
        "stair_grand",
        "stair_spiral",
        "stair_straight",
        "stair_turning",
    ],
)
def test_a_stair_climbs_six_blocks(name: str) -> None:
    room = template(name).template(QUARTZ)
    heights = {door.pos[1] for door in connectors(room.structure())}
    heights |= {y for marker, (_, y, _) in room.markers if marker == "entrance"}
    assert max(heights) - min(heights) == 6


@pytest.mark.parametrize(
    "name", ["entrance_gatehouse", "entrance_old_stair", "entrance_stairhead", "gate_proving"]
)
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


# --- the founder, and the catacombs' rooms (RLM-1015) ---------------------------------------------------------------

STEPS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


def test_the_statues_crossing_keeps_its_plinth_free() -> None:
    crossing = template("crossing_statue")
    shown, empty = crossing.template(QUARTZ), crossing.template(QUARTZ, figure=False)
    x, y, z = empty.spots["plinth"].pos
    column = {(x, y + up, z) for up in range(5)}
    assert open_cells(empty) - open_cells(shown) == column
    assert all(empty.open((x, y + up, z)) for up in range(6)), "six open cells over the plinth"


def founder(facing: str, height: int, wall: bool = False) -> dict[Pos, str]:
    """The cells a founder fills in an empty room, from the one he stands on, with their blocks."""
    room = Room("founders", (11, 13, 11), rock=STONE)
    room.carve(box((1, 1, 1), (9, 11, 9)))
    if wall:
        dx, dz = STEPS[facing]
        behind = {(5 - dx + dz * i, y, 5 - dz + dx * i) for i in range(-4, 5) for y in range(1, 12)}
        room.fill(behind, STONE)
    before = open_cells(room)
    load("catacombs/_things").founder(room, (5, 1, 5), facing, height)
    return {(x - 5, y - 1, z - 5): str(room[x, y, z]) for x, y, z in before - open_cells(room)}


@pytest.mark.parametrize("height", [5, 8])
@pytest.mark.parametrize("facing", STEPS)
def test_the_founder_stands_as_high_as_asked_and_faces_the_way_asked(facing: str, height: int) -> None:
    figure = founder(facing, height)
    dx, dz = STEPS[facing]
    assert {y for _, y, _ in figure} == set(range(height))
    signet = [pos for pos, state in figure.items() if state == "minecraft:ochre_froglight"]
    # On his left, as in the treasury: to the right of whoever looks up at him.
    left = (dz, -dx)
    if height == 8:
        assert signet == [(dx + left[0], 7, dz + left[1])]
    else:
        assert signet == [(2 * dx + left[0], 3, 2 * dz + left[1])]
    face = figure[2 * dx, height - 2, 2 * dz]
    assert ("iron_trapdoor" if height == 5 else "stone_button") in face and f"facing={facing}" in face


def test_the_small_founder_has_the_face_and_the_signet_of_the_screenshots() -> None:
    """RLM-1051, block by block, without the torch."""
    figure = founder("south", 5)
    face = BlockState.parse(figure[0, 3, 2])
    assert (face.name, face.get("open"), face.get("powered")) == ("minecraft:iron_trapdoor", "true", "false")
    assert figure[0, 3, 1] == "minecraft:smooth_stone"
    assert figure[1, 2, 2] == "minecraft:stone_brick_slab[type=top]"
    assert figure[1, 3, 2] == "minecraft:ochre_froglight"
    assert figure[1, 4, 2].startswith("minecraft:amethyst_cluster[facing=up")
    assert not {(1, 3, 1), (1, 4, 1)} & figure.keys(), "where he held it before"
    assert not [block for block in figure.values() if "torch" in block or "button" in block]


def test_both_dungeons_have_the_same_founder() -> None:
    figures = []
    for name in ("catacombs/cat_crossing_statue", "stone_arena/arena_crossing_statue"):
        room = load(name).build()
        figures.append([str(room[c]) for c in sorted(box((7, 3, 7), (9, 7, 10)))])
    assert figures[0] == figures[1]


def test_the_tall_founder_is_the_treasurys() -> None:
    """The figure Matěj loved (RLM-750), stone for stone, but for the back of the hood: the dome hides it there."""
    treasury = load("undervault/treasure_treasury").build()
    figure = founder("south", 8, wall=True)
    assert figure.pop((0, 7, 0))
    assert len(figure) > 30
    for (x, y, z), state in figure.items():
        assert str(treasury[12 + x, 4 + y, 2 + z]) == state, (x, y, z)


CATACOMBS = {
    "cat_entrance_old_stair": ({"entrance", "dead_end"}, 0, 1),
    "cat_corridor_alcoves": ({"hallway", "straight"}, 0, 1),
    "cat_bend_ossuary": ({"hallway", "curved"}, 5, 0),
    "cat_stair_spiral": ({"stairs", "curved"}, 0, 0),
    "cat_crossing_statue": ({"hallway", "crossing"}, 0, 0),
    "cat_lobby_antechamber": ({"hallway", "t_junction"}, 0, 1),
    "cat_side_embalmers_room": ({"combat", "curved"}, 4, 1),
    "cat_side_family_crypt": ({"combat", "straight"}, 1, 0),
    "cat_treasure_reliquary": ({"treasure", "dead_end"}, 3, 1),
    "cat_corridor_broken": ({"hallway", "straight"}, 0, 0),
    "cat_bend_round": ({"hallway", "curved"}, 0, 1),
    "cat_junction_t": ({"hallway", "t_junction"}, 0, 0),
    "cat_dead_end_shrine": ({"hallway", "dead_end"}, 1, 0),
    "cat_stair_straight": ({"stairs", "straight"}, 0, 0),
    "cat_stair_turning": ({"stairs", "curved"}, 0, 0),
}
"""The catacombs' ways and quiet rooms: their tags, chests and barrels, each place a chest may stand in counted."""


@pytest.mark.parametrize("name", CATACOMBS)
def test_a_quiet_room_of_the_catacombs(name: str) -> None:
    quiet("catacombs", name, *CATACOMBS[name])


def quiet(dungeon: str, name: str, tags: set[str], chests: int, barrels: int) -> Room:
    """The room, once it waits for its dungeon as it should: tags, no pool yet, its containers, and no fight."""
    room = load(f"{dungeon}/{name}").build()
    sidecar = room.sidecar
    assert sidecar is not None and list(sidecar.pools) == [] and set(sidecar.tags) == tags
    placed = [b.state.name for b in room.structure().blocks]
    assert (placed.count("minecraft:chest"), placed.count("minecraft:barrel")) == (chests, barrels)
    assert "minecraft:spawner" not in placed
    assert {marker for marker, _ in room.markers} <= {"entrance"}, (
        "nothing to fight, and nothing left to fill"
    )
    return room


# --- the stone arena's rooms (RLM-1018) -----------------------------------------------------------------------------

ARENA = {
    "arena_gate_proving": ({"entrance", "dead_end"}, 0, 0),
    "arena_corridor_banners": ({"hallway", "straight"}, 0, 0),
    "arena_stair_grand": ({"stairs", "straight"}, 0, 0),
    "arena_crossing_plinths": ({"hallway", "crossing"}, 0, 0),
    "arena_side_armory": ({"combat", "curved"}, 1, 1),
    "arena_side_trophy_hall": ({"combat", "straight"}, 1, 0),
    "arena_corridor_vaulted": ({"hallway", "straight"}, 0, 0),
    "arena_bend_round": ({"hallway", "curved"}, 0, 1),
    "arena_junction_t": ({"hallway", "t_junction"}, 0, 0),
    "arena_crossing_dome": ({"hallway", "crossing"}, 0, 0),
    "arena_lobby_gate": ({"hallway", "crossing"}, 0, 1),
    "arena_stair_straight": ({"stairs", "straight"}, 0, 0),
    "arena_treasure_strongroom": ({"treasure", "dead_end"}, 3, 0),
    "arena_corridor_alcoves": ({"hallway", "straight"}, 0, 0),
    "arena_stair_spiral": ({"stairs", "curved"}, 0, 0),
    "arena_crossing_statue": ({"hallway", "crossing"}, 0, 0),
    "arena_lobby_antechamber": ({"hallway", "t_junction"}, 0, 1),
}
"""The stone arena's ways and quiet rooms: their tags, chests and barrels."""
OF_THE_CATACOMBS = ("candle", "amethyst", "stained_glass", "tuff")
"""Parts of the names of what only the catacombs have: lights for the dead, crystals, coffins."""


def drawn(name: str) -> tuple[dict[Pos, str], dict[int, int]]:
    """Where a room's chests may stand, each with the block under it, and how many of them a run keeps."""
    room = load(f"catacombs/{name}").build()
    assert room.sidecar is not None and room.sidecar.containers is not None
    kept = room.sidecar.containers.chests
    assert kept is not None
    places = [c for c in candidates(room.structure()) if c.kind == "chest"]
    assert all(str(c.instead) == "minecraft:air" for c in places), "a board without a chest is empty"
    return {(x, y, z): str(room[x, y - 1, z]) for x, y, z in (c.pos for c in places)}, dict(kept)


def test_the_ossuarys_chests_stand_on_its_shelves() -> None:
    """RLM-1052: none on the floor, one in every run and sometimes two; about five skulls, and empty places."""
    places, kept = drawn("cat_bend_ossuary")
    assert set(places) <= set(load("templates/bend_ossuary").SHELVES)
    assert all("slab" in board and "type=top" in board for board in places.values())
    assert set(kept) == {1, 2} and kept[1] > kept[2] > 0
    room = load("catacombs/cat_bend_ossuary").build()
    blocks = [block.state.name for block in room.structure().blocks]
    assert blocks.count("minecraft:skeleton_skull") == 5


def test_the_embalmers_chest_stands_on_a_board_or_on_the_floor() -> None:
    """RLM-1052: exactly one a run, as before, so the one on the floor gives way."""
    places, kept = drawn("cat_side_embalmers_room")
    assert kept == {1: 100}
    assert sorted("slab" in board for board in places.values()) == [False, True, True, True]


@pytest.mark.parametrize("name", ["catacombs/cat_stair_spiral", "stone_arena/arena_stair_spiral"])
def test_nothing_hangs_over_the_foot_of_the_winding_stair(name: str) -> None:
    """Matěj's picture (RLM-1052): the wall over the first flight ends in a straight edge."""
    room = load(name).build()
    assert all(room.open(c) for c in box((1, 4, 7), (3, 5, 7)) | {(3, 4, 8), (3, 5, 8), (3, 4, 9)})
    assert not any(room.open((x, 6, 7)) for x in (1, 2, 3))


def test_every_room_of_the_stone_arena_is_tested_here() -> None:
    folder = REPO_ROOT / scripts.ROOM_SCRIPTS / "stone_arena"
    assert {p.stem for p in folder.glob("[!_]*.py")} == set(ARENA)


@pytest.mark.parametrize("name", ARENA)
def test_a_quiet_room_of_the_stone_arena(name: str) -> None:
    room = quiet("stone_arena", name, *ARENA[name])
    blocks = [block.state.name for block in room.structure().blocks]
    theirs = [block for block in blocks if any(part in block for part in OF_THE_CATACOMBS)]
    # The founder is the same figure in both, with the crystal on his signet (RLM-1051).
    assert theirs == (["minecraft:amethyst_cluster"] if name == "arena_crossing_statue" else [])
    banners = {block for block in blocks if block.endswith("_banner")}
    assert banners <= {"minecraft:red_wall_banner"}, "one colour for the whole dungeon"


def test_the_arena_hides_its_prizes_elsewhere_than_the_catacombs() -> None:
    def chests(room: str) -> set[Pos]:
        built = load(room).build().structure()
        return {block.pos for block in built.blocks if block.state.name == "minecraft:chest"}

    arena = chests("stone_arena/arena_treasure_strongroom")
    assert len(arena) == 3 and not arena & chests("catacombs/cat_treasure_strongroom")


def test_the_arenas_look_is_the_catacombs_with_gatewright_bricks() -> None:
    """Matěj's answer to RLM-1016, question 2: A."""
    arena, catacombs = load("stone_arena/_look").LOOK, load("catacombs/_look").LOOK
    changed = {f.name for f in fields(arena) if getattr(arena, f.name) != getattr(catacombs, f.name)}
    assert changed == {"name", "wall_trim", "floor_border", "pillar"}
    for material in (arena.wall_trim, arena.floor_border, arena.pillar.full):
        assert names(material) == {"realmforge:gatewright_bricks"}


def test_a_weapon_stands_free() -> None:
    """RLM-1031: one stood inside the wall of the bend, and the kit said nothing."""
    weapon = load("stone_arena/_things").weapon
    for foot, height in (((0, 1, 5), 3), ((5, 1, 5), 6)):
        room = Room("weapons", (11, 7, 11), rock=STONE)
        room.carve(box((1, 1, 1), (9, 5, 9)))
        before = dict(room.blocks)
        with pytest.raises(ValueError, match=r"no axe stands at .* in its way"):
            weapon(room, foot, "axe", "south", height)
        assert room.blocks == before, "nothing is left of it"
    bend = load("stone_arena/arena_bend_round").build()
    shafts = {b.pos for b in bend.structure().blocks if b.state.name == "minecraft:stone_brick_wall"}
    assert shafts == {(x, y, 2) for x in (2, 4) for y in (1, 2)}


@pytest.mark.parametrize("facing", STEPS)
def test_a_rack_reads_from_left_to_right(facing: str) -> None:
    """As whoever stands before it sees it, whichever wall it stands against."""
    room = Room("racks", (11, 7, 11), rock=STONE)
    room.carve(box((1, 1, 1), (9, 5, 9)))
    load("stone_arena/_things").rack(room, (5, 1, 5), facing, ("hammer", None, "mace"))
    dx, dz = STEPS[facing]
    # Who looks at it looks against ``facing``; their left is to the facing's right.
    left = (5 - dz, 3, 5 + dx)
    right = (5 + dz, 3, 5 - dx)
    assert (room[left].name, room[right].name) == ("minecraft:smooth_stone", "minecraft:heavy_core")


def test_a_banner_hangs_free() -> None:
    room = Room("banners", (11, 7, 11), rock=STONE)
    room.carve(box((1, 1, 1), (9, 5, 9)))
    things = load("stone_arena/_things")
    things.banner(room, (1, 4, 5), "east")
    assert room[1, 4, 5].get("facing") == "east"
    for at, facing in (((1, 1, 3), "east"), ((2, 4, 3), "east"), ((0, 4, 3), "east")):
        with pytest.raises(ValueError, match="no banner hangs"):
            things.banner(room, at, facing)
