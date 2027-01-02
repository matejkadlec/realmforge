"""The blockstates and block models of vanilla's shapes (``schema/block.py`` ``SHAPE_KINDS``, RLM-905 to RLM-907,
and the wall of a Bricks family, RLM-619), as vanilla 26.1.2 has them for oak and for Stone Bricks: the same parents, states and turns,
with our textures.
"""

from __future__ import annotations

from typing import Any

from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.block import FLAT_ITEM_KINDS, GROWTH_KINDS, WALL_KINDS

# What a pillar's ends add to its id: vanilla's oak_log_top.
PILLAR_TOP = "_top"
# What a door's two halves' textures add to its id: vanilla's oak_door_top.
DOOR_TOP, DOOR_BOTTOM = "_top", "_bottom"
# The shapes whose item shows a model of its own, a piece with its arms, instead of the block's; a trapdoor's item shows
# it closed.
_ITEM_SUFFIX = {
    "wall": "_inventory",
    "fence": "_inventory",
    "button": "_inventory",
    "shelf": "_inventory",
    "trapdoor": "_bottom",
}
# The y rotation of vanilla's stairs model per facing; the model itself climbs towards the east.
_STAIRS_TURN = {"east": 0, "north": 270, "south": 90, "west": 180}
_STAIRS_SHAPES = ("inner_left", "inner_right", "outer_left", "outer_right", "straight")
# The y rotation of a fence's or wall's arm per side; the model's own reaches north.
_SIDE_TURN = {"north": 0, "east": 90, "south": 180, "west": 270}
# The y rotation of vanilla's fence gate model per facing; the model itself faces south.
_GATE_TURN = {"south": 0, "west": 90, "north": 180, "east": 270}
# The y rotation of vanilla's closed door per facing; the model itself faces east.
_DOOR_TURN = {"east": 0, "south": 90, "west": 180, "north": 270}
# The parts of vanilla's shelf: how its front joins its neighbours' while powered.
_SHELF_CHAIN = ("unconnected", "left", "center", "right")


def item_model(block_id: str, kind: str) -> str:
    """The model a block's item shows."""
    if kind in (*FLAT_ITEM_KINDS, *GROWTH_KINDS):
        return f"{MOD_ID}:item/{block_id}"
    return f"{MOD_ID}:block/{block_id}{_ITEM_SUFFIX.get(kind, '')}"


