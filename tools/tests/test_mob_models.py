"""The custom mobs' own models and textures (art/models/entity/, RLM-743): what the game gets, what is refused, and
Matěj's three picks of 2026-12-28."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from typing import Any

import pytest

from realmforge_tools.art import mob_models
from realmforge_tools.art.mob_models import BONES
from realmforge_tools.formats.png import Rgba, decode_rgba, encode_rgba
from realmforge_tools.generate import generate_all
from realmforge_tools.generate.mobs import look, raised_hands
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.schema.mob import MobDef, mob_textures
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

ASSETS = "mod/src/generated/resources/assets/realmforge"
JAVA = "io/github/matejkadlec/realmforge"
REGISTRATIONS = f"mod/src/generated/java/{JAVA}/generated/GeneratedMobs.java"
EXPECTATIONS = f"qa-mod/src/generated/java/{JAVA}/qa/generated/GeneratedMobExpectations.java"
SHEET = 32
STONE: Rgba = (120, 118, 110, 255)
ART = "model: {art: {hand_height: 6}}\n"
BODY = """name: {en_us: Hewn Brute}
archetype: melee
size: {width: 0.9, height: 2.2}
attributes: {max_health: 30, attack_damage: 5, movement_speed: 0.2}
"""


def _geometry() -> dict[str, Any]:
    """A small model with every bone: its left arm a shoulder stone first, then the arm down to 4 pixels."""
    pivots = {"body": 16, "head": 32, "left_arm": 30, "right_arm": 30, "left_leg": 16, "right_leg": 16}
    bones = []
    for name in BONES:
        bone: dict[str, Any] = {"name": name, "pivot": [0, pivots[name], 0]}
        if name != "body":
            bone["parent"] = "body"
        bone["cubes"] = [{"origin": [0, 28, 0], "size": [2, 4, 2], "uv": [0, 0], "rotation": [0, 45, 12.5]}]
        bones.append(bone)
    bones[BONES.index("left_arm")]["cubes"].append({"origin": [0, 4, 0], "size": [2, 24, 2], "uv": [8, 0]})
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.realmforge.hewn_brute",
                    "texture_width": SHEET,
                    "texture_height": SHEET,
                },
                "bones": bones,
            }
        ],
    }


def _art(repo: RepoPaths, geometry: object, *textures: str, body: str = BODY + ART) -> None:
    write(repo.content / "mobs" / "hewn_brute.yaml", f"id: hewn_brute\n{body}")
    write(repo.root / "art" / "models" / "entity" / "hewn_brute.geo.json", json.dumps(geometry))
    for n, name in enumerate(textures or ("hewn_brute",)):
        _texture(repo, name, [(120 + n, 118, 110, 255)] * SHEET**2)


def _texture(repo: RepoPaths, name: str, pixels: list[Rgba]) -> None:
    file = repo.root / "art" / "models" / "entity" / f"{name}.png"
    file.write_bytes(encode_rgba(SHEET, len(pixels) // SHEET, pixels))


def _problems(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(problem) for problem in excinfo.value.problems]


def _generate(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def test_a_mobs_own_art_takes_the_placeholders_place(repo: RepoPaths) -> None:
    geometry = _geometry()
    _art(repo, geometry)
    files = _generate(repo)
    assert json.loads(files[f"{ASSETS}/geckolib/models/entity/hewn_brute.geo.json"]) == geometry
    assert decode_rgba(files[f"{ASSETS}/textures/entity/hewn_brute.png"]) == (
        SHEET,
        SHEET,
        [STONE] * SHEET**2,
    )
    # Its animations stay the generated ones, and the hands come from hand_height, not from the shoulder stone.
    assert f"{ASSETS}/geckolib/animations/entity/hewn_brute.animation.json" in files
    ahead, up = raised_hands(30, 6)
    assert (ahead, up) == (round(24 * math.sin(math.radians(120)) / 16, 4), round((30 + 24 * 0.5) / 16, 4))
    assert (
        f"new CustomMobSpec.Hands({ahead!r}, {up!r}), CustomMobSpec.Rig.BIPED)"
        in files[REGISTRATIONS].decode()
    )
    assert f"{ahead!r}, {up!r}," in files[EXPECTATIONS].decode()


def test_every_variant_has_a_texture_of_its_own(repo: RepoPaths) -> None:
    body = BODY + ART + "variants: [{id: ruby}, {id: topaz}]\n"
    _art(repo, _geometry(), "hewn_brute_ruby", "hewn_brute_topaz", body=body)
    files = _generate(repo)
    ruby, topaz = (files[f"{ASSETS}/textures/entity/hewn_brute_{gem}.png"] for gem in ("ruby", "topaz"))
    assert ruby != topaz
    assert f"{ASSETS}/textures/entity/hewn_brute.png" not in files
    (repo.root / "art/models/entity/hewn_brute_topaz.png").unlink()
    assert _problems(repo) == [
        "art/models/entity/hewn_brute_topaz.png: the file is missing: a mob with model.art has its texture there "
        "(art/README.md)"
    ]


def _bones(geometry: dict[str, Any]) -> list[dict[str, Any]]:
    return geometry["minecraft:geometry"][0]["bones"]


def _set(bone: str, key: str, value: object) -> Callable[[dict[str, Any]], None]:
    return lambda geometry: _bones(geometry)[BONES.index(bone)].update({key: value})


def _cube(**fields: object) -> Callable[[dict[str, Any]], None]:
    return lambda geometry: _bones(geometry)[1]["cubes"][0].update(fields)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda geometry: geometry.pop("minecraft:geometry"), 'one entry in "minecraft:geometry"'),
        (
            lambda geometry: geometry["minecraft:geometry"][0]["description"].pop("texture_width"),
            "needs its texture_width and texture_height",
        ),
        (lambda geometry: _bones(geometry).pop(), "right_leg is missing"),
        (lambda geometry: _bones(geometry)[0].pop("name"), 'has no "bones" with names'),
        (_set("right_leg", "name", "left_leg"), "every bone has a name of its own"),
        (_set("head", "parent", "left_arm"), "bone head is a child of the body"),
        (_set("body", "parent", "head"), "the body has no parent"),
        (_set("left_arm", "pivot", [0, 30]), "bone left_arm: pivot is three numbers"),
        (_set("head", "cubes", []), "bone head has no cube"),
        (_cube(size=[2, 0, 2]), "bone head, cube 0: every side of its size is above 0"),
        (_cube(rotation=[0, "45", 0]), "bone head, cube 0: rotation is three numbers"),
        (_cube(uv={"north": {"uv": [0, 0], "uv_size": [2, 4]}}), "uv is a box UV"),
        (_cube(uv=[25, 0]), "its faces reach outside the 32 x 32 texture"),
        (_cube(uv=[0, 27]), "its faces reach outside the 32 x 32 texture"),
    ],
)
def test_a_model_the_game_could_not_use_is_refused(
    repo: RepoPaths, change: Callable[[dict[str, Any]], object], expected: str
) -> None:
    geometry = _geometry()
    change(geometry)
    _art(repo, geometry)
    problems = _problems(repo)
    assert len(problems) == 1
    assert problems[0].startswith("art/models/entity/hewn_brute.geo.json: ")
    assert expected in problems[0]


def test_a_missing_or_broken_model_file_is_refused(repo: RepoPaths) -> None:
    _art(repo, _geometry())
    model = repo.root / "art/models/entity/hewn_brute.geo.json"
    model.write_text("{not json", "utf-8")
    assert "cannot be read as JSON" in _problems(repo)[0]
    model.unlink()
    assert "the file is missing: a mob with model.art has its model there" in _problems(repo)[0]


@pytest.mark.parametrize("height", ["3.5", "30"])
def test_the_hands_are_on_the_arm(repo: RepoPaths, height: str) -> None:
    _art(repo, _geometry(), body=BODY + ART.replace("6", height))
    assert f"hands cannot be at {height}" in _problems(repo)[0]


@pytest.mark.parametrize(
    ("pixels", "expected"),
    [
        ([STONE] * (SHEET * 16), "is 32 x 16; the model's texture is 32 x 32"),
        ([STONE] * (SHEET**2 - 1) + [(120, 118, 110, 128)], "it has half-transparent pixels"),
    ],
)
def test_a_texture_must_fit_its_model(repo: RepoPaths, pixels: list[Rgba], expected: str) -> None:
    _art(repo, _geometry())
    _texture(repo, "hewn_brute", pixels)
    assert _problems(repo)[0].startswith("art/models/entity/hewn_brute.png: " + expected)


def test_a_file_that_is_no_png_and_one_no_mob_names_are_refused(repo: RepoPaths) -> None:
    _art(repo, _geometry())
    write(repo.root / "art/models/entity/hewn_brute.png", "no png")
    assert "not a PNG the pipeline reads" in _problems(repo)[0]
    _art(repo, _geometry(), "hewn_brute", "hewn_brute_ruby")
    problems = _problems(repo)
    assert len(problems) == 1
    assert problems[0].startswith("art/models/entity/hewn_brute_ruby.png: no mob with model.art")


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"model": {}}, "a placeholder needs its color"),
        ({"model": {"art": {"hand_height": 6}, "color": "#8C8577"}}, "only a placeholder has color"),
        ({"model": {"art": {"hand_height": 6}, "eyes": "tall"}}, "only a placeholder has eyes"),
        ({"model": {"art": {}}}, "hand_height"),
        (
            {
                "model": {"art": {"hand_height": 6}},
                "variants": [{"id": "ruby", "accent": "#C42638"}, {"id": "topaz"}],
            },
            "variant ruby: accent colours the placeholder's",
        ),
        (
            {"model": {"color": "#8C8577"}, "variants": [{"id": "ruby"}, {"id": "topaz"}]},
            "variant ruby: accent colours the placeholder's",
        ),
    ],
)
def test_a_look_is_art_or_a_placeholder(fields: dict[str, object], expected: str) -> None:
    data = {
        "id": "hewn_brute",
        "name": {"en_us": "Hewn Brute"},
        "archetype": "melee",
        "size": {"width": 0.9, "height": 2.2},
        "attributes": {"max_health": 30, "attack_damage": 5, "movement_speed": 0.2},
        **fields,
    }
    with pytest.raises(ValueError, match=expected):
        MobDef.model_validate(data)


@pytest.fixture(scope="module")
def picks() -> dict[str, MobDef]:
    """Matěj's three picks, by id."""
    content, _ = load_and_validate(RepoPaths(REPO_ROOT))
    return {entry.model.id: entry.model for entry in content.mobs if entry.model.model.art is not None}


