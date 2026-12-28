"""Approved art (A1, RLM-642): the cleaned textures in ``art/textures/`` take the generated placeholders' place, and
what is built on it: spell icons, drawn school icons, the spellbook's book texture and the gallery's picks."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from realmforge_tools.art import approved, gallery
from realmforge_tools.art.palette import DEFAULT_PALETTE, load_gpl
from realmforge_tools.formats.png import Rgba, decode_rgba, encode_rgba
from realmforge_tools.generate import generate_all, school_icons, spellbook
from realmforge_tools.generate.textures import placeholder_texture
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.validate import load_and_validate

ASSETS = "mod/src/generated/resources/assets/realmforge"
# The player spells whose icons the first batch drew (RLM-588, RLM-591, RLM-642): M1's two trees and the spells beside
# them, as they were on 2026-11-10.
FIRST_BATCH_SPELLS = frozenset(
    {
        "arcane_missiles",
        "battle_shout",
        "battle_stance",
        "blizzard",
        "bloodthirst",
        "charge",
        "cone_of_cold",
        "deep_wounds",
        "execute",
        "fireball",
        "frostbite",
        "frostbolt",
        "frost_nova",
        "ice_barrier",
        "ice_lance",
        "improved_frostbolt",
        "overpower",
        "reckless_strike",
        "rend",
        "shatter",
        "shield_bash",
        "slam",
        "two_handed_weapon_specialization",
        "victory_rush",
        "will_to_survive",
    }
)
ICE: Rgba = (140, 204, 244, 255)  # frost 6
DARK: Rgba = (33, 72, 145, 255)  # frost 3
CLEAR: Rgba = (0, 0, 0, 0)


@pytest.fixture
def art_repo(repo: RepoPaths) -> RepoPaths:
    """The scratch checkout with the project palette, and no approved art yet."""
    palette = repo.root / DEFAULT_PALETTE
    palette.parent.mkdir(parents=True)
    shutil.copy(REPO_ROOT / DEFAULT_PALETTE, palette)
    return repo


def _art(repo: RepoPaths, name: str, pixels: list[Rgba], width: int = 16) -> Path:
    file = repo.root / "art" / "textures" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(encode_rgba(width, len(pixels) // width, pixels))
    return file


def _icon(size: int = 16) -> list[Rgba]:
    """A diamond of two palette colours on a clear ground."""
    middle = (size - 1) / 2
    return [
        (ICE if abs(x - middle) + abs(y - middle) < size / 4 else DARK)
        if abs(x - middle) + abs(y - middle) < size / 2
        else CLEAR
        for y in range(size)
        for x in range(size)
    ]


def _generated(repo: RepoPaths) -> dict[str, bytes]:
    content, _ = load_and_validate(repo)
    return {repo.rel(path): data for path, data in generate_all(content, repo).items()}


def _problems(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(problem) for problem in excinfo.value.problems]


def test_without_art_every_texture_is_its_placeholder(art_repo: RepoPaths) -> None:
    content, _ = load_and_validate(art_repo)
    files = {art_repo.rel(path): data for path, data in generate_all(content, art_repo).items()}
    assert not [name for name in files if name.startswith(f"{ASSETS}/textures/gui/sprites/spell/")]
    ruby = next(entry.model for entry in content.items if entry.model.id == "ruby")
    assert files[f"{ASSETS}/textures/item/ruby.png"] == placeholder_texture(
        "realmforge:ruby", int(ruby.color.removeprefix("#"), 16)
    )
    icons = files[
        "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedSpellIcons.java"
    ]
    assert "Set<String> SPELLS = Set.of();" in icons.decode()


def test_approved_art_takes_the_placeholders_place(art_repo: RepoPaths) -> None:
    icon = _icon()
    _art(art_repo, "spell/frostbolt.png", icon)
    _art(art_repo, "item/ruby.png", icon)
    files = _generated(art_repo)

    assert decode_rgba(files[f"{ASSETS}/textures/gui/sprites/spell/frostbolt.png"]) == (16, 16, icon)
    assert decode_rgba(files[f"{ASSETS}/textures/item/ruby.png"]) == (16, 16, icon)
    # A spell without art gets no sprite, and only the spells with one are listed for the client.
    assert f"{ASSETS}/textures/gui/sprites/spell/fireball.png" not in files
    listed = files[
        "mod/src/generated/java/io/github/matejkadlec/realmforge/generated/GeneratedSpellIcons.java"
    ]
    assert 'SPELLS = Set.of("frostbolt");' in listed.decode()


def test_a_looks_material_takes_its_placeholders_place(art_repo: RepoPaths) -> None:
    # RLM-440: the one tile every model of a look is drawn with (ADR 0073) is art/textures/material/<look>.png.
    before = _generated(art_repo)
    tile = [ICE if (x + y) % 3 else DARK for y in range(16) for x in range(16)]
    _art(art_repo, "material/frost.png", tile)
    files = _generated(art_repo)

    frost = f"{ASSETS}/textures/spell/material/frost.png"
    fire = f"{ASSETS}/textures/spell/material/fire.png"
    assert decode_rgba(files[frost]) == (16, 16, tile)
    assert files[frost] != before[frost]
    assert files[fire] == before[fire], "a look without art keeps its placeholder"
    assert approved.ids(art_repo, approved.MATERIAL) == ("frost",)


def test_generated_art_is_reencoded_whatever_wrote_the_file(art_repo: RepoPaths) -> None:
    """An image editor's PNG (compressed, another chunk layout) gives the same generated bytes as ours."""
    import struct
    import zlib

    icon = _icon()
    rows = b"".join(b"\x00" + b"".join(bytes(p) for p in icon[y * 16 : y * 16 + 16]) for y in range(16))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    compressed = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0))
        + chunk(b"tEXt", b"Software\x00an editor")
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )
    file = art_repo.root / "art" / "textures" / "spell" / "frostbolt.png"
    file.parent.mkdir(parents=True)
    file.write_bytes(compressed)

    assert _generated(art_repo)[f"{ASSETS}/textures/gui/sprites/spell/frostbolt.png"] == encode_rgba(
        16, 16, icon
    )


