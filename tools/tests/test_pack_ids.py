"""``rf ids pack`` (RLM-711, ADR 0088): the ids of the pack's other mods, read from their jars, and what content may
name with them."""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

import pytest

from realmforge_tools import download, pack_ids
from realmforge_tools.content import load_content
from realmforge_tools.generate import generate_all
from realmforge_tools.id_universe import IdUniverse, load_pack, pack_snapshot_path
from realmforge_tools.pack_ids import PackJar, mod_snapshot, pack_jar
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import MINECRAFT_VERSION, RepoPaths
from realmforge_tools.validate import load_and_validate
from tests.conftest import write

MODS_TOML = '[[mods]]\nmodId = "delver"\nversion = "1.2.3"\n'
LANG = {
    "item.delver.lamp": "Lamp",
    "block.delver.pack": "Pack",
    "block.delver.pack.tooltip": "Holds things",
    "block.other.crate": "A crate of a mod that is not installed",
    "entity.delver.mole": "Mole",
    "entity.minecraft.villager.delver.miner": "Miner",
    "itemGroup.delver": "Delver",
}
FILES: dict[str, str] = {
    "META-INF/neoforge.mods.toml": MODS_TOML,
    "assets/delver/items/lamp.json": "{}",
    "assets/delver/items/tools/pick.json": "{}",
    "assets/delver/items/pack.json": "{}",
    "assets/other/items/crate.json": "{}",
    "assets/delver/models/item/no_item.json": "{}",
    "assets/delver/lang/en_us.json": json.dumps(LANG),
    "assets/delver/lang/cs_cz.json": '{"block.delver.czech": "x"}',
    "data/delver/worldgen/structure/mine.json": "{}",
    "data/delver_worlds/worldgen/structure/deep/shaft.json": "{}",
    "data/delver/worldgen/structure_set/mines.json": "{}",
    "data/delver/tags/worldgen/structure/mines.json": "{}",
    "data/delver/structure/mine/entrance.nbt": "",
    "data/delver/structure/mine/readme.txt": "",
    "data/delver/advancement/story/dig.json": "{}",
    "data/delver/recipe/lamp.json": "{}",
    "data/delver/loot_table/entities/mole.json": "{}",
    "data/c/tags/entity_type/moles.json": "{}",
    "data/delver/tags/block/soft.json": "{}",
    "data/delver/tags/item/lamps.json": "{}",
    "datapacks/extra/data/delver/advancement/optional.json": "{}",
}


def jar_bytes(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def snapshot_of(tmp_path: Path, files: dict[str, str]) -> dict[str, Any]:
    path = tmp_path / "delver.jar"
    path.write_bytes(jar_bytes(files))
    return mod_snapshot(path, PackJar("pack/mods/delver.pw.toml", "delver.jar", "", "sha1", "abc"))


def modrinth_metafile(repo: RepoPaths, stem: str, jar: bytes) -> None:
    write(
        repo.root / f"pack/mods/{stem}.pw.toml",
        f'filename = "{stem}.jar"\n[download]\nurl = "https://jar.example/{stem}.jar"\n'
        f'hash-format = "sha512"\nhash = "{hashlib.sha512(jar).hexdigest()}"\n',
    )


class Downloads:
    """``urllib.request.urlopen`` for the tests: serves the jars by URL and records every call."""

    def __init__(self, jars: dict[str, bytes]) -> None:
        self.jars = jars
        self.calls: list[tuple[str, float | None]] = []

    def __call__(self, url: str, timeout: float | None = None) -> io.BytesIO:
        self.calls.append((url, timeout))
        return io.BytesIO(self.jars[url])


# What a jar shows


def test_a_snapshot_holds_the_ids_and_tags_the_jar_shows(tmp_path: Path) -> None:
    assert snapshot_of(tmp_path, FILES) == {
        "mod_ids": ["delver"],
        "version": "1.2.3",
        "jar": {"file": "delver.jar", "sha1": "abc"},
        "registries": {
            "minecraft:advancement": ["delver:story/dig"],
            "minecraft:block": ["delver:pack"],
            "minecraft:entity_type": ["delver:mole"],
            "minecraft:item": ["delver:lamp", "delver:pack", "delver:tools/pick"],
            "minecraft:loot_table": ["delver:entities/mole"],
            "minecraft:recipe": ["delver:lamp"],
            "minecraft:structure": ["delver:mine/entrance"],
            "minecraft:worldgen/structure": ["delver:mine", "delver_worlds:deep/shaft"],
        },
        "tags": {
            "minecraft:block": ["delver:soft"],
            "minecraft:entity_type": ["c:moles"],
            "minecraft:worldgen/structure": ["delver:mines"],
        },
    }


def test_the_order_of_the_jar_s_files_changes_nothing(tmp_path: Path) -> None:
    backwards = dict(reversed(FILES.items()))
    assert snapshot_of(tmp_path, FILES) == snapshot_of(tmp_path, backwards)


def test_a_jar_without_assets_has_data_ids_only(tmp_path: Path) -> None:
    files = {name: text for name, text in FILES.items() if not name.startswith("assets/")}
    registries = snapshot_of(tmp_path, files)["registries"]
    assert registries["minecraft:item"] == registries["minecraft:block"] == []
    assert registries["minecraft:worldgen/structure"] == ["delver:mine", "delver_worlds:deep/shaft"]


def test_a_version_the_mod_leaves_to_the_manifest_is_read_there(tmp_path: Path) -> None:
    mods_toml = MODS_TOML.replace("1.2.3", "${file.jarVersion}")
    manifest = "Manifest-Version: 1.0\r\nImplementation-Version: 4.5\r\n .6\r\n\r\nName: x\r\nImplementation-Version: 9\r\n"
    files = {"META-INF/neoforge.mods.toml": mods_toml, "META-INF/MANIFEST.MF": manifest}
    assert snapshot_of(tmp_path, files)["version"] == "4.5.6"
    del files["META-INF/MANIFEST.MF"]
    with pytest.raises(ValueError, match="Implementation-Version"):
        snapshot_of(tmp_path, files)


def test_a_jar_that_is_no_neoforge_mod_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"delver\.jar: no META-INF/neoforge\.mods\.toml"):
        snapshot_of(tmp_path, {"data/delver/advancement/x.json": "{}"})


