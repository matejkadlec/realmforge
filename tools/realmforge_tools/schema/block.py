"""Blocks: ``content/blocks/<id>.yaml`` (architecture 6.2).

A block with its block item: hardness, blast resistance, the tool that mines it, its sound and map colour, and an
optional crafting recipe. It drops itself when mined with the right tool. Generates its registration, blockstate,
models, loot table, mining tags, lang entry, recipe and (for now) placeholder textures. An ore (``ore``, RLM-896) drops
another item and experience instead, as vanilla's ores do, and may smelt into something. A kind without an item (the realm
portal's portal block) has no block item, no loot table and no recipe. A stone's one entry also makes its whole Bricks
family (``brick_family``, ``schema/brick_family.py``).

Its kind says what it does: a simple full block, one of vanilla's shapes (``SHAPE_KINDS``, RLM-905: a log, a slab,
stairs, a fence, a fence gate; RLM-906, RLM-907: a door, a trapdoor, a button, a pressure plate, a sign, a hanging sign,
a shelf), or a block whose behavior is game code in the feature that owns the kind (architecture
6.2), such as the ground and the plants of Undervault's groves (``vaultgrass``, ``plant``, ``double_plant``, RLM-908) and
their trees' ``leaves`` and ``sapling`` (RLM-909), and the ``pebbles`` on its floor (RLM-900). The generated registration makes a shape from vanilla's own class and asks ``world/BlockKinds`` for the block of
any other kind, which its feature provides; the kind also decides the blockstate and model. A sign's one entry is two
blocks with one item, as vanilla's: the one that stands or hangs and the one on a wall (``WALL_KINDS``).
"""

from __future__ import annotations

from typing import Annotated, Literal, get_args

from pydantic import Field, StringConstraints, model_validator

from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    ResourceId,
    StrictModel,
    UniqueResourceIds,
)
from realmforge_tools.schema.recipe import RecipeDef

