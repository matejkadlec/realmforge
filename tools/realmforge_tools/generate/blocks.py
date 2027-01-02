"""Blocks: Java registrations (the block and its block item), blockstates, block and item models, textures, loot tables
(the block drops itself, an ore its item), the vanilla mining tags and the block's own tags, and the QA mod's
expectations (architecture 6.2). A block's kind decides its Java class, its blockstate and its models, and whether it has
an item and a loot table. Logs, slabs, stairs, fences, fence gates, a wood's doors, buttons, signs and shelves and a
Bricks family's walls are vanilla's own classes, models and tags (``block_shapes.py``); any other kind than simple comes
from ``world/BlockKinds``, which the feature owning the kind fills. What an axe makes of a log is a NeoForge data map, and
the wood types of the kinds with a ``set`` are ``GeneratedWoodTypes``. A sign's entry registers its block on walls too (``BlockDef.wall_id``), and
signs and shelves join vanilla's block entity types.

A block's texture is its tile from the approved art (``art/textures/block/<id>.png``, ``art/approved.py``) where its
kind takes one, a placeholder until then. The realm portal's are made here: the frame's looks from the bricks' tile
(``portal_frame.py``) and the portal block's animations (``portal_textures.py``)."""

from __future__ import annotations

from pathlib import Path

from realmforge_tools.art import approved
from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate import block_shapes, brick_family, pebbles, portal_frame, portal_textures
from realmforge_tools.generate.datapack import data_dir
from realmforge_tools.generate.javagen import constant_name, header, java_file_path, string_literal
from realmforge_tools.generate.textures import (
    placeholder_block_texture,
    placeholder_leaves_texture,
    placeholder_plant_texture,
    placeholder_texture,
)
from realmforge_tools.project import JAVA_PACKAGE, MOD_ID, QA_JAVA_PACKAGE, RepoPaths
from realmforge_tools.schema.block import (
    FLAT_ITEM_KINDS,
    GENERATED_FLAG_KINDS,
    GROWTH_KINDS,
    ITEMLESS_KINDS,
    PLANT_KINDS,
    VAULTGRASS_DIRT,
    WALL_KINDS,
    WOOD_SOUNDS,
    BlockDef,
    OreDef,
)
from realmforge_tools.schema.brick_family import FamilyBlockDef
from realmforge_tools.schema.realm import FRAME_LOOKS, PORTAL_ANIMATIONS

# The blockstate property of GENERATED_FLAG_KINDS: true on the blocks of a frame a trip built.
GENERATED = "generated"
# The blockstate property of the realm portal frame's blocks: the look they show (schema/realm.py FRAME_LOOKS).
LOOK = "look"
# The blockstate property of the realm portal's portal block: its animated texture (PORTAL_ANIMATIONS).
ANIMATION = "animation"
# Kinds of full cubes with two looks: the variant that shows the block's own model, the other one, and what its model and
# texture add to the block's id.
TWO_LOOK_KINDS = {
    "dungeon_portal": ("open=false", "open=true", "_open"),
    "boss_altar": ("lit=true", "lit=false", "_dark"),
}
BRICKS_KIND = "gatewright_bricks"
SEALSTONE_KIND = "gatewright_sealstone"

GENERATED_PACKAGE = f"{JAVA_PACKAGE}.generated"
QA_GENERATED_PACKAGE = f"{QA_JAVA_PACKAGE}.generated"
SOURCES = "content/blocks/"

# Vanilla's block classes of the shapes (``schema/block.py`` SHAPE_KINDS, and a Bricks family's wall), and vanilla's
# block and item tag of each that has one: a wall, a fence and a gate connect only to blocks of the tags.
SHAPE_CLASSES = {
    "button": "ButtonBlock",
    "door": "DoorBlock",
    "fence": "FenceBlock",
    "fence_gate": "FenceGateBlock",
    "hanging_sign": "CeilingHangingSignBlock",
    "pillar": "RotatedPillarBlock",
    "pressure_plate": "PressurePlateBlock",
    "shelf": "ShelfBlock",
    "sign": "StandingSignBlock",
    "slab": "SlabBlock",
    "stairs": "StairBlock",
    "trapdoor": "TrapDoorBlock",
    "wall": "WallBlock",
}
# A sign's block on walls.
WALL_CLASSES = {"sign": "WallSignBlock", "hanging_sign": "WallHangingSignBlock"}
SHAPE_TAGS = {
    "button": "minecraft:wooden_buttons",
    "door": "minecraft:wooden_doors",
    "fence": "minecraft:fences",
    "fence_gate": "minecraft:fence_gates",
    "hanging_sign": "minecraft:ceiling_hanging_signs",
    "pressure_plate": "minecraft:wooden_pressure_plates",
    "shelf": "minecraft:wooden_shelves",
    "sign": "minecraft:standing_signs",
    "slab": "minecraft:slabs",
    "stairs": "minecraft:stairs",
    "trapdoor": "minecraft:wooden_trapdoors",
    "wall": "minecraft:walls",
}
# The item tag of the shapes whose item is in another one than the block.
SHAPE_ITEM_TAGS = {"hanging_sign": "minecraft:hanging_signs", "sign": "minecraft:signs"}
WALL_TAGS = {"hanging_sign": "minecraft:wall_hanging_signs", "sign": "minecraft:wall_signs"}
# The shapes vanilla calls solid whatever their form, for fluids and pathfinding.
SOLID_SHAPES = ("fence", "fence_gate", "hanging_sign", "pressure_plate", "sign", "wall")
# What else vanilla says of its wooden blocks of a kind (``Blocks``, oak's).
SHAPE_PROPERTIES = {
    "button": ("noCollision()", "pushReaction(PushReaction.DESTROY)"),
    "door": ("noOcclusion()", "pushReaction(PushReaction.DESTROY)"),
    "hanging_sign": ("noCollision()",),
    "pressure_plate": ("noCollision()", "pushReaction(PushReaction.DESTROY)"),
    "sign": ("noCollision()",),
    "trapdoor": ("noOcclusion()", "isValidSpawn(Blocks::never)"),
}
# Shapes without the bass of their wood under a note block, as vanilla's.
SILENT_SHAPES = ("button",)
# How long vanilla's wooden buttons stay pressed, in ticks.
BUTTON_TICKS = 30
# The block items of the kinds that need more than a plain one: how Java makes it from ``{block}``, the sign's block on
# walls ``{wall}`` and ``properties``, and what it adds to the properties.
SHAPE_ITEMS = {
    "double_plant": ("DoubleHighBlockItem({block}.get(), properties)", ""),
    "door": ("DoubleHighBlockItem({block}.get(), properties)", ""),
    "hanging_sign": ("HangingSignItem({block}.get(), {wall}.get(), properties)", ".stacksTo(16)"),
    "shelf": (
        "BlockItem({block}.get(), properties)",
        ".component(DataComponents.CONTAINER, ItemContainerContents.EMPTY)",
    ),
    "sign": ("SignItem({block}.get(), {wall}.get(), properties)", ".stacksTo(16)"),
}
# Vanilla's block entity type of each shape that has a block entity.
BLOCK_ENTITY_TYPES = {"hanging_sign": "HANGING_SIGN", "shelf": "SHELF", "sign": "SIGN"}


