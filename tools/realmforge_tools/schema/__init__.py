"""Pydantic models for every content type in ``content/``.

Each content type maps a directory under ``content/`` to a model. Models are strict: unknown keys and
wrong types are errors. JSON Schemas for editor completion are generated from them into ``tools/schemas/``.
"""

from dataclasses import dataclass

from realmforge_tools.schema.apotheosis import (
    ApotheosisAffixDef,
    ApotheosisGemBonusesDef,
    ApotheosisGemDef,
    ApotheosisNewAffixDef,
    ApotheosisRarityDef,
    ApotheosisRarityOverrideDef,
    ApotheosisStatRemapDef,
    ApotheosisTierAugmentDef,
    RecipeRemovalDef,
)
from realmforge_tools.schema.block import BlockDef
from realmforge_tools.schema.boss import BossDef
from realmforge_tools.schema.chapter import ChapterDef
from realmforge_tools.schema.character import ClassDef, RaceDef
from realmforge_tools.schema.container_loot import ContainerLootDef, ContainerLootFileDef
from realmforge_tools.schema.curve import CurveDef
from realmforge_tools.schema.dimension_rules import DimensionRulesDef
from realmforge_tools.schema.dungeon import DungeonTypeDef
from realmforge_tools.schema.effect import EffectDef
from realmforge_tools.schema.enchantment import EnchantmentDef
from realmforge_tools.schema.item import ItemDef
from realmforge_tools.schema.kill_xp_multiplier import KillXpMultiplierDef
from realmforge_tools.schema.merchant import MerchantDef
from realmforge_tools.schema.mob import MobDef
from realmforge_tools.schema.mob_loot import MobLootDef
from realmforge_tools.schema.netherite_upgrade import NetheriteUpgradeDef
from realmforge_tools.schema.quest import QuestDef
from realmforge_tools.schema.quest_page import QuestPageDef
from realmforge_tools.schema.quest_words import QuestWordsDef
from realmforge_tools.schema.realm import RealmDef
from realmforge_tools.schema.recipe import RecipeOverrideDef
from realmforge_tools.schema.room_spec import RoomSpecDef, RoomThemeDef
from realmforge_tools.schema.sound import SoundGroupDef
from realmforge_tools.schema.spell import SpellDef
from realmforge_tools.schema.spell_school import SpellSchoolDef
from realmforge_tools.schema.spell_visuals import (
    ParticleDef,
    SpellLookDef,
    SpellModelDef,
    SpellTrajectoryDef,
)
from realmforge_tools.schema.stat import StatDef
from realmforge_tools.schema.stat_rule import StatRuleDef
from realmforge_tools.schema.text import TextGroupDef
from realmforge_tools.schema.world_structure import StructureGroupDef, WorldStructureDef

# content/<directory> -> model. One YAML file per entry; the file name (without .yaml) must equal the id.
CONTENT_TYPES: dict[str, type] = {
    "items": ItemDef,
    "blocks": BlockDef,
    "curves": CurveDef,
    "stats": StatDef,
    "stat_rules": StatRuleDef,
    "spell_schools": SpellSchoolDef,
    "dimensions": DimensionRulesDef,
    "races": RaceDef,
    "classes": ClassDef,
    "texts": TextGroupDef,
    "dungeons": DungeonTypeDef,
    "chapters": ChapterDef,
    "quests": QuestDef,
    "quest_pages": QuestPageDef,
    "quest_words": QuestWordsDef,
    "kill_xp_multipliers": KillXpMultiplierDef,
    "effects": EffectDef,
    "enchantments": EnchantmentDef,
    "spells": SpellDef,
    "spell_looks": SpellLookDef,
    "spell_models": SpellModelDef,
    "spell_trajectories": SpellTrajectoryDef,
    "particles": ParticleDef,
    "mobs": MobDef,
    "mob_loot": MobLootDef,
    "bosses": BossDef,
    "sounds": SoundGroupDef,
    "room_themes": RoomThemeDef,
    "room_specs": RoomSpecDef,
    "realms": RealmDef,
    "structure_groups": StructureGroupDef,
    "structures": WorldStructureDef,
    "apotheosis_affixes": ApotheosisAffixDef,
    "apotheosis_new_affixes": ApotheosisNewAffixDef,
    "apotheosis_gems": ApotheosisGemDef,
    "apotheosis_gem_bonuses": ApotheosisGemBonusesDef,
    "apotheosis_tier_augments": ApotheosisTierAugmentDef,
    "apotheosis_rarities": ApotheosisRarityDef,
    "apotheosis_rarity_overrides": ApotheosisRarityOverrideDef,
    "apotheosis_stat_remaps": ApotheosisStatRemapDef,
    "recipes": RecipeOverrideDef,
    "recipe_removals": RecipeRemovalDef,
    "netherite_upgrades": NetheriteUpgradeDef,
    "merchants": MerchantDef,
    "container_loot": ContainerLootFileDef,
}