def models(block_id: str, kind: str, texture_of: str | None, particle: str | None = None) -> dict[str, bytes]:
    """The blockstate and block models of a block of a shape, by path under ``assets/realmforge/``. ``texture_of`` is the
    id of the block whose texture it shows, or None when it has its own; ``particle`` the id of the block a sign or shelf
    breaks into. A sign's model is only that particle, since its block entity draws it, and its block on walls is not in
    here (``wall_blockstate``)."""
    model = f"{MOD_ID}:block/{block_id}"
    texture = f"{MOD_ID}:block/{texture_of or block_id}"
    blockstate: dict[str, Any]
    if kind == "pillar":
        # A log's ends have a texture of their own, and lying down it needs the horizontal model; a block of bark is the
        # same on all sides and needs neither.
        lying = model if texture_of else f"{model}_horizontal"
        textures = {"end": texture if texture_of else f"{texture}{PILLAR_TOP}", "side": texture}
        parents = {"": "cube_column"} | ({} if texture_of else {"_horizontal": "cube_column_horizontal"})
        blockstate = {
            "variants": {
                "axis=x": {"model": lying, "x": 90, "y": 90},
                "axis=y": {"model": model},
                "axis=z": {"model": lying, "x": 90},
            }
        }
    elif kind == "wall":
        textures = {"wall": texture}
        parents = {
            "_post": "template_wall_post",
            "_side": "template_wall_side",
            "_side_tall": "template_wall_side_tall",
            "_inventory": "wall_inventory",
        }
        blockstate = {"multipart": _wall_parts(model)}
    elif kind == "fence":
        textures = {"texture": texture}
        parents = {"_post": "fence_post", "_side": "fence_side", "_inventory": "fence_inventory"}
        blockstate = {"multipart": _fence_parts(model)}
    elif kind == "fence_gate":
        textures = {"texture": texture}
        parents = {suffix: f"template_fence_gate{suffix}" for suffix in ("", "_open", "_wall", "_wall_open")}
        blockstate = {"variants": _gate_variants(model)}
    elif kind == "slab":
        textures = {"bottom": texture, "side": texture, "top": texture}
        parents = {"": "slab", "_top": "slab_top"}
        # A double slab is the full block it is made of.
        blockstate = {
            "variants": {
                "type=bottom": {"model": model},
                "type=double": {"model": texture},
                "type=top": {"model": f"{model}_top"},
            }
        }
    elif kind == "stairs":
        textures = {"bottom": texture, "side": texture, "top": texture}
        parents = {"": "stairs", "_inner": "inner_stairs", "_outer": "outer_stairs"}
        blockstate = {"variants": _stairs_variants(model)}
    elif kind == "door":
        textures = {"bottom": f"{texture}{DOOR_BOTTOM}", "top": f"{texture}{DOOR_TOP}"}
        parents = {
            f"_{half}_{hinge}{is_open}": f"door_{half}_{hinge}{is_open}"
            for half in ("bottom", "top")
            for hinge in ("left", "right")
            for is_open in ("", "_open")
        }
        blockstate = {"variants": _door_variants(model)}
    elif kind == "trapdoor":
        textures = {"texture": texture}
        parents = {suffix: f"template_trapdoor{suffix}" for suffix in ("_bottom", "_top", "_open")}
        blockstate = {"variants": _trapdoor_variants(model)}
    elif kind == "button":
        textures = {"texture": texture}
        parents = {suffix: f"button{suffix}" for suffix in ("", "_pressed", "_inventory")}
        blockstate = {"variants": _button_variants(model)}
    elif kind == "pressure_plate":
        textures = {"texture": texture}
        parents = {"": "pressure_plate_up", "_down": "pressure_plate_down"}
        blockstate = {
            "variants": {"powered=false": {"model": model}, "powered=true": {"model": f"{model}_down"}}
        }
    elif kind in WALL_KINDS:
        return {
            f"blockstates/{block_id}.json": wall_blockstate(block_id),
            f"models/block/{block_id}.json": dump_json(
                {"textures": {"particle": f"{MOD_ID}:block/{particle}"}}
            ),
        }
    elif kind == "shelf":
        textures = {"all": texture, "particle": f"{MOD_ID}:block/{particle}"}
        parents = {"": "template_shelf_body"} | {
            f"_{part}": f"template_shelf_{part}" for part in ("unpowered", "inventory", *_SHELF_CHAIN)
        }
        blockstate = {"multipart": _shelf_parts(model)}
    else:
        raise ValueError(f"{kind} is none of vanilla's shapes")
    files = {f"blockstates/{block_id}.json": dump_json(blockstate)}
    for suffix, parent in parents.items():
        files[f"models/block/{block_id}{suffix}.json"] = dump_json(
            {"parent": f"minecraft:block/{parent}", "textures": textures}
        )
    return files


def wall_blockstate(block_id: str) -> bytes:
    """The blockstate of both blocks of the sign ``block_id``: one model in every state."""
    return dump_json({"variants": {"": {"model": f"{MOD_ID}:block/{block_id}"}}})


def _turned(model: str, y: int, x: int = 0) -> dict[str, Any]:
    """A model turned by ``x`` and ``y`` degrees, without the turns that are none."""
    variant: dict[str, Any] = {"model": model}
    if x:
        variant["x"] = x
    if y % 360:
        variant["y"] = y % 360
    return variant


def _door_variants(model: str) -> dict[str, dict[str, Any]]:
    """Vanilla's 32 states of a door: an open one is turned a quarter about its hinge."""
    variants: dict[str, dict[str, Any]] = {}
    for facing, turn in _DOOR_TURN.items():
        for half, part in (("lower", "bottom"), ("upper", "top")):
            for hinge, swing in (("left", 90), ("right", 270)):
                name = f"{model}_{part}_{hinge}"
                state = f"facing={facing},half={half},hinge={hinge}"
                variants[f"{state},open=false"] = _turned(name, turn)
                variants[f"{state},open=true"] = _turned(f"{name}_open", turn + swing)
    return variants


def _trapdoor_variants(model: str) -> dict[str, dict[str, Any]]:
    """Vanilla's 16 states of oak's trapdoor: only an open one is turned."""
    variants: dict[str, dict[str, Any]] = {}
    for facing, turn in _SIDE_TURN.items():
        for half in ("bottom", "top"):
            variants[f"facing={facing},half={half},open=false"] = {"model": f"{model}_{half}"}
            variants[f"facing={facing},half={half},open=true"] = _turned(f"{model}_open", turn)
    return variants


