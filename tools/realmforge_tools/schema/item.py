"""Items: ``content/items/<id>.yaml``."""

from __future__ import annotations

from typing import Annotated, Any, Literal, NamedTuple, get_args

from pydantic import Field, StringConstraints, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.character import CharacterModifierDef, FiniteNumber
from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    ResourceId,
    StrictModel,
    UniqueResourceIds,
)
from realmforge_tools.schema.mob import DropDef
from realmforge_tools.schema.recipe import Ingredient, RecipeDef
from realmforge_tools.schema.spell_school import HexColor
from realmforge_tools.schema.text import TextName

# What right-clicking an item can do (architecture 13). Each use is game code in the feature it belongs to, which finds
# its items through the item tag realmforge:use/<use> that the pipeline writes; each has its tooltip line, the text
# <USE_TEXT_GROUP>.realmforge.<use> in content/texts/.
ItemUse = Literal["unlearn_stat_points", "find_places"]
ITEM_USES: tuple[str, ...] = get_args(ItemUse)
USE_TEXT_GROUP = "item_use"

# The pictures of an item with a needle (RLM-319): one per step of the needle's full turn, as vanilla's compass has,
# <item>_00 straight up and then clockwise, so _08 points right.
NEEDLE_FRAMES = 32


def needle_frames(item_id: str) -> tuple[str, ...]:
    """The texture names of an item with a needle, in clockwise order: ``<item>_00`` to ``<item>_31``."""
    return tuple(f"{item_id}_{frame:02}" for frame in range(NEEDLE_FRAMES))


def first_container_path(item_id: str) -> str:
    """Where the loot modifier of ``item_id``'s ``first_container`` lives, under ``loot_modifiers/``."""
    return f"first_container/{item_id}"


# What a piece of gear is (architecture 13): a wand, a caster's weapon whose stats count in the main hand; a melee
# weapon of one of our weapon types (RLM-617), held in the main hand too; or armor worn in one of the four armor slots.
GearKind = Literal["wand", "weapon", "head", "chest", "legs", "feet"]
ARMOR_KINDS: tuple[str, ...] = ("head", "chest", "legs", "feet")
# The kinds held in the main hand: their attack damage and speed are the item's own, and their stats count there.
HELD_KINDS: tuple[str, ...] = ("wand", "weapon")
# Our melee weapon types (RLM-617; Matěj, 2026-11-04): the Katana, the Hammer and the Rapier, each in the seven vanilla
# materials. A type is how the weapon is swung, not its numbers, which are each item's own.
WeaponType = Literal["katana", "hammer", "rapier"]


class WeaponTypeDef(NamedTuple):
    """What a melee weapon type is to the game: the Better Combat preset its weapon attributes file inherits (its
    attacks, pose and whether it takes both hands), whether Better Combat calls that preset two-handed (such a weapon
    is raised to block, architecture 9.3, and Better Combat empties the off hand while it is held), and whether it is
    sword-like (the Human's Sword Specialization; blades also cut cobwebs as a sword does)."""

    preset: str
    two_handed: bool
    sword_like: bool


