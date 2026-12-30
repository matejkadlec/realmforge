"""The table of docs/design/cast-and-cooldown-reduction.md, computed from content (RLM-769, ADR 0086): Cast Time
Reduction and Cooldown Reduction last until level 60. A change to one of their sources fails here until the table is
right again, and the three goals hold whatever the table says."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache

import pytest

from realmforge_tools.content import Content
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.leveling import stat_points_to
from realmforge_tools.validate import load_and_validate

DOCUMENT = "docs/design/cast-and-cooldown-reduction.md"
CAST = "realmforge:cast_time_reduction"
COOLDOWN = "realmforge:cooldown_reduction"
FROSTBOLT_TICKS = 30
MINIMUM_FROSTBOLT_TICKS = 15
LEVELS = (10, 18, 30, 45, 60)
# One gear tier is about +30 % (docs/design/gear.md, "Loot-only gear").
STEP = 1.3
PIECES = ("cap", "robes", "pants", "sandals")


@dataclass(frozen=True)
class Gear:
    """The best gear of a world tier. From Ascent on it is an assumption: no item of it exists yet, so a wand or a
    robe is the Netherite one raised by a step per tier. Every robe piece carries a Topaz where ``topaz``, the robe
    head and chest Timekeeping at its highest roll, and the robe head a Royalty gem where ``royalty``."""

    material: tuple[str, str]
    steps: int
    topaz: bool
    rarity: str
    brawlers: int
    lightnings: int
    purity: str
    royalty: bool = True


NETHERITE = ("netherite_wand", "netherite")
HAVEN = Gear(("diamond_wand", "arcane_silk"), 0, False, "rare", 1, 1, "chipped", royalty=False)
FRONTIER = Gear(NETHERITE, 0, True, "rare", 1, 1, "flawed")
ASCENT = Gear(NETHERITE, 1, True, "epic", 2, 1, "normal")
SUMMIT = Gear(NETHERITE, 2, True, "mythic", 2, 1, "flawless")
PINNACLE = Gear(NETHERITE, 3, True, "mythic", 2, 1, "perfect")


def gear_at(level: int) -> Gear:
    """The best gear at ``level`` on the main path (docs/design/leveling.md): Frontier's and Ascent's once their realms
    are finished (18, 30), Summit's and Pinnacle's from where Quagmire and Unmade Isles are played (40, 52)."""
    for first, gear in ((52, PINNACLE), (40, SUMMIT), (30, ASCENT), (18, FRONTIER)):
        if level >= first:
            return gear
    return HAVEN


@cache
def content() -> Content:
    return load_and_validate(RepoPaths())[0]


def entry(kind: str, id_: str):
    return next(e.model for e in getattr(content(), kind) if e.model.id == id_)


def cap(attribute: str) -> float:
    return entry("stats", attribute.removeprefix("realmforge:")).game_max


def primaries(level: int, split: bool) -> dict[str, float]:
    """A Human Mage's Intellect and Dexterity with every stat point in Intellect, or half of them in Dexterity."""
    values = {"intellect": 0.0, "dexterity": 0.0}
    for modifier in (*entry("races", "human").modifiers, *entry("classes", "mage").modifiers):
        stat = modifier.attribute.removeprefix("realmforge:")
        if stat in values:
            values[stat] += modifier.game_amount
    points = stat_points_to(entry("curves", "stat_points_per_level"), level)
    into_dexterity = points // 2 if split else 0
    values["dexterity"] += into_dexterity
    values["intellect"] += points - into_dexterity
    return values


def worn(item: str, attribute: str) -> float:
    return sum(m.game_amount for m in entry("items", item).gear.modifiers if m.attribute == attribute)


def gem(id_: str, purity: str) -> float:
    [bonus] = [b for b in entry("apotheosis_gem_bonuses", id_).bonuses if b.gem_class == "realmforge:wand"]
    return bonus.values[purity]