# The loot conditions of shears and of a tool with Silk Touch, as vanilla writes them.
_SHEARS: dict[str, object] = {
    "condition": "minecraft:match_tool",
    "predicate": {"items": "minecraft:shears"},
}
_SILK_TOUCH: dict[str, object] = {
    "condition": "minecraft:match_tool",
    "predicate": {
        "predicates": {
            "minecraft:enchantments": [{"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}]
        }
    },
}

# Vanilla's chances of its leaves by level of Fortune, from none on (``oak_leaves.json``): a sapling, and 1 to 2 sticks.
SAPLING_CHANCES = (0.05, 0.0625, 0.083333336, 0.1)
STICK_CHANCES = (0.02, 0.022222223, 0.025, 0.033333335, 0.1)


def translation_key(block_id: str) -> str:
    """A block's name; its block item uses the same key (``Item.Properties#useBlockDescriptionPrefix``)."""
    return f"block.{MOD_ID}.{block_id}"


def loot_table(block: BlockDef) -> str:
    """The loot table a block drops: vanilla's default, ``<namespace>:blocks/<path>``; none for a block without an
    item."""
    return "" if block.kind in ITEMLESS_KINDS else f"{MOD_ID}:blocks/{block.id}"


def mining_tags(block: BlockDef) -> list[str]:
    """The vanilla block tags that say which tool mines the block and which tier it needs."""
    tags = []
    if block.tool is not None:
        tags.append(f"minecraft:mineable/{block.tool}")
    if block.tool_tier is not None:
        tags.append(f"minecraft:needs_{block.tool_tier}_tool")
    return tags


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    files: dict[Path, bytes] = {}
    java_root = paths.mod_generated / "java"
    files[java_file_path(java_root, GENERATED_PACKAGE, "GeneratedBlocks")] = _registrations(content)

    assets = paths.mod_generated / "resources" / "assets" / MOD_ID
    tags: dict[str, set[str]] = {}
    item_tags: dict[str, set[str]] = {}
    # The frame's bricks, whose textures the sealstone's sides show too (validation: one block of each kind).
    bricks = next((entry.model.id for entry in content.blocks if entry.model.kind == BRICKS_KIND), None)
    sealstone = next((entry.model.id for entry in content.blocks if entry.model.kind == SEALSTONE_KIND), None)
    if bricks is not None:
        for name, data in portal_frame.textures(paths, bricks, sealstone).items():
            files[assets / "textures" / "block" / f"{name}.png"] = data
    for entry in content.blocks:
        block_id = entry.model.id
        for path, data in _models(entry.model, paths, bricks).items():
            files[assets / path] = data
        for tag in [*mining_tags(entry.model), *entry.model.tags]:
            tags.setdefault(tag, set()).add(f"{MOD_ID}:{block_id}")
        for tag in entry.model.item_tags:
            item_tags.setdefault(tag, set()).add(f"{MOD_ID}:{block_id}")
        if entry.model.kind in ITEMLESS_KINDS:
            continue
        files[assets / "items" / f"{block_id}.json"] = dump_json(
            {
                "model": {
                    "type": "minecraft:model",
                    "model": block_shapes.item_model(block_id, entry.model.kind),
                }
            }
        )
        files[data_dir(paths) / "loot_table" / "blocks" / f"{block_id}.json"] = dump_json(_loot(entry.model))
        if entry.model.kind in SHAPE_TAGS:
            tag = SHAPE_TAGS[entry.model.kind]
            tags.setdefault(tag, set()).add(f"{MOD_ID}:{block_id}")
            item_tag = SHAPE_ITEM_TAGS.get(entry.model.kind, tag)
            item_tags.setdefault(item_tag, set()).add(f"{MOD_ID}:{block_id}")
        if entry.model.wall_id is not None:
            for tag in [*mining_tags(entry.model), WALL_TAGS[entry.model.kind]]:
                tags.setdefault(tag, set()).add(f"{MOD_ID}:{entry.model.wall_id}")
        if entry.model.kind in FLAT_ITEM_KINDS:
            files[assets / "models" / "item" / f"{block_id}.json"] = dump_json(
                {
                    "parent": "minecraft:item/generated",
                    "textures": {"layer0": block_shapes.item_model(block_id, entry.model.kind)},
                }
            )
            files[assets / "textures" / "item" / f"{block_id}.png"] = approved.placeholder_or_approved(
                paths, approved.ITEM, block_id, placeholder_texture(f"{MOD_ID}:{block_id}")
            )
        if entry.model.kind in GROWTH_KINDS:
            # As vanilla's plants: the flat texture of the block, of a tall one its top.
            texture = f"{MOD_ID}:block/{block_id}{'_top' if entry.model.kind == 'double_plant' else ''}"
            files[assets / "models" / "item" / f"{block_id}.json"] = dump_json(
                {"parent": "minecraft:item/generated", "textures": {"layer0": texture}}
            )
        for kind, picture in approved.SIGN_PICTURES.items():
            if entry.model.kind == picture.block_kind and entry.model.set is not None:
                name = entry.model.set
                files[assets / "textures" / picture.folder / f"{name}.png"] = (
                    approved.placeholder_or_approved(
                        paths,
                        kind,
                        name,
                        placeholder_block_texture(f"{MOD_ID}:{kind}/{name}", picture.width, picture.height),
                    )
                )
    data = paths.mod_generated / "resources" / "data"
    strippables = {
        f"{MOD_ID}:{entry.model.id}": {"stripped_block": entry.model.strips_to}
        for entry in content.blocks
        if entry.model.strips_to is not None
    }
    if strippables:
        # Added to NeoForge's own values, which are vanilla's logs.
        files[data / "neoforge" / "data_maps" / "block" / "strippables.json"] = dump_json(
            {"values": strippables}
        )
    wood_sets = sorted({entry.model.set for entry in content.blocks if entry.model.set is not None})
    if wood_sets:
        files[java_file_path(java_root, GENERATED_PACKAGE, "GeneratedWoodTypes")] = _wood_types(wood_sets)
    for registry, members in (("block", tags), ("item", item_tags)):
        for tag, ids in sorted(members.items()):
            namespace, path = tag.split(":", 1)
            files[data / namespace / "tags" / registry / f"{path}.json"] = dump_json({"values": sorted(ids)})

    qa_java = paths.qa_generated / "java"
    files[java_file_path(qa_java, QA_GENERATED_PACKAGE, "GeneratedBlockExpectations")] = _expectations(
        content
    )
    return files


def _models(block: BlockDef, paths: RepoPaths, bricks: str | None) -> dict[str, bytes]:
    """The blockstate, block models and textures of a block, by path under ``assets/realmforge/``.

    - simple: one full cube, with the block's approved tile or a placeholder.
    - dungeon_portal: a full cube that looks different while open (``open=true``: the model and texture
      ``<id>_open``).
    - dungeon_exit: a plate one pixel high, vanilla's carpet shape.
    - boss_altar: a full cube that goes dark once it has called its boss (``lit=false``: the model and texture
      ``<id>_dark``).
    - gatewright_bricks: one full cube per look (``look=<look>``: the model and texture ``<id>`` for the first look,
      ``<id>_<look>`` for the others), whether ``generated`` or not. Its textures are the frame's
      (``portal_frame.textures``, written once for both frame kinds).
    - gatewright_sealstone: per look a cube with the look's bricks (``bricks``, the frame's bricks block) on its
      sides and bottom and the socket on its top (``<id>_top``, ``<id>_top_<look>``).
    - realm_portal: a pane four pixels thick across the opening, along either axis and per animation
      (``animation=<animation>,axis=x``: the model ``<texture>_ns``, ``axis=z``: ``<texture>_ew``, as vanilla's nether
      portal), tinted on the client (tint index 0) with the colour of the realm it opens onto, from a greyscale,
      see-through animated texture (``portal_textures``: the frames under each other and a ``.png.mcmeta``).
    - pillar: vanilla's log, with its side ``<id>`` and its ends ``<id>_top``, or with ``texture_of`` that block's side
      on every face.
    - slab, stairs, fence, fence_gate, button, pressure_plate, wall: vanilla's shapes with the texture of the block they
      are made of (``block_shapes.models``).
    - door, trapdoor, shelf: vanilla's shapes with textures of their own (``approved.BLOCK_TEXTURES``).
    - sign, hanging_sign: nothing but the particles of ``particles_of``, for both of its blocks; the block entity draws
      the sign from the pictures of its wood (``approved.SIGN_PICTURES``).
    - vaultgrass: a full cube with a top, a side and a bottom (``<id>_top``, ``<id>_side``, ``<id>_bottom``).
    - plant: vanilla's cross, whose texture has transparent pixels; double_plant: one for each half
      (``half=lower``: ``<id>_bottom``, ``half=upper``: ``<id>_top``).
    - pebbles: six models of one to three small stones with the texture of ``texture_of``, each in four turns, which the
      game picks from by position (``pebbles.models``).
    - sapling: a cross as a plant's; leaves: vanilla's leaves with one texture, which may have holes, on every side, and no
      tint.
    """
    block_id = block.id
    model = f"{MOD_ID}:block/{block_id}"
    files: dict[str, bytes] = {}
    if block.kind in SHAPE_CLASSES:
        files = block_shapes.models(block_id, block.kind, _made_of(block), _path(block.particles_of))
        if block.wall_id is not None:
            files[f"blockstates/{block.wall_id}.json"] = block_shapes.wall_blockstate(block_id)
        for name, tile in approved.block_textures(block).items():
            files[f"textures/block/{name}.png"] = approved.placeholder_or_approved(
                paths,
                approved.BLOCK,
                name,
                placeholder_block_texture(f"{MOD_ID}:{name}", tile.size, tile.size),
            )
        return files
    if block.kind == "realm_portal":
        variants: dict[str, dict[str, str]] = {}
        for animation in PORTAL_ANIMATIONS:
            name = portal_textures.texture_name(block_id, animation)
            texture = f"{MOD_ID}:block/{name}"
            for axis, suffix in (("x", "ns"), ("z", "ew")):
                variants[f"{ANIMATION}={animation},axis={axis}"] = {"model": f"{texture}_{suffix}"}
                files[f"models/block/{name}_{suffix}.json"] = dump_json(
                    {"textures": {"particle": texture, "portal": texture}, "elements": [_portal_pane(axis)]}
                )
            files[f"textures/block/{name}.png"] = portal_textures.strip(animation)
            files[f"textures/block/{name}.png.mcmeta"] = portal_textures.mcmeta(animation)
        files[f"blockstates/{block_id}.json"] = dump_json({"variants": variants})
        return files
    if block.kind in GENERATED_FLAG_KINDS:
        variants = {}
        for look in FRAME_LOOKS:
            name = portal_frame.texture_name(block_id, look)
            variants[f"{LOOK}={look}"] = {"model": f"{MOD_ID}:block/{name}"}
            if block.kind == SEALSTONE_KIND and bricks is not None:
                side = f"{MOD_ID}:block/{portal_frame.texture_name(bricks, look)}"
                top = f"{MOD_ID}:block/{portal_frame.top_name(block_id, look)}"
                textures = {"top": top, "side": side, "bottom": side}
                files[f"models/block/{name}.json"] = dump_json(
                    {"parent": "minecraft:block/cube_bottom_top", "textures": textures}
                )
            else:
                files[f"models/block/{name}.json"] = dump_json(
                    {"parent": "minecraft:block/cube_all", "textures": {"all": f"{MOD_ID}:block/{name}"}}
                )
        files[f"blockstates/{block_id}.json"] = dump_json({"variants": variants})
        return files
    if block.kind in TWO_LOOK_KINDS:
        default, other, suffix = TWO_LOOK_KINDS[block.kind]
        variants = {default: {"model": model}, other: {"model": f"{model}{suffix}"}}
        files[f"blockstates/{block_id}.json"] = dump_json({"variants": variants})
        for name in (block_id, f"{block_id}{suffix}"):
            texture = f"{MOD_ID}:block/{name}"
            files[f"models/block/{name}.json"] = dump_json(
                {"parent": "minecraft:block/cube_all", "textures": {"all": texture}}
            )
            files[f"textures/block/{name}.png"] = placeholder_block_texture(f"{MOD_ID}:{name}")
        return files
    if block.kind == "pebbles":
        return pebbles.models(block_id, _made_of(block) or "")
    if block.kind in ("vaultgrass", "leaves", *GROWTH_KINDS):
        return _grove_models(block, paths)
    files[f"blockstates/{block_id}.json"] = dump_json({"variants": {"": {"model": model}}})
    if block.kind == "dungeon_exit":
        files[f"models/block/{block_id}.json"] = dump_json(
            {"parent": "minecraft:block/carpet", "textures": {"wool": model}}
        )
    else:
        files[f"models/block/{block_id}.json"] = dump_json(
            {"parent": "minecraft:block/cube_all", "textures": {"all": model}}
        )
    placeholder = (
        brick_family.placeholder(block)
        if isinstance(block, FamilyBlockDef)
        else placeholder_block_texture(f"{MOD_ID}:{block_id}")
    )
    files[f"textures/block/{block_id}.png"] = (
        approved.placeholder_or_approved(paths, approved.BLOCK, block_id, placeholder)
        if block.kind in approved.BLOCK_TEXTURES
        else placeholder
    )
    return files


def _grove_models(block: BlockDef, paths: RepoPaths) -> dict[str, bytes]:
    """The blockstate, models and textures of a grove's ground, plant or tree (``_models``)."""
    model = f"{MOD_ID}:block/{block.id}"
    files: dict[str, bytes] = {}
    variants = {"": {"model": model}}
    if block.kind == "vaultgrass":
        files[f"models/block/{block.id}.json"] = dump_json(
            {
                "parent": "minecraft:block/cube_bottom_top",
                "textures": {side: f"{model}_{side}" for side in ("top", "side", "bottom")},
            }
        )
    elif block.kind == "leaves":
        files[f"models/block/{block.id}.json"] = dump_json(
            {"parent": "minecraft:block/leaves", "textures": {"all": model}}
        )
    else:
        halves = {"half=lower": "_bottom", "half=upper": "_top"}
        if block.kind == "double_plant":
            variants = {state: {"model": f"{model}{suffix}"} for state, suffix in halves.items()}
        for suffix in halves.values() if block.kind == "double_plant" else ("",):
            files[f"models/block/{block.id}{suffix}.json"] = dump_json(
                {"parent": "minecraft:block/cross", "textures": {"cross": f"{model}{suffix}"}}
            )
    files[f"blockstates/{block.id}.json"] = dump_json({"variants": variants})
    for name, tile in approved.block_textures(block).items():
        if block.kind in GROWTH_KINDS:
            placeholder = placeholder_plant_texture(f"{MOD_ID}:{block.id}", tile.suffix.removeprefix("_"))
        elif block.kind == "leaves":
            placeholder = placeholder_leaves_texture(f"{MOD_ID}:{name}")
        else:
            placeholder = placeholder_block_texture(f"{MOD_ID}:{name}")
        files[f"textures/block/{name}.png"] = approved.placeholder_or_approved(
            paths, approved.BLOCK, name, placeholder
        )
    return files


def _made_of(block: BlockDef) -> str | None:
    """The id of the block whose texture a shape shows (``texture_of``), or None when it has its own."""
    return _path(block.texture_of)


def _path(id_: str | None) -> str | None:
    """The id of a block of ours without its namespace."""
    return None if id_ is None else id_.removeprefix(f"{MOD_ID}:")


def _portal_pane(axis: str) -> dict[str, object]:
    """The portal block's pane: across the block along ``axis``, its two wide faces tinted (tint index 0)."""
    face = {"uv": [0, 0, 16, 16], "texture": "#portal", "tintindex": 0}
    if axis == "x":
        return {"from": [0, 0, 6], "to": [16, 16, 10], "faces": {"north": face, "south": face}}
    return {"from": [6, 0, 0], "to": [10, 16, 16], "faces": {"east": face, "west": face}}


def _loot(block: BlockDef) -> dict[str, object]:
    """One copy of the block, unless an explosion destroyed it, as vanilla's own simple blocks drop; a block with the
    ``generated`` flag only when the flag is false, so a frame a trip built drops nothing. A double slab drops two, each
    on its own chance in an explosion, as vanilla's. A door drops one, from its lower half. An ore drops its item (``_ore_loot``),
    a grove's ground its dirt (``_vaultgrass_loot``), a plant itself only for shears (``_plant_loot``), and leaves now and then
    their sapling (``_leaves_loot``)."""
    if block.ore is not None:
        return _ore_loot(block, block.ore)
    if block.kind == "slab":
        return _slab_loot(block)
    if block.kind == "vaultgrass":
        return _vaultgrass_loot(block)
    if block.kind in PLANT_KINDS:
        return _plant_loot(block)
    if block.kind == "leaves":
        return _leaves_loot(block)
    conditions: list[dict[str, object]] = [{"condition": "minecraft:survives_explosion"}]
    if block.kind in GENERATED_FLAG_KINDS:
        conditions.append(
            {
                "block": f"{MOD_ID}:{block.id}",
                "condition": "minecraft:block_state_property",
                "properties": {GENERATED: "false"},
            }
        )
    drop: dict[str, object] = {"type": "minecraft:item", "name": f"{MOD_ID}:{block.id}"}
    if block.kind == "door":
        drop["conditions"] = [
            {
                "block": f"{MOD_ID}:{block.id}",
                "condition": "minecraft:block_state_property",
                "properties": {"half": "lower"},
            }
        ]
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "bonus_rolls": 0.0,
                "conditions": conditions,
                "entries": [drop],
                "rolls": 1.0,
            }
        ],
        "random_sequence": loot_table(block),
    }


