"""The room scripts of ``art/rooms/`` and the files they write (RLM-781).

``art/rooms/<dungeon>/<room>.py`` has a function ``build() -> Room``. Building it writes two files beside it: ``<room>.nbt``,
the template, and ``<room>.json``, what the template cannot say: its cameras for the screenshots, where players are
not meant to walk, how many mobs each spawner's first wave brings and, when the room has chance tables of its own, which
of its chests and barrels a run draws from. Both are the script's output and are committed, so
the game and the reviewer read them without Python; ``rf rooms build --check`` (and pytest) holds them to the script.

A room whose script calls ``Room.content`` is in the game: building it also writes ``content/rooms/<dungeon>/<room>.nbt``,
the same bytes, and its sidecar ``<room>.yaml``, and ``rf gen`` ships it as ``realmforge:rooms/<dungeon>/<room>``.

When Matěj changes a room in the game, the file he saved counts from then on: ``rf rooms adopt`` takes it in and marks
the script as retired (``RETIRED = "..."``), and nothing builds over it any more. A room that is in the game then follows
its .nbt, and its sidecar is edited by hand.

What rooms share is a script too (RLM-816): the templates in ``art/rooms/templates/`` and each dungeon's look,
``art/rooms/<dungeon>/_look.py``. A room gets them with ``load``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from types import ModuleType

from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.formats.nbt import Short
from realmforge_tools.id_universe import IdUniverse
from realmforge_tools.project import REPO_ROOT, RepoPaths
from realmforge_tools.rooms.containers import KINDS, Kind, candidates, draw_data
from realmforge_tools.rooms.importer import sidecar_text
from realmforge_tools.rooms.kit.checks import check_built, check_content, check_room
from realmforge_tools.rooms.kit.room import Room
from realmforge_tools.rooms.kit.spawners import spawner_views
from realmforge_tools.rooms.structure import (
    SPAWNER,
    Pos,
    Structure,
    StructureError,
    read_structure,
    write_structure,
)
from realmforge_tools.schema.room import ROOMS_DIR, RoomSource

# Below the repository: the room scripts, one folder a dungeon.
ROOM_SCRIPTS = "art/rooms"
# The folder of the shapes every dungeon shares, whose rooms show their spots (``room.preview``).
TEMPLATES = "templates"
# Folders whose rooms belong to no dungeon and never go into the game.
NOT_IN_THE_GAME = (TEMPLATES, "samples")
# Where /qa room save writes, below a world's folder (qa-mod, RoomCommands).
WORLD_ROOMS = Path("generated") / "realmforge_qa" / "structure" / "room"
# The ticks a spawner waits for its first wave when nothing says otherwise (``Room.spawner``, vanilla's too).
_FIRST_DELAY = Short(20)
_RETIRED = re.compile(r"^RETIRED\s*=", re.MULTILINE)
# The comment in the sidecar of a room in the game: whose it is, the script's or, once that is retired, a person's.
_WRITTEN = "Written by `rf rooms build` from {}: edit the script"
_BY_HAND = "Edited by hand: its script is retired ({})"
_WRITTEN_LINE = re.compile(r"^# Written by `rf rooms build` from (\S+): edit the script$", re.MULTILINE)
_DATA_VERSION_LINE = re.compile(r"^  data_version: \d+$", re.MULTILINE)


class RoomScriptError(ValueError):
    """A room script that cannot be built, or a saved room that cannot be taken in."""


@dataclass(frozen=True)
class BuiltRoom:
    script: Path
    room: Room
    files: dict[Path, bytes]
    problems: list[tuple[str, str]]


def scripts(root: Path) -> list[Path]:
    """Every room script, by path. A file whose name starts with ``_`` is a part that rooms import, no room."""
    return sorted(path for path in (root / ROOM_SCRIPTS).glob("*/*.py") if not path.name.startswith("_"))


def find(root: Path, name: str) -> Path:
    """The script a name or a path on the command line means."""
    path = Path(name)
    if path.suffix == ".py" and path.is_file():
        return path.resolve()
    found = [script for script in scripts(root) if script.stem == path.stem]
    if len(found) != 1:
        known = ", ".join(script.stem for script in scripts(root))
        raise RoomScriptError(
            f"{'no' if not found else 'more than one'} room script {name}; there are: {known}"
        )
    return found[0]


def retired(script: Path) -> bool:
    """Whether the room was changed in the game, so its .nbt counts and the script no longer builds it."""
    return _RETIRED.search(script.read_text(encoding="utf-8")) is not None


@cache
def load(path: str) -> ModuleType:
    """The module ``art/rooms/<path>.py``, for a script that shares code with others: ``load("templates/hall_pillars")``,
    ``load("catacombs/_look").LOOK``. Loaded once."""
    folder = REPO_ROOT / ROOM_SCRIPTS
    file = folder / f"{path}.py"
    if not file.is_file():
        beside = sorted(p.relative_to(folder).with_suffix("").as_posix() for p in file.parent.glob("*.py"))
        raise RoomScriptError(
            f"there is no {ROOM_SCRIPTS}/{path}.py; "
            + (f"beside it are {', '.join(beside)}" if beside else f"{file.parent.name}/ holds no script")
        )
    return _module(file, "realmforge_rooms." + path.replace("/", "."))


def _module(file: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, file)
    if spec is None or spec.loader is None:
        raise RoomScriptError(f"{file}: not a Python file")
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up by name.
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def is_template(script: Path) -> bool:
    return script.parent.name == TEMPLATES


def run(script: Path) -> Room:
    """The room a script builds. Each run loads the script anew, but what it shares with others only once."""
    build = getattr(_module(script, f"realmforge_room_{script.stem}"), "build", None)
    if build is None:
        raise RoomScriptError(f"{script.name}: has no function build()")
    room = build()
    if not isinstance(room, Room):
        raise RoomScriptError(f"{script.name}: build() must return a Room")
    if room.name != script.stem:
        raise RoomScriptError(f"{script.name}: builds a room named {room.name}; name both alike")
    return room


def _repository(script: Path) -> Path | None:
    """The checkout a script lies in, or None for one outside ``art/rooms/<folder>/``."""
    return script.parents[3] if script.parent.parent.as_posix().endswith(f"/{ROOM_SCRIPTS}") else None


def content_file(script: Path) -> Path | None:
    """The sidecar of the room in ``content/rooms/``, whether or not the room is there; its template lies beside it."""
    root = _repository(script)
    if root is None:
        return None
    return RepoPaths(root).content / ROOMS_DIR / script.parent.name / f"{script.stem}.yaml"


def build(script: Path, universe: IdUniverse) -> BuiltRoom:
    """Runs a script and checks its room; writes nothing. A room with problems gets no files in ``content/rooms/``: it
    can be looked at, but not go into the game."""
    room = run(script)
    structure = room.structure()
    template = write_structure(structure)
    files = {script.with_suffix(".nbt"): template, script.with_suffix(".json"): dump_json(_views(room))}
    problems = check_room(room, universe, is_template(script))
    sidecar = content_file(script)
    if room.sidecar is None:
        if sidecar is not None and _written_by(sidecar) is not None:
            problems.append(
                (
                    "content",
                    f"the script no longer calls Room.content: delete {sidecar.name} and its .nbt there",
                )
            )
        return BuiltRoom(script, room, files, problems)
    if sidecar is None or script.parent.name in NOT_IN_THE_GAME:
        problems.append(
            ("content", f"only a dungeon's room goes into the game, none of {script.parent.name}/")
        )
        return BuiltRoom(script, room, files, problems)
    problems += check_content(structure)
    if not problems:
        files[sidecar.with_suffix(".nbt")] = template
        files[sidecar] = _sidecar(room, script, sidecar, structure)
    return BuiltRoom(script, room, files, problems)


def _sidecar(room: Room, script: Path, sidecar: Path, structure: Structure) -> bytes:
    assert room.sidecar is not None and structure.data_version is not None
    source = RoomSource(
        file=f"{script.stem}.nbt", format="nbt", data_version=structure.data_version, ours=True
    )
    model = room.sidecar.model_copy(update={"source": source})
    paths = RepoPaths(script.parents[3])
    return sidecar_text(model, sidecar, paths, _WRITTEN.format(paths.rel(script))).encode("utf-8")


def retired_files(script: Path) -> dict[Path, bytes]:
    """What building a retired room writes: a room that is in the game follows the .nbt that counts, and its sidecar
    stays as it is."""
    sidecar = content_file(script)
    if sidecar is None or not sidecar.is_file():
        return {}
    return {sidecar.with_suffix(".nbt"): script.with_suffix(".nbt").read_bytes()}


def _written_by(sidecar: Path) -> str | None:
    """The script a sidecar says it was written by, or None when there is no such sidecar or a person edits it."""
    written = _WRITTEN_LINE.search(sidecar.read_text(encoding="utf-8")) if sidecar.is_file() else None
    return written[1] if written else None


def orphans(root: Path) -> list[Path]:
    """Sidecars in ``content/rooms/`` written by a script that is gone or has another name now."""
    sidecars = sorted((RepoPaths(root).content / ROOMS_DIR).glob("*/*.yaml"))
    return [
        sidecar
        for sidecar in sidecars
        if (script := _written_by(sidecar)) is not None and not (root / script).is_file()
    ]


def _views(room: Room) -> dict[str, object]:
    """What the screenshot run, ``/qa room show`` and ``check_retired`` read beside the template."""
    views: dict[str, object] = {
        "cameras": [
            {"name": c.name, "eye": list(c.eye), "at": list(c.at), "fov": c.fov} for c in room.cameras
        ]
    }
    if room.cut is not None:
        views["cut"] = room.cut
    if room.unreachable:
        views["out_of_reach"] = [
            {"from": list(part.low), "to": list(part.high), "why": part.why} for part in room.unreachable
        ]
    structure = room.structure()
    waves = spawner_views(structure)
    if waves:
        views["spawners"] = waves
    own = room.sidecar.containers if room.sidecar is not None else None
    if own is not None:
        tables: dict[Kind, dict[int, int]] = {
            kind: table for kind in KINDS if (table := getattr(own, f"{kind}s")) is not None
        }
        views["containers"] = draw_data(candidates(structure), tables)
    return views


def _corner(values: list[int]) -> Pos:
    x, y, z = values
    return x, y, z


def check_retired(script: Path, universe: IdUniverse) -> list[tuple[str, str]]:
    """What the kit's checks say about a room whose .nbt counts instead of its script. Where players are not meant to
    walk comes from its .json, as the script no longer says it."""
    data = script.with_suffix(".json")
    parts = json.loads(data.read_text(encoding="utf-8")).get("out_of_reach", []) if data.is_file() else []
    structure = read_structure(script.with_suffix(".nbt").read_bytes())
    unreachable = [(_corner(p["from"]), _corner(p["to"])) for p in parts]
    problems = check_built(structure, universe, unreachable, is_template(script))
    return problems + check_content(structure) if retired_files(script) else problems


def _kept_views(file: Path, structure: Structure) -> bytes | None:
    """A room's .json with what it says about its spawners and its drawn containers in step with the template that now
    counts, or None when it stays as it is. How many containers a run keeps stays as it was."""
    views = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    now = dict(views)
    now.pop("spawners", None)
    waves = spawner_views(structure)
    if waves:
        now["spawners"] = waves
    drawn = now.pop("containers", None)
    if drawn is not None:
        tables: dict[Kind, dict[int, int]] = {
            kind: dict(enumerate(drawn[f"{kind}s"])) for kind in KINDS if f"{kind}s" in drawn
        }
        now["containers"] = draw_data(candidates(structure), tables)
    return None if now == views else dump_json(now)


def _rewound(structure: Structure, before: Path) -> Structure:
    """A saved room with its spawners as they stand before anybody comes. While Matěj was in the room they ran, and the
    game saves how long each would still have waited; every run would then wait that long for its first wave. A spawner
    gets the delay it had in the room's template so far, a new one the usual."""
    was = {}
    if before.is_file():
        blocks = read_structure(before.read_bytes()).blocks
        was = {
            b.pos: b.nbt["Delay"] for b in blocks if b.state.name == SPAWNER and b.nbt and "Delay" in b.nbt
        }
    return replace(
        structure,
        blocks=tuple(
            replace(b, nbt={**(b.nbt or {}), "Delay": was.get(b.pos, _FIRST_DELAY)})
            if b.state.name == SPAWNER
            else b
            for b in structure.blocks
        ),
    )