WEAPON_TYPES: dict[str, WeaponTypeDef] = {
    "katana": WeaponTypeDef(preset="bettercombat:katana", two_handed=True, sword_like=True),
    "hammer": WeaponTypeDef(preset="bettercombat:hammer", two_handed=True, sword_like=False),
    "rapier": WeaponTypeDef(preset="bettercombat:rapier", two_handed=False, sword_like=True),
}
# The item tag of every wand: the spell engine reads it, so casting a spell wears the wand in the main hand (RLM-172).
WANDS_TAG = f"{MOD_ID}:wands"
# The item tag of two-handed gear: while one is in a player's main hand, no shield can be held, and every shield stays
# locked for 3 minutes after (item/TwoHandedGear; Matěj, 2026-10-26). Not Better Combat's two-handed weapons, which a
# player raises with right click to block (combat/WeaponBlocks).
TWO_HANDED_TAG = f"{MOD_ID}:two_handed"
# The item tag of melee weapons (RLM-499): a player's melee spell needs one in the main hand. Vanilla's swords, axes,
# spears, the trident and the mace, and every melee weapon of ours (gear of kind weapon, RLM-617). Bows, crossbows,
# wands and tools such as pickaxes are no melee weapons.
MELEE_WEAPONS_TAG = f"{MOD_ID}:melee_weapons"
# The item tag of ranged weapons (RLM-805): a spell that requires ranged_weapon needs one in the main hand. Bows and
# crossbows, other mods' too (OPTIONAL_ITEM_TAG_MEMBERS); never the trident, which is a melee weapon.
RANGED_WEAPONS_TAG = f"{MOD_ID}:ranged_weapons"
# The item tag of sword-like weapons (Matěj, 2026-10-15, RLM-219): the Human's Sword Specialization. Swords, katanas
# and rapiers, never hammers (Matěj, 2026-11-04, RLM-563): vanilla's swords and our weapons of a sword-like type
# (WEAPON_TYPES, RLM-617).
SWORD_LIKE_TAG = f"{MOD_ID}:sword_like"
# The item tag of two-handed weapons (RLM-541): Two-Handed Specialization applies while one is in the main hand.
# Every weapon Better Combat calls two-handed, spears included; Better Combat decides that at run time, so the data
# tag is empty and compat/bettercombat/TwoHandedWeapons binds its members into the items, as for the weapons a player
# raises to block. Not TWO_HANDED_TAG's two-handed gear (wands).
TWO_HANDED_WEAPONS_TAG = f"{MOD_ID}:two_handed_weapons"
# The item tags of the netherite pieces that take one netherite upgrade (RLM-566, content/netherite_upgrades/), by
# the archetype whose bonus they get, and the tag of them all, the upgrade recipes' base. Melee: vanilla's four
# netherite armor pieces; caster: our gear with netherite_upgradable, the Netherite robes. Ranged joins with the first
# ranged set (M3).
NETHERITE_UPGRADABLE_TAG = f"{MOD_ID}:netherite_upgradable"
NETHERITE_UPGRADABLE_MELEE_TAG = f"{MOD_ID}:netherite_upgradable/melee"
NETHERITE_UPGRADABLE_CASTER_TAG = f"{MOD_ID}:netherite_upgradable/caster"
# The item tag of the coins (RLM-284; ADR 0040, ADR 0072): every item with a coin block, for trades, loot and other mods.
COINS_TAG = f"{MOD_ID}:coins"
# A coin's tooltip lines, texts in content/texts/tooltip.yaml: what using it does (merge, generate/items.py).
COIN_MERGE_TEXT = ("tooltip", "coin_merge")
COIN_BREAK_TEXT = ("tooltip", "coin_break")
# Item tags whose members are fixed here rather than coming from content/items/ (generate/items.py writes them).
FIXED_ITEM_TAGS: dict[str, tuple[str, ...]] = {
    MELEE_WEAPONS_TAG: (
        "#minecraft:swords",
        "#minecraft:axes",
        "#minecraft:spears",
        "minecraft:trident",
        "minecraft:mace",
    ),
    RANGED_WEAPONS_TAG: ("minecraft:bow", "minecraft:crossbow"),
    SWORD_LIKE_TAG: ("#minecraft:swords",),
    TWO_HANDED_WEAPONS_TAG: (),
    NETHERITE_UPGRADABLE_MELEE_TAG: (
        "minecraft:netherite_helmet",
        "minecraft:netherite_chestplate",
        "minecraft:netherite_leggings",
        "minecraft:netherite_boots",
    ),
    # Our gear with netherite_upgradable joins it. Always written, even empty: the tag below names it, and vanilla
    # drops a whole tag that names a missing one, which would leave every upgrade recipe without a base (RLM-635).
    NETHERITE_UPGRADABLE_CASTER_TAG: (),
    NETHERITE_UPGRADABLE_TAG: (f"#{NETHERITE_UPGRADABLE_MELEE_TAG}", f"#{NETHERITE_UPGRADABLE_CASTER_TAG}"),
}
# Members of fixed item tags that the ID universe does not know, written as optional entries so the tag loads without
# them: NeoForge's convention tags, which other mods' bows and crossbows join.
OPTIONAL_ITEM_TAG_MEMBERS: dict[str, tuple[str, ...]] = {
    RANGED_WEAPONS_TAG: ("#c:tools/bow", "#c:tools/crossbow"),
}
# A player's attack damage and attack speed without a weapon (vanilla's base values): a weapon's tooltip numbers are
# its modifiers plus these.
PLAYER_ATTACK_DAMAGE = 1.0
PLAYER_ATTACK_SPEED = 4.0
# Vanilla's tag of the items that take the melee enchantments (Sharpness, Smite, Bane of Arthropods, Looting, Knockback
# and Fire Aspect, through the tags that include it): vanilla's swords and spears, and our melee weapons. Not
# vanilla's sword tag, which would also make a Hammer a sword to every other mod.
ENCHANTABLE_MELEE_WEAPON_TAG = "minecraft:enchantable/melee_weapon"
# Where Better Combat reads a weapon's attributes: data/<namespace>/weapon_attributes/<item>.json (architecture 9.2).
WEAPON_ATTRIBUTES_FOLDER = "weapon_attributes"
# Vanilla's leather armor equip sound, the default for cloth.
LEATHER_EQUIP_SOUND = "minecraft:item.armor.equip_leather"
# Attributes our gear never modifies directly (architecture 8.2): its max health comes from primary stats only
# (Apotheosis's gear may add max health, RLM-565), and a wand's attack damage and speed come from its attack_damage and
# attack_speed.
GEAR_FORBIDDEN_ATTRIBUTES: dict[str, str] = {
    "minecraft:max_health": "our gear never adds max health directly (architecture 8.2): give vitality instead",
    "minecraft:attack_damage": "a weapon's attack damage is its attack_damage",
    "minecraft:attack_speed": "a weapon's attack speed is its attack_speed",
}


