"""World structures (RLM-858): ``content/structures/<id>.yaml`` -> the structure tag
``data/realmforge/tags/worldgen/structure/<id>.json``, by which everything else names the place (architecture 15.6). The entry itself, its title and group for the Wayfarer's
Compass (RLM-319), is a datapack entry of ``datapack.py``."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from realmforge_tools.content import Content
from realmforge_tools.formats.jsonfmt import dump_json
from realmforge_tools.generate.datapack import data_dir
from realmforge_tools.project import MOD_ID, RepoPaths


def generate(content: Content, paths: RepoPaths) -> dict[Path, bytes]:
    folder = data_dir(paths) / "tags" / "worldgen" / "structure"
    return {
        folder / f"{entry.model.id}.json": dump_json(structure_tag(entry.model.structures))
        for entry in content.structures
    }


def structure_tag(structures: Iterable[str]) -> dict[str, Any]:
    """The structure tag that holds ``structures``, each an id or a tag after ``#``. Another mod's is not required: the
    core mod also runs without the pack, where a required entry that does not exist would drop the whole tag."""
    return {
        "values": [
            structure
            if structure.removeprefix("#").split(":", 1)[0] in ("minecraft", MOD_ID)
            else {"id": structure, "required": False}
            for structure in sorted(structures)
        ]
    }
