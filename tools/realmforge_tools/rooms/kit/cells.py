"""A designed room's cells: what a player walks through, what holds a mob and what gives light among the thin blocks a
room is dressed with (RLM-781)."""

from __future__ import annotations

from realmforge_tools.rooms.structure import BlockState, Pos, Structure
from realmforge_tools.rooms.walk import LIGHT_SOURCES, Cells

# Blocks nothing stands on: too thin, or only a decoration.
_THIN_SUFFIXES = (
    "_chain",
    "lantern",
    "_bars",
    "_pane",
    "candle",
    "_skull",
    "_head",
    "_pot",
    "amethyst_cluster",
    "_amethyst_bud",
    "pointed_dripstone",
    "end_rod",
    "_button",
    "_carpet",
    "_banner",
    "glow_lichen",
    "minecraft:lever",
    "minecraft:tripwire_hook",
    "minecraft:soul_fire",
)
# Of those, the ones a player walks through.
_WALKED_THROUGH = (
    "_button",
    "_carpet",
    "_banner",
    "glow_lichen",
    "minecraft:lever",
    "minecraft:tripwire_hook",
)


class RoomCells(Cells):
    """A room's cells with the thin blocks a designed room is dressed with: nothing stands on a chain or a candle,
    and light passes them."""

    def __init__(self, size: Pos, states: dict[Pos, BlockState]):
        super().__init__(size, {pos: state.name for pos, state in states.items()})
        self.states = states

    @classmethod
    def of(cls, structure: Structure) -> RoomCells:
        return cls(structure.size, {block.pos: block.state for block in structure.blocks})

    def passable(self, pos: Pos) -> bool:
        return super().passable(pos) or (self.inside(pos) and self.name(pos).endswith(_WALKED_THROUGH))

    def holds(self, pos: Pos) -> bool:
        return super().holds(pos) and not self.name(pos).endswith(_THIN_SUFFIXES)

    def lets_light(self, pos: Pos) -> bool:
        return super().lets_light(pos) or self.name(pos).endswith(_THIN_SUFFIXES)

    def light_sources(self) -> list[tuple[Pos, int]]:
        """The room's light blocks with their level: by name, and for candles, campfires, lamps and copper bulbs by
        their state too."""
        found = []
        for pos, state in self.states.items():
            level = light_level(state)
            if level:
                found.append((pos, level))
        return found


def light_level(state: BlockState) -> int:
    """The block light a block gives off, as ``Blocks`` registers it."""
    name, lit = state.name, state.get("lit") == "true"
    if name in LIGHT_SOURCES:
        return LIGHT_SOURCES[name]
    if name == "minecraft:light":
        return int(state.get("level") or 15)
    if name.endswith("candle"):
        return 3 * int(state.get("candles") or 1) if lit else 0
    if name == "minecraft:campfire":
        return 15 if state.get("lit") != "false" else 0
    if name == "minecraft:soul_campfire":
        return 10 if state.get("lit") != "false" else 0
    if name == "minecraft:redstone_lamp":
        return 15 if lit else 0
    if name == "realmforge:gatewright_sealstone":
        return int(state.get("glow") or 0)
    return 0
