"""Loading ``content/`` into validated models (step 1 of validation: schema)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from operator import attrgetter
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from realmforge_tools.problems import Problem, ValidationFailed
from realmforge_tools.project import MOD_ID, RepoPaths
from realmforge_tools.rooms.cache import RoomCache, template_key
from realmforge_tools.rooms.generator import (
    GENERATED_DIR,
    RoomGeneratorError,
    generate_room,
    room_id,
    spec_containers,
    spec_tags,
)
from realmforge_tools.rooms.structure import Pos, Structure, StructureError, read_structure
from realmforge_tools.schema import (
    CONTENT_TYPES,
    WORLDGEN_DIR,
    ApotheosisAffixDef,
    ApotheosisGemBonusesDef,
    ApotheosisGemDef,
    ApotheosisNewAffixDef,
    ApotheosisRarityDef,
    ApotheosisRarityOverrideDef,
    ApotheosisStatRemapDef,
    ApotheosisTierAugmentDef,
    BlockDef,
    BossDef,
    ChapterDef,
    ClassDef,
    ContainerLootDef,
    ContainerLootFileDef,
    CurveDef,
    DimensionRulesDef,
    DungeonTypeDef,
    EffectDef,
    EnchantmentDef,
    ItemDef,
    KillXpMultiplierDef,
    MerchantDef,
    MobDef,
    MobLootDef,
    NetheriteUpgradeDef,
    ParticleDef,
    QuestDef,
    QuestPageDef,
    QuestWordsDef,
    RaceDef,
    RealmDef,
    RecipeOverrideDef,
    RecipeRemovalDef,
    RoomSpecDef,
    RoomThemeDef,
    SoundGroupDef,
    SpellDef,
    SpellLookDef,
    SpellModelDef,
    SpellSchoolDef,
    SpellTrajectoryDef,
    StatDef,
    StatRuleDef,
    StructureGroupDef,
    TextGroupDef,
    WorldStructureDef,
)
from realmforge_tools.schema.brick_family import members
from realmforge_tools.schema.coin import coin_chain
from realmforge_tools.schema.container_loot import LikeError, resolve
from realmforge_tools.schema.leveling import KILL_XP
from realmforge_tools.schema.quest import book_quests, with_guides
from realmforge_tools.schema.room import (
    GPL_FILE,
    GPL_TITLE,
    LGPL_TITLE,
    LICENSE_FILES,
    REVIEW_FILE,
    ROOM_SEGMENT,
    ROOMS_DIR,
    SOURCES_WITHOUT_LICENSE_FILES,
    ReviewFile,
    RoomDef,
)
from realmforge_tools.schema.set_piece import SET_PIECES_DIR, SetPieceDef
from realmforge_tools.schema.worldgen import WORLDGEN_REGISTRIES
from realmforge_tools.yamlio import YamlLoadError, load_yaml

# Files allowed in content/ besides YAML entries.
_ALLOWED_OTHER_FILES = {"README.md"}
_WORLDGEN_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_ROOM_PATH = re.compile(rf"^{ROOM_SEGMENT}(/{ROOM_SEGMENT})*$")


@dataclass(frozen=True)
class Entry[M: BaseModel]:
    """A content entry and the repository-relative file it came from."""

    source: str
    model: M


@dataclass(frozen=True)
class WorldgenFile:
    """A worldgen JSON file from ``content/worldgen/<directory>/<id>.json``, copied byte for byte."""

    source: str
    directory: str
    id: str
    data: dict[str, Any]
    raw: bytes


@dataclass(frozen=True)
class RoomEntry:
    """A room in ``content/rooms/``: its template and its sidecar. The id is the path below ``content/rooms/``
    without the suffix."""

    id: str
    source: str
    """The sidecar, repository-relative."""
    template: str
    """The template, repository-relative."""
    model: RoomDef
    key: str
    """The template's cache key (``rooms/cache.py``); empty when the template was not read."""
    load: Callable[[], Structure] = field(repr=False, compare=False)
    cache: RoomCache = field(repr=False, compare=False)

    @property
    def size(self) -> Pos:
        """The template's size, without decoding it when the cache knows it."""
        return self.derived("size", attrgetter("size"))

    @cached_property
    def structure(self) -> Structure:
        """The template's blocks and entities, decoded (or rebuilt from the cache) on first use."""
        return self.load()

    def derived[T](self, kind: str, compute: Callable[[Structure], T]) -> T:
        """``compute(self.structure)``, cached under ``kind`` for this template: a warm cache answers without the
        blocks. ``kind`` must name everything besides the structure that the value depends on."""
        if not self.key:
            return compute(self.structure)
        return self.cache.derived(kind, self.key, lambda: compute(self.structure))


