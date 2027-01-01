"""World structures: ``content/structures/<id>.yaml`` (RLM-858; architecture 15.6), and the groups the Wayfarer's
Compass sorts them into, ``content/structure_groups/<id>.yaml`` (RLM-319; architecture 15.7).

An entry is a place in the world under a name of our own: the structures that are this place today, often another mod's.
The pipeline writes them as the structure tag ``realmforge:<id>``, and everything else names the place by that tag
(``#realmforge:<id>``): a quest's place and structure task, a structure floor of a dimension's rules. When another
structure takes the place over, only this list changes (Matěj, 2026-12-30, RLM-315).

Entries and groups are datapack registries too (``realmforge:world_structure``, ``realmforge:structure_group``), from
which the Wayfarer's Compass takes the places it can find, their titles and their groups.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, model_validator

from realmforge_tools.project import MOD_ID
from realmforge_tools.schema.common import (
    ContentId,
    LocalizedText,
    ResourceId,
    StrictModel,
    UniqueResourceIds,
)


def world_structure_tag(structure_id: str) -> str:
    """How content names an entry: its structure tag after ``#``, ``#realmforge:<id>``."""
    return f"#{MOD_ID}:{structure_id}"


def is_world_structure(reference: str) -> bool:
    """Whether ``reference``, a structure or a structure tag after ``#``, names an entry by its tag."""
    return reference.startswith(f"#{MOD_ID}:")


def title_of(name: str) -> str:
    """A place's name as a title, without its article: 'the Catacombs' -> 'Catacombs'."""
    first, _, rest = name.partition(" ")
    title = rest if rest and first.lower() in ("a", "an", "the") else name
    return title[:1].upper() + title[1:]


class StructureGroupDef(StrictModel):
    """A group of places in the Wayfarer's Compass's window, a filter the player picks: Dungeons, Villages, Ruins."""

    id: ContentId
    name: LocalizedText = Field(description="The group's name in the window, a plural: Dungeons.")
    order: int = Field(ge=1, le=100, description="Its place in the list of groups; no two share one.")
    icon: ResourceId = Field(description="The item shown beside the name, e.g. minecraft:bell.")


class WorldStructureDef(StrictModel):
    """A place in the world with a name of our own, and the structures that are this place today."""

    id: ContentId
    name: LocalizedText = Field(
        description="What a text calls the place, with its article: 'the Catacombs', 'an Ancient City'."
    )
    realm: ContentId = Field(
        description="The realm of content/realms/ the place is in, overworld for the Overworld."
    )
    group: ContentId = Field(
        description="The group of content/structure_groups/ the Wayfarer's Compass lists the place in, e.g. dungeons."
    )
    title: LocalizedText = Field(
        description=(
            "The place's name on its own, as the Wayfarer's Compass lists it. Left out, it is the name without its "
            "article: 'Catacombs'."
        ),
    )
    # Only the pipeline reads them: the game finds them in the entry's structure tag (generate/world_structures.py).
    structures: Annotated[UniqueResourceIds, Field(min_length=1)] = Field(
        exclude=True,
        description=(
            "The structures (minecraft:worldgen/structure) that are this place today, vanilla's, ours or another "
            "mod's, e.g. minecraft:ancient_city. A structure belongs to one entry at most."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _title(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("title") is None:
            name = data.get("name")
            text = name.get("en_us") if isinstance(name, dict) else None
            if isinstance(text, str) and text:
                return {**data, "title": {"en_us": title_of(text)}}
        return data