def weapon_attributes_path(item_id: str) -> str:
    """Where a melee weapon's Better Combat file lives under ``data/``: ``realmforge/weapon_attributes/<item>.json``."""
    return f"{MOD_ID}/{WEAPON_ATTRIBUTES_FOLDER}/{item_id}.json"


def use_tag(use: str) -> str:
    """The item tag of the items with ``use``: ``realmforge:use/<use>``."""
    return f"{MOD_ID}:use/{use}"


def entity_loot_table(entity: str) -> str:
    """A mob's own loot table, as vanilla names it: ``minecraft:witch`` -> ``minecraft:entities/witch``."""
    namespace, path = entity.split(":", 1)
    return f"{namespace}:entities/{path}"


def drop_path(item_id: str, entity: str) -> str:
    """Where the loot table and the loot modifier of ``item_id``'s drop by ``entity`` live, under ``loot_table/`` and
    ``loot_modifiers/``: ``item_drops/<item>/<entity namespace>/<entity path>``."""
    namespace, path = entity.split(":", 1)
    return f"item_drops/{item_id}/{namespace}/{path}"


class GearModifierDef(CharacterModifierDef):
    """A fixed stat the gear gives while it is in its slot: a wand in the main hand, armor where it is worn. Units
    follow the stat rules: ``add_value`` on one of our stats takes its unit (``amount_percent`` for a share, ``amount``
    for points); multiplied operations take ``amount_percent``."""