def _button_variants(model: str) -> dict[str, dict[str, Any]]:
    """Vanilla's 24 states of a button: on a floor, a wall or a ceiling."""
    variants: dict[str, dict[str, Any]] = {}
    for face, x, flip in (("floor", 0, 0), ("wall", 90, 0), ("ceiling", 180, 180)):
        for facing, turn in _SIDE_TURN.items():
            for powered, suffix in (("false", ""), ("true", "_pressed")):
                variant = _turned(f"{model}{suffix}", turn + flip, x)
                if face == "wall":
                    variant["uvlock"] = True
                variants[f"face={face},facing={facing},powered={powered}"] = variant
    return variants


def _shelf_parts(model: str) -> list[dict[str, Any]]:
    """Vanilla's shelf: its body, and its front, which joins the powered shelves beside it."""
    parts = [{"apply": _turned(model, turn), "when": {"facing": side}} for side, turn in _SIDE_TURN.items()]
    fronts: list[tuple[str, dict[str, str]]] = [("unpowered", {"powered": "false"})]
    fronts += [(part, {"powered": "true", "side_chain": part}) for part in _SHELF_CHAIN]
    for part, state in fronts:
        for side, turn in _SIDE_TURN.items():
            when = [{name: value} for name, value in ({"facing": side} | state).items()]
            parts.append({"apply": _turned(f"{model}_{part}", turn), "when": {"AND": when}})
    return parts


def _stairs_variants(model: str) -> dict[str, dict[str, Any]]:
    """Vanilla's 40 states of stairs: turned by their facing, upside down for the top half, a corner's left side a
    quarter turn from its right side."""
    variants: dict[str, dict[str, Any]] = {}
    for facing, turn in _STAIRS_TURN.items():
        for half in ("bottom", "top"):
            for shape in _STAIRS_SHAPES:
                y = turn
                if half == "bottom" and shape.endswith("left"):
                    y -= 90
                if half == "top" and shape.endswith("right"):
                    y += 90
                y %= 360
                suffix = "" if shape == "straight" else f"_{shape.split('_')[0]}"
                variant: dict[str, Any] = {"model": f"{model}{suffix}"}
                if half == "top":
                    variant["x"] = 180
                if y:
                    variant["y"] = y
                if len(variant) > 1:
                    variant["uvlock"] = True
                variants[f"facing={facing},half={half},shape={shape}"] = variant
    return variants


def _wall_parts(model: str) -> list[dict[str, Any]]:
    """Vanilla's wall: a post, and a low or tall side towards each neighbour."""
    parts: list[dict[str, Any]] = [{"apply": {"model": f"{model}_post"}, "when": {"up": "true"}}]
    for height, suffix in (("low", "_side"), ("tall", "_side_tall")):
        for side, turn in _SIDE_TURN.items():
            apply: dict[str, Any] = {"model": f"{model}{suffix}", "uvlock": True}
            if turn:
                apply["y"] = turn
            parts.append({"apply": apply, "when": {side: height}})
    return parts


def _fence_parts(model: str) -> list[dict[str, Any]]:
    """Vanilla's fence: a post, and an arm towards each neighbour it joins."""
    parts: list[dict[str, Any]] = [{"apply": {"model": f"{model}_post"}}]
    for side, turn in _SIDE_TURN.items():
        apply: dict[str, Any] = {"model": f"{model}_side", "uvlock": True}
        if turn:
            apply["y"] = turn
        parts.append({"apply": apply, "when": {side: "true"}})
    return parts


def _gate_variants(model: str) -> dict[str, dict[str, Any]]:
    """Vanilla's 16 states of a fence gate: turned by its facing, lower between two walls, open or closed."""
    variants: dict[str, dict[str, Any]] = {}
    for facing, turn in _GATE_TURN.items():
        for in_wall in (False, True):
            for is_open in (False, True):
                suffix = ("_wall" if in_wall else "") + ("_open" if is_open else "")
                variant: dict[str, Any] = {"model": f"{model}{suffix}", "uvlock": True}
                if turn:
                    variant["y"] = turn
                state = f"facing={facing},in_wall={str(in_wall).lower()},open={str(is_open).lower()}"
                variants[state] = variant
    return variants