@pytest.mark.parametrize(
    ("mob", "cubes", "sheet", "shoulder", "hands"),
    [
        ("hewn_sentinel", 67, 128, 34, 28),
        ("hewn_chanter", 52, 128, 37, 22),
        ("astone", 67, 256, 57, 47),
    ],
)
def test_matejs_picks_are_in_the_game(
    picks: dict[str, MobDef], mob: str, cubes: int, sheet: int, shoulder: float, hands: float
) -> None:
    paths = RepoPaths(REPO_ROOT)
    model = mob_models.read(paths, picks[mob])
    bones = _bones(model.geometry)
    assert sum(len(bone["cubes"]) for bone in bones) == cubes
    assert model.texture_size == (sheet, sheet)
    looked = look(picks[mob], paths)
    assert looked.geometry == json.loads(
        (paths.root / f"art/models/entity/{mob}.geo.json").read_text("utf-8")
    )
    # The raised hands stay where the placeholders had them: that many pixels down the arm from the shoulder.
    assert looked.hands == raised_hands(shoulder, shoulder - hands)
    for name in mob_textures(picks[mob]):
        source = (paths.root / f"art/models/entity/{name}.png").read_bytes()
        assert decode_rgba(looked.textures[name]) == decode_rgba(source)


@pytest.mark.parametrize("mob", ["hewn_sentinel", "hewn_chanter", "astone", "rubble_slime"])
def test_every_face_of_a_pick_is_painted(picks: dict[str, MobDef], mob: str) -> None:
    # A clear texel on a face would be a hole in the stone.
    paths = RepoPaths(REPO_ROOT)
    model = mob_models.read(paths, picks[mob])
    for name in mob_textures(picks[mob]):
        width, _, pixels = decode_rgba((paths.root / f"art/models/entity/{name}.png").read_bytes())
        for bone in _bones(model.geometry):
            for cube in bone["cubes"]:
                (w, h, d), (u, v) = cube["size"], cube["uv"]
                texels = {(x, y) for x in range(u + d, u + d + 2 * w) for y in range(v, v + d)}
                texels |= {(x, y) for x in range(u, u + 2 * (w + d)) for y in range(v + d, v + d + h)}
                clear = [at for at in sorted(texels) if pixels[at[1] * width + at[0]][3] == 0]
                assert not clear, (name, bone["name"], cube["origin"], clear[:4])


def test_a_slime_is_a_body_and_its_pieces() -> None:
    geometry = json.loads((REPO_ROOT / "art/models/entity/rubble_slime.geo.json").read_text("utf-8"))
    model = mob_models.parse(geometry, slime=True)
    assert len(model.middles) == 13 and "body" in model.middles
    with pytest.raises(mob_models.MobModelError, match="head"):
        mob_models.parse(geometry)
    bones = _bones(geometry)
    bones[:] = [bone for bone in bones if bone["name"] == "body"]
    with pytest.raises(mob_models.MobModelError, match="there are none"):
        mob_models.parse(geometry, slime=True)
