"""The custom mobs' own models and textures (RLM-743, ADR 0083), which take the placeholders' place.

A mob whose YAML has ``model.art`` (``content/mobs/<id>.yaml``) brings its look in ``art/models/entity/``:

- ``<id>.geo.json``, its model: Bedrock geometry with box UVs, as a script or Blockbench writes it for GeckoLib;
- ``<id>.png``, its texture, or one per variant, ``<id>_<variant>.png``, all on the model's one UV layout.

``rf gen`` writes both to the game as they are (the texture re-encoded by our own encoder, so it is byte-identical on
every machine). ``problems`` refuses what the game would draw wrong: a model without the bones that the animations turn
(``BONES_BY_RIG``, each a child of the body; a slime's are its pieces, which it names itself), a cube whose texture lies outside the sheet, a texture of another size than the
model says or with half-transparent pixels, and files that no mob names. A mob's texture keeps its own colours: the
project palette is for the 16 x 16 textures (ADR 0083).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from realmforge_tools.content import Content
from realmforge_tools.formats.png import PngError, decode_rgba, encode_rgba
from realmforge_tools.problems import Problem
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.mob import BIPED, QUADRUPED, SLIME, MobDef, mob_textures

MODELS_DIR = Path("art") / "models" / "entity"
SUFFIX = ".geo.json"
# The bones the animations turn (generate/mobs.py), the body first: every other one is its child. A quadruped's are
# RLM-933's. A model may have more bones, which no animation turns.
BONES = ("body", "head", "left_arm", "right_arm", "left_leg", "right_leg")
QUADRUPED_BONES = ("body", "head", "front_left_leg", "front_right_leg", "back_left_leg", "back_right_leg")
BONES_BY_RIG = {BIPED: BONES, QUADRUPED: QUADRUPED_BONES}

Triple = tuple[float, float, float]
# A cube's origin (its lowest corner) and size, in model pixels.
Box = tuple[Triple, Triple]


class MobModelError(Exception):
    """A mob's model or texture that ``rf gen`` cannot use, with what is wrong."""


@dataclass(frozen=True)
class MobModel:
    """A mob's own model: its geometry as the file has it, its texture's size, the ends of its left arm, which hangs
    down: the shoulder it turns about and its lowest cube corner, in model pixels above the feet (0 for a slime and a
    quadruped, which have none), and of every bone the animations turn where the middle of its cubes is, its pivot and
    its cubes as the file places them (a cube's own rotation left out)."""

    geometry: dict[str, Any]
    texture_size: tuple[int, int]
    shoulder: float
    arm_end: float
    middles: dict[str, Triple]
    pivots: dict[str, Triple]
    cubes: dict[str, list[Box]]

    def face(self) -> tuple[float, float]:
        """The middle of the front face of its head, in model pixels in front of its middle and above its feet: where
        a quadruped, which has no hands, forms what its spell throws. The model looks towards -z, so that face is the
        head's foremost cube's: a muzzle's."""
        front = min(origin[2] for origin, _ in self.cubes["head"])
        foremost = [box for box in self.cubes["head"] if box[0][2] == front]
        return -front, _middle(foremost)[1]


def models_dir(paths: RepoPaths) -> Path:
    return paths.root / MODELS_DIR


def model_path(paths: RepoPaths, mob: str) -> Path:
    """Where the model of the mob ``mob`` is: ``art/models/entity/<id>.geo.json``."""
    return models_dir(paths) / f"{mob}{SUFFIX}"


def texture_path(paths: RepoPaths, name: str) -> Path:
    """Where the texture ``name`` (``mob_textures``) is: ``art/models/entity/<name>.png``."""
    return models_dir(paths) / f"{name}.png"


def _number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _triple(value: Any, what: str) -> Triple:
    if not isinstance(value, list) or len(value) != 3 or not all(_number(number) for number in value):
        raise MobModelError(f"{what} is three numbers, not {value!r}")
    return (float(value[0]), float(value[1]), float(value[2]))


