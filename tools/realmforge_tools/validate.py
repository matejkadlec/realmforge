"""Content validation, in order: schema (content.py), our own ids, references against the ID universe."""

from __future__ import annotations

import copy
import dataclasses
import difflib
import json
import math
import re
from collections.abc import Callable, Collection, Iterator, Sequence
from itertools import pairwise
from pathlib import PurePosixPath
from typing import NamedTuple

from pydantic import BaseModel

from realmforge_tools.apotheosis import Snapshot, fit, load_snapshot
from realmforge_tools.art import approved, frame_looks, mob_models, spell_models
from realmforge_tools.content import Content, Entry, RoomEntry, SetPieceEntry, WorldgenFile, load_content
from realmforge_tools.id_universe import NEOFORGE_ATTRIBUTES, IdUniverse, load_pack, load_vanilla
from realmforge_tools.problems import Problem, ValidationFailed
from realmforge_tools.project import MOD_ID, RepoPaths
from realmforge_tools.quest_words import QuestWords
from realmforge_tools.rooms.cache import universe_digest
from realmforge_tools.rooms.check import (
    ALTAR_MARKER,
    BOSS_MARKER,
    ENTRANCE_MARKER,
    TEMPLATE_POOL_REGISTRY,
    check_structure,
    fluid_edges,
    is_solid,
    markers,
)
from realmforge_tools.rooms.connectors import (
    Connector,
    connectors,
    could_attach,
    door_name,
    door_size,
    doorway_gap,
)
from realmforge_tools.rooms.containers import (
    KINDS,
    LOOT_CONTAINERS,
    candidates,
    loot_containers,
    reward_markers,
)
from realmforge_tools.rooms.generator import GENERATED_DIR, theme_blocks, unknown_blocks
from realmforge_tools.rooms.openings import digest as opening_digest
from realmforge_tools.rooms.openings import problems as opening_problems
from realmforge_tools.rooms.set_pieces import piece_problems
from realmforge_tools.rooms.structure import BlockState, StructureError, count_spawners
from realmforge_tools.rooms.walk import walk_problems
from realmforge_tools.schema import CONTENT_TYPES, DATAPACK_TYPES, WORLDGEN_DIR
from realmforge_tools.schema.apotheosis import (
    APOTHEOSIS_NAMED_GEM_CLASSES,
    CURIOS_LOOT_CATEGORIES,
    GEM_CLASS_TEXTS,
    LOOT_CATEGORIES,
    LOOT_CATEGORY_TEXTS,
    OUR_LOOT_CATEGORIES,
    PURITIES,
    RARITIES,
    ApotheosisEntryDef,
    ExtraGemBonusDef,
    GemClassDef,
)
from realmforge_tools.schema.block import (
    ITEMLESS_KINDS,
    REALM_PORTAL_KINDS,
    SINGLE_BLOCK_KINDS,
    VAULTGRASS_NEEDS,
    BlockDef,
)
from realmforge_tools.schema.brick_family import FamilyBlockDef
from realmforge_tools.schema.chapter import advancement_id as chapter_advancement
from realmforge_tools.schema.character import (
    STARTING_BREAD,
    CharacterModifierDef,
    SpecializationDef,
    open_rows,
    row_points,
)
from realmforge_tools.schema.coin import COIN_DROP, coin_chain, split
from realmforge_tools.schema.common import TICKS_PER_SECOND
from realmforge_tools.schema.container_loot import TIERS as CONTAINER_LOOT_TIERS
from realmforge_tools.schema.container_loot import CoinsOptionDef, ItemOptionDef
from realmforge_tools.schema.dimension_rules import WORLDGEN_STRUCTURE_REGISTRY
from realmforge_tools.schema.dungeon import (
    CORRIDOR_ROLES,
    DEAD_END_ROLES,
    DEFAULT_CONTAINERS,
    PATH_ROLES,
    ROOM_ROLES,
    DungeonTypeDef,
    room_role,
)
from realmforge_tools.schema.effect import PeriodicDef, StacksDef, effect_id
from realmforge_tools.schema.item import (
    COIN_BREAK_TEXT,
    COIN_MERGE_TEXT,
    FIXED_ITEM_TAGS,
    GEAR_FORBIDDEN_ATTRIBUTES,
    USE_TEXT_GROUP,
    ItemDef,
    entity_loot_table,
)
from realmforge_tools.schema.kill_xp_multiplier import SIZED_ENTITY_TYPES
from realmforge_tools.schema.leveling import LEVELING_CURVES
from realmforge_tools.schema.merchant import MAX_COST_SLOTS
from realmforge_tools.schema.mob import (
    BIPED,
    BOSS,
    QUADRUPED,
    SLIME,
    TRASH_LOOT,
    MobDef,
    melee_of,
    mob_description_id,
    mob_id,
)
from realmforge_tools.schema.quest import (
    COUNTER_TASKS,
    CUSTOM_STATS,
    KEY_PLACEHOLDER,
    KEY_TEXT_GROUP,
    PACK_KEYS,
    PURCHASE_SPACING,
    AdvancementRewardDef,
    AdvancementTaskDef,
    BlockBreakTaskDef,
    BossTaskDef,
    CounterTaskDef,
    DimensionTaskDef,
    DungeonRoomTaskDef,
    DungeonTaskDef,
    GemRewardDef,
    ItemRewardDef,
    ItemTaskDef,
    KillTaskDef,
    QuestDef,
    RewardDef,
    SpellTaskDef,
    StatTaskDef,
    StructureKillTaskDef,
    StructureTaskDef,
    TaskDef,
    chapter_key,
    code_string,
    object_id,
    page_group_key,
    page_key,
    purchase_ids,
    quest_dependencies,
    quest_object_keys,
    quest_stat,
    with_guides,
)
from realmforge_tools.schema.realm import FRAME_HEIGHT, PORTAL_PARTICLES, unlock_advancement
from realmforge_tools.schema.recipe import is_tag
from realmforge_tools.schema.requirement import ChapterCompletedDef, HasAdvancementDef, LevelAtLeastDef
from realmforge_tools.schema.room_spec import (
    BARREL,
    COBWEB,
    FULL,
    LANTERN,
    SLAB,
    STAIRS,
    THEME_ROLES,
    VINE,
    WALL_TORCH,
)
from realmforge_tools.schema.sound import sound_id
from realmforge_tools.schema.spell import (
    ALLY,
    APPLY_EFFECT,
    AREA,
    ATTRIBUTE_BONUS,
    BLINK,
    CHARGE,
    CLEANSE,
    CONE,
    CURRENT_TARGET,
    DAMAGE,
    DAMAGE_OVER_TIME,
    DASH,
    DIRECTION,
    ENEMY,
    FARTHEST_PLAYER,
    GAIN_RESOURCE,
    GROUND_POINT,
    HEAL,
    INSTANT_ANIMATION_TICKS,
    KNOCKBACK,
    LUNGE,
    MELEE,
    PERIODIC_PLACEHOLDERS,
    PROJECTILE,
    RANDOM_PLAYER,
    REMOVE_EFFECT,
    SCALING_OF_KIND,
    SELF,
    SUMMON,
    TELEPORT,
    SpellDef,
    inner_effects,
    target_reach,
)
from realmforge_tools.schema.spell_school import MAGIC_TAG, PHYSICAL_TAG, SpellSchoolDef
from realmforge_tools.schema.spell_visuals import MAX_SWING_ALIVE, MAX_SWIRL_ALIVE
from realmforge_tools.schema.stat import StatDef
from realmforge_tools.schema.text import TOOLTIP_TEXT_GROUP, text_constant
from realmforge_tools.schema.world_structure import world_structure_tag
from realmforge_tools.schema.worldgen import OWN_TYPES, WORLDGEN_REGISTRIES, data_path
from realmforge_tools.sound import art as sound_art

ITEM_REGISTRY = "minecraft:item"
# The text group whose entries name our worldgen biomes: biome.realmforge.<path>, the key the game and the quest book
# translate a biome with.
# The most a vanilla item stacks to; ours say their own (ItemDef.max_stack_size).
VANILLA_MAX_STACK = 64
# The fewest blocks between a lair's altar and its boss (RLM-741): a called boss does not appear on top of the player.
MIN_ALTAR_DISTANCE = 6
BLOCK_REGISTRY = "minecraft:block"
ADVANCEMENT_REGISTRY = "minecraft:advancement"
ENTITY_TYPE_REGISTRY = "minecraft:entity_type"
ATTRIBUTE_REGISTRY = "minecraft:attribute"
APOTHIC_ATTRIBUTES = "apothic_attributes:"
CREATIVE_TAB_REGISTRY = "minecraft:creative_mode_tab"
DAMAGE_TYPE_REGISTRY = "minecraft:damage_type"
DIMENSION_REGISTRY = "minecraft:dimension"
DIMENSION_TYPE_REGISTRY = "minecraft:dimension_type"
SPELL_SCHOOL_REGISTRY = f"{MOD_ID}:spell_school"
DUNGEON_TYPE_REGISTRY = f"{MOD_ID}:dungeon_type"
BOSS_REGISTRY = f"{MOD_ID}:boss"
CHAPTER_REGISTRY = f"{MOD_ID}:chapter"
STRUCTURE_REGISTRY = "minecraft:structure"
PARTICLE_TYPE_REGISTRY = "minecraft:particle_type"
SPELL_LOOK_REGISTRY = f"{MOD_ID}:spell_look"
SPELL_MODEL_REGISTRY = f"{MOD_ID}:spell_model"
SPELL_TRAJECTORY_REGISTRY = f"{MOD_ID}:spell_trajectory"
MOB_EFFECT_REGISTRY = "minecraft:mob_effect"
SOUND_EVENT_REGISTRY = "minecraft:sound_event"
# The core mod's player animations, under assets/realmforge/ (Player Animation Library's folder).
PLAYER_ANIMATIONS_DIR = "player_animations"


class PlayerAnimation(NamedTuple):
    """What validation reads of a player animation file: whether it loops, and how many ticks it lasts (one pass of a
    loop)."""

    loops: bool
    ticks: float


SPELL_REGISTRY = f"{MOD_ID}:spell"
CUSTOM_STAT_REGISTRY = "minecraft:custom_stat"
LOOT_TABLE_REGISTRY = "minecraft:loot_table"
RECIPE_REGISTRY = "minecraft:recipe"
# The group of content/texts/ with the quest book's generated texts.
QUEST_TEXT_GROUP = "quest"
ENCHANTMENT_REGISTRY = "minecraft:enchantment"
# Vanilla Overworld's height (net.minecraft.world.level.dimension.DimensionType, minecraft:overworld): its lowest y and
# the number of blocks above it, for Overworld's arrival heights.
OVERWORLD_MIN_Y = -64
OVERWORLD_HEIGHT = 384

# Vanilla's dimensions (the level stems of its world presets). The registry report behind the vanilla ID universe
# lists no minecraft:dimension registry, as a world's dimensions come from its preset, so they are named here.
VANILLA_DIMENSIONS = ("minecraft:overworld", "minecraft:the_nether", "minecraft:the_end")

# YAML content type -> the registry its ids live in.
REGISTRY_OF_TYPE: dict[str, str] = {
    "items": ITEM_REGISTRY,
    "blocks": BLOCK_REGISTRY,
    "stats": ATTRIBUTE_REGISTRY,
    "effects": MOB_EFFECT_REGISTRY,
    "enchantments": ENCHANTMENT_REGISTRY,
    "mobs": ENTITY_TYPE_REGISTRY,
    "spell_schools": SPELL_SCHOOL_REGISTRY,
    "dungeons": DUNGEON_TYPE_REGISTRY,
    **{t.directory: f"{MOD_ID}:{t.registry}" for t in DATAPACK_TYPES},
}

# Translation key prefixes other content types generate (`item.realmforge.<id>`, `curve.realmforge.<id>.name`,
# `attribute.realmforge.<id>`, a school's `death.attack.realmforge.<id>`): a text group with one of these ids could
# produce the same key as an entry of that type.
RESERVED_TEXT_GROUPS: dict[str, str] = {
    "item": "content/items/",
    "block": "content/blocks/",
    "attribute": "content/stats/",
    "effect": "content/effects/",
    "enchantment": "content/enchantments/",
    "spell_school": "content/spell_schools/",
    "death.attack": "content/spell_schools/",
    "dungeon_type": "content/dungeons/",
    "subtitles": "content/sounds/",
    **{t.registry: f"content/{t.directory}/" for t in DATAPACK_TYPES},
}


def load_and_validate(
    paths: RepoPaths, *, broken_kept_seeds: dict[tuple[str, int], list[str]] | None = None
) -> tuple[Content, IdUniverse]:
    """Load content and run every validation step. Raises ValidationFailed with all problems found, unless they are
    all warnings: those fail nothing, and the content returned carries them (``Content.warnings``, RLM-627).

    Given ``broken_kept_seeds``, a kept seed of a room spec that the generator cannot build, or whose room fails
    validation, is no problem: its problems go there instead, under (spec id, seed), and ``rf rooms candidates
    --kept`` refuses the seed with them, so the review can reject it (RLM-263). A generated room's problems name its
    seed (``_room_location``); a seed the generator cannot build is missing from the content and refused anyway."""
    content = load_content(paths, skip_broken_kept_seeds=broken_kept_seeds is not None)
    universe = universe_with_content(load_vanilla(paths), content)
    universe.add_pack(load_pack(paths))
    _add_core_mod_worldgen(universe, paths)
    problems = (
        validate_content(content, universe, _apothic_attributes(paths))
        + approved.problems(paths, content)
        + sound_art.problems(paths, content)
        + spell_models.problems(paths, content)
        + mob_models.problems(paths, content)
        + frame_looks.problems(paths)
        + _check_player_animations(content, paths)
        + _check_worldgen_clashes(content, paths)
        + _check_apotheosis(content, universe, paths)
    )
    if broken_kept_seeds is not None:
        specs = {entry.source: entry.model.id for entry in content.room_specs}
        kept = []
        for problem in problems:
            seed = re.match(r"seed (\d+)", problem.location) if problem.file in specs else None
            if seed is None:
                kept.append(problem)
                continue
            where = problem.location[seed.end() :].removeprefix(": ")
            reason = f"{where}: {problem.message}" if where else problem.message
            broken_kept_seeds.setdefault((specs[problem.file], int(seed[1])), []).append(reason)
        problems = kept
    if any(not problem.warning for problem in problems):
        raise ValidationFailed(problems)
    return dataclasses.replace(content, warnings=tuple(sorted(problems))), universe


def universe_with_content(vanilla: IdUniverse, content: Content) -> IdUniverse:
    """The vanilla universe plus NeoForge's attributes and every id our content defines."""
    universe = copy.deepcopy(vanilla)
    for dimension in VANILLA_DIMENSIONS:
        universe.add(DIMENSION_REGISTRY, dimension)
    for attribute in NEOFORGE_ATTRIBUTES:
        universe.add(ATTRIBUTE_REGISTRY, attribute)
    for type_dir, registry in REGISTRY_OF_TYPE.items():
        for entry in content.entries(type_dir):
            universe.add(registry, f"{MOD_ID}:{entry.model.id}")
    # A block registers its block item under the same id (generate/blocks.py), unless its kind has none.
    for entry in content.blocks:
        if entry.model.kind not in ITEMLESS_KINDS:
            universe.add(ITEM_REGISTRY, f"{MOD_ID}:{entry.model.id}")
        # A sign's block on walls, which has no entry of its own.
        if entry.model.wall_id is not None:
            universe.add(BLOCK_REGISTRY, f"{MOD_ID}:{entry.model.wall_id}")
        # The tags of our own namespace that blocks and their items are in (RLM-905: realmforge:vaultwood_logs).
        for registry, tags in ((BLOCK_REGISTRY, entry.model.tags), (ITEM_REGISTRY, entry.model.item_tags)):
            ours = {tag for tag in tags if tag.startswith(f"{MOD_ID}:")}
            universe.tags.setdefault(registry, set()).update(ours)
    for entry in content.spell_schools:
        universe.add(DAMAGE_TYPE_REGISTRY, entry.model.damage_type)
    # The damage type tags of physical hits (RLM-233) and magic hits (RLM-537) generate/spell_schools.py writes.
    universe.tags.setdefault(DAMAGE_TYPE_REGISTRY, set()).update((PHYSICAL_TAG, MAGIC_TAG))
    # The item tags generate/items.py writes with fixed members (melee weapons, sword-like weapons).
    universe.tags.setdefault(ITEM_REGISTRY, set()).update(FIXED_ITEM_TAGS)
    # The mob effect tags our effects are in (RLM-601: realmforge:bleeds), which generate/effects.py writes.
    for entry in content.effects:
        universe.tags.setdefault(MOB_EFFECT_REGISTRY, set()).update(entry.model.tags)
    for entry in content.sounds:
        for name in entry.model.events:
            universe.add(SOUND_EVENT_REGISTRY, sound_id(entry.model, name))
    # Each of our particles is a particle type of its id (generate/spell_visuals.py).
    for entry in content.particles:
        universe.add(PARTICLE_TYPE_REGISTRY, f"{MOD_ID}:{entry.model.id}")
    for entry in content.chapters:
        universe.add(ADVANCEMENT_REGISTRY, f"{MOD_ID}:{chapter_advancement(entry.model.id)}")
    for stat in CUSTOM_STATS:
        universe.add(CUSTOM_STAT_REGISTRY, f"{MOD_ID}:{stat}")
    for entry in content.realms:
        if not entry.model.is_overworld:
            universe.add(ADVANCEMENT_REGISTRY, f"{MOD_ID}:{unlock_advancement(entry.model.id)}")
    # The structure tag of each world structure entry (generate/world_structures.py).
    universe.tags.setdefault(WORLDGEN_STRUCTURE_REGISTRY, set()).update(
        f"{MOD_ID}:{entry.model.id}" for entry in content.structures
    )
    for file in content.worldgen:
        universe.add(WORLDGEN_REGISTRIES[file.directory], f"{MOD_ID}:{file.id}")
    for room in content.rooms:
        universe.add(STRUCTURE_REGISTRY, room_structure_id(room.id))
        # A room pool is a template pool too, for the jigsaws of world structures (M2, ADR 0044), so a jigsaw may
        # name one.
        for pool in room.model.pools:
            universe.add(TEMPLATE_POOL_REGISTRY, pool)
    return universe


def room_structure_id(room_id: str) -> str:
    """The structure id the jar gives a room (generate/rooms.py)."""
    return f"{MOD_ID}:rooms/{room_id}"


def validate_content(
    content: Content, universe: IdUniverse, apothic_attributes: Collection[str] = ()
) -> list[Problem]:
    """Every check of our own content against the universe. ``apothic_attributes`` are the stats of Apothic Attributes
    that stat rules may name on top of it (``_apothic_attributes``)."""
    problems: list[Problem] = []
    problems += _check_ids(content)
    problems += _check_references(content, universe)
    problems += _check_stat_rules(content, universe, apothic_attributes)
    problems += _check_stat_resistances(content, universe)
    problems += _check_spell_schools(content, universe)
    problems += _check_effects(content, universe)
    problems += _check_spell_looks(content, universe)
    problems += _check_spells(content, universe)
    problems += _check_mobs(content, universe)
    problems += _check_bosses(content, universe)
    problems += _check_sounds(content, universe)
    problems += _check_characters(content, universe)
    problems += _check_worldgen_references(content, universe)
    problems += _check_dimension_rules(content, universe)
    problems += _check_blocks(content, universe)
    problems += _check_realms(content, universe)
    problems += _check_world_structures(content, universe)
    problems += _check_text_groups(content)
    problems += _check_room_themes(content, universe)
    problems += _check_room_specs(content)
    problems += _check_rooms(content, universe)
    problems += _check_set_pieces(content, universe)
    problems += _check_dungeons(content, universe)
    problems += _check_dungeon_keys(content, universe)
    problems += _check_recipes(content, universe)
    problems += _check_gear(content, universe)
    problems += _check_item_drops(content, universe)
    problems += _check_first_containers(content, universe)
    problems += _check_mob_loot(content, universe)
    problems += _check_coins(content)
    problems += _check_merchants(content, universe)
    problems += _check_container_loot(content, universe)
    problems += _check_netherite_upgrades(content, universe)
    problems += _check_chapters(content)
    problems += _check_quest_pages(content, universe)
    problems += _check_quests(content, universe)
    problems += _check_quest_words(content)
    problems += _check_leveling_curves(content)
    problems += _check_kill_xp_multipliers(content, universe)
    problems += _check_enchantments(content, universe)
    return problems


def _check_rooms(content: Content, universe: IdUniverse) -> list[Problem]:
    # The problems depend on the ids the room may name, so the universe's digest is part of the cache kind.
    kind = f"check-{universe_digest(universe)}"
    problems = [
        Problem(room.template, _room_location(room, location), message)
        for room in content.rooms
        for location, message in room.derived(kind, lambda structure: check_structure(structure, universe))
    ]
    problems += _check_generated_rooms(content)
    for room in content.rooms:
        source = room.model.source
        third_party = room.id.startswith("third_party/")
        if source is not None and not source.ours and not third_party:
            problems.append(
                Problem(
                    room.source,
                    "source",
                    "an imported room lives in content/rooms/third_party/<source>/ with its LICENSE and NOTICE; "
                    "set `ours: true` only for a room we built ourselves",
                )
            )
        if source is not None and source.ours and third_party:
            problems.append(Problem(room.source, "source.ours", "a room in third_party/ is not ours"))
        for index, block in enumerate(room.model.explosion_breaks):
            if not universe.contains(BLOCK_REGISTRY, block):
                problems.append(
                    Problem(room.source, f"explosion_breaks[{index}]", f"unknown block {block!r}")
                )
        problems += _check_room_entry(room)
        problems += _check_room_containers(room)
        problems += _check_room_openings(room)
    # A rejected room is dropped, and its decision stays, so the next import of its source skips it.
    room_ids = {room.id for room in content.rooms}
    for review in content.room_reviews:
        prefix = f"{review.folder}/" if review.folder else ""
        for key, decision in sorted(review.decisions.items()):
            if decision == "keep" and f"{prefix}{key}" not in room_ids:
                problems.append(
                    Problem(review.source, key, f"kept, but there is no room content/rooms/{prefix}{key}.nbt")
                )
    return problems


def _check_room_containers(room: RoomEntry) -> list[Problem]:
    """A sidecar's chance table asks for no more chests or barrels than the room holds (RLM-365): such a count is a
    slip, which the dungeon would quietly cap. The dungeon type's tables are capped per room."""
    tables = room.model.containers
    if tables is None:
        return []
    found = room.derived("container_candidates", candidates)
    problems = []
    for kind in KINDS:
        table = getattr(tables, f"{kind}s")
        held = sum(candidate.kind == kind for candidate in found)
        if table is not None and max(table) > held:
            problems.append(
                Problem(
                    room.source,
                    f"containers.{kind}s",
                    f"the table asks for up to {max(table)} {kind}s, but the room holds {held}",
                )
            )
    return problems


def _check_room_openings(room: RoomEntry) -> list[Problem]:
    """Each block a sidecar's opening clears is a plain block inside the room (RLM-412, ``rooms/openings.py``)."""
    openings = room.model.openings
    if not openings:
        return []
    found = room.derived(f"openings_{opening_digest(openings)}", lambda s: opening_problems(s, openings))
    return [Problem(room.source, where, message) for where, message in found]


def _check_set_pieces(content: Content, universe: IdUniverse) -> list[Problem]:
    """A set piece's template is a valid template (``rooms/check.py``) and the piece its fit rule describes
    (``rooms/set_pieces.py``), and its fit rule names blocks the template holds and the universe knows."""
    kind = f"check-{universe_digest(universe)}"
    problems: list[Problem] = []
    for piece in content.set_pieces:
        model = piece.model
        stem = PurePosixPath(piece.source).stem
        if model.id != stem:
            problems.append(Problem(piece.source, "id", f"id {model.id!r} must equal the file name {stem!r}"))
        found = piece.derived(kind, lambda structure: check_structure(structure, universe))
        found += piece.derived(
            f"set_piece_{model.fit().digest}", lambda structure, m=model: piece_problems(m.fit(), structure)
        )
        problems += [Problem(piece.template, location, message) for location, message in found]
        problems += _set_piece_rule_problems(piece, universe)
    return problems


def _set_piece_rule_problems(piece: SetPieceEntry, universe: IdUniverse) -> list[Problem]:
    model, problems = piece.model, []
    states: dict[str, set[BlockState]] = {}
    for block in piece.structure.blocks:
        states.setdefault(block.state.name, set()).add(block.state)
    for index, wall in enumerate(model.walls):
        if ":" in wall and not universe.contains(BLOCK_REGISTRY, wall):
            problems.append(Problem(piece.source, f"walls[{index}]", f"unknown block {wall!r}"))
    variants = model.variants
    for block in (*variants.chance, *variants.swaps):
        group = "chance" if block in variants.chance else "swaps"
        if not universe.contains(BLOCK_REGISTRY, block):
            problems.append(Problem(piece.source, f"variants.{group}.{block}", f"unknown block {block!r}"))
        elif block not in states:
            problems.append(
                Problem(piece.source, f"variants.{group}.{block}", "the template holds no such block")
            )
    for block, swap in variants.swaps.items():
        where = f"variants.swaps.{block}"
        try:
            target = BlockState.parse(swap.to)
        except StructureError as e:
            problems.append(Problem(piece.source, f"{where}.to", str(e)))
            continue
        if not universe.contains(BLOCK_REGISTRY, target.name):
            problems.append(Problem(piece.source, f"{where}.to", f"unknown block {target.name!r}"))
        for name in swap.keep:
            if any(state.get(name) is None for state in states.get(block, ())):
                problems.append(
                    Problem(
                        piece.source, f"{where}.keep", f"{block} in the template has no property {name!r}"
                    )
                )
            if target.get(name) is not None:
                problems.append(
                    Problem(
                        piece.source,
                        f"{where}.keep",
                        f"{swap.to} sets {name} itself; keep it or set it, not both",
                    )
                )
    return problems