@dataclass(frozen=True)
class SetPieceEntry:
    """A set piece in ``content/set_pieces/``: its template and its fit rule (ADR 0050)."""

    source: str
    """The fit rule, repository-relative."""
    template: str
    """The template, repository-relative."""
    model: SetPieceDef
    key: str
    """The template's cache key (``rooms/cache.py``); empty when the template was not read."""
    load: Callable[[], Structure] = field(repr=False, compare=False)
    cache: RoomCache = field(repr=False, compare=False)

    @property
    def id(self) -> str:
        return self.model.id

    @cached_property
    def structure(self) -> Structure:
        return self.load()

    def derived[T](self, kind: str, compute: Callable[[Structure], T]) -> T:
        """``compute(self.structure)``, cached under ``kind`` for this template (``RoomEntry.derived``)."""
        if not self.key:
            return compute(self.structure)
        return self.cache.derived(kind, self.key, lambda: compute(self.structure))


@dataclass(frozen=True)
class RoomReview:
    """A ``review.yaml`` in a folder of ``content/rooms/``: decisions keyed by room path below that folder."""

    source: str
    folder: str
    """The folder's path below ``content/rooms/`` ("" for the folder itself)."""
    decisions: dict[str, str]


@dataclass(frozen=True)
class RoomNotice:
    """A third-party source's ``LICENSE``, ``NOTICE`` or (LGPL-3.0) ``COPYING`` in
    ``content/rooms/third_party/<source>/``, which the jar carries under ``META-INF/third_party/<source>/``
    (ADR 0028)."""

    source: str
    name: str
    raw: bytes


