"""What every picture of the quest book's mock-ups is made of: the screen, paper, metal, buttons and letters (RLM-991).

A screen is 480 x 270 GUI pixels, the smallest the game gives a window at 1920 x 1080 (GUI scale 4), and is shown twice
as large, as at GUI scale 2. Pictures are drawn in GUI pixels and enlarged; letters are set at the shown size, as the
game sets Philosopher. Colours and sizes are the spellbook's and the character sheet's (``SpellbookPage``, ``TabBar``).
"""

from functools import cache
from pathlib import Path

import dwp
import numpy as np
from dwp import Along, Around, arc, bezier
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "mod/src/main/resources/assets/realmforge/font/philosopher.ttf"
TEXTURES = ROOT / "art" / "textures"
WIDTH, HEIGHT, SCALE = 480, 270, 2

TITLE, HEADING, TEXT, SMALL = 14, 11, 9, 8  # letter sizes in GUI pixels, as the spellbook's
INK, RUBRIC, FAINT, GREEN = "#2f2115", "#7c1d1d", "#6d5132", "#3a6e2e"
LINE, LINE_LIGHT, GOLD_TEXT, BLUE = "#8c6038", "#ba9462", "#9a6a10", "#1c5c86"
EDGE = "#100a06"
GOLD = dwp.ramp("#301c0a", "#5c3a14", "#8c5e20", "#bc8830", "#e4b654", "#fae096")
LEATHER = dwp.ramp("#271710", "#38200f", "#4a2c1a", "#57341e", "#6c4428")
RUBY = dwp.ramp("#3a0c0c", "#5c1414", "#7c1d1d", "#a83630", "#d8624e", "#f2a68c")
SAPPHIRE = dwp.ramp("#10245c", "#1e4a9a", "#3c86d4", "#8cc8f0", "#e8f6ff")
GREENS = dwp.ramp("#12300e", "#235a1c", "#3a8230", "#62b04a", "#a6e07c")
STEEL = dwp.ramp("#1c2026", "#3a4048", "#626a74", "#949ca6", "#c8ced4", "#f2f4f6")
PAPER = np.array(
    [(206, 189, 146), (220, 205, 162), (231, 215, 170), (239, 223, 176), (246, 232, 188), (255, 240, 194)]
)


@cache
def _font(size):
    return ImageFont.truetype(str(FONT), size)


def font(size):
    return _font(round(size * SCALE))


def width(text, size=TEXT):
    """How wide ``text`` is, in GUI pixels."""
    return font(size).getlength(text) / SCALE


def wrap(text, size, room):
    """``text`` in lines no wider than ``room``."""
    lines, line = [], ""
    for word in text.split():
        longer = f"{line} {word}".strip()
        if line and width(longer, size) > room:
            lines.append(line)
            line = word
        else:
            line = longer
    return [*lines, line]


class Screen:
    """The shown picture. Places and sizes are GUI pixels; halves are allowed for letters."""

    def __init__(self, w=WIDTH, h=HEIGHT, ground=None):
        picture = world(w, h) if ground is None else plain(w, h, ground)
        self.w, self.h = w, h
        self.image = Image.fromarray(dwp.scale(picture, SCALE)).convert("RGBA")

    def put(self, picture, x, y, strength=1.0):
        """Lay a picture down; ``strength`` below 1 lets what lies under it through."""
        top = picture.copy()
        if strength < 1:
            top[..., 3] = (top[..., 3] * strength).astype(np.uint8)
        self.image.alpha_composite(
            *_inside(Image.fromarray(dwp.scale(top, SCALE)), round(x) * SCALE, round(y) * SCALE)
        )

    def fill(self, x, y, w, h, color, strength=1.0):
        self.put(plain(w, h, color), x, y, strength)

    def text(self, x, y, text, size=TEXT, color=INK, anchor="ls", shadow=None, strength=1.0):
        """``anchor`` is Pillow's: l, m or r, then s for the line the letters stand on, or m for their middle."""
        place = (round(x * SCALE), round(y * SCALE))
        left, top, right, low = font(size).getbbox(text, anchor=anchor)
        corner = (max(0, place[0] + int(left) - 2), max(0, place[1] + int(top) - 2))
        layer = Image.new("RGBA", (int(right - left) + 8, int(low - top) + 8))
        pen = ImageDraw.Draw(layer)
        at = (place[0] - corner[0], place[1] - corner[1])
        if shadow:
            pen.text((at[0] + 2, at[1] + 2), text, font=font(size), fill=shadow, anchor=anchor)
        pen.text(at, text, font=font(size), fill=color, anchor=anchor)
        if strength < 1:
            layer.putalpha(layer.getchannel("A").point(lambda a: int(a * strength)))
        self.image.alpha_composite(layer, corner)

    def runs(self, x, y, runs, size=TEXT):
        """Pieces of one line, each with its colour: ``[(text, colour), ...]``."""
        for text, color in runs:
            self.text(x, y, text, size, color)
            x += width(text, size)
        return x

    def paragraph(self, x, y, room, text, size=TEXT, color=INK, leading=None, marks=None):
        """A wrapped text; words in ``marks`` take its colours. Returns the line below it."""
        leading = leading or round(size * 1.12)
        space = width(" ", size)
        for line in wrap(text, size, room):
            at = x
            for word in line.split():
                self.text(at, y, word, size, (marks or {}).get(word.strip(".,:()"), color))
                at += width(word, size) + space
            y += leading
        return y

    def crop(self, x, y, w, h):
        return self.image.crop(tuple(round(v * SCALE) for v in (x, y, x + w, y + h)))

    def save(self, path):
        self.image.convert("RGB").save(path, optimize=True)