def _room_location(room: RoomEntry, location: str) -> str:
    """Where a problem in a room is: a generated room's problems are reported on its spec, so they name the seed."""
    if room.id.startswith(f"{GENERATED_DIR}/"):
        seed = room.id.rsplit("_", 1)[1]
        return f"seed {seed}: {location}" if location else f"seed {seed}"
    return location


# Told with every refused full block: a vanilla full block is only missing from the list.
_NOT_FULL = "a full solid block (a full block missing from SOLID_BLOCKS in rooms/check.py belongs there)"


def _full_block(content: Content) -> Callable[[str], bool]:
    """Whether a block is a full solid block: ``is_solid`` by its name, or one of our own full content blocks, such
    as Undervault's stones (RLM-473) and the logs of a wood (RLM-905). The structure checks keep ``is_solid`` alone."""
    ours = {
        f"{MOD_ID}:{entry.model.id}"
        for entry in content.blocks
        if entry.model.kind in ("simple", "pillar", "vaultgrass")
    }
    return lambda name: name in ours or is_solid(name)


def _check_room_themes(content: Content, universe: IdUniverse) -> list[Problem]:
    """Every block of a theme exists and is what its role needs: a full block, stairs, a slab, a wall torch, a
    lantern, a cobweb, a vine, a barrel (``schema/room_spec.py``)."""
    needs = {
        FULL: (_full_block(content), _NOT_FULL),
        STAIRS: (lambda name: name.endswith("_stairs"), "a stairs block"),
        SLAB: (lambda name: name.endswith("_slab"), "a slab"),
        WALL_TORCH: (lambda name: name.endswith("wall_torch"), "a wall torch"),
        LANTERN: (lambda name: name.endswith("lantern"), "a lantern"),
        COBWEB: (lambda name: name.endswith("cobweb"), "a cobweb"),
        VINE: (lambda name: name.endswith("vine"), "a vine"),
        BARREL: (lambda name: name.endswith("barrel"), "a barrel"),
    }
    problems: list[Problem] = []
    for entry in content.room_themes:
        for role, need in THEME_ROLES.items():
            block = entry.model.block(role)
            check, what = needs[need]
            if not universe.contains(BLOCK_REGISTRY, block):
                problems.append(Problem(entry.source, f"blocks.{role}", f"unknown block {block!r}"))
            elif not check(block):
                problems.append(Problem(entry.source, f"blocks.{role}", f"{block} is not {what}"))
    return problems


def _check_room_specs(content: Content) -> list[Problem]:
    themes = {f"{MOD_ID}:{entry.model.id}" for entry in content.room_themes}
    return [
        Problem(entry.source, "theme", f"no theme {entry.model.theme!r} in content/room_themes/")
        for entry in content.room_specs
        if entry.model.theme not in themes
    ]


def _check_generated_rooms(content: Content) -> list[Problem]:
    """A generated room can be played (``rooms/walk.py``: its doorways reach each other with headroom, and no mob
    spawns in the dark) and is built only of its theme's blocks, so a theme swap reaches all of them."""
    specs = {entry.model.id: entry.model for entry in content.room_specs}
    themes = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.room_themes}
    problems: list[Problem] = []
    for room in content.rooms:
        if not room.id.startswith(f"{GENERATED_DIR}/"):
            continue
        for location, message in room.derived("walk", walk_problems):
            problems.append(Problem(room.source, _room_location(room, location), message))
        theme = themes[specs[room.id.split("/")[1]].theme]
        for name in room.derived(f"blocks-{theme.id}", lambda s, t=theme: unknown_blocks(s, theme_blocks(t))):
            problems.append(
                Problem(
                    room.source,
                    _room_location(room, ""),
                    f"holds {name}, which theme {theme.id} has no role for",
                )
            )
    return problems


def _check_room_entry(room: RoomEntry) -> list[Problem]:
    """A room's entry side holds exactly one of its connectors, and an entrance has none: players arrive in it
    (RLM-362)."""
    side = room.model.entry
    if side is None:
        return []
    location = _room_location(room, "entry")
    if room_role(room.model.tags) == "entrance":
        return [Problem(room.source, location, "an entrance is where players arrive; it has no entry side")]
    found = [c for c in room.derived("connectors", connectors) if c.front == side]
    if len(found) != 1:
        return [
            Problem(
                room.source,
                location,
                f"the entry side {side} holds {len(found)} connectors; it names the side of exactly one",
            )
        ]
    return []


def _check_dungeons(content: Content, universe: IdUniverse) -> list[Problem]:
    """A room in the pool of a dungeon type has exactly one role, and the pool holds what the type's layout needs: an
    entrance, rooms to pass through, the room that ends the main path, a dead end for the branches and for the
    connectors nothing else takes, rooms that take a branch when it must have one, and only rooms whose every
    connector meets some connector of the pool (architecture 15.3). With a ``pacing`` the rooms to pass through and
    the junctions that take branches are corridors, the pool has a fight, and a type without walls a corridor's dead
    end (RLM-364). Every doorway of a pool has the size of its
    types' doors (RLM-823). A type's wall is a block, and closes every doorway of its pool. A room in such a pool also holds no fluid at its edge, and an entrance marker only if it is an
    entrance (``_check_pooled_room``). Whether a layout fits a plot is the planner's to find; JUnit fuzzes it over the
    generated types."""
    problems: list[Problem] = []
    full = _full_block(content)
    used_pools = {entry.model.pool for entry in content.dungeons}
    pooled: dict[str, list[RoomEntry]] = {}
    for room in content.rooms:
        if not used_pools & set(room.model.pools):
            continue
        if room_role(room.model.tags) is None:
            roles = [tag for tag in room.model.tags if tag in ROOM_ROLES]
            problems.append(
                Problem(
                    room.source,
                    _room_location(room, "tags"),
                    f"a room in a dungeon type's pool has exactly one role tag ({', '.join(ROOM_ROLES)}); "
                    f"this one has {', '.join(roles) if roles else 'none'}",
                )
            )
            continue
        problems += _check_pooled_room(room)
        for pool in room.model.pools:
            pooled.setdefault(pool, []).append(room)

    door_types: dict[str, Entry[DungeonTypeDef]] = {}
    for entry in content.dungeons:
        dungeon = entry.model
        first = door_types.setdefault(dungeon.pool, entry)
        if dungeon.layout.door != first.model.layout.door:
            problems.append(
                Problem(
                    entry.source,
                    "layout.door",
                    f"{_size(dungeon.layout.door)} doors, but {first.source} builds from the same pool {dungeon.pool} "
                    f"with {_size(first.model.layout.door)} doors: a pool has one door size",
                )
            )
        rooms = pooled.get(dungeon.pool, [])
        if not rooms:
            problems.append(Problem(entry.source, "pool", f"no room lists {dungeon.pool} in its pools"))
            continue
        shapes = [
            (room, room_role(room.model.tags), room.derived("connectors", connectors)) for room in rooms
        ]
        ending = dungeon.layout.ending
        paced = dungeon.layout.pacing is not None
        passing = CORRIDOR_ROLES if paced else PATH_ROLES
        needs = (
            (
                "pool",
                "entrance (role entrance, a connector)",
                lambda room, role, n: role == "entrance" and n >= 1,
            ),
            (
                "pool",
                f"room to pass through (role {', '.join(passing)}; two connectors)",
                lambda room, role, n, passing=passing: role in passing and n >= 2,
            ),
            (
                "layout.ending",
                f"room to end the main path (role {ending}, a connector)",
                lambda room, role, n, ending=ending: role == ending and n >= 1,
            ),
            (
                "pool",
                f"dead end for the branches and open connectors (role {', '.join(DEAD_END_ROLES)}, one connector)",
                lambda room, role, n: role in DEAD_END_ROLES and n == 1,
            ),
        )
        if paced:
            needs += (
                (
                    "layout.pacing",
                    "fight (role combat with a mob spawner, two connectors)",
                    lambda room, role, n: (
                        role == "combat" and n >= 2 and room.derived("spawners", count_spawners) > 0
                    ),
                ),
            )
        if paced and dungeon.layout.walls is None:
            needs += (
                (
                    "layout.pacing",
                    f"corridor's dead end to close open connectors without walls (role {', '.join(CORRIDOR_ROLES)}, "
                    "one connector)",
                    lambda room, role, n: role in CORRIDOR_ROLES and n == 1,
                ),
            )
        for location, what, fits in needs:
            if not any(fits(room, role, len(found)) for room, role, found in shapes):
                problems.append(Problem(entry.source, location, f"pool {dungeon.pool} has no {what}"))
        if dungeon.layout.branches[0] > 0 and not any(
            role in passing and len(found) >= 3 for _, role, found in shapes
        ):
            problems.append(
                Problem(
                    entry.source,
                    "layout.branches",
                    f"every layout has a branch, but pool {dungeon.pool} has no room to pass through with a third "
                    f"connector to take it{' (a corridor, as the pacing hangs branches off them)' if paced else ''}",
                )
            )
        problems += _check_doors(entry, shapes)
        problems += _check_walls(entry, shapes, universe, full)
        problems += _check_dungeon_dressing(entry, rooms, content)
        problems += _check_dungeon_reward(entry, shapes, universe)
        problems += _check_dungeon_boss(entry, shapes, universe)
        everything = [connector for _, _, found in shapes for connector in found]
        for room, _, found in shapes:
            for connector in found:
                if not any(could_attach(connector, other) for other in everything):
                    position = " ".join(str(c) for c in connector.pos)
                    problems.append(
                        Problem(
                            room.source,
                            _room_location(room, "pools"),
                            f"its connector at {position} (facing {connector.front}, target {connector.target}) "
                            f"meets no connector in pool {dungeon.pool}, so {entry.source} can never place it",
                        )
                    )
    return problems


def _check_dungeon_reward(
    entry: Entry[DungeonTypeDef],
    shapes: list[tuple[RoomEntry, str | None, list[Connector]]],
    universe: IdUniverse,
) -> list[Problem]:
    """A dungeon type's reward (RLM-744) is made of items that exist, and every room that can end its main path (the
    test of ``layout.ending``) has exactly one ``reward`` marker, so each run has its one reward chest."""
    dungeon = entry.model
    if not dungeon.reward:
        return []
    problems = [
        Problem(entry.source, f"reward.{n}.item", _unknown(reward.item, ITEM_REGISTRY, universe))
        for n, reward in enumerate(dungeon.reward)
        if not universe.contains(ITEM_REGISTRY, reward.item)
    ]
    for room, role, found in shapes:
        if role != dungeon.layout.ending or not found:
            continue
        held = len(room.derived("reward_markers", reward_markers))
        if held != 1:
            problems.append(
                Problem(
                    room.source,
                    _room_location(room, "pools"),
                    f"{entry.source} has a reward, and this room of pool {dungeon.pool} can end its runs: it needs "
                    f"exactly one reward marker, the reward chest's spot, and has {held or 'none'}",
                )
            )
    return problems


def _check_dungeon_boss(
    entry: Entry[DungeonTypeDef],
    shapes: list[tuple[RoomEntry, str | None, list[Connector]]],
    universe: IdUniverse,
) -> list[Problem]:
    """A dungeon type's boss (RLM-741) and the item of ours that calls it exist, and every boss room of its pool has
    exactly one ``boss`` marker and, where the boss is called, exactly one ``altar`` marker, far enough from it that the
    boss does not appear on top of the player."""
    dungeon = entry.model
    if dungeon.boss is None:
        return []
    problems = []
    if not universe.contains(BOSS_REGISTRY, dungeon.boss):
        problems.append(Problem(entry.source, "boss", _unknown(dungeon.boss, BOSS_REGISTRY, universe)))
    if dungeon.summon is not None:
        item = dungeon.summon.item
        if not universe.contains(ITEM_REGISTRY, item):
            problems.append(Problem(entry.source, "summon.item", _unknown(item, ITEM_REGISTRY, universe)))
        elif not item.startswith(f"{MOD_ID}:"):
            problems.append(
                Problem(
                    entry.source, "summon.item", f"{item} is not ours: a boss is called with an item of ours"
                )
            )
    wanted = {BOSS_MARKER: "where the boss stands"}
    if dungeon.summon is not None:
        wanted[ALTAR_MARKER] = "the altar that calls the boss"
    for room, role, _ in shapes:
        if role != "boss":
            continue
        found = room.derived("markers", markers)
        spots = {name: [pos for label, pos in found if label == name] for name in wanted}
        for name, what in wanted.items():
            held = len(spots[name])
            if held != 1:
                problems.append(
                    Problem(
                        room.source,
                        _room_location(room, "pools"),
                        f"{entry.source} ends at its boss, and this is a boss room of pool {dungeon.pool}: it needs "
                        f"exactly one {name} marker, {what}, and has {held or 'none'}",
                    )
                )
        if ALTAR_MARKER in wanted and all(len(at) == 1 for at in spots.values()):
            distance = math.dist(spots[BOSS_MARKER][0], spots[ALTAR_MARKER][0])
            if distance < MIN_ALTAR_DISTANCE:
                problems.append(
                    Problem(
                        room.source,
                        _room_location(room, "pools"),
                        f"its altar marker is {distance:.1f} blocks from its boss marker: {entry.source} calls the "
                        f"boss there, which needs at least {MIN_ALTAR_DISTANCE}",
                    )
                )
    return problems


def _check_dungeon_dressing(
    entry: Entry[DungeonTypeDef], rooms: list[RoomEntry], content: Content
) -> list[Problem]:
    """A dungeon type's container loot tables exist, and every chest and barrel its runs build gets one: no container
    in a dungeon is empty (ADR 0041, RLM-290). A room's containers take the table of the room's role, else the
    default; a set piece's the default. The tags of its set pieces are tags some piece has (RLM-282)."""
    dungeon = entry.model
    problems = []
    tables = {f"{MOD_ID}:{table.model.id}" for table in content.container_loot}
    for role, table in dungeon.container_loot.items():
        if table not in tables:
            problems.append(
                Problem(
                    entry.source,
                    f"container_loot.{role}",
                    f"unknown container loot table {table!r}: content/container_loot/ has "
                    f"{', '.join(sorted(tables)) or 'none'}",
                )
            )
    default = DEFAULT_CONTAINERS in dungeon.container_loot
    bare = [
        room
        for room in rooms
        if room_role(room.model.tags) not in dungeon.container_loot
        and not default
        and room.derived("loot_containers", loot_containers) > 0
    ]
    if bare:
        problems.append(
            Problem(
                entry.source,
                "container_loot",
                f"pool {dungeon.pool} has rooms with chests or barrels ({len(bare)}, the first: {bare[0].id}), but "
                "the type names no container loot table for their role or as default: they would stand empty (ADR "
                "0041)",
            )
        )
    if dungeon.set_pieces is None:
        return problems
    known = {tag for piece in content.set_pieces for tag in piece.model.tags}
    wanted = set(dungeon.set_pieces.tags)
    for tag in dungeon.set_pieces.tags:
        if tag not in known:
            problems.append(
                Problem(
                    entry.source,
                    "set_pieces.tags",
                    f"no set piece has the tag {tag!r}: content/set_pieces/ has {', '.join(sorted(known)) or 'none'}",
                )
            )
    holding = [
        piece.id
        for piece in content.set_pieces
        if wanted & set(piece.model.tags) and _holds_containers(piece)
    ]
    if holding and not default:
        problems.append(
            Problem(
                entry.source,
                "container_loot",
                f"its set pieces hold chests or barrels, or swap a block to one (the first: {holding[0]}), which get "
                "the default container loot table, but the type names none: they would stand empty (ADR 0041)",
            )
        )
    return problems


def _holds_containers(piece: SetPieceEntry) -> bool:
    """Whether a set piece can place a chest, trapped chest or barrel that gets its dungeon type's default container
    loot table: one its template holds without a loot table of its own, or one a swap turns a block into when the
    piece is placed (ADR 0078, RLM-664), which never carries one."""
    if piece.derived("loot_containers", loot_containers) > 0:
        return True
    for swap in piece.model.variants.swaps.values():
        try:
            target = BlockState.parse(swap.to)
        except StructureError:
            continue  # reported with the piece's own rule (_set_piece_rule_problems)
        if target.name in LOOT_CONTAINERS:
            return True
    return False


def _size(door: Sequence[int]) -> str:
    return " x ".join(map(str, door))


def _check_doors(
    entry: Entry[DungeonTypeDef], shapes: list[tuple[RoomEntry, str | None, list[Connector]]]
) -> list[Problem]:
    """Every side connector of the pool is named as a doorway of the type's door size (RLM-823), so any two doorways
    of it can meet and its wall closes each. Connectors up and down are no doorways."""
    door = entry.model.layout.door
    expected = door_name(*door)
    problems = []
    for room, _, found in shapes:
        for connector in found:
            if connector.vertical or connector.name == expected:
                continue
            size = door_size(connector.name)
            what = f"a {_size(size)} doorway" if size is not None else "no doorway of ours"
            problems.append(
                Problem(
                    room.source,
                    _room_location(room, "pools"),
                    f"its connector at {' '.join(map(str, connector.pos))} is named {connector.name}, {what} in a "
                    f"pool with {_size(door)} doors ({expected}, layout.door of {entry.source})",
                )
            )
    return problems


def _check_walls(
    entry: Entry[DungeonTypeDef],
    shapes: list[tuple[RoomEntry, str | None, list[Connector]]],
    universe: IdUniverse,
    full: Callable[[str], bool],
) -> list[Problem]:
    """A dungeon type's wall is a full solid block, and closes every doorway of its pool: around the type's
    door size (``layout.door``) at each side connector, the room's face is closed (RLM-364). A pane, a fence or air would leave
    every closed doorway open to walk or see through (RLM-419)."""
    walls = entry.model.layout.walls
    if walls is None:
        return []
    problems = []
    if not universe.contains(BLOCK_REGISTRY, walls.block):
        problems.append(Problem(entry.source, "layout.walls.block", f"unknown block {walls.block!r}"))
    elif not full(walls.block):
        problems.append(Problem(entry.source, "layout.walls.block", f"{walls.block} is not {_NOT_FULL}"))
    width, height = entry.model.layout.door
    kind = f"doorway_gaps_{width}x{height}"
    for room, _, found in shapes:
        gaps = room.derived(
            kind,
            lambda structure: [doorway_gap(structure, c, width, height) for c in connectors(structure)],
        )
        for connector, gap in zip(found, gaps, strict=True):
            if gap is not None:
                problems.append(
                    Problem(
                        room.source,
                        _room_location(room, "pools"),
                        f"the doorway of its connector at {' '.join(map(str, connector.pos))} is open at "
                        f"{' '.join(map(str, gap))}, wider than the {width} x {height} wall of "
                        f"{entry.source}",
                    )
                )
    return problems


def _check_pooled_room(room: RoomEntry) -> list[Problem]:
    """What a room needs once a dungeon builds it into a plot: no fluid that can reach its sides or floor, from where
    it would flow out of its box past what cleanup clears (architecture 15.5), and an entrance marker only in the entrance, where players
    arrive (the builder reads only the entrance room's)."""
    problems: list[Problem] = []
    edges = room.derived("fluid_edges", fluid_edges)
    if edges:
        count = f" ({len(edges)} blocks)" if len(edges) > 1 else ""
        problems.append(
            Problem(
                room.template,
                _room_location(room, f"fluid at {' '.join(str(c) for c in edges[0])}"),
                f"a fluid that can reach the room's sides or floor{count} flows out of its box, where cleanup does "
                "not reach; a room in a dungeon type's pool keeps its fluids inside",
            )
        )
    role = room_role(room.model.tags)
    for name, pos in room.derived("markers", markers):
        if name == ENTRANCE_MARKER and role != "entrance":
            problems.append(
                Problem(
                    room.template,
                    _room_location(room, f"data marker {' '.join(str(c) for c in pos)}"),
                    f"an entrance marker in a room whose role is {role}: players arrive only in the entrance room",
                )
            )
    return problems


def _check_ids(content: Content) -> list[Problem]:
    problems: list[Problem] = []
    for type_dir in CONTENT_TYPES:
        kind = _singular(type_dir)
        seen: dict[str, str] = {}
        for entry in content.entries(type_dir):
            entry_id = entry.model.id
            stem = PurePosixPath(entry.source).stem
            # A stone's Bricks family has no files of its own: its source is the stone's (schema/brick_family.py).
            if entry_id != stem and not isinstance(entry.model, FamilyBlockDef):
                problems.append(
                    Problem(entry.source, "id", f"{entry_id!r} must equal the file name {stem!r}")
                )
            if entry_id in seen:
                problems.append(
                    Problem(
                        entry.source, "id", f"duplicate {kind} id {entry_id!r} (also in {seen[entry_id]})"
                    )
                )
            seen.setdefault(entry_id, entry.source)
    return problems


def _singular(type_dir: str) -> str:
    """A content type's name for one entry: classes -> class, spell_trajectories -> spell_trajectory, items -> item."""
    if type_dir.endswith("sses"):
        return type_dir.removesuffix("es")
    if type_dir.endswith("ies"):
        return type_dir.removesuffix("ies") + "y"
    return type_dir.removesuffix("s")


def _check_references(content: Content, universe: IdUniverse) -> list[Problem]:
    problems: list[Problem] = []
    use_texts = {
        name for entry in content.texts if entry.model.id == USE_TEXT_GROUP for name in entry.model.texts
    }
    tooltip_texts = {
        name for entry in content.texts if entry.model.id == TOOLTIP_TEXT_GROUP for name in entry.model.texts
    }
    for entry in content.items:
        for i, tab in enumerate(entry.model.creative_tabs):
            if not universe.contains(CREATIVE_TAB_REGISTRY, tab):
                problems.append(
                    Problem(
                        entry.source, f"creative_tabs.{i}", _unknown(tab, CREATIVE_TAB_REGISTRY, universe)
                    )
                )
        use = entry.model.use
        if use is not None and use not in use_texts:
            problems.append(
                Problem(
                    entry.source,
                    "use",
                    f"{use} needs its tooltip line: {use} in content/texts/{USE_TEXT_GROUP}.yaml",
                )
            )
        tooltip = entry.model.tooltip
        if tooltip is not None and tooltip not in tooltip_texts:
            problems.append(
                Problem(
                    entry.source,
                    "tooltip",
                    f"no text {tooltip!r} in content/texts/{TOOLTIP_TEXT_GROUP}.yaml",
                )
            )
    return problems


def _check_stat_rules(
    content: Content, universe: IdUniverse, apothic_attributes: Collection[str]
) -> list[Problem]:
    """A rule reads one primary stat, which no other rule reads, and writes only secondary stats, vanilla attributes
    and Apothic Attributes' (architecture 8.3), adding its percents to the base (architecture 8.2). An add_value
    amount on one of our stats takes its unit, percent for a share; another attribute takes either, as its unit is not
    catalogued (knockback resistance is a fraction)."""
    problems: list[Problem] = []
    # Of other mods only Apothic Attributes' (ADR 0085), and none of those our own stats replace.
    remapped = {entry.model.source: entry.model.target for entry in content.apotheosis_stat_remaps}
    known = universe.registries.get(ATTRIBUTE_REGISTRY, set()) | set(apothic_attributes)
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    rule_of_stat: dict[str, str] = {}
    for entry in content.stat_rules:
        rule = entry.model
        stat = stats.get(rule.stat)
        if not universe.contains(ATTRIBUTE_REGISTRY, rule.stat):
            problems.append(Problem(entry.source, "stat", _unknown(rule.stat, ATTRIBUTE_REGISTRY, universe)))
        elif stat is None or stat.kind != "primary":
            problems.append(
                Problem(
                    entry.source, "stat", f"{rule.stat} is not a primary stat (content/stats/, kind: primary)"
                )
            )
        elif rule.stat in rule_of_stat:
            problems.append(
                Problem(
                    entry.source, "stat", f"{rule.stat} already has a stat rule ({rule_of_stat[rule.stat]})"
                )
            )
        rule_of_stat.setdefault(rule.stat, entry.source)
        if stat is not None and stat.kind == "primary":
            # A stat never exceeds its maximum, so an uncapped total stays finite up to there or never.
            for n, per_point in enumerate(rule.per_point):
                if per_point.game_max is None and not math.isfinite(per_point.game_amount * stat.game_max):
                    problems.append(
                        Problem(
                            entry.source,
                            f"per_point.{n}",
                            f"the amount overflows a double at {rule.stat}'s maximum ({stat.game_max:g} points); "
                            "lower it or give it a cap",
                        )
                    )

        for path, modifier in rule.modifiers():
            problems += _check_adds_percents(entry.source, path, modifier.operation)
            location = f"{path}.attribute"
            target = stats.get(modifier.attribute)
            if modifier.attribute not in known:
                message = _unknown(modifier.attribute, ATTRIBUTE_REGISTRY, universe)
                close = difflib.get_close_matches(modifier.attribute, sorted(apothic_attributes), n=3)
                if close and modifier.attribute.startswith(APOTHIC_ATTRIBUTES):
                    message = (
                        f"unknown attribute {modifier.attribute!r} of Apothic Attributes "
                        f"(did you mean: {', '.join(close)}?)"
                    )
                problems.append(Problem(entry.source, location, message))
            elif modifier.attribute in remapped:
                ours = remapped[modifier.attribute]
                problems.append(
                    Problem(
                        entry.source,
                        location,
                        f"{modifier.attribute} does nothing in the pack: "
                        + (f"use {ours}" if ours else "it is switched off")
                        + " (content/apotheosis_stat_remaps/)",
                    )
                )
            elif target is not None and target.kind == "primary":
                problems.append(
                    Problem(
                        entry.source,
                        location,
                        f"stat rules write secondary stats and vanilla attributes, not the primary stat "
                        f"{modifier.attribute}",
                    )
                )
            elif modifier.operation == "add_value" and target is not None:
                share = target.percent
                if share and not modifier.is_percent:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{path}.amount",
                            f"{modifier.attribute} is a share: write the amount as amount_percent",
                        )
                    )
                elif not share and modifier.is_percent:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{path}.amount_percent",
                            f"{modifier.attribute} counts points: add_value takes amount, not amount_percent",
                        )
                    )
    return problems