# content/worldgen/ holds vanilla worldgen JSON instead of YAML; it is validated and copied (content.py, validate.py).
WORLDGEN_DIR = "worldgen"


@dataclass(frozen=True)
class DatapackType:
    """A content type that becomes entries of our datapack registry ``realmforge:<registry>`` (architecture 5.2)."""

    directory: str
    registry: str


# Content types generated into data/realmforge/realmforge/<registry>/<id>.json by generate/datapack.py. Spell schools
# and dungeon types are datapack registries too (realmforge:spell_school, realmforge:dungeon_type), but their own
# generators write them: spell_schools.py with their damage types, dungeons.py with their pools' rooms resolved
# (architecture 6.2).
DATAPACK_TYPES: tuple[DatapackType, ...] = (
    DatapackType("curves", "curve"),
    DatapackType("stat_rules", "stat_rule"),
    DatapackType("dimensions", "dimension_rules"),
    DatapackType("races", "race"),
    DatapackType("classes", "class"),
    DatapackType("chapters", "chapter"),
    DatapackType("kill_xp_multipliers", "kill_xp_multiplier"),
    DatapackType("spells", "spell"),
    DatapackType("spell_looks", "spell_look"),
    DatapackType("spell_models", "spell_model"),
    DatapackType("spell_trajectories", "spell_trajectory"),
    DatapackType("realms", "realm"),
    DatapackType("structure_groups", "structure_group"),
    DatapackType("structures", "world_structure"),
    DatapackType("bosses", "boss"),
    DatapackType("netherite_upgrades", "netherite_upgrade"),
)

__all__ = [
    "CONTENT_TYPES",
    "DATAPACK_TYPES",
    "WORLDGEN_DIR",
    "ApotheosisAffixDef",
    "ApotheosisGemBonusesDef",
    "ApotheosisGemDef",
    "ApotheosisRarityDef",
    "ApotheosisRarityOverrideDef",
    "ApotheosisStatRemapDef",
    "ApotheosisTierAugmentDef",
    "BlockDef",
    "BossDef",
    "ChapterDef",
    "ClassDef",
    "ContainerLootDef",
    "ContainerLootFileDef",
    "CurveDef",
    "DatapackType",
    "DimensionRulesDef",
    "DungeonTypeDef",
    "EffectDef",
    "EnchantmentDef",
    "ItemDef",
    "KillXpMultiplierDef",
    "MerchantDef",
    "MobDef",
    "MobLootDef",
    "NetheriteUpgradeDef",
    "ParticleDef",
    "QuestDef",
    "QuestPageDef",
    "QuestWordsDef",
    "RaceDef",
    "RealmDef",
    "RecipeOverrideDef",
    "RecipeRemovalDef",
    "RoomSpecDef",
    "RoomThemeDef",
    "SoundGroupDef",
    "SpellDef",
    "SpellLookDef",
    "SpellModelDef",
    "SpellSchoolDef",
    "SpellTrajectoryDef",
    "StatDef",
    "StatRuleDef",
    "StructureGroupDef",
    "TextGroupDef",
    "WorldStructureDef",
]
