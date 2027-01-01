"""The quests on the mock-ups (RLM-991): the game's own and, after the third, the ones chapter 1's tickets plan.

Live in ``content/quests/``: the first three of the arc and the guide's four. The rest are RLM-724, RLM-727, RLM-728 and
RLM-729 with their working titles, levels and tasks, the shops RLM-407, RLM-354, RLM-867 and RLM-1002.
The player on the pictures is level 4 and has finished the first six quests.
"""

from dataclasses import dataclass

from realmforge_tools.schema.quest import quest_xp


@dataclass(frozen=True)
class Quest:
    title: str
    icon: str
    level: int
    type: str = "standard"
    state: str = "locked"  # done, reward, open or locked
    part: str = ""
    optional: bool = False


ARC = "The Ominous Tale"
LEVELS = "Lv. 1 - 10"
LETTER, CRYPTS, RAIDERS = "A Letter From the Sky", "The Open Crypts", "The Raiders"
HALL, GATE, CHIEF = "The Hall Over the Breach", "The Gate", "The Ominous Chief"

QUESTS = (
    Quest("A Letter From the Sky", "letter", 1, "small", "done", LETTER),
    Quest("First Steps", "boots", 1, "standard", "done", LETTER),
    Quest("The More You Know", "mirror", 2, "small", "done", LETTER),
    Quest("The Wayfarer's Compass", "compass", 2, "standard", "done", CRYPTS),
    Quest("The Open Crypts", "zombie_head", 2, "standard", "done", CRYPTS),
    Quest("The Fortress of the Undead", "skull", 3, "standard", "done", CRYPTS),
    Quest("The Spider Cave", "cobweb", 3, "standard", "reward", CRYPTS),
    Quest("Lay Them to Rest", "grave", 4, "standard", "open", CRYPTS),
    Quest("The Tower of the Undead", "tower", 4, part=CRYPTS),
    Quest("The Hideout's Heart", "illager", 5, part=CRYPTS),
    Quest("The Monster Maze", "maze", 5, part=CRYPTS),
    Quest("The Ominous Bottle", "ominous_bottle", 5, part=RAIDERS),
    Quest("Bad Omen", "omen", 6, "small", part=RAIDERS),
    Quest("The First Wave", "wave_1", 6, part=RAIDERS),
    Quest("The Second Wave", "wave_2", 6, part=RAIDERS),
    Quest("The Third Wave", "wave_3", 7, part=RAIDERS),
    Quest("Defend a Village", "bell", 7, "main", part=RAIDERS),
    Quest("The Illager Fort", "fort", 7, part=RAIDERS),
    Quest("The Hall Over the Breach", "hall", 7, "small", part=HALL),
    Quest("Bricks of Eight Stones", "brick", 7, part=GATE),
    Quest("The Sealstone", "sealstone", 7, part=GATE),
    Quest("Raise the Gate", "gate", 8, "main", part=GATE),
    Quest("The Ominous Chief", "chief", 8, "finale", part=CHIEF),
    Quest("The Signet of the Undervault", "signet", 8, "main", part=CHIEF),
)
OPTIONAL = (
    Quest("Bad Omen, Again", "omen", 6, "small", part=RAIDERS, optional=True),
    Quest("Bad Omen, Once More", "omen", 6, "small", part=RAIDERS, optional=True),
    Quest("Illusionary Dust", "dust", 8, "small", part=CHIEF, optional=True),
)
DONE = sum(q.state in ("done", "reward") for q in QUESTS)


class _KillXp:
    """``content/curves/kill_xp.yaml``: 45 + 5 x the level."""

    @staticmethod
    def value_at(level):
        return 45 + 5 * level


def xp(quest):
    """The character XP the quest pays, by the game's own rule."""
    return quest_xp(_KillXp, quest.level, quest.type)


# The Lodge Merchant's rows: (icon, name, count, price in copper, state or the quest that opens it)
WELCOME = ("compass", "Wayfarer's Compass", 1, 50, "bought")
LOST = (
    ("signet", "Signet of the Undervault", 1, 50, "The Ominous Chief"),
    ("mirror", "Skyhearth's Mirror", 1, 50, "2 of 3 left"),
)
SCROLLS = (
    ("oblivion", "Scroll of Oblivion", 1, 500, ""),
    ("respec", "Scroll of Respecialization", 1, 2500, ""),
    ("rebirth", "Scroll of Rebirth", 1, 10000, ""),
)
SALES = (
    ("rotten_flesh", "Rotten Flesh", 64, 10, 212),
    ("bone", "Bone", 64, 15, 90),
    ("arrow", "Arrow", 64, 15, 31),
    ("string", "String", 64, 15, 70),
    ("spider_eye", "Spider Eye", 32, 15, 12),
    ("gunpowder", "Gunpowder", 32, 20, 0),
    ("slime_ball", "Slimeball", 32, 20, 0),
    ("membrane", "Phantom Membrane", 8, 20, 0),
    ("zombie_head", "Zombie Head", 1, 5, 10),
    ("skull", "Skeleton Skull", 1, 5, 10),
    ("creeper_head", "Creeper Head", 1, 5, 0),
)