def _check_stat_resistances(content: Content, universe: IdUniverse) -> list[Problem]:
    """A stat's ``resists`` names a damage type tag that exists (vanilla's, or our #realmforge:is_physical), and no two
    stats resist the same tag: the damage pipeline would lower such hits twice (architecture 9.1, RLM-233)."""
    problems: list[Problem] = []
    used: dict[str, str] = {}
    for entry in content.stats:
        tag = entry.model.resists
        if tag is None:
            continue
        if not universe.contains_tag(DAMAGE_TYPE_REGISTRY, tag):
            message = f"unknown tag {tag!r} in registry {DAMAGE_TYPE_REGISTRY}"
            close = difflib.get_close_matches(tag, universe.tags.get(DAMAGE_TYPE_REGISTRY, set()), n=3)
            if close:
                message += f" (did you mean: {', '.join(close)}?)"
            problems.append(Problem(entry.source, "resists", message))
        if tag in used:
            problems.append(Problem(entry.source, "resists", f"{used[tag]} already resists #{tag}"))
        used.setdefault(tag, entry.source)
    return problems


def _check_spell_schools(content: Content, universe: IdUniverse) -> list[Problem]:
    """A school's power and resistance are secondary stats that are shares (architecture 9.1), and no stat serves
    two schools or two roles: the damage pipeline reads each as one school's bonus."""
    problems: list[Problem] = []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    used: dict[str, str] = {}
    for entry in content.spell_schools:
        school = entry.model
        for field in ("power", "resistance"):
            stat_id = getattr(school, field)
            if stat_id is None:
                continue
            stat = stats.get(stat_id)
            if not universe.contains(ATTRIBUTE_REGISTRY, stat_id):
                problems.append(Problem(entry.source, field, _unknown(stat_id, ATTRIBUTE_REGISTRY, universe)))
            elif stat is None:
                problems.append(
                    Problem(entry.source, field, f"{stat_id} is not one of our stats (content/stats/)")
                )
            elif stat.kind != "secondary" or not stat.percent:
                problems.append(
                    Problem(
                        entry.source,
                        field,
                        f"{stat_id} must be a secondary stat that is a share (kind: secondary, max_percent)",
                    )
                )
            if stat_id in used:
                problems.append(Problem(entry.source, field, f"{stat_id} already serves {used[stat_id]}"))
            used.setdefault(stat_id, f"{entry.source} ({field})")
    return problems


# Which targeting types each effect may use: damage, damage over time and knockback hit enemies, heals and cleanses help
# the caster or its allies, status effects go on anyone; a melee shape and a cone lie in front of the caster itself; a
# projectile flies at an enemy, a ground point or along a direction, an area lies at the
# caster's feet, an enemy's or a ground point, and so do the spots of a summon, a teleport needs a point to go to, and a dash rushes at an enemy, a
# point or along a direction, and a mob's lunge goes along a line through a ground point. The NPC targeting types choose an enemy, so they go wherever enemy does.
_NPC = (CURRENT_TARGET, RANDOM_PLAYER, FARTHEST_PLAYER)
_EFFECT_TARGETING: dict[str, tuple[str, ...]] = {
    DAMAGE: (ENEMY, *_NPC),
    DAMAGE_OVER_TIME: (ENEMY, *_NPC),
    HEAL: (SELF, ALLY),
    APPLY_EFFECT: (SELF, ENEMY, ALLY, *_NPC),
    REMOVE_EFFECT: (SELF, ENEMY, ALLY, *_NPC),
    CLEANSE: (SELF, ALLY),
    KNOCKBACK: (ENEMY, *_NPC),
    PROJECTILE: (ENEMY, GROUND_POINT, DIRECTION, *_NPC),
    AREA: (SELF, ENEMY, GROUND_POINT, *_NPC),
    SUMMON: (SELF, ENEMY, GROUND_POINT, *_NPC),
    MELEE: (SELF,),
    CONE: (SELF,),
    TELEPORT: (GROUND_POINT, DIRECTION),
    DASH: (ENEMY, GROUND_POINT, DIRECTION, *_NPC),
    CHARGE: (ENEMY, *_NPC),
    LUNGE: (GROUND_POINT,),
    # These act on the caster, whatever the spell targets.
    GAIN_RESOURCE: (SELF, ENEMY, ALLY, GROUND_POINT, DIRECTION, *_NPC),
    BLINK: (SELF, ENEMY, ALLY, GROUND_POINT, DIRECTION, *_NPC),
}
# Vanilla's mobs without a spawn egg.
_MOBS_WITHOUT_EGG = frozenset({"minecraft:giant", "minecraft:illusioner"})
# Vanilla's bosses, which bring a boss bar of their own.
VANILLA_BOSSES = frozenset({"minecraft:ender_dragon", "minecraft:wither"})
# Vanilla's instant status effects (InstantenousMobEffect) apply on every tick of their duration, so
# realmforge:apply_effect with one would heal, hurt or feed every tick (RLM-260): what a spell uses instead.
INSTANT_MOB_EFFECTS: dict[str, str] = {
    "minecraft:instant_health": f"use {HEAL} instead",
    "minecraft:instant_damage": f"use {DAMAGE} instead",
    "minecraft:saturation": "a spell does not feed",
}


def _check_effects(content: Content, universe: IdUniverse) -> list[Problem]:
    """A status effect's periodic school exists, its modifiers name attributes that exist, in their unit, its immunity
    names an effect that exists, and its rule on bosses names an immunity of ours to it (RLM-615)."""
    problems: list[Problem] = []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    schools = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spell_schools}
    ours = {effect_id(entry.model.id): entry.model for entry in content.effects}
    for entry in content.effects:
        effect = entry.model
        if effect.stacks is not None and not universe.contains(SPELL_SCHOOL_REGISTRY, effect.stacks.school):
            problems.append(
                Problem(
                    entry.source,
                    "stacks.school",
                    _unknown(effect.stacks.school, SPELL_SCHOOL_REGISTRY, universe),
                )
            )
        if effect.periodic is not None and not universe.contains(
            SPELL_SCHOOL_REGISTRY, effect.periodic.school
        ):
            problems.append(
                Problem(
                    entry.source,
                    "periodic.school",
                    _unknown(effect.periodic.school, SPELL_SCHOOL_REGISTRY, universe),
                )
            )
        school = schools.get(effect.periodic.school) if effect.periodic is not None else None
        if school is not None and school.kind != "magic" and effect.periodic.spell_power_percent is not None:
            problems.append(
                Problem(
                    entry.source,
                    "periodic.spell_power_percent",
                    f"{effect.periodic.school} is a {school.kind} school, and only magic scales with spell power",
                )
            )
        for n, modifier in enumerate(effect.modifiers):
            problems += _check_modifier(entry.source, f"modifiers.{n}", modifier, stats, universe)
        if effect.immune_to is not None and not universe.contains(MOB_EFFECT_REGISTRY, effect.immune_to):
            problems.append(
                Problem(entry.source, "immune_to", _unknown(effect.immune_to, MOB_EFFECT_REGISTRY, universe))
            )
        if effect.on_bosses is not None:
            immunity = ours.get(effect.on_bosses.immunity)
            if immunity is None:
                problems.append(
                    Problem(
                        entry.source,
                        "on_bosses.immunity",
                        f"{effect.on_bosses.immunity} is no effect of content/effects/",
                    )
                )
            elif immunity.immune_to != effect_id(effect.id):
                problems.append(
                    Problem(
                        entry.source,
                        "on_bosses.immunity",
                        f"{effect.on_bosses.immunity} is no immunity to {effect_id(effect.id)}: its immune_to "
                        f"names {immunity.immune_to or 'nothing'}",
                    )
                )
    return problems


def _check_spells(content: Content, universe: IdUniverse) -> list[Problem]:
    """A spell's school exists, and the stat it scales with fits the school's kind: off-class stats do nothing for a
    class's abilities (Matěj, 2026-10-15), so magic scales with spell power and physical abilities with attack damage.
    An attack damage ability names its share of attack damage on every damage effect, and a spell power one names
    none. Every effect fits the spell's targeting (damage hits enemies, heals mend the caster or its allies), and the
    effects a projectile or an area runs fit whom it reaches. Status effects exist."""
    problems: list[Problem] = []
    schools = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spell_schools}
    effects = {
        effect_id(entry.model.id): entry.model.periodic
        for entry in content.effects
        if entry.model.periodic is not None
    }
    mob_tags = {tag for entry in content.mobs for tag in entry.model.tags}
    for entry in content.spells:
        spell = entry.model
        school = schools.get(spell.school) if spell.school is not None else None
        periodic_names = sorted(PERIODIC_PLACEHOLDERS & set(spell.placeholders()))
        applied = spell.first_effect(APPLY_EFFECT)
        if periodic_names and applied is not None and applied.effect not in effects:
            problems.append(
                Problem(
                    entry.source,
                    "description",
                    f"{{{periodic_names[0]}}} reads the first apply_effect's damage or healing over time, and "
                    f"{applied.effect} has none (only our effects with periodic do)",
                )
            )
        if spell.school is not None and not universe.contains(SPELL_SCHOOL_REGISTRY, spell.school):
            problems.append(
                Problem(entry.source, "school", _unknown(spell.school, SPELL_SCHOOL_REGISTRY, universe))
            )
        elif school is not None and spell.is_cast and SCALING_OF_KIND[school.kind] != spell.scales_with:
            problems.append(
                Problem(
                    entry.source,
                    "scales_with",
                    f"{spell.school} is a {school.kind} school, so the spell scales with "
                    f"{SCALING_OF_KIND[school.kind]}, not {spell.scales_with}",
                )
            )
        for n, effect in enumerate(spell.effects):
            path = f"effects.{n}"
            problems += _check_effect(entry.source, path, effect, spell, universe, effects)
            allowed = _EFFECT_TARGETING[effect.type]
            if effect.type == HEAL and effect.on_caster:
                # A heal of the caster (RLM-543: Victory Rush) heals it whatever the spell targets.
                allowed = (spell.targeting.type,)
            if spell.targeting.type not in allowed:
                problems.append(
                    Problem(
                        entry.source,
                        f"{path}.type",
                        f"{effect.type} acts on the spell's targets, so the targeting is {' or '.join(allowed)}, "
                        f"not {spell.targeting.type}",
                    )
                )
            if effect.type == DASH and effect.backward and spell.targeting.type != DIRECTION:
                problems.append(
                    Problem(
                        entry.source,
                        f"{path}.backward",
                        "a backward dash goes against the caster's look, not away from a target, so the targeting is "
                        f"{DIRECTION}, not {spell.targeting.type}",
                    )
                )
            problems += _check_inner_effects(entry.source, path, effect, spell, universe, effects)
            if effect.type == PROJECTILE:
                problems += _check_projectile(entry.source, path, effect, mob_tags, universe)
            if effect.type == LUNGE:
                problems += _check_spares(entry.source, path, effect, mob_tags)
            if effect.type == CONE:
                problems += _check_cone(entry.source, path, effect, universe)
            if effect.type == AREA and effect.kin is not None:
                problems += _check_kin(entry.source, path, effect.kin, mob_tags, universe)
            if effect.type == SUMMON:
                problems += _check_summon(entry.source, path, effect, content, universe)
            if (
                effect.type == MELEE
                and effect.sound is not None
                and not universe.contains(SOUND_EVENT_REGISTRY, effect.sound)
            ):
                problems.append(
                    Problem(
                        entry.source, f"{path}.sound", _unknown(effect.sound, SOUND_EVENT_REGISTRY, universe)
                    )
                )
        problems += _check_visuals(entry.source, spell, content, universe)
        tick_sound = getattr(spell.cast, "tick_sound", None)
        if tick_sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, tick_sound):
            problems.append(
                Problem(entry.source, "cast.tick_sound", _unknown(tick_sound, SOUND_EVENT_REGISTRY, universe))
            )
        cast_sound = getattr(spell.cast, "sound", None)
        if cast_sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, cast_sound):
            problems.append(
                Problem(entry.source, "cast.sound", _unknown(cast_sound, SOUND_EVENT_REGISTRY, universe))
            )
        if school is not None:
            problems += _check_hit_bonuses(entry.source, spell, school)
            problems += _check_melee_requirement(entry.source, spell, school)
        problems += _check_bonus_placeholder(entry.source, spell, content, universe)
        problems += _check_damage_over_time(entry.source, spell, content, universe)
        problems += _check_conditions(entry.source, spell, content, universe)
        if spell.bonus is not None:
            problems += _check_passive(entry.source, spell, content, universe)
    return problems


def _check_damage_over_time(
    source: str, spell: SpellDef, content: Content, universe: IdUniverse
) -> list[Problem]:
    """A damage over time (RLM-539) names one of our effects with stacks, lasts a whole number of its intervals at
    every rank, and grows with the power of its ticks' school; a damage effect's bonus against a status effect names
    one that exists (RLM-540)."""
    problems: list[Problem] = []
    stacked: dict[str, StacksDef] = {
        effect_id(entry.model.id): entry.model.stacks
        for entry in content.effects
        if entry.model.stacks is not None
    }
    schools = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spell_schools}
    for path, effect in spell.all_effects():
        if effect.type == DAMAGE and effect.against_effect is not None:
            against = effect.against_effect.effect
            if not universe.contains(MOB_EFFECT_REGISTRY, against):
                problems.append(
                    Problem(
                        source,
                        f"{path}.against_effect.effect",
                        _unknown(against, MOB_EFFECT_REGISTRY, universe),
                    )
                )
        if effect.type != DAMAGE_OVER_TIME:
            continue
        stacks = stacked.get(effect.effect)
        if stacks is None:
            problems.append(
                Problem(
                    source,
                    f"{path}.effect",
                    f"{effect.effect} is no effect of content/effects/ with stacks: a damage over time keeps its "
                    "damage in one",
                )
            )
            continue
        for field in ("duration_seconds", "duration_per_level_seconds"):
            seconds = getattr(effect, field)
            if seconds is None:
                continue
            ticks = seconds / stacks.interval_seconds
            if abs(ticks - round(ticks)) > 1e-9:
                problems.append(
                    Problem(
                        source,
                        f"{path}.{field}",
                        f"{effect.effect} ticks every {stacks.interval_seconds:g} s, so it lasts a whole number of "
                        f"its intervals at every level, and {field} {seconds:g} s is not one",
                    )
                )
        school = schools.get(stacks.school)
        if school is not None and SCALING_OF_KIND[school.kind] != spell.scales_with:
            problems.append(
                Problem(
                    source,
                    f"{path}.effect",
                    f"{effect.effect} deals {stacks.school} damage, a {school.kind} school, so the spell scales with "
                    f"{SCALING_OF_KIND[school.kind]}, not {spell.scales_with}",
                )
            )
    return problems


def _check_conditions(source: str, spell: SpellDef, content: Content, universe: IdUniverse) -> list[Problem]:
    """A spell's conditions (RLM-540): a target health condition needs an enemy target; extra resource spent raises
    damage, so the spell deals some; a hit moment belongs to a player's swing."""
    problems: list[Problem] = []
    if spell.target_health_below_percent is not None and spell.targeting.type not in (ENEMY, *_NPC):
        problems.append(
            Problem(
                source,
                "target_health_below_percent",
                f"a target's health is read from an enemy target, and the spell targets {spell.targeting.type}",
            )
        )
    if spell.cost is not None and spell.cost.extra is not None and spell.first_effect(DAMAGE) is None:
        problems.append(
            Problem(source, "cost.extra", "extra resource spent raises the spell's damage, and it deals none")
        )
    if (
        spell.cost is not None
        and spell.cost.refund_on_kill is not None
        and spell.first_effect(DAMAGE) is None
    ):
        problems.append(
            Problem(
                source,
                "cost.refund_on_kill",
                "a kill refunds the cost, and the spell deals no damage to kill",
            )
        )
    if getattr(spell.cast, "animation_seconds", None) is not None and spell.npc_only:
        problems.append(
            Problem(
                source,
                "cast.animation_seconds",
                "a swing's animation is a player's; mobs land their spells at once",
            )
        )
    return problems


def _check_passive(source: str, spell: SpellDef, content: Content, universe: IdUniverse) -> list[Problem]:
    """A passive spell (RLM-541), or what an aura gives while it is on (RLM-595): its weapon tag exists; its modifiers
    name attributes that exist, in their unit, and add their percents (architecture 8.2); the spells it raises exist,
    are active and deal damage; its crit chance names a status effect that exists. A description reads a modifier on
    one of our shares (add_value on a percent stat) in percent, as spell/SpellText does."""
    assert spell.bonus is not None
    field, passive = spell.bonus
    problems: list[Problem] = []
    if passive.while_wielding is not None and not universe.contains_tag(
        ITEM_REGISTRY, passive.while_wielding
    ):
        problems.append(
            Problem(source, f"{field}.while_wielding", f"unknown item tag {passive.while_wielding!r}")
        )
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    for n, modifier in enumerate(passive.modifiers):
        path = f"{field}.modifiers.{n}"
        problems += _check_modifier(source, path, modifier, stats, universe)
        problems += _check_adds_percents(source, path, modifier.operation)
    spells = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spells}
    for n, bonus in enumerate(passive.spell_damage):
        for m, named in enumerate(bonus.spells):
            path = f"{field}.spell_damage.{n}.spells.{m}"
            target = spells.get(named)
            if target is None:
                problems.append(Problem(source, path, _unknown(named, SPELL_REGISTRY, universe)))
            elif not target.is_cast or target.first_effect(DAMAGE) is None:
                problems.append(
                    Problem(source, path, f"{named} deals no damage, so more damage does nothing")
                )
    for n, bonus in enumerate(passive.splash_radius):
        for m, named in enumerate(bonus.spells):
            path = f"{field}.splash_radius.{n}.spells.{m}"
            target = spells.get(named)
            if target is None:
                problems.append(Problem(source, path, _unknown(named, SPELL_REGISTRY, universe)))
            elif not any(
                effect.type == PROJECTILE and effect.splash is not None for _, effect in target.all_effects()
            ):
                problems.append(
                    Problem(
                        source,
                        path,
                        f"{named} launches no projectile with a splash, so a wider splash does nothing",
                    )
                )
    critical = passive.crit_chance
    if critical is not None and not universe.contains(MOB_EFFECT_REGISTRY, critical.against):
        problems.append(
            Problem(
                source,
                f"{field}.crit_chance.against",
                _unknown(critical.against, MOB_EFFECT_REGISTRY, universe),
            )
        )
    stacked: dict[str, StacksDef] = {
        effect_id(entry.model.id): entry.model.stacks
        for entry in content.effects
        if entry.model.stacks is not None
    }
    for n, proc in enumerate(passive.procs):
        problems += _check_proc(source, f"{field}.procs.{n}", proc, spell, spells, stacked, universe)
        if proc.damage_over_time is not None:
            problems += _check_proc_damage_over_time(
                source, f"{field}.procs.{n}.damage_over_time", proc.damage_over_time, stacked
            )
    return problems


def _check_proc(
    source: str,
    path: str,
    proc: BaseModel,
    spell: SpellDef,
    spells: dict[str, SpellDef],
    stacked: dict[str, StacksDef],
    universe: IdUniverse,
) -> list[Problem]:
    """A passive's proc (RLM-540): the effects it watches or gives exist; the spell it casts is active and a player's,
    at the passive's ranks; the spell whose window it opens has one. A tick proc watches one of our effects with stacks,
    the only ones whose ticks are hits a proc sees (``effect/StackTicks``; a periodic effect's, Burning's, are not), and
    the spell it names gives that effect as a damage over time (RLM-564)."""
    problems: list[Problem] = []
    for field, effect in (
        ("effect", proc.effect),
        ("apply_effect.effect", getattr(proc.apply_effect, "effect", None)),
    ):
        if effect is not None and not universe.contains(MOB_EFFECT_REGISTRY, effect):
            problems.append(
                Problem(source, f"{path}.{field}", _unknown(effect, MOB_EFFECT_REGISTRY, universe))
            )
    if (
        proc.trigger == "tick"
        and proc.effect is not None
        and proc.effect not in stacked
        and universe.contains(MOB_EFFECT_REGISTRY, proc.effect)
    ):
        problems.append(
            Problem(
                source,
                f"{path}.effect",
                f"{proc.effect} is no effect of content/effects/ with stacks: only their ticks set off a tick proc",
            )
        )
    if proc.spell is not None:
        watched = spells.get(proc.spell)
        if watched is None:
            problems.append(Problem(source, f"{path}.spell", _unknown(proc.spell, SPELL_REGISTRY, universe)))
        elif not any(
            effect.type == DAMAGE_OVER_TIME and effect.effect == proc.effect
            for _, effect in watched.all_effects()
        ):
            problems.append(
                Problem(
                    source,
                    f"{path}.spell",
                    f"{proc.spell} gives no damage over time of {proc.effect}, so it has no ticks to watch",
                )
            )
    if proc.cast is not None:
        cast = spells.get(proc.cast)
        if cast is None:
            problems.append(Problem(source, f"{path}.cast", _unknown(proc.cast, SPELL_REGISTRY, universe)))
        elif not cast.is_cast or cast.npc_only:
            problems.append(Problem(source, f"{path}.cast", f"{proc.cast} is no spell a player casts"))
        elif cast.max_level < spell.max_level:
            problems.append(
                Problem(
                    source,
                    f"{path}.cast",
                    f"{proc.cast} has {cast.max_level} ranks, fewer than the passive's {spell.max_level}: it is cast at "
                    "the passive's rank",
                )
            )
    if proc.open_window is not None:
        opened = spells.get(proc.open_window)
        if opened is None:
            problems.append(
                Problem(source, f"{path}.open_window", _unknown(proc.open_window, SPELL_REGISTRY, universe))
            )
        elif opened.window is None:
            problems.append(
                Problem(source, f"{path}.open_window", f"{proc.open_window} has no window to open")
            )
    return problems


def _check_proc_damage_over_time(
    source: str, path: str, dot: BaseModel, stacked: dict[str, StacksDef]
) -> list[Problem]:
    """A proc's damage over time (RLM-543: Deep Wounds) keeps its damage in one of our effects with stacks, and lasts a
    whole number of its intervals."""
    stacks = stacked.get(dot.effect)
    if stacks is None:
        return [
            Problem(
                source,
                f"{path}.effect",
                f"{dot.effect} is no effect of content/effects/ with stacks: a damage over time keeps its damage in one",
            )
        ]
    ticks = dot.duration_seconds / stacks.interval_seconds
    if abs(ticks - round(ticks)) > 1e-9:
        return [
            Problem(
                source,
                f"{path}.duration_seconds",
                f"{dot.effect} ticks every {stacks.interval_seconds:g} s, so it lasts a whole number of its intervals, "
                f"and {dot.duration_seconds:g} s is not one",
            )
        ]
    return []


def _check_hit_bonuses(source: str, spell: SpellDef, school: SpellSchoolDef) -> list[Problem]:
    """A hit's extra armor shred needs a school that armor stops (physical), and its spell penetration a school with
    a resistance to ignore (a magic one); either would do nothing otherwise."""
    problems: list[Problem] = []
    for path, effect in spell.all_effects():
        if effect.type != DAMAGE:
            continue
        if effect.armor_shred_percent is not None and school.bypasses_armor:
            problems.append(
                Problem(
                    source,
                    f"{path}.armor_shred_percent",
                    f"{spell.school} hits skip armor, so armor shred does nothing for them",
                )
            )
        if effect.penetration_percent is not None and school.resistance is None:
            problems.append(
                Problem(
                    source,
                    f"{path}.penetration_percent",
                    f"{spell.school} has no resistance for spell penetration to ignore",
                )
            )
    return problems


def _check_melee_requirement(source: str, spell: SpellDef, school: SpellSchoolDef) -> list[Problem]:
    """A player's physical spell that deals damage in melee (a damage effect of its own or of an area, not a
    projectile's) names what it strikes with: a melee weapon in the main hand, or a shield (RLM-499), or the bow or
    crossbow that shoots it (RLM-805). Mobs and bosses cast without it, so their spells need none."""
    if spell.npc_only or school.kind != "physical" or spell.requires:
        return []
    melee = [
        path
        for path, effect in spell.all_effects()
        if effect.type == DAMAGE and not _inside_projectile(spell, path)
    ]
    if not melee:
        return []
    return [
        Problem(
            source,
            "requires",
            f"a player's physical spell that deals damage in melee ({melee[0]}) needs a melee weapon in the main "
            "hand: requires: [melee_weapon] (or [shield] for a shield strike, [ranged_weapon] for a shot), RLM-499",
        )
    ]


def _inside_projectile(spell: SpellDef, path: str) -> bool:
    """Whether the effect at ``path`` is one a projectile runs on the enemy it hits."""
    parts = path.split(".")
    return len(parts) == 4 and spell.effects[int(parts[1])].type == PROJECTILE


def _check_bonus_placeholder(
    source: str, spell: SpellDef, content: Content, universe: IdUniverse
) -> list[Problem]:
    """{bonus} reads the attribute modifier of the first applied status effect: one of ours must have exactly one (the
    game keeps an effect's modifiers unordered), and {bonus_<attribute>} its one modifier on that attribute (by the
    id's path, RLM-543: Battle Shout's attack damage and attack speed). Each must read as a number, in percent for a
    multiplied operation or in the attribute's points (not add_value on one of our shares, which the description could
    not tell from points)."""
    names = [name for name in spell.placeholders() if name == "bonus" or ATTRIBUTE_BONUS.fullmatch(name)]
    if not spell.is_cast or not names:
        return []
    applied = spell.first_effect(APPLY_EFFECT)
    ours = {effect_id(entry.model.id): entry.model for entry in content.effects}
    effect = ours.get(applied.effect)
    if effect is None:
        return []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    problems: list[Problem] = []
    for name in names:
        attribute = ATTRIBUTE_BONUS.fullmatch(name)
        modifiers = (
            effect.modifiers
            if attribute is None
            else [m for m in effect.modifiers if m.attribute.split(":", 1)[1] == attribute.group(1)]
        )
        if len(modifiers) != 1:
            what = "one modifier" if attribute is None else f"one modifier on {attribute.group(1)}"
            problems.append(
                Problem(
                    source,
                    "description",
                    f"{{{name}}} reads {applied.effect}'s {what}, and it has {len(modifiers)}",
                )
            )
            continue
        first = modifiers[0]
        stat = stats.get(first.attribute)
        if first.operation == "add_value" and stat is not None and stat.percent:
            problems.append(
                Problem(
                    source,
                    "description",
                    f"{{{name}}} reads {applied.effect}'s modifier, add_value on the share {first.attribute}: "
                    "give it a multiplied operation or describe the number another way",
                )
            )
    return problems


