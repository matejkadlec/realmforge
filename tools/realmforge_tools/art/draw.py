"""Drawn pictures (ADR 0081, RLM-701): the scripts in ``art/draw/`` that draw our art with draw-with-python.

A script draws one picture or a family of them. Its function ``draw()`` returns the pictures by their place in
``art/textures/``, ``{"spell/slam": picture}``, each a draw-with-python picture (height x width x 4, ``uint8``).
``uv run rf art draw <script>`` runs it and writes the PNGs, which are committed. ``rf gen`` reads only those, so the
library is a development dependency: neither the build nor the game needs it.

The general drawing tools are the library's. What belongs here is Realmforge's alone: where a picture goes, what it
must be to get into the game (``approved.unfit``), and the project palette's ramps (``ramp``).
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING, Any

from realmforge_tools.art import approved
from realmforge_tools.art.palette import DEFAULT_PALETTE, load_gpl, ramps
from realmforge_tools.art.texture import Image
from realmforge_tools.formats.png import PngError, decode_rgba
from realmforge_tools.project import REPO_ROOT, RepoPaths

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

DRAW_DIR = Path("art") / "draw"


class DrawError(ValueError):
    """A drawing script that cannot be run, or a picture the game cannot take."""


def scripts(paths: RepoPaths) -> dict[str, Path]:
    """The drawing scripts by name, sorted."""
    return {file.stem: file for file in sorted((paths.root / DRAW_DIR).glob("*.py"))}


def find(paths: RepoPaths, name: str) -> Path:
    """The script called ``name``. Raises ``DrawError`` without one."""
    known = scripts(paths)
    if name not in known:
        raise DrawError(f"no script {DRAW_DIR.as_posix()}/{name}.py; there are: {', '.join(known) or 'none'}")
    return known[name]


def ramp(name: str) -> Any:
    """The project palette's ramp ``name``, from dark to light, as draw-with-python takes one: a script's colours come
    from here, so its pictures stay inside the palette. Raises ``DrawError`` for a ramp the palette does not have."""
    import numpy as np

    known = ramps(load_gpl(REPO_ROOT / DEFAULT_PALETTE))
    if name not in known:
        raise DrawError(f"{DEFAULT_PALETTE.as_posix()} has no ramp {name!r}")
    return np.array([color.rgb for color in known[name]], np.uint8)


def run(paths: RepoPaths, script: Path) -> dict[str, Image]:
    """The pictures ``script`` draws, by ``<kind>/<id>``. Writes nothing. Raises ``DrawError`` when the script does not
    keep its contract, or when a picture is not what ``rf validate`` accepts in ``art/textures/``."""
    spec = importlib.util.spec_from_file_location(f"realmforge_draw_{script.stem}", script)
    if spec is None or spec.loader is None:
        raise DrawError(f"{script.name}: not a Python file")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except ModuleNotFoundError as e:
        if e.name != "dwp":
            raise
        raise DrawError("draw-with-python is not installed: run `uv sync` (a development dependency)") from e
    draw = getattr(module, "draw", None)
    if draw is None:
        raise DrawError(f"{script.name}: has no function draw()")
    pictures: Mapping[str, Any] = draw()
    images = {target: _image(script, target, picture) for target, picture in pictures.items()}
    if not images:
        raise DrawError(f"{script.name}: draw() returned no picture")
    colours = {color.rgb for color in approved.palette(paths).colors}
    for target, image in images.items():
        kind, _, art_id = target.partition("/")
        # Whether a block's texture may have holes depends on its kind: validation, which has the content, says so.
        why = approved.unfit(kind, art_id, image, colours, see_through=kind == approved.BLOCK)
        if why is not None:
            raise DrawError(f"{script.name}: {target} {why}")
    return images


def _image(script: Path, target: str, picture: Any) -> Image:
    kind, _, art_id = target.partition("/")
    if kind not in approved.KINDS or not art_id or "/" in art_id:
        raise DrawError(f"{script.name}: {target!r} is not <{'|'.join(approved.KINDS)}>/<id>")
    if kind == approved.GUI and art_id not in approved.GUI_SPRITES:
        raise DrawError(f"{script.name}: {target}: no GUI picture has the id {art_id!r}")
    shape = getattr(picture, "shape", None)
    if shape is None or len(shape) != 3 or shape[2] != 4 or str(picture.dtype) != "uint8":
        raise DrawError(f"{script.name}: {target} is no picture (height x width x 4, uint8)")
    height, width = shape[:2]
    return Image(width, height, tuple((r, g, b, a) for r, g, b, a in picture.reshape(-1, 4).tolist()))


def outdated(paths: RepoPaths, images: Mapping[str, Image]) -> list[str]:
    """The pictures whose file in ``art/textures/`` is missing or shows something else, in the script's order."""
    old: list[str] = []
    for target, image in images.items():
        kind, _, art_id = target.partition("/")
        try:
            current = approved.image(paths, kind, art_id)
        except PngError:
            current = None
        if current != image:
            old.append(target)
    return old


def published(paths: RepoPaths, targets: Iterable[str], ref: str) -> dict[str, Image | None]:
    """The pictures as the git revision ``ref`` has them (``origin/master``: what is in the game today), None for one it
    does not have. Raises ``DrawError`` when git does not know ``ref``."""

    def git(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(["git", "-C", str(paths.root), *args], capture_output=True, check=False)

    if git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode:
        raise DrawError(f"git has no revision {ref!r} to compare with")
    found: dict[str, Image | None] = {}
    for target in targets:
        blob = git("show", f"{ref}:{approved.APPROVED_DIR.as_posix()}/{target}.png")
        if blob.returncode:
            found[target] = None
            continue
        width, height, pixels = decode_rgba(blob.stdout)
        found[target] = Image(width, height, tuple(pixels))
    return found


def write(paths: RepoPaths, images: Mapping[str, Image]) -> list[str]:
    """Write the pictures that differ from their files into ``art/textures/``, and say which those were."""
    changed = outdated(paths, images)
    for target in changed:
        file = approved.approved_dir(paths) / f"{target}.png"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(images[target].png())
    return changed