@dataclass(frozen=True)
class Content:
    """All content, sorted by id within each type."""

    items: tuple[Entry[ItemDef], ...]
    blocks: tuple[Entry[BlockDef], ...]
    curves: tuple[Entry[CurveDef], ...]
    stats: tuple[Entry[StatDef], ...]
    stat_rules: tuple[Entry[StatRuleDef], ...]
    spell_schools: tuple[Entry[SpellSchoolDef], ...]
    dimensions: tuple[Entry[DimensionRulesDef], ...]
    races: tuple[Entry[RaceDef], ...]
    classes: tuple[Entry[ClassDef], ...]
    texts: tuple[Entry[TextGroupDef], ...]
    dungeons: tuple[Entry[DungeonTypeDef], ...]
    chapters: tuple[Entry[ChapterDef], ...]
    quests: tuple[Entry[QuestDef], ...]
    quest_pages: tuple[Entry[QuestPageDef], ...]
    quest_words: tuple[Entry[QuestWordsDef], ...]
    kill_xp_multipliers: tuple[Entry[KillXpMultiplierDef], ...]
    effects: tuple[Entry[EffectDef], ...]
    enchantments: tuple[Entry[EnchantmentDef], ...]
    spells: tuple[Entry[SpellDef], ...]
    spell_looks: tuple[Entry[SpellLookDef], ...]
    spell_models: tuple[Entry[SpellModelDef], ...]
    spell_trajectories: tuple[Entry[SpellTrajectoryDef], ...]
    particles: tuple[Entry[ParticleDef], ...]
    mobs: tuple[Entry[MobDef], ...]
    mob_loot: tuple[Entry[MobLootDef], ...]
    bosses: tuple[Entry[BossDef], ...]
    sounds: tuple[Entry[SoundGroupDef], ...]
    room_specs: tuple[Entry[RoomSpecDef], ...]
    room_themes: tuple[Entry[RoomThemeDef], ...]
    realms: tuple[Entry[RealmDef], ...]
    structure_groups: tuple[Entry[StructureGroupDef], ...]
    structures: tuple[Entry[WorldStructureDef], ...]
    apotheosis_affixes: tuple[Entry[ApotheosisAffixDef], ...]
    apotheosis_new_affixes: tuple[Entry[ApotheosisNewAffixDef], ...]
    apotheosis_gems: tuple[Entry[ApotheosisGemDef], ...]
    apotheosis_gem_bonuses: tuple[Entry[ApotheosisGemBonusesDef], ...]
    apotheosis_tier_augments: tuple[Entry[ApotheosisTierAugmentDef], ...]
    apotheosis_rarities: tuple[Entry[ApotheosisRarityDef], ...]
    apotheosis_rarity_overrides: tuple[Entry[ApotheosisRarityOverrideDef], ...]
    apotheosis_stat_remaps: tuple[Entry[ApotheosisStatRemapDef], ...]
    recipes: tuple[Entry[RecipeOverrideDef], ...]
    recipe_removals: tuple[Entry[RecipeRemovalDef], ...]
    netherite_upgrades: tuple[Entry[NetheriteUpgradeDef], ...]
    merchants: tuple[Entry[MerchantDef], ...]
    container_loot: tuple[Entry[ContainerLootDef], ...]
    worldgen: tuple[WorldgenFile, ...]
    rooms: tuple[RoomEntry, ...] = ()
    room_reviews: tuple[RoomReview, ...] = ()
    room_notices: tuple[RoomNotice, ...] = ()
    set_pieces: tuple[SetPieceEntry, ...] = ()
    # What validation warns about without failing (``validate.load_and_validate``, RLM-627), sorted.
    warnings: tuple[Problem, ...] = ()

    def coins(self) -> list[tuple[str, int]]:
        """Our coins, smallest first: item id and value."""
        return [
            (f"{MOD_ID}:{coin.id}", coin.coin.value)
            for coin in coin_chain(entry.model for entry in self.items)
            if coin.coin is not None
        ]

    def book_quests(self) -> list[QuestDef]:
        """The quests as the quest book holds them (``schema.quest.book_quests``): a buy quest as one quest per
        purchase, paid in our coins, a sell quest as a repeatable one that pays them, and every other quest with its
        computed character XP as a reward; and a chapter's first quests wait for its guides (``quest_guides``)."""
        kill_xp = next((entry.model for entry in self.curves if entry.model.id == KILL_XP), None)
        return with_guides(
            book_quests([entry.model for entry in self.quests], self.coins(), kill_xp), self.quest_guides()
        )

    def quest_guides(self) -> dict[str, str]:
        """The quest pages that are guides, each with the chapter it opens (``before_chapter``, RLM-768)."""
        return {
            entry.model.id: entry.model.before_chapter
            for entry in self.quest_pages
            if entry.model.before_chapter is not None
        }

    def entries(self, type_dir: str) -> tuple[Entry, ...]:
        """The entries of the YAML content type in ``content/<type_dir>/``."""
        return getattr(self, type_dir)