def test_a_small_effect_icon_is_centred_on_vanillas_size(art_repo: RepoPaths) -> None:
    icon = _icon()
    _art(art_repo, "effect/frozen.png", icon)
    width, height, pixels = decode_rgba(_generated(art_repo)[f"{ASSETS}/textures/mob_effect/frozen.png"])

    assert (width, height) == (18, 18)
    assert all(
        pixels[y * 18 + x] == CLEAR for y in range(18) for x in range(18) if x in (0, 17) or y in (0, 17)
    )
    assert [pixels[(y + 1) * 18 + x + 1] for y in range(16) for x in range(16)] == icon


def test_an_effect_icon_of_vanillas_size_is_taken_as_it_is(art_repo: RepoPaths) -> None:
    icon = _icon(18)
    _art(art_repo, "effect/frozen.png", icon, width=18)
    assert decode_rgba(_generated(art_repo)[f"{ASSETS}/textures/mob_effect/frozen.png"]) == (18, 18, icon)


@pytest.mark.parametrize(
    ("name", "pixels", "width", "message"),
    [
        ("spell/frostbolt.png", _icon(32), 32, "is 32 x 32; this texture is 22 x 22 or 16 x 16"),
        ("effect/frozen.png", _icon(32), 32, "is 32 x 32; this texture is 18 x 18 or 16 x 16"),
        ("gui/spellbook_page.png", [ICE] * 256, 16, "is 16 x 16; this texture is 64 x 64"),
        ("gui/spellbook_cover.png", _icon(), 16, "a GUI part is a tile without transparent pixels"),
        ("spell/no_such_spell.png", _icon(), 16, "no spell has the id 'no_such_spell'"),
        ("item/no_such_item.png", _icon(), 16, "no item has the id 'no_such_item'"),
        ("gui/no_such_part.png", _icon(), 16, "no GUI part has the id 'no_such_part'"),
        ("spell/frostbolt.png", [(1, 2, 3, 255)] * 256, 16, "it has colours outside the project palette"),
        ("spell/frostbolt.png", [(140, 204, 244, 128)] * 256, 16, "it has half-transparent pixels"),
        (
            "mob/hewn_sentinel.png",
            _icon(),
            16,
            "approved art is art/textures/<item|spell|effect|gui|armor|armor_trim|block|material>/<id>.png",
        ),
        # A block's tile (RLM-301): of a block whose kind takes one, without transparent pixels.
        ("block/vaultstone.png", _icon(), 16, "a block's tile is a tile without transparent pixels"),
        ("block/no_such_block.png", [ICE] * 256, 16, "no block has the id 'no_such_block'"),
        (
            "block/realm_portal.png",
            [ICE] * 256,
            16,
            "the block 'realm_portal' takes no tile: only a block of kind simple or gatewright_bricks does",
        ),
        ("block/vaultstone.png", [ICE] * 1024, 32, "is 32 x 32; this texture is 16 x 16"),
        # A spell look's material (RLM-440): of a look, a 16 x 16 tile without transparent pixels.
        ("material/frost.png", _icon(), 16, "a spell look's material is a tile without transparent pixels"),
        ("material/no_such_look.png", [ICE] * 256, 16, "no spell look has the id 'no_such_look'"),
        ("material/frost.png", [ICE] * 1024, 32, "is 32 x 32; this texture is 16 x 16"),
        ("material/frost.png", [(1, 2, 3, 255)] * 256, 16, "it has colours outside the project palette"),
    ],
)
def test_validation_refuses_art_the_cleanup_did_not_write(
    art_repo: RepoPaths, name: str, pixels: list[Rgba], width: int, message: str
) -> None:
    _art(art_repo, name, pixels, width)
    problems = _problems(art_repo)
    assert len(problems) == 1
    assert problems[0].startswith(f"art/textures/{name}: ")
    assert message in problems[0]


