"""The Bricks family of a custom stone (``schema/brick_family.py``, RLM-619), as vanilla has it for Stone: the recipes
of the whole family and its placeholder textures. The models of its stairs, slab and wall are ``block_shapes.py``'s.

Everything follows vanilla 26.1.2's own files for ``stone_bricks``, ``stone_brick_stairs``, ``stone_brick_slab``,
``stone_brick_wall``, ``cracked_``, ``chiseled_`` and ``mossy_stone_bricks``: the same shapes, amounts, recipe names,
smelting time and experience. The stairs, the slab and the wall show the Bricks' texture, so a family has four
textures: the Bricks, cracked, chiseled and mossy.
"""

from __future__ import annotations

import hashlib
from typing import Any

from realmforge_tools.formats.png import Rgba, decode_rgba, encode_rgba
from realmforge_tools.generate.textures import SIZE, placeholder_block_texture
from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.block import BlockDef
from realmforge_tools.schema.brick_family import FamilyBlockDef, FamilyPart, member_id

# Recipes -------------------------------------------------------------------------------------------------------------


def recipes(stone: BlockDef) -> dict[str, dict[str, Any]]:
    """Every recipe of ``stone``'s family by its name, vanilla's name with our ids: the Bricks from the stone; stairs,
    slab, wall and chiseled Bricks from the Bricks, and at the stonecutter from the stone too; cracked Bricks from a
    furnace; mossy Bricks with a vine or a moss block."""
    rock = f"{MOD_ID}:{stone.id}"
    brick_id = member_id(stone.id, "bricks")
    bricks = f"{MOD_ID}:{brick_id}"

    def item(part: FamilyPart) -> str:
        return f"{MOD_ID}:{member_id(stone.id, part)}"

    # The stonecutter's amounts.
    cut: dict[FamilyPart, int] = {"stairs": 1, "slab": 2, "wall": 1, "chiseled": 1}
    mossy = member_id(stone.id, "mossy")
    files = {
        brick_id: _shaped(["##", "##"], rock, bricks, 4),
        f"{brick_id}_from_{stone.id}_stonecutting": _stonecutting(rock, bricks, 1),
        member_id(stone.id, "stairs"): _shaped(["#  ", "## ", "###"], bricks, item("stairs"), 4),
        member_id(stone.id, "slab"): _shaped(["###"], bricks, item("slab"), 6),
        # Vanilla's walls are the recipe book's "misc".
        member_id(stone.id, "wall"): _shaped(["###", "###"], bricks, item("wall"), 6, category="misc"),
        member_id(stone.id, "chiseled"): _shaped(["#", "#"], item("slab"), item("chiseled"), 1),
        member_id(stone.id, "cracked"): {
            "type": "minecraft:smelting",
            "category": "blocks",
            "cookingtime": 200,
            "experience": 0.1,
            "ingredient": bricks,
            "result": {"id": item("cracked")},
        },
    }
    for part, count in cut.items():
        for source in (stone.id, brick_id):
            files[f"{member_id(stone.id, part)}_from_{source}_stonecutting"] = _stonecutting(
                f"{MOD_ID}:{source}", item(part), count
            )
    for moss in ("vine", "moss_block"):
        files[f"{mossy}_from_{moss}"] = {
            "type": "minecraft:crafting_shapeless",
            "category": "building",
            "group": mossy,
            "ingredients": [bricks, f"minecraft:{moss}"],
            "result": {"id": item("mossy")},
        }
    return files


def _result(item: str, count: int) -> dict[str, Any]:
    return {"id": item} if count == 1 else {"count": count, "id": item}


def _shaped(
    pattern: list[str], ingredient: str, result: str, count: int, category: str = "building"
) -> dict[str, Any]:
    return {
        "type": "minecraft:crafting_shaped",
        "category": category,
        "key": {"#": ingredient},
        "pattern": pattern,
        "result": _result(result, count),
    }


def _stonecutting(ingredient: str, result: str, count: int) -> dict[str, Any]:
    return {"type": "minecraft:stonecutting", "ingredient": ingredient, "result": _result(result, count)}


# Placeholder textures ------------------------------------------------------------------------------------------------

_MOSS: Rgba = (86, 108, 52, 255)
# The crack through the cracked Bricks, one pixel per row from the top, and its branch.
_CRACK = (4, 4, 5, 6, 6, 7, 8, 8, 7, 7, 8, 9, 10, 10, 11, 11)
_BRANCH = ((9, 5), (10, 4), (11, 4), (12, 3), (13, 2), (5, 9), (4, 10), (3, 11), (2, 11))


def placeholder(block: FamilyBlockDef) -> bytes:
    """A 16 x 16 tile of a family's cube until its art exists: its stone's placeholder with the joints of two rows of
    bricks, plus a crack, moss, or a frame round a square in place of the bricks (chiseled)."""
    _, _, tile = decode_rgba(placeholder_block_texture(f"{MOD_ID}:{block.stone}"))
    pixels = [_tone(block, tile[y * SIZE + x], x, y) for y in range(SIZE) for x in range(SIZE)]
    return encode_rgba(SIZE, SIZE, pixels)


def _tone(block: FamilyBlockDef, pixel: Rgba, x: int, y: int) -> Rgba:
    if block.part == "chiseled":
        ring = min(x, y, SIZE - 1 - x, SIZE - 1 - y)
        return _scale(pixel, {0: 0.8, 1: 1.2, 3: 0.6, 4: 0.8, 6: 0.65}.get(ring, 1.0))
    if block.part == "mossy" and _mossy(x, y):
        shade = 0.85 + (hashlib.sha256(f"moss/{x}/{y}".encode()).digest()[0] % 5) * 0.08
        return _scale(_MOSS, shade)
    if block.part == "cracked" and (_CRACK[y] == x or (x, y) in _BRANCH):
        return _scale(pixel, 0.45)
    # Two rows of bricks, half a brick apart: a joint under each and one between two bricks, lit on their top edge.
    row, line = divmod(y, SIZE // 2)
    joint = x == (SIZE - 1 if row == 0 else SIZE // 2 - 1)
    if line == SIZE // 2 - 1 or joint:
        return _scale(pixel, 0.62)
    return _scale(pixel, 1.12) if line == 0 else pixel


def _mossy(x: int, y: int) -> bool:
    """Whether moss covers the pixel: patches of 4 x 4 cells with ragged edges."""
    patch = hashlib.sha256(f"moss/patch/{x // 4}/{y // 4}".encode()).digest()[0]
    edge = hashlib.sha256(f"moss/edge/{x}/{y}".encode()).digest()[0]
    return edge < (215 if patch < 100 else 25)


def _scale(pixel: Rgba, factor: float) -> Rgba:
    r, g, b, a = pixel
    return min(round(r * factor), 255), min(round(g * factor), 255), min(round(b * factor), 255), a
