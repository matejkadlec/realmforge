"""The Bricks family of a custom stone (RLM-619): what ``brick_family: true`` in a block's YAML stands for.

One stone's entry makes seven more blocks, as vanilla's Stone has them: ``<stone>_bricks``, ``cracked_<stone>_bricks``,
``<stone>_brick_stairs``, ``<stone>_brick_slab``, ``<stone>_brick_wall``, ``chiseled_<stone>_bricks`` and
``mossy_<stone>_bricks``. They take the stone's hardness, blast resistance, tool, sound and map colour; their models,
recipes and textures are the pipeline's (``generate/brick_family.py``). ``content.load_content`` puts them among the
blocks right after their stone, so everything that reads the blocks (ids, names, loot, tags, the QA expectations) sees
them as any other block.
"""

from __future__ import annotations

from typing import Literal

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.block import BlockDef
from realmforge_tools.schema.common import ContentId, LocalizedText

BUILDING_BLOCKS_TAB = "minecraft:building_blocks"

# What a member of the family is.
FamilyPart = Literal["bricks", "cracked", "stairs", "slab", "wall", "chiseled", "mossy"]
# Each part's id and name, in vanilla's order in the creative tab, after its kind. The bricks come first: the stairs'
# block is made from their block state, so they must be registered before them.
FAMILY: dict[FamilyPart, tuple[str, str, str]] = {
    "bricks": ("simple", "{id}_bricks", "{name} Bricks"),
    "cracked": ("simple", "cracked_{id}_bricks", "Cracked {name} Bricks"),
    "stairs": ("stairs", "{id}_brick_stairs", "{name} Brick Stairs"),
    "slab": ("slab", "{id}_brick_slab", "{name} Brick Slab"),
    "wall": ("wall", "{id}_brick_wall", "{name} Brick Wall"),
    "chiseled": ("simple", "chiseled_{id}_bricks", "Chiseled {name} Bricks"),
    "mossy": ("simple", "mossy_{id}_bricks", "Mossy {name} Bricks"),
}


class FamilyBlockDef(BlockDef):
    """A member of a stone's Bricks family. Never written in YAML: ``members`` makes it from the stone."""

    kind: Literal["simple", "stairs", "slab", "wall"]  # type: ignore[assignment]
    stone: ContentId
    part: FamilyPart


def member_id(stone: str, part: FamilyPart) -> str:
    """The id of ``part`` of the family of the stone ``stone``: vaultstone, slab -> vaultstone_brick_slab."""
    return FAMILY[part][1].format(id=stone)


def members(stone: BlockDef) -> list[FamilyBlockDef]:
    """The seven blocks of ``stone``'s Bricks family, none when it has no family."""
    if not stone.brick_family:
        return []
    return [
        FamilyBlockDef(
            id=member_id(stone.id, part),
            name=LocalizedText(en_us=name.format(name=stone.name.en_us)),
            kind=kind,
            hardness=stone.hardness,
            blast_resistance=stone.blast_resistance,
            tool=stone.tool,
            requires_tool=stone.requires_tool,
            tool_tier=stone.tool_tier,
            sound=stone.sound,
            map_color=stone.map_color,
            creative_tabs=[BUILDING_BLOCKS_TAB],
            texture_of=None if kind == "simple" else f"{MOD_ID}:{member_id(stone.id, 'bricks')}",
            stone=stone.id,
            part=part,
        )
        for part, (kind, _, name) in FAMILY.items()
    ]
