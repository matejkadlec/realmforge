"""Snapshot the ids of the pack's other mods from their jars (``rf ids pack``, ADR 0088).

For every mod of ``SNAPSHOT_MODS`` it downloads the jar that ``pack/mods/<stem>.pw.toml`` pins (hash-verified, cached
in ``.cache/pack_ids/``) and writes ``tools/id_universe/pack.json`` (committed; ``id_universe.load_pack`` reads only
this file). The snapshot holds ids and tag names, never a file's content, so nothing of a mod is copied (AGENTS.md,
rule 8).

Two kinds of ids, by what the jar can show without starting the game:

- **Data** (structures, structure templates, advancements, tags): one file is one id, in any namespace, because the
  game loads every namespace of a mod's data (a structure mod often uses another one than its mod id).
- **Registered by code** (items, entity types, blocks): read from the mod's assets, only in the jar's own mod ids. An
  item is an item model definition (``assets/<mod id>/items/<path>.json``); entity types and blocks come from the names
  in ``assets/<mod id>/lang/en_us.json``. Assets of another namespace prove nothing: Collective names blocks of mods
  that are not installed, and a resource pack may define item models that belong to no item.

What a mod registers only next to another mod, and data behind a ``neoforge:conditions`` block, counts as there: the
jar does not say which conditions hold in our pack.
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.id_universe import pack_snapshot_path
from realmforge_tools.project import MINECRAFT_VERSION, RepoPaths

# The mods whose ids content may name: file stems of pack/mods/*.pw.toml. Add a mod when content first names one of its
# ids, then run `uv run rf ids pack`.
SNAPSHOT_MODS: tuple[str, ...] = ("illager-invasion", "illager-warship", "sophisticated-backpacks")

# Seconds a download may stall before `rf ids pack` fails, as in apotheosis.py: the required CI job "Vanilla ID universe
# is reproducible" runs it on every pull request.
DOWNLOAD_TIMEOUT_S = 120
# The hashes packwiz writes that hashlib knows (CurseForge's metafiles have sha1, Modrinth's sha512).
HASH_FORMATS = ("sha1", "sha256", "sha512")
# CurseMaven serves a CurseForge file by project and file id, as the Gradle builds fetch it (mod/build.gradle): a
# packwiz metafile in `metadata:curseforge` mode has no download URL.
CURSEMAVEN = "https://cursemaven.com/curse/maven"

ITEM_REGISTRY = "minecraft:item"
# Data folders by registry, below data/<namespace>/, with the file ending of an entry.
DATA_FOLDERS: dict[str, tuple[str, str]] = {
    "minecraft:advancement": ("advancement", "json"),
    "minecraft:structure": ("structure", "nbt"),
    "minecraft:worldgen/structure": ("worldgen/structure", "json"),
}
# Registries whose tags the snapshot holds: data/<namespace>/tags/<registry path>/<tag>.json.
TAG_REGISTRIES = ("minecraft:block", "minecraft:entity_type", "minecraft:worldgen/structure")
# Registries read from the lang file: `<prefix>.<mod id>.<path>`. A longer key (`block.x.chest.tooltip`) is no name.
LANG_REGISTRIES = {"block": "minecraft:block", "entity": "minecraft:entity_type"}

_NAMESPACE = r"(?P<ns>[a-z0-9_.-]+)"
_PATH = r"(?P<path>[a-z0-9_./-]+)"
_DATA_FILES = {
    registry: re.compile(rf"^data/{_NAMESPACE}/{folder}/{_PATH}\.{ending}$")
    for registry, (folder, ending) in DATA_FOLDERS.items()
}
_TAG_FILES = {
    registry: re.compile(rf"^data/{_NAMESPACE}/tags/{registry.split(':', 1)[1]}/{_PATH}\.json$")
    for registry in TAG_REGISTRIES
}
_ITEM_FILE = re.compile(rf"^assets/{_NAMESPACE}/items/{_PATH}\.json$")
_LANG_KEY = re.compile(r"^(?P<prefix>[a-z]+)\.(?P<ns>[a-z0-9_-]+)\.(?P<path>[a-z0-9_/-]+)$")
_JAR_VERSION = "${file.jarVersion}"


@dataclass(frozen=True)
class PackJar:
    """A mod's jar as its packwiz metafile pins it."""

    metafile: str
    file: str
    url: str
    hash_format: str
    hash: str

    def matches(self, data: bytes) -> bool:
        return hashlib.new(self.hash_format, data).hexdigest() == self.hash