def _ore_loot(block: BlockDef, ore: OreDef) -> dict[str, object]:
    """Vanilla's loot table of an ore (``iron_ore.json``): the block itself with Silk Touch, otherwise its item, more of
    it with Fortune, each on its own chance in an explosion."""
    functions: list[dict[str, object]] = []
    if ore.fortune:
        functions.append(
            {
                "enchantment": "minecraft:fortune",
                "formula": "minecraft:ore_drops",
                "function": "minecraft:apply_bonus",
            }
        )
    functions.append({"function": "minecraft:explosion_decay"})
    children = [
        {"type": "minecraft:item", "conditions": [_SILK_TOUCH], "name": f"{MOD_ID}:{block.id}"},
        {"type": "minecraft:item", "functions": functions, "name": ore.drops},
    ]
    return _table(block, [_first_of(children)])


def _first_of(
    children: list[dict[str, object]], conditions: list[dict[str, object]] | None = None
) -> dict[str, object]:
    """A loot pool that drops the first of ``children`` whose conditions hold."""
    pool: dict[str, object] = {
        "bonus_rolls": 0.0,
        "entries": [{"type": "minecraft:alternatives", "children": children}],
        "rolls": 1.0,
    }
    return pool if conditions is None else {**pool, "conditions": conditions}