def load_content(
    paths: RepoPaths, *, read_templates: bool = True, skip_broken_kept_seeds: bool = False
) -> Content:
    """Load and schema-validate every file in ``content/``. Raises ValidationFailed listing all problems.

    A room template is decoded only on a miss of the room cache (``rooms/cache.py``); a hit leaves the decoding to
    the first use of ``RoomEntry.structure``. Without ``read_templates`` the templates are not even read, so a broken
    one goes unreported: for callers that need only the rooms' ids and sidecars. With ``skip_broken_kept_seeds`` a
    kept seed the generator cannot build is left out without a problem (``validate.load_and_validate`` with
    ``broken_kept_seeds``)."""
    problems: list[Problem] = []
    loaded: dict[str, list[Entry]] = {name: [] for name in CONTENT_TYPES}
    worldgen: list[WorldgenFile] = []
    room_files: list[Path] = []
    piece_files: list[Path] = []

    for file in sorted(p for p in paths.content.rglob("*") if p.is_file()):
        rel = paths.rel(file)
        type_dir = file.relative_to(paths.content).parts[0]
        if file.name in _ALLOWED_OTHER_FILES:
            continue
        if type_dir == WORLDGEN_DIR:
            loaded_file = _load_worldgen(file, rel, paths, problems)
            if loaded_file is not None:
                worldgen.append(loaded_file)
            continue
        if type_dir == ROOMS_DIR:
            room_files.append(file)
            continue
        if type_dir == SET_PIECES_DIR:
            piece_files.append(file)
            continue
        if file.suffix == ".yml":
            problems.append(Problem(rel, "", "use the .yaml extension, not .yml"))
            continue
        if file.suffix != ".yaml":
            problems.append(Problem(rel, "", "unexpected file in content/ (only .yaml entries are allowed)"))
            continue
        if type_dir not in CONTENT_TYPES or file.parent.parent != paths.content:
            known = ", ".join(f"content/{name}/" for name in CONTENT_TYPES)
            problems.append(Problem(rel, "", f"unknown content location; entries go directly into {known}"))
            continue

        entry = _load_entry(file, rel, CONTENT_TYPES[type_dir], problems)
        if entry is not None:
            loaded[type_dir].append(entry)

    cache = RoomCache(paths.cache / "rooms" / "parsed" if read_templates else None)
    rooms, reviews, notices = _load_rooms(room_files, paths, problems, cache, read_templates=read_templates)
    unbuilt: list[Problem] = []  # kept seeds the generator cannot build
    rooms += _generated_rooms(loaded["room_specs"], loaded["room_themes"], unbuilt, cache)
    pieces = _load_set_pieces(piece_files, paths, problems, cache, read_templates=read_templates)
    if not skip_broken_kept_seeds:
        problems += unbuilt
    if problems:
        raise ValidationFailed(problems)
    container_loot = _container_loot(loaded["container_loot"], problems)
    if problems:
        raise ValidationFailed(problems)

    def by_id(entries: list[Entry]) -> tuple[Entry, ...]:
        return tuple(sorted(entries, key=lambda e: (e.model.id, e.source)))

    return Content(
        items=by_id(loaded["items"]),
        blocks=_with_brick_families(by_id(loaded["blocks"])),
        curves=by_id(loaded["curves"]),
        stats=by_id(loaded["stats"]),
        stat_rules=by_id(loaded["stat_rules"]),
        spell_schools=by_id(loaded["spell_schools"]),
        dimensions=by_id(loaded["dimensions"]),
        races=by_id(loaded["races"]),
        classes=by_id(loaded["classes"]),
        texts=by_id(loaded["texts"]),
        dungeons=by_id(loaded["dungeons"]),
        chapters=by_id(loaded["chapters"]),
        quests=by_id(loaded["quests"]),
        quest_pages=by_id(loaded["quest_pages"]),
        quest_words=by_id(loaded["quest_words"]),
        kill_xp_multipliers=by_id(loaded["kill_xp_multipliers"]),
        effects=by_id(loaded["effects"]),
        enchantments=by_id(loaded["enchantments"]),
        spells=by_id(loaded["spells"]),
        spell_looks=by_id(loaded["spell_looks"]),
        spell_models=by_id(loaded["spell_models"]),
        spell_trajectories=by_id(loaded["spell_trajectories"]),
        particles=by_id(loaded["particles"]),
        mobs=by_id(loaded["mobs"]),
        mob_loot=by_id(loaded["mob_loot"]),
        bosses=by_id(loaded["bosses"]),
        sounds=by_id(loaded["sounds"]),
        room_specs=by_id(loaded["room_specs"]),
        room_themes=by_id(loaded["room_themes"]),
        realms=by_id(loaded["realms"]),
        structure_groups=by_id(loaded["structure_groups"]),
        structures=by_id(loaded["structures"]),
        apotheosis_affixes=by_id(loaded["apotheosis_affixes"]),
        apotheosis_new_affixes=by_id(loaded["apotheosis_new_affixes"]),
        apotheosis_gems=by_id(loaded["apotheosis_gems"]),
        apotheosis_gem_bonuses=by_id(loaded["apotheosis_gem_bonuses"]),
        apotheosis_tier_augments=by_id(loaded["apotheosis_tier_augments"]),
        apotheosis_rarities=by_id(loaded["apotheosis_rarities"]),
        apotheosis_rarity_overrides=by_id(loaded["apotheosis_rarity_overrides"]),
        apotheosis_stat_remaps=by_id(loaded["apotheosis_stat_remaps"]),
        recipes=by_id(loaded["recipes"]),
        recipe_removals=by_id(loaded["recipe_removals"]),
        netherite_upgrades=by_id(loaded["netherite_upgrades"]),
        merchants=by_id(loaded["merchants"]),
        container_loot=by_id(container_loot),
        worldgen=tuple(sorted(worldgen, key=lambda f: (f.directory, f.id))),
        rooms=rooms,
        room_reviews=reviews,
        room_notices=notices,
        set_pieces=pieces,
    )


