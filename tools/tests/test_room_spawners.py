"""Spawners, chests and barrels of the room kit, and how many mobs a spawner's first wave brings (RLM-819)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from realmforge_tools.content import load_content
from realmforge_tools.formats.nbt import Int, Short, int_list
from realmforge_tools.generate.gametest import spawner_rooms
from realmforge_tools.id_universe import IdUniverse, load_vanilla
from realmforge_tools.project import DATA_VERSION, REPO_ROOT, RepoPaths
from realmforge_tools.rooms.containers import candidates
from realmforge_tools.rooms.importer import spawner_data
from realmforge_tools.rooms.kit import Room, box, scripts
from realmforge_tools.rooms.kit.checks import FIRST_WAVE, check_built, check_room
from realmforge_tools.rooms.kit.spawners import first_wave, first_wave_of, mob_size, spawners
from realmforge_tools.rooms.structure import Pos, Structure, read_structure, write_structure
from realmforge_tools.validate import universe_with_content

STONE = "minecraft:stone"
ZOMBIE = "minecraft:zombie"
MIDDLE = (10, 1, 7)
FURNISHED = {
    "prisoners_kingdom/pk_hall_pillars": {"spawner": 2, "chest": 1, "barrel": 1},
    "prisoners_kingdom/pk_hall_bridge": {"spawner": 2, "chest": 1, "barrel": 1},
    "prisoners_kingdom/pk_hall_cellblock": {"spawner": 3, "chest": 1, "barrel": 2},
    "prisoners_kingdom/pk_hall_guardroom": {"spawner": 1, "chest": 1, "barrel": 1},
    "prisoners_kingdom/pk_hall_guardroom_through": {"spawner": 1, "chest": 1, "barrel": 1},
    "prisoners_kingdom/pk_hall_pit": {"spawner": 2, "chest": 1, "barrel": 1},
    "prisoners_kingdom/pk_hall_refectory": {"spawner": 2, "chest": 1, "barrel": 2},
    "prisoners_kingdom/pk_treasure_strongroom": {"chest": 4, "barrel": 1},
    "prisoners_kingdom/pk_corridor_vaulted": {"barrel": 1},
    "catacombs/cat_hall_pillars": {"spawner": 2},
    "catacombs/cat_treasure_strongroom": {"chest": 3},
}


@pytest.fixture(scope="module")
def universe() -> IdUniverse:
    paths = RepoPaths()
    return universe_with_content(load_vanilla(paths), load_content(paths, read_templates=False))


def hall() -> Room:
    """A plain lit hall with 19 x 6 x 18 blocks of open space and a doorway in the south."""
    room = Room("hall", (21, 8, 21), rock=STONE)
    room.carve(box((1, 1, 1), (19, 6, 18)))
    room.carve(box((9, 1, 19), (11, 3, 19)))
    room.doorway("south", 1)
    for x in (5, 15):
        for z in (4, 15):
            room.put((x, 6, z), "minecraft:lantern[hanging=true]")
    room.put((10, 6, 12), "minecraft:lantern[hanging=true]")
    return room


def problems(room: Room, universe: IdUniverse) -> str:
    return "\n".join(f"{where}: {what}" for where, what in check_room(room, universe))


def wave(room: Room, pos: Pos, count: int = 4, spawn_range: int = 4) -> float:
    return first_wave(room.structure(), pos, count, spawn_range)


# --- a spawner's data -----------------------------------------------------------------------------------------------


def test_a_spawner_carries_vanillas_settings_and_its_mob_twice(universe: IdUniverse) -> None:
    room = hall()
    room.spawner(MIDDLE, ZOMBIE)
    assert problems(room, universe) == ""
    (block,) = [b for b in room.structure().blocks if b.state.name == "minecraft:spawner"]
    data = block.nbt
    assert data is not None and data["id"] == "minecraft:mob_spawner"
    settings = {key: data[key].value for key in data if key not in ("id", "SpawnData", "SpawnPotentials")}
    assert settings == {
        "Delay": 20,
        "MinSpawnDelay": 200,
        "MaxSpawnDelay": 800,
        "SpawnCount": 4,
        "MaxNearbyEntities": 6,
        "RequiredPlayerRange": 16,
        "SpawnRange": 4,
    }
    (potential,) = data["SpawnPotentials"].items
    for spawn in (data["SpawnData"], potential["data"]):
        assert spawn["entity"] == {"id": ZOMBIE}
        for limit in ("block_light_limit", "sky_light_limit"):
            light = spawn["custom_spawn_rules"][limit]
            assert (light["min_inclusive"].value, light["max_inclusive"].value) == (0, 15)


def test_a_spawner_takes_its_own_settings_and_a_spot() -> None:
    room = hall()
    room.spot("bay", "spawner", MIDDLE)
    room.spawner(
        "bay", ZOMBIE, count=6, nearby=8, delay=1, min_delay=2, max_delay=3, player_range=9, spawn_range=5
    )
    data = room.data[MIDDLE]
    names = ("SpawnCount", "MaxNearbyEntities", "Delay", "MinSpawnDelay", "MaxSpawnDelay")
    assert [data[name].value for name in names] == [6, 8, 1, 2, 3]
    assert (data["RequiredPlayerRange"].value, data["SpawnRange"].value) == (9, 5)
    with pytest.raises(ValueError, match="no spot attic; there are: bay"):
        room.spawner("attic", ZOMBIE)


def test_the_light_rules_are_read_back_from_a_template() -> None:
    room = hall()
    room.spawner(MIDDLE, ZOMBIE, count=5)
    (read,) = spawners(read_structure(write_structure(room.structure())))
    assert (read.pos, read.mob, read.count, read.spawn_range, read.any_light) == (MIDDLE, ZOMBIE, 5, 4, True)


def with_spawner(data: dict[str, object]) -> Structure:
    room = hall()
    room.put(MIDDLE, "minecraft:spawner", data)
    return room.structure()


def test_a_spawner_that_wants_the_dark_is_refused(universe: IdUniverse) -> None:
    bare = spawner_data(ZOMBIE, DATA_VERSION)
    lit = spawner_data(ZOMBIE, DATA_VERSION, any_light=True)
    assert check_built(with_spawner(lit), universe) == []
    half = {**lit, "SpawnPotentials": bare["SpawnPotentials"]}
    dim = spawner_data(ZOMBIE, DATA_VERSION, any_light=True)
    dim["SpawnData"]["custom_spawn_rules"]["block_light_limit"]["max_inclusive"] = 7
    for data in (bare, half, {**bare, "SpawnPotentials": lit["SpawnPotentials"]}, dim):
        ((where, what),) = check_built(with_spawner(data), universe)
        assert where == "spawner at 10 1 7" and "its first wave fails in a lit room" in what
    with pytest.raises(ValueError, match="custom spawn rules"):
        spawner_data(ZOMBIE, 2000, any_light=True)


@pytest.mark.parametrize(
    ("limit", "any_light"),
    [
        (None, True),
        (int_list(0, 15), True),
        (int_list(0, 7), False),
        (int_list(8, 15), False),
        (Int(0), False),
        (Int(15), False),
        ({"min_inclusive": Int(0), "max_inclusive": Int(15)}, True),
        ({"min_inclusive": Int(0), "max_inclusive": Int(7)}, False),
    ],
)
def test_a_light_limit_is_read_in_every_form_the_game_writes(limit: object, any_light: bool) -> None:
    for name in ("block_light_limit", "sky_light_limit"):
        data = spawner_data(ZOMBIE, DATA_VERSION, any_light=True)
        data["SpawnData"]["custom_spawn_rules"] = {} if limit is None else {name: limit}
        (read,) = spawners(read_structure(write_structure(with_spawner(data))))
        assert read.any_light is any_light


def test_a_spawner_needs_a_mob_there_is(universe: IdUniverse) -> None:
    room = hall()
    room.spawner(MIDDLE, "realmforge:hewn_gardener")
    assert "there is no entity type realmforge:hewn_gardener" in problems(room, universe)
    empty = check_built(with_spawner({"id": "minecraft:mob_spawner"}), universe)
    assert "spawns nothing" in empty[0][1]


# --- the first wave -------------------------------------------------------------------------------------------------


def test_an_open_floor_gives_two_and_a_half_mobs() -> None:
    room = hall()
    room.spawner(MIDDLE, ZOMBIE)
    assert 2.3 <= wave(room, MIDDLE) <= 2.7
    assert wave(room, MIDDLE, 6) == pytest.approx(1.5 * wave(room, MIDDLE))


def test_a_wall_costs_nearly_half_and_a_higher_count_makes_up_for_it(universe: IdUniverse) -> None:
    room = hall()
    room.spawner((1, 1, 9), ZOMBIE)
    assert "its first wave brings 1.39 minecraft:zombie" in problems(room, universe)
    room.spawner((1, 1, 9), ZOMBIE, count=6)
    assert problems(room, universe) == ""
    assert 2.0 < wave(room, (1, 1, 9), 6) < 2.4


def test_a_niche_is_refused(universe: IdUniverse) -> None:
    room = hall()
    room.fill(box((1, 1, 1), (4, 6, 4)), STONE)
    room.carve(box((2, 1, 3), (3, 4, 4)))
    room.spawner((2, 1, 3), ZOMBIE)
    assert wave(room, (2, 1, 3)) < 1
    assert "fewer than 2" in problems(room, universe)


def test_a_wave_ends_at_the_cap_of_nearby_mobs(universe: IdUniverse) -> None:
    def waves(**settings: int) -> tuple[float, str]:
        room = hall()
        room.spawner(MIDDLE, ZOMBIE, **settings)
        structure = room.structure()
        (spawner,) = spawners(structure)
        return first_wave_of(structure, spawner), problems(room, universe)

    lone, refused = waves(nearby=1)
    assert lone == 1
    assert (
        "its first wave brings 1.00 minecraft:zombie on average, fewer than 2: give it a higher nearby"
        in refused
    )
    assert waves(count=20) == (6, "")
    assert waves(count=20, nearby=10) == (10, "")
    assert 2.3 <= waves()[0] <= 2.7, "the usual four tries stay below the usual cap"
    (bare,) = spawners(with_spawner(spawner_data(ZOMBIE, DATA_VERSION, any_light=True)))
    assert bare.nearby == 6, "vanilla's, when it is not said"


def test_what_stands_round_a_spawner_costs_mobs() -> None:
    def beside(material: str) -> float:
        room = hall()
        room.spawner(MIDDLE, ZOMBIE)
        room.fill(box((8, 1, 6), (9, 1, 8)), material)
        return wave(room, MIDDLE)

    free = beside("minecraft:air")
    assert beside("minecraft:stone_button[face=floor,facing=north,powered=false]") == free
    slab, full, fence = (
        beside(name) for name in ("minecraft:stone_slab[type=bottom]", STONE, "minecraft:oak_fence")
    )
    assert fence < full == slab < free, "a mob stands on a block a block higher, but not on a fence"


def test_a_big_mob_finds_less_room() -> None:
    assert mob_size("realmforge:hewn_sentinel") == (1.2, 3.0)
    assert mob_size("minecraft:spider") == (1.4, 0.9)
    assert mob_size("minecraft:husk") == mob_size("elsewhere:mob") == (0.6, 1.95)
    room = hall()
    room.fill(box((1, 4, 1), (19, 6, 18)), STONE)
    room.spawner(MIDDLE, "realmforge:hewn_sentinel")
    structure = room.structure()
    (spawner,) = spawners(structure)
    assert 0 < first_wave_of(structure, spawner) < 0.6 * wave(room, MIDDLE), (
        "three high, it cannot come a block up"
    )


def test_water_is_lost_to_every_mob_but_those_that_come_in_it() -> None:
    def of(mob: str) -> float:
        room = hall()
        room.fill(box((1, 1, 1), (19, 2, 18)), "minecraft:water")
        room.spawner(MIDDLE, mob)
        structure = room.structure()
        (spawner,) = spawners(structure)
        return first_wave_of(structure, spawner)

    assert of(ZOMBIE) == 0
    assert of("minecraft:drowned") == wave(hall_with(MIDDLE), MIDDLE) > 2


def hall_with(pos: Pos) -> Room:
    room = hall()
    room.spawner(pos, ZOMBIE)
    return room


def test_an_open_trapdoor_fills_the_side_it_faces_away_from() -> None:
    """A rail on the far edge of its cells leaves a mob more room than one on the near edge, and a shut one the least."""

    def railed(state: str) -> float:
        room = hall_with(MIDDLE)
        room.fill(box((1, 1, 9), (19, 1, 9)), f"minecraft:iron_trapdoor[{state}]")
        return wave(room, MIDDLE)

    far, near = railed("facing=north,open=true"), railed("facing=south,open=true")
    full = hall_with(MIDDLE)
    full.fill(box((1, 1, 9), (19, 1, 9)), STONE)
    assert wave(full, MIDDLE) < near < far < wave(hall_with(MIDDLE), MIDDLE)


def test_bars_are_as_thin_as_in_the_game() -> None:
    """A mob stands close beside bars, so a walkway along a cell's front gets out more than one along a wall."""

    def beside(block: str) -> float:
        room = hall_with(MIDDLE)
        room.fill(box((1, 1, 9), (19, 3, 9)), block)
        return wave(room, MIDDLE)

    assert beside(STONE) < beside("minecraft:iron_bars") < wave(hall_with(MIDDLE), MIDDLE)