def test_validation_refuses_a_file_that_is_no_png(art_repo: RepoPaths) -> None:
    file = art_repo.root / "art" / "textures" / "spell" / "frostbolt.png"
    file.parent.mkdir(parents=True)
    file.write_bytes(b"not a picture")
    assert "not a PNG the pipeline reads" in _problems(art_repo)[0]

    file.unlink()
    (file.parent / "notes.txt").write_text("stray", "utf-8")
    assert "approved art is art/textures/" in _problems(art_repo)[0]


def test_the_repositorys_art_is_clean_and_names_content() -> None:
    paths = RepoPaths()
    content, _ = load_and_validate(paths)
    assert approved.problems(paths, content) == []
    # The player spells of the first icon batch keep their icons (RLM-588, RLM-591, RLM-642). A spell added later
    # may still show its initials until a script in art/draw/ draws its icon (ADR 0081).
    assert set(approved.ids(paths, approved.SPELL)) >= FIRST_BATCH_SPELLS
    # Rend's and Deep Wounds' effects show their spells' icons, as WoW shows a debuff (RLM-601). Rend's spell icon is
    # drawn (RLM-701) and its effect's follows with the other effect icons (RLM-702).
    assert {"frozen", "rend", "deep_wounds"} <= set(approved.ids(paths, approved.EFFECT))
    root = approved.approved_dir(paths)
    effect_icon = (root / approved.EFFECT / "deep_wounds.png").read_bytes()
    assert effect_icon == (root / approved.SPELL / "deep_wounds.png").read_bytes()