def _load_entry(file: Path, rel: str, model: type[BaseModel], problems: list[Problem]) -> Entry | None:
    try:
        data = load_yaml(file)
    except YamlLoadError as e:
        problems.append(Problem(rel, f"line {e.line}" if e.line else "", str(e)))
        return None
    if not isinstance(data, dict):
        problems.append(Problem(rel, "", "expected a mapping at the top level"))
        return None
    try:
        return Entry(rel, model.model_validate(data))
    except ValidationError as e:
        for err in e.errors():
            location = ".".join(str(part) for part in err["loc"])
            problems.append(Problem(rel, location, err["msg"]))
        return None


def _with_brick_families(written: tuple[Entry[BlockDef], ...]) -> tuple[Entry[BlockDef], ...]:
    """The blocks with every custom stone's Bricks family right after the stone, from the stone's file (RLM-619)."""
    blocks: list[Entry[BlockDef]] = []
    for entry in written:
        blocks.append(entry)
        blocks += [Entry(entry.source, member) for member in members(entry.model)]
    return tuple(blocks)


def _container_loot(
    written: list[Entry[ContainerLootFileDef]], problems: list[Problem]
) -> list[Entry[ContainerLootDef]]:
    """The whole container loot tables: every ``like`` replaced by what it stands for (RLM-732)."""
    files = {entry.model.id: entry.model for entry in written}
    tables: list[Entry[ContainerLootDef]] = []
    for entry in written:
        try:
            tables.append(Entry(entry.source, resolve(entry.model, files)))
        except LikeError as e:
            problems.append(Problem(entry.source, "like", str(e)))
    return tables


