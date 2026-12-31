"""World structures: ``content/structures/<id>.yaml`` (RLM-858; architecture 15.6).

An entry is a place in the world under a name of our own: the structures that are this place today, often another mod's.
The pipeline writes them as the structure tag ``realmforge:<id>``, and everything else names the place by that tag
(``#realmforge:<id>``): a quest's place and structure task, a structure floor of a dimension's rules. When another
structure takes the place over, only this list changes (Matěj, 2026-12-30, RLM-315).
"""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.common import ContentId, LocalizedText, StrictModel, UniqueResourceIds


def world_structure_tag(structure_id: str) -> str:
    """How content names an entry: its structure tag after ``#``, ``#realmforge:<id>``."""
    return f"#{MOD_ID}:{structure_id}"


def is_world_structure(reference: str) -> bool:
    """Whether ``reference``, a structure or a structure tag after ``#``, names an entry by its tag."""
    return reference.startswith(f"#{MOD_ID}:")


class WorldStructureDef(StrictModel):
    """A place in the world with a name of our own, and the structures that are this place today."""

    id: ContentId
    name: LocalizedText = Field(
        description="What a text calls the place, with its article: 'the Catacombs', 'an Ancient City'."
    )
    realm: ContentId = Field(
        description="The realm of content/realms/ the place is in, overworld for the Overworld."
    )
    structures: Annotated[UniqueResourceIds, Field(min_length=1)] = Field(
        description=(
            "The structures (minecraft:worldgen/structure) that are this place today, vanilla's, ours or another "
            "mod's, e.g. minecraft:ancient_city. A structure belongs to one entry at most."
        )
    )