def _table(block: BlockDef, pools: list[dict[str, object]]) -> dict[str, object]:
    return {"type": "minecraft:block", "pools": pools, "random_sequence": loot_table(block)}


def _vaultgrass_loot(block: BlockDef) -> dict[str, object]:
    """Vanilla's loot table of its grass block (``grass_block.json``): the block with Silk Touch, otherwise its dirt."""
    return _table(
        block,
        [
            _first_of(
                [
                    {
                        "type": "minecraft:item",
                        "conditions": [_SILK_TOUCH],
                        "name": f"{MOD_ID}:{block.id}",
                    },
                    {
                        "type": "minecraft:item",
                        "conditions": [{"condition": "minecraft:survives_explosion"}],
                        "name": f"{MOD_ID}:{VAULTGRASS_DIRT}",
                    },
                ]
            )
        ],
    )


def _plant_loot(block: BlockDef) -> dict[str, object]:
    """A plant's loot, as vanilla's ``dead_bush.json`` and ``tall_grass.json``: shears get the plant, of a tall one two of
    its short plant; anything else its ``loose_drop``, or nothing. Either half of a tall plant drops it once, while the
    other half still stands."""
    sheared: dict[str, object] = {
        "type": "minecraft:item",
        "conditions": [_SHEARS],
        "name": block.short_plant or f"{MOD_ID}:{block.id}",
    }
    if block.kind == "double_plant":
        sheared["functions"] = [{"add": False, "count": 2.0, "function": "minecraft:set_count"}]
    children = [sheared]
    if block.loose_drop is not None:
        lowest, highest = block.loose_drop.count
        count = {"type": "minecraft:uniform", "max": float(highest), "min": float(lowest)}
        children.append(
            {
                "type": "minecraft:item",
                "functions": [
                    {"add": False, "count": count, "function": "minecraft:set_count"},
                    {"function": "minecraft:explosion_decay"},
                ],
                "name": block.loose_drop.item,
            }
        )
    if block.kind == "plant":
        return _table(block, [_first_of(children)])
    pools = []
    for half, other, offset in (("lower", "upper", 1), ("upper", "lower", -1)):
        here = {
            "block": f"{MOD_ID}:{block.id}",
            "condition": "minecraft:block_state_property",
            "properties": {"half": half},
        }
        there = {
            "condition": "minecraft:location_check",
            "offsetY": offset,
            "predicate": {"block": {"blocks": f"{MOD_ID}:{block.id}", "state": {"half": other}}},
        }
        pools.append(_first_of(children, [here, there]))
    return _table(block, pools)


