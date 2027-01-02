"""Approved art (ADR 0007, RLM-642): the cleaned textures in ``art/textures/`` that take a generated placeholder's
place.

The last step of the texture pipeline (``art/README.md``): ``uv run rf art draw <script>`` draws the pictures of a
script in ``art/draw/`` into ``art/textures/<kind>/<id>.png`` (ADR 0081, ``art/draw.py``), and from then on ``rf gen``
writes that texture instead of the placeholder. A subject without a file there keeps its placeholder. Older textures are
candidates of an image generator, cleaned with ``uv run rf art clean <candidate>.png <file>``.

==========  ===================================  =====================================================
Kind        File                                 Becomes
==========  ===================================  =====================================================
``item``    ``art/textures/item/<item>.png``     the item's texture, 16 x 16, a door's or sign's too; an item with a needle has 32,
                                                 ``<item>_00.png`` to ``_31.png`` (RLM-319)
``spell``   ``art/textures/spell/<spell>.png``   the spell's icon, the GUI sprite ``spell/<id>``: 22 x 22, which
                                                 fills its slot, or 16 x 16 on the slot's ground (RLM-701)
``effect``  ``art/textures/effect/<effect>.png`` the status effect's icon: 18 x 18, or 16 x 16 centred on it
``gui``     ``art/textures/gui/<name>.png``      a whole picture of a window, as it is (``GUI_SPRITES``)
==========  ===================================  =====================================================

Two more kinds are the tiles of an armor look's worn textures, which ``generate/worn_armor.py`` composes (RLM-505):
``armor`` (``art/textures/armor/<look>.png``, the look's cloth) and ``armor_trim``
(``art/textures/armor_trim/<look>.png``, its trim, which needs the cloth), both 16 x 16 and tileable.

``block`` (``art/textures/block/<block>.png``, 16 x 16 and tileable, RLM-301) is a block's tile: a simple block's
texture on every side, a log's side (``<block>.png``) and its ends (``<block>_top.png``, RLM-905), a door's halves
(``<block>_top.png``, ``<block>_bottom.png``) and a trapdoor, which may have holes (RLM-906), a shelf on vanilla's layout
of 32 x 32 (RLM-907), the grove's grass block (``<block>_top.png``, ``<block>_side.png``, ``<block>_bottom.png``) and its
plants (``<block>.png``, a tall one ``<block>_top.png`` and ``<block>_bottom.png``), and its trees' leaves and sapling
(``<block>.png``, RLM-909), which may have holes, and for the Gatewright Bricks the tile every look of the realm portal's frame is made from
(``generate/portal_frame.py``). ``BLOCK_TEXTURES`` says which textures a kind takes; blocks of other kinds draw their own or show another block's.

``sign``, ``hanging_sign`` (64 x 32, on the layout of vanilla's sign models) and ``hanging_sign_gui`` (16 x 16, what one
writes on) are the pictures of a wood's signs, ``art/textures/<kind>/<set>.png`` after the ``set`` of its blocks
(``SIGN_PICTURES``, RLM-907). They may have transparent pixels.

``material`` (``art/textures/material/<look>.png``, 16 x 16 and tileable, RLM-440) is a spell look's material: the
one tile every model of the look is drawn with (``generate/spell_visuals.py``, ADR 0073). A look without one keeps
its placeholder, noise in the look's colours.

``cover`` (``art/textures/cover/<look>.png``, 64 x 64 and tileable, RLM-754) is what a status effect's look covers its
holder's body in: Petrified's ``stone``.

``art/textures/variants.yaml`` names the item textures that are scripted from another one instead of having a file
(``art/variants.py``, ADR 0007: an armor tier's icon recoloured from its base's): ``rf gen`` computes them from the
base's file.

Every file must be what both commands write: the kind's size, pixels fully opaque or fully transparent, and only
colours of the project palette. A window's picture (``gui``) keeps the colours Matěj approved it in, whatever the palette
holds (ADR 0084). ``problems`` reports what is not, and a texture that names no content. The game never
reads these files: generators re-encode them (``texture``), so the output is byte-identical on every machine.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from realmforge_tools.art import variants
from realmforge_tools.art.palette import DEFAULT_PALETTE, Palette, PaletteError, Rgb, load_gpl
from realmforge_tools.art.texture import Image
from realmforge_tools.content import Content
from realmforge_tools.formats.png import PngError, Rgba, decode_rgba, encode_rgba
from realmforge_tools.problems import Problem
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.block import FLAT_ITEM_KINDS, BlockDef
from realmforge_tools.schema.item import needle_frames
from realmforge_tools.yamlio import YamlLoadError, load_yaml_text

APPROVED_DIR = Path("art") / "textures"
ITEM, SPELL, EFFECT, GUI = "item", "spell", "effect", "gui"
ARMOR, ARMOR_TRIM = "armor", "armor_trim"
BLOCK = "block"
SIGN, HANGING_SIGN, HANGING_SIGN_GUI = "sign", "hanging_sign", "hanging_sign_gui"
MATERIAL = "material"
COVER = "cover"


@dataclass(frozen=True)
class BlockTexture:
    """A texture a block takes: what its name adds to the block's id, whether it may have transparent pixels, and its
    width and height."""

    suffix: str = ""
    see_through: bool = False
    size: int = 16


# The textures each block kind takes: a full cube with one tile on every side, the realm portal frame's bricks, whose
# looks are made from it, a log's side and ends, a door's halves, a trapdoor, a shelf, a grass block, plants, leaves
# and saplings. The other kinds'
# textures are drawn or composed by their generators, or are another block's (``texture_of``).
BLOCK_TEXTURES: dict[str, tuple[BlockTexture, ...]] = {
    "simple": (BlockTexture(),),
    "gatewright_bricks": (BlockTexture(),),
    "pillar": (BlockTexture(), BlockTexture("_top")),
    "door": (BlockTexture("_top", see_through=True), BlockTexture("_bottom", see_through=True)),
    "trapdoor": (BlockTexture(see_through=True),),
    "shelf": (BlockTexture(size=32),),
    "vaultgrass": (BlockTexture("_top"), BlockTexture("_side"), BlockTexture("_bottom")),
    "plant": (BlockTexture(see_through=True),),
    "double_plant": (BlockTexture("_top", see_through=True), BlockTexture("_bottom", see_through=True)),
    "leaves": (BlockTexture(see_through=True),),
    "sapling": (BlockTexture(see_through=True),),
}


@dataclass(frozen=True)
class SignPicture:
    """A picture of a wood's signs: the kind of block that needs it, its size, and where the game looks for it under
    ``assets/realmforge/textures/`` (``Sheets``, ``HangingSignEditScreen``)."""

    block_kind: str
    width: int
    height: int
    folder: str


SIGN_PICTURES: dict[str, SignPicture] = {
    SIGN: SignPicture("sign", 64, 32, "entity/signs"),
    HANGING_SIGN: SignPicture("hanging_sign", 64, 32, "entity/signs/hanging"),
    HANGING_SIGN_GUI: SignPicture("hanging_sign", 16, 16, "gui/hanging_signs"),
}
ICON_SIZE = 16
# A drawn spell icon fills its 24 x 24 slot inside the frame (RLM-701). One of ICON_SIZE is a sprite on the slot's ground,
# as every spell icon was before; it works until its picture is drawn anew (RLM-702).
SPELL_ICON_SIZE = 22
EFFECT_ICON_SIZE = 18
# A body's skin is laid out on 64 x 64 pixels, so a cover of that size has pixels as large as the body's own.
COVER_SIZE = 64


@dataclass(frozen=True)
class GuiSprite:
    """A window's picture: its size in GUI pixels, and the GUI sprite it becomes, ``realmforge:<sprite>``."""

    width: int
    height: int
    sprite: str