def _check_kin(source: str, path: str, kin: str, mob_tags: set[str], universe: IdUniverse) -> list[Problem]:
    """An area's kin (RLM-754) are a tag that our mobs fill or another entity type tag that exists (illagers)."""
    if kin in mob_tags or universe.contains_tag(ENTITY_TYPE_REGISTRY, kin):
        return []
    return [
        Problem(source, f"{path}.kin", f"no mob in content/mobs/ is tagged {kin}, nor does such a tag exist")
    ]


def _check_summon(
    source: str, path: str, summon: BaseModel, content: Content, universe: IdUniverse
) -> list[Problem]:
    """A summon (RLM-818) is an entity type that exists and is a mob: one of ours, or one of vanilla's, whose mobs have
    a spawn egg, but for two. A decoy (RLM-822) is no boss's mob, which would bring its bar, arena and rules."""
    entity = summon.entity
    if not universe.contains(ENTITY_TYPE_REGISTRY, entity):
        return [Problem(source, f"{path}.entity", _unknown(entity, ENTITY_TYPE_REGISTRY, universe))]
    ours = {mob_id(entry.model.id): entry.model for entry in content.mobs}
    if summon.decoy and (entity in VANILLA_BOSSES or (entity in ours and ours[entity].archetype == BOSS)):
        return [
            Problem(
                source,
                f"{path}.entity",
                f"{entity} is a boss, and a decoy never is: give the decoy a mob of its own with model.like",
            )
        ]
    if (
        entity in ours
        or entity in _MOBS_WITHOUT_EGG
        or universe.contains(ITEM_REGISTRY, f"{entity}_spawn_egg")
    ):
        return []
    return [Problem(source, f"{path}.entity", f"{entity} is no mob: a spell summons mobs only")]


def _check_spares(source: str, path: str, effect: BaseModel, mob_tags: set[str]) -> list[Problem]:
    """A projectile or a lunge (RLM-935) spares a tag that our mobs fill."""
    if effect.spares is None or effect.spares in mob_tags:
        return []
    known = ", ".join(sorted(mob_tags)) or "none"
    return [
        Problem(source, f"{path}.spares", f"no mob in content/mobs/ is tagged {effect.spares}; tags: {known}")
    ]


def _check_projectile(
    source: str, path: str, projectile: BaseModel, mob_tags: set[str], universe: IdUniverse
) -> list[Problem]:
    """A projectile spares a tag that our mobs fill, and its model and trajectory exist (RLM-639)."""
    problems = _check_spares(source, path, projectile, mob_tags)
    if projectile.model is not None and not universe.contains(SPELL_MODEL_REGISTRY, projectile.model):
        problems.append(
            Problem(source, f"{path}.model", _unknown(projectile.model, SPELL_MODEL_REGISTRY, universe))
        )
    if not universe.contains(SPELL_TRAJECTORY_REGISTRY, projectile.trajectory):
        problems.append(
            Problem(
                source,
                f"{path}.trajectory",
                _unknown(projectile.trajectory, SPELL_TRAJECTORY_REGISTRY, universe),
            )
        )
    return problems


def _check_visuals(source: str, spell: BaseModel, content: Content, universe: IdUniverse) -> list[Problem]:
    """A spell's look exists, and so does an impact sound of its own (RLM-639). Each of its projectiles is drawn by
    something: a model, or its look's trail (RLM-640). Without either it would fly unseen until its burst."""
    visuals = spell.visuals
    if visuals is None:
        return []
    problems: list[Problem] = []
    looks = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spell_looks}
    look = looks.get(visuals.look)
    if look is not None and not look.trail:
        problems += [
            Problem(
                source,
                path,
                f"a projectile without a model is drawn by its look's trail, and {visuals.look} has none: give the "
                "projectile a model or the look a trail",
            )
            for path, effect in spell.all_effects()
            if effect.type == PROJECTILE and effect.model is None
        ]
    if not universe.contains(SPELL_LOOK_REGISTRY, visuals.look):
        problems.append(
            Problem(source, "visuals.look", _unknown(visuals.look, SPELL_LOOK_REGISTRY, universe))
        )
    if visuals.impact_sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, visuals.impact_sound):
        problems.append(
            Problem(
                source, "visuals.impact_sound", _unknown(visuals.impact_sound, SOUND_EVENT_REGISTRY, universe)
            )
        )
    return problems


def player_animations(paths: RepoPaths) -> dict[str, PlayerAnimation]:
    """Our player animations by id (``realmforge:<name>``): the files of the core mod's
    ``assets/realmforge/player_animations/``, each named by its ``name`` field, as Player Animation Library names
    them. A file that cannot be read is left out, so a spell that names it is refused as naming none."""
    found: dict[str, PlayerAnimation] = {}
    folder = paths.mod_resources / "assets" / MOD_ID / PLAYER_ANIMATIONS_DIR
    for file in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            data = json.loads(file.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        emote = data.get("emote") if isinstance(data, dict) else None
        name = data.get("name") if isinstance(data, dict) else None
        if not isinstance(name, str) or not isinstance(emote, dict):
            continue
        begin = _number(emote.get("beginTick"), 0.0)
        end = max(_number(emote.get("endTick"), 0.0), begin + 1)
        stop = _number(emote.get("stopTick"), 0.0)
        loops = emote.get("isLoop") is True and "returnTick" in emote
        # PlayerAnimatorLoader: an animation that plays once lasts to its stopTick, or 3 ticks past its endTick.
        length = end if loops else (stop if stop > end else end + 3)
        found[f"{MOD_ID}:{name}"] = PlayerAnimation(loops, length)
    return found


def _check_player_animations(content: Content, paths: RepoPaths) -> list[Problem]:
    """Every spell's cast names a player animation of ours that fits it, if it names one (RLM-641)."""
    animations = player_animations(paths)
    return [
        problem
        for entry in content.spells
        for problem in _check_player_animation(entry.source, entry.model, animations)
    ]


def _number(value: object, default: float) -> float:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else default


def _check_player_animation(
    source: str, spell: BaseModel, animations: dict[str, PlayerAnimation]
) -> list[Problem]:
    """The player animation a spell's cast names (RLM-641) is one of ours and fits the cast: an instant spell's plays
    once and is over within the half second its caster's melee is blocked, so the arms are down when the block ends;
    a swing's plays once and lasts exactly its ``animation_seconds``, so the blow is seen when it lands (RLM-444); a
    cast time's or a channel's loops, or the arms would drop while the cast still runs."""
    named = getattr(spell.cast, "player_animation", None)
    if named is None:
        return []
    animation = animations.get(named)
    path = "cast.player_animation"
    if animation is None:
        ours = ", ".join(sorted(animations)) or "none"
        return [
            Problem(
                source,
                path,
                f"no player animation {named}: assets/{MOD_ID}/{PLAYER_ANIMATIONS_DIR}/ of the core mod has {ours}",
            )
        ]
    if spell.cast.type == "instant":
        length = "loops" if animation.loops else f"lasts {animation.ticks:g} ticks"
        if spell.cast.animation_seconds is not None:
            swing = round(spell.cast.animation_seconds * TICKS_PER_SECOND)
            if animation.loops or animation.ticks != swing:
                return [
                    Problem(
                        source,
                        path,
                        f"a swing's animation plays once and lasts as long as the swing, {swing} ticks "
                        f"(animation_seconds); {named} {length}",
                    )
                ]
        elif animation.loops or animation.ticks > INSTANT_ANIMATION_TICKS:
            return [
                Problem(
                    source,
                    path,
                    f"an instant spell's animation plays once and is over within {INSTANT_ANIMATION_TICKS} ticks, "
                    f"the time its caster's melee is blocked; {named} {length}",
                )
            ]
    elif not animation.loops:
        return [
            Problem(
                source,
                path,
                f"a {spell.cast.type} animation loops for as long as the cast runs; {named} plays once (isLoop "
                "with a returnTick makes it loop)",
            )
        ]
    return []


def _check_spell_looks(content: Content, universe: IdUniverse) -> list[Problem]:
    """A look's trail, burst, swirl and swing are particles of ours (content/particles/): only those carry a colour,
    which a look gives each spawn. Its swirl and its swing keep to the particle budget: each emitter's rate times its
    particle's longest life, summed, is at most 80 alive per caster for a swirl and 30 for a swing. Its impact sound
    exists."""
    problems: list[Problem] = []
    ours = {f"{MOD_ID}:{entry.model.id}" for entry in content.particles}
    longest = {f"{MOD_ID}:{entry.model.id}": entry.model.lifetime_ticks[1] for entry in content.particles}
    for entry in content.spell_looks:
        look = entry.model
        for name, most in (("swirl", MAX_SWIRL_ALIVE), ("swing", MAX_SWING_ALIVE)):
            emitters = getattr(look, name)
            alive = sum(emitter.per_tick * longest.get(emitter.particle, 0) for emitter in emitters)
            if alive > most:
                rates = ", ".join(
                    f"{emitter.per_tick:g} a tick of {emitter.particle} "
                    f"(up to {longest.get(emitter.particle, 0)} ticks)"
                    for emitter in emitters
                )
                problems.append(
                    Problem(
                        entry.source,
                        name,
                        f"{rates} keeps about {alive:g} alive per caster, more than {most}: lower a rate or "
                        "use a shorter-lived particle",
                    )
                )
        for name in ("trail", "burst", "swirl", "swing"):
            for index, emitter in enumerate(getattr(look, name)):
                if emitter.particle in ours:
                    continue
                message = f"{emitter.particle} is not one of our particles (content/particles/)"
                close = difflib.get_close_matches(emitter.particle, ours, n=3)
                if close:
                    message += f" (did you mean: {', '.join(close)}?)"
                problems.append(Problem(entry.source, f"{name}.{index}.particle", message))
        if look.impact_sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, look.impact_sound):
            problems.append(
                Problem(
                    entry.source, "impact_sound", _unknown(look.impact_sound, SOUND_EVENT_REGISTRY, universe)
                )
            )
    return problems


def _check_cone(source: str, path: str, cone: BaseModel, universe: IdUniverse) -> list[Problem]:
    """A cone's sound and particle block exist (RLM-542)."""
    problems: list[Problem] = []
    if cone.sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, cone.sound):
        problems.append(
            Problem(source, f"{path}.sound", _unknown(cone.sound, SOUND_EVENT_REGISTRY, universe))
        )
    if cone.particles is not None and not universe.contains(BLOCK_REGISTRY, cone.particles):
        problems.append(
            Problem(source, f"{path}.particles", _unknown(cone.particles, BLOCK_REGISTRY, universe))
        )
    return problems


# The text group of entity type names, entity.realmforge.<name>, which content/mobs/ shares.
ENTITY_TEXT_GROUP = "entity"

# The targeting types a mob's AI casts with: at its target, or at a player it picks itself (architecture 11.2).
MOB_SPELL_TARGETING = (ENEMY, CURRENT_TARGET, RANDOM_PLAYER, FARTHEST_PLAYER)


def _helps_kin(spell: SpellDef) -> bool:
    """Whether the spell is an area round its caster that helps its kin (RLM-754: Stone Ward), and nothing else."""
    return (
        spell.targeting.type == SELF
        and bool(spell.effects)
        and all(effect.type == AREA and effect.kin is not None for effect in spell.effects)
    )


# A melee spell's reach (``melee: true``, RLM-399) when no caster is at hand: vanilla's default melee reach, a mob's.
DEFAULT_MELEE_REACH = 3.0


def _reach(targeting: object) -> float:
    """How far a mob's spell of ``targeting`` reaches: its range, or a melee spell's default melee reach."""
    reach = getattr(targeting, "range", None)
    return DEFAULT_MELEE_REACH if reach is None else reach


# The targeting types a melee mob casts its abilities with (RLM-931): at its target, at the spot its target stands on,
# or on itself.
ABILITY_TARGETING = (CURRENT_TARGET, GROUND_POINT, SELF)


def _unfit_ability(spell_id: str, spell: SpellDef) -> str | None:
    """Why a melee mob cannot cast ``spell`` as an ability, or None when it can."""
    if spell.is_passive:
        return f"{spell_id} is passive: a mob casts it, and a passive is never cast"
    if spell.is_aura:
        return f"{spell_id} is an aura: a mob casts it, and only a player turns an aura on (RLM-595)"
    if not spell.npc_only:
        return f"{spell_id} is a player's spell: a mob's ability is npc_only: true"
    if spell.targeting.type not in ABILITY_TARGETING:
        return f"{spell_id} targets {spell.targeting.type}; a melee mob casts with {', '.join(ABILITY_TARGETING)}"
    return None


# The cast animations each rig of a custom mob's model has (RLM-933), its default first: what it plays for a spell that
# names none (CustomMobSpec.Rig).
CAST_ANIMATIONS = {BIPED: ("raise", "slam"), QUADRUPED: ("crouch", "curl")}


def _rig(mob: MobDef, mobs: dict[str, MobDef]) -> str:
    """The rig of the model ``mob`` has: its own, or that of the mob it looks like."""
    return mobs.get(mob.model.like or "", mob).model.rig


def _wrong_animation(spell_id: str, spell: SpellDef, rig: str) -> str | None:
    """Why a mob of ``rig`` cannot move as ``spell`` says while it casts, or None when it can."""
    animation = getattr(spell.cast, "animation", None)
    if animation is None or animation in CAST_ANIMATIONS[rig]:
        return None
    return (
        f"{spell_id} is cast with the animation {animation}, which the model of a {rig} does not have: it has "
        f"{' and '.join(CAST_ANIMATIONS[rig])}"
    )


def _check_abilities(
    entry: Entry[MobDef], spells: dict[str, SpellDef], rig: str, universe: IdUniverse
) -> list[Problem]:
    """A melee mob's abilities (RLM-931) are npc_only spells that exist, are cast and that it can aim, with an
    animation its ``rig`` has, each with a range window that is not empty and that ends where the spell's reach does at the latest."""
    problems: list[Problem] = []
    for n, ability in enumerate(melee_of(entry.model).abilities):
        path = f"melee.abilities.{n}"
        spell = spells.get(ability.spell)
        if spell is None:
            unknown = _unknown(ability.spell, SPELL_REGISTRY, universe)
            problems.append(Problem(entry.source, f"{path}.spell", unknown))
            continue
        unfit = _unfit_ability(ability.spell, spell) or _wrong_animation(ability.spell, spell, rig)
        if unfit is not None:
            problems.append(Problem(entry.source, f"{path}.spell", unfit))
            continue
        reach = target_reach(spell)
        longest = ability.max_range if ability.max_range is not None else reach
        if longest is None:
            problems.append(
                Problem(
                    entry.source,
                    f"{path}.max_range",
                    f"{ability.spell} acts on the mob itself and reaches no target: name the max_range within which "
                    "the mob casts it",
                )
            )
            continue
        if reach is not None and longest > reach:
            problems.append(
                Problem(
                    entry.source,
                    f"{path}.max_range",
                    f"max_range {longest:g} is farther than {ability.spell} reaches ({reach:g} blocks)",
                )
            )
        if ability.min_range >= longest:
            problems.append(
                Problem(
                    entry.source,
                    f"{path}.min_range",
                    f"min_range {ability.min_range:g} is not below max_range {longest:g}: the mob would never cast "
                    f"{ability.spell}",
                )
            )
    return problems


def _wrong_look(mob: MobDef, like: str, other: MobDef | None) -> str | None:
    """Why ``mob`` cannot look like the mob ``like``, which is ``other``, or None when it can."""
    if other is None:
        return f"{like} is no mob of content/mobs/: a mob looks like another custom mob"
    if other.archetype == SLIME:
        return f"{like} is a slime, whose look only a slime can have"
    if other.model.like is not None:
        return f"{like} looks like {other.model.like} itself: name a mob with a look of its own"
    if mob.size != other.size:
        return (
            f"{like} is {other.size.width:g} x {other.size.height:g} blocks, and this mob {mob.size.width:g} x "
            f"{mob.size.height:g}: a mob is as large as the one it looks like"
        )
    variants, others = ([variant.id for variant in each.variants] for each in (mob, other))
    if sorted(variants) != sorted(others):
        return f"{like} has the variants {', '.join(others) or 'none'}: this mob needs the same, for their textures"
    return None


def _check_mobs(content: Content, universe: IdUniverse) -> list[Problem]:
    """A mob's loot (its own and its variants') names items that exist and are worth having (no trash loot, principle
    10), its sounds and death particles exist, and a caster's spells exist, target an enemy and reach farther than one
    step of its kiting, or help its kin round it (RLM-754), a melee mob's abilities are spells it can cast within their
    range windows (RLM-931), and the effect it enrages with exists. Its spells' animations are its rig's (RLM-933). A mob looks like
    another that exists and has a look of its own, of the same size and variants (RLM-822)."""
    problems: list[Problem] = []
    spells = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spells}
    # content/texts/entity.yaml names the hand-written entity types (the spell entities) with the same keys.
    entity_texts = {
        name for entry in content.texts if entry.model.id == ENTITY_TEXT_GROUP for name in entry.model.texts
    }
    mobs = {mob_id(entry.model.id): entry.model for entry in content.mobs}
    for entry in content.mobs:
        mob = entry.model
        if mob.model.like is not None:
            wrong = _wrong_look(mob, mob.model.like, mobs.get(mob.model.like))
            if wrong is not None:
                problems.append(Problem(entry.source, "model.like", wrong))
        if mob.id in entity_texts:
            problems.append(
                Problem(
                    entry.source,
                    "id",
                    f"content/texts/{ENTITY_TEXT_GROUP}.yaml already names an entity type {mob.id}: both would be "
                    f"{mob_description_id(mob.id)}",
                )
            )
        drops = [(f"loot.{n}", drop) for n, drop in enumerate(mob.loot)] + [
            (f"variants.{v}.loot.{n}", drop)
            for v, variant in enumerate(mob.variants)
            for n, drop in enumerate(variant.loot)
        ]
        for path, drop in drops:
            if not universe.contains(ITEM_REGISTRY, drop.item):
                problems.append(
                    Problem(entry.source, f"{path}.item", _unknown(drop.item, ITEM_REGISTRY, universe))
                )
            elif drop.item in TRASH_LOOT:
                problems.append(
                    Problem(
                        entry.source,
                        f"{path}.item",
                        f"{drop.item} is trash loot: every drop is worth having (vision); drop something useful",
                    )
                )
        for name, sound in mob.sounds.model_dump().items():
            if sound not in (None, "silent") and not universe.contains(SOUND_EVENT_REGISTRY, sound):
                problems.append(
                    Problem(entry.source, f"sounds.{name}", _unknown(sound, SOUND_EVENT_REGISTRY, universe))
                )
        for n, tag in enumerate(mob.tags):
            if tag.startswith("minecraft:"):
                if not universe.contains_tag(ENTITY_TYPE_REGISTRY, tag):
                    problems.append(
                        Problem(entry.source, f"tags.{n}", f"{tag} is no entity type tag of vanilla's")
                    )
            elif not tag.startswith(f"{MOD_ID}:"):
                problems.append(
                    Problem(
                        entry.source,
                        f"tags.{n}",
                        f"{tag}: a mob joins our own entity type tags ({MOD_ID}:) or vanilla's (minecraft:)",
                    )
                )
        if mob.death_particles is not None and not universe.contains(BLOCK_REGISTRY, mob.death_particles):
            problems.append(
                Problem(
                    entry.source, "death_particles", _unknown(mob.death_particles, BLOCK_REGISTRY, universe)
                )
            )
        if mob.enrage is not None and not universe.contains(MOB_EFFECT_REGISTRY, mob.enrage.effect):
            problems.append(
                Problem(
                    entry.source, "enrage.effect", _unknown(mob.enrage.effect, MOB_EFFECT_REGISTRY, universe)
                )
            )
        rig = _rig(mob, mobs)
        if mob.lurk is not None:
            if rig != QUADRUPED:
                problems.append(
                    Problem(
                        entry.source,
                        "idle",
                        f"a mob that lurks lies curled up, and only the model of a {QUADRUPED} can: the rig is {rig}",
                    )
                )
            sound = mob.lurk.wake_sound
            if sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, sound):
                problems.append(
                    Problem(entry.source, "lurk.wake_sound", _unknown(sound, SOUND_EVENT_REGISTRY, universe))
                )
        problems += _check_abilities(entry, spells, rig, universe)
        if mob.caster is None:
            continue
        cast = [spells[spell_id] for spell_id in mob.caster.spells if spell_id in spells]
        if cast and all(_helps_kin(spell) for spell in cast):
            problems.append(
                Problem(
                    entry.source,
                    "caster.spells",
                    "every spell helps its kin: a caster needs one that targets an enemy, whose range it fights at",
                )
            )
        for n, spell_id in enumerate(mob.caster.spells):
            path = f"caster.spells.{n}"
            spell = spells.get(spell_id)
            if spell is None:
                problems.append(Problem(entry.source, path, _unknown(spell_id, SPELL_REGISTRY, universe)))
                continue
            wrong = _wrong_animation(spell_id, spell, rig)
            if wrong is not None:
                problems.append(Problem(entry.source, path, wrong))
            if _helps_kin(spell):
                continue
            if spell.targeting.type not in MOB_SPELL_TARGETING:
                problems.append(
                    Problem(
                        entry.source,
                        path,
                        f"{spell_id} targets {spell.targeting.type}; a mob casts at an enemy: "
                        f"{', '.join(MOB_SPELL_TARGETING)}, or helps its kin with an area round itself",
                    )
                )
            elif mob.caster.kiting is not None and _reach(spell.targeting) <= mob.caster.kiting.step_blocks:
                problems.append(
                    Problem(
                        entry.source,
                        path,
                        f"{spell_id} reaches {_reach(spell.targeting):g} blocks, no farther than one "
                        f"{mob.caster.kiting.step_blocks:g}-block step of its kiting, so a step could never keep its "
                        "target in range",
                    )
                )
    return problems


# The targeting types a boss casts its phases' spells with: at its target or a player it picks, at a point or along
# a direction aimed at its target, or on itself (architecture 14.3). An ally spell has no ally to find.
BOSS_SPELL_TARGETING = (SELF, ENEMY, CURRENT_TARGET, RANDOM_PLAYER, FARTHEST_PLAYER, GROUND_POINT, DIRECTION)


def _check_bosses(content: Content, universe: IdUniverse) -> list[Problem]:
    """A boss runs on a mob of archetype boss, one boss per such mob and every such mob a boss's, and its phases cast
    spells that exist, that are active, that a boss can aim and whose animation its rig has (architecture 14.3)."""
    problems: list[Problem] = []
    spells = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spells}
    mobs = {mob_id(entry.model.id): entry.model for entry in content.mobs}
    bodies: dict[str, str] = {}
    for entry in content.bosses:
        boss = entry.model
        mob = mobs.get(boss.entity)
        if mob is None:
            problems.append(
                Problem(
                    entry.source,
                    "entity",
                    f"{boss.entity} is no mob of content/mobs/: a boss runs on a mob of archetype {BOSS}",
                )
            )
        elif mob.archetype != BOSS:
            problems.append(
                Problem(
                    entry.source,
                    "entity",
                    f"{boss.entity} is a {mob.archetype} mob: a boss runs on a mob of archetype {BOSS}",
                )
            )
        elif boss.entity in bodies:
            problems.append(
                Problem(entry.source, "entity", f"{boss.entity} is already the body of {bodies[boss.entity]}")
            )
        else:
            bodies[boss.entity] = entry.source
        sound = boss.phase_change_sound
        if sound is not None and not universe.contains(SOUND_EVENT_REGISTRY, sound):
            problems.append(
                Problem(entry.source, "phase_change_sound", _unknown(sound, SOUND_EVENT_REGISTRY, universe))
            )
        for n, immune in enumerate(boss.immune_to):
            unknown = _unknown_effect_or_tag(immune, universe)
            if unknown is not None:
                problems.append(Problem(entry.source, f"immune_to.{n}", unknown))
        repeated = sorted({immune for immune in boss.immune_to if boss.immune_to.count(immune) > 1})
        if repeated:
            problems.append(Problem(entry.source, "immune_to", f"named twice: {', '.join(repeated)}"))
        for p, phase in enumerate(boss.phases):
            casts = [(f"phases.{p}.on_enter.{n}", spell) for n, spell in enumerate(phase.on_enter)] + [
                (f"phases.{p}.abilities.{n}.spell", ability.spell)
                for n, ability in enumerate(phase.abilities)
            ]
            for path, spell_id in casts:
                spell = spells.get(spell_id)
                if spell is None:
                    problems.append(Problem(entry.source, path, _unknown(spell_id, SPELL_REGISTRY, universe)))
                elif spell.is_passive:
                    problems.append(
                        Problem(
                            entry.source,
                            path,
                            f"{spell_id} is passive: a boss casts it, and a passive is never cast",
                        )
                    )
                elif spell.is_aura:
                    problems.append(
                        Problem(
                            entry.source,
                            path,
                            f"{spell_id} is an aura: a boss casts it, and only a player turns an aura on (RLM-595)",
                        )
                    )
                elif spell.targeting.type not in BOSS_SPELL_TARGETING:
                    problems.append(
                        Problem(
                            entry.source,
                            path,
                            f"{spell_id} targets {spell.targeting.type}; a boss casts with "
                            f"{', '.join(BOSS_SPELL_TARGETING)}",
                        )
                    )
                elif mob is not None:
                    wrong = _wrong_animation(spell_id, spell, _rig(mob, mobs))
                    if wrong is not None:
                        problems.append(Problem(entry.source, path, wrong))
    for entry in content.mobs:
        mob = entry.model
        if mob.archetype == BOSS and mob_id(mob.id) not in bodies:
            problems.append(
                Problem(
                    entry.source,
                    "archetype",
                    f"no boss in content/bosses/ runs on {mob_id(mob.id)}: a boss's body needs its fight",
                )
            )
    return problems