def _leaves_loot(block: BlockDef) -> dict[str, object]:
    """Vanilla's loot table of its leaves (``oak_leaves.json``) without the apple: shears or Silk Touch get the block,
    anything else a sapling now and then, and sticks more rarely, both more often with Fortune."""
    whole: dict[str, object] = {"condition": "minecraft:any_of", "terms": [_SHEARS, _SILK_TOUCH]}

    def chance(chances: tuple[float, ...]) -> dict[str, object]:
        return {
            "chances": list(chances),
            "condition": "minecraft:table_bonus",
            "enchantment": "minecraft:fortune",
        }

    leaves: dict[str, object] = {
        "type": "minecraft:item",
        "conditions": [whole],
        "name": f"{MOD_ID}:{block.id}",
    }
    sapling: dict[str, object] = {
        "type": "minecraft:item",
        "conditions": [{"condition": "minecraft:survives_explosion"}, chance(SAPLING_CHANCES)],
        "name": block.sapling,
    }
    count = {"type": "minecraft:uniform", "max": 2.0, "min": 1.0}
    sticks: dict[str, object] = {
        "bonus_rolls": 0.0,
        "conditions": [{"condition": "minecraft:inverted", "term": whole}],
        "entries": [
            {
                "type": "minecraft:item",
                "conditions": [chance(STICK_CHANCES)],
                "functions": [
                    {"add": False, "count": count, "function": "minecraft:set_count"},
                    {"function": "minecraft:explosion_decay"},
                ],
                "name": "minecraft:stick",
            }
        ],
        "rolls": 1.0,
    }
    return _table(block, [_first_of([leaves, sapling]), sticks])