def _hand_over(script: Path, structure: Structure) -> None:
    """Brings the room's files in ``content/rooms/``, if it has any, to the template that now counts, and marks the
    sidecar as edited by hand."""
    files = retired_files(script)
    if not files:
        return
    for path, data in files.items():
        path.write_bytes(data)
    sidecar = content_file(script)
    assert sidecar is not None
    text = _WRITTEN_LINE.sub(lambda m: f"# {_BY_HAND.format(m[1])}", sidecar.read_text(encoding="utf-8"))
    text = _DATA_VERSION_LINE.sub(f"  data_version: {structure.data_version}", text)
    sidecar.write_text(text, encoding="utf-8", newline="\n")


def adopt(script: Path, saved: Path, universe: IdUniverse, note: str) -> list[tuple[str, str]]:
    """Takes a room that was changed in the game in place of its script's: writes it normalized as the script's .nbt
    and marks the script as retired. Returns what the kit's checks say about it; the file is taken in anyway, since
    it is Matěj's, and the caller reports them. A template is not taken in: the rooms of every dungeon are built by
    its script, so what he changed there goes into the script."""
    if is_template(script):
        raise RoomScriptError(
            f"{script.stem} is a template, and other rooms are built by its script: put the change into {script.name}"
        )
    try:
        structure = read_structure(saved.read_bytes())
    except StructureError as e:
        raise RoomScriptError(f"{saved}: {e}") from e
    template = script.with_suffix(".nbt")
    structure = _rewound(structure, template)
    # Both are worked out before the first file is written: a room that cannot be read leaves everything as it was.
    data, described = write_structure(structure), script.with_suffix(".json")
    views = _kept_views(described, structure)
    template.write_bytes(data)
    if views is not None:
        described.write_bytes(views)
    if not retired(script):
        text = script.read_text(encoding="utf-8")
        # Before the first definition, so the imports stay on top.
        first = re.search(r"^(?:def|class|@|[A-Z_]+\s*[:=])", text, re.MULTILINE)
        at = first.start() if first else len(text)
        gap = "\n\n" if first and first.group().startswith(("def", "class", "@")) else ""
        line = f"RETIRED = {json.dumps(note, ensure_ascii=False)}\n"
        script.write_text(text[:at] + line + gap + text[at:], encoding="utf-8", newline="\n")
    _hand_over(script, structure)
    return check_retired(script, universe)