def _check_sounds(content: Content, universe: IdUniverse) -> list[Problem]:
    """An event plays vanilla sound events that exist, never one of ours: a reference to one of ours could loop. Our
    own files are checked against art/sounds/ (``sound/art.py``)."""
    problems: list[Problem] = []
    for entry in content.sounds:
        for name, event in entry.model.events.items():
            for n, ref in enumerate(event.sounds):
                path = f"events.{name}.sounds.{n}.event"
                if ref.event is None:
                    continue
                if not ref.event.startswith("minecraft:"):
                    problems.append(
                        Problem(
                            entry.source,
                            path,
                            f"{ref.event}: an event plays vanilla sound events (minecraft:)",
                        )
                    )
                elif not universe.contains(SOUND_EVENT_REGISTRY, ref.event):
                    problems.append(
                        Problem(entry.source, path, _unknown(ref.event, SOUND_EVENT_REGISTRY, universe))
                    )
    return problems


def _check_inner_effects(
    source: str,
    path: str,
    effect: BaseModel,
    spell: SpellDef,
    universe: IdUniverse,
    effects: dict[str, PeriodicDef],
) -> list[Problem]:
    """The effects a projectile runs on the enemy it hits, an area on the enemies or allies inside it, or a lunge on
    those it reaches and on its caster, fit them as the spell's targeting would."""
    if effect.type == PROJECTILE:
        reached, what = ENEMY, "the enemy a projectile hits"
    elif effect.type == AREA:
        reached, what = (
            (ENEMY, "an area's enemies") if effect.affects == "enemies" else (ALLY, "an area's allies")
        )
    elif effect.type == MELEE:
        reached, what = ENEMY, "the enemies in a melee shape"
    elif effect.type == CONE:
        reached, what = ENEMY, "the enemies in a cone"
    elif effect.type == CHARGE:
        reached, what = ENEMY, "the enemies round a charge's landing"
    elif effect.type == LUNGE:
        reached, what = ENEMY, "the enemies a lunge reaches"
    else:
        return []
    problems: list[Problem] = []
    for within, inner, whom in inner_effects(effect):
        inner_path = f"{path}.{within}"
        problems += _check_effect(source, inner_path, inner, spell, universe, effects)
        target, described = (SELF, "the caster itself") if whom == "caster" else (reached, what)
        if target not in _EFFECT_TARGETING[inner.type]:
            problems.append(Problem(source, f"{inner_path}.type", f"{inner.type} cannot act on {described}"))
    return problems


def _check_effect(
    source: str,
    path: str,
    effect: BaseModel,
    spell: SpellDef,
    universe: IdUniverse,
    effects: dict[str, PeriodicDef],
) -> list[Problem]:
    """An effect's share of attack damage fits what the spell scales with, and its status effect exists; a status
    effect a spell applies is not an instant one, and one of ours with damage or healing over time lasts a whole
    number of its intervals (``effects``: our periodic effects by id)."""
    problems: list[Problem] = []
    percent = getattr(effect, "attack_damage_percent", None)
    if spell.scales_with == "spell_power" and percent is not None:
        problems.append(
            Problem(
                source,
                f"{path}.attack_damage_percent",
                "the spell scales with spell_power, so attack damage adds nothing to it",
            )
        )
    if spell.scales_with == "attack_damage" and getattr(effect, "spell_power_percent", None) is not None:
        problems.append(
            Problem(
                source,
                f"{path}.spell_power_percent",
                "the spell scales with attack_damage, so spell power adds nothing to it",
            )
        )
    if spell.scales_with == "attack_damage" and effect.type == DAMAGE and percent is None:
        problems.append(
            Problem(
                source,
                f"{path}.attack_damage_percent",
                "the spell scales with attack_damage: name the share of attack damage its damage adds",
            )
        )
    status = getattr(effect, "effect", None)
    periodic = effects.get(status) if effect.type == APPLY_EFFECT else None
    if periodic is not None:
        for field in ("duration_seconds", "duration_per_level_seconds"):
            seconds = getattr(effect, field)
            if seconds is None:
                continue
            ticks = seconds / periodic.interval_seconds
            if abs(ticks - round(ticks)) > 1e-9:
                problems.append(
                    Problem(
                        source,
                        f"{path}.{field}",
                        f"{status} ticks every {periodic.interval_seconds:g} s, so it lasts a whole number of its "
                        f"intervals at every level, and {field} {seconds:g} s is not one",
                    )
                )
    if status is not None and not universe.contains(MOB_EFFECT_REGISTRY, status):
        problems.append(Problem(source, f"{path}.effect", _unknown(status, MOB_EFFECT_REGISTRY, universe)))
    elif effect.type == APPLY_EFFECT and status in INSTANT_MOB_EFFECTS:
        problems.append(
            Problem(
                source,
                f"{path}.effect",
                f"{status} is instant and would apply on every tick of its duration: {INSTANT_MOB_EFFECTS[status]}",
            )
        )
    return problems


def _check_characters(content: Content, universe: IdUniverse) -> list[Problem]:
    """Races name classes that exist, and every class is open to some race, or no player could take it. Modifiers
    name attributes that exist, in their unit as for stat rules (architecture 8.3), and add their percents to the
    base (architecture 8.2); kit items exist, and every kit holds the starting bread. A race's racial spell and a
    specialization's spells are players' spells; a racial spell is free, as a race spans classes of different resources,
    and a tree's spells cost the class's own resource; more than 4 x N active ones by the end of chapter N (decision D4)
    only warn. A racial passive names an item tag that exists, and its modifiers add their percents to the base too."""
    problems: list[Problem] = []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    spells = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spells}
    class_registry = f"{MOD_ID}:class"
    taken: set[str] = set()
    for entry in content.races:
        for n, class_id in enumerate(entry.model.classes):
            taken.add(class_id)
            if not universe.contains(class_registry, class_id):
                problems.append(
                    Problem(entry.source, f"classes.{n}", _unknown(class_id, class_registry, universe))
                )
        problems += _check_racials(entry, spells, stats, universe)
    for entry in (*content.races, *content.classes):
        for n, modifier in enumerate(entry.model.modifiers):
            problems += _check_adds_percents(entry.source, f"modifiers.{n}", modifier.operation)
            problems += _check_modifier(entry.source, f"modifiers.{n}", modifier, stats, universe)
    for entry in content.classes:
        problems += _check_class_spells(entry, spells, content)
    bread, bread_count = STARTING_BREAD
    for entry in content.classes:
        class_id = f"{MOD_ID}:{entry.model.id}"
        kit_bread = sum(item.count for item in entry.model.starting_kit if item.item == bread)
        if kit_bread != bread_count:
            problems.append(
                Problem(
                    entry.source,
                    "starting_kit",
                    f"every class starts with {bread} x{bread_count} (Matěj, 2026-10-14); this kit has {kit_bread}",
                )
            )
        if class_id not in taken:
            problems.append(
                Problem(
                    entry.source, "id", f"no race lists {class_id} in its classes, so no player can take it"
                )
            )
        for n, kit_item in enumerate(entry.model.starting_kit):
            if not universe.contains(ITEM_REGISTRY, kit_item.item):
                problems.append(
                    Problem(
                        entry.source,
                        f"starting_kit.{n}.item",
                        _unknown(kit_item.item, ITEM_REGISTRY, universe),
                    )
                )
    return problems


def _check_adds_percents(source: str, path: str, operation: str) -> list[Problem]:
    """A stat bonus (a stat rule's, a race's, a class's, gear's) adds its percents to the base: every value is
    ``(default + flat) * (1 + sum of percents)`` (Matěj, RLM-170, architecture 8.2), so no bonus multiplies the
    total on its own. Status effects may (a slow, a boss phase's Cracked Stone)."""
    if operation != "add_multiplied_total":
        return []
    return [
        Problem(
            source,
            f"{path}.operation",
            "stat bonuses add their percents, (default + flat) * (1 + sum of percents): use add_multiplied_base, "
            "not add_multiplied_total (architecture 8.2)",
        )
    ]


def _check_racials(
    entry: Entry, spells: dict[str, SpellDef], stats: dict[str, StatDef], universe: IdUniverse
) -> list[Problem]:
    """A race's racial spell is one of our player spells, free and never passive; its racial passive names an item tag
    that exists and attributes that exist, and its {bonus} reads as a number."""
    problems: list[Problem] = []
    race = entry.model
    if race.racial_spell is not None:
        spell = spells.get(race.racial_spell)
        if spell is None:
            problems.append(
                Problem(entry.source, "racial_spell", _unknown(race.racial_spell, SPELL_REGISTRY, universe))
            )
        elif spell.npc_only:
            problems.append(
                Problem(entry.source, "racial_spell", f"{race.racial_spell} is a mob's spell (npc_only)")
            )
        elif spell.is_passive:
            problems.append(
                Problem(
                    entry.source,
                    "racial_spell",
                    f"{race.racial_spell} is passive: the racial slot casts its spell, and a passive is never cast",
                )
            )
        elif spell.cost is not None:
            problems.append(
                Problem(
                    entry.source,
                    "racial_spell",
                    f"{race.racial_spell} costs {spell.cost.resource}: a racial spell is free, as the race's classes "
                    "use different resources",
                )
            )
    passive = race.racial_passive
    if passive is None:
        return problems
    if not universe.contains_tag(ITEM_REGISTRY, passive.weapons):
        problems.append(
            Problem(entry.source, "racial_passive.weapons", f"unknown item tag {passive.weapons!r}")
        )
    for n, modifier in enumerate(passive.modifiers):
        path = f"racial_passive.modifiers.{n}"
        problems += _check_modifier(entry.source, path, modifier, stats, universe)
        problems += _check_adds_percents(entry.source, path, modifier.operation)
    first = passive.modifiers[0]
    stat = stats.get(first.attribute)
    for field, text in passive.texts():
        if "{bonus}" in text.en_us and first.operation == "add_value" and stat is not None and stat.percent:
            problems.append(
                Problem(
                    entry.source,
                    f"racial_passive.{field}",
                    f"{{bonus}} reads the first modifier, add_value on the share {first.attribute}: give it a "
                    "multiplied operation or describe the number another way",
                )
            )
    return problems


def _check_class_spells(entry: Entry, spells: dict[str, SpellDef], content: Content) -> list[Problem]:
    """A specialization's tree holds our player spells that cost the class's resource (or nothing), its free first
    spell is an active one, and every row can open: the rows above it hold at least the points it needs, less the free
    first rank (Matěj, 2026-11-04, RLM-631). A warning, never an error, says when the points of the last level of
    chapter N open more than 4 x N active spells: decision D4 is only a rough guide, and the tree's shape is the real one
    (Matěj, 2026-11-04, RLM-627; chapter 1's 9 points open rows 1 and 2, whose guide is 4 spells, chapter 2's 17 open
    rows 1 to 4, whose guide is eight; passive spells are never on the bar, so they do not count: Matěj, 2026-10-30,
    RLM-333, "rows 1-2 hold 4 actives, within D4's 4 x N spells for chapter 1")."""
    problems: list[Problem] = []
    player_class = entry.model
    for s, specialization in enumerate(player_class.specializations):
        where = f"specializations.{s}"
        if specialization.icon not in spells:
            problems.append(
                Problem(
                    entry.source,
                    f"{where}.icon",
                    f"{specialization.icon} is not a spell of content/spells/",
                )
            )
        for n, taught in enumerate(specialization.spells):
            spell = spells.get(taught.spell)
            location = f"{where}.spells.{n}.spell"
            if spell is None:
                problems.append(
                    Problem(entry.source, location, f"{taught.spell} is not a spell of content/spells/")
                )
            elif spell.npc_only:
                problems.append(
                    Problem(entry.source, location, f"{taught.spell} is a mob's spell (npc_only)")
                )
            elif spell.cost is not None and spell.cost.resource != player_class.resource:
                problems.append(
                    Problem(
                        entry.source,
                        location,
                        f"{taught.spell} costs {spell.cost.resource}, and the class's resource is "
                        f"{player_class.resource}",
                    )
                )
            else:
                gained = spell.first_effect(GAIN_RESOURCE)
                if gained is not None and gained.resource != player_class.resource:
                    problems.append(
                        Problem(
                            entry.source,
                            location,
                            f"{taught.spell} gives {gained.resource}, and the class's resource is "
                            f"{player_class.resource}",
                        )
                    )
        first = spells.get(specialization.first_spell or "")
        if first is not None and first.is_passive:
            problems.append(
                Problem(
                    entry.source,
                    f"{where}.first_spell",
                    f"{specialization.first_spell} is passive: a class starts with a spell it can cast (decision D4)",
                )
            )
        problems += _check_tree_rows(entry, where, specialization, spells)
        for chapter in sorted((entry.model for entry in content.chapters), key=lambda chapter: chapter.order):
            points = chapter.level_cap - 1
            rows = open_rows(points)
            known = sum(
                1
                for taught in specialization.spells
                if taught.row <= rows and not (taught.spell in spells and spells[taught.spell].is_passive)
            )
            guide = 4 * chapter.order
            if known > guide:
                problems.append(
                    Problem(
                        entry.source,
                        f"{where}.spells",
                        f"{known} active spells by level {chapter.level_cap}, the end of chapter {chapter.order}, "
                        f"whose {points} points open rows 1 to {rows}; the rough guide is {guide} (decision D4: "
                        "4 x N, a guide and no limit, Matěj, 2026-11-04)",
                        warning=True,
                    )
                )
    return problems


def _check_tree_rows(
    entry: Entry, where: str, specialization: SpecializationDef, spells: dict[str, SpellDef]
) -> list[Problem]:
    """Every row of a tree can open: the rows above it hold at least the points it needs, counted by their spells'
    highest ranks less the first spell's free rank (Matěj, 2026-11-04, RLM-631: "the rows above a row must hold at
    least its threshold in ranks, or the row can never open"). A spell that does not exist counts no rank; its own
    problem says so."""
    problems: list[Problem] = []
    ranks = specialization.row_ranks({spell: definition.max_level for spell, definition in spells.items()})
    for row in sorted(ranks):
        needed = row_points(row)
        above = sum(count for earlier, count in ranks.items() if earlier < row)
        spendable = max(0, above - 1) if specialization.first_spell is not None else above
        if spendable < needed:
            problems.append(
                Problem(
                    entry.source,
                    f"{where}.spells",
                    f"row {row} opens after {needed} points spent in the tree, and the rows above it hold only "
                    f"{spendable} ranks to spend (the first spell's free rank aside), so it never opens",
                )
            )
    return problems


def _check_modifier(
    source: str, path: str, modifier: CharacterModifierDef, stats: dict[str, StatDef], universe: IdUniverse
) -> list[Problem]:
    """A race's, class's or status effect's attribute modifier names an attribute that exists, in its unit as for
    stat rules (architecture 8.3): add_value on one of our shares takes amount_percent, on points amount."""
    if not universe.contains(ATTRIBUTE_REGISTRY, modifier.attribute):
        return [
            Problem(source, f"{path}.attribute", _unknown(modifier.attribute, ATTRIBUTE_REGISTRY, universe))
        ]
    target = stats.get(modifier.attribute)
    if modifier.operation != "add_value" or target is None:
        return []
    if target.percent and not modifier.is_percent:
        return [
            Problem(
                source,
                f"{path}.amount",
                f"{modifier.attribute} is a share: write the amount as amount_percent",
            )
        ]
    if not target.percent and modifier.is_percent:
        return [
            Problem(
                source,
                f"{path}.amount_percent",
                f"{modifier.attribute} counts points: add_value takes amount, not amount_percent",
            )
        ]
    return []


def _check_text_groups(content: Content) -> list[Problem]:
    """Text groups must not reuse another type's key prefix, and their Java constants must be unique."""
    problems: list[Problem] = []
    constants: dict[str, str] = {}
    for entry in content.texts:
        group = entry.model.id
        if group in RESERVED_TEXT_GROUPS:
            problems.append(
                Problem(
                    entry.source,
                    "id",
                    f"{group!r} is the translation key prefix of {RESERVED_TEXT_GROUPS[group]}; "
                    "name the group after what the texts are (key, message, ...)",
                )
            )
        for name in entry.model.texts:
            constant = text_constant(group, name)
            if constant in constants:
                problems.append(
                    Problem(
                        entry.source,
                        f"texts.{name}",
                        f"Java constant {constant} is also generated for {constants[constant]}",
                    )
                )
            constants.setdefault(constant, f"{entry.source} (texts.{name})")
    return problems


def _check_worldgen_references(content: Content, universe: IdUniverse) -> list[Problem]:
    """The references Python can check cheaply; the game decodes the rest when a world loads."""
    problems: list[Problem] = []

    def check(file: WorldgenFile, path: str, value: object, registry: str) -> None:
        # Anything but an id is an inline definition or a tag, which the game reads.
        if not isinstance(value, str) or value.startswith("#"):
            return
        value = value if ":" in value else f"minecraft:{value}"
        if value not in OWN_TYPES.get(registry, ()) and not universe.contains(registry, value):
            problems.append(Problem(file.source, path, _unknown(value, registry, universe)))

    for file in content.worldgen:
        data = file.data
        if file.directory == "dimension":
            if data.get("type") is None:
                problems.append(
                    Problem(file.source, "type", "a dimension needs a type (a dimension_type id)")
                )
            check(file, "type", data.get("type"), DIMENSION_TYPE_REGISTRY)
        elif file.directory == "configured_feature":
            check(file, "type", data.get("type"), "minecraft:worldgen/feature")
            if data.get("type") == "realmforge:floor_outcrop":
                config = data.get("config")
                stones = config.get("stones") if isinstance(config, dict) else None
                for n, stone in enumerate(stones if isinstance(stones, list) else [stones]):
                    check(file, f"config.stones.{n}", stone, BLOCK_REGISTRY)
            if data.get("type") == "realmforge:match_pebbles":
                config = data.get("config")
                pairs = config.get("pebbles") if isinstance(config, dict) else None
                for stone, pebbles in (pairs if isinstance(pairs, dict) else {}).items():
                    check(file, "config.pebbles", stone, BLOCK_REGISTRY)
                    check(file, f"config.pebbles.{stone}", pebbles, BLOCK_REGISTRY)
        elif file.directory == "placed_feature":
            check(file, "feature", data.get("feature"), WORLDGEN_REGISTRIES["configured_feature"])
        elif file.directory == "biome":
            steps = data.get("features")
            for n, step in enumerate(steps if isinstance(steps, list) else []):
                for m, feature in enumerate(step if isinstance(step, list) else [step]):
                    check(file, f"features.{n}.{m}", feature, WORLDGEN_REGISTRIES["placed_feature"])
        elif file.directory in ("density_function", "noise_settings"):
            root = "noise_router" if file.directory == "noise_settings" else ""
            for path, function in _density_functions(data.get(root) if root else data, root):
                prefix = f"{path}." if path else ""
                check(file, f"{prefix}type", function.get("type"), "minecraft:worldgen/density_function_type")
                check(file, f"{prefix}noise", function.get("noise"), WORLDGEN_REGISTRIES["noise"])
    return problems


def _density_functions(value: object, path: str) -> Iterator[tuple[str, dict[str, object]]]:
    """Every density function written out in ``value``, with its path: an object with a ``type``."""
    if isinstance(value, dict):
        if "type" in value:
            yield path, value
        for key, child in value.items():
            yield from _density_functions(child, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for n, child in enumerate(value):
            yield from _density_functions(child, f"{path}.{n}")


def _check_world_structures(content: Content, universe: IdUniverse) -> list[Problem]:
    """Each world structure (RLM-858) lies in a realm that exists and names structures that exist, and a structure is
    one place only. Its group (RLM-319) exists, no two places of a realm share a title, which would be one line twice
    in the Wayfarer's Compass, and no two groups share their place in its list; a group's icon is an item."""
    problems: list[Problem] = []
    realms = {entry.model.id for entry in content.realms}
    groups = {entry.model.id for entry in content.structure_groups}
    orders: dict[int, str] = {}
    for group in content.structure_groups:
        if group.model.order in orders:
            problems.append(
                Problem(
                    group.source, "order", f"{orders[group.model.order]} has order {group.model.order} too"
                )
            )
        orders.setdefault(group.model.order, group.source)
        if not universe.contains(ITEM_REGISTRY, group.model.icon):
            problems.append(
                Problem(group.source, "icon", _unknown(group.model.icon, ITEM_REGISTRY, universe))
            )
    titles: dict[tuple[str, str], str] = {}
    owners: dict[str, str] = {}
    for entry in content.structures:
        if entry.model.realm not in realms:
            problems.append(
                Problem(entry.source, "realm", f"unknown realm {entry.model.realm!r} (content/realms/)")
            )
        if entry.model.group not in groups:
            problems.append(
                Problem(
                    entry.source, "group", f"unknown group {entry.model.group!r} (content/structure_groups/)"
                )
            )
        title = (entry.model.realm, entry.model.title.en_us.casefold())
        if title in titles:
            problems.append(
                Problem(entry.source, "title", f"{titles[title]} is called {entry.model.title.en_us!r} too")
            )
        titles.setdefault(title, entry.source)
        for n, structure in enumerate(entry.model.structures):
            unknown = _unknown_structure(structure, universe)
            if unknown is not None:
                problems.append(Problem(entry.source, f"structures.{n}", unknown))
            if structure in owners:
                problems.append(
                    Problem(entry.source, f"structures.{n}", f"{structure} is {owners[structure]} already")
                )
            owners.setdefault(structure, entry.source)
    return problems


def _check_dimension_rules(content: Content, universe: IdUniverse) -> list[Problem]:
    """Each entry names a dimension that exists, and no two name the same one: the server indexes the rules by
    dimension (architecture 5.2). Each structure floor names a structure or a structure tag that exists."""
    problems: list[Problem] = []
    seen: dict[str, str] = {}
    for entry in content.dimensions:
        dimension = entry.model.dimension
        if not universe.contains(DIMENSION_REGISTRY, dimension):
            problems.append(
                Problem(entry.source, "dimension", _unknown(dimension, DIMENSION_REGISTRY, universe))
            )
        if dimension in seen:
            problems.append(
                Problem(entry.source, "dimension", f"{dimension} already has rules in {seen[dimension]}")
            )
        seen.setdefault(dimension, entry.source)
        rule = entry.model.mob_levels
        for n, floor in enumerate(rule.structure_floors or [] if rule is not None else []):
            problem = _unknown_structure(floor.structure, universe)
            if problem is not None:
                problems.append(Problem(entry.source, f"mob_levels.structure_floors.{n}.structure", problem))
        for n, requirement in enumerate(entry.model.access or []):
            location = f"access.{n}"
            if isinstance(requirement, HasAdvancementDef) and not universe.contains(
                ADVANCEMENT_REGISTRY, requirement.advancement
            ):
                problems.append(
                    Problem(
                        entry.source,
                        f"{location}.advancement",
                        _unknown(requirement.advancement, ADVANCEMENT_REGISTRY, universe),
                    )
                )
            if isinstance(requirement, ChapterCompletedDef) and not universe.contains(
                CHAPTER_REGISTRY, requirement.chapter
            ):
                problems.append(
                    Problem(
                        entry.source,
                        f"{location}.chapter",
                        _unknown(requirement.chapter, CHAPTER_REGISTRY, universe),
                    )
                )
    return problems


def _check_blocks(content: Content, universe: IdUniverse) -> list[Problem]:
    """A block's item takes the block's id, so no item may have it too; its creative tabs exist; a kind the game uses
    one block of (the dungeon exit, the realm portal's) has one block at most; the realm portal's three kinds come
    together, since a portal needs its frame, its sealstone and its portal block; an ore's stone is a block, its drop and
    what it smelts into are items; a sign's block on walls has an id no other block has; a vanilla tag it joins exists,
    a tag of another namespace is taken as written; a plant's loose drop is an item; a grove's ground has the blocks its
    game code names (``VAULTGRASS_NEEDS``); a sapling's tree is a
    configured feature of ours; the blocks
    a shape is made of and a log strips to are ours and fit (``_check_shape``)."""
    problems: list[Problem] = []
    portal_kinds = {
        entry.model.kind: entry.source for entry in content.blocks if entry.model.kind in REALM_PORTAL_KINDS
    }
    if portal_kinds:
        missing = [kind for kind in REALM_PORTAL_KINDS if kind not in portal_kinds]
        if missing:
            source = next(iter(portal_kinds.values()))
            problems.append(
                Problem(
                    source,
                    "kind",
                    f"the realm portal needs a block of each of {', '.join(REALM_PORTAL_KINDS)}; "
                    f"none is {', '.join(missing)}",
                )
            )
    items = {entry.model.id: entry.source for entry in content.items}
    ours = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.blocks}
    trees = {f"{MOD_ID}:{file.id}" for file in content.worldgen if file.directory == "configured_feature"}
    kind_blocks: dict[str, str] = {}
    for entry in content.blocks:
        block = entry.model
        if block.kind in SINGLE_BLOCK_KINDS:
            if block.kind in kind_blocks:
                problems.append(
                    Problem(
                        entry.source,
                        "kind",
                        f"the game uses one {block.kind} block, and {kind_blocks[block.kind]} is one already",
                    )
                )
            kind_blocks.setdefault(block.kind, entry.source)
        if block.id in items:
            problems.append(
                Problem(
                    entry.source, "id", f"the block's item would clash with the item in {items[block.id]}"
                )
            )
        if f"{MOD_ID}:{block.wall_id}" in ours:
            problems.append(
                Problem(entry.source, "id", f"its block on walls would clash with the block {block.wall_id}")
            )
        for i, tab in enumerate(block.creative_tabs):
            if not universe.contains(CREATIVE_TAB_REGISTRY, tab):
                problems.append(
                    Problem(
                        entry.source, f"creative_tabs.{i}", _unknown(tab, CREATIVE_TAB_REGISTRY, universe)
                    )
                )
        if block.ore is not None:
            for field, registry, id_ in (
                ("stone", BLOCK_REGISTRY, block.ore.stone),
                ("drops", ITEM_REGISTRY, block.ore.drops),
                ("smelts_to", ITEM_REGISTRY, block.ore.smelts_to),
            ):
                if id_ is not None and not universe.contains(registry, id_):
                    problems.append(Problem(entry.source, f"ore.{field}", _unknown(id_, registry, universe)))
        for field, registry, tags in (
            ("tags", BLOCK_REGISTRY, block.tags),
            ("item_tags", ITEM_REGISTRY, block.item_tags),
        ):
            for i, tag in enumerate(tags):
                if tag.startswith("minecraft:") and not universe.contains_tag(registry, tag):
                    problems.append(
                        Problem(entry.source, f"{field}.{i}", _unknown_tag(tag, registry, universe))
                    )
        if block.loose_drop is not None and not universe.contains(ITEM_REGISTRY, block.loose_drop.item):
            problems.append(
                Problem(
                    entry.source, "loose_drop.item", _unknown(block.loose_drop.item, ITEM_REGISTRY, universe)
                )
            )
        if block.kind == "vaultgrass":
            for id_, kind in VAULTGRASS_NEEDS.items():
                needed = ours.get(f"{MOD_ID}:{id_}")
                if needed is None or needed.kind != kind:
                    problems.append(
                        Problem(
                            entry.source, "kind", f"a vaultgrass block needs the block {id_} of kind {kind}"
                        )
                    )
        if block.tree is not None and block.tree not in trees:
            problems.append(
                Problem(
                    entry.source,
                    "tree",
                    f"{block.tree} is not a configured feature of content/worldgen/configured_feature/",
                )
            )
        problems += _check_shape(entry.source, block, ours)
    return problems


