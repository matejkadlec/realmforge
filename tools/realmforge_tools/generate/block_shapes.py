"""The blockstates and block models of vanilla's shapes (``schema/block.py`` ``SHAPE_KINDS``, RLM-905, and the wall of a
Bricks family, RLM-619), as vanilla 26.1.2 has them for oak and for Stone Bricks: the same parents, states and turns,
with our textures.
"""

from __future__ import annotations

from typing import Any

from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.project import MOD_ID

# What a pillar's ends add to its id: vanilla's oak_log_top.
PILLAR_TOP = "_top"
# The shapes whose item shows a model of its own, a piece with its arms, instead of the block's.
_INVENTORY_KINDS = ("wall", "fence")
# The y rotation of vanilla's stairs model per facing; the model itself climbs towards the east.
_STAIRS_TURN = {"east": 0, "north": 270, "south": 90, "west": 180}
_STAIRS_SHAPES = ("inner_left", "inner_right", "outer_left", "outer_right", "straight")
# The y rotation of a fence's or wall's arm per side; the model's own reaches north.
_SIDE_TURN = {"north": 0, "east": 90, "south": 180, "west": 270}
# The y rotation of vanilla's fence gate model per facing; the model itself faces south.
_GATE_TURN = {"south": 0, "west": 90, "north": 180, "east": 270}


def item_model(block_id: str, kind: str) -> str:
    """The model a block's item shows."""
    return f"{MOD_ID}:block/{block_id}" + ("_inventory" if kind in _INVENTORY_KINDS else "")


def models(block_id: str, kind: str, texture_of: str | None) -> dict[str, bytes]:
    """The blockstate and block models of a block of a shape, by path under ``assets/realmforge/``. ``texture_of`` is the
    id of the block whose texture it shows; only a pillar may have none, and then shows its own two."""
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
    else:
        raise ValueError(f"{kind} is none of vanilla's shapes")
    files = {f"blockstates/{block_id}.json": dump_json(blockstate)}
    for suffix, parent in parents.items():
        files[f"models/block/{block_id}{suffix}.json"] = dump_json(
            {"parent": f"minecraft:block/{parent}", "textures": textures}
        )
    return files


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
