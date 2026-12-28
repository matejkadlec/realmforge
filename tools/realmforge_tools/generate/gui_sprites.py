"""Whole pictures of our windows (RLM-700, RLM-694): the spellbook's open book and the tabs' icons, as GUI sprites.

Matěj approved these pictures as they are drawn, so the pipeline changes nothing about them (ADR 0084): each approved
file of kind ``gui`` (``art/textures/gui/``, ``art/approved.py``) becomes one sprite, a pixel of the picture for a
pixel of the GUI. ``approved.GUI_SPRITES`` holds each picture's size and the sprite it becomes. Without its file a
sprite is a flat square of parchment, so the game never shows a missing texture.
"""

from __future__ import annotations

from pathlib import Path

from realmforge_tools.art import approved
from realmforge_tools.content import Content
from realmforge_tools.formats.png import Rgba
from realmforge_tools.project import MOD_ID, RepoPaths

# A colour of art/palette/realmforge.gpl.
FLAT: Rgba = (246, 230, 184, 255)  # parchment 4, the stand-in for a picture without its file


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    sprites = paths.mod_generated / "resources" / "assets" / MOD_ID / "textures" / "gui" / "sprites"
    return {
        sprites / f"{picture.sprite}.png": approved.placeholder_or_approved(
            paths, approved.GUI, name, approved.solid(picture.width, picture.height, FLAT)
        )
        for name, picture in approved.GUI_SPRITES.items()
    }
