"""Quest pages: ``content/quest_pages/<id>.yaml``, pages of the quest book beside the story chapters' (architecture 16,
RLM-712).

FTB Quests calls every page of its book a chapter. A story chapter (``content/chapters/``) sets level caps, has an
advancement and exactly one quest that completes it; a quest page has none of that: it only gives quests another place
to stand, such as a tab of the quest shop, the basics, or the dungeons outside the main storyline. A quest names its
page (``page``) and still belongs to a story chapter (``chapter``), which decides everything but where the quest stands.

Pages may form a group, which the book shows as a heading its pages fold under. FTB Quests lists the pages without a
group first, whatever their order: the story chapters, then the pages without a group, then each group with its pages.

A page with ``before_chapter`` is a guide (RLM-768): it stands right before that chapter's page, and the chapter's first
quests wait for every quest on it (``schema/quest.with_guides``).
"""

from __future__ import annotations

from pydantic import Field, model_validator

from realmforge_tools.schema.common import ContentId, LocalizedText, ResourceId, StrictModel

MAX_ORDER = 1000


class QuestPageGroupDef(StrictModel):
    """The heading a page folds under. Pages with one group id share the group and write the same title."""

    id: ContentId
    title: LocalizedText = Field(description="The heading's text, the same on every page of the group.")


class QuestPageDef(StrictModel):
    """A page of the quest book that is no story chapter: its title, icon and place in the list."""

    id: ContentId
    title: LocalizedText
    subtitle: LocalizedText | None = Field(
        default=None, description="A line shown with the title when the player points at the page."
    )
    icon: ResourceId = Field(description="An item shown as the page's icon, e.g. minecraft:emerald.")
    order: int = Field(
        ge=1,
        le=MAX_ORDER,
        description=(
            "The page's place among the quest pages, lowest first, after every story chapter; gaps are fine. Pages "
            "without a group come before every group, and a group stands where its first page does. Guides of one "
            "chapter (before_chapter) follow it among themselves."
        ),
    )
    group: QuestPageGroupDef | None = Field(
        default=None, description="The heading it folds under; without one it stands with the story chapters."
    )
    before_chapter: ContentId | None = Field(
        default=None,
        description=(
            "Makes the page a guide to this chapter of content/chapters/: it stands right before the chapter's page, "
            "and the chapter stays locked until every quest on the guide is completed, one added later included."
        ),
    )

    @model_validator(mode="after")
    def _a_guide_has_no_group(self) -> QuestPageDef:
        if self.before_chapter is not None and self.group is not None:
            raise ValueError(
                "a page before a chapter stands in no group: FTB Quests lists every group after the story chapters"
            )
        return self