def test_the_school_icons_are_drawn_in_palette_colours_with_their_gap() -> None:
    palette = {color.rgb for color in load_gpl(REPO_ROOT / DEFAULT_PALETTE).colors}
    for letter, rgba in school_icons.PIXELS.items():
        assert rgba[3] == 0 or rgba[:3] in palette, f"{letter!r} is not a palette colour"
    assert set(school_icons.ICONS) == {"fire", "frost", "arcane", "physical"}
    for school, rows in school_icons.ICONS.items():
        icon = school_icons.drawn_icon(school)
        assert icon is not None
        width, height, pixels = decode_rgba(icon)
        assert (width, height) == (8, 8)
        # The last column and row stay empty: the gap before the number the icon stands in front of.
        assert all(pixels[y * 8 + 7][3] == 0 for y in range(8)) and all(
            pixels[7 * 8 + x][3] == 0 for x in range(8)
        )
        assert sum(1 for pixel in pixels if pixel[3]) >= 12, f"{school}: too faint to read at 8 px"
        assert rows == tuple(rows), school
    assert school_icons.drawn_icon("holy") is None


def test_a_school_without_a_drawn_icon_keeps_its_placeholder(repo: RepoPaths) -> None:
    files = _generated(repo)
    for school in school_icons.ICONS:
        assert files[f"{ASSETS}/textures/gui/sprites/school/{school}.png"] == school_icons.drawn_icon(school)


def test_a_school_icon_must_keep_its_gap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(school_icons.ICONS, "fire", ("bbbbbbbb",) * 8)
    with pytest.raises(ValueError, match="last column and row stay empty"):
        school_icons.drawn_icon("fire")
    monkeypatch.setitem(school_icons.ICONS, "fire", ("bbb",) * 8)
    with pytest.raises(ValueError, match="not 8 rows of 8 pixels"):
        school_icons.drawn_icon("fire")


