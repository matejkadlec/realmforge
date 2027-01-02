"""The quadruped rig (RLM-933): its bones, its two placeholder builds, its seven animations, and what validation
refuses of a mob on four legs."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from realmforge_tools.art import mob_models
from realmforge_tools.art.mob_models import QUADRUPED_BONES, MobModel, MobModelError
from realmforge_tools.generate import generate_all
from realmforge_tools.generate.mobs import PlaceholderModel, face, placeholder_model
from realmforge_tools.generate.quadrupeds import LEGS, animations, extent
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.mob import QUADRUPED, MobDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

ENTITY = "mod/src/generated/resources/assets/realmforge/{}/entity/{}"
NAMES = {
    "misc.idle",
    "move.walk",
    "attack.swing",
    "attack.crouch",
    "attack.curl",
    "move.lunge",
    "misc.curled",
}
SIZES = {
    "hound": [(0.9, 1.3), (0.6, 0.8), (2, 2.4)],
    "boulder": [(1.8, 1.6), (0.9, 0.8), (3.5, 3)],
}
CASES = [(build, size) for build, sizes in SIZES.items() for size in sizes]
MODEL = 'model: {rig: quadruped, build: hound, color: "#7C7A78"}\n'
BODY = """id: cave_hound
name: {en_us: Cave Hound}
size: {width: 0.9, height: 1.3}
attributes: {max_health: 30, attack_damage: 5, movement_speed: 0.2}
"""


def _mob(build: str, size: tuple[float, float] = (0.9, 1.3), **model: object) -> MobDef:
    return MobDef.model_validate(
        {
            "id": "cave_hound",
            "name": {"en_us": "Cave Hound"},
            "archetype": "melee",
            "size": {"width": size[0], "height": size[1]},
            "attributes": {"max_health": 30, "attack_damage": 5, "movement_speed": 0.2},
            "model": {"rig": "quadruped", "build": build, "color": "#7C7A78", **model},
        }
    )


def _built(build: str, size: tuple[float, float]) -> tuple[PlaceholderModel, MobModel]:
    model = placeholder_model(_mob(build, size))
    return model, mob_models.parse(model.geometry("cave_hound"), rig=QUADRUPED)


def _problems(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(problem) for problem in excinfo.value.problems]


def _write(repo: RepoPaths, rest: str) -> None:
    write(repo.content / "mobs" / "cave_hound.yaml", BODY + rest)


def _spell(repo: RepoPaths, name: str, animation: str) -> None:
    write(
        repo.content / "spells" / f"{name}.yaml",
        f"id: {name}\nname: {{en_us: Test}}\ndescription: {{en_us: Hurts.}}\nschool: realmforge:physical\n"
        "scales_with: attack_damage\ntargeting: {type: realmforge:current_target, range: 8}\n"
        f"cast: {{type: cast_time, duration_seconds: 1, animation: {animation}}}\nnpc_only: true\n"
        "effects: [{type: realmforge:damage, amount: 2, attack_damage_percent: 20}]\n",
    )


def _still(value: float | str) -> float:
    """A rotation's number without the mob's look, which the head adds."""
    return float(re.sub(r"query\.\w+( \+ )?", "", value) or 0) if isinstance(value, str) else value


def _reach(model: MobModel, pose: dict[str, Any], bone: str, at: str | None = None) -> Any:
    """Where ``bone``'s cubes reach in ``pose``, in the body's frame: turned, then moved."""
    channels = pose["bones"].get(bone, {})

    def value(name: str) -> list[float]:
        channel = channels.get(name, [0, 0, 0])
        return [_still(part) for part in (channel[at] if isinstance(channel, dict) else channel)]

    turned = extent(model.cubes[bone], model.pivots[bone], value("rotation")[0])
    _, up, back = value("position")
    return type(turned)(turned.back - back, turned.front - back, turned.low + up, turned.high + up)


@pytest.mark.parametrize(("build", "size"), CASES)
def test_a_placeholder_has_the_rigs_bones_and_its_mobs_height(build: str, size: tuple[float, float]) -> None:
    model, parsed = _built(build, size)
    geometry = model.geometry("cave_hound")["minecraft:geometry"][0]
    assert tuple(bone["name"] for bone in geometry["bones"]) == QUADRUPED_BONES
    top = max(cube.origin[1] + cube.size[1] for cube in model.cubes)
    assert top == round(size[1] * 16)
    assert all(min(cube.size) >= 1 for cube in model.cubes)
    assert all(extent(parsed.cubes[leg], parsed.pivots[leg]).low == 0 for leg in LEGS)
    # Nothing floats: each leg and the head touch the body.
    body = extent(parsed.cubes["body"], parsed.pivots["body"])
    assert all(extent(parsed.cubes[leg], parsed.pivots[leg]).high >= body.low for leg in LEGS)
    head = extent(parsed.cubes["head"], parsed.pivots["head"])
    assert head.back < body.front < head.front
    # A spell forms before its face.
    assert face(parsed) == (
        pytest.approx(head.front / 16, abs=1e-4),
        pytest.approx(parsed.face()[1] / 16, abs=1e-4),
    )


def test_the_builds_have_the_shapes_the_ticket_gives() -> None:
    _, hound = _built("hound", (0.9, 1.3))
    body = extent(hound.cubes["body"], hound.pivots["body"])
    assert body.front - body.back == pytest.approx(1.5 * 1.3 * 16, abs=1)
    assert body.low == pytest.approx(1.3 * 16 / 2, abs=1)
    _, boulder = _built("boulder", (1.8, 1.6))
    middle, *caps = (size[0] for _, size in boulder.cubes["body"])
    assert len(caps) == 2 and max(caps) < middle == pytest.approx(1.8 * 16, abs=1)
    assert extent(boulder.cubes["body"], boulder.pivots["body"]).low == pytest.approx(1.6 * 16 / 5, abs=1)


@pytest.mark.parametrize(("build", "size"), CASES)
def test_every_pose_keeps_the_feet_on_the_ground(build: str, size: tuple[float, float]) -> None:
    _, model = _built(build, size)
    found = animations(model, build, 0.5)["animations"]
    assert set(found) == NAMES

    crouch, curl = found["attack.crouch"], found["attack.curl"]
    for pose in (crouch, curl):
        assert pose["loop"] == "hold_on_last_frame"
        assert set(pose["bones"]) == set(QUADRUPED_BONES)
    end = f"{crouch['animation_length']:g}"
    sunk = crouch["bones"]["body"]["position"][end][1]
    assert sunk == -3
    for leg in LEGS:
        # A long leg that folds may leave the ground by less than its own foot; none goes into it.
        assert -0.01 <= _reach(model, crouch, leg, end).low + sunk < 2
    assert _reach(model, crouch, "back_left_leg", end).low + sunk == 0

    # Curled up, all of it lies inside the body, which lies on the ground.
    curled = found["misc.curled"]
    assert curled["loop"] is True
    body = extent(model.cubes["body"], model.pivots["body"])
    assert body.low + curled["bones"]["body"]["position"][1] == 0
    for bone in (*LEGS, "head"):
        reach = _reach(model, curled, bone)
        assert body.low < reach.low and reach.high < body.high + 1, bone
        assert body.back < reach.back and reach.front < body.front, bone


def test_the_walk_swings_diagonal_pairs_against_each_other() -> None:
    for build, size in CASES:
        _, model = _built(build, size)
        walk = animations(model, build, 0.5)["animations"]["move.walk"]["bones"]
        assert walk["front_left_leg"] == walk["back_right_leg"]
        assert walk["front_right_leg"] == walk["back_left_leg"]
        left, right = (walk[leg]["rotation"]["0.0"][0] for leg in ("front_left_leg", "front_right_leg"))
        assert left == -right != 0


def test_the_bite_takes_the_swings_time() -> None:
    _, model = _built("hound", (0.9, 1.3))
    bite = animations(model, "hound", 0.75)["animations"]["attack.swing"]
    assert bite["animation_length"] == 0.75
    assert "loop" not in bite
    assert [_still(frame[0]) for frame in bite["bones"]["head"]["rotation"].values()] == [0, 25, 0]
    # Towards -z, where the model looks.
    assert [frame[2] for frame in bite["bones"]["body"]["position"].values()] == [0, -2, 0]


def test_a_hound_leaps_stretched_out_and_a_boulder_rolls_forward() -> None:
    _, hound = _built("hound", (0.9, 1.3))
    leap = animations(hound, "hound", 0.5)["animations"]["move.lunge"]["bones"]
    assert leap["front_left_leg"]["rotation"][0] < -45 and leap["back_left_leg"]["rotation"][0] > 45
    _, boulder = _built("boulder", (1.8, 1.6))
    roll = animations(boulder, "boulder", 0.5)["animations"]["move.lunge"]
    assert roll["loop"] is True and roll["animation_length"] == 0.4
    body = roll["bones"]["body"]
    assert body["rotation"] == {"0.0": [0, 0, 0], "0.4": [360, 0, 0]}
    # Its lowest edge is on the ground at every step.
    for step, (time, place) in enumerate(body["position"].items()):
        assert float(time) == pytest.approx(step * 0.05)
        low = extent(boulder.cubes["body"], boulder.pivots["body"], step * 45).low
        assert low + place[1] == pytest.approx(0, abs=0.001)


def test_the_test_mobs_generate_their_files() -> None:
    paths = RepoPaths()
    content, _ = load_and_validate(paths)
    files = {paths.rel(path): data for path, data in generate_all(content, paths).items()}
    for name in ("test_hound", "test_boulder"):
        assert ENTITY.format("geckolib/models", f"{name}.geo.json") in files
        assert ENTITY.format("textures", f"{name}.png") in files
        animated = json.loads(files[ENTITY.format("geckolib/animations", f"{name}.animation.json")])
        assert set(animated["animations"]) == NAMES


@pytest.mark.parametrize(
    ("model", "expected"),
    [
        ({"rig": "quadruped"}, "the build of a quadruped is hound or boulder, not humanoid"),
        ({"build": "hound"}, "the build of a biped is humanoid or slim or golem, not hound"),
        ({"rig": "quadruped", "build": "hound", "arm_thickness": 4}, "a quadruped has no arms"),
        ({"rig": "centaur"}, "Input should be 'biped' or 'quadruped'"),
    ],
)
def test_a_rig_has_builds_of_its_own(model: dict, expected: str) -> None:
    data = _mob("hound").model_dump(exclude_unset=True) | {"model": {"color": "#7C7A78", **model}}
    with pytest.raises(ValueError, match=expected):
        MobDef.model_validate(data)


def _art(
    repo: RepoPaths, geometry: dict[str, Any], model: str = "{rig: quadruped, build: boulder, art: {}}"
) -> None:
    _write(repo, f"archetype: melee\nmodel: {model}\n")
    directory = repo.root / "art" / "models" / "entity"
    write(directory / "cave_hound.geo.json", json.dumps(geometry))


def test_a_quadruped_with_art_moves_as_its_model_allows(repo: RepoPaths) -> None:
    geometry = placeholder_model(_mob("hound")).geometry("cave_hound")
    # A bone that no animation turns is welcome, whatever its parent.
    bones = geometry["minecraft:geometry"][0]["bones"]
    bones.append({"name": "jaw", "parent": "head", "pivot": [0, 0, 0], "cubes": []})
    _art(repo, geometry)
    source = RepoPaths().mod_generated / "resources/assets/realmforge/textures/entity/test_hound.png"
    (repo.root / "art/models/entity/cave_hound.png").write_bytes(source.read_bytes())
    content, _ = load_and_validate(repo)
    files = {repo.rel(path): data for path, data in generate_all(content, repo).items()}
    assert json.loads(files[ENTITY.format("geckolib/models", "cave_hound.geo.json")]) == geometry
    animated = json.loads(files[ENTITY.format("geckolib/animations", "cave_hound.animation.json")])
    # Its build says how it lunges.
    assert animated["animations"]["move.lunge"]["animation_length"] == 0.4


def test_a_quadruped_without_a_leg_is_refused(repo: RepoPaths) -> None:
    geometry = placeholder_model(_mob("hound")).geometry("cave_hound")
    bones = geometry["minecraft:geometry"][0]["bones"]
    bones[:] = [bone for bone in bones if bone["name"] != "back_left_leg"]
    _art(repo, geometry)
    assert any("back_left_leg is missing" in problem for problem in _problems(repo))


def test_a_biped_model_is_no_quadrupeds() -> None:
    geometry = placeholder_model(_mob("hound")).geometry("cave_hound")
    with pytest.raises(MobModelError, match="left_arm is missing"):
        mob_models.parse(geometry)


def test_a_quadruped_has_no_hand_height(repo: RepoPaths) -> None:
    geometry = placeholder_model(_mob("hound")).geometry("cave_hound")
    _art(repo, geometry, "{rig: quadruped, build: hound, art: {hand_height: 6}}")
    assert any("a quadruped has no hands" in problem for problem in _problems(repo))


@pytest.mark.parametrize(
    ("rig", "animation", "refused"),
    [
        ("quadruped", "raise", True),
        ("quadruped", "slam", True),
        ("quadruped", "crouch", False),
        ("quadruped", "curl", False),
        ("biped", "slam", False),
        ("biped", "crouch", True),
        ("biped", "curl", True),
    ],
)
@pytest.mark.parametrize("archetype", ["melee", "caster"])
def test_a_mob_casts_with_its_rigs_animations(
    repo: RepoPaths, archetype: str, rig: str, animation: str, refused: bool
) -> None:
    _spell(repo, "cave_bark", animation)
    casts, path = {
        "melee": ("melee: {abilities: [{spell: realmforge:cave_bark}]}", "melee.abilities.0.spell"),
        "caster": ("caster: {spells: [realmforge:cave_bark]}", "caster.spells.0"),
    }[archetype]
    model = MODEL if rig == "quadruped" else 'model: {color: "#7C7A78"}\n'
    _write(repo, f"archetype: {archetype}\n{casts}\n{model}")
    if not refused:
        load_and_validate(repo)
        return
    expected = (
        f"{path}: realmforge:cave_bark is cast with the animation {animation}, which the model of a {rig}"
    )
    assert any(expected in problem for problem in _problems(repo))


@pytest.mark.parametrize("place", ["on_enter", "abilities"])
def test_a_boss_casts_with_its_rigs_animations(repo: RepoPaths, place: str) -> None:
    _spell(repo, "cave_bark", "crouch")
    file = repo.content / "bosses" / "test_titan.yaml"
    text = file.read_text("utf-8")
    spell = re.search(
        r"on_enter: \[(realmforge:\w+)" if place == "on_enter" else r"spell: (realmforge:\w+)", text
    )
    assert spell is not None
    at = spell.start(1)
    file.write_text(text[:at] + "realmforge:cave_bark" + text[spell.end(1) :], "utf-8")
    problems = _problems(repo)
    assert any(f".{place}.0" in p and "the model of a biped does not have" in p for p in problems), problems