def _inside(image, x, y):
    """A picture and its place, cut so that neither side sticks out on the left or the top."""
    cut = image.crop((max(0, -x), max(0, -y), image.width, image.height))
    return cut, (max(0, x), max(0, y))


def plain(w, h, color):
    picture = dwp.blank(round(w), round(h))
    picture[:] = (*dwp.rgb(color), 255)
    return picture


def world(w=WIDTH, h=HEIGHT):
    """The blurred game behind a window: an evening sky over hills. Our own picture, no screenshot."""
    y, x = np.mgrid[0:h, 0:w]
    sky = np.array([74, 92, 138]) + (y / h)[..., None] * np.array([120, 50, 10])
    clouds = dwp.noise(w, h, (70, 14), seed=5, octaves=2)
    sky += (np.clip(clouds - 0.55, 0, 1) * 130)[..., None]
    hills = h * (0.56 + 0.07 * np.sin(x / 61) + 0.04 * np.sin(x / 23 + 2))
    grass = np.array([44, 66, 34]) + (dwp.noise(w, h, 18, seed=8, octaves=2) * 34)[..., None]
    grass = grass * (1.05 - 0.5 * ((y - hills) / h).clip(0, 1))[..., None]
    far = np.clip((y - hills) / 10 + 0.5, 0, 1)[..., None]
    return _solid((sky * (1 - far) + grass * far) * 0.62)