def test_the_spellbook_is_a_nine_slice_of_its_two_tiles(art_repo: RepoPaths) -> None:
    page = [ICE if (x + y) % 2 else DARK for y in range(64) for x in range(64)]
    cover = [(66, 47, 29, 255)] * 256  # wood 3
    _art(art_repo, "gui/spellbook_page.png", page, width=64)
    _art(art_repo, "gui/spellbook_cover.png", cover)
    files = _generated(art_repo)

    width, height, pixels = decode_rgba(files[f"{ASSETS}/textures/gui/sprites/spellbook/book.png"])
    assert (width, height) == (spellbook.WIDTH, spellbook.HEIGHT) == (88, 84)
    # The page fills the middle slice, pixel for pixel, so the game can repeat it without a seam.
    middle = [
        pixels[(spellbook.EDGE + y) * width + spellbook.SPINE + x] for y in range(64) for x in range(64)
    ]
    assert middle == page
    # The cover runs round it: an outline with cut corners, leather inside it, the spine wider than the edges.
    assert pixels[0] == CLEAR and pixels[width - 1] == CLEAR and pixels[-1] == CLEAR
    assert pixels[width // 2] == spellbook.OUTLINE
    assert pixels[3 * width + width // 2] == cover[0]
    assert pixels[(height // 2) * width + 6] == cover[0]
    assert all(pixel[3] == 255 for pixel in pixels[width : 2 * width - 1][1:])

    scaling = json.loads(files[f"{ASSETS}/textures/gui/sprites/spellbook/book.png.mcmeta"])["gui"]["scaling"]
    assert scaling == {
        "type": "nine_slice",
        "width": 88,
        "height": 84,
        "border": {"left": 14, "top": 10, "right": 10, "bottom": 10},
    }
    # The edges repeat too: the top edge's rows are the same at both ends of the middle slice's width.
    for y in range(spellbook.EDGE):
        row = pixels[y * width + spellbook.SPINE : y * width + spellbook.SPINE + 64]
        assert row[:16] == row[16:32] == row[48:64], (
            f"row {y} of the top edge does not repeat every 16 pixels"
        )


def test_the_spellbook_stands_in_flat_colours_until_its_tiles_exist(repo: RepoPaths) -> None:
    width, height, pixels = decode_rgba(_generated(repo)[f"{ASSETS}/textures/gui/sprites/spellbook/book.png"])
    assert (width, height) == (88, 84)
    assert pixels[(height // 2) * width + width // 2] == spellbook.FLAT_PAGE
    assert pixels[3 * width + width // 2] == spellbook.FLAT_COVER


def test_the_spellbooks_own_colours_are_palette_colours() -> None:
    palette = {color.rgb for color in load_gpl(REPO_ROOT / DEFAULT_PALETTE).colors}
    for name in ("OUTLINE", "COVER_SHADOW", "COVER_LIGHT", "RIB", "PAGES_DARK", "PAGES_MID", "PAGES_LIGHT"):
        assert getattr(spellbook, name)[:3] in palette, name
    assert spellbook.FLAT_PAGE[:3] in palette and spellbook.FLAT_COVER[:3] in palette


def test_the_gallery_marks_the_pick_and_cleans_a_subject_at_its_own_size(tmp_path: Path) -> None:
    palette = load_gpl(REPO_ROOT / DEFAULT_PALETTE)
    (tmp_path / "icon").mkdir()
    (tmp_path / "tile").mkdir()
    (tmp_path / "icon" / "a.png").write_bytes(encode_rgba(16, 16, _icon()))
    (tmp_path / "icon" / "b.png").write_bytes(encode_rgba(16, 16, _icon()))
    (tmp_path / "tile" / "a.png").write_bytes(encode_rgba(64, 64, [ICE] * 4096))
    (tmp_path / gallery.GALLERY_FILE).write_text(
        "subjects:\n  icon: {title: Icon, pick: b}\n  tile: {title: Tile, size: 64, pick: a}\n", "utf-8"
    )
    info, subjects = gallery.collect(tmp_path, palette, 16)

    tile = next(subject for subject in subjects if subject.name == "tile")
    assert (tile.candidates[0].cleaned.width, tile.candidates[0].report.scale) == (64, 1)
    page = gallery.render(info, subjects, palette)
    assert page.count('<span class="in-game">In the game</span>') == 2
    assert page.count('<article class="card picked">') == 2


def test_the_gallery_refuses_a_pick_that_is_no_candidate(tmp_path: Path) -> None:
    (tmp_path / "icon").mkdir()
    (tmp_path / "icon" / "a.png").write_bytes(encode_rgba(16, 16, _icon()))
    (tmp_path / gallery.GALLERY_FILE).write_text("subjects:\n  icon: {title: Icon, pick: z}\n", "utf-8")
    with pytest.raises(gallery.GalleryError, match=r"subjects\.icon\.pick: no candidate 'z'"):
        gallery.collect(tmp_path, load_gpl(REPO_ROOT / DEFAULT_PALETTE), 16)


def test_the_repositorys_picks_have_their_textures() -> None:
    """Each subject of the spell icon batch has a pick, and the texture that pick installed is there at the pick's
    size. The texture's pixels are not compared with the pick cleaned again: the palette is a living file,
    so a new ramp may snap an old pick to other colours, and art that is in the game is not cleaned again for it. That
    the texture is clean is validation's check (``approved.problems``)."""
    batch = REPO_ROOT / "art" / "spell-icons" / "candidates"
    palette = load_gpl(REPO_ROOT / DEFAULT_PALETTE)
    info, _ = gallery.collect(batch, palette, 16)
    targets = {"effect_frozen": "effect/frozen", "rend": "effect/rend"}
    targets |= {"book_page": "gui/spellbook_page", "book_cover": "gui/spellbook_cover"}
    # Bleeding split into Rend and Deep Wounds, which show their spells' icons (RLM-601): its pick is no texture.
    retired = {"effect_bleeding"}
    assert all(subject.pick for subject in info.subjects.values())
    for name, subject in info.subjects.items():
        assert (batch / name / f"{subject.pick}.png").is_file(), name
        if name in retired:
            continue
        target = REPO_ROOT / "art" / "textures" / f"{targets.get(name, f'spell/{name}')}.png"
        width, height, _ = decode_rgba(target.read_bytes())
        assert (width, height) == (subject.size or 16, subject.size or 16), name