class GearDef(StrictModel):
    """What makes the item a piece of gear (architecture 13): its kind and slot, its durability, how it is enchanted
    and repaired, and its fixed stats, vanilla attribute modifiers with one id per slot and modifier
    (``realmforge:gear/<slot>/<n>``, architecture 8.2). Gear stacks to 1."""

    kind: GearKind = Field(
        description=(
            "wand: a caster's weapon, its stats in the main hand only, worn down by every spell its holder casts "
            "and every hit, as a sword by hits; weapon: a melee weapon of weapon_type, its stats in the main hand "
            "only, worn down by hits as a sword; head, chest, legs, feet: armor worn in that slot, worn down by hits "
            "taken."
        )
    )
    weapon_type: WeaponType | None = Field(
        default=None,
        description=(
            "Weapons only, and required: how it is swung, through the Better Combat preset of its type. katana: "
            "two-handed, a four-slash combo, sword-like; hammer: two-handed, one slam that hits every enemy in front; "
            "rapier: one-handed, a slash and a stab, sword-like. A two-handed weapon is raised with right click to "
            "block, and the off hand is empty while it is held. Sword-like weapons count for the Human's Sword "
            "Specialization."
        ),
    )
    durability: int = Field(ge=1, le=100000, description="Uses before it breaks (vanilla's max damage).")
    enchantability: int | None = Field(
        default=None,
        ge=1,
        le=100,
        description=(
            "Vanilla's enchantment value: higher gets better enchantments at the table (iron armor 9, gold tools 22). "
            "Unset: the enchanting table refuses it. A wand takes the durability enchantments (Unbreaking, Mending), "
            "armor those of its slot's vanilla armor."
        ),
    )
    repair_with: Ingredient | None = Field(
        default=None,
        description=(
            "The material that repairs it in an anvil: an item (realmforge:spellweave) or an item tag "
            "('#minecraft:stone_tool_materials'). Unset: only two of it combine."
        ),
    )
    attack_damage: FiniteNumber | None = Field(
        default=None,
        gt=0,
        description=(
            "A wand's or a weapon's attack damage, as its tooltip shows it (a bare hand is 1). Required for both, "
            "and theirs only."
        ),
    )
    attack_speed: FiniteNumber | None = Field(
        default=None,
        gt=0,
        description=(
            "A wand's or a weapon's attacks per second, as its tooltip shows it (a bare hand is 4). Required for "
            "both, and theirs only."
        ),
    )
    look: ContentId | None = Field(
        default=None,
        description=(
            "Armor only, and required: how it looks worn, assets/realmforge/equipment/<look>.json, shared by a set "
            "(spellweave). Its texture is a placeholder in the item's colour until the set's art exists."
        ),
    )
    equip_sound: ResourceId = Field(
        default=LEATHER_EQUIP_SOUND,
        description="Armor only: the sound of putting it on, leather's by default.",
    )
    two_handed: bool = Field(
        default=False,
        description=(
            "Wands only: it takes both hands, so no shield can be held with it. While it is in the main hand every "
            "shield is locked and stays locked for 3 minutes after; a locked shield taken in hand goes into the bag, "
            "or drops at the player's feet when the bag is full."
        ),
    )
    modifiers: list[GearModifierDef] = Field(
        default_factory=list,
        description="Its fixed stats while in its slot, e.g. {attribute: realmforge:spell_power, operation: add_value, amount: 2}.",
    )
    netherite_upgradable: bool = Field(
        default=False,
        description=(
            "Armor only: a netherite caster piece that takes one netherite upgrade at the smithing table "
            "(content/netherite_upgrades/, RLM-566), whose caster bonus it then gives while worn."
        ),
    )

    @model_validator(mode="after")
    def _kind_fields(self) -> GearDef:
        if self.kind in HELD_KINDS:
            if self.attack_damage is None or self.attack_speed is None:
                raise ValueError(f"a {self.kind} needs attack_damage and attack_speed")
            if self.look is not None or "equip_sound" in self.model_fields_set:
                raise ValueError(f"a {self.kind} is held, not worn: no look and no equip_sound")
            if self.netherite_upgradable:
                raise ValueError("only armor takes a netherite upgrade")
        else:
            if self.look is None:
                raise ValueError(f"{self.kind} armor needs a look: how it looks worn")
            if self.attack_damage is not None or self.attack_speed is not None:
                raise ValueError("attack_damage and attack_speed are a wand's or a weapon's")
        if self.kind == "weapon":
            if self.weapon_type is None:
                raise ValueError("a weapon needs its weapon_type: katana, hammer or rapier")
        elif self.weapon_type is not None:
            raise ValueError("weapon_type is a weapon's: only gear of kind weapon has one")
        if self.two_handed and self.kind != "wand":
            raise ValueError(
                "two_handed is a wand's shield lock: a weapon takes both hands when its weapon_type does, and armor "
                "is worn, not held"
            )
        attributes = [modifier.attribute for modifier in self.modifiers]
        repeated = sorted({attribute for attribute in attributes if attributes.count(attribute) > 1})
        if repeated:
            raise ValueError(f"one modifier per attribute: {', '.join(repeated)} repeats")
        return self

    @property
    def slot(self) -> str:
        """The equipment slot its stats count in: ``mainhand`` for a wand or a weapon, else its armor slot."""
        return "mainhand" if self.kind in HELD_KINDS else self.kind

    @property
    def weapon(self) -> WeaponTypeDef | None:
        """What its weapon type is to the game (``WEAPON_TYPES``); ``None`` for gear that is no melee weapon."""
        return WEAPON_TYPES[self.weapon_type] if self.weapon_type is not None else None

    def modifier_id(self, n: int) -> str:
        """The id of its ``n``-th modifier, unique per slot and position (architecture 8.2)."""
        return f"{MOD_ID}:gear/{self.slot}/{n}"