def _check_cube(cube: Any, where: str, sheet: tuple[int, int]) -> tuple[Triple, Triple]:
    """The origin and size of ``cube``, whose box UV must lie inside the texture."""
    if not isinstance(cube, dict):
        raise MobModelError(f"{where} is an object")
    origin = _triple(cube.get("origin"), f"{where}: origin")
    size = _triple(cube.get("size"), f"{where}: size")
    if min(size) <= 0:
        raise MobModelError(f"{where}: every side of its size is above 0, not {list(size)}")
    for turn in ("pivot", "rotation"):
        if turn in cube:
            _triple(cube[turn], f"{where}: {turn}")
    uv = cube.get("uv")
    if not isinstance(uv, list) or len(uv) != 2 or not all(_number(number) for number in uv):
        raise MobModelError(f"{where}: uv is a box UV, two numbers, not {uv!r}")
    # A box UV unwraps the cube's six faces, 2 x (width + depth) wide and depth + height tall.
    right, bottom = uv[0] + 2 * (size[0] + size[2]), uv[1] + size[2] + size[1]
    if min(uv) < 0 or right > sheet[0] or bottom > sheet[1]:
        raise MobModelError(f"{where}: its faces reach outside the {sheet[0]} x {sheet[1]} texture")
    return origin, size


def _middle(cubes: list[Box]) -> Triple:
    """The middle of the box round ``cubes``, each an origin and a size."""
    low = [min(origin[axis] for origin, _ in cubes) for axis in range(3)]
    high = [max(origin[axis] + size[axis] for origin, size in cubes) for axis in range(3)]
    return ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2)


def parse(data: Any, slime: bool = False, rig: str = BIPED) -> MobModel:
    """The mob model in Bedrock geometry ``data``, a ``slime``'s or one with the bones of ``rig``. Raises ``MobModelError`` for
    one that the animations or the game could not use."""
    geometries = data.get("minecraft:geometry") if isinstance(data, dict) else None
    if not isinstance(geometries, list) or len(geometries) != 1 or not isinstance(geometries[0], dict):
        raise MobModelError('a mob\'s model is Bedrock geometry with one entry in "minecraft:geometry"')
    description = geometries[0].get("description")
    sheet = (
        (description.get("texture_width"), description.get("texture_height"))
        if isinstance(description, dict)
        else (None, None)
    )
    if not all(isinstance(side, int) and not isinstance(side, bool) and side > 0 for side in sheet):
        raise MobModelError("the geometry's description needs its texture_width and texture_height")
    bones = geometries[0].get("bones")
    if not isinstance(bones, list) or not all(
        isinstance(bone, dict) and isinstance(bone.get("name"), str) for bone in bones
    ):
        raise MobModelError('the geometry has no "bones" with names')
    by_name = {bone["name"]: bone for bone in bones}
    if len(by_name) != len(bones):
        raise MobModelError("every bone has a name of its own")
    cubes: dict[str, list[Box]] = {}
    for name, bone in by_name.items():
        listed = bone.get("cubes", [])
        if not isinstance(listed, list):
            raise MobModelError(f"bone {name}: cubes is a list")
        cubes[name] = [
            _check_cube(cube, f"bone {name}, cube {index}", sheet) for index, cube in enumerate(listed)
        ]
    pivots: dict[str, Triple] = {}
    if slime and len(by_name) < 2:
        raise MobModelError(
            "a slime's pieces, which its animations move, are bones beside its body: there are none"
        )
    wanted = ("body", *(name for name in by_name if name != "body")) if slime else BONES_BY_RIG[rig]
    for name in wanted:
        if name not in by_name:
            raise MobModelError(f"the animations turn the bones {', '.join(wanted)}: {name} is missing")
        parent = by_name[name].get("parent")
        if parent != (None if name == "body" else "body"):
            raise MobModelError(
                "the body has no parent" if name == "body" else f"bone {name} is a child of the body"
            )
        pivots[name] = _triple(by_name[name].get("pivot"), f"bone {name}: pivot")
        if not cubes[name]:
            raise MobModelError(f"bone {name} has no cube")
    middles = {name: _middle(cubes[name]) for name in wanted}
    turned = {name: cubes[name] for name in wanted}
    if slime or rig == QUADRUPED:
        return MobModel(data, sheet, 0, 0, middles, pivots, turned)
    arm_end = min(origin[1] for origin, _ in cubes["left_arm"])
    return MobModel(data, sheet, pivots["left_arm"][1], arm_end, middles, pivots, turned)