def test_the_game_tests_know_the_number() -> None:
    """``RoomKitGameTests`` holds it to what the game brings."""
    rooms = spawner_rooms()
    assert set(rooms) == {"any_light", "no_rules"}
    assert first_wave(rooms["any_light"], (4, 1, 4), 4, 4) == pytest.approx(2.33, abs=0.005)
    assert [s.any_light for name in ("any_light", "no_rules") for s in spawners(rooms[name])] == [True, False]


# --- where a spawner stands -----------------------------------------------------------------------------------------


def test_a_spawner_keeps_away_from_the_doorway(universe: IdUniverse) -> None:
    for z, refused in ((13, False), (14, True)):
        room = hall()
        room.spawner((10, 1, z), ZOMBIE)
        assert (
            "only 6 from a doorway: a spawner keeps more than 6 away" in problems(room, universe)
        ) == refused


def test_a_player_gets_next_to_a_spawner(universe: IdUniverse) -> None:
    room = hall()
    room.fill(box((9, 1, 6), (11, 2, 8)), STONE)
    room.spawner(MIDDLE, ZOMBIE, count=8)
    assert "no player gets next to it to break it" in problems(room, universe)


# --- chests and barrels ---------------------------------------------------------------------------------------------


def test_chests_and_barrels_are_real_blocks(universe: IdUniverse) -> None:
    room = hall()
    room.spot("west", "chest", (1, 1, 5), "east")
    room.chest("west")
    room.chest((19, 1, 5), "west", trapped=True)
    room.barrel((1, 1, 8))
    room.barrel((19, 1, 8), "west")
    assert problems(room, universe) == ""
    placed = {b.pos: (str(b.state), (b.nbt or {}).get("id")) for b in room.structure().blocks}
    assert placed[1, 1, 5] == (
        "minecraft:chest[facing=east,type=single,waterlogged=false]",
        "minecraft:chest",
    )
    assert placed[19, 1, 5] == (
        "minecraft:trapped_chest[facing=west,type=single,waterlogged=false]",
        "minecraft:trapped_chest",
    )
    assert placed[1, 1, 8] == ("minecraft:barrel[facing=up,open=false]", "minecraft:barrel")
    assert placed[19, 1, 8] == ("minecraft:barrel[facing=west,open=false]", "minecraft:barrel")
    drawn = {(c.pos, c.kind) for c in candidates(room.structure())}
    assert drawn == {((1, 1, 5), "chest"), ((1, 1, 8), "barrel"), ((19, 1, 8), "barrel")}, (
        "a trapped one stays"
    )


