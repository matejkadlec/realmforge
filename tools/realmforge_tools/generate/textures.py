"""Placeholder textures, used until real art exists for a piece of content."""

from __future__ import annotations

import colorsys
import hashlib
import math

from realmforge_tools.formats.png import Rgba, decode_rgba, encode_rgba

SIZE = 16


def placeholder_texture(seed: str, color: int | None = None) -> bytes:
    """A 16x16 checkered tile with an outline, colored by a hash of ``seed`` (the content id), or in ``color``
    (0xRRGGBB) when given.

    Deliberately unlike vanilla's magenta/black "missing texture", so a placeholder is easy to tell apart
    from a broken texture reference.
    """
    if color is None:
        hue = hashlib.sha256(seed.encode("utf-8")).digest()[0] / 256
        light = _rgb(hue, 0.45, 0.90)
        dark = _rgb(hue, 0.55, 0.65)
        outline = _rgb(hue, 0.70, 0.30)
    else:
        base = ((color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF)
        light, dark, outline = _shade(base, 1.2), _shade(base, 0.85), _shade(base, 0.4)
    transparent: Rgba = (0, 0, 0, 0)

    pixels: list[Rgba] = []
    last = SIZE - 1
    for y in range(SIZE):
        for x in range(SIZE):
            on_edge_x, on_edge_y = x in (0, last), y in (0, last)
            if on_edge_x and on_edge_y:
                pixels.append(transparent)  # rounded corners
            elif on_edge_x or on_edge_y:
                pixels.append(outline)
            else:
                pixels.append(light if (x // 4 + y // 4) % 2 == 0 else dark)
    return encode_rgba(SIZE, SIZE, pixels)


def _rgb(hue: float, saturation: float, value: float) -> Rgba:
    r, g, b = colorsys.hsv_to_rgb(hue, saturation, value)
    return round(r * 255), round(g * 255), round(b * 255), 255


def placeholder_block_texture(seed: str, width: int = SIZE, height: int = SIZE) -> bytes:
    """An opaque, speckled tile for a full block, 16x16 or ``width`` x ``height``, its grey tinted by a hash of ``seed``
    (the content id).

    A block's faces render without transparency, so it has no see-through corners like ``placeholder_texture``; the
    speckles come from the same hash, so the tile is the same on every machine.
    """
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    hue = digest[0] / 256
    base = 0.42 + digest[1] / 256 * 0.30
    pixels: list[Rgba] = []
    for y in range(height):
        for x in range(width):
            cell = hashlib.sha256(f"{seed}/{x}/{y}".encode()).digest()[0]
            # Mostly the base value, with lighter and darker flecks.
            shade = (
                base + ((cell % 9) - 4) * 0.025 + (0.12 if cell > 236 else 0.0) - (0.10 if cell < 16 else 0.0)
            )
            pixels.append(_rgb(hue, 0.12, min(max(shade, 0.0), 1.0)))
    return encode_rgba(width, height, pixels)


PLANT_BLADES = 6


def placeholder_plant_texture(seed: str, half: str = "") -> bytes:
    """A 16x16 plant on a transparent ground: a few leaning blades from a hash of ``seed`` (the block's id). ``half`` is
    the ``top`` or ``bottom`` of a plant two blocks tall, whose two textures join."""
    height = SIZE if half == "" else 2 * SIZE
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    shades = [_rgb(digest[0] / 256, 0.25, value) for value in (0.50, 0.62, 0.74)]
    pixels: list[Rgba] = [(0, 0, 0, 0)] * (SIZE * height)
    for blade in range(PLANT_BLADES):
        root, length, lean = digest[1 + 3 * blade : 4 + 3 * blade]
        x = 2 + 2 * blade + root % 2
        tall = height // 2 + 1 + length % (height // 2 - 2)
        for up in range(tall):
            # The blade bends further the higher it gets, up to 2 pixels to either side.
            column = x + round((lean % 5 - 2) * (up / height) ** 2)
            pixels[(height - 1 - up) * SIZE + column] = shades[blade % len(shades)]
    if half == "top":
        pixels = pixels[: SIZE * SIZE]
    elif half == "bottom":
        pixels = pixels[SIZE * SIZE :]
    return encode_rgba(SIZE, SIZE, pixels)


def placeholder_leaves_texture(seed: str) -> bytes:
    """A 16x16 tile of leaves: the speckles of ``placeholder_block_texture`` with about a quarter of them left out."""
    width, height, pixels = decode_rgba(placeholder_block_texture(seed))
    holes = b"".join(hashlib.sha256(f"{seed}/holes/{row}".encode()).digest()[:width] for row in range(height))
    return encode_rgba(
        width,
        height,
        [(0, 0, 0, 0) if hole < 64 else pixel for hole, pixel in zip(holes, pixels, strict=True)],
    )


VILLAGER_TEXTURE_SIZE = 64
# Where vanilla's villager model reads its jacket, the long robe over the body (VillagerModel: texOffs(0, 38), a box
# of 8 x 20 x 6): a strip of the four sides, 28 wide and 20 tall, under the 6 rows of its top and bottom faces.
VILLAGER_JACKET = (0, 44, 28, 64)


def placeholder_profession_texture(seed: str) -> bytes:
    """A 64x64 villager profession layer until real art exists: a checkered robe on the jacket's four sides, coloured
    by a hash of ``seed`` (the profession's id), and nothing else, so the villager under it shows through everywhere
    else. Checkered like ``placeholder_texture``, so it reads as a placeholder and not as a broken texture."""
    hue = hashlib.sha256(seed.encode("utf-8")).digest()[0] / 256
    light, dark, hem = _rgb(hue, 0.45, 0.80), _rgb(hue, 0.55, 0.55), _rgb(hue, 0.70, 0.30)
    left, top, right, bottom = VILLAGER_JACKET
    pixels: list[Rgba] = []
    for y in range(VILLAGER_TEXTURE_SIZE):
        for x in range(VILLAGER_TEXTURE_SIZE):
            if not (left <= x < right and top <= y < bottom):
                pixels.append((0, 0, 0, 0))
            elif y in (top, bottom - 1):
                pixels.append(hem)
            else:
                pixels.append(light if (x // 2 + y // 2) % 2 == 0 else dark)
    return encode_rgba(VILLAGER_TEXTURE_SIZE, VILLAGER_TEXTURE_SIZE, pixels)


EFFECT_ICON_SIZE = 18


def placeholder_effect_icon(color: int, category: str) -> bytes:
    """An 18x18 status effect icon (vanilla's size) until real art exists: a disc in the effect's colour (``color``,
    0xRRGGBB) with a darker rim and a lighter upper left, marked with a white arrow up for a beneficial effect, a
    black arrow down for a harmful one and a dot for a neutral one, on a transparent background."""
    base = ((color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF)
    centre = (EFFECT_ICON_SIZE - 1) / 2
    marks = _effect_mark(category)
    mark_colour: Rgba = (0, 0, 0, 255) if category == "harmful" else (255, 255, 255, 255)
    pixels: list[Rgba] = []
    for y in range(EFFECT_ICON_SIZE):
        for x in range(EFFECT_ICON_SIZE):
            radius = math.hypot(x - centre, y - centre)
            if radius > 8.4:
                pixels.append((0, 0, 0, 0))
            elif (x, y) in marks:
                pixels.append(mark_colour)
            elif radius > 7.2:
                pixels.append(_shade(base, 0.45))
            else:
                # Lighter toward the upper left, as if lit from there.
                pixels.append(_shade(base, 1.15 - (x + y) / (4 * EFFECT_ICON_SIZE)))
    return encode_rgba(EFFECT_ICON_SIZE, EFFECT_ICON_SIZE, pixels)


SCHOOL_ICON_SIZE = 8


def placeholder_school_icon(color: int) -> bytes:
    """An 8x8 spell school icon until real art exists, drawn inline before a spell's numbers as a text glyph (8 px, the
    font's height): a diamond in the school's colour (``color``, 0xRRGGBB) with a darker rim and a lighter upper left, 7
    px across like a capital letter, and an empty last column and row so it keeps a pixel from the number."""
    base = ((color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF)
    pixels: list[Rgba] = []
    for y in range(SCHOOL_ICON_SIZE):
        for x in range(SCHOOL_ICON_SIZE):
            distance = abs(x - 3) + abs(y - 3)
            if x == SCHOOL_ICON_SIZE - 1 or y == SCHOOL_ICON_SIZE - 1 or distance > 3:
                pixels.append((0, 0, 0, 0))
            elif distance == 3:
                pixels.append(_shade(base, 0.55))
            else:
                # Lighter toward the upper left, as if lit from there.
                pixels.append(_shade(base, 1.3 - (x + y) / 12))
    return encode_rgba(SCHOOL_ICON_SIZE, SCHOOL_ICON_SIZE, pixels)


def _shade(rgb: tuple[int, int, int], factor: float) -> Rgba:
    r, g, b = (min(255, max(0, round(channel * factor))) for channel in rgb)
    return r, g, b, 255


def _effect_mark(category: str) -> set[tuple[int, int]]:
    """The pixels of the icon's mark: an arrow up (beneficial) or down (harmful), or a dot (neutral)."""
    if category == "neutral":
        return {(x, y) for x in range(7, 11) for y in range(7, 11)}
    marks: set[tuple[int, int]] = set()
    for row in range(4):
        # The arrow's head: rows of 2, 4, 6 and 8 pixels, centred like the 2-pixel shaft.
        for x in range(8 - row, 10 + row):
            marks.add((x, 4 + row))
    for y in range(8, 14):
        marks.update({(8, y), (9, y)})
    if category == "harmful":
        marks = {(x, EFFECT_ICON_SIZE - 1 - y) for x, y in marks}
    return marks


# A placeholder material's patches: the tile is this many cells across, each cell a patch of one shade.
_MATERIAL_CELLS = 4


def placeholder_material_texture(seed: str, colors: list[int]) -> bytes:
    """A spell look's 16x16 material (``textures/spell/material/<look>.png``) until real art exists: soft patches in
    the look's ``colors`` (0xRRGGBB each, lightest first), from a hash of ``seed`` (the look's id), so it is the same
    on every machine. The patches are value noise on a lattice that wraps round the tile, with a little grain, so
    the tile has no seam and tiles as a material must (RLM-440: plain per-pixel noise read as static on a model)."""

    def unit(*parts: object) -> float:
        digest = hashlib.sha256("/".join(str(part) for part in (seed, *parts)).encode()).digest()
        return int.from_bytes(digest[:4], "big") / 2**32

    def lattice(cells: int, x: float, y: float) -> float:
        """Value noise of ``cells`` cells across the tile at pixel (x, y), smooth between the lattice's points."""
        size = SIZE / cells
        cell_x, cell_y = int(x // size), int(y // size)
        along_x, along_y = (x % size) / size, (y % size) / size
        along_x, along_y = along_x * along_x * (3 - 2 * along_x), along_y * along_y * (3 - 2 * along_y)
        corners = [
            unit(cells, (cell_x + dx) % cells, (cell_y + dy) % cells) for dy in (0, 1) for dx in (0, 1)
        ]
        top = corners[0] + (corners[1] - corners[0]) * along_x
        bottom = corners[2] + (corners[3] - corners[2]) * along_x
        return top + (bottom - top) * along_y

    values = [
        0.6 * lattice(_MATERIAL_CELLS, x, y)
        + 0.25 * lattice(_MATERIAL_CELLS * 2, x, y)
        + 0.15 * unit("grain", x, y)
        for y in range(SIZE)
        for x in range(SIZE)
    ]
    low, high = min(values), max(values)
    pixels: list[Rgba] = []
    for value in values:
        share = (value - low) / (high - low) if high > low else 0.0
        color = colors[min(len(colors) - 1, int(share * len(colors)))]
        pixels.append(((color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF, 255))
    return encode_rgba(SIZE, SIZE, pixels)


def particle_frame(rows: list[str]) -> bytes:
    """One frame of a particle of ours as a PNG: ``.`` is transparent, a hex digit from 1 to f an opaque grey from
    dark to white, which the game tints with each spawn's colour."""
    pixels: list[Rgba] = []
    for row in rows:
        for char in row:
            grey = 0 if char == "." else int(char, 16) * 17
            pixels.append((grey, grey, grey, 0 if char == "." else 255))
    return encode_rgba(len(rows[0]), len(rows), pixels)


EQUIPMENT_TEXTURE_SIZE = (64, 32)


def placeholder_equipment_texture(seed: str, color: int | None = None) -> bytes:
    """The 64x32 texture of worn armor (vanilla's humanoid armor layout, one for the body and one for the leggings),
    until real art exists: opaque cloth in ``color`` (0xRRGGBB), or a colour from a hash of ``seed`` (the look's id),
    woven in 2-pixel checks with a darker weft every fourth row, so it is the same on every machine."""
    if color is None:
        hue = hashlib.sha256(seed.encode("utf-8")).digest()[0] / 256
        light, dark, weft = _rgb(hue, 0.45, 0.85), _rgb(hue, 0.55, 0.70), _rgb(hue, 0.65, 0.45)
    else:
        base = ((color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF)
        light, dark, weft = _shade(base, 1.1), _shade(base, 0.9), _shade(base, 0.6)
    width, height = EQUIPMENT_TEXTURE_SIZE
    pixels: list[Rgba] = []
    for y in range(height):
        for x in range(width):
            if y % 4 == 3:
                pixels.append(weft)
            else:
                pixels.append(light if (x // 2 + y // 2) % 2 == 0 else dark)
    return encode_rgba(width, height, pixels)