# The pictures of our windows by their file's name: the open book with its ribbon (RLM-700) and the icons on the
# spellbook's tabs (RLM-694), then the character sheet's round "?" button and the same under the mouse (RLM-626).
GUI_SPRITES: dict[str, GuiSprite] = {
    "spellbook_book": GuiSprite(452, 262, "spellbook/book"),
    "tab_spell_tree": GuiSprite(22, 16, "tab/spell_tree"),
    "tab_spell_bar": GuiSprite(22, 16, "tab/spell_bar"),
    "help": GuiSprite(11, 11, "icon/help"),
    "help_hover": GuiSprite(11, 11, "icon/help_hover"),
}
# The sizes a kind's texture may have; a GUI picture's come from GUI_SPRITES.
_SIZES: dict[str, tuple[tuple[int, int], ...]] = {
    ITEM: ((ICON_SIZE, ICON_SIZE),),
    SPELL: ((SPELL_ICON_SIZE, SPELL_ICON_SIZE), (ICON_SIZE, ICON_SIZE)),
    EFFECT: ((EFFECT_ICON_SIZE, EFFECT_ICON_SIZE), (ICON_SIZE, ICON_SIZE)),
    ARMOR: ((ICON_SIZE, ICON_SIZE),),
    ARMOR_TRIM: ((ICON_SIZE, ICON_SIZE),),
    BLOCK: tuple(
        (size, size) for size in sorted({t.size for textures in BLOCK_TEXTURES.values() for t in textures})
    ),
    **{kind: ((picture.width, picture.height),) for kind, picture in SIGN_PICTURES.items()},
    MATERIAL: ((ICON_SIZE, ICON_SIZE),),
    COVER: ((COVER_SIZE, COVER_SIZE),),
}
KINDS = (ITEM, SPELL, EFFECT, GUI, ARMOR, ARMOR_TRIM, BLOCK, *SIGN_PICTURES, MATERIAL, COVER)
# The kinds whose textures are tiles: every pixel opaque.
TILE_KINDS = (ARMOR, ARMOR_TRIM, BLOCK, MATERIAL, COVER)
# The kinds whose textures keep their own colours, outside the project palette (ADR 0084).
OWN_COLOUR_KINDS = (GUI,)
TRANSPARENT: Rgba = (0, 0, 0, 0)