def _check_shape(source: str, block: BlockDef, ours: dict[str, BlockDef]) -> list[Problem]:
    """``texture_of``, ``strips_to``, ``particles_of``, ``short_plant`` and ``sapling`` name a block of ours of the right kind: a slab, stairs, a
    fence, a gate, a button, a pressure plate and pebbles are made of a full block, and a sign or shelf breaks into one or a log; a pillar
    shows the side of another pillar that has textures of its own, and strips to another pillar, which keeps the way it lies;
    shears get a plant one block tall from a tall one, and leaves drop a sapling."""
    problems: list[Problem] = []
    for field, id_ in (
        ("short_plant", block.short_plant),
        ("sapling", block.sapling),
        ("texture_of", block.texture_of),
        ("strips_to", block.strips_to),
        ("particles_of", block.particles_of),
    ):
        if id_ is None:
            continue
        target = ours.get(id_)
        kinds = ("pillar",) if block.kind == "pillar" else ("simple",)
        if field == "particles_of":
            kinds = ("simple", "pillar")
        if field == "short_plant":
            kinds = ("plant",)
        if field == "sapling":
            kinds = ("sapling",)
        if target is None:
            problems.append(Problem(source, field, f"{id_} is not a block of ours (content/blocks/)"))
        elif target.id == block.id:
            problems.append(Problem(source, field, f"{id_} is the block itself"))
        elif target.kind not in kinds:
            problems.append(
                Problem(
                    source, field, f"{id_} is of kind {target.kind}, and it has to be a {' or '.join(kinds)}"
                )
            )
        elif field != "strips_to" and target.texture_of is not None:
            problems.append(
                Problem(
                    source,
                    field,
                    f"{id_} has no texture of its own: name {target.texture_of}, which it shows",
                )
            )
    return problems


def _check_dungeon_keys(content: Content, universe: IdUniverse) -> list[Problem]:
    """A dungeon type's key is an item, and no other dungeon type has the same key: a key opens a portal to one type
    (W4d, architecture 15.5)."""
    problems: list[Problem] = []
    types_of_key: dict[str, str] = {}
    for entry in content.dungeons:
        key = entry.model.key
        if not universe.contains(ITEM_REGISTRY, key):
            problems.append(Problem(entry.source, "key", _unknown(key, ITEM_REGISTRY, universe)))
        elif key in types_of_key:
            problems.append(
                Problem(entry.source, "key", f"{key} already opens the dungeon type in {types_of_key[key]}")
            )
        types_of_key.setdefault(key, entry.source)
    return problems


def _check_recipes(content: Content, universe: IdUniverse) -> list[Problem]:
    """Every ingredient of an item's or block's recipe is an item, a vanilla item tag or one of ours, and a smithing upgrade
    starts from another item than the one it makes. A replaced vanilla recipe exists and is replaced once, and makes an
    item."""
    problems: list[Problem] = []
    for entry in [*content.items, *content.blocks, *content.recipes]:
        recipe = entry.model.recipe
        if recipe is None:
            continue
        for path, ingredient in recipe.ingredients_by_path():
            unknown = _unknown_ingredient(ingredient, universe)
            if unknown is not None:
                problems.append(Problem(entry.source, f"recipe.{path}", unknown))
        if getattr(recipe, "base", None) == f"{MOD_ID}:{entry.model.id}":
            problems.append(
                Problem(entry.source, "recipe.base", "a smithing upgrade makes the item from another one")
            )
    replaced: dict[str, str] = {}
    for entry in content.recipes:
        override = entry.model
        if not universe.contains(RECIPE_REGISTRY, override.replaces):
            problems.append(
                Problem(entry.source, "replaces", _unknown(override.replaces, RECIPE_REGISTRY, universe))
            )
        if override.replaces in replaced:
            problems.append(
                Problem(
                    entry.source,
                    "replaces",
                    f"{override.replaces} is already replaced by {replaced[override.replaces]}",
                )
            )
        replaced.setdefault(override.replaces, entry.source)
        if not universe.contains(ITEM_REGISTRY, override.result):
            problems.append(
                Problem(entry.source, "result", _unknown(override.result, ITEM_REGISTRY, universe))
            )
    return problems


def _unknown_ingredient(ingredient: str, universe: IdUniverse) -> str | None:
    """Why a recipe ingredient or repair material, an item or an item tag (``#`` first), is not in the ID universe,
    or None when it is."""
    if not is_tag(ingredient):
        return (
            None
            if universe.contains(ITEM_REGISTRY, ingredient)
            else _unknown(ingredient, ITEM_REGISTRY, universe)
        )
    tag = ingredient.removeprefix("#")
    if universe.contains_tag(ITEM_REGISTRY, tag):
        return None
    return _unknown_tag(tag, ITEM_REGISTRY, universe)


def _unknown_tag(tag: str, registry: str, universe: IdUniverse) -> str:
    message = f"unknown tag {'#' + tag!r} in registry {registry}"
    close = difflib.get_close_matches(tag, universe.tags.get(registry, set()), n=3)
    if close:
        message += f" (did you mean: {', '.join('#' + match for match in close)}?)"
    return message


def _check_gear(content: Content, universe: IdUniverse) -> list[Problem]:
    """Gear's fixed stats name attributes that exist, in their unit as for stat rules (architecture 8.3), add their
    percents to the base (architecture 8.2), and never max health, attack damage or attack speed; its repair material and equip sound exist; the items that share a
    look are armor of one colour, so its placeholder texture has one."""
    problems: list[Problem] = []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    colors: dict[str, tuple[str | None, str]] = {}
    for entry in content.items:
        gear = entry.model.gear
        if gear is None:
            continue
        for n, modifier in enumerate(gear.modifiers):
            path = f"gear.modifiers.{n}"
            problems += _check_adds_percents(entry.source, path, modifier.operation)
            forbidden = GEAR_FORBIDDEN_ATTRIBUTES.get(modifier.attribute)
            if forbidden is not None:
                problems.append(Problem(entry.source, f"{path}.attribute", forbidden))
            else:
                problems += _check_modifier(entry.source, path, modifier, stats, universe)
        if gear.repair_with is not None:
            unknown = _unknown_ingredient(gear.repair_with, universe)
            if unknown is not None:
                problems.append(Problem(entry.source, "gear.repair_with", unknown))
        if not universe.contains(SOUND_EVENT_REGISTRY, gear.equip_sound):
            problems.append(
                Problem(
                    entry.source,
                    "gear.equip_sound",
                    _unknown(gear.equip_sound, SOUND_EVENT_REGISTRY, universe),
                )
            )
        if gear.look is not None:
            seen = colors.setdefault(gear.look, (entry.model.color, entry.source))
            if seen[0] != entry.model.color:
                problems.append(
                    Problem(
                        entry.source,
                        "color",
                        f"the items of look {gear.look} share one colour, its placeholder's: {seen[1]} has "
                        f"{seen[0] or 'none'}, this one {entry.model.color or 'none'}",
                    )
                )
    return problems


def _check_coins(content: Content) -> list[Problem]:
    """The coins form one chain (RLM-284): the smallest is worth 1, and each larger one a whole multiple, at least
    double, of the coin below it, so breaking and merging never leave a rest. The curve of mob coin drops exists and
    is never negative (RLM-286): Java names it through GeneratedCurves, and a mob never takes coins away. The two
    tooltip lines of a coin exist."""
    problems: list[Problem] = []
    coins = [entry for entry in content.items if entry.model.coin is not None]
    coins.sort(key=lambda entry: entry.model.coin.value)  # type: ignore[union-attr]
    below: tuple[int, str] | None = None
    for entry in coins:
        assert entry.model.coin is not None
        value = entry.model.coin.value
        if below is None:
            if value != 1:
                problems.append(
                    Problem(entry.source, "coin.value", f"the smallest coin is worth 1, not {value}")
                )
        elif value == below[0]:
            problems.append(
                Problem(entry.source, "coin.value", f"{below[1]} is worth {value} too: one coin per value")
            )
        elif value % below[0] != 0:
            problems.append(
                Problem(
                    entry.source,
                    "coin.value",
                    f"{value} is no whole multiple of {below[0]}, the coin below it ({below[1]}): "
                    "breaking it would leave a rest",
                )
            )
        below = (value, entry.source)
    if coins:
        texts = {(group.model.id, name) for group in content.texts for name in group.model.texts}
        for group, name in (COIN_MERGE_TEXT, COIN_BREAK_TEXT):
            if (group, name) not in texts:
                problems.append(
                    Problem(
                        f"content/texts/{group}.yaml",
                        f"texts.{name}",
                        "the coins' tooltips need this line (generate/items.py)",
                    )
                )
    curves = {entry.model.id: entry for entry in content.curves}
    curve = curves.get(COIN_DROP)
    if curve is None:
        problems.append(
            Problem(
                f"content/curves/{COIN_DROP}.yaml", "", "mob coin drops need this curve (architecture 13)"
            )
        )
    else:
        for n, point in enumerate(curve.model.points):
            if point.value < 0:
                problems.append(
                    Problem(
                        curve.source, f"points.{n}.value", f"{point.value} is negative: a mob drops no debt"
                    )
                )
    return problems


def _check_container_loot(content: Content, universe: IdUniverse) -> list[Problem]:
    """A container loot table's items exist; coins need our coins and the curve ``coin_drop``; no progression item
    comes from a roll (a realm's signet or a dungeon's key: research LE-1, they are never left to chance); and at every
    world tier the table has an option, its cheapest fits the least budget, so no container is ever empty (ADR 0041),
    and none costs more than the most a roll there may have without luck, so every option can come."""
    problems: list[Problem] = []
    has_coins = bool(coin_chain(entry.model for entry in content.items))
    has_curve = any(entry.model.id == COIN_DROP for entry in content.curves)
    progression = {
        entry.model.signet: f"the signet of the realm {entry.model.id!r}" for entry in content.realms
    }
    progression |= {
        entry.model.key: f"the key of the dungeon {entry.model.id!r}" for entry in content.dungeons
    }
    progression.pop(None, None)
    for entry in content.container_loot:
        table = entry.model
        for n, option in enumerate(table.options):
            if isinstance(option, CoinsOptionDef):
                if not has_coins:
                    problems.append(
                        Problem(
                            entry.source,
                            f"options.{n}",
                            "coins need the coins of content/items/ (an item's coin)",
                        )
                    )
                if not has_curve:
                    problems.append(
                        Problem(
                            entry.source,
                            f"options.{n}",
                            f"coins are counted in kills, which needs the curve content/curves/{COIN_DROP}.yaml",
                        )
                    )
            elif isinstance(option, ItemOptionDef):
                if not universe.contains(ITEM_REGISTRY, option.item):
                    problems.append(
                        Problem(
                            entry.source, f"options.{n}.item", _unknown(option.item, ITEM_REGISTRY, universe)
                        )
                    )
                elif option.item in progression:
                    problems.append(
                        Problem(
                            entry.source,
                            f"options.{n}.item",
                            f"{option.item} is {progression[option.item]}: a progression item never comes from a "
                            "container's roll",
                        )
                    )
        for tier in CONTAINER_LOOT_TIERS:
            options = table.options_at(tier)
            if not options:
                problems.append(
                    Problem(
                        entry.source,
                        "options",
                        f"no option is for the world tier {tier}: a container there is empty",
                    )
                )
                continue
            least, most = table.points(0.0, tier), table.points(1.0, tier)
            cheapest = min(table.cost(option) for option in options)
            if cheapest > least:
                problems.append(
                    Problem(
                        entry.source,
                        "options",
                        f"at the world tier {tier} the cheapest option costs {cheapest} points and the least budget "
                        f"is {least}: such a container would be empty",
                    )
                )
            for n, option in enumerate(table.options):
                if option.is_for(tier) and table.cost(option) > most:
                    problems.append(
                        Problem(
                            entry.source,
                            f"options.{n}",
                            f"costs {table.cost(option)} points, more than the {most} a roll at the world tier {tier} "
                            "may have: it would never come there",
                        )
                    )
    return problems


def _check_merchants(content: Content, universe: IdUniverse) -> list[Problem]:
    """A merchant's workstation is a block of ours with an item, the job site of that merchant alone; its work sound
    exists; each trade gives and wants items that exist, at most a stack of each; a price is paid in at most two coin
    types and at most a stack of each, since a vanilla trade has two cost slots (ADR 0040); and no two trades of one
    merchant give the same stack, which is how the game keeps the trades in the written order."""
    problems: list[Problem] = []
    blocks = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.blocks}
    items = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.items}
    coins = coin_chain(entry.model for entry in content.items)
    values = [coin.coin.value for coin in coins if coin.coin is not None]
    workstations: dict[str, str] = {}

    def stack_problems(source: str, path: str, item: str, count: int) -> list[Problem]:
        if not universe.contains(ITEM_REGISTRY, item):
            return [Problem(source, f"{path}.item", _unknown(item, ITEM_REGISTRY, universe))]
        ours = items.get(item)
        # Vanilla's items stack to 64 at most; ours say how far (a coin to 99).
        limit = ours.max_stack_size if ours is not None else VANILLA_MAX_STACK
        if count > limit:
            return [Problem(source, f"{path}.count", f"{count} is more than a stack of {item} ({limit})")]
        return []

    for entry in content.merchants:
        merchant = entry.model
        block = blocks.get(merchant.workstation)
        if block is None:
            problems.append(
                Problem(
                    entry.source,
                    "workstation",
                    f"{merchant.workstation} is not a block of ours (content/blocks/)",
                )
            )
        elif block.kind in ITEMLESS_KINDS:
            problems.append(
                Problem(
                    entry.source, "workstation", f"{merchant.workstation} has no item: nobody could place it"
                )
            )
        other = workstations.setdefault(merchant.workstation, entry.source)
        if other != entry.source:
            problems.append(
                Problem(
                    entry.source, "workstation", f"{merchant.workstation} is already the job site of {other}"
                )
            )
        if merchant.work_sound is not None and not universe.contains(
            SOUND_EVENT_REGISTRY, merchant.work_sound
        ):
            problems.append(
                Problem(
                    entry.source, "work_sound", _unknown(merchant.work_sound, SOUND_EVENT_REGISTRY, universe)
                )
            )
        given: dict[tuple[str, int], int] = {}
        for n, trade in enumerate(merchant.trades):
            path = f"trades.{n}"
            problems += stack_problems(entry.source, f"{path}.gives", trade.gives.item, trade.gives.count)
            first = given.setdefault((trade.gives.item, trade.gives.count), n)
            if first != n:
                problems.append(
                    Problem(
                        entry.source,
                        f"{path}.gives",
                        f"trade {first} gives {trade.gives.count} {trade.gives.item} too: one trade per stack",
                    )
                )
            for i, stack in enumerate(trade.wants or []):
                problems += stack_problems(entry.source, f"{path}.wants.{i}", stack.item, stack.count)
            if trade.price is None:
                continue
            if not coins:
                problems.append(
                    Problem(entry.source, f"{path}.price", "a price needs coins: no item has a coin block")
                )
                continue
            counts = split(trade.price, values)
            paid = [(coins[i], counts[i]) for i in range(len(coins) - 1, -1, -1) if counts[i] > 0]
            if len(paid) > MAX_COST_SLOTS:
                names = " + ".join(f"{count} {coin.id}" for coin, count in paid)
                problems.append(
                    Problem(
                        entry.source,
                        f"{path}.price",
                        f"{trade.price} is {names}: a trade has {MAX_COST_SLOTS} cost slots, so a price mixes at "
                        f"most {MAX_COST_SLOTS} coin types",
                    )
                )
            for coin, count in paid:
                if count > coin.max_stack_size:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{path}.price",
                            f"{trade.price} needs {count} {coin.id}, more than a stack ({coin.max_stack_size})",
                        )
                    )
    return problems


def _check_netherite_upgrades(content: Content, universe: IdUniverse) -> list[Problem]:
    """A netherite upgrade (RLM-566) is carried by one of our items that is no gear, each item by one upgrade; its
    template exists; and its bonuses are stat bonuses as gear's (architecture 8.2, 8.3): attributes that exist, in
    their unit, adding their percents to the base, never max health (a percent of attack damage is the Ruby's)."""
    problems: list[Problem] = []
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    items = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.items}
    carriers: dict[str, str] = {}
    for entry in content.netherite_upgrades:
        upgrade = entry.model
        item = items.get(upgrade.item)
        if item is None:
            problems.append(
                Problem(entry.source, "item", f"{upgrade.item} is not one of our items (content/items/)")
            )
        elif item.gear is not None:
            problems.append(
                Problem(entry.source, "item", f"{upgrade.item} is gear: an upgrade item is no gear")
            )
        other = carriers.setdefault(upgrade.item, entry.source)
        if other != entry.source:
            problems.append(
                Problem(entry.source, "item", f"{upgrade.item} already carries {other}'s upgrade")
            )
        unknown = _unknown_ingredient(upgrade.template, universe)
        if unknown is not None:
            problems.append(Problem(entry.source, "template", unknown))
        for archetype, modifiers in upgrade.archetypes():
            for n, modifier in enumerate(modifiers):
                path = f"{archetype}.{n}"
                problems += _check_adds_percents(entry.source, path, modifier.operation)
                if modifier.attribute == "minecraft:max_health":
                    problems.append(
                        Problem(
                            entry.source, f"{path}.attribute", GEAR_FORBIDDEN_ATTRIBUTES[modifier.attribute]
                        )
                    )
                else:
                    problems += _check_modifier(entry.source, path, modifier, stats, universe)
    return problems


def _check_first_containers(content: Content, universe: IdUniverse) -> list[Problem]:
    """What an item's ``first_container`` leaves out exists (RLM-319): each start of a loot table's id begins at least
    one table's, and each structure or structure tag is known."""
    problems: list[Problem] = []
    tables = universe.registries.get(LOOT_TABLE_REGISTRY, set())
    for entry in content.items:
        first = entry.model.first_container
        if first is None:
            continue
        for n, start in enumerate(first.except_tables):
            if not any(table.startswith(start) for table in tables):
                problems.append(
                    Problem(
                        entry.source,
                        f"first_container.except_tables.{n}",
                        f"no loot table starts with {start!r}",
                    )
                )
        for n, structure in enumerate(first.except_structures):
            unknown = _unknown_structure(structure, universe)
            if unknown is not None:
                problems.append(Problem(entry.source, f"first_container.except_structures.{n}", unknown))
    return problems


def _check_item_drops(content: Content, universe: IdUniverse) -> list[Problem]:
    """An item's ``dropped_by`` names mobs that are not ours and have a loot table, which its loot modifier adds to;
    our own mobs list the item in their ``loot`` (content/mobs/)."""
    problems: list[Problem] = []
    for entry in content.items:
        for n, drop in enumerate(entry.model.dropped_by):
            path = f"dropped_by.{n}.entity"
            namespace, entity_path = drop.entity.split(":", 1)
            if namespace == MOD_ID:
                problems.append(
                    Problem(
                        entry.source,
                        path,
                        f"{drop.entity} is ours: list the item in its loot (content/mobs/{entity_path}.yaml)",
                    )
                )
            elif not universe.contains(ENTITY_TYPE_REGISTRY, drop.entity):
                problems.append(
                    Problem(entry.source, path, _unknown(drop.entity, ENTITY_TYPE_REGISTRY, universe))
                )
            elif not universe.contains(LOOT_TABLE_REGISTRY, entity_loot_table(drop.entity)):
                problems.append(
                    Problem(
                        entry.source,
                        path,
                        f"{drop.entity} has no loot table {entity_loot_table(drop.entity)}",
                    )
                )
    return problems


def _check_mob_loot(content: Content, universe: IdUniverse) -> list[Problem]:
    """``mob_loot/`` replaces the loot of mobs that are not ours and have a loot table, once per mob, with items that
    exist; our own mobs have their ``loot`` (content/mobs/)."""
    problems: list[Problem] = []
    seen: dict[str, str] = {}
    for entry in content.mob_loot:
        entity = entry.model.entity
        namespace, path = entity.split(":", 1)
        if namespace == MOD_ID:
            problems.append(
                Problem(
                    entry.source, "entity", f"{entity} is ours: change its loot (content/mobs/{path}.yaml)"
                )
            )
        elif not universe.contains(ENTITY_TYPE_REGISTRY, entity):
            problems.append(Problem(entry.source, "entity", _unknown(entity, ENTITY_TYPE_REGISTRY, universe)))
        elif not universe.contains(LOOT_TABLE_REGISTRY, entity_loot_table(entity)):
            problems.append(
                Problem(entry.source, "entity", f"{entity} has no loot table {entity_loot_table(entity)}")
            )
        if entity in seen:
            problems.append(
                Problem(entry.source, "entity", f"{seen[entity]} already replaces the loot of {entity}")
            )
        seen.setdefault(entity, entry.source)
        for n, drop in enumerate(entry.model.loot):
            if not universe.contains(ITEM_REGISTRY, drop.item):
                problems.append(
                    Problem(entry.source, f"loot.{n}.item", _unknown(drop.item, ITEM_REGISTRY, universe))
                )
    return problems


def _check_realms(content: Content, universe: IdUniverse) -> list[Problem]:
    """A realm names a dimension of ours that exists, one realm per dimension; the dimension's rules name the realm's
    unlock advancement in their access requirements, and the realm's level band starts at their entry level and ends
    at their max level or below; its dimension type links by a coordinate scale above 1 and has beds that set no spawn
    and do not explode. Its signet is an item of ours that stacks to 1, the signet of no other realm; its particle is
    one without options; its arrival floor is a block, and a built frame fits the dimension at its arrival heights.
    Overworld's entry, which is no realm, needs only the arrival (realm portal spec, "Data")."""
    problems: list[Problem] = []
    rules = {entry.model.dimension: entry for entry in content.dimensions}
    dimension_files = {
        f"{MOD_ID}:{file.id}": file for file in content.worldgen if file.directory == "dimension"
    }
    types = {f"{MOD_ID}:{file.id}": file for file in content.worldgen if file.directory == "dimension_type"}
    items = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.items}
    seen: dict[str, str] = {}
    signets: dict[str, str] = {}
    for entry in content.realms:
        realm = entry.model
        if realm.dimension in seen:
            problems.append(
                Problem(
                    entry.source,
                    "dimension",
                    f"{realm.dimension} is already the realm of {seen[realm.dimension]}",
                )
            )
        seen.setdefault(realm.dimension, entry.source)
        if not universe.contains(BLOCK_REGISTRY, realm.arrival.floor):
            problems.append(
                Problem(
                    entry.source, "arrival.floor", _unknown(realm.arrival.floor, BLOCK_REGISTRY, universe)
                )
            )
        if realm.is_overworld:
            problems += _arrival_height_problems(
                entry.source, realm.arrival.y, OVERWORLD_MIN_Y, OVERWORLD_HEIGHT
            )
            continue
        if realm.icon is not None and not universe.contains(ITEM_REGISTRY, realm.icon):
            problems.append(Problem(entry.source, "icon", _unknown(realm.icon, ITEM_REGISTRY, universe)))
        problems += _realm_signet_problems(entry.source, realm.signet, items, signets)
        if realm.particle is not None and realm.particle not in PORTAL_PARTICLES:
            problems.append(
                Problem(
                    entry.source,
                    "particle",
                    f"{realm.particle} is not a particle without options that suits a portal: "
                    f"one of {', '.join(PORTAL_PARTICLES)}",
                )
            )
        elif realm.particle is not None and not universe.contains(PARTICLE_TYPE_REGISTRY, realm.particle):
            problems.append(
                Problem(entry.source, "particle", _unknown(realm.particle, PARTICLE_TYPE_REGISTRY, universe))
            )
        dimension = dimension_files.get(realm.dimension)
        if dimension is None:
            problems.append(
                Problem(
                    entry.source,
                    "dimension",
                    f"{realm.dimension} is not one of our dimensions (content/{WORLDGEN_DIR}/dimension/)",
                )
            )
            continue
        unlock = f"{MOD_ID}:{unlock_advancement(realm.id)}"
        rule = rules.get(realm.dimension)
        if rule is None or not any(
            isinstance(requirement, HasAdvancementDef) and requirement.advancement == unlock
            for requirement in rule.model.access or []
        ):
            problems.append(
                Problem(
                    rule.source if rule is not None else entry.source,
                    "access",
                    f"the rules of {realm.dimension} (content/dimensions/) need its unlock in their access: "
                    f"{{type: realmforge:has_advancement, advancement: {unlock}}}",
                )
            )
        if rule is not None and rule.model.mob_levels is not None:
            problems += _realm_entry_level_problems(
                rule.source, realm.dimension, rule.model.mob_levels.entry_level, rule.model.access or []
            )
        if rule is not None and rule.model.mob_levels is not None and realm.levels is not None:
            band = rule.model.mob_levels
            if realm.levels[0] != band.entry_level or realm.levels[1] > band.max_level:
                problems.append(
                    Problem(
                        entry.source,
                        "levels",
                        f"{realm.levels} starts at the entry level of {realm.dimension}'s rules, "
                        f"{band.entry_level}, and ends at its max_level, {band.max_level}, or below",
                    )
                )
        dimension_type = types.get(str(dimension.data.get("type")))
        if dimension_type is None:
            problems.append(
                Problem(
                    dimension.source, "type", "a realm's dimension type is one of ours (content/worldgen/)"
                )
            )
            continue
        problems += _realm_dimension_type_problems(dimension_type.source, dimension_type.data)
        min_y, height = dimension_type.data.get("min_y"), dimension_type.data.get("height")
        if isinstance(min_y, int) and isinstance(height, int):
            problems += _arrival_height_problems(entry.source, realm.arrival.y, min_y, height)
    return problems