def _slab_loot(block: BlockDef) -> dict[str, object]:
    slab = f"{MOD_ID}:{block.id}"
    double = {
        "block": slab,
        "condition": "minecraft:block_state_property",
        "properties": {"type": "double"},
    }
    functions = [
        {"add": False, "conditions": [double], "count": 2.0, "function": "minecraft:set_count"},
        {"function": "minecraft:explosion_decay"},
    ]
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "bonus_rolls": 0.0,
                "entries": [{"type": "minecraft:item", "functions": functions, "name": slab}],
                "rolls": 1.0,
            }
        ],
        "random_sequence": loot_table(block),
    }


def _float(value: float) -> str:
    """A Java float literal; repr() gives the shortest text that reads back as the same number."""
    return f"{float(value)!r}F"


def _xp(ore: OreDef) -> str:
    """An ore's experience as vanilla writes it in ``Blocks``: a range, or one number."""
    lowest, highest = ore.xp
    return f"ConstantInt.of({lowest})" if lowest == highest else f"UniformInt.of({lowest}, {highest})"


def _shape_factory(block: BlockDef) -> str:
    """How Java makes a block of one of vanilla's shapes: its class, for stairs from the state of the block they are
    made of, for the kinds with a ``set`` with its wood or its block set."""
    name = SHAPE_CLASSES[block.kind]
    if block.kind == "stairs":
        full = constant_name(_made_of(block) or "")
        return f"properties -> new {name}({full}.get().defaultBlockState(), properties)"
    if block.set is not None:
        wood = f"GeneratedWoodTypes.{constant_name(block.set)}"
        if block.kind in ("door", "trapdoor", "button", "pressure_plate"):
            wood += ".setType()"
        if block.kind == "button":
            wood += f", {BUTTON_TICKS}"
        return f"properties -> new {name}({wood}, properties)"
    return f"{name}::new"


def _wall_block(block: BlockDef, source: str, properties: str) -> str:
    """The field of a sign's block on walls: it breaks into the sign's item and has its name, as vanilla's."""
    constant = constant_name(block.id)
    wood = f"GeneratedWoodTypes.{constant_name(block.set or '')}"
    return (
        f"    /** {{@code {MOD_ID}:{block.wall_id}}}, the block {{@link #{constant}}} is on a wall, from "
        f"{{@code {source}}}. */\n"
        f"    public static final DeferredBlock<Block> {constant_name(block.wall_id or '')} =\n"
        f"            BLOCKS.registerBlock({string_literal(block.wall_id or '')},\n"
        f"                    properties -> new {WALL_CLASSES[block.kind]}({wood}, properties),\n"
        f"                    {properties}\n"
        f"                    .overrideLootTable({constant}.get().getLootTable())\n"
        f"                    .overrideDescription({constant}.get().getDescriptionId()));\n"
    )


def _item(block: BlockDef) -> str:
    """How Java registers a block's item."""
    constant = constant_name(block.id)
    if block.kind not in SHAPE_ITEMS:
        return f"ITEMS.registerSimpleBlockItem({constant})"
    new, extra = SHAPE_ITEMS[block.kind]
    made = new.format(block=constant, wall=constant_name(block.wall_id or ""))
    return (
        f"ITEMS.registerItem({string_literal(block.id)},\n"
        f"            properties -> new {made},\n"
        f"            properties -> properties.useBlockDescriptionPrefix(){extra})"
    )


def _block_entities(content: Content) -> str:
    """The Java method that adds the signs, both blocks of each, and the shelves to vanilla's block entity types; empty
    without any."""
    blocks: dict[str, list[str]] = {}
    for entry in content.blocks:
        block = entry.model
        if block.kind in BLOCK_ENTITY_TYPES:
            ids = [block.id] if block.wall_id is None else [block.id, block.wall_id]
            blocks.setdefault(BLOCK_ENTITY_TYPES[block.kind], []).extend(constant_name(id_) for id_ in ids)
    if not blocks:
        return ""
    calls = "".join(
        f"        event.modify(BlockEntityType.{type_}, {', '.join(f'{name}.get()' for name in names)});\n"
        for type_, names in sorted(blocks.items())
    )
    return (
        "\n"
        "    /** Signs and shelves are block entities of vanilla's types, which know their blocks. */\n"
        "    private static void addToBlockEntityTypes(BlockEntityTypeAddBlocksEvent event) {\n"
        + calls
        + "    }\n"
    )