# The tool that mines a block at full speed; each is vanilla's block tag minecraft:mineable/<tool>.
Tool = Literal["pickaxe", "axe", "shovel", "hoe"]
# The lowest tool tier that gets the block's drops, beyond any tool of its kind; each is vanilla's block tag
# minecraft:needs_<tier>_tool.
ToolTier = Literal["stone", "iron", "diamond"]
# Vanilla's SoundType constants (net.minecraft.world.level.block.SoundType) a block may sound like.
Sound = Literal[
    "stone",
    "deepslate",
    "tuff",
    "calcite",
    "basalt",
    "dripstone_block",
    "polished_deepslate",
    "glass",
    "wood",
    "shelf",
    "grass",
    "gravel",
]
SOUNDS: tuple[str, ...] = get_args(Sound)
# The sounds of wood, whose blocks play the bass under a note block.
WOOD_SOUNDS = ("wood", "shelf")
# Vanilla's MapColor constants (net.minecraft.world.level.material.MapColor) a block may show on maps.
MapColor = Literal[
    "stone",
    "deepslate",
    "color_gray",
    "color_light_gray",
    "color_black",
    "terracotta_white",
    "terracotta_yellow",
    "sand",
    "none",
    "quartz",
    "dirt",
]
MAP_COLORS: tuple[str, ...] = get_args(MapColor)
# The name of a wood (``set``).
WoodSet = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
# What a block does. simple: a full block and nothing more. dungeon_portal: the dungeon portal (W4d, architecture 15.5),
# a full block that a dungeon key opens, lit while open (blockstate property open). dungeon_exit: the way out of a
# dungeon, a thin plate without collision that the builder puts where players arrive (blockstate without properties).
# boss_altar: the altar of a boss's lair (RLM-741, architecture 15.5), a full block that the builder puts at the lair's
# altar marker; its dungeon's item calls the boss there, once a run (blockstate property lit, false once it has).
# The realm portal (W2b, docs/design/realm-portal.md) has three: gatewright_bricks, the frame's block; gatewright_sealstone, the
# frame's bottom middle, which a signet opens onto a realm (a block entity); both carry the blockstate property
# generated, which a trip sets on the frames it builds, and drop only without it. realm_portal: the portal block that
# fills a lit frame's opening (blockstate property axis), with no item, no loot and no collision.
# Vanilla's shapes (RLM-905), each vanilla's own class: pillar, a full block with a side and two ends that lies along
# the face it is placed on, as a log (blockstate property axis); slab, stairs, fence and fence_gate; a wood's door,
# trapdoor, button and pressure_plate, which a hand opens and an arrow presses (RLM-906); its sign and hanging_sign, each
# with a second block on walls, and its shelf, which are block entities of vanilla's types (RLM-907).
# The ground and the plants of Undervault's groves (RLM-908): vaultgrass, a full block with a top, a side and a bottom
# that spreads to Vaultdirt as grass spreads to dirt, in any light, and that bone meal covers with the realm's own grass;
# plant, a cross without collision that stands only on the block tag realmforge:grove_soil; double_plant, the same two
# blocks tall. Their trees (RLM-909): leaves, which decay away from a log as vanilla's do and drop their sapling; sapling,
# which stands on that tag as well and grows its tree in any light.
# pebbles (RLM-900): one to three small stones, a pixel high, lying on any block with a whole top, without collision; they
# show the texture of their stone (texture_of).
BlockKind = Literal[
    "simple",
    "dungeon_portal",
    "dungeon_exit",
    "boss_altar",
    "gatewright_bricks",
    "gatewright_sealstone",
    "realm_portal",
    "pillar",
    "slab",
    "stairs",
    "fence",
    "fence_gate",
    "door",
    "trapdoor",
    "button",
    "pressure_plate",
    "sign",
    "hanging_sign",
    "shelf",
    "vaultgrass",
    "plant",
    "double_plant",
    "leaves",
    "sapling",
    "pebbles",
]
BLOCK_KINDS: tuple[str, ...] = get_args(BlockKind)
# Kinds that are vanilla's own block classes, which need no code of ours.
SHAPE_KINDS = (
    "pillar",
    "slab",
    "stairs",
    "fence",
    "fence_gate",
    "door",
    "trapdoor",
    "button",
    "pressure_plate",
    "sign",
    "hanging_sign",
    "shelf",
)
# Shapes, and pebbles, without a texture of their own: they show the one of the block they are made of (``texture_of``). The wall is
# only a Bricks family's (``schema/brick_family.py``).
TEXTURE_OF_KINDS = ("slab", "stairs", "wall", "fence", "fence_gate", "button", "pressure_plate", "pebbles")
# Kinds that make a sound or open as their wood does (``set``).
WOOD_SET_KINDS = ("fence_gate", "door", "trapdoor", "button", "pressure_plate", "sign", "hanging_sign")
# Kinds whose own texture is not the one that flies off when they break (``particles_of``), as vanilla's.
PARTICLES_OF_KINDS = ("sign", "hanging_sign", "shelf")
# Kinds whose one entry is a second block too, the one on a wall: what its id has in place of the kind at its end.
WALL_KINDS = {"sign": "wall_sign", "hanging_sign": "wall_hanging_sign"}
# Kinds whose item is a flat icon (``art/textures/item/<id>.png``) instead of the block.
FLAT_ITEM_KINDS = ("door", "sign", "hanging_sign", "pebbles")
# The plants: no collision, broken instantly, and only shears get the plant itself.
PLANT_KINDS = ("plant", "double_plant")
# What grows out of a grove's soil: a cross with a flat item, broken instantly.
GROWTH_KINDS = (*PLANT_KINDS, "sapling")
# Kinds a bare hand breaks at once.
INSTANT_KINDS = (*GROWTH_KINDS, "pebbles")
# The blocks the game code of a vaultgrass block names (``world/grove``), by id, with their kind: the dirt it drops, turns
# into and spreads to, and the two grasses bone meal grows on it.
VAULTGRASS_DIRT = "vaultdirt"
VAULTGRASS_NEEDS: dict[str, BlockKind] = {
    VAULTGRASS_DIRT: "simple",
    "stone_grass": "plant",
    "tall_stone_grass": "double_plant",
}
# Kinds the game uses one block of, so at most one block may have them.
SINGLE_BLOCK_KINDS = (
    "dungeon_exit",
    "boss_altar",
    "gatewright_bricks",
    "gatewright_sealstone",
    "realm_portal",
    "vaultgrass",
)
# The realm portal's kinds: a portal needs all three, so either every one has its block or none does.
REALM_PORTAL_KINDS = ("gatewright_bricks", "gatewright_sealstone", "realm_portal")
# Kinds whose blocks have the blockstate property generated, and drop only without it (realm portal spec, "Building a
# portal": a frame a trip built drops nothing).
GENERATED_FLAG_KINDS = ("gatewright_bricks", "gatewright_sealstone")
# Kinds without a block item: no item, no loot table, no recipe and no creative tab.
ITEMLESS_KINDS = ("realm_portal",)
# The creative tab of the realms' terrain. A simple block in it that a pickaxe mines, but no ore, is a custom stone,
# which says
# whether it has a Bricks family (``brick_family``).
NATURAL_BLOCKS_TAB = "minecraft:natural_blocks"
# The hardness of a block nothing can break, as vanilla's bedrock and portals.
UNBREAKABLE = -1.0
# The most experience points vanilla's DropExperienceBlock takes (its codec: 0 to 10).
MAX_ORE_XP = 10