class ItemDropDef(DropDef):
    """The item dropped by a mob that is not ours (a vanilla witch): added to the mob's own loot by a NeoForge loot
    modifier, which leaves its loot table as it is. Our own mobs list their drops in their ``loot``
    (``content/mobs/``)."""

    entity: ResourceId = Field(description="The mob, e.g. minecraft:witch.")


class FirstContainerDef(StrictModel):
    """The item lies in the first loot container each player opens (RLM-319; Matěj, 2026-10-24): a chest, a barrel or a
    chest minecart with a loot table, in any structure or dungeon but the ones left out here. Each player gets it once
    in their life (``loot/FirstContainerModifier``)."""

    except_tables: list[Annotated[str, StringConstraints(pattern=r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")]] = Field(
        default_factory=list,
        description=(
            "Loot tables that never hold it, each by the start of its id: minecraft:chests/village/ leaves out every "
            "chest of vanilla's villages."
        ),
    )
    except_structures: list[Annotated[str, StringConstraints(pattern=r"^#?[a-z0-9_.-]+:[a-z0-9_./-]+$")]] = (
        Field(
            default_factory=list,
            description=(
                "Structures, or structure tags after #, whose containers never hold it, whatever their loot table: "
                "'#realmforge:village'."
            ),
        )
    )


class CoinDef(StrictModel):
    """What makes the item a coin (RLM-284; ADR 0040, ADR 0072): its worth in the smallest coin. The coins form one
    chain by value (copper 1, silver 100, gold 10000, platinum 1000000): using a coin merges every full rate of it in
    the player's inventory into the next larger coin, and sneaking while using it breaks one into the next smaller
    (``item/CoinConverter``). Mob coin drops and prices are amounts of the smallest coin, paid in the largest coins."""

    value: int = Field(
        ge=1,
        le=10**12,
        description=(
            "What one coin is worth, in the smallest coin (copper): 1 for the smallest, and each larger coin a whole "
            "multiple of the one below it (100 by Matěj's decision, WoW's ratio)."
        ),
    )
    plural: LocalizedText = Field(
        description="Its name for more than one, in tooltips and messages: Copper Coins.",
    )


class ItemDef(StrictModel):
    """A simple item. Generates its registration, model, lang entries and (for now) a placeholder texture; a use and a
    flavor line become its tooltip, a recipe its recipe, and gear its durability, slot and fixed stats."""

    id: ContentId
    name: LocalizedText = Field(description="Display name.")
    max_stack_size: int = Field(
        default=64, ge=1, le=99, description="Maximum stack size (1-99); gear always stacks to 1."
    )
    fire_resistant: bool = Field(
        default=False, description="Fire and lava do not destroy the dropped item, as netherite's."
    )
    creative_tabs: UniqueResourceIds = Field(
        default_factory=list,
        description="Creative mode tabs to list the item in, e.g. minecraft:ingredients. No duplicates.",
    )
    use: ItemUse | None = Field(
        default=None,
        description=(
            "What right-clicking the item does. unlearn_stat_points: every spent stat point is unspent again, and one "
            "item is used up (RLM-196). find_places: opens the window that searches for the places of "
            "content/structures/ and points the item's needle at the one found (RLM-319)."
        ),
    )
    needle: bool = Field(
        default=False,
        description=(
            "The item has a needle that turns as vanilla's compass does: towards the place it holds "
            "(minecraft:lodestone_tracker), and aimlessly without one. It has 32 pictures instead of one, "
            "art/textures/item/<id>_00.png (the needle up) to _31.png, clockwise."
        ),
    )
    first_container: FirstContainerDef | None = Field(
        default=None,
        description="Optional: the first loot container each player opens holds the item, once per player.",
    )
    flavor: LocalizedText | None = Field(
        default=None,
        description="A flavor line in the tooltip: one sentence, no mechanics, at most 12 words (lore style guide).",
    )
    tooltip: TextName | None = Field(
        default=None,
        description=(
            "A grey line in the tooltip that says what the item is for: the name of a text in "
            "content/texts/tooltip.yaml, above the flavor line."
        ),
    )
    recipe: RecipeDef | None = Field(
        default=None,
        description="Optional: the recipe that makes the item: shaped, shapeless or a smithing upgrade.",
    )
    gear: GearDef | None = Field(
        default=None,
        description="Optional: makes the item a wand, a melee weapon or a piece of armor, with its fixed stats.",
    )
    coin: CoinDef | None = Field(
        default=None,
        description=(
            "Optional: makes the item a coin, with its worth in the smallest coin. Using it merges, sneaking and "
            "using it breaks one."
        ),
    )
    dropped_by: list[ItemDropDef] = Field(
        default_factory=list,
        description="Mobs that are not ours (vanilla's) that drop the item, one entry per mob.",
    )
    color: HexColor | None = Field(
        default=None,
        description='Main colour of its placeholder texture, "#RRGGBB"; by default a colour from a hash of its id.',
    )

    @model_validator(mode="before")
    @classmethod
    def _gear_stacks_to_one(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("gear") is not None and "max_stack_size" not in data:
            return {**data, "max_stack_size": 1}
        return data

    @model_validator(mode="after")
    def _gear(self) -> ItemDef:
        if self.gear is not None:
            if self.max_stack_size != 1:
                raise ValueError("gear stacks to 1: leave max_stack_size out")
            if self.use is not None:
                raise ValueError("gear has no use: right-clicking armor puts it on")
        if self.coin is not None and (self.gear is not None or self.use is not None):
            raise ValueError("a coin is neither gear nor an item with a use: using a coin converts it")
        if self.needle and self.gear is not None:
            raise ValueError("gear has no needle")
        if self.use == "find_places" and not (self.needle and self.max_stack_size == 1):
            raise ValueError(
                "an item that finds places has a needle and stacks to 1: each points at its own place"
            )
        entities = [drop.entity for drop in self.dropped_by]
        repeated = sorted({entity for entity in entities if entities.count(entity) > 1})
        if repeated:
            raise ValueError(f"one dropped_by entry per mob: {', '.join(repeated)} repeats")
        return self