def total(attribute: str, level: int, split: bool, gear: Gear | None = None) -> float:
    """``attribute`` of the Mage at ``level`` before the stat's cap, as a share, in ``gear`` or the level's best."""
    stats = sum(
        amount
        for stat, value in primaries(level, split).items()
        for _, target, _, amount in entry("stat_rules", stat).bonuses_at(value, "caster")
        if target == attribute
    )
    gear = gear or gear_at(level)
    wand, robes = gear.material
    items = worn(wand, attribute) + sum(worn(f"{robes}_{piece}", attribute) for piece in PIECES)
    extra = 0.0
    if gear.topaz:
        extra += 4 * sum(
            m.game_amount for m in entry("netherite_upgrades", "topaz").caster if m.attribute == attribute
        )
    if attribute == CAST:
        extra += gear.brawlers * gem("brawlers", gear.purity)
    else:
        extra += gear.lightnings * gem("lightning", gear.purity)
        timekeeping = entry("apotheosis_affixes", "timekeeping").replace["values"]
        extra += 2 * timekeeping[f"apotheosis:{gear.rarity}"]["max"]
    sum_ = stats + items * STEP**gear.steps + extra
    if gear.royalty:
        [all_stats] = [
            b
            for b in entry("apotheosis_gems", "royalty").replace["bonuses"]
            if b["type"] == "apotheosis:all_stats"
        ]
        assert attribute in all_stats["attributes"]
        sum_ *= 1 + all_stats["values"][gear.purity]
    return sum_


def frostbolt_ticks(level: int, split: bool) -> int:
    """``SpellScaling#castTicks`` for Frostbolt's 1.5 s."""
    return max(1, int(FROSTBOLT_TICKS * (1 - min(cap(CAST), total(CAST, level, split))) + 0.5))


def share(attribute: str, level: int, split: bool) -> str:
    """The stat as the table writes it: its value in the game, and the sum before the cap when that is higher."""
    value = total(attribute, level, split)
    if value <= cap(attribute):
        return f"{value * 100:.1f} %"
    return f"**{cap(attribute) * 100:.0f} %** ({value * 100:.1f})"


def row(level: int, split: bool) -> str:
    values = primaries(level, split)
    return (
        f"| {level} | {values['intellect']:.0f} / {values['dexterity']:.0f} | {share(CAST, level, split)} "
        f"| {frostbolt_ticks(level, split) / 20:.2f} s | {share(COOLDOWN, level, split)} |"
    )


@pytest.mark.parametrize("split", [False, True], ids=["all_intellect", "split"])
@pytest.mark.parametrize("level", LEVELS)
def test_the_design_table_is_what_content_gives(level: int, split: bool) -> None:
    lines = (RepoPaths().root / DOCUMENT).read_text(encoding="utf-8").splitlines()
    assert row(level, split) in lines


def test_frostbolt_never_takes_less_than_three_quarters_of_a_second() -> None:
    assert entry("spells", "frostbolt").cast.duration_seconds * 20 == FROSTBOLT_TICKS
    assert cap(CAST) == 0.5
    assert cap(COOLDOWN) == 0.75
    for level in range(1, 61):
        for split in (False, True):
            assert frostbolt_ticks(level, split) >= MINIMUM_FROSTBOLT_TICKS, (level, split)


def test_the_cast_time_cap_comes_with_the_last_gear_tier() -> None:
    reached = [level for level in range(1, 61) if total(CAST, level, split=False) >= cap(CAST)]
    assert reached and reached[0] >= 52, "not before Pinnacle's gear, the last realm's"
    assert reached[-1] == 60
    one_brawlers = replace(PINNACLE, brawlers=1)
    assert total(CAST, 56, split=False, gear=one_brawlers) < cap(CAST)
    assert total(CAST, 57, split=False, gear=one_brawlers) >= cap(CAST)


def test_the_best_gear_of_level_18_gives_a_third_of_the_cooldown_cap() -> None:
    assert total(COOLDOWN, 18, split=False) == pytest.approx(cap(COOLDOWN) / 3, abs=0.01)
    assert total(COOLDOWN, 18, split=True) <= cap(COOLDOWN) * 0.4