def test_a_container_needs_a_front() -> None:
    room = hall()
    room.spot("bare", "chest", (1, 1, 5))
    with pytest.raises(ValueError, match="which way does the chest"):
        room.chest("bare")
    with pytest.raises(ValueError, match="which way does the chest"):
        room.chest((1, 1, 5), "up")
    with pytest.raises(ValueError, match="which way does the barrel"):
        room.barrel((1, 1, 5), "inwards")


def test_a_container_nobody_can_open_is_refused(universe: IdUniverse) -> None:
    room = hall()
    room.chest((1, 1, 5), "west")
    room.barrel((19, 1, 5), "east")
    room.barrel((5, 3, 5))
    room.chest((1, 1, 12), "east")
    room.put((1, 2, 12), STONE)
    found = problems(room, universe)
    assert "chest at 1 1 5: no player gets in front of it, on its west side" in found
    assert "barrel at 19 1 5: no player gets in front of it, on its east side" in found
    assert (
        "barrel at 5 3 5: stands on nothing" in found
        and "barrel at 5 3 5: no player gets next to it" in found
    )
    assert "chest at 1 1 12: cannot be opened under minecraft:stone" in found


# --- the rooms ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", FURNISHED)
def test_the_rooms_hold_what_was_asked_for(name: str) -> None:
    structure = scripts.run(REPO_ROOT / scripts.ROOM_SCRIPTS / f"{name}.py").structure()
    blocks = [b.state.name.partition(":")[2] for b in structure.blocks]
    found = {kind: blocks.count(kind) for kind in ("spawner", "chest", "barrel")}
    assert {kind: count for kind, count in found.items() if count} == FURNISHED[name]
    assert all(first_wave_of(structure, s) >= FIRST_WAVE for s in spawners(structure))


