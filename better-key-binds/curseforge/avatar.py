"""Better Key Binds' CurseForge icon, ``avatar.png``, 400 x 400: one action's two keys, W and the Up arrow (RLM-715).

A white keycap, the primary key, stands in front of a gold one, the secondary key, on a dark blue ground. It is drawn
as pixel art of 50 x 50 and scaled up eight times, so every pixel stays sharp. The colours are ramps of the project
palette, copied here as values: this folder reads nothing of Realmforge's (rule 13 of AGENTS.md).

    uv run python better-key-binds/curseforge/avatar.py [review sheet.png]
"""

import sys
from pathlib import Path

import dwp
from dwp import Along, Around

SIZE, SCALE = 50, 8
# art/palette/realmforge.gpl: "icon steel", "icon gold", "slate" and "icon edge".
STEEL = dwp.ramp("#16181e", "#303642", "#525c6c", "#7e8a9a", "#b0bcc8", "#dee6ec", "#fafcff")
GOLD = dwp.ramp("#301c0a", "#5c3a14", "#8c5e20", "#bc8830", "#e4b654", "#fae096")
GROUND = dwp.ramp("#19233f", "#26335a", "#364670", "#4a5b88")
EDGE = "#0e0808"


def rounded(x, y, width, height, radius):
    """The outline of a rectangle with round corners."""
    right, bottom = x + width, y + height
    return [
        *dwp.arc(right - radius, y + radius, radius, 0, 90),
        *dwp.arc(x + radius, y + radius, radius, 90, 180),
        *dwp.arc(x + radius, bottom - radius, radius, 180, 270),
        *dwp.arc(right - radius, bottom - radius, radius, 270, 360),
    ]


def keycap(x, y, ramp):
    """A keycap of 27 x 28 with its upper left corner at (x, y): sloping sides and a lit top face."""

    def draw(c):
        c.polygon(rounded(x, y, 27, 28, 4), Along((x, y), (x + 27, y + 28), [0.62, 0.42, 0.14]))
        c.polygon(rounded(x + 3, y + 1.5, 21, 20, 3), 1)
        c.polygon(rounded(x + 4, y + 2.5, 19, 18, 2.5), Along((x + 4, y + 2), (x + 22, y + 21), [0.9, 0.68]))

    return dwp.relief(SIZE, SIZE, draw, ramp, edge=EDGE)


W = (
    "##.....##",
    "##.....##",
    "##.....##",
    "##..#..##",
    "##.###.##",
    "##.###.##",
    "#########",
    "####.####",
    "###...###",
    "##.....##",
)
UP = (
    "....##....",
    "...####...",
    "..######..",
    ".########.",
    "##########",
    "...####...",
    "...####...",
    "...####...",
    "...####...",
)


def draw():
    ground = dwp.relief(
        SIZE, SIZE, lambda c: c.rectangle(0, 0, SIZE, SIZE, Around(22, 18, 38, [1, 0.5, 0])), GROUND
    )
    picture = dwp.paste(ground, keycap(20, 4, GOLD))
    picture = dwp.paste(picture, dwp.sprite(UP, {"#": GOLD[0]}), 29, 10)
    picture = dwp.paste(picture, keycap(3, 18, STEEL))
    return dwp.paste(picture, dwp.sprite(W, {"#": STEEL[0]}), 12, 24)


if __name__ == "__main__":
    icon = draw()
    dwp.save(dwp.scale(icon, SCALE), Path(__file__).with_name("avatar.png"))
    if len(sys.argv) > 1:
        dwp.sheet([icon], sys.argv[1], ["avatar"], tiled=False)
