from __future__ import annotations

import pickle
import re
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any, TextIO

import pytest

from realmforge_tools import yamlio
from realmforge_tools.project import MOD_ID, REPO_ROOT, RepoPaths
from realmforge_tools.validate import PLAYER_ANIMATIONS_DIR

PLAYER_ANIMATIONS = f"mod/src/main/resources/assets/{MOD_ID}/{PLAYER_ANIMATIONS_DIR}"


@pytest.fixture(scope="session", autouse=True)
def yaml_parsed_once() -> Iterator[None]:
    """Parses each distinct YAML text once per test process (RLM-779). Most tests validate a copy of the whole
    ``content/`` with one file changed, and parsing its hundreds of files took most of such a test. Parsing depends on
    the text alone; every caller gets a copy of its own, and a text that does not parse is never kept."""
    parse = yamlio.load_yaml_text
    parsed: dict[str, bytes] = {}

    def load_yaml_text(source: str | TextIO) -> Any:
        text = source if isinstance(source, str) else source.read()
        if text not in parsed:
            if not isinstance(source, str):
                source.seek(0)
            parsed[text] = pickle.dumps(parse(source))
        return pickle.loads(parsed[text])

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(yamlio, "load_yaml_text", load_yaml_text)
        yield


@pytest.fixture
def repo(tmp_path: Path) -> RepoPaths:
    """A scratch checkout containing a copy of content/ and the vanilla ID universe. It leaves out content/rooms/,
    megabytes of imported templates no test reads, content/room_specs/, whose kept seeds the generator would build
    into rooms, content/dungeons/, whose pools need those rooms, content/set_pieces/, templates too, and
    content/quests/, whose book the quest tests write themselves: a test that needs rooms, room specs, dungeon types,
    set pieces or quests adds its own (the room themes stay). For the same reason no chapter of the copy says
    quests_unfinished. The spell models'
    sources come along (art/models/), which the content's models of cubes are read from, and so do our sound files
    (art/sounds/), which the content's sound events play, and the core mod's player animations, which the Warrior's
    swings name."""
    shutil.copytree(REPO_ROOT / "content", tmp_path / "content", ignore=_rooms_and_dungeons)
    for chapter in (tmp_path / "content/chapters").glob("*.yaml"):
        text = chapter.read_text(encoding="utf-8")
        chapter.write_text(re.sub(r"^quests_unfinished: true\n", "", text, flags=re.M), encoding="utf-8")
    shutil.copytree(REPO_ROOT / "tools/id_universe", tmp_path / "tools/id_universe")
    shutil.copytree(REPO_ROOT / "art/models", tmp_path / "art/models")
    if (REPO_ROOT / "art/sounds").is_dir():
        shutil.copytree(REPO_ROOT / "art/sounds", tmp_path / "art/sounds")
    shutil.copytree(REPO_ROOT / PLAYER_ANIMATIONS, tmp_path / PLAYER_ANIMATIONS)
    return RepoPaths(tmp_path)


def _rooms_and_dungeons(folder: str, names: list[str]) -> set[str]:
    return (
        {"rooms", "room_specs", "dungeons", "set_pieces", "quests"}
        if Path(folder) == REPO_ROOT / "content"
        else set()
    )


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def drop_class_kits(content: Path) -> None:
    """Takes the class kits out of ``content`` (C4, C5): every class's ``specializations`` and every race's
    ``racial_spell``, for a test that deletes the spells they name."""
    for file in (content / "classes").glob("*.yaml"):
        file.write_text(
            re.sub(r"^specializations:\n(?:  .*\n)*", "", file.read_text(encoding="utf-8"), flags=re.M),
            "utf-8",
        )
    for file in (content / "races").glob("*.yaml"):
        file.write_text(
            re.sub(r"^racial_spell: .*\n", "", file.read_text(encoding="utf-8"), flags=re.M), "utf-8"
        )


def drop_unused_mob_art(repo: RepoPaths) -> None:
    """Deletes the own models and textures (art/models/entity/) of the mobs a test took out of ``content/mobs/``."""
    for model in (repo.root / "art/models/entity").glob("*.geo.json"):
        mob = model.name.removesuffix(".geo.json")
        if not (repo.content / "mobs" / f"{mob}.yaml").exists():
            for file in [model, *model.parent.glob(f"{mob}*.png")]:
                file.unlink()


def drop_boss_ranks(repo: RepoPaths) -> None:
    """Deletes the kill XP ranks of our bosses, which name their bodies, for a test that takes the bosses out."""
    for name in ("astone", "illusioner"):
        (repo.content / "kill_xp_multipliers" / f"{name}.yaml").unlink()


def drop_mob_ranks(repo: RepoPaths) -> None:
    """Deletes the kill XP ranks of all our mobs, bosses included, for a test that takes the mobs out."""
    drop_boss_ranks(repo)
    for name in ("hewn_hound", "rubble_slime"):
        (repo.content / "kill_xp_multipliers" / f"{name}.yaml").unlink()


def without_signet_recipe(repo: RepoPaths) -> None:
    """Takes the Signet of the Undervault's own recipe away, its renewable source in our content (RLM-824)."""
    signet = repo.content / "items" / "undervault_signet.yaml"
    text, recipe, _ = signet.read_text(encoding="utf-8").partition("\nrecipe:\n")
    assert recipe
    signet.write_text(text + "\n", encoding="utf-8")