@pytest.mark.parametrize(
    ("shape", "kinds"),
    [("hall_pillars", ("minecraft:spawner",)), ("treasure_strongroom", ("minecraft:chest",))],
)
def test_two_dungeons_do_not_mirror_each_other(shape: str, kinds: tuple[str, ...]) -> None:
    def cells(name: str) -> tuple[frozenset[Pos], Pos]:
        structure = scripts.run(REPO_ROOT / scripts.ROOM_SCRIPTS / f"{name}_{shape}.py").structure()
        return frozenset(b.pos for b in structure.blocks if b.state.name in kinds), structure.size

    ours, size = cells("prisoners_kingdom/pk")
    theirs, _ = cells("catacombs/cat")
    assert not ours & theirs, "each dungeon uses spots of its own"
    for flip_x in (False, True):
        for flip_z in (False, True):
            turned = {
                (size[0] - 1 - x if flip_x else x, y, size[2] - 1 - z if flip_z else z) for x, y, z in theirs
            }
            assert turned != ours


def test_an_adopted_room_says_what_its_own_spawners_do(tmp_path: Path, universe: IdUniverse) -> None:
    source = REPO_ROOT / scripts.ROOM_SCRIPTS / "prisoners_kingdom" / "pk_hall_pillars.py"
    script = tmp_path / "art" / "rooms" / "prisoners_kingdom" / source.name
    script.parent.mkdir(parents=True)
    for suffix in (".py", ".json"):
        script.with_suffix(suffix).write_bytes(source.with_suffix(suffix).read_bytes())
    structure = scripts.run(source).structure()
    kept = tuple(b for b in structure.blocks if b.pos != (7, 1, 7))
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(replace(structure, blocks=kept)))
    assert scripts.adopt(script, saved, universe, "a spawner less") == []
    text = script.with_suffix(".json").read_text(encoding="utf-8")
    assert text.count("first_wave") == 1 and "minecraft:skeleton" in text and "cameras" in text