# Where the jars come from


def test_a_curseforge_mod_comes_through_cursemaven(repo: RepoPaths) -> None:
    write(
        repo.root / "pack/mods/delver.pw.toml",
        'filename = "delver-1.jar"\n[download]\nhash-format = "sha1"\nhash = "abc"\nmode = "metadata:curseforge"\n'
        "[update.curseforge]\nfile-id = 456\nproject-id = 123\n",
    )
    assert pack_jar(repo, "delver") == PackJar(
        "pack/mods/delver.pw.toml",
        "delver-1.jar",
        "https://cursemaven.com/curse/maven/delver-123/456/delver-123-456.jar",
        "sha1",
        "abc",
    )


@pytest.mark.parametrize(
    ("download", "message"),
    [
        ('url = "https://x"\nhash-format = "murmur2"\nhash = "1"', "expected a hash of sha1, sha256, sha512"),
        ('hash-format = "sha1"\nhash = "1"', "neither a download url nor"),
    ],
)
def test_a_metafile_without_a_known_hash_or_source_is_refused(
    repo: RepoPaths, download: str, message: str
) -> None:
    write(repo.root / "pack/mods/delver.pw.toml", f'filename = "d.jar"\n[download]\n{download}\n')
    with pytest.raises(ValueError, match=message):
        pack_jar(repo, "delver")


def test_the_command_writes_the_same_bytes_twice_and_downloads_once(
    repo: RepoPaths, monkeypatch: pytest.MonkeyPatch
) -> None:
    jar = jar_bytes(FILES)
    for stem in ("delver", "a-second-delver"):
        modrinth_metafile(repo, stem, jar)
    downloads = Downloads({f"https://jar.example/{stem}.jar": jar for stem in ("delver", "a-second-delver")})
    monkeypatch.setattr(urllib.request, "urlopen", downloads)
    monkeypatch.setattr(pack_ids, "SNAPSHOT_MODS", ("delver", "a-second-delver"))
    first = pack_ids.extract(repo).read_bytes()
    assert pack_ids.extract(repo).read_bytes() == first
    assert pack_snapshot_path(repo).read_bytes() == first
    snapshot = json.loads(first)
    assert snapshot["minecraft_version"] == MINECRAFT_VERSION
    assert list(snapshot["mods"]) == ["a-second-delver", "delver"]
    # Once each, with a timeout, so a stalled host cannot hold CI's required job (RLM-584).
    assert downloads.calls == [
        ("https://jar.example/a-second-delver.jar", download.TIMEOUT_S),
        ("https://jar.example/delver.jar", download.TIMEOUT_S),
    ]


def test_a_jar_with_another_hash_is_refused_and_a_damaged_cache_is_replaced(
    repo: RepoPaths, monkeypatch: pytest.MonkeyPatch
) -> None:
    jar = jar_bytes(FILES)
    modrinth_metafile(repo, "delver", jar)
    pinned, cache = pack_jar(repo, "delver"), repo.cache / "pack_ids"
    monkeypatch.setattr(urllib.request, "urlopen", Downloads({pinned.url: b"another jar"}))
    with pytest.raises(
        RuntimeError, match=r"delver\.jar: sha512 mismatch against pack/mods/delver\.pw\.toml"
    ):
        pack_ids.fetch(pinned, cache)
    assert not (cache / "delver.jar").exists()
    cache.mkdir(parents=True)
    (cache / "delver.jar").write_bytes(b"half a jar")
    monkeypatch.setattr(urllib.request, "urlopen", Downloads({pinned.url: jar}))
    assert pack_ids.fetch(pinned, cache).read_bytes() == jar


# The committed snapshot


