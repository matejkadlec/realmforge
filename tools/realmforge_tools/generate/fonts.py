"""Our fonts: glyphs of our own that text draws (RLM-340), as a bitmap font provider and its texture.

``assets/realmforge/font/symbols.json`` is the font ``realmforge:symbols``; each symbol is one private-use code point
in it, drawn on the default Minecraft font's grid (8x8 cells, ascent 7: rows 0 to 6 above the baseline, the bottom
row below it), so it sits beside letters at their height and pixel size. A bitmap glyph takes the text colour as a
tint: its white pixels take the colour of the text that draws it, its black pixels stay black. Spaces of our own,
narrow or negative, move the next glyph (a ``space`` provider in the same font). The game reads the font and the code
points from ``client/compat/MobLevelLabel`` (``SYMBOLS``, ``STEP_BACK``, ``SKULL``).

The typeface of our windows (RLM-694; Matěj, 2026-12-27, ADR 0084) is Philosopher Bold, ``font/philosopher.ttf`` in the
mod's own resources, with its licence beside it. The game rasterises a TrueType font once per font definition, for a
fixed number of texture pixels per GUI pixel (``oversample``), and draws those pixels without smoothing, so text is
only sharp where that number is the screen's. ``FACES`` are the text sizes a window uses, and each is written once per
number of screen pixels a GUI pixel may cover (``STEPS``): ``realmforge:text/2`` is the running text at GUI scale 2.
``GeneratedTypeface`` hands the steps to the client (``client/screen/Lettering``), which picks the font.

Every one takes the characters Philosopher lacks (arrows, Greek, some Czech capitals) from ``realmforge:fallback``: the
default Minecraft font's own sheets and spaces, about 2,400 characters. It is not the whole default font, whose Unifont
holds every other script: at each start and resource reload the game walks through all characters of each font on the
render thread, which took over a second for these fonts together. A translation into such a script puts
``minecraft:default`` into ``realmforge:fallback`` in its resource pack, one file for all of them.
"""

from __future__ import annotations

from pathlib import Path

from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.formats.png import Rgba, encode_rgba
from realmforge_tools.generate.javagen import header, java_file_path, string_literal
from realmforge_tools.project import JAVA_PACKAGE, MOD_ID, RepoPaths

GENERATED_PACKAGE = f"{JAVA_PACKAGE}.generated"
FONT = "symbols"
CELL = 8
ASCENT = 7
# Pixel colours, each a colour of art/palette/realmforge.gpl.
PIXELS: dict[str, Rgba] = {
    ".": (0, 0, 0, 0),
    "W": (255, 255, 255, 255),  # white: drawn in the text's colour
    "K": (11, 11, 14, 255),  # black: stays black in any colour
}
# The skull of the mob level label (RLM-340), shown for a mob five or more levels above the player (RLM-338): a skull
# in the label's blood red with black eyes (Matěj's playtest, 2026-10-22).
SKULL_ROWS = (
    ".WWWWW..",
    "WWWWWWW.",
    "WKKWKKW.",
    "WKKWKKW.",
    "WWW.WWW.",
    ".WWWWW..",
    ".W.W.W..",
    "........",
)
# Each symbol: its code point and its rows, in the order the texture holds them, left to right.
SYMBOLS: tuple[tuple[str, tuple[str, ...]], ...] = (("\ue000", SKULL_ROWS),)
# Each space: its code point and its advance in pixels. U+E001 steps 3 pixels back into the bold space (4 pixels and
# the bold pixel) that the label's "Lv. " ends with, which halves the gap between the dot and the skull from 6 pixels
# to 3 (Matěj, 2026-10-22: none looked cramped, the whole space too wide).
SPACES: tuple[tuple[str, int], ...] = (("\ue001", -3),)


# The typeface: the file under assets/realmforge/font/, its sizes in GUI pixels by name, and the screen pixels per GUI
# pixel it is written for. A window that a small screen shrinks shrinks to one of these steps.
TYPEFACE = f"{MOD_ID}:philosopher.ttf"
FALLBACK = "fallback"
FACES: dict[str, int] = {"title": 14, "heading": 11, "text": 9, "small": 8}
STEPS: tuple[float, ...] = (1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8)


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    assets = paths.mod_generated / "resources" / "assets" / MOD_ID
    typeface = {
        assets / "font" / face / f"{step:g}.json": dump_json(
            {
                "providers": [
                    {"type": "ttf", "file": TYPEFACE, "size": size, "oversample": step},
                    {"type": "reference", "id": f"{MOD_ID}:{FALLBACK}"},
                ]
            }
        )
        for face, size in FACES.items()
        for step in STEPS
    }
    java = java_file_path(paths.mod_generated / "java", GENERATED_PACKAGE, "GeneratedTypeface")
    return {
        **typeface,
        assets / "font" / f"{FALLBACK}.json": dump_json(
            {
                "providers": [
                    {"type": "reference", "id": "minecraft:include/space"},
                    {"type": "reference", "id": "minecraft:include/default"},
                ]
            }
        ),
        java: _steps(),
        assets / "font" / f"{FONT}.json": dump_json(
            {
                "providers": [
                    {
                        "type": "bitmap",
                        "file": f"{MOD_ID}:font/{FONT}.png",
                        "ascent": ASCENT,
                        "chars": ["".join(char for char, _ in SYMBOLS)],
                    },
                    {"type": "space", "advances": dict(SPACES)},
                ]
            }
        ),
        assets / "textures" / "font" / f"{FONT}.png": texture(),
    }


def _steps() -> bytes:
    steps = ", ".join(string_literal(f"{step:g}") for step in STEPS)
    return (
        header(Path(__file__), "its own tables") + f"package {GENERATED_PACKAGE};\n"
        "\n"
        "import java.util.List;\n"
        "\n"
        "/** What the fonts of our windows' typeface were written for (RLM-694, {@code client/screen/Lettering}). */\n"
        "public final class GeneratedTypeface {\n"
        "    /**\n"
        "     * The screen pixels a GUI pixel may cover, ascending; the font {@code realmforge:<face>/<step>} is sharp\n"
        "     * there.\n"
        "     */\n"
        f"    public static final List<String> STEPS = List.of({steps});\n"
        "\n"
        "    private GeneratedTypeface() {\n"
        "    }\n"
        "}\n"
    ).encode("utf-8")


def texture() -> bytes:
    """The symbols side by side, one 8x8 cell each."""
    for char, rows in SYMBOLS:
        if len(rows) != CELL or any(len(row) != CELL for row in rows):
            raise ValueError(f"symbol U+{ord(char):04X} is not {CELL}x{CELL} pixels")
    pixels = [PIXELS[rows[y][x]] for y in range(CELL) for _, rows in SYMBOLS for x in range(CELL)]
    return encode_rgba(CELL * len(SYMBOLS), CELL, pixels)