def _wood_types(sets: list[str]) -> bytes:
    """``GeneratedWoodTypes``: a wood type, with its block set type, per ``set``."""
    fields = "".join(
        f"    /** The wood {{@code {MOD_ID}:{name}}}. */\n"
        f"    public static final WoodType {constant_name(name)} = register({string_literal(f'{MOD_ID}:{name}')});\n\n"
        for name in sets
    )
    source = (
        header(Path(__file__), SOURCES) + f"package {GENERATED_PACKAGE};\n"
        "\n"
        "import net.minecraft.world.level.block.state.properties.BlockSetType;\n"
        "import net.minecraft.world.level.block.state.properties.WoodType;\n"
        "\n"
        "/**\n"
        " * The woods the blocks of {@code content/blocks/} name in {@code set}, with the sounds and rules of vanilla's\n"
        " * Overworld wood. {@link GeneratedBlocks} loads this class when blocks register.\n"
        " */\n"
        "public final class GeneratedWoodTypes {\n" + fields + "    private GeneratedWoodTypes() {\n"
        "    }\n"
        "\n"
        "    private static WoodType register(String name) {\n"
        "        return WoodType.register(new WoodType(name, BlockSetType.register(new BlockSetType(name))));\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")


def _registrations(content: Content) -> bytes:
    fields: list[str] = []
    tabs: dict[str, list[str]] = {}
    # Stairs are made from the state of their full block, so a block the YAML writes as stairs registers after every other
    # (a family's Bricks already stand before its stairs).
    blocks = sorted(
        content.blocks,
        key=lambda entry: entry.model.kind == "stairs" and not isinstance(entry.model, FamilyBlockDef),
    )
    for entry in blocks:
        block = entry.model
        constant = constant_name(block.id)
        properties = (
            f"properties -> properties\n"
            f"                    .mapColor(MapColor.{block.map_color.upper()})\n"
            f"                    .strength({_float(block.hardness)}, {_float(block.blast_resistance)})\n"
            f"                    .sound(SoundType.{block.sound.upper()})"
        )
        if block.requires_tool:
            properties += "\n                    .requiresCorrectToolForDrops()"
        if block.kind in ITEMLESS_KINDS:
            properties += "\n                    .noLootTable()"
        if block.sound in WOOD_SOUNDS and block.kind not in SILENT_SHAPES:
            # Under a note block, as every wood of vanilla's.
            properties += "\n                    .instrument(NoteBlockInstrument.BASS)"
        if block.kind in SOLID_SHAPES:
            properties += "\n                    .forceSolidOn()"
        for call in SHAPE_PROPERTIES.get(block.kind, ()):
            properties += f"\n                    .{call}"
        if block.kind in SHAPE_CLASSES:
            register = (
                f"BLOCKS.registerBlock({string_literal(block.id)},\n"
                f"                    {_shape_factory(block)},\n"
                f"                    {properties})"
            )
        elif block.ore is not None:
            # Vanilla's class of its ores, which drops the experience.
            register = (
                f"BLOCKS.registerBlock({string_literal(block.id)},\n"
                f"                    properties -> new DropExperienceBlock({_xp(block.ore)}, properties),\n"
                f"                    {properties})"
            )
        elif block.kind == "sapling":
            # A kind with a tree of its own: the class takes the sapling's TreeGrower, which is named after it.
            register = (
                f"BLOCKS.registerBlock({string_literal(block.id)},\n"
                f"                    properties -> GroveBlocks.sapling({string_literal(f'{MOD_ID}:{block.id}')},\n"
                f"                            {string_literal(block.tree or '')}, properties),\n"
                f"                    {properties})"
            )
        elif block.kind == "simple":
            register = f"BLOCKS.registerSimpleBlock({string_literal(block.id)}, {properties})"
        else:
            # The feature that owns the kind provides its block class (world/BlockKinds).
            register = (
                f"BLOCKS.registerBlock({string_literal(block.id)},\n"
                f"                    properties -> BlockKinds.create({string_literal(block.kind)}, properties),\n"
                f"                    {properties})"
            )
        field = (
            f"    /** {{@code {MOD_ID}:{block.id}}} from {{@code {entry.source}}}. */\n"
            f"    public static final DeferredBlock<Block> {constant} =\n"
            f"            {register};\n"
        )
        if block.wall_id is not None:
            field += "\n" + _wall_block(block, entry.source, properties)
        if block.kind not in ITEMLESS_KINDS:
            field += (
                f"\n"
                f"    /** The block item of {{@link #{constant}}}. */\n"
                f"    public static final DeferredItem<BlockItem> {constant}_ITEM = {_item(block)};\n"
            )
        fields.append(field)
        for tab in block.creative_tabs:
            tabs.setdefault(tab, []).append(f"{constant}_ITEM")

    cases = "".join(
        f"            case {string_literal(tab)} -> {{\n"
        + "".join(f"                event.accept({constant});\n" for constant in constants)
        + "            }\n"
        for tab, constants in sorted(tabs.items())
    )
    ores = [entry.model.ore for entry in content.blocks if entry.model.ore is not None]
    kinds = {entry.model.kind for entry in content.blocks}
    block_entities = _block_entities(content)
    source = (
        header(Path(__file__), SOURCES) + f"package {GENERATED_PACKAGE};\n"
        "\n"
        f"import {JAVA_PACKAGE}.Realmforge;\n"
        + (
            f"import {JAVA_PACKAGE}.world.BlockKinds;\n"
            if any(e.model.kind not in ("simple", "sapling", *SHAPE_CLASSES) for e in content.blocks)
            else ""
        )
        + (f"import {JAVA_PACKAGE}.world.grove.GroveBlocks;\n" if "sapling" in kinds else "")
        + ("import net.minecraft.core.component.DataComponents;\n" if "shelf" in kinds else "")
        + "".join(
            f"import net.minecraft.util.valueproviders.{name};\n"
            for name in sorted({_xp(ore).split(".")[0] for ore in ores})
        )
        + "".join(
            f"import net.minecraft.world.item.{name};\n"
            for name in sorted(
                {"BlockItem", *(SHAPE_ITEMS[k][0].split("(")[0] for k in kinds & SHAPE_ITEMS.keys())}
            )
        )
        + ("import net.minecraft.world.item.component.ItemContainerContents;\n" if "shelf" in kinds else "")
        + "import net.minecraft.world.level.block.Block;\n"
        + "".join(
            f"import net.minecraft.world.level.block.{name};\n"
            for name in sorted(
                {
                    "SoundType",
                    *(["Blocks"] if "trapdoor" in kinds else []),
                    *(WALL_CLASSES[k] for k in kinds & WALL_KINDS.keys()),
                    *(["DropExperienceBlock"] if ores else []),
                    *(SHAPE_CLASSES[k] for k in kinds & SHAPE_CLASSES.keys()),
                }
            )
        )
        + ("import net.minecraft.world.level.block.entity.BlockEntityType;\n" if block_entities else "")
        + (
            "import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;\n"
            if any(entry.model.sound in WOOD_SOUNDS for entry in content.blocks)
            else ""
        )
        + "import net.minecraft.world.level.material.MapColor;\n"
        + (
            "import net.minecraft.world.level.material.PushReaction;\n"
            if any("PushReaction" in call for kind in kinds for call in SHAPE_PROPERTIES.get(kind, ()))
            else ""
        )
        + "import net.neoforged.bus.api.IEventBus;\n"
        + ("import net.neoforged.neoforge.event.BlockEntityTypeAddBlocksEvent;\n" if block_entities else "")
        + "import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;\n"
        "import net.neoforged.neoforge.registries.DeferredBlock;\n"
        "import net.neoforged.neoforge.registries.DeferredItem;\n"
        "import net.neoforged.neoforge.registries.DeferredRegister;\n"
        "\n"
        "/** Block registrations, with their block items, generated from {@code content/blocks/}. */\n"
        "public final class GeneratedBlocks {\n"
        "    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(Realmforge.MOD_ID);\n"
        "    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(Realmforge.MOD_ID);\n"
        "\n" + "\n".join(fields) + "\n"
        "    private GeneratedBlocks() {\n"
        "    }\n"
        "\n"
        "    /** Registers the blocks, their items and their creative tab entries. Call once from the mod constructor. */\n"
        "    public static void register(IEventBus modEventBus) {\n"
        "        BLOCKS.register(modEventBus);\n"
        "        ITEMS.register(modEventBus);\n"
        "        modEventBus.addListener(GeneratedBlocks::addToCreativeTabs);\n"
        + (
            "        modEventBus.addListener(GeneratedBlocks::addToBlockEntityTypes);\n"
            if block_entities
            else ""
        )
        + "    }\n"
        "\n"
        "    private static void addToCreativeTabs(BuildCreativeModeTabContentsEvent event) {\n"
        "        switch (event.getTabKey().identifier().toString()) {\n"
        + cases
        + "            default -> {\n"
        "            }\n"
        "        }\n"
        "    }\n" + block_entities + "}\n"
    )
    return source.encode("utf-8")