def block_textures(block: BlockDef) -> dict[str, BlockTexture]:
    """The textures ``block`` takes, by name; none for a block that shows another one's."""
    if block.texture_of is not None:
        return {}
    return {f"{block.id}{texture.suffix}": texture for texture in BLOCK_TEXTURES.get(block.kind, ())}


def approved_dir(paths: RepoPaths) -> Path:
    return paths.root / APPROVED_DIR


def ids(paths: RepoPaths, kind: str) -> tuple[str, ...]:
    """The ids that have approved art of ``kind``, sorted: a file, or for an item a variant scripted from one."""
    directory = approved_dir(paths) / kind
    found = {file.stem for file in directory.glob("*.png")} if directory.is_dir() else set()
    if kind == ITEM:
        found |= set(_variants(paths).item)
    return tuple(sorted(found))


def _file_image(paths: RepoPaths, kind: str, art_id: str) -> Image | None:
    file = approved_dir(paths) / kind / f"{art_id}.png"
    if not file.is_file():
        return None
    width, height, pixels = decode_rgba(file.read_bytes())
    return Image(width, height, tuple(pixels))


def image(paths: RepoPaths, kind: str, art_id: str) -> Image | None:
    """The approved texture of ``art_id``, or None without one: its file, or for an item that is a variant
    (``variants.yaml``) its base's file recoloured. Raises ``PngError`` for a file that is no PNG. A variant that
    validation refuses (no base file, a ramp the palette lacks) has no texture."""
    art = _file_image(paths, kind, art_id)
    if art is not None or kind != ITEM:
        return art
    variant = _variants(paths).item.get(art_id)
    if variant is None:
        return None
    base = _file_image(paths, kind, variant.base)
    if base is None:
        return None
    try:
        return variants.recolor(base, variants.groups(variant, palette(paths)))
    except (variants.VariantError, OSError, PaletteError):
        return None


def _variants(paths: RepoPaths) -> variants.VariantsFile:
    """``variants.yaml`` as a model; empty without the file or while it is invalid (``problems`` says why)."""
    try:
        return _read_variants(paths)
    except (YamlLoadError, ValidationError, UnicodeDecodeError):
        return variants.VariantsFile()


def _read_variants(paths: RepoPaths) -> variants.VariantsFile:
    file = approved_dir(paths) / variants.VARIANTS_FILE
    if not file.is_file():
        return variants.VariantsFile()
    return _parse_variants(file.read_text("utf-8"))


@lru_cache(maxsize=8)
def _parse_variants(text: str) -> variants.VariantsFile:
    return variants.VariantsFile.model_validate(load_yaml_text(text) or {})


def palette(paths: RepoPaths) -> Palette:
    """The project palette. Raises ``OSError`` or ``PaletteError`` when it cannot be read."""
    return _parse_palette(paths.root / DEFAULT_PALETTE, (paths.root / DEFAULT_PALETTE).read_bytes())


@lru_cache(maxsize=8)
def _parse_palette(path: Path, _content: bytes) -> Palette:
    return load_gpl(path)