def _solid(colors, alpha=None):
    h, w = colors.shape[:2]
    picture = np.zeros((h, w, 4), np.uint8)
    picture[..., :3] = np.clip(colors, 0, 255)
    picture[..., 3] = 255 if alpha is None else alpha
    return picture


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def paper(w, h, seed=1, shade=1.0, rim=True):
    """The spellbook's old paper: few tones, mixed in a pattern, with blotches, specks and a darker rim."""
    y, x = np.mgrid[0:h, 0:w]
    tone = 4.35 + 0.5 * dwp.noise(w, h, 3, seed=seed, seamless=False)
    tone -= 0.9 * (dwp.noise(w, h, 46, seed=seed + 3, octaves=2, seamless=False) > 0.57)
    if rim:
        border = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
        tone -= 3.2 * np.exp(-border / 4) + 1.0 * np.exp(-border / 16)
    step = np.clip(np.floor(tone + BAYER[y % 4, x % 4] * 0.9), 0, len(PAPER) - 1).astype(int)
    colors = PAPER[step].astype(float)
    spots = np.random.default_rng(seed)
    for _ in range(w * h // 900):
        colors[spots.integers(2, h - 2), spots.integers(2, w - 2)] *= (0.84, 0.76, 0.66)
    return _solid(colors * shade)


def leather(w, h, seed=3):
    tone = 0.25 + 0.5 * dwp.noise(w, h, 2, seed=seed, seamless=False)
    return dwp.colorize(tone, LEATHER)


def framed(w, h, seed=1, lines=True):
    """The character sheet's page: paper in a band of leather between two lines of gold, ``w`` x ``h`` in all."""
    y, x = np.mgrid[0:h, 0:w]
    border = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
    lit = np.minimum(x, y) <= np.minimum(w - 1 - x, h - 1 - y)
    picture = leather(w, h)
    picture[9 : h - 9, 9 : w - 9] = paper(w - 18, h - 18, seed)
    for at, light, dark in (
        (0, EDGE, EDGE),
        (1, "#e4b654", "#8c5e20"),
        (2, "#966626", "#5c3a14"),
        (7, "#8c5e20", "#e4b654"),
        (8, "#3c2610", "#6a4418"),
    ):
        picture[(border == at) & lit, :3] = dwp.rgb(light)
        picture[(border == at) & ~lit, :3] = dwp.rgb(dark)
    if lines:
        for at, color in ((14, LINE), (17, LINE_LIGHT)):
            ring = border == at
            picture[ring, :3] = picture[ring, :3] * 0.4 + np.array(dwp.rgb(color)) * 0.6
    corner = np.minimum(x, w - 1 - x) + np.minimum(y, h - 1 - y)
    picture[corner < 5] = 0
    return picture


def fitting(size=34):
    """A corner of engraved gold, as on the spellbook's cover; this one is the upper left."""

    def plate(c):
        edge = [
            *((1, 1), (size - 3, 1), (size - 2, 9)),
            *bezier((size - 2, 9), (size - 12, 9), (size - 15, 13), (17, 17)),
            *bezier((17, 17), (13, size - 15), (9, size - 12), (9, size - 2)),
        ]
        c.polygon([*edge, (1, size - 3)], Along((2, 2), (size * 0.62, size * 0.62), [0.84, 0.66, 0.46, 0.3]))

    def relief(c):
        c.line([(3, size - 5), (3, 3), (size - 5, 3)], 1, 0.98)
        for flip in (False, True):
            curl = bezier((6, 6), (13, 4.5), (20, 4.5), (22.5, 7)) + bezier(
                (22.5, 7), (23, 9.5), (19, 10), (18.5, 7.5)
            )
            c.line([(b, a) if flip else (a, b) for a, b in curl], 1, 0.08)
        c.circle(7.5, 7.5, 2.6, Around(6.5, 6.5, 3, [0.99, 0.6, 0.2]))
        for x, y in ((size - 5, 5.5), (5.5, size - 5)):
            c.circle(x, y, 1.3, 0.97)

    picture = dwp.relief(size, size, plate, GOLD, EDGE)
    top = dwp.relief(size, size, relief, GOLD)
    return dwp.paste(picture, top)


def corners(screen, x, y, w, h, size=34):
    """The four fittings on a window's corners."""
    plate = fitting(size)
    for right in (False, True):
        for low in (False, True):
            turned = plate[::-1] if low else plate
            turned = turned[:, ::-1] if right else turned
            screen.put(turned, x + w - size + 2 if right else x - 2, y + h - size + 2 if low else y - 2)


def clasp():
    """The gold point with a blue gem that closes the book's fold, here at the top of the map's frame."""

    def gold(c):
        wing = [(21, 4), (15, 1), (5, 3), (1, 6), (21, 26)]
        c.polygon(wing, Along((2, 3), (20, 22), [0.95, 0.7, 0.5]))
        c.polygon([(42 - x, y) for x, y in wing], Along((40, 3), (22, 22), [0.7, 0.5, 0.32]))

    def gem(c):
        c.polygon([(21, 5), (21, 12), (15, 12)], 0.99)
        c.polygon([(21, 5), (21, 12), (27, 12)], 0.72)
        c.polygon([(21, 20), (21, 12), (15, 12)], 0.48)
        c.polygon([(21, 20), (21, 12), (27, 12)], 0.1)

    return dwp.paste(dwp.relief(42, 28, gold, GOLD, EDGE), dwp.relief(42, 28, gem, SAPPHIRE, "#2a180a"))


def rule(w, gem=True):
    """A thin line with a ruby in its middle, the spellbook's ornament."""
    picture = dwp.blank(w, 5)
    middle = w // 2
    for x in range(w):
        if abs(x - middle) > 7 or not gem:
            fade = min(1.0, min(x, w - 1 - x) / 14)
            picture[2, x] = (*dwp.rgb(LINE), int(230 * (0.35 + 0.65 * fade)))
    if gem:
        for dy, reach in enumerate((0, 1, 2, 1, 0)):
            picture[dy, middle - reach : middle + reach + 1] = (*dwp.rgb(RUBRIC), 255)
        picture[1, middle] = (*dwp.rgb("#e27a60"), 255)
        for side in (-7, 7):
            picture[2, middle + side] = (*dwp.rgb(LINE), 255)
            picture[1:4, middle + side] = (*dwp.rgb(LINE), 255)
    return picture


def flourish():
    """The pen's curl in a page's upper left corner."""

    def pen(c):
        c.line([(2, 30), (2, 16), *bezier((2, 16), (3, 9), (8, 8), (11, 10))], 1.1, 0.5)
        c.line([(30, 2), (16, 2), *bezier((16, 2), (9, 3), (8, 8), (10, 11))], 1.1, 0.5)
        c.line([*arc(14, 7, 4, -150, 150)], 1.1, 0.5)
        c.line([*arc(7, 14, 4, -60, 240)], 1.1, 0.5)

    return dwp.relief(34, 34, pen, dwp.ramp("#b08850"), cover=0.4)


def slot(size=22, ground="#3c2e20", frame="#785c3c"):
    """The spellbook's slot: a sunken place for an item."""
    picture = plain(size, size, ground)
    picture[0], picture[:, 0] = (*dwp.rgb(EDGE), 255), (*dwp.rgb(EDGE), 255)
    picture[-1], picture[:, -1] = (*dwp.rgb(EDGE), 255), (*dwp.rgb(EDGE), 255)
    for at in (1, size - 2):
        picture[at, 1:-1] = (*dwp.rgb(frame), 255)
        picture[1:-1, at] = (*dwp.rgb(frame), 255)
    picture[2, 2:-2] = (*dwp.rgb("#281d13"), 255)
    picture[2:-2, 2] = (*dwp.rgb("#281d13"), 255)
    return picture


def item(screen, icon, x, y, size=22, count=None, frame="#785c3c", faded=False):
    """An item in its slot, with its count as the game writes one."""
    screen.fill(x + 1, y + 1, size, size, "#000000", 0.28)
    screen.put(slot(size, frame=frame), x, y)
    inset = (size - 16) // 2
    screen.put(dim(icon) if faded else icon, x + inset, y + inset)
    if count:
        screen.text(x + size - 1.5, y + size - 2, str(count), SMALL, "#ffffff", "rs", "#1e1208")


def dim(icon, light=0.42):
    """An item nobody can have yet: dark and almost grey."""
    out = icon.copy()
    grey = icon[..., :3].mean(-1, keepdims=True)
    out[..., :3] = (icon[..., :3] * 0.3 + grey * 0.7) * light + np.array([14, 10, 6])
    return out


def button(screen, x, y, w, label, state="ready", size=HEADING):
    """The spellbook's leather button, 17 high. ``state``: ready, hover or off."""
    grounds = {"ready": ("#57341e", "#382012", "#6c4428"), "hover": ("#7c4e2a", "#57341e", "#946034")}
    ground, low, high = grounds.get(state, ("#5a4c3c", "#4a3e30", "#6a5c4a"))
    gold = {"off": "#8a7a60"}.get(state, "#bc8830")
    screen.fill(x + 1, y + 2, w, 17, "#000000", 0.3)
    screen.fill(x, y, w, 17, "#1a0f09")
    screen.fill(x + 1, y + 1, w - 2, 15, gold)
    screen.fill(x + 2, y + 2, w - 4, 13, ground)
    screen.fill(x + 2, y + 2, w - 4, 1, high)
    screen.fill(x + 2, y + 14, w - 4, 1, low)
    if state != "off" and w > 60:
        star = dwp.sprite([".g.", "gwg", ".g."], {"g": "#bc8830", "w": "#fae096"})
        screen.put(star, x + 5, y + 7)
        screen.put(star, x + w - 8, y + 7)
    color = "#cfc2a8" if state == "off" else "#fff0ce"
    screen.text(x + w / 2, y + 12, label, size, color, "ms", None if state == "off" else "#1e1208")


def tabs(screen, x, y, icons, chosen, tab=42, badge=None):
    """The spellbook's tab bar, hanging under the window: 24 high, one icon a tab."""
    w = len(icons) * (tab + 1) + 3
    screen.fill(x, y, w, 23, "#120a06")
    screen.fill(x + 1, y + 23, w - 2, 1, "#120a06")
    screen.fill(x + 1, y, w - 2, 22, "#b0802c")
    for i, icon in enumerate(icons):
        left = x + 2 + i * (tab + 1)
        screen.fill(left, y, tab, 21, "#684622" if i == chosen else "#26180f")
        if i == chosen:
            screen.fill(left, y + 20, tab, 1, "#fad678")
            screen.fill(left, y + 19, tab, 1, "#966830")
        picture = icon if i == chosen else dim(icon, 0.72)
        screen.put(picture, left + (tab - icon.shape[1]) // 2, y + 10 - icon.shape[0] // 2)
        if badge and i in badge:
            seal = mark("reward")
            screen.put(seal, left + tab - 13, y + 1)
    return w


def window(screen, x, y, w, h, seed=1, lines=False):
    """A large window: the sheet's page with the book's fittings and clasp."""
    screen.fill(x + 3, y + 5, w, h, "#000000", 0.3)
    screen.put(framed(w, h, seed, lines), x, y)


def metal(screen, x, y, w, h):
    corners(screen, x, y, w, h)
    screen.put(clasp(), x + w // 2 - 21, y - 6)


def sheet(screen, x, y, w, h, seed=7):
    """A loose page laid over the map: paper with a torn lower edge and a shadow."""
    page = paper(w, h, seed)
    rng = np.random.default_rng(seed)
    tear = np.repeat(rng.integers(0, 3, w // 3 + 1), 3)[:w]
    for column in range(w):
        page[h - tear[column] :, column] = 0
    edge = dwp.outline(np.pad(page, ((1, 1), (1, 1), (0, 0))), "#4a3018")
    for at, strength in ((4, 0.16), (2, 0.24)):
        shadow = edge.copy()
        shadow[..., :3] = 0
        screen.put(shadow, x + at - 1, y + at - 1, strength)
    screen.put(edge, x - 1, y - 1)


def bar(screen, x, y, w, share, color=GREENS, h=5):
    """A progress bar sunk into the paper."""
    screen.fill(x, y, w, h, "#3c2e20")
    screen.fill(x + 1, y + 1, w - 2, h - 2, "#281d13")
    full = round((w - 2) * share)
    if full:
        screen.fill(x + 1, y + 1, full, h - 2, tuple(color[2]))
        screen.fill(x + 1, y + 1, full, 1, tuple(color[4]))


def scrollbar(screen, x, y, h, start, share):
    screen.fill(x, y, 3, h, "#2f2115", 0.3)
    screen.fill(x, y + round(h * start), 3, round(h * share), "#856540")


@cache
def _marks():
    def check(c):
        c.line([(2, 5.5), (4.5, 8.5), (9.5, 2)], 2.2, Along((2, 2), (9, 9), [0.95, 0.6]))

    def lock(c):
        c.line([(3.2, 5), (3.2, 3.4), *arc(5.5, 3.6, 2.3, 180, 0), (7.8, 5)], 1.3, 0.8)
        c.rectangle(1.6, 4.8, 7.8, 5.2, Along((1, 5), (9, 10), [0.85, 0.5, 0.3]))
        c.rectangle(5, 6.2, 1, 2.4, 0.02)

    def wax(c):
        c.circle(5.5, 5.5, 4.6, Around(4, 4, 6, [0.72, 0.52, 0.3]))
        c.rectangle(5, 2.6, 1, 3.4, 0.99)
        c.rectangle(5, 7.2, 1, 1, 0.99)

    def pin(c):
        c.line([(5.5, 6), (2, 9.5)], 1.2, 0.95)
        c.circle(6.6, 4.4, 3.2, Around(5.6, 3.2, 4.4, [0.99, 0.6, 0.3]))

    return {
        "done": dwp.relief(11, 11, check, GREENS, "#0c1c08"),
        "locked": dwp.relief(11, 11, lock, STEEL, EDGE),
        "reward": dwp.relief(11, 11, wax, RUBY, "#240606"),
        "pin": dwp.relief(11, 11, pin, RUBY, "#240606"),
    }


def mark(name):
    """A small sign on a quest: done, locked, reward (a wax seal) or pin."""
    return _marks()[name]