def _realm_entry_level_problems(
    source: str, dimension: str, entry_level: int, access: Sequence[object]
) -> list[Problem]:
    """A realm is entered from its entry level on (RLM-306, ADR 0076): its rules' access names that level, once, the
    same number its mobs are floored at, so the two never drift apart. A realm whose entry level is 1 needs none."""
    levels = [
        (n, requirement.level)
        for n, requirement in enumerate(access)
        if isinstance(requirement, LevelAtLeastDef)
    ]
    wanted = f"{{type: realmforge:level_at_least, level: {entry_level}}}"
    if not levels:
        if entry_level <= 1:
            return []
        return [
            Problem(
                source,
                "access",
                f"the rules of {dimension} need the realm's entry level in their access, after its unlock: {wanted}",
            )
        ]
    problems = [
        Problem(
            source,
            f"access.{n}.level",
            f"a realm is entered from its entry level on, mob_levels.entry_level: {wanted}, not level {level}",
        )
        for n, level in levels
        if level != entry_level
    ]
    if len(levels) > 1:
        problems.append(
            Problem(source, f"access.{levels[1][0]}", "a realm's access names its entry level once")
        )
    return problems


def _realm_signet_problems(
    source: str, signet: str | None, items: dict[str, ItemDef], signets: dict[str, str]
) -> list[Problem]:
    """A realm's signet is an item of ours that stacks to 1, and no other realm's: the sealstone needs one destination
    for each signet."""
    if signet is None:
        return []
    problems: list[Problem] = []
    item = items.get(signet)
    if item is None:
        problems.append(Problem(source, "signet", f"{signet} is not an item of ours (content/items/)"))
    elif item.max_stack_size != 1:
        problems.append(
            Problem(source, "signet", f"a signet stacks to 1: {signet} stacks to {item.max_stack_size}")
        )
    if signet in signets:
        problems.append(Problem(source, "signet", f"{signet} is already the signet of {signets[signet]}"))
    signets.setdefault(signet, source)
    return problems


def _arrival_height_problems(source: str, heights: list[int], min_y: int, height: int) -> list[Problem]:
    """A built frame's bottom row is set into the floor, so it is the lowest block the frame needs, and the frame
    reaches FRAME_HEIGHT blocks up from it, all inside the dimension."""
    lowest, highest = min_y, min_y + height - FRAME_HEIGHT
    if heights[0] < lowest or heights[1] > highest:
        return [
            Problem(
                source,
                "arrival.y",
                f"a built frame's bottom row stands at y {lowest} to {highest} in this dimension, "
                f"set into the floor with its top row inside: not {heights[0]} to {heights[1]}",
            )
        ]
    return []


def _realm_dimension_type_problems(source: str, data: dict) -> list[Problem]:
    problems: list[Problem] = []
    scale = data.get("coordinate_scale")
    if not isinstance(scale, int | float) or isinstance(scale, bool) or scale <= 1:
        problems.append(
            Problem(
                source, "coordinate_scale", "a realm links to Overworld by a coordinate scale above 1 (1:8)"
            )
        )
    attributes = data.get("attributes")
    bed_rule = attributes.get("minecraft:gameplay/bed_rule") if isinstance(attributes, dict) else None
    if not isinstance(bed_rule, dict) or bed_rule.get("can_set_spawn") != "never" or bed_rule.get("explodes"):
        problems.append(
            Problem(
                source,
                "attributes.minecraft:gameplay/bed_rule",
                "a realm's beds set no spawn and do not explode: can_set_spawn never, explodes false",
            )
        )
    return problems


def _check_chapters(content: Content) -> list[Problem]:
    """There is a chapter, chapters are numbered 1, 2, 3 without gaps, and each one starts at the cap the one before
    it ends with, so no level band is skipped or played twice (research PR-16; architecture 10.2). Each names a realm
    that exists."""
    problems: list[Problem] = []
    realms = {entry.model.id for entry in content.realms}
    for entry in content.chapters:
        if entry.model.realm not in realms:
            problems.append(
                Problem(entry.source, "realm", f"unknown realm {entry.model.realm!r} (content/realms/)")
            )
    if not content.chapters:
        problems.append(
            Problem(
                "content/chapters/",
                "",
                "leveling needs a chapter: the first one's level_cap is a new player's cap",
            )
        )
    ordered = sorted(content.chapters, key=lambda entry: (entry.model.order, entry.source))
    for expected, entry in enumerate(ordered, start=1):
        if entry.model.order != expected:
            problems.append(
                Problem(
                    entry.source,
                    "order",
                    f"chapters are numbered 1, 2, 3 without gaps or repeats; expected {expected}, "
                    f"found {entry.model.order}",
                )
            )
    for before, after in pairwise(ordered):
        if after.model.level_cap != before.model.completed_level_cap:
            problems.append(
                Problem(
                    after.source,
                    "level_cap",
                    f"{after.model.level_cap} must equal the completed_level_cap of the chapter before it "
                    f"({before.model.completed_level_cap} in {before.source}), so no level band is skipped",
                )
            )
    return problems


def _check_leveling_curves(content: Content) -> list[Problem]:
    """The curves leveling reads hold no value below their minimum: a level always costs XP, and no kill takes XP
    away (schema/leveling.py). The game needs them all: Java names them through GeneratedCurves."""
    problems: list[Problem] = []
    curves = {entry.model.id: entry for entry in content.curves}
    for curve_id, minimum in LEVELING_CURVES.items():
        entry = curves.get(curve_id)
        if entry is None:
            problems.append(
                Problem(
                    f"content/curves/{curve_id}.yaml", "", "leveling needs this curve (architecture 10.2)"
                )
            )
            continue
        for n, point in enumerate(entry.model.points):
            if point.value < minimum:
                problems.append(
                    Problem(
                        entry.source,
                        f"points.{n}.value",
                        f"{point.value} is below {minimum:g}, the least this curve may hold for leveling",
                    )
                )
    return problems


def _check_quest_pages(content: Content, universe: IdUniverse) -> list[Problem]:
    """A quest page's icon exists; no page takes a story chapter's id, whose file it would share in the quest book; no
    two pages share a place in the order; the pages of a group agree on its title (RLM-712); and a guide's chapter exists
    (RLM-768)."""
    problems: list[Problem] = []
    chapters = {entry.model.id for entry in content.chapters}
    placed: dict[int, str] = {}
    groups: dict[str, tuple[str, str]] = {}  # group id -> its title and the page that gave it first
    for entry in content.quest_pages:
        page = entry.model
        if page.id in chapters:
            problems.append(
                Problem(
                    entry.source,
                    "id",
                    f"{page.id!r} is a story chapter's id (content/chapters/), whose quest book file "
                    f"chapters/{page.id}.json5 the page would share: rename the page",
                )
            )
        if not universe.contains(ITEM_REGISTRY, page.icon):
            problems.append(Problem(entry.source, "icon", _unknown(page.icon, ITEM_REGISTRY, universe)))
        if page.before_chapter is not None and page.before_chapter not in chapters:
            problems.append(
                Problem(
                    entry.source,
                    "before_chapter",
                    f"unknown chapter {page.before_chapter!r} (content/chapters/)",
                )
            )
        if page.order in placed:
            problems.append(
                Problem(
                    entry.source,
                    "order",
                    f"the quest page {placed[page.order]!r} has the order {page.order} already",
                )
            )
        placed.setdefault(page.order, page.id)
        if page.group is not None:
            title = page.group.title.en_us
            first_title, first_page = groups.setdefault(page.group.id, (title, page.id))
            if title != first_title:
                problems.append(
                    Problem(
                        entry.source,
                        "group.title",
                        f"the page {first_page!r} titles the group {page.group.id!r} {first_title!r}: the pages of a "
                        "group write the same title",
                    )
                )
    return problems


def _check_quests(content: Content, universe: IdUniverse) -> list[Problem]:
    """A quest's chapter, page, dependencies, icon, tasks and rewards exist; dependencies form no cycle and lead to no
    repeatable quest; the quests of a page stand apart; a chapter with quests has exactly one quest that completes it, or
    none while it says quests_unfinished; a description's keys are ours; and no two objects of the quest book share an id, which would cost a player's progress (architecture 16)."""
    problems: list[Problem] = []
    chapters = {entry.model.id: entry.model for entry in content.chapters}
    pages = {entry.model.id: entry.model for entry in content.quest_pages}
    realms = {entry.model.id: entry.model for entry in content.realms}
    quests = {entry.model.id: entry for entry in content.quests}
    npc_spells = {f"{MOD_ID}:{entry.model.id}" for entry in content.spells if entry.model.npc_only}
    passive_spells = {f"{MOD_ID}:{entry.model.id}" for entry in content.spells if entry.model.is_passive}
    room_roles = {
        f"{MOD_ID}:{entry.model.id}": {
            room_role(room.model.tags) for room in content.rooms if entry.model.pool in room.model.pools
        }
        for entry in content.dungeons
    }
    guides = content.quest_guides()
    quest_ids = set(quests)
    stat_owners: dict[str, str] = {}
    key_texts = {
        name for entry in content.texts if entry.model.id == KEY_TEXT_GROUP for name in entry.model.texts
    }
    for entry in content.quests:
        quest = entry.model
        if quest.chapter not in chapters:
            problems.append(
                Problem(entry.source, "chapter", f"unknown chapter {quest.chapter!r} (content/chapters/)")
            )
        if quest.page is not None and quest.page not in pages:
            problems.append(
                Problem(entry.source, "page", f"unknown quest page {quest.page!r} (content/quest_pages/)")
            )
        if quest.page in guides:
            problems += _guide_quest_problems(entry.source, quest, guides[quest.page])
        if quest.realm not in realms:
            problems.append(
                Problem(entry.source, "realm", f"unknown realm {quest.realm!r} (content/realms/)")
            )
        problems += _quest_place_level_and_equipment(entry.source, quest, content, universe)
        for i, paragraph in enumerate(quest.description):
            for key in dict.fromkeys(KEY_PLACEHOLDER.findall(paragraph.en_us)):
                if key not in key_texts and key not in PACK_KEYS:
                    problems.append(
                        Problem(
                            entry.source,
                            f"description.{i}",
                            f"unknown key {{key:{key}}}: {key} is no key of content/texts/{KEY_TEXT_GROUP}.yaml "
                            f"or of the pack ({', '.join(PACK_KEYS)})",
                        )
                    )
        for i, dependency in enumerate(quest.dependencies):
            if dependency not in quests:
                problems.append(
                    Problem(
                        entry.source, f"dependencies.{i}", f"unknown quest {dependency!r} (content/quests/)"
                    )
                )
            elif quests[dependency].model.starts_over:
                problems.append(
                    Problem(
                        entry.source,
                        f"dependencies.{i}",
                        f"{dependency!r} is repeatable: it loses its completion whenever it starts over, which would "
                        "lock this quest again",
                    )
                )
        if quest.icon is not None and not universe.contains(ITEM_REGISTRY, quest.icon):
            problems.append(Problem(entry.source, "icon", _unknown(quest.icon, ITEM_REGISTRY, universe)))
        for i, task in enumerate(quest.tasks):
            problems += _quest_task_problems(entry.source, f"tasks.{i}", task, universe)
            if isinstance(task, COUNTER_TASKS):
                problems += _quest_piece_problems(entry.source, f"tasks.{i}", task, content, universe)
                stat = quest_stat(quest.id, task)
                if stat in stat_owners:
                    problems.append(
                        Problem(
                            entry.source,
                            f"tasks.{i}",
                            f"shares the statistic {MOD_ID}:{stat} with {stat_owners[stat]}, so each would count the "
                            "other's progress: give it its own key",
                        )
                    )
                stat_owners.setdefault(stat, f"{entry.source} tasks.{i}")
            if isinstance(task, SpellTaskDef) and task.spell is not None and task.spell in npc_spells:
                problems.append(
                    Problem(entry.source, f"tasks.{i}.spell", f"{task.spell} is npc_only: no player casts it")
                )
            elif isinstance(task, SpellTaskDef) and task.spell is not None and task.spell in passive_spells:
                problems.append(
                    Problem(
                        entry.source,
                        f"tasks.{i}.spell",
                        f"{task.spell} is passive: nobody casts it, so the task never ends",
                    )
                )
            elif isinstance(task, DungeonRoomTaskDef) and task.role not in room_roles.get(
                task.dungeon, {task.role}
            ):
                problems.append(
                    Problem(
                        entry.source,
                        f"tasks.{i}.role",
                        f"no room of {task.dungeon}'s pool has the role {task.role!r}, so the task never ends",
                    )
                )
        for i, reward in enumerate(quest.rewards):
            problems += _quest_reward_problems(entry.source, f"rewards.{i}", reward, universe)
        problems += _buy_quest_problems(entry.source, quest, content, universe, quest_ids)
        problems += _sell_quest_problems(entry.source, quest, content, universe)
    problems += _check_shop_prices(content)
    problems += _quest_cycles(content)
    problems += _check_signet_sources(content)

    # The book's quests: a buy quest stands there once per purchase, each a quest with ids of its own.
    source_of: dict[str, str] = {}
    for entry in content.quests:
        for id_ in purchase_ids(entry.model) or [entry.model.id]:
            source_of.setdefault(id_, entry.source)
    book = content.book_quests()
    by_chapter: dict[str, list[QuestDef]] = {}
    for quest in book:
        by_chapter.setdefault(quest.chapter, []).append(quest)
    by_page: dict[str, list[QuestDef]] = {}
    for quest in book:
        key = chapter_key(quest.chapter) if quest.page is None else page_key(quest.page)
        by_page.setdefault(key, []).append(quest)
    for _, page_quests in sorted(by_page.items()):
        placed: dict[tuple[float, float], str] = {}
        for quest in page_quests:
            position = (quest.position.x, quest.position.y)
            if position in placed:
                which = f"its purchase {quest.purchase} " if quest.purchase > 1 else ""
                problems.append(
                    Problem(
                        source_of[quest.id],
                        "position",
                        f"{which}stands on {placed[position]}'s place on the page {quest.page or quest.chapter!r}: "
                        "quests of a page stand apart"
                        + (
                            f" (a quest that buys something takes a place per purchase, {PURCHASE_SPACING:g} apart "
                            "to the right)"
                            if quest.purchase > 1
                            else ""
                        ),
                    )
                )
            placed.setdefault(position, quest.id)
    for chapter, chapter_quests in sorted(by_chapter.items()):
        completing = [quest.id for quest in chapter_quests if quest.completes_chapter]
        if chapter in chapters and chapters[chapter].quests_unfinished:
            if completing:
                problems.append(
                    Problem(
                        "content/quests/",
                        "",
                        f"{', '.join(completing)} completes the chapter {chapter!r}, which says quests_unfinished: "
                        f"remove that line from content/chapters/{chapter}.yaml",
                    )
                )
        elif len(completing) != 1:
            found = ", ".join(completing) if completing else "none"
            problems.append(
                Problem(
                    "content/quests/",
                    "",
                    f"chapter {chapter!r} needs exactly one quest with completes_chapter: true, its last one, which "
                    f"grants realmforge:{chapter_advancement(chapter)} (found: {found})",
                )
            )

    owners: dict[int, str] = {}
    keys = sorted(by_page)
    keys += sorted({page_group_key(page.group.id) for page in pages.values() if page.group is not None})
    keys += [key for quest in book for key in quest_object_keys(quest)]
    for key in keys:
        object_id_ = object_id(key)
        if object_id_ in owners:
            problems.append(
                Problem(
                    "content/quests/",
                    "",
                    f"{key} and {owners[object_id_]} share the quest book id {code_string(object_id_)}: give one of "
                    "them another key",
                )
            )
        owners.setdefault(object_id_, key)
    return problems


def _guide_quest_problems(source: str, quest: QuestDef, chapter: str) -> list[Problem]:
    """A guide locks its chapter until every quest on it is completed (RLM-768), so each belongs to that chapter and can be
    completed for good."""
    problems: list[Problem] = []
    if quest.chapter != chapter:
        problems.append(
            Problem(
                source,
                "chapter",
                f"the page {quest.page!r} is the guide before {chapter!r}: its quests belong to that chapter",
            )
        )
    for field, why in (
        ("optional", "every quest of a guide locks its chapter, so none is optional"),
        ("repeatable", "a repeatable quest loses its completion, which would lock the chapter again"),
        ("completes_chapter", "a quest before the chapter cannot complete it"),
        ("requires_mandatory", "a quest before the chapter cannot wait for the chapter's quests"),
    ):
        if getattr(quest, field):
            problems.append(Problem(source, field, f"{quest.page!r} is a guide: {why}"))
    return problems


def _check_quest_words(content: Content) -> list[Problem]:
    """The kinds of quest words (ADR 0090) differ in order, colour and words, and every text of the quest book, the
    generated ones' too, writes their words in their own capitals."""
    problems: list[Problem] = []
    owners: dict[tuple[str, object], str] = {}
    for entry in content.quest_words:
        kind = entry.model
        keys: list[tuple[str, object]] = [("order", kind.order), ("color", kind.color)]
        keys += [("words", word.lower()) for word in kind.words]
        for field, value in keys:
            if (field, value) in owners:
                other = owners[(field, value)]
                problems.append(Problem(entry.source, field, f"{value} belongs to {other} already"))
            owners.setdefault((field, value), kind.id)
    words = QuestWords(content)
    texts: list[tuple[str, str, str, list[str]]] = []  # source, field, text, plain words
    for quest_entry in content.quests:
        quest = quest_entry.model
        plain = quest.plain_words
        texts += [(quest_entry.source, field, text.en_us, plain) for field, text in quest.texts()]
        problems += [
            Problem(quest_entry.source, "plain_words", f"{word!r} is no word of content/quest_words/")
            for word in plain
            if not words.knows(word)
        ]
    for page in content.quest_pages:
        texts.append((page.source, "title", page.model.title.en_us, []))
        if page.model.subtitle is not None:
            texts.append((page.source, "subtitle", page.model.subtitle.en_us, []))
    # The titles of structure tasks name these places.
    texts += [(entry.source, "name", entry.model.name.en_us, []) for entry in content.structures]
    for group in content.texts:
        if group.model.id == QUEST_TEXT_GROUP:
            texts += [
                (group.source, f"texts.{name}", text.en_us, []) for name, text in group.model.texts.items()
            ]
    for source, field, text, plain in texts:
        for written, right in words.wrong_capitals(text, plain):
            problems.append(
                Problem(
                    source,
                    field,
                    f"write {right!r}, not {written!r} (content/quest_words/), or name it in the quest's plain_words "
                    "if it is meant as an everyday word",
                )
            )
    return problems


def _buy_quest_problems(
    source: str, quest: QuestDef, content: Content, universe: IdUniverse, quest_ids: set[str]
) -> list[Problem]:
    """A quest that buys something (Q1-4): the item exists, our coins pay each of its prices exactly, and none of the quests
    it becomes in the book (``<id>_2``, ``<id>_3``, one per purchase) takes another quest's id."""
    if quest.buy is None:
        return []
    problems: list[Problem] = []
    if not universe.contains(ITEM_REGISTRY, quest.buy.item):
        problems.append(Problem(source, "buy.item", _unknown(quest.buy.item, ITEM_REGISTRY, universe)))
    unpayable = next((price for price in quest.buy.prices() if not _payable(price, content)), None)
    if unpayable is not None:
        problems.append(
            Problem(
                source,
                "buy.price",
                f"our coins cannot pay {unpayable} exactly: a price is paid in the coins of content/items/ "
                "(an item's coin), the smallest worth 1",
            )
        )
    for id_ in purchase_ids(quest)[1:]:
        if id_ in quest_ids:
            problems.append(
                Problem(
                    source,
                    "buy.limit",
                    f"its purchases are the quests {', '.join(purchase_ids(quest))} in the book, and {id_} is "
                    "another quest's id: rename one of the two",
                )
            )
    return problems


def _payable(amount: int, content: Content) -> bool:
    """Whether our coins make up ``amount`` copper exactly."""
    values = [value for _, value in content.coins()]
    return sum(n * value for n, value in zip(split(amount, values), values, strict=True)) == amount


def _sell_quest_problems(
    source: str, quest: QuestDef, content: Content, universe: IdUniverse
) -> list[Problem]:
    """A quest that sells something (RLM-886): the item exists and is no coin, and our coins pay its price exactly."""
    if quest.sell is None:
        return []
    problems: list[Problem] = []
    if not universe.contains(ITEM_REGISTRY, quest.sell.item):
        problems.append(Problem(source, "sell.item", _unknown(quest.sell.item, ITEM_REGISTRY, universe)))
    if quest.sell.item in {coin for coin, _ in content.coins()}:
        problems.append(
            Problem(
                source,
                "sell.item",
                f"{quest.sell.item} is a coin: coins are what a sale pays, never what it takes",
            )
        )
    if not _payable(quest.sell.pays, content):
        problems.append(
            Problem(
                source,
                "sell.pays",
                f"our coins cannot pay {quest.sell.pays} exactly: a sale pays in the coins of content/items/ "
                "(an item's coin), the smallest worth 1",
            )
        )
    return problems


def _check_shop_prices(content: Content) -> list[Problem]:
    """Nothing is bought for less than it sells for (RLM-886), or buying and selling it in turn would make coins out of
    nothing: every buy quest of an item asks more per piece, at its first paid purchase, its lowest price, than any sell
    quest pays. A free first purchase does not count, since a player gets it once."""
    problems: list[Problem] = []
    for sale in content.quests:
        sell = sale.model.sell
        if sell is None:
            continue
        for purchase in content.quests:
            buy = purchase.model.buy
            if buy is None or buy.item != sell.item:
                continue
            # Per piece, without fractions: price / count <= pays / count.
            if buy.price * sell.count <= sell.pays * buy.count:
                problems.append(
                    Problem(
                        sale.source,
                        "sell.pays",
                        f"{sale.model.id!r} pays {sell.pays} copper for {sell.count} {sell.item}, and "
                        f"{purchase.model.id!r} asks {buy.price} copper for {buy.count}: a piece must cost more than "
                        "it sells for",
                    )
                )
    return problems


def _check_signet_sources(content: Content) -> list[Problem]:
    """The signet source check (realm portal design, "Data"; RLM-424): a realm's signet that a quest hands out, a
    reward a player gets once, also has a renewable source, so a lost signet never locks its player out: its own
    recipe or a recipe of content/recipes/, a quest that buys it (the shop) or gives it repeatedly, or the guaranteed
    drop of a boss, which a player can fight again. A signet that no quest gives yet is not in play and is not
    checked."""
    problems: list[Problem] = []
    boss_mobs = {entry.model.entity for entry in content.bosses}
    quests_by_source = {entry.source: entry.model for entry in content.quests}
    guaranteed: set[str] = set()
    for entry in content.mobs:
        if f"{MOD_ID}:{entry.model.id}" in boss_mobs:
            guaranteed |= {
                drop.item for drop in entry.model.loot if drop.chance_percent >= 100 and drop.count.min >= 1
            }
    for realm in content.realms:
        signet = realm.model.signet
        if signet is None:
            continue
        given = [
            (entry.source, i)
            for entry in content.quests
            for i, reward in enumerate(entry.model.rewards)
            if isinstance(reward, ItemRewardDef) and reward.item == signet
        ]
        if not given:
            continue
        crafted = any(
            f"{MOD_ID}:{entry.model.id}" == signet and entry.model.recipe is not None
            for entry in content.items
        ) or any(entry.model.result == signet for entry in content.recipes)
        bought = any(
            entry.model.buy is not None and entry.model.buy.item == signet for entry in content.quests
        ) or any(quests_by_source[source].repeatable for source, _ in given)
        if crafted or bought or signet in guaranteed:
            continue
        for source, i in given:
            problems.append(
                Problem(
                    source,
                    f"rewards.{i}.item",
                    f"{signet}, the signet of the realm {realm.model.id!r}, comes only from a quest's reward, which a "
                    "player gets once: a lost signet needs a renewable source, a recipe, a quest that buys it (buy) "
                    "or a boss's drop at 100 percent (realm portal design, the signet source check)",
                )
            )
    return problems


def _quest_place_level_and_equipment(
    source: str, quest: QuestDef, content: Content, universe: IdUniverse
) -> list[Problem]:
    """The place's structure and a boss quest's equipment exist, and the level lies in the realm's level band and below
    the cap the quest's chapter leaves."""
    problems: list[Problem] = []
    unknown = _unknown_structure(quest.place.structure, universe) if quest.place is not None else None
    if unknown is not None:
        problems.append(Problem(source, "place.structure", unknown))
    for i, item in enumerate(quest.equipment):
        if not universe.contains(ITEM_REGISTRY, item):
            problems.append(Problem(source, f"equipment.{i}", _unknown(item, ITEM_REGISTRY, universe)))
    if quest.level is not None:
        realm = next((entry.model for entry in content.realms if entry.model.id == quest.realm), None)
        if (
            realm is not None
            and realm.levels is not None
            and not realm.levels[0] <= quest.level <= realm.levels[1]
        ):
            problems.append(
                Problem(
                    source,
                    "level",
                    f"level {quest.level} lies outside {quest.realm}'s level band {realm.levels[0]}-{realm.levels[1]}",
                )
            )
        chapter = next((entry.model for entry in content.chapters if entry.model.id == quest.chapter), None)
        if chapter is not None and quest.level > chapter.completed_level_cap:
            problems.append(
                Problem(
                    source,
                    "level",
                    f"level {quest.level} lies above {quest.chapter}'s cap once completed, "
                    f"{chapter.completed_level_cap}: a player on its page never gets there",
                )
            )
    return problems