def _load_worldgen(file: Path, rel: str, paths: RepoPaths, problems: list[Problem]) -> WorldgenFile | None:
    parts = file.relative_to(paths.content / WORLDGEN_DIR).parts
    if len(parts) != 2 or parts[0] not in WORLDGEN_REGISTRIES:
        known = ", ".join(f"content/{WORLDGEN_DIR}/{name}/" for name in WORLDGEN_REGISTRIES)
        problems.append(Problem(rel, "", f"unknown worldgen location; files go directly into {known}"))
        return None
    if file.suffix != ".json":
        problems.append(
            Problem(rel, "", "unexpected file in content/worldgen/ (only .json files are allowed)")
        )
        return None
    if not _WORLDGEN_ID.match(file.stem):
        problems.append(Problem(rel, "", f"file name {file.stem!r} is not a lowercase snake_case id"))
        return None
    raw = file.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        problems.append(Problem(rel, "", f"invalid JSON: {e}"))
        return None
    if not isinstance(data, dict):
        problems.append(Problem(rel, "", "expected a JSON object at the top level"))
        return None
    return WorldgenFile(rel, parts[0], file.stem, data, raw)


def _load_rooms(
    files: list[Path], paths: RepoPaths, problems: list[Problem], cache: RoomCache, *, read_templates: bool
) -> tuple[tuple[RoomEntry, ...], tuple[RoomReview, ...], tuple[RoomNotice, ...]]:
    """Pair every template with its sidecar, read both, and read the review files."""
    root = paths.content / ROOMS_DIR
    templates: dict[str, Path] = {}
    sidecars: dict[str, Path] = {}
    reviews: list[RoomReview] = []
    license_files: dict[tuple[str, str], Path] = {}
    for file in files:
        rel = paths.rel(file)
        parts = file.relative_to(root).parts
        if file.name == REVIEW_FILE:
            review = _load_review(file, rel, problems)
            if review is not None:
                reviews.append(RoomReview(rel, "/".join(parts[:-1]), review))
            continue
        if file.name in (*LICENSE_FILES, GPL_FILE):
            if len(parts) != 3 or parts[0] != "third_party":
                problems.append(
                    Problem(rel, "", f"{file.name} belongs directly in content/rooms/third_party/<source>/")
                )
            else:
                license_files[parts[1], file.name] = file
            continue
        if file.suffix not in (".nbt", ".yaml"):
            problems.append(
                Problem(
                    rel,
                    "",
                    "unexpected file in content/rooms/ (rooms are a .nbt template and a .yaml sidecar)",
                )
            )
            continue
        room_id = file.relative_to(root).with_suffix("").as_posix()
        if parts[0] == GENERATED_DIR:
            problems.append(
                Problem(
                    rel,
                    "",
                    f"content/rooms/{GENERATED_DIR}/ is reserved for the rooms of content/room_specs/, which rf gen "
                    "writes to the jar",
                )
            )
            continue
        if not _ROOM_PATH.match(room_id) or file.stem == REVIEW_FILE.removesuffix(".yaml"):
            problems.append(
                Problem(
                    rel,
                    "",
                    f"room path {room_id!r} must be lowercase snake_case folders and names, not 'review'",
                )
            )
            continue
        (templates if file.suffix == ".nbt" else sidecars)[room_id] = file

    rooms: list[RoomEntry] = []
    for room_id in sorted(templates.keys() | sidecars.keys()):
        template, sidecar = templates.get(room_id), sidecars.get(room_id)
        if template is None:
            problems.append(
                Problem(paths.rel(sidecars[room_id]), "", "the room has no .nbt template next to it")
            )
            continue
        if sidecar is None:
            problems.append(Problem(paths.rel(template), "", "the room has no .yaml sidecar next to it"))
            continue
        entry = _load_entry(sidecar, paths.rel(sidecar), RoomDef, problems)
        loaded = _load_template(template, cache, read_templates)
        if isinstance(loaded, str):
            problems.append(Problem(paths.rel(template), "", f"not a usable structure template: {loaded}"))
            continue
        if entry is not None:
            key, load = loaded
            rooms.append(RoomEntry(room_id, entry.source, paths.rel(template), entry.model, key, load, cache))
    sources = sorted({room_id.split("/")[1] for room_id in templates if room_id.startswith("third_party/")})
    for source in sources:
        if source in SOURCES_WITHOUT_LICENSE_FILES:
            continue
        for name in LICENSE_FILES:
            if (source, name) not in license_files:
                problems.append(
                    Problem(
                        f"content/{ROOMS_DIR}/third_party/{source}/",
                        "",
                        f"third-party rooms need the source's {name} file next to them (ADR 0028)",
                    )
                )
    for source in sorted({source for source, _ in license_files}):
        if source in SOURCES_WITHOUT_LICENSE_FILES:
            problems.append(
                Problem(
                    f"content/{ROOMS_DIR}/third_party/{source}/",
                    "",
                    "this source carries no license files (ADR 0067)",
                )
            )
        problems += _gpl_problems(source, license_files, paths)
    notices = tuple(
        RoomNotice(source, name, file.read_bytes()) for (source, name), file in sorted(license_files.items())
    )
    return tuple(rooms), tuple(sorted(reviews, key=lambda r: r.folder)), notices