class OreDef(StrictModel):
    """What makes a block an ore: it drops an item and experience instead of itself, as vanilla's ores do."""

    stone: ResourceId = Field(
        description="The block the ore is set in, ours or vanilla's, e.g. realmforge:vaultstone. Validated as a block."
    )
    drops: ResourceId = Field(
        description="The item it drops when mined without Silk Touch, which gets the block. Validated as an item."
    )
    fortune: bool = Field(
        default=True, description="Whether Fortune multiplies the drop, by vanilla's ore formula."
    )
    xp: list[Annotated[int, Field(ge=0, le=MAX_ORE_XP)]] = Field(
        default=[0, 0],
        min_length=2,
        max_length=2,
        description="The experience points it gives when mined without Silk Touch: [lowest, highest], [0, 0] for none.",
    )
    smelts_to: ResourceId | None = Field(
        default=None,
        description="Optional: the item a furnace and a blast furnace make from the block's item. Needs smelting_xp.",
    )
    smelting_xp: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
        description="The experience points of smelting one: iron 0.7, gold and emerald 1.0. Needs smelts_to.",
    )

    @model_validator(mode="after")
    def _ranges(self) -> OreDef:
        if self.xp[0] > self.xp[1]:
            raise ValueError("xp is [lowest, highest], so the first is not more than the second")
        if (self.smelts_to is None) != (self.smelting_xp is None):
            raise ValueError("smelts_to and smelting_xp come together")
        return self


class LooseDropDef(StrictModel):
    """What a plant drops when it breaks without shears."""

    item: ResourceId = Field(description="The item it drops, e.g. minecraft:stick. Validated as an item.")
    count: list[Annotated[int, Field(ge=0, le=64)]] = Field(
        min_length=2, max_length=2, description="How many: [lowest, highest], e.g. [0, 2]."
    )

    @model_validator(mode="after")
    def _range(self) -> LooseDropDef:
        if self.count[0] > self.count[1] or self.count[1] == 0:
            raise ValueError("count is [lowest, highest], and the highest is at least 1")
        return self


