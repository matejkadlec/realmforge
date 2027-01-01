"""What a dungeon is made of (RLM-816, ADR 0091): one look a dungeon, and templates that name roles, never blocks.

A room template (``art/rooms/templates/``) says "the wall's bottom course" or "a rib" and takes the block from the look
it is given, so one shape serves every dungeon and a dungeon's rooms belong together. A dungeon's look is art and lives
in ``art/rooms/<dungeon>/_look.py`` as ``LOOK``; ``QUARTZ`` here is the neutral one the templates are judged in, where
nothing but the shape speaks.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, fields, replace

from realmforge_tools.rooms.kit.materials import Family, Field, Material, Mix, shaped


@dataclass(frozen=True)
class Look:
    """The materials of a dungeon's rooms, by what they are for."""

    name: str
    rock: Material
    """Fills the room's box behind everything one sees."""
    wall: Material
    wall_base: Material
    """The wall's bottom course."""
    wall_trim: Material
    """Its bands and the frames of its doors."""
    floor: Material
    floor_alt: Material
    """The second material of a floor's pattern."""
    floor_border: Material
    threshold: Material
    """The floor in a doorway."""
    ceiling: Material
    """Vaults and flat ceilings: full blocks. ``vault`` adds the pillars' stairs and slabs."""
    pillar: Family
    """Piers and arches."""
    trim: Family
    """Steps, cornices, benches and kerbs."""
    bars: str
    """What closes a cell, a window or a strongroom."""
    lantern: str
    rubble: Material
    """What lies where something fell down."""
    accent: Material
    """The dungeon's special block: keystones, bosses of a vault, the middle of a floor."""
    door: tuple[int, int] = (3, 3)
    """Width and height of every doorway."""
    rib: Family | None = None
    """The ribs of a vault and its beams, where they are not the pillars' stone."""
    floor_worn: Material | None = None
    """What the floor wears down to where people walked; None for a floor that shows no steps."""
    chain: str = "minecraft:iron_chain"
    """What a lantern hangs on."""
    rail: str = "minecraft:iron_trapdoor"
    """The panels of a railing: a trapdoor, which stands open on the edge of a walkway and takes none of its width."""
    water: str = "minecraft:water"
    """What a room is flooded with."""
    seed: int = 0
    """The room's share in the seed of every mixture ``walked`` makes; ``for_room`` sets it."""

    @property
    def vault(self) -> Family:
        return shaped(self.ceiling, self.pillar)

    @property
    def ribs(self) -> Family:
        return self.rib if self.rib is not None else self.pillar

    @property
    def standing_lantern(self) -> str:
        return f"{self.lantern}[hanging=false]"

    def walked(self, floor: Material, where: Field) -> Material:
        """``floor`` as it looks after years of feet: worn where the field ``where`` is strong."""
        if self.floor_worn is None:
            return floor
        seed = zlib.crc32(self.name.encode()) ^ self.seed
        return Mix(floor, (self.floor_worn, where), seed=seed, grain=1.7)

    def for_room(self, room: str) -> Look:
        """This look for one room: the same mixtures, with patches of the room's own, the worn floor's too. Two rooms of a
        dungeon that shared a seed would show the same moss in the same corner."""
        seed = zlib.crc32(room.encode())
        seeded = {f.name: _seeded(getattr(self, f.name), seed) for f in fields(self)}
        return replace(self, **{**seeded, "seed": self.seed ^ seed})


def _seeded[T](value: T, seed: int) -> T:
    """A role's value with every ``Mix`` in it seeded for a room."""
    if isinstance(value, Mix):
        patches = ((_seeded(material, seed), field) for material, field in value.patches)
        return Mix(_seeded(value.base, seed), *patches, seed=value.seed ^ seed, grain=value.grain)
    if isinstance(value, Family):
        return replace(value, full=_seeded(value.full, seed))
    return value


_QUARTZ_SHAPES = ("minecraft:quartz_stairs", "minecraft:quartz_slab", "minecraft:diorite_wall")

QUARTZ = Look(
    name="quartz",
    rock="minecraft:quartz_bricks",
    wall="minecraft:quartz_bricks",
    wall_base="minecraft:smooth_quartz",
    wall_trim="minecraft:chiseled_quartz_block",
    floor="minecraft:quartz_block",
    floor_alt="minecraft:smooth_quartz",
    floor_border="minecraft:quartz_bricks",
    threshold="minecraft:quartz_bricks",
    ceiling="minecraft:quartz_block",
    pillar=Family("minecraft:quartz_pillar", *_QUARTZ_SHAPES),
    trim=Family("minecraft:smooth_quartz", *_QUARTZ_SHAPES),
    bars="minecraft:iron_bars",
    lantern="minecraft:lantern",
    rubble="minecraft:diorite",
    accent="minecraft:chiseled_quartz_block",
    door=(5, 4),
)
"""The neutral look (Matěj, 2026-12-28: templates are first built "in a neutral block such as quartz"): no mixtures,
one block a role. Vanilla has no quartz wall, so diorite's stands in."""