def pack_jar(paths: RepoPaths, stem: str) -> PackJar:
    """The jar ``pack/mods/<stem>.pw.toml`` names: from its download URL (Modrinth) or through CurseMaven."""
    metafile = f"pack/mods/{stem}.pw.toml"
    meta = tomllib.loads((paths.root / metafile).read_text(encoding="utf-8"))
    download = meta["download"]
    if download["hash-format"] not in HASH_FORMATS:
        raise ValueError(
            f"{metafile}: expected a hash of {', '.join(HASH_FORMATS)}, not {download['hash-format']}"
        )
    url = download.get("url")
    if url is None:
        curseforge = meta.get("update", {}).get("curseforge")
        if curseforge is None:
            raise ValueError(f"{metafile}: neither a download url nor [update.curseforge]")
        artifact, version = f"{stem}-{curseforge['project-id']}", curseforge["file-id"]
        url = f"{CURSEMAVEN}/{artifact}/{version}/{artifact}-{version}.jar"
    return PackJar(metafile, meta["filename"], url, download["hash-format"], download["hash"])


def fetch(jar: PackJar, cache: Path) -> Path:
    """The jar in ``cache``, downloaded when it is missing or is not the pinned one."""
    cached = cache / jar.file
    if cached.exists() and jar.matches(cached.read_bytes()):
        return cached
    with urllib.request.urlopen(jar.url, timeout=DOWNLOAD_TIMEOUT_S) as response:
        data = response.read()
    if not jar.matches(data):
        raise RuntimeError(f"{jar.file}: {jar.hash_format} mismatch against {jar.metafile}")
    cache.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    return cached


def extract(paths: RepoPaths) -> Path:
    """``rf ids pack``: write the snapshot of every mod of ``SNAPSHOT_MODS``."""
    mods = {}
    for stem in sorted(SNAPSHOT_MODS):
        jar = pack_jar(paths, stem)
        mods[stem] = mod_snapshot(fetch(jar, paths.cache / "pack_ids"), jar)
    target = pack_snapshot_path(paths)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(
        dump_json(
            {"minecraft_version": MINECRAFT_VERSION, "generated_by": "uv run rf ids pack", "mods": mods}
        )
    )
    return target


def mod_snapshot(jar_path: Path, jar: PackJar) -> dict[str, Any]:
    """One mod's entry: its mod ids, version and jar, and the ids and tags the jar shows, sorted."""
    registries: dict[str, set[str]] = {
        registry: set() for registry in (ITEM_REGISTRY, *LANG_REGISTRIES.values(), *DATA_FOLDERS)
    }
    tags: dict[str, set[str]] = {registry: set() for registry in TAG_REGISTRIES}
    with zipfile.ZipFile(jar_path) as archive:
        mod_ids, version = _identity(archive, jar)
        for name in archive.namelist():
            for known, patterns in ((registries, _DATA_FILES), (tags, _TAG_FILES)):
                for registry, pattern in patterns.items():
                    if match := pattern.match(name):
                        known[registry].add(f"{match['ns']}:{match['path']}")
            if (match := _ITEM_FILE.match(name)) and match["ns"] in mod_ids:
                registries[ITEM_REGISTRY].add(f"{match['ns']}:{match['path']}")
        for mod_id in mod_ids:
            for key in _lang_keys(archive, mod_id):
                match = _LANG_KEY.match(key)
                if match and match["ns"] == mod_id and match["prefix"] in LANG_REGISTRIES:
                    registries[LANG_REGISTRIES[match["prefix"]]].add(f"{mod_id}:{match['path']}")
    return {
        "mod_ids": mod_ids,
        "version": version,
        "jar": {"file": jar.file, jar.hash_format: jar.hash},
        "registries": {registry: sorted(registries[registry]) for registry in sorted(registries)},
        "tags": {registry: sorted(tags[registry]) for registry in sorted(tags)},
    }


def _identity(archive: zipfile.ZipFile, jar: PackJar) -> tuple[list[str], str]:
    """The jar's mod ids, sorted, and its version: the first mod's, or the manifest's where that one points there."""
    try:
        mods = tomllib.loads(archive.read("META-INF/neoforge.mods.toml").decode("utf-8"))["mods"]
    except KeyError as e:
        raise ValueError(f"{jar.file}: no META-INF/neoforge.mods.toml that names a mod") from e
    version = str(mods[0].get("version", _JAR_VERSION))
    if version == _JAR_VERSION:
        version = _manifest(archive).get("Implementation-Version", "")
        if not version:
            raise ValueError(
                f"{jar.file}: its version is the manifest's Implementation-Version, which it lacks"
            )
    return sorted(mod["modId"] for mod in mods), version


def _manifest(archive: zipfile.ZipFile) -> dict[str, str]:
    """The manifest's main attributes; a line that starts with a space continues the one before it."""
    try:
        text = archive.read("META-INF/MANIFEST.MF").decode("utf-8")
    except KeyError:
        return {}
    main = re.split(r"\r?\n\r?\n", text, maxsplit=1)[0]
    lines = re.sub(r"\r?\n ", "", main).splitlines()
    return dict(line.split(": ", 1) for line in lines if ": " in line)


def _lang_keys(archive: zipfile.ZipFile, mod_id: str) -> list[str]:
    try:
        text = archive.read(f"assets/{mod_id}/lang/en_us.json").decode("utf-8-sig")
    except KeyError:
        return []
    return list(json.loads(text, strict=False))