def read(paths: RepoPaths, mob: MobDef) -> MobModel:
    """The model of ``mob``, whose YAML has ``model.art``. Raises ``MobModelError`` when it cannot be read or used, or
    when its YAML puts the hands somewhere off the arms."""
    path = model_path(paths, mob.id)
    if not path.is_file():
        raise MobModelError("the file is missing: a mob with model.art has its model there (art/README.md)")
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise MobModelError(f"cannot be read as JSON: {e}") from e
    model = parse(data, mob.archetype == SLIME, mob.model.rig)
    assert mob.model.art is not None
    hands = mob.model.art.hand_height
    if hands is None:
        return model
    if not model.arm_end <= hands < model.shoulder:
        raise MobModelError(
            f"the left arm hangs from {model.shoulder:g} down to {model.arm_end:g} pixels above the feet, so the "
            f"hands cannot be at {hands:g} (model.art.hand_height in content/mobs/)"
        )
    return model


def texture(paths: RepoPaths, name: str, size: tuple[int, int]) -> bytes:
    """The texture ``name`` as the game gets it, re-encoded by our own encoder. Raises ``MobModelError`` when it is
    missing, no PNG we read, not of the model's ``size``, or half-transparent somewhere."""
    path = texture_path(paths, name)
    if not path.is_file():
        raise MobModelError("the file is missing: a mob with model.art has its texture there (art/README.md)")
    return _game_texture(path.read_bytes(), size)


@cache
def _game_texture(data: bytes, size: tuple[int, int]) -> bytes:
    """``texture`` for the file's bytes. Cached: validation and generation both ask for it, and the tests do so for
    the same files hundreds of times (RLM-779)."""
    try:
        width, height, pixels = decode_rgba(data)
    except PngError as e:
        raise MobModelError(f"not a PNG the pipeline reads: {e}") from e
    if (width, height) != size:
        raise MobModelError(f"is {width} x {height}; the model's texture is {size[0]} x {size[1]}")
    if any(pixel[3] not in (0, 255) for pixel in pixels):
        raise MobModelError("it has half-transparent pixels: every pixel is opaque or clear")
    return encode_rgba(width, height, pixels)


def problems(paths: RepoPaths, content: Content) -> list[Problem]:
    """What is wrong between ``content/mobs/`` and ``art/models/entity/``: a model or texture that is missing or that
    the game cannot use, and a file there that no mob with ``model.art`` names."""
    found: list[Problem] = []
    wanted: set[Path] = set()
    for entry in content.mobs:
        mob = entry.model
        if mob.model.art is None:
            continue
        textures = [texture_path(paths, name) for name in mob_textures(mob)]
        wanted |= {model_path(paths, mob.id), *textures}
        try:
            model = read(paths, mob)
        except MobModelError as e:
            found.append(Problem(paths.rel(model_path(paths, mob.id)), "", str(e)))
            continue
        for name, path in zip(mob_textures(mob), textures, strict=True):
            try:
                texture(paths, name, model.texture_size)
            except MobModelError as e:
                found.append(Problem(paths.rel(path), "", str(e)))
    directory = models_dir(paths)
    if directory.is_dir():
        found.extend(
            Problem(
                paths.rel(file),
                "",
                f"no mob with model.art (content/mobs/) has this file: they are <id>{SUFFIX} and <id>.png, or "
                "<id>_<variant>.png for each variant",
            )
            for file in sorted(p for p in directory.rglob("*") if p.is_file())
            if file not in wanted
        )
    return found