def test_an_adopted_spawner_waits_as_it_was_built_to(tmp_path: Path, universe: IdUniverse) -> None:
    """While Matěj stood in the room its spawners counted down, and the save holds what was left of it."""
    script = tmp_path / "art" / "rooms" / "test" / "hall.py"
    script.parent.mkdir(parents=True)
    script.write_text("def build():\n    ...\n", encoding="utf-8")
    template = script.with_suffix(".nbt")
    room = hall()
    room.spawner(MIDDLE, ZOMBIE, delay=60)
    template.write_bytes(write_structure(room.structure()))
    room.spawner((5, 1, 7), ZOMBIE)
    ran = tuple(
        replace(b, nbt={**b.nbt, "Delay": Short(640)}) if b.nbt and "Delay" in b.nbt else b
        for b in room.structure().blocks
    )
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(replace(room.structure(), blocks=ran)))
    scripts.adopt(script, saved, universe, "one more")
    delays = {
        b.pos: b.nbt["Delay"].value
        for b in read_structure(template.read_bytes()).blocks
        if b.nbt and "Delay" in b.nbt
    }
    assert delays == {MIDDLE: 60, (5, 1, 7): 20}


def dark_hall(tmp_path: Path) -> tuple[Path, Path]:
    """A script whose room was built, and the room as the game saves it once its spawner wants the dark."""
    script = tmp_path / "art" / "rooms" / "test" / "hall.py"
    script.parent.mkdir(parents=True)
    script.write_text("def build():\n    ...\n", encoding="utf-8")
    room = hall()
    room.spawner(MIDDLE, ZOMBIE)
    script.with_suffix(".nbt").write_bytes(write_structure(room.structure()))
    data = spawner_data(ZOMBIE, DATA_VERSION, any_light=True)
    data["SpawnData"]["custom_spawn_rules"] = {"block_light_limit": int_list(0, 7)}
    saved = tmp_path / "saved.nbt"
    saved.write_bytes(write_structure(with_spawner(data)))
    return script, saved


def test_an_adopted_spawner_that_wants_the_dark_is_reported(tmp_path: Path, universe: IdUniverse) -> None:
    script, saved = dark_hall(tmp_path)
    ((where, what),) = scripts.adopt(script, saved, universe, "a darker spawner")
    assert where == "spawner at 10 1 7" and "its first wave fails in a lit room" in what
    assert scripts.retired(script)


def test_a_room_that_cannot_be_taken_in_leaves_every_file(tmp_path: Path, universe: IdUniverse) -> None:
    script, saved = dark_hall(tmp_path)
    script.with_suffix(".json").write_text("{", encoding="utf-8")
    before = {path: path.read_bytes() for path in script.parent.iterdir()}
    with pytest.raises(ValueError):
        scripts.adopt(script, saved, universe, "a broken .json")
    assert {path: path.read_bytes() for path in script.parent.iterdir()} == before
