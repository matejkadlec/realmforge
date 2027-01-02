"""What the drawn spell and effect icons share (RLM-702): the scripts in ``art/draw/`` build every icon from it, so the
set keeps one light, one outline and one kind of ground.

An icon is a painted ground with reliefs over it, drawn on a grid: 22 for a spell, 18 for a status effect. A spell's
icon can be drawn smaller than its grid, which is how its effect shows the same subject (``Grid(22)`` with a ground of
18 x 18). Only the scripts import this module: draw-with-python is a development dependency.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import dwp
from dwp.minecraft import icons

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

SPELL_SIZE = 22
EFFECT_SIZE = 18
EDGE = "#0e0808"  # the palette's "icon edge"


@dataclass(frozen=True)
class Grid:
    """The square an icon's shapes are written on. ``ground`` starts an icon and decides its size in pixels; the other
    tools read it from the icon and scale the grid to it. ``bright`` is the lightest tone of the grounds."""

    size: int
    bright: float

    def ground(
        self,
        colours: Any,
        x: float,
        y: float,
        reach: float = 0.75,
        rays: int = 0,
        seed: int = 1,
        size: int | None = None,
    ) -> Any:
        """A painted ground, brightest at (x, y) of the grid, ``size`` pixels wide (the grid's own unless given)."""
        pixels = size or self.size
        scale = pixels / self.size
        return icons.ground(
            pixels,
            colours,
            middle=(x * scale, y * scale),
            reach=reach,
            rays=rays,
            clouds=0.12,
            bright=self.bright,
            seed=seed,
        )

    def part(self, icon: Any, draw: Callable[[Any], object], colours: Any, edge: Any = EDGE) -> Any:
        """One material laid over the icon."""
        pixels = len(icon)
        scale = pixels / self.size

        def scaled(c: Any) -> None:
            if pixels == self.size:
                draw(c)
                return
            with c.moved(0, 0, size=(scale, scale), about=(0, 0)):
                draw(c)

        return dwp.paste(icon, dwp.relief(pixels, pixels, scaled, colours, edge, cover=0.42))

    def dots(self, icon: Any, colour: Any, *places: tuple[int, int]) -> Any:
        """Single pixels put where they belong: glowing eyes, drops, sparks."""
        scale = len(icon) / self.size
        for x, y in places:
            icon[int((y + 0.5) * scale), int((x + 0.5) * scale)] = (*colour, 255)
        return icon

    def both_sides(self, c: Any) -> Iterator[int]:
        """The left half's shapes drawn on both sides of the middle: x counts from the middle outward."""
        for side in (1, -1):
            with c.moved(self.size / 2, 0, size=(side, 1)):
                yield side


SPELL = Grid(SPELL_SIZE, bright=0.95)
EFFECT = Grid(EFFECT_SIZE, bright=0.9)