def _load_set_pieces(
    files: list[Path], paths: RepoPaths, problems: list[Problem], cache: RoomCache, *, read_templates: bool
) -> tuple[SetPieceEntry, ...]:
    """Pair every template in ``content/set_pieces/`` with its fit rule, by file name, and read both."""
    root = paths.content / SET_PIECES_DIR
    templates: dict[str, Path] = {}
    rules: dict[str, Path] = {}
    for file in files:
        rel = paths.rel(file)
        if file.parent != root:
            problems.append(
                Problem(rel, "", f"set pieces go directly into content/{SET_PIECES_DIR}/, no folders")
            )
            continue
        if file.suffix not in (".nbt", ".yaml"):
            problems.append(
                Problem(
                    rel,
                    "",
                    f"unexpected file in content/{SET_PIECES_DIR}/ (a set piece is a .nbt template and a .yaml fit "
                    "rule)",
                )
            )
            continue
        (templates if file.suffix == ".nbt" else rules)[file.stem] = file
    pieces: list[SetPieceEntry] = []
    for name in sorted(templates.keys() | rules.keys()):
        template, rule = templates.get(name), rules.get(name)
        if template is None:
            problems.append(
                Problem(paths.rel(rules[name]), "", "the set piece has no .nbt template next to it")
            )
            continue
        if rule is None:
            problems.append(
                Problem(paths.rel(template), "", "the set piece has no .yaml fit rule next to it")
            )
            continue
        entry = _load_entry(rule, paths.rel(rule), SetPieceDef, problems)
        loaded = _load_template(template, cache, read_templates)
        if isinstance(loaded, str):
            problems.append(Problem(paths.rel(template), "", f"not a usable structure template: {loaded}"))
            continue
        if entry is not None:
            key, load = loaded
            pieces.append(SetPieceEntry(entry.source, paths.rel(template), entry.model, key, load, cache))
    return tuple(pieces)


def _generated_rooms(
    specs: list[Entry[RoomSpecDef]],
    themes: list[Entry[RoomThemeDef]],
    problems: list[Problem],
    cache: RoomCache,
) -> tuple[RoomEntry, ...]:
    """A room for every kept seed of every spec (A4d), built by the room generator. A spec whose theme does not
    exist builds nothing (validation reports the theme). The cache keeps each built room under a key of what it is
    built from, so an unchanged spec is not built again. Its sidecar is the spec's: the pools, the weight, the tags
    of its kind and connectors, and a hallway's own container table for its one barrel (``spec_containers``,
    RLM-410)."""
    by_id = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in themes}
    rooms: list[RoomEntry] = []
    for entry in sorted(specs, key=lambda e: e.model.id):
        spec, theme = entry.model, by_id.get(entry.model.theme)
        if theme is None:
            continue
        model = RoomDef(
            pools=spec.pools, tags=spec_tags(spec), weight=spec.weight, containers=spec_containers(spec)
        )
        for seed in sorted(spec.seeds):
            loaded = _built_room(spec, theme, seed, cache)
            if isinstance(loaded, str):
                problems.append(
                    Problem(entry.source, "seeds", f"seed {seed}: the generator cannot build it: {loaded}")
                )
                continue
            key, load = loaded
            rooms.append(
                RoomEntry(room_id(spec.id, seed), entry.source, entry.source, model, key, load, cache)
            )
    return tuple(rooms)