def texture(paths: RepoPaths, kind: str, art_id: str) -> bytes | None:
    """The approved texture of ``art_id`` as the game gets it, or None without one: re-encoded by our own encoder,
    and a 16 x 16 effect icon centred on vanilla's 18 x 18."""
    art = image(paths, kind, art_id)
    if art is None:
        return None
    if kind == EFFECT and (art.width, art.height) == (ICON_SIZE, ICON_SIZE):
        art = _centred(art, EFFECT_ICON_SIZE)
    return art.png()


def _centred(art: Image, size: int) -> Image:
    left, top = (size - art.width) // 2, (size - art.height) // 2
    pixels = [TRANSPARENT] * (size * size)
    for y in range(art.height):
        for x in range(art.width):
            pixels[(top + y) * size + left + x] = art.pixels[y * art.width + x]
    return Image(size, size, tuple(pixels))


def problems(paths: RepoPaths, content: Content) -> list[Problem]:
    """What is wrong in ``art/textures/``: a file that is no texture of a known kind, that names no content, or that
    cannot be in the game (``unfit``)."""
    root = approved_dir(paths)
    if not root.is_dir():
        return []
    looks = {
        entry.model.gear.look
        for entry in content.items
        if entry.model.gear is not None and entry.model.gear.look is not None
    }
    blocks = {
        name: texture for entry in content.blocks for name, texture in block_textures(entry.model).items()
    }
    known: dict[str, set[str]] = {
        ITEM: {
            name
            for entry in content.items
            for name in (needle_frames(entry.model.id) if entry.model.needle else (entry.model.id,))
        }
        | {entry.model.id for entry in content.blocks if entry.model.kind in FLAT_ITEM_KINDS},
        SPELL: {entry.model.id for entry in content.spells},
        EFFECT: {entry.model.id for entry in content.effects},
        GUI: set(GUI_SPRITES),
        ARMOR: looks,
        ARMOR_TRIM: looks,
        BLOCK: set(blocks),
        **{
            kind: {e.model.set for e in content.blocks if e.model.set and e.model.kind == picture.block_kind}
            for kind, picture in SIGN_PICTURES.items()
        },
        MATERIAL: {entry.model.id for entry in content.spell_looks},
        COVER: {entry.model.look for entry in content.effects if entry.model.look == "stone"},
    }
    found: list[Problem] = []
    colours = None
    for file in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = paths.rel(file)
        parts = file.relative_to(root).parts
        if parts == (variants.VARIANTS_FILE,):
            found.extend(_variant_problems(paths, known[ITEM]))
            continue
        if len(parts) != 2 or parts[0] not in KINDS or file.suffix != ".png":
            found.append(
                Problem(rel, "", f"approved art is art/textures/<{'|'.join(KINDS)}>/<id>.png (art/README.md)")
            )
            continue
        kind, art_id = parts[0], file.stem
        if art_id not in known[kind]:
            what = {
                GUI: "GUI picture",
                ARMOR: "armor look",
                ARMOR_TRIM: "armor look",
                MATERIAL: "spell look",
                COVER: "cover look",
                **{picture: "wood (set) with such a sign" for picture in SIGN_PICTURES},
            }.get(kind, kind)
            takes = sorted(
                name for name in blocks if name in (f"{art_id}_top", f"{art_id}_side", f"{art_id}_bottom")
            )
            if kind == BLOCK and takes:
                found.append(
                    Problem(rel, "", f"the block {art_id!r} takes {' and '.join(takes)}, not one tile")
                )
                continue
            if kind == BLOCK and art_id in {entry.model.id for entry in content.blocks}:
                found.append(
                    Problem(
                        rel,
                        "",
                        f"the block {art_id!r} takes no tile: only a block of kind {' or '.join(BLOCK_TEXTURES)} without "
                        "texture_of does, the others' textures are drawn by the pipeline or are another block's",
                    )
                )
                continue
            found.append(Problem(rel, "", f"no {what} has the id {art_id!r}"))
            continue
        if kind == ARMOR_TRIM and not (root / ARMOR / file.name).is_file():
            found.append(Problem(rel, "", f"a look's trim needs its cloth, art/textures/{ARMOR}/{file.name}"))
            continue
        try:
            art = image(paths, kind, art_id)
        except PngError as e:
            found.append(Problem(rel, "", f"not a PNG the pipeline reads: {e}"))
            continue
        assert art is not None
        if colours is None:
            try:
                colours = {color.rgb for color in load_gpl(paths.root / DEFAULT_PALETTE).colors}
            except (OSError, PaletteError) as e:
                return [*found, Problem(paths.rel(paths.root / DEFAULT_PALETTE), "", f"cannot be read: {e}")]
        why = unfit(kind, art_id, art, colours, blocks[art_id] if kind == BLOCK else None)
        if why is not None:
            found.append(Problem(rel, "", why))
    return found