def _strings(values: list[str]) -> str:
    return f"List.of({', '.join(string_literal(value) for value in values)})"


def _ore_expectation(ore: OreDef | None) -> str:
    if ore is None:
        return "null"
    return (
        f"new OreExpectation({string_literal(ore.drops)}, {str(ore.fortune).lower()}, {ore.xp[0]}, {ore.xp[1]},\n"
        f"                            {string_literal(ore.smelts_to or '')}, {_float(ore.smelting_xp or 0)})"
    )


def _expectations(content: Content) -> bytes:
    rows = []
    for entry in content.blocks:
        block = entry.model
        rows.append(
            "            new BlockExpectation(\n"
            f"                    {string_literal(f'{MOD_ID}:{block.id}')},\n"
            f"                    {string_literal(translation_key(block.id))},\n"
            f"                    {_float(block.hardness)}, {_float(block.blast_resistance)}, {str(block.requires_tool).lower()},\n"
            f"                    {_strings(mining_tags(block))}, {_strings(block.tags)}, {_strings(block.item_tags)},\n"
            f"                    {string_literal(loot_table(block))}, {str(block.drops_itself).lower()}, {_ore_expectation(block.ore)})"
        )
    blocks = "List.of(\n" + ",\n".join(rows) + ")" if rows else "List.of()"
    source = (
        header(Path(__file__), SOURCES) + f"package {QA_GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "import org.jspecify.annotations.Nullable;\n"
        "\n"
        "/** What {@code content/blocks/} says about every block, so GameTests can check that the game agrees. */\n"
        "public final class GeneratedBlockExpectations {\n"
        "    /**\n"
        "     * Expected state of one block. Ids are full resource locations, e.g. {@code realmforge:vaultstone}; the tags\n"
        "     * are the vanilla mining tags it is in, the block tags and the item tags its YAML names, and its block item\n"
        "     * has the block's id. A block without an item has an empty loot table, and one that is no ore a null ore.\n"
        "     * A grass block, a plant, leaves and an ore do not drop themselves for every tool.\n"
        "     */\n"
        "    public record BlockExpectation(String id, String translationKey, float hardness, float blastResistance,\n"
        "            boolean requiresTool, List<String> miningTags, List<String> tags, List<String> itemTags,\n"
        "            String lootTable, boolean dropsItself, @Nullable OreExpectation ore) {\n"
        "    }\n"
        "\n"
        "    /**\n"
        "     * What an ore gives: the item it drops, whether Fortune multiplies it, its experience points, and what a\n"
        "     * furnace makes of its block (empty for nothing) for how much experience.\n"
        "     */\n"
        "    public record OreExpectation(String drops, boolean fortune, int lowestXp, int highestXp, String smeltsTo,\n"
        "            float smeltingXp) {\n"
        "    }\n"
        "\n"
        f"    public static final List<BlockExpectation> BLOCKS = {blocks};\n"
        "\n"
        "    private GeneratedBlockExpectations() {\n"
        "    }\n"
        "}\n"
    )
    return source.encode("utf-8")
