"""Drawn pictures (ADR 0081, RLM-701): the scripts of ``art/draw/``, ``rf art draw`` and the gallery beside today's."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from realmforge_tools.art import approved, draw, gallery
from realmforge_tools.art.palette import DEFAULT_PALETTE
from realmforge_tools.art.texture import Image
from realmforge_tools.cli import main
from realmforge_tools.content import load_content
from realmforge_tools.generate.spells import full_slot_icons, spell_icons
from realmforge_tools.project import REPO_ROOT, RepoPaths

STEEL = (126, 138, 154, 255)  # icon steel 4
BLACK = (14, 8, 8, 255)  # icon edge

SCRIPT = """
import numpy as np

from realmforge_tools.art.draw import ramp


def draw():
    picture = np.zeros(({height}, 22, 4), np.uint8)
    picture[:] = (*{colour}, {alpha})
    return {{"{target}": picture}}
"""


@pytest.fixture
def art_repo(tmp_path: Path) -> RepoPaths:
    """An empty repository with the palette, for scripts of a test."""
    (tmp_path / DEFAULT_PALETTE).parent.mkdir(parents=True)
    shutil.copy(REPO_ROOT / DEFAULT_PALETTE, tmp_path / DEFAULT_PALETTE)
    return RepoPaths(tmp_path)


def _script(
    repo: RepoPaths,
    target: str = "spell/slam",
    colour: str = "ramp('icon steel')[3]",
    alpha: int = 255,
    height: int = 22,
) -> Path:
    file = repo.root / draw.DRAW_DIR / "sample.py"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(SCRIPT.format(target=target, colour=colour, alpha=alpha, height=height), "utf-8")
    return file


@pytest.mark.parametrize("name", sorted(draw.scripts(RepoPaths())))
def test_a_scripts_pictures_are_the_committed_ones(name: str) -> None:
    """A script and its pictures change together: after an edit, run ``uv run rf art draw <script>``."""
    paths = RepoPaths()
    assert draw.outdated(paths, draw.run(paths, draw.find(paths, name))) == []


def test_the_drawn_spell_icons_fill_their_slots() -> None:
    paths = RepoPaths()
    drawn = {
        target.removeprefix("spell/")
        for name in ("arms_icons", "frost_icons", "spell_icons")
        for target in draw.run(paths, draw.find(paths, name))
        if target.startswith("spell/")
    }
    assert len(drawn) == 26
    assert set(full_slot_icons(spell_icons(load_content(paths), paths), paths)) == drawn


def test_an_icon_drawn_smaller_keeps_its_places() -> None:
    """A spell's effect is the spell's icon on 18 pixels: the kit scales the grid of 22 to them (RLM-702)."""
    from realmforge_tools.art.icon_kit import EDGE, SPELL

    for size in (22, 18):
        icon = SPELL.ground(draw.ramp("ground red"), 11, 11, size=size)
        assert icon.shape == (size, size, 4)
        icon = SPELL.part(icon, lambda c: c.rectangle(0, 0, 11, 11, 1), draw.ramp("icon steel"), None)
        light = tuple(draw.ramp("icon steel")[-1])
        assert tuple(icon[size // 2 - 1, size // 2 - 1, :3]) == light
        assert tuple(icon[size // 2, size // 2, :3]) != light
        icon = SPELL.dots(icon, (1, 2, 3), (21, 21))
        assert tuple(icon[size - 1, size - 1]) == (1, 2, 3, 255)
    assert EDGE == "#0e0808"


def test_drawing_writes_only_what_changed(art_repo: RepoPaths) -> None:
    images = draw.run(art_repo, _script(art_repo))
    assert images == {"spell/slam": Image(22, 22, (STEEL,) * 484)}
    assert draw.outdated(art_repo, images) == ["spell/slam"]
    assert draw.write(art_repo, images) == ["spell/slam"]
    assert approved.image(art_repo, "spell", "slam") == images["spell/slam"]
    assert draw.write(art_repo, images) == []

    (approved.approved_dir(art_repo) / "spell" / "slam.png").write_bytes(b"not a picture")
    assert draw.outdated(art_repo, images) == ["spell/slam"]


@pytest.mark.parametrize(
    ("script", "message"),
    [
        ({"height": 21}, "spell/slam is 22 x 21; this texture is 22 x 22 or 16 x 16"),
        ({"alpha": 128}, "it has half-transparent pixels"),
        ({"colour": "(1, 2, 3)"}, "it has colours outside the project palette"),
        ({"colour": "ramp('no such ramp')[0]"}, "has no ramp 'no such ramp'"),
        ({"target": "spells/slam"}, "'spells/slam' is not <"),
        ({"target": "spell/../slam"}, "is not <"),
        ({"target": "gui/no_such_part"}, "no GUI picture has the id 'no_such_part'"),
    ],
)
def test_a_picture_the_game_cannot_take_is_refused(
    art_repo: RepoPaths, script: dict[str, object], message: str
) -> None:
    with pytest.raises(draw.DrawError) as error:
        draw.run(art_repo, _script(art_repo, **script))
    assert message in str(error.value)
    assert not approved.approved_dir(art_repo).exists()


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("x = 1\n", "has no function draw()"),
        ("def draw():\n    return {}\n", "returned no picture"),
        ("def draw():\n    return {'spell/slam': 1}\n", "is no picture"),
    ],
)
def test_a_script_that_breaks_its_contract_is_refused(art_repo: RepoPaths, source: str, message: str) -> None:
    file = _script(art_repo)
    file.write_text(source, "utf-8")
    with pytest.raises(draw.DrawError, match=message.replace("(", r"\(").replace(")", r"\)")):
        draw.run(art_repo, file)


def test_an_unknown_script_names_the_known_ones(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["art", "draw", "no_such_script"]) == 1
    assert "there are: arms_icons" in capsys.readouterr().err
    assert main(["art", "gallery", "no_such_script"]) == 1
    assert "there are: arms_icons" in capsys.readouterr().err


def test_todays_pictures_come_from_git(art_repo: RepoPaths) -> None:
    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(art_repo.root), *identity, *args], check=True, capture_output=True)

    old = Image(16, 16, (BLACK,) * 256)
    draw.write(art_repo, {"spell/slam": old})
    git("init", "-q")
    git("add", "art")
    git("commit", "-q", "-m", "today")
    draw.write(art_repo, {"spell/slam": Image(22, 22, (STEEL,) * 484)})

    assert draw.published(art_repo, ["spell/slam", "spell/new"], "HEAD") == {
        "spell/slam": old,
        "spell/new": None,
    }
    with pytest.raises(draw.DrawError, match="no revision 'nowhere'"):
        draw.published(art_repo, ["spell/slam"], "nowhere")


def test_the_gallery_shows_today_beside_the_new_picture() -> None:
    new, today = Image(22, 22, (STEEL,) * 484), Image(16, 16, (BLACK,) * 256)
    pictures = (
        gallery.Drawn("spell/slam", new, today, (178, 86, 13)),
        gallery.Drawn("item/ruby", today, None),
    )
    page = gallery.comparison("Sample", pictures)
    assert page == gallery.comparison("Sample", pictures)
    assert page.index("<h3>Today</h3>") < page.index("<h3>New</h3>")
    # An icon at the game's size stands in its slot of 24; a picture without a slot is shown as it is.
    assert all(f'style="width: {24 * scale}px"' in page for scale in (1, 2, 3))
    assert 'style="width: 48px"' in page.split('id="item/ruby"')[1]
    assert "No picture yet" in page.split('id="item/ruby"')[1]


def test_an_icon_stands_in_the_middle_of_its_slot() -> None:
    frame = (178, 86, 13)
    full = gallery.in_slot(Image(22, 22, (STEEL,) * 484), frame)
    assert {full.pixels[0], full.pixels[23], full.pixels[-1]} == {(*frame, 255)}
    assert full.pixels.count(STEEL) == 484
    small = gallery.in_slot(Image(16, 16, (STEEL,) * 256), frame)
    assert small.pixels.count(STEEL) == 256
    assert small.pixels[4 * 24 + 4] == STEEL and small.pixels[3 * 24 + 4] != STEEL
