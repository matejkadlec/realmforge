"""Our logos and icon (RLM-692): the sources in art/branding/ and the logo in each mod's jar."""

from __future__ import annotations

import re

import pytest

from realmforge_tools.formats.png import decode_rgba
from realmforge_tools.project import RepoPaths


@pytest.mark.parametrize("size", [16, 32, 48, 64, 128, 256, 1024])
def test_every_icon_has_the_size_its_name_says_and_a_transparent_background(size: int) -> None:
    data = (RepoPaths().root / "art/branding" / f"realmforge-icon-{size}.png").read_bytes()
    width, height, pixels = decode_rgba(data)
    assert (width, height) == (size, size)
    assert pixels[0][3] == 0, "the top left corner lies outside the gate"


@pytest.mark.parametrize(
    ("logo", "mod"), [("realmforge-logo.png", "mod"), ("realmforge-qa-logo.png", "qa-mod")]
)
def test_each_mod_names_and_ships_its_logo_at_256_pixels(logo: str, mod: str) -> None:
    main = RepoPaths().root / mod / "src/main"
    metadata = (main / "templates/META-INF/neoforge.mods.toml").read_text(encoding="utf-8")
    assert re.findall(r'^logoFile = "(.*)"$', metadata, re.MULTILINE) == [logo]
    width, height, pixels = decode_rgba((main / "resources" / logo).read_bytes())
    assert (width, height) == (256, 256)
    assert pixels[0][3] == 0, "the background is transparent"
