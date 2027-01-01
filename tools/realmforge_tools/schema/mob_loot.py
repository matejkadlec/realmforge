"""Loot of mobs that are not ours: ``content/mob_loot/<id>.yaml`` replaces the whole loot table of a mob of vanilla's or
of another mod of the pack (RLM-985: Illager Invasion's Invoker). To only add an item of ours to such a mob, use the
item's ``dropped_by``; our own mobs have their ``loot`` (``content/mobs/``)."""

from __future__ import annotations

from pydantic import Field, model_validator

from realmforge_tools.schema.common import ContentId, ResourceId, StrictModel
from realmforge_tools.schema.container_loot import MAX_GEM_ROLLS
from realmforge_tools.schema.mob import MobDropDef


class GemDropDef(StrictModel):
    """One Apotheosis gem of the killer's world tier on every kill, as container loot gives them."""

    rolls: int = Field(
        default=1,
        ge=1,
        le=MAX_GEM_ROLLS,
        description="The gem is the purest of this many rolls: 3 in our treasure chests.",
    )


class MobLootDef(StrictModel):
    """What a mob that is not ours drops, in place of its own loot, and only when a player killed it."""

    id: ContentId
    entity: ResourceId = Field(description="The mob, e.g. illagerinvasion:invoker.")
    loot: list[MobDropDef] = Field(default_factory=list, description="Its item drops; each rolls on its own.")
    gem: GemDropDef | None = Field(default=None, description="An Apotheosis gem on every kill.")

    @model_validator(mode="after")
    def _drops_something(self) -> MobLootDef:
        if not self.loot and self.gem is None:
            raise ValueError("loot or gem is required: the mob would drop nothing")
        return self