def _quest_piece_problems(
    source: str, path: str, task: CounterTaskDef, content: Content, universe: IdUniverse
) -> list[Problem]:
    """A counted task's ``piece`` is part of the id of a template its structures can be built from (RLM-716): of one of
    the pack mod that brings the structure, or of the structure's namespace. It stays unchecked where the ids say
    nothing: a tag of another mod or of vanilla names no structures here, and a structure may bring no template."""
    if isinstance(task, BlockBreakTaskDef) or task.piece is None:
        return []
    places = {world_structure_tag(entry.model.id): entry.model.structures for entry in content.structures}
    templates: set[str] = set()
    for reference in task.structure if isinstance(task.structure, list) else [task.structure]:
        if reference.startswith("#") and reference not in places:
            return []
        for structure in places.get(reference, [reference]):
            known = universe.templates_near(structure)
            if not known:
                return []
            templates |= known
    if any(task.piece in template for template in templates):
        return []
    message = f"no structure template's id contains {task.piece!r}"
    close = difflib.get_close_matches(task.piece, {template.split(":", 1)[1] for template in templates}, n=3)
    if close:
        message += f" (did you mean: {', '.join(close)}?)"
    return [Problem(source, f"{path}.piece", message)]


def _quest_task_problems(source: str, path: str, task: TaskDef, universe: IdUniverse) -> list[Problem]:
    if isinstance(task, (StructureTaskDef, *COUNTER_TASKS)):
        listed = isinstance(task.structure, list)
        structures = task.structure if isinstance(task.structure, list) else [task.structure]
        problems = [
            Problem(source, f"{path}.structure" + (f".{i}" if listed else ""), message)
            for i, structure in enumerate(structures)
            if structure is not None and (message := _unknown_structure(structure, universe)) is not None
        ]
    else:
        problems = []
    tags: list[tuple[str, str, str]] = []  # field, tag, registry
    match task:
        case KillTaskDef() | StructureKillTaskDef() if task.entity_tag is not None:
            tags.append(("entity_tag", task.entity_tag, ENTITY_TYPE_REGISTRY))
        case BlockBreakTaskDef() if task.block_tag is not None:
            tags.append(("block_tag", task.block_tag, BLOCK_REGISTRY))
    problems += [
        Problem(source, f"{path}.{field}", message)
        for field, tag, registry in tags
        if (message := _unknown_tag(tag, registry, universe)) is not None
    ]
    references: list[tuple[str, str, str]] = []  # field, id, registry
    match task:
        case ItemTaskDef():
            references.append(("item", task.item, ITEM_REGISTRY))
        case AdvancementTaskDef():
            references.append(("advancement", task.advancement, ADVANCEMENT_REGISTRY))
        case StatTaskDef():
            references.append(("stat", task.stat, CUSTOM_STAT_REGISTRY))
        case KillTaskDef() | StructureKillTaskDef() if task.entity is not None:
            references.append(("entity", task.entity, ENTITY_TYPE_REGISTRY))
        case BlockBreakTaskDef() if task.block is not None:
            references.append(("block", task.block, BLOCK_REGISTRY))
        case DimensionTaskDef():
            references.append(("dimension", task.dimension, DIMENSION_REGISTRY))
        case DungeonTaskDef() if task.dungeon is not None:
            references.append(("dungeon", task.dungeon, DUNGEON_TYPE_REGISTRY))
        case DungeonRoomTaskDef():
            references.append(("dungeon", task.dungeon, DUNGEON_TYPE_REGISTRY))
        case BossTaskDef():
            references.append(("boss", task.boss, BOSS_REGISTRY))
        case SpellTaskDef() if task.spell is not None:
            references.append(("spell", task.spell, SPELL_REGISTRY))
    return problems + [
        Problem(source, f"{path}.{field}", _unknown(id_, registry, universe))
        for field, id_, registry in references
        if not universe.contains(registry, id_)
    ]


def _quest_reward_problems(source: str, path: str, reward: RewardDef, universe: IdUniverse) -> list[Problem]:
    match reward:
        case ItemRewardDef() if not universe.contains(ITEM_REGISTRY, reward.item):
            return [Problem(source, f"{path}.item", _unknown(reward.item, ITEM_REGISTRY, universe))]
        case AdvancementRewardDef():
            advancement = reward.advancement
            if advancement.startswith(f"{MOD_ID}:{chapter_advancement('')}"):
                return [
                    Problem(
                        source,
                        f"{path}.advancement",
                        "a chapter's advancement comes from completes_chapter: true on the chapter's last quest",
                    )
                ]
            if not advancement.startswith(f"{MOD_ID}:"):
                return [
                    Problem(
                        source,
                        f"{path}.advancement",
                        f"{advancement!r} is not ours: a quest grants only our own advancements (realmforge:...)",
                    )
                ]
            if not universe.contains(ADVANCEMENT_REGISTRY, advancement):
                return [
                    Problem(
                        source, f"{path}.advancement", _unknown(advancement, ADVANCEMENT_REGISTRY, universe)
                    )
                ]
    return []


def _quest_cycles(content: Content) -> list[Problem]:
    """Quests whose dependencies, a final boss quest's mandatory quests and a guide's lock included, lead back to themselves: FTB Quests
    could never open them."""
    entries = {entry.model.id: entry for entry in content.quests}
    models = with_guides((entry.model for entry in content.quests), content.quest_guides())
    dependencies = {quest.id: quest_dependencies(quest, models) for quest in models}
    done: set[str] = set()
    cycles: set[tuple[str, ...]] = set()
    # A depth-first walk with its own stack (a campaign's chains can be longer than Python's recursion limit): the
    # path, and for each quest on it the dependencies still to follow.
    for start_id in sorted(entries):
        if start_id in done:
            continue
        path: list[str] = [start_id]
        pending: list[list[str]] = [list(dependencies[start_id])]
        while path:
            if not pending[-1]:
                done.add(path.pop())
                pending.pop()
                continue
            dependency = pending[-1].pop(0)
            if dependency not in entries or dependency in done:
                continue
            if dependency in path:
                cycle = path[path.index(dependency) :]
                first = cycle.index(min(cycle))
                cycles.add(tuple(cycle[first:] + cycle[:first]))
                continue
            path.append(dependency)
            pending.append(list(dependencies[dependency]))
    return [
        Problem(
            entries[cycle[0]].source,
            "dependencies",
            f"the dependencies form a cycle, so no quest of it can open (each waits for the next): "
            f"{' -> '.join((*cycle, cycle[0]))}",
        )
        for cycle in sorted(cycles)
    ]


def _check_kill_xp_multipliers(content: Content, universe: IdUniverse) -> list[Problem]:
    """Each entry names an entity type that exists, no two name the same one, and only slimes and magma cubes give
    by size (architecture 10.2)."""
    problems: list[Problem] = []
    seen: dict[str, str] = {}
    sized = [*SIZED_ENTITY_TYPES] + [
        mob_id(entry.model.id) for entry in content.mobs if entry.model.archetype == SLIME
    ]
    for entry in content.kill_xp_multipliers:
        entity = entry.model.entity
        if not universe.contains(ENTITY_TYPE_REGISTRY, entity):
            problems.append(Problem(entry.source, "entity", _unknown(entity, ENTITY_TYPE_REGISTRY, universe)))
        if entity in seen:
            problems.append(
                Problem(
                    entry.source, "entity", f"{entity} already has a kill XP multiplier in {seen[entity]}"
                )
            )
        seen.setdefault(entity, entry.source)
        if entry.model.by_size and entity not in sized:
            problems.append(
                Problem(
                    entry.source,
                    "by_size",
                    f"only {', '.join(sized)} have a size; {entity} gives by multiplier alone",
                )
            )
    return problems


def _check_enchantments(content: Content, universe: IdUniverse) -> list[Problem]:
    """An enchantment's item tag, damage type tag and enchantment tags exist (architecture 13, RLM-537)."""
    problems: list[Problem] = []
    for entry in content.enchantments:
        model = entry.model
        if not universe.contains_tag(ITEM_REGISTRY, model.supported_items):
            problems.append(
                Problem(entry.source, "supported_items", f"unknown item tag #{model.supported_items}")
            )
        if not universe.contains_tag(DAMAGE_TYPE_REGISTRY, model.protection.against):
            problems.append(
                Problem(
                    entry.source, "protection.against", f"unknown damage type tag #{model.protection.against}"
                )
            )
        for n, tag in enumerate(model.tags):
            if not universe.contains_tag(ENCHANTMENT_REGISTRY, tag):
                problems.append(Problem(entry.source, f"tags.{n}", f"unknown enchantment tag #{tag}"))
    return problems


def _check_apotheosis(content: Content, universe: IdUniverse, paths: RepoPaths) -> list[Problem]:
    """Apotheosis's data, fitted (ADR 0063, architecture 19.4): every changed entry, remap and removed recipe names
    something Apotheosis or vanilla has, a replaced field keeps Apotheosis's loot categories, rarities and affixes,
    and no remapped stat is left where no remap applies (``realmforge_tools/apotheosis.py``)."""
    try:
        snapshot = load_snapshot(paths)
    except FileNotFoundError as e:
        return [Problem(paths.rel(paths.id_universe), "", str(e))]
    problems = list(fit(content, snapshot).problems)
    attributes = universe.registries.get(ATTRIBUTE_REGISTRY, set()) | _snapshot_attributes(snapshot)
    for entry in [*content.apotheosis_affixes, *content.apotheosis_gems, *content.apotheosis_tier_augments]:
        problems += _check_replaced_fields(entry, snapshot, attributes)
    stats = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.stats}
    problems += _check_new_affixes(content, stats)
    problems += _check_gem_bonuses(content, attributes, stats)
    problems += _check_gem_rewards(content, snapshot)
    for entry in content.apotheosis_affixes:
        target = entry.model.to_attribute
        if target is None:
            continue
        if not universe.contains(ATTRIBUTE_REGISTRY, target):
            problems.append(
                Problem(entry.source, "to_attribute", _unknown(target, ATTRIBUTE_REGISTRY, universe))
            )
        elif target not in stats or not stats[target].percent:
            # Apotheosis's reduction is a share, so only a share of ours takes its values unchanged.
            problems.append(
                Problem(
                    entry.source,
                    "to_attribute",
                    f"{target} must be one of our stats that is a share (content/stats/, max_percent)",
                )
            )
    seen: dict[str, str] = {}
    for entry in content.apotheosis_stat_remaps:
        remap = entry.model
        if remap.source in seen:
            problems.append(
                Problem(entry.source, "source", f"{remap.source} is already remapped by {seen[remap.source]}")
            )
        seen.setdefault(remap.source, entry.source)
        if remap.target is not None and not universe.contains(ATTRIBUTE_REGISTRY, remap.target):
            problems.append(
                Problem(entry.source, "target", _unknown(remap.target, ATTRIBUTE_REGISTRY, universe))
            )
    replaced = {entry.model.replaces: entry.source for entry in content.recipes}
    removed: dict[str, str] = {}
    for entry in content.recipe_removals:
        for n, recipe in enumerate(entry.model.recipes):
            location = f"recipes.{n}"
            if recipe.startswith(f"{MOD_ID}:"):
                problems.append(
                    Problem(
                        entry.source, location, f"{recipe} is our own: change the item's or block's recipe"
                    )
                )
            elif recipe not in snapshot.recipes and not universe.contains(RECIPE_REGISTRY, recipe):
                problems.append(
                    Problem(
                        entry.source,
                        location,
                        f"neither vanilla, Apotheosis {snapshot.version} nor a mod of the pack snapshot has a "
                        f"recipe {recipe}",
                    )
                )
            if recipe in removed:
                problems.append(
                    Problem(entry.source, location, f"{recipe} is already removed by {removed[recipe]}")
                )
            removed.setdefault(recipe, entry.source)
            if recipe in replaced:
                problems.append(Problem(entry.source, location, f"{replaced[recipe]} replaces {recipe}"))
        for n, item in enumerate(entry.model.hide_items):
            if item.startswith(f"{MOD_ID}:"):
                problems.append(
                    Problem(entry.source, f"hide_items.{n}", f"{item} is our own: remove it from content/")
                )
            elif not universe.contains(ITEM_REGISTRY, item):
                problems.append(
                    Problem(entry.source, f"hide_items.{n}", _unknown(item, ITEM_REGISTRY, universe))
                )
    return problems


def _check_new_affixes(content: Content, stats: dict[str, StatDef]) -> list[Problem]:
    """Affixes of our own add a stat of ours on a loot category of ours, a share's values are fractions, and a category
    that ``no_affixes`` says has no affix has none: its slots are gone, so an affix listing it would never roll."""
    problems: list[Problem] = []
    empty = {
        entry.model.category: entry.source
        for entry in content.apotheosis_rarity_overrides
        if entry.model.no_affixes
    }

    def check_category(source: str, location: str, category: str) -> None:
        if category in empty:
            problems.append(
                Problem(
                    source,
                    location,
                    f"{category} rolls no affix: {empty[category]} says no_affixes, so replace it with the "
                    "category's slots",
                )
            )

    for entry in content.apotheosis_new_affixes:
        model = entry.model
        if model.stat not in stats:
            problems.append(
                Problem(entry.source, "stat", f"{model.stat} must be one of our stats (content/stats/)")
            )
        elif stats[model.stat].percent:
            for rarity, value in model.values.items():
                highest = value if isinstance(value, float | int) else value.max
                if highest > 1:
                    problems.append(
                        Problem(
                            entry.source,
                            f"values.{rarity}",
                            f"{model.stat} is a share, so its values are fractions: 3 % is 0.03, not {highest}",
                        )
                    )
        for n, category in enumerate(model.categories):
            if category not in OUR_LOOT_CATEGORIES:
                problems.append(
                    Problem(
                        entry.source,
                        f"categories.{n}",
                        f"{category} is not a loot category of ours; we have {', '.join(OUR_LOOT_CATEGORIES)}",
                    )
                )
            check_category(entry.source, f"categories.{n}", category)
    for entry in content.apotheosis_affixes:
        for name in ("categories", "types"):
            listed = entry.model.replace.get(name)
            for n, category in enumerate(listed if isinstance(listed, list) else []):
                check_category(entry.source, f"replace.{name}.{n}", str(category))
    return problems


def _check_gem_bonuses(content: Content, attributes: set[str], stats: dict[str, StatDef]) -> list[Problem]:
    """A gem's extra bonuses of our own (RLM-547) name stats that exist, a stat of ours as architecture 8.2 counts it
    (``add_value`` for flat points and for a share, ``add_multiplied_base`` for a percent on points; a share's values
    are fractions), and every gem class has a name (``_gem_class_unnamed``). A ``like`` copy is Apotheosis's own
    bonus, which ``fit`` checks."""
    problems: list[Problem] = []

    def names(group: str) -> set[str]:
        return {name for entry in content.texts if entry.model.id == group for name in entry.model.texts}

    classes = names(GEM_CLASS_TEXTS)
    plurals = names(LOOT_CATEGORY_TEXTS)
    for entry in content.apotheosis_gem_bonuses:
        for n, bonus in enumerate(entry.model.bonuses):
            location = f"bonuses.{n}"
            name = _gem_class_unnamed(bonus, classes, plurals)
            if name is not None:
                problems.append(Problem(entry.source, f"{location}.gem_class", name))
            for m, modifier in enumerate(bonus.modifier_list):
                where = f"{location}.modifiers.{m}" if bonus.modifiers is not None else location
                if modifier.attribute not in attributes:
                    problems.append(
                        Problem(
                            entry.source, f"{where}.attribute", f"unknown attribute {modifier.attribute!r}"
                        )
                    )
                    continue
                stat = stats.get(modifier.attribute)
                if stat is None:
                    continue
                if modifier.operation == "add_multiplied_total" or (
                    stat.percent and modifier.operation != "add_value"
                ):
                    kind = "a share: a percent of it is an add_value" if stat.percent else "points"
                    problems.append(
                        Problem(
                            entry.source,
                            f"{where}.operation",
                            f"{modifier.attribute} is {kind} (architecture 8.2): add_value"
                            + ("" if stat.percent else ", or add_multiplied_base for a percent")
                            + f", not {modifier.operation}",
                        )
                    )
                if stat.percent and modifier.operation == "add_value":
                    highest = max(abs(value) for value in modifier.values.values())
                    if highest > 1:
                        problems.append(
                            Problem(
                                entry.source,
                                f"{where}.values",
                                f"{modifier.attribute} is a share, so its values are fractions: 5 % is 0.05, not "
                                f"{highest:g}",
                            )
                        )
    return problems


def _check_gem_rewards(content: Content, snapshot: Snapshot) -> list[Problem]:
    """A quest's gem is one of Apotheosis's that content/apotheosis_gems/ leaves on, at a purity it exists in."""
    problems: list[Problem] = []
    changes = {entry.model.gem: entry.model for entry in content.apotheosis_gems}
    for entry in content.quests:
        for i, reward in enumerate(entry.model.rewards):
            if not isinstance(reward, GemRewardDef):
                continue
            gem = snapshot.entry("gems", reward.gem)
            change = changes.get(reward.gem)
            if gem is None:
                known = ", ".join(sorted(snapshot.entries["gems"]))
                problems.append(
                    Problem(entry.source, f"rewards.{i}.gem", f"unknown gem {reward.gem!r} (one of {known})")
                )
                continue
            if change is not None and change.disabled:
                problems.append(
                    Problem(
                        entry.source,
                        f"rewards.{i}.gem",
                        f"{reward.gem} is switched off (content/apotheosis_gems/)",
                    )
                )
                continue
            lowest = (gem | (change.replace if change is not None else {})).get("min_purity", PURITIES[0])
            if PURITIES.index(reward.purity) < PURITIES.index(lowest):
                problems.append(
                    Problem(
                        entry.source,
                        f"rewards.{i}.purity",
                        f"{reward.gem} exists from {lowest} up, not as {reward.purity}",
                    )
                )
    return problems


def _gem_class_unnamed(bonus: ExtraGemBonusDef, classes: set[str], plurals: set[str]) -> str | None:
    """Why the tooltip would show an extra bonus's gem class by its raw key, or None when it has a name: one category of
    ours is named by its loot category's plural, one of Apotheosis's by Apotheosis's lang, several by our text
    (``schema/apotheosis.py``, ``GEM_CLASS_TEXTS``)."""
    key = bonus.class_key
    if isinstance(bonus.gem_class, GemClassDef):
        if key in classes:
            return None
        return (
            f"gem class {key} has no name: {key} in content/texts/{GEM_CLASS_TEXTS}.yaml (gem tooltips read "
            f"gem_class.{MOD_ID}.{key})"
        )
    if bonus.gem_class.startswith(f"{MOD_ID}:"):
        if f"{key}.plural" in plurals:
            return None
        return (
            f"{bonus.gem_class} has no plural to name its gem class by: {key}.plural in "
            f"content/texts/{LOOT_CATEGORY_TEXTS}.yaml (gem tooltips read gem_class.{key})"
        )
    if bonus.gem_class in APOTHEOSIS_NAMED_GEM_CLASSES:
        return None
    return (
        f"Apotheosis's lang names no gem class gem_class.{key}: give {bonus.gem_class} a gem class of ours with "
        "another category, {key, types}"
    )


def _apothic_attributes(paths: RepoPaths) -> set[str]:
    """The stats of Apothic Attributes that Apotheosis's data names (ADR 0085). Empty without the snapshot, whose
    absence ``_check_apotheosis`` reports."""
    try:
        snapshot = load_snapshot(paths)
    except FileNotFoundError:
        return set()
    return {id_ for id_ in _snapshot_attributes(snapshot) if id_.startswith(APOTHIC_ATTRIBUTES)}


def _snapshot_attributes(snapshot: Snapshot) -> set[str]:
    """Every attribute Apotheosis's own data names: Apothic Attributes' are not in the ID universe."""
    found: set[str] = set()

    def visit(value: object, name: str = "") -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                visit(item, key)
        elif isinstance(value, list):
            for item in value:
                visit(item, name)
        elif isinstance(value, str) and name in ("attribute", "attributes"):
            found.add(value)

    for kind in snapshot.entries.values():
        visit(kind)
    return found


def _check_replaced_fields(
    entry: Entry[ApotheosisEntryDef], snapshot: Snapshot, attributes: set[str]
) -> list[Problem]:
    """The fields an entry replaces that name loot categories, rarities, affixes or an attribute name ones that
    exist."""
    problems: list[Problem] = []
    model = entry.model
    for name, value in model.replace.items():
        location = f"replace.{name}"
        if name in ("categories", "types") and isinstance(value, list):
            for n, category in enumerate(value):
                if category in CURIOS_LOOT_CATEGORIES:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{location}.{n}",
                            f"{category} exists only with Curios, which the pack lacks: Apotheosis would skip the "
                            "whole entry",
                        )
                    )
                elif category not in LOOT_CATEGORIES and category not in OUR_LOOT_CATEGORIES:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{location}.{n}",
                            f"unknown loot category {category!r}; Apotheosis has {', '.join(LOOT_CATEGORIES)}, and we "
                            f"have {', '.join(OUR_LOOT_CATEGORIES)}",
                        )
                    )
        elif name == "values" and model.KIND == "affixes" and isinstance(value, dict):
            unknown = sorted(set(value) - set(RARITIES))
            if unknown:
                problems.append(
                    Problem(
                        entry.source,
                        location,
                        f"unknown rarities {', '.join(unknown)}; Apotheosis has {', '.join(RARITIES)}",
                    )
                )
        elif name == "definition" and model.KIND == "affixes" and isinstance(value, dict):
            exclusive = value.get("exclusive_set", [])
            for n, affix in enumerate(exclusive if isinstance(exclusive, list) else []):
                if affix == model.target:
                    problems.append(
                        Problem(
                            entry.source, f"{location}.exclusive_set.{n}", f"{affix} cannot exclude itself"
                        )
                    )
                elif snapshot.entry("affixes", str(affix)) is None:
                    problems.append(
                        Problem(
                            entry.source,
                            f"{location}.exclusive_set.{n}",
                            f"Apotheosis {snapshot.version} has no affix {affix}",
                        )
                    )
        elif name == "attribute" and isinstance(value, str) and value not in attributes:
            problems.append(Problem(entry.source, location, f"unknown attribute {value!r}"))
        elif name == "bonuses" and model.KIND == "gems":
            # A gem's bonuses name their stats inside: an attribute bonus's attribute, a multi-attribute bonus's
            # modifiers' and an all-stats bonus's list (Royalty's caster stats, RLM-548).
            problems += [
                Problem(entry.source, f"{location}{where}", f"unknown attribute {attribute!r}")
                for where, attribute in _named_attributes(value)
                if attribute not in attributes
            ]
    return problems


def _named_attributes(value: object, path: str = "") -> list[tuple[str, str]]:
    """Every (path, attribute) a piece of Apotheosis data names in an ``attribute`` or ``attributes`` field."""
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "attribute" and isinstance(item, str):
                found.append((f"{path}.{key}", item))
            elif key == "attributes" and isinstance(item, list):
                found += [(f"{path}.{key}.{n}", str(a)) for n, a in enumerate(item)]
            else:
                found += _named_attributes(item, f"{path}.{key}")
    elif isinstance(value, list):
        for n, item in enumerate(value):
            found += _named_attributes(item, f"{path}.{n}")
    return found


def _core_mod_worldgen(paths: RepoPaths) -> dict[str, set[str]]:
    """Worldgen entries the core mod ships in its own resources (realmforge:instances, ADR 0019), by directory."""
    found: dict[str, set[str]] = {}
    data_root = paths.mod_resources / "data" / MOD_ID
    for directory in WORLDGEN_REGISTRIES:
        folder = data_root / data_path(directory)
        if folder.is_dir():
            found[directory] = {file.stem for file in folder.glob("*.json")}
    return found


def _add_core_mod_worldgen(universe: IdUniverse, paths: RepoPaths) -> None:
    for directory, ids in _core_mod_worldgen(paths).items():
        for id_ in ids:
            universe.add(WORLDGEN_REGISTRIES[directory], f"{MOD_ID}:{id_}")


def _check_worldgen_clashes(content: Content, paths: RepoPaths) -> list[Problem]:
    core = _core_mod_worldgen(paths)
    return [
        Problem(
            file.source,
            "",
            f"{MOD_ID}:{file.id} already exists in the core mod's resources "
            f"(mod/src/main/resources/data/{MOD_ID}/{data_path(file.directory)}/{file.id}.json)",
        )
        for file in content.worldgen
        if file.id in core.get(file.directory, set())
    ]


def _unknown_effect_or_tag(reference: str, universe: IdUniverse) -> str | None:
    """Why a status effect or a status effect tag (``#`` first, RLM-601) is not in the ID universe, or None when it
    is."""
    if not reference.startswith("#"):
        return (
            None
            if universe.contains(MOB_EFFECT_REGISTRY, reference)
            else _unknown(reference, MOB_EFFECT_REGISTRY, universe)
        )
    return _unknown_tag(reference.removeprefix("#"), MOB_EFFECT_REGISTRY, universe)


def _unknown_structure(reference: str, universe: IdUniverse) -> str | None:
    """Why a structure or a structure tag (``#`` first) is not in the ID universe, or None when it is."""
    if not reference.startswith("#"):
        return (
            None
            if universe.contains(WORLDGEN_STRUCTURE_REGISTRY, reference)
            else _unknown(reference, WORLDGEN_STRUCTURE_REGISTRY, universe)
        )
    return _unknown_tag(reference.removeprefix("#"), WORLDGEN_STRUCTURE_REGISTRY, universe)


def _unknown_tag(tag: str, registry: str, universe: IdUniverse) -> str | None:
    """Why a tag (its id, without ``#``) is not in the ID universe, or None when it is."""
    if universe.contains_tag(registry, tag):
        return None
    message = f"unknown tag {'#' + tag!r} in registry {registry}"
    close = difflib.get_close_matches(tag, universe.tags.get(registry, set()), n=3)
    if close:
        message += f" (did you mean: {', '.join('#' + match for match in close)}?)"
    return message


def _unknown(id_: str, registry: str, universe: IdUniverse) -> str:
    message = f"unknown id {id_!r} in registry {registry}"
    close = difflib.get_close_matches(id_, universe.registries.get(registry, set()), n=3)
    if close:
        message += f" (did you mean: {', '.join(close)}?)"
    return message