class BlockDef(StrictModel):
    """A block with its block item: it drops itself, as an ore what ``ore`` says, and as a plant or leaves itself
    only for shears."""

    id: ContentId
    name: LocalizedText = Field(description="Display name.")
    kind: BlockKind = Field(
        default="simple",
        description=(
            "What it does: simple (a full block), dungeon_portal (a dungeon key opens it, W4d), dungeon_exit (the "
            "way out the builder puts where players arrive in a dungeon), boss_altar (the altar of a boss's lair, where "
            "the dungeon's item calls the boss), or the realm portal's gatewright_bricks (its frame), gatewright_sealstone (the frame's bottom middle) and realm_portal (the portal block, without an item), "
            "or one of vanilla's shapes: pillar (a log), slab, stairs, fence, fence_gate, door, trapdoor, button, "
            "pressure_plate, sign, hanging_sign (each of the two with its block on walls) and shelf; or a grove's "
            "vaultgrass (its ground), plant (a cross without collision that stands only on realmforge:grove_soil) and "
            "double_plant (the same, two blocks tall), and its trees' leaves and sapling; or pebbles (one to three "
            "small stones on the floor, without collision). One block at most of each "
            "kind but simple, dungeon_portal, the shapes, the plants, leaves, saplings and pebbles."
        ),
    )
    hardness: float = Field(
        ge=UNBREAKABLE,
        le=1000,
        allow_inf_nan=False,
        description="How long the block takes to mine: stone 1.5, deepslate 3, obsidian 50; -1: never, as bedrock.",
    )
    blast_resistance: float = Field(
        default=6.0,
        ge=0,
        le=3_600_000,
        allow_inf_nan=False,
        description="How well the block withstands explosions: stone 6, obsidian 1200.",
    )
    tool: Tool | None = Field(
        default=None,
        description="The tool that mines it at full speed (minecraft:mineable/<tool>); none: by hand.",
    )
    requires_tool: bool = Field(
        default=False,
        description="Drops nothing unless mined with the right tool, as stone needs a pickaxe. Needs a tool.",
    )
    tool_tier: ToolTier | None = Field(
        default=None,
        description="Optional: the lowest tier of that tool that gets the drops (minecraft:needs_<tier>_tool).",
    )
    sound: Sound = Field(default="stone", description="What breaking, placing and walking on it sound like.")
    map_color: MapColor = Field(default="stone", description="Its colour on maps.")
    creative_tabs: UniqueResourceIds = Field(
        default_factory=list,
        description="Creative mode tabs to list the block's item in, e.g. minecraft:natural_blocks. No duplicates.",
    )
    recipe: RecipeDef | None = Field(
        default=None,
        description="Optional: the recipe that makes the block's item: shaped, shapeless or a smithing upgrade.",
    )
    brick_family: bool | None = Field(
        default=None,
        description=(
            "Custom stones only: true makes the stone's whole Bricks family from this one entry, as vanilla's Stone has "
            "it (Bricks, Cracked Bricks, Brick Stairs, Brick Slab, Brick Wall, Chiseled Bricks, Mossy Bricks) with "
            "every recipe and the stonecutter's. A simple block a pickaxe mines in minecraft:natural_blocks must say "
            "true, or false when it has no Bricks. An ore never has one and leaves it out."
        ),
    )
    ore: OreDef | None = Field(
        default=None,
        description=(
            "Ores only: what the block drops instead of itself, its experience and what it smelts into. An ore is a "
            "simple block with tool: pickaxe and requires_tool: true."
        ),
    )
    tags: UniqueResourceIds = Field(
        default_factory=list,
        description=(
            "Block tags it joins beside its mining tags, e.g. minecraft:iron_ores. A minecraft: tag must be one of "
            "vanilla's; others are taken as written. No duplicates."
        ),
    )
    item_tags: UniqueResourceIds = Field(
        default_factory=list,
        description="Item tags its block item joins, checked as tags are. No duplicates.",
    )

    texture_of: ResourceId | None = Field(
        default=None,
        description=(
            "The block of ours whose texture this one shows. A slab, stairs, a fence, a fence_gate, a button and a "
            "pressure_plate need it: the full block they are made of (planks), and so do pebbles: their stone. A pillar may name another pillar, whose side it shows on all six faces "
            "(the block of bark to a log). Other kinds leave it out."
        ),
    )
    strips_to: ResourceId | None = Field(
        default=None,
        description="Pillars only, optional: the pillar of ours an axe turns it into, as vanilla's logs.",
    )
    set: WoodSet | None = Field(
        default=None,
        description=(
            "Needed by a fence_gate, door, trapdoor, button, pressure_plate, sign and hanging_sign, and only there: the "
            "name of its wood, e.g. vaultwood. The blocks of one set share the game's wood type of that name, with the "
            "sounds of vanilla's Overworld wood, and its signs the pictures art/textures/sign/<set>.png, "
            "hanging_sign/<set>.png and hanging_sign_gui/<set>.png."
        ),
    )

    particles_of: ResourceId | None = Field(
        default=None,
        description=(
            "Needed by a sign, a hanging_sign and a shelf, and only there: the block of ours whose texture flies off "
            "when it breaks, as vanilla's: a sign's planks, a hanging sign's and a shelf's stripped log."
        ),
    )

    loose_drop: LooseDropDef | None = Field(
        default=None,
        description=(
            "Plants only, optional: what it drops when it breaks without shears, as vanilla's dead bush drops sticks. "
            "Without it, nothing."
        ),
    )
    short_plant: ResourceId | None = Field(
        default=None,
        description=(
            "Needed by a double_plant, and only there: the plant of ours it is the tall one of. Shears get two of it, as "
            "from vanilla's tall grass."
        ),
    )
    sapling: ResourceId | None = Field(
        default=None,
        description=(
            "Needed by leaves, and only there: the sapling of ours they drop now and then without shears or Silk Touch, "
            "at vanilla's chance."
        ),
    )
    tree: ResourceId | None = Field(
        default=None,
        description=(
            "Needed by a sapling, and only there: the tree it grows, a configured feature of "
            "content/worldgen/configured_feature/, e.g. realmforge:vaulttree."
        ),
    )

    @model_validator(mode="after")
    def _tree(self) -> BlockDef:
        if (self.kind == "leaves") != (self.sapling is not None):
            raise ValueError("leaves, and nothing else, need sapling: what they drop now and then")
        if (self.kind == "sapling") != (self.tree is not None):
            raise ValueError("a sapling, and nothing else, needs tree: the configured feature it grows")
        return self

    @model_validator(mode="after")
    def _plant(self) -> BlockDef:
        if self.kind in INSTANT_KINDS and (
            self.hardness != 0 or self.blast_resistance != 0 or self.tool is not None
        ):
            what = "pebbles break" if self.kind == "pebbles" else f"a {self.kind} breaks"
            raise ValueError(f"{what} instantly: hardness: 0, blast_resistance: 0 and no tool")
        if self.loose_drop is not None and self.kind not in PLANT_KINDS:
            raise ValueError(f"only a {' or a '.join(PLANT_KINDS)} has a loose_drop, not a {self.kind}")
        if (self.kind == "double_plant") != (self.short_plant is not None):
            raise ValueError("a double_plant, and nothing else, needs short_plant: what shears get two of")
        return self

    @model_validator(mode="after")
    def _shape(self) -> BlockDef:
        if self.kind in TEXTURE_OF_KINDS and self.texture_of is None:
            raise ValueError(f"a {self.kind} needs texture_of: the block it is made of")
        if self.texture_of is not None and self.kind not in (*TEXTURE_OF_KINDS, "pillar"):
            raise ValueError(f"a {self.kind} block has a texture of its own, so no texture_of")
        if self.strips_to is not None and self.kind != "pillar":
            raise ValueError(f"only a pillar strips_to another block, not a {self.kind}")
        if self.kind in WOOD_SET_KINDS:
            if self.set is None:
                raise ValueError(f"a {self.kind} needs set: the name of its wood")
            if self.sound != "wood":
                raise ValueError(f"a {self.kind} sounds as its wood does: sound: wood")
        elif self.set is not None:
            raise ValueError(f"a {self.kind} has no set: only a {', '.join(WOOD_SET_KINDS)} has one")
        if self.kind in PARTICLES_OF_KINDS and self.particles_of is None:
            raise ValueError(
                f"a {self.kind} needs particles_of: the block whose texture flies off when it breaks"
            )
        if self.particles_of is not None and self.kind not in PARTICLES_OF_KINDS:
            raise ValueError(f"a {self.kind} breaks into its own texture, so no particles_of")
        if self.kind in WALL_KINDS and not self.id.endswith(f"_{self.kind}"):
            raise ValueError(
                f"a {self.kind}'s id ends with _{self.kind}: its block on walls is <wood>_{WALL_KINDS[self.kind]}"
            )
        return self

    @model_validator(mode="after")
    def _tool(self) -> BlockDef:
        if self.hardness < 0 and self.hardness != UNBREAKABLE:
            raise ValueError("hardness is 0 or more, or -1 for a block nothing breaks")
        if self.hardness == UNBREAKABLE and self.tool is not None:
            raise ValueError("a block nothing breaks needs no tool")
        if self.kind in ITEMLESS_KINDS and (self.creative_tabs or self.recipe is not None):
            raise ValueError(f"a {self.kind} block has no item, so no creative_tabs and no recipe")
        if self.kind in ITEMLESS_KINDS and self.item_tags:
            raise ValueError(f"a {self.kind} block has no item, so no item_tags")
        if self.tool is None and (self.requires_tool or self.tool_tier is not None):
            raise ValueError("requires_tool and tool_tier need a tool")
        if self.tool_tier is not None and not self.requires_tool:
            raise ValueError("a tool_tier only matters when requires_tool is true")
        if self.ore is not None:
            if self.kind != "simple":
                raise ValueError(f"only a simple block is an ore, not a {self.kind}")
            if self.tool != "pickaxe" or not self.requires_tool:
                raise ValueError("an ore needs tool: pickaxe and requires_tool: true")
            if self.brick_family:
                raise ValueError("an ore has no brick_family")
        if self.brick_family and self.kind != "simple":
            raise ValueError(f"only a simple block has a brick_family, not a {self.kind}")
        if self.brick_family is None and self.is_stone:
            raise ValueError(
                "a custom stone (a simple block of minecraft:natural_blocks that a pickaxe mines) needs its Bricks: "
                "brick_family: true makes the whole family, false says that it has none"
            )
        return self

    @property
    def wall_id(self) -> str | None:
        """The id of the block a sign is on a wall, or None for a block that is one block: vaultwood_hanging_sign is
        vaultwood_wall_hanging_sign there, as vanilla's."""
        on_wall = WALL_KINDS.get(self.kind)
        return None if on_wall is None else self.id.removesuffix(self.kind) + on_wall

    @property
    def drops_itself(self) -> bool:
        """Whether the right tool alone gets the block: not from an ore, a vaultgrass block, a plant or
        leaves."""
        return self.ore is None and self.kind not in ("vaultgrass", "leaves", *PLANT_KINDS)

    @property
    def is_stone(self) -> bool:
        """Whether the block is a custom stone: a simple block of the realms' terrain that a pickaxe mines, but no
        ore."""
        return (
            self.kind == "simple"
            and self.ore is None
            and self.tool == "pickaxe"
            and NATURAL_BLOCKS_TAB in self.creative_tabs
        )
