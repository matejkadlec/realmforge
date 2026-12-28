"""Pictures in blocks: a small picture set into a wall, one block a pixel (RLM-781).

A picture is drawn as rows of characters or as a small PNG in exactly the palette's colours. Each character or colour
names a block and how deep it sits: 0 is flush with the wall, 1 is cut one block into it, -1 stands out of it. Rows
read as a person sees them who stands in the room and faces the wall: the first row on top, from their left to their
right.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.rooms.kit.materials import Material

EMPTY = " "
"""The character of a pixel that leaves the wall as it is. In a PNG: a fully transparent pixel."""


@dataclass(frozen=True)
class Ink:
    """What a pixel is made of: a block, and how many blocks it is cut into the wall (negative: it stands out)."""

    material: Material
    depth: int = 0


Palette = Mapping[str, "Material | Ink"]


@dataclass(frozen=True)
class Picture:
    """A picture of ``rows`` of characters, all equally long, and the ink of each character."""

    rows: tuple[str, ...]
    inks: Mapping[str, Ink]

    @classmethod
    def drawn(cls, rows: Sequence[str], palette: Palette, depth: int = 0) -> Picture:
        """A picture from rows of characters. ``depth`` is the depth of every ink that names none of its own."""
        if not rows or any(len(row) != len(rows[0]) for row in rows):
            lengths = sorted({len(row) for row in rows})
            raise ValueError(f"a picture's rows must be equally long; these are {lengths}")
        missing = sorted({char for row in rows for char in row} - set(palette) - {EMPTY})
        if missing:
            raise ValueError(f"the palette has no ink for {missing}")
        inks = {char: ink if isinstance(ink, Ink) else Ink(ink, depth) for char, ink in palette.items()}
        return cls(tuple(rows), inks)

    @classmethod
    def from_png(cls, path: Path, palette: Mapping[str, Material | Ink], depth: int = 0) -> Picture:
        """A picture from a PNG whose every pixel is one of the palette's colours (``#rrggbb``) or transparent."""
        width, height, pixels = decode_rgba(path.read_bytes())
        chars = {colour.lower(): chr(0xE000 + i) for i, colour in enumerate(palette)}
        rows = []
        for y in range(height):
            row = ""
            for x in range(width):
                red, green, blue, alpha = pixels[y * width + x]
                colour = f"#{red:02x}{green:02x}{blue:02x}"
                if alpha == 0:
                    row += EMPTY
                elif colour in chars:
                    row += chars[colour]
                else:
                    raise ValueError(
                        f"{path.name}: the pixel at {x}, {y} is {colour}, which the palette lacks"
                    )
            rows.append(row)
        return cls.drawn(rows, {chars[c.lower()]: ink for c, ink in palette.items()}, depth)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)

    def flipped(self) -> Picture:
        """The picture seen in a mirror: left and right change places."""
        return Picture(tuple(row[::-1] for row in self.rows), self.inks)