def test_the_committed_snapshot_is_of_the_jars_the_pack_installs() -> None:
    repo = RepoPaths()
    snapshot = json.loads(pack_snapshot_path(repo).read_text(encoding="utf-8"))
    hint = "run `uv run rf ids pack` after changing SNAPSHOT_MODS or updating one of its mods in the pack"
    assert list(snapshot["mods"]) == sorted(pack_ids.SNAPSHOT_MODS), hint
    for stem, mod in snapshot["mods"].items():
        jar = pack_jar(repo, stem)
        assert mod["jar"] == {"file": jar.file, jar.hash_format: jar.hash}, hint
    pack = load_pack(repo)
    for item in ("backpack", "crafting_upgrade"):
        assert pack.contains("minecraft:item", f"sophisticatedbackpacks:{item}")


# What content may name


def quest(reward: str = "minecraft:bread", extra: str = "", task: str = "") -> str:
    return f"""\
id: packed
chapter: chapter_1
realm: overworld
level: 3
title: {{en_us: Packed}}
position: {{x: 0, y: 0}}
completes_chapter: true
{extra}tasks:
  - {task or "{type: checkmark, title: {en_us: Ready}}"}
rewards:
  - type: item
    item: {reward}
"""


def problems_of(repo: RepoPaths, text: str) -> list[str]:
    write(repo.content / "quests/packed.yaml", text)
    try:
        load_and_validate(repo)
    except ValidationFailed as e:
        return [str(problem) for problem in e.problems]
    return []


def use_fixture_snapshot(repo: RepoPaths, tmp_path: Path) -> None:
    """The fixture's mod joins the snapshot's: the content of the copied repo names ids of the pack's mods too."""
    path = pack_snapshot_path(repo)
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    snapshot["mods"]["delver"] = snapshot_of(tmp_path, FILES)
    write(path, json.dumps(snapshot))


def test_a_quest_may_reward_an_item_of_a_snapshot_mod(repo: RepoPaths) -> None:
    assert problems_of(repo, quest("sophisticatedbackpacks:backpack")) == []


def test_an_id_the_snapshot_lacks_is_named_in_the_problem(repo: RepoPaths) -> None:
    (problem,) = problems_of(repo, quest("sophisticatedbackpacks:nope"))
    assert "rewards.0.item" in problem and "sophisticatedbackpacks:nope" in problem


def test_quests_may_name_a_mod_s_structures_entities_and_advancements(
    repo: RepoPaths, tmp_path: Path
) -> None:
    use_fixture_snapshot(repo, tmp_path)
    for name, known, unknown in (
        ("place", "delver_worlds:deep/shaft", "delver:shaft"),
        ("kill", "delver:mole", "delver:lamp"),
        ("advancement", "delver:story/dig", "delver:optional"),
    ):
        for id_, valid in ((known, True), (unknown, False)):
            text = {
                "place": quest(extra=f"place: {{structure: '{id_}', name: {{en_us: the Shaft}}}}\n"),
                "kill": quest(task=f"{{type: kill, entity: '{id_}', count: 1}}"),
                "advancement": quest(task=f"{{type: advancement, advancement: '{id_}'}}"),
            }[name]
            problems = problems_of(repo, text)
            assert (problems == []) if valid else any(id_ in problem for problem in problems), (name, id_)


def test_a_mod_s_blocks_stay_out_of_what_content_may_name(repo: RepoPaths, tmp_path: Path) -> None:
    """Rooms and set pieces hold vanilla's blocks and ours (RLM-863 decides on more), and they check them here."""
    use_fixture_snapshot(repo, tmp_path)
    assert load_pack(repo).contains("minecraft:block", "delver:pack")
    _, universe = load_and_validate(repo)
    assert universe.contains("minecraft:item", "delver:pack")
    assert not universe.contains("minecraft:block", "delver:pack")
    assert universe.contains_tag("minecraft:worldgen/structure", "delver:mines")


def test_the_quest_book_names_a_mod_s_item_by_a_lang_key_it_has(repo: RepoPaths, tmp_path: Path) -> None:
    use_fixture_snapshot(repo, tmp_path)
    gear = "equipment: ['delver:lamp', 'delver:pack', 'minecraft:stone', 'minecraft:stick']\n"
    assert problems_of(repo, quest(extra=gear)) == []
    files = generate_all(load_content(repo), repo)
    book = "\n".join(data.decode("utf-8") for path, data in files.items() if "ftbquests" in path.as_posix())
    for key in ("item.delver.lamp", "block.delver.pack", "block.minecraft.stone", "item.minecraft.stick"):
        assert key in book
    assert "item.delver.pack" not in book


def test_adding_the_pack_keeps_what_the_universe_had() -> None:
    universe = IdUniverse({"minecraft:item": {"minecraft:stick"}}, {"minecraft:block": {"minecraft:logs"}})
    universe.add_pack(IdUniverse({"minecraft:item": {"a:b"}}, {"minecraft:block": {"a:c"}}))
    assert universe.registries["minecraft:item"] == {"minecraft:stick", "a:b"}
    assert universe.tags["minecraft:block"] == {"minecraft:logs", "a:c"}


def test_the_snapshot_is_required(repo: RepoPaths) -> None:
    pack_snapshot_path(repo).unlink()
    with pytest.raises(FileNotFoundError, match="uv run rf ids pack"):
        load_and_validate(repo)