def _built_room(
    spec: RoomSpecDef, theme: RoomThemeDef, seed: int, cache: RoomCache
) -> tuple[str, Callable[[], Structure]] | str:
    """The cache key of a spec's room for ``seed`` and how to get its structure, or why the generator cannot build
    it. The key covers everything the room is built from: the spec without the fields that only say how dungeons
    use its rooms, the theme and the seed (and, through ``template_key``, the generator's code)."""
    source = [
        spec.model_dump(mode="json", exclude={"seeds", "rejected_seeds", "pools", "weight"}),
        theme.model_dump(mode="json"),
        seed,
    ]
    key = template_key(json.dumps(source, sort_keys=True).encode())

    def build() -> Structure:
        return generate_room(spec, theme, seed)

    if cache.has_structure(key):
        return key, lambda: cache.structure(key) or build()
    try:
        structure = build()
    except RoomGeneratorError as e:
        return str(e)
    cache.put_structure(key, structure)
    return key, lambda: structure


def _load_template(template: Path, cache: RoomCache, read: bool) -> tuple[str, Callable[[], Structure]] | str:
    """The template's cache key and how to get its structure, or why it is unusable. A template is decoded here only
    when the cache lacks it (a cached one decoded before); one that is not read is decoded on first use."""

    def decode() -> Structure:
        return read_structure(template.read_bytes())

    if not read:
        return "", decode
    data = template.read_bytes()
    key = template_key(data)
    if cache.has_structure(key):
        return key, lambda: cache.structure(key) or decode()
    try:
        structure = read_structure(data)
    except StructureError as e:
        return str(e)
    cache.put_structure(key, structure)
    return key, lambda: structure


def _gpl_problems(source: str, license_files: dict[tuple[str, str], Path], paths: RepoPaths) -> list[Problem]:
    """An LGPL-3.0 source needs the GPL-3.0 text as ``COPYING``, which no other source has (ADR 0028)."""
    folder = f"content/{ROOMS_DIR}/third_party/{source}/"
    license_file, gpl_file = license_files.get((source, "LICENSE")), license_files.get((source, GPL_FILE))
    lgpl = license_file is not None and _starts_with_title(license_file, LGPL_TITLE)
    if lgpl and gpl_file is None:
        return [Problem(folder, "", f"an LGPL-3.0 source needs the GPL-3.0 text as {GPL_FILE} (ADR 0028)")]
    if gpl_file is not None and not lgpl:
        return [Problem(paths.rel(gpl_file), "", f"only an LGPL-3.0 source (its LICENSE) carries {GPL_FILE}")]
    if gpl_file is not None and not _starts_with_title(gpl_file, GPL_TITLE):
        return [Problem(paths.rel(gpl_file), "", f"{GPL_FILE} must hold the GPL-3.0 text")]
    return []


def _starts_with_title(file: Path, title: str) -> bool:
    """Whether the license text's first non-empty line is ``title`` (license files indent it)."""
    for line in file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            return line.strip() == title
    return False


def _load_review(file: Path, rel: str, problems: list[Problem]) -> dict[str, str] | None:
    try:
        data = load_yaml(file)
    except YamlLoadError as e:
        problems.append(Problem(rel, f"line {e.line}" if e.line else "", str(e)))
        return None
    try:
        return ReviewFile.model_validate(data or {}).root
    except ValidationError as e:
        for err in e.errors():
            problems.append(Problem(rel, ".".join(str(part) for part in err["loc"]), err["msg"]))
        return None