def unfit(
    kind: str, art_id: str, art: Image, colours: set[Rgb], block: BlockTexture | None = None
) -> str | None:
    """Why ``art`` cannot be the texture ``<kind>/<art_id>``, or None when it can: its size, half-transparent pixels,
    colours outside ``colours`` (the project palette's; a window's picture keeps its own), a tile with a transparent
    pixel. What a block's texture may be depends on its ``block`` texture; without one it may be what any of them may."""
    sizes = ((block.size, block.size),) if block is not None else _sizes(kind, art_id)
    see_through = kind == BLOCK and (block is None or block.see_through)
    if (art.width, art.height) not in sizes:
        wanted = " or ".join(f"{width} x {height}" for width, height in sizes)
        return f"is {art.width} x {art.height}; this texture is {wanted}"
    if any(pixel[3] not in (0, 255) for pixel in art.pixels):
        return _unclean("it has half-transparent pixels")
    if kind not in OWN_COLOUR_KINDS and any(
        pixel[3] == 255 and pixel[:3] not in colours for pixel in art.pixels
    ):
        return _unclean("it has colours outside the project palette")
    if kind in TILE_KINDS and not see_through and not art.is_opaque():
        what = {BLOCK: "a block's tile", MATERIAL: "a spell look's material", COVER: "a body's cover"}.get(
            kind, "an armor look's cloth or trim"
        )
        return f"{what} is a tile without transparent pixels"
    return None


def _sizes(kind: str, art_id: str) -> tuple[tuple[int, int], ...]:
    """The sizes the texture of ``art_id`` may have."""
    if kind == GUI:
        return ((GUI_SPRITES[art_id].width, GUI_SPRITES[art_id].height),)
    return _SIZES[kind]


def _variant_problems(paths: RepoPaths, items: set[str]) -> list[Problem]:
    """What is wrong in ``variants.yaml``: the file itself, a variant of no item or of one with its own file, a base
    without a file, a ramp or a colour the palette does not have."""
    file = approved_dir(paths) / variants.VARIANTS_FILE
    rel = paths.rel(file)
    try:
        model = _read_variants(paths)
    except UnicodeDecodeError:
        return [Problem(rel, "", "not UTF-8 text")]
    except YamlLoadError as e:
        return [Problem(rel, "", str(e))]
    except ValidationError as e:
        return [
            Problem(rel, ".".join(str(part) for part in error["loc"]), error["msg"]) for error in e.errors()
        ]
    try:
        colours = palette(paths)
    except (OSError, PaletteError) as e:
        return [Problem(paths.rel(paths.root / DEFAULT_PALETTE), "", f"cannot be read: {e}")]
    found: list[Problem] = []
    for art_id, variant in sorted(model.item.items()):
        where = f"{ITEM}.{art_id}"
        directory = approved_dir(paths) / ITEM
        if art_id not in items:
            found.append(Problem(rel, where, f"no item has the id {art_id!r}"))
        elif (directory / f"{art_id}.png").is_file():
            found.append(
                Problem(
                    rel, where, f"{art_id} has its own texture, art/textures/{ITEM}/{art_id}.png: remove one"
                )
            )
        elif not (directory / f"{variant.base}.png").is_file():
            found.append(
                Problem(rel, f"{where}.base", f"no approved texture art/textures/{ITEM}/{variant.base}.png")
            )
        else:
            try:
                variants.groups(variant, colours)
            except variants.VariantError as e:
                found.append(Problem(rel, where, str(e)))
    return found


def _unclean(what: str) -> str:
    return f"{what}: draw it in the palette's ramps (art/draw/), or snap it with `uv run rf art clean`"


def placeholder_or_approved(paths: RepoPaths, kind: str, art_id: str, placeholder: bytes) -> bytes:
    """The texture ``rf gen`` writes for ``art_id``: its approved art, or ``placeholder`` until it has one."""
    approved = texture(paths, kind, art_id)
    return approved if approved is not None else placeholder


def solid(width: int, height: int, color: Rgba) -> bytes:
    """A flat picture, for a generator's stand-in where a GUI picture has no art yet."""
    return encode_rgba(width, height, [color] * (width * height))
