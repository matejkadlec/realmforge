"""The room scripts of ``art/rooms/`` and the files they write (RLM-781).

``art/rooms/<dungeon>/<room>.py`` has a function ``build() -> Room``. Building it writes two files beside it: ``<room>.nbt``,
the template, and ``<room>.json``, what the template cannot say: its cameras for the screenshots, where players are
not meant to walk and how many mobs each spawner's first wave brings. Both are the script's output and are committed, so
the game and the reviewer read them without Python; ``rf rooms build --check`` (and pytest) holds them to the script.

When Matěj changes a room in the game, the file he saved counts from then on: ``rf rooms adopt`` takes it in and marks
the script as retired (``RETIRED = "..."``), and nothing builds over it any more.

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
from realmforge_tools.project import REPO_ROOT
from realmforge_tools.rooms.kit.checks import check_built, check_room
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

# Below the repository: the room scripts, one folder a dungeon.
ROOM_SCRIPTS = "art/rooms"
# The folder of the shapes every dungeon shares, whose rooms show their spots (``room.preview``).
TEMPLATES = "templates"
# Where /qa room save writes, below a world's folder (qa-mod, RoomCommands).
WORLD_ROOMS = Path("generated") / "realmforge_qa" / "structure" / "room"
# The ticks a spawner waits for its first wave when nothing says otherwise (``Room.spawner``, vanilla's too).
_FIRST_DELAY = Short(20)
_RETIRED = re.compile(r"^RETIRED\s*=", re.MULTILINE)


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


def build(script: Path, universe: IdUniverse) -> BuiltRoom:
    """Runs a script and checks its room; writes nothing."""
    room = run(script)
    files = {
        script.with_suffix(".nbt"): write_structure(room.structure()),
        script.with_suffix(".json"): dump_json(_views(room)),
    }
    return BuiltRoom(script, room, files, check_room(room, universe, is_template(script)))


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
    waves = spawner_views(room.structure())
    if waves:
        views["spawners"] = waves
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
    return check_built(structure, universe, unreachable, is_template(script))


def _keep_views(file: Path, structure: Structure) -> None:
    """Brings what a room's .json says about its spawners in step with the template that now counts."""
    views = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    waves = spawner_views(structure)
    if waves != views.pop("spawners", []):
        file.write_bytes(dump_json({**views, "spawners": waves} if waves else views))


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
    template.write_bytes(write_structure(structure))
    _keep_views(script.with_suffix(".json"), structure)
    if not retired(script):
        text = script.read_text(encoding="utf-8")
        # Before the first definition, so the imports stay on top.
        first = re.search(r"^(?:def|class|@|[A-Z_]+\s*[:=])", text, re.MULTILINE)
        at = first.start() if first else len(text)
        gap = "\n\n" if first and first.group().startswith(("def", "class", "@")) else ""
        line = f"RETIRED = {json.dumps(note, ensure_ascii=False)}\n"
        script.write_text(text[:at] + line + gap + text[at:], encoding="utf-8", newline="\n")
    return check_retired(script, universe)
