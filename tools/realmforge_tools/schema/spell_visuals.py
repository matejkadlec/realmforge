"""The spell visuals kit (RLM-439, ADR 0073, architecture 11.3): the reusable parts a spell's look is combined from.

- ``content/spell_looks/<id>.yaml``: an element's look (frost, fire, arcane, stone, physical): its colours, the
  particles its projectiles trail and burst into, that swirl round a forming one and that streak behind a swung weapon
  (each a few emitters, RLM-440, RLM-444), its light and its impact sound. Its material, the one tileable 16 x 16 texture every model of the look is drawn with, is
  ``textures/spell/material/<id>.png``: the art in ``art/textures/material/<id>.png``, or a placeholder until then.
- ``content/spell_models/<id>.yaml``: a projectile's shape: the ``orb``, the placeholder, or ``cubes``, a GeckoLib
  model whose source is ``art/models/spell/<id>.geo.json`` (RLM-640, ``art/spell_models.py``).
- ``content/spell_trajectories/<id>.yaml``: how a projectile flies. Only ``straight`` (ADR 0052); the registry keeps
  room for a later kind.
- ``content/particles/<id>.yaml``: a particle shape of our own, greyscale frames that each spawn tints with one of a
  look's colours, and how it moves.

A spell names them in its ``visuals`` and on its projectile (``schema/spell.py``).
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from realmforge_tools.schema.common import ContentId, ResourceId, StrictModel
from realmforge_tools.schema.spell_school import HexColor

# A look's palette: Matěj's frost range holds 12 to 16 colours (2026-10-29).
MAX_LOOK_COLORS = 16
# A trail, a burst or a swirl is a few emitters (RLM-440): frost shatters into shards and a puff of snow, fire trails
# embers and black smoke. At most 3 each, which share the budget below.
MAX_EMITTERS = 3
# The particle budget of the design (docs/design/spell-visuals.md): a trail spawns at most 3 a block flown, an impact
# bursts into at most 24 at once, all their emitters together.
MAX_TRAIL_PER_BLOCK = 3
MAX_BURST_COUNT = 24
# The same budget: a forming swirl spawns at most 8 a tick and keeps at most 80 alive per caster, so the longest life
# of each emitter's particle times its rate, summed, stays within that.
MAX_SWIRL_PER_TICK = 8
MAX_SWIRL_ALIVE = 80
# The same budget: a swing's trail spawns at most 6 a tick for the swing's length and keeps at most 30 alive (RLM-444).
MAX_SWING_PER_TICK = 6
MAX_SWING_ALIVE = 30
# A particle's frames are 8 x 8 pixels, as vanilla's are.
PARTICLE_SIZE = 8
MAX_PARTICLE_FRAMES = 8
# A particle lives at most 2 seconds: the budget counts on short lives.
MAX_PARTICLE_LIFETIME_TICKS = 40
MAX_PARTICLE_QUAD_SIZE = 0.5
MAX_MODEL_SCALE = 4
MAX_SPIN_DEGREES_PER_SECOND = 1440

# A frame's row: "." is transparent, a hex digit from 1 to f a grey from dark to white, which a spawn's colour tints.
ParticleRow = Annotated[str, StringConstraints(pattern=r"^[.1-9a-f]{8}$")]


class EmitterDef(StrictModel):
    """What every emitter of a look says: which particle, and in which colours."""

    particle: ResourceId = Field(
        description="One of our particles, e.g. realmforge:mote (content/particles/)."
    )
    colors: list[HexColor] | None = Field(
        default=None,
        min_length=1,
        max_length=MAX_LOOK_COLORS,
        description="The colours its particles take instead of the look's, \"#RRGGBB\": fire's smoke is black, its "
        "embers orange. Without them, the look's colours.",
    )

    @model_validator(mode="after")
    def _distinct_colors(self) -> EmitterDef:
        if self.colors is not None and len(set(self.colors)) != len(self.colors):
            raise ValueError("colors: each colour once")
        return self


class TrailDef(EmitterDef):
    """Particles a projectile of the look leaves behind as it flies, spawned by its clients."""

    per_block: float = Field(
        gt=0,
        le=MAX_TRAIL_PER_BLOCK,
        allow_inf_nan=False,
        description="How many a block flown; a trail's emitters together at most 3.",
    )


class BurstDef(EmitterDef):
    """Particles a projectile of the look bursts into where it hits, spread over its splash."""

    count: int = Field(
        ge=1, le=MAX_BURST_COUNT, description="How many at once; a burst's emitters together at most 24."
    )
    spread: float = Field(
        default=1.0,
        ge=0,
        le=1,
        allow_inf_nan=False,
        description="How far from the middle of the hit they appear and how fast they fly out, as a share of the "
        "burst's own: 1 fills it, 0 leaves them still at its middle (a ring that widens where a missile hit).",
    )


class SwirlDef(EmitterDef):
    """Particles that swirl in toward a projectile of the look while it forms in a caster's hands, spawned by the
    clients; a ``hands`` forming shows them alone."""

    per_tick: float = Field(
        gt=0,
        le=MAX_SWIRL_PER_TICK,
        allow_inf_nan=False,
        description="How many a tick while the cast runs; a swirl's emitters together at most 8, and each one's rate "
        "times its particle's longest life, summed, at most 80.",
    )


class SwingDef(EmitterDef):
    """Particles a weapon or shield leaves behind while a spell's swing moves it (RLM-444), spawned by the clients."""

    per_tick: float = Field(
        gt=0,
        le=MAX_SWING_PER_TICK,
        allow_inf_nan=False,
        description="How many a tick while the swing's animation runs; a swing's emitters together at most 6, and "
        "each one's rate times its particle's longest life, summed, at most 30.",
    )


class SpellLookDef(StrictModel):
    """An element's look, shared by every spell of it: frost reads as frost on Frostbolt and on Ice Lance."""

    id: ContentId
    colors: list[HexColor] = Field(
        min_length=1,
        max_length=MAX_LOOK_COLORS,
        description='Its colours, lightest first, "#RRGGBB": each particle takes one at random, and its placeholder '
        "material is noise in them. At most 16.",
    )
    trail: list[TrailDef] = Field(
        default_factory=list,
        max_length=MAX_EMITTERS,
        description="What its projectiles leave behind in flight: at most 3 emitters.",
    )
    burst: list[BurstDef] = Field(
        default_factory=list,
        max_length=MAX_EMITTERS,
        description="What its projectiles burst into where they hit: at most 3 emitters.",
    )
    swirl: list[SwirlDef] = Field(
        default_factory=list,
        max_length=MAX_EMITTERS,
        description="What swirls in toward its projectile while it forms in a caster's hands (the storm of a grow or "
        "storm forming, and all a hands forming shows): at most 3 emitters. The first one's particle also sparks at "
        "the growing edge of a model that forms cube by cube.",
    )
    swing: list[SwingDef] = Field(
        default_factory=list,
        max_length=MAX_EMITTERS,
        description="What streaks behind the weapon or the shield while a spell of the look that plays out over "
        "animation_seconds swings it (a Warrior's light grey trail): at most 3 emitters.",
    )
    light: Literal["world", "glow", "emit"] = Field(
        default="world",
        description="How its models are lit. world: by the light where they are, like an arrow. glow: a few light "
        "levels above that, lighting nothing (frost). emit: at full brightness (fire); it lights its surroundings "
        "once the pack has dynamic lights (ADR 0075).",
    )
    impact_sound: ResourceId | None = Field(
        default=None,
        description="The sound event of its projectiles' hit on a block or a creature, e.g. "
        "minecraft:block.glass.break. A spell may name its own (visuals.impact_sound).",
    )

    @model_validator(mode="after")
    def _distinct_colors(self) -> SpellLookDef:
        if len(set(self.colors)) != len(self.colors):
            raise ValueError("colors: each colour once")
        return self

    @model_validator(mode="after")
    def _emitters_share_the_budget(self) -> SpellLookDef:
        per_block = sum(emitter.per_block for emitter in self.trail)
        if per_block > MAX_TRAIL_PER_BLOCK:
            raise ValueError(
                f"trail: {per_block:g} a block flown; its emitters together at most {MAX_TRAIL_PER_BLOCK}"
            )
        count = sum(emitter.count for emitter in self.burst)
        if count > MAX_BURST_COUNT:
            raise ValueError(f"burst: {count} at once; its emitters together at most {MAX_BURST_COUNT}")
        per_tick = sum(emitter.per_tick for emitter in self.swirl)
        if per_tick > MAX_SWIRL_PER_TICK:
            raise ValueError(
                f"swirl: {per_tick:g} a tick; its emitters together at most {MAX_SWIRL_PER_TICK}"
            )
        per_tick = sum(emitter.per_tick for emitter in self.swing)
        if per_tick > MAX_SWING_PER_TICK:
            raise ValueError(
                f"swing: {per_tick:g} a tick; its emitters together at most {MAX_SWING_PER_TICK}"
            )
        return self


class SpellModelDef(StrictModel):
    """A projectile's shape, drawn with its look's material."""

    id: ContentId
    shape: Literal["orb", "cubes"] = Field(
        description="orb: three crossed slabs, the placeholder shape of a model without art. cubes: a GeckoLib model "
        "of at most 64 cubes from art/models/spell/<id>.geo.json, which forms cube by cube (art/README.md)."
    )
    scale: float = Field(
        default=1.0,
        gt=0,
        le=MAX_MODEL_SCALE,
        allow_inf_nan=False,
        description="Its width as a share of the projectile's hitbox: 1 fills it. A cubes model's width is the "
        "larger of its extents across its length (x and y); its length follows its proportions. At most 4.",
    )
    orientation: Literal["tumble", "forward"] = Field(
        default="tumble",
        description="tumble: it turns over on every axis as it flies. forward: it points along its flight and may "
        "spin about that line.",
    )
    spin_degrees_per_second: float = Field(
        default=0.0,
        ge=0,
        le=MAX_SPIN_DEGREES_PER_SECOND,
        allow_inf_nan=False,
        description="How fast a forward model spins about its flight, at most 1440 (4 turns a second).",
    )

    @model_validator(mode="after")
    def _spin_needs_forward(self) -> SpellModelDef:
        if self.spin_degrees_per_second and self.orientation != "forward":
            raise ValueError("spin_degrees_per_second: only a forward model spins about its flight")
        return self


class SpellTrajectoryDef(StrictModel):
    """How a projectile flies. A trajectory changes where a projectile is, so it is gameplay: the server moves the
    projectile along it and its clients compute the same path."""

    id: ContentId
    kind: Literal["straight"] = Field(
        description="straight: along its aim at its speed, without gravity or drag (ADR 0052). The only kind."
    )


class ParticleDef(StrictModel):
    """One of our particle shapes: ``realmforge:<id>``, a particle type whose spawns carry their colour."""

    id: ContentId
    frames: list[list[ParticleRow]] = Field(
        min_length=1,
        max_length=MAX_PARTICLE_FRAMES,
        description="Its frames, first to last over its life, each 8 rows of 8 pixels: '.' is transparent, 1 to f a "
        "grey from dark to white that the spawn's colour tints. At most 8 frames.",
    )
    lifetime_ticks: list[int] = Field(
        min_length=2,
        max_length=2,
        description="How long it lives, in ticks: the shortest and the longest, each spawn in between. At most 40.",
    )
    size: float = Field(
        gt=0,
        le=MAX_PARTICLE_QUAD_SIZE,
        allow_inf_nan=False,
        description="Half its width in blocks (vanilla's quad size), at most 0.5; vanilla's are about 0.1.",
    )
    gravity: float = Field(
        default=0.0,
        ge=-2,
        le=2,
        allow_inf_nan=False,
        description="How hard it falls: 1 falls like a block, 0 floats, less than 0 rises.",
    )
    friction: float = Field(
        default=0.98,
        gt=0,
        le=1,
        allow_inf_nan=False,
        description="The share of its speed it keeps every tick: 1 never slows, vanilla's default is 0.98.",
    )
    glows: bool = Field(
        default=True,
        description="Whether it is drawn at full brightness, as a spark is, instead of in the light where it is.",
    )
    along_flight: bool = Field(
        default=False,
        description="Whether a frame's rows lie along the way it was sent off, as a streak's do, instead of level on "
        "the screen; seen from the front or behind it is drawn shorter.",
    )

    @model_validator(mode="after")
    def _frames_and_lifetime(self) -> ParticleDef:
        for n, frame in enumerate(self.frames):
            if len(frame) != PARTICLE_SIZE:
                raise ValueError(f"frames.{n}: a frame has {PARTICLE_SIZE} rows, not {len(frame)}")
            if all(row == "." * PARTICLE_SIZE for row in frame):
                raise ValueError(f"frames.{n}: an empty frame draws nothing")
        shortest, longest = self.lifetime_ticks
        if not 1 <= shortest <= longest <= MAX_PARTICLE_LIFETIME_TICKS:
            raise ValueError(
                f"lifetime_ticks: [shortest, longest] with 1 <= shortest <= longest <= {MAX_PARTICLE_LIFETIME_TICKS}"
            )
        return self


def material_texture(look_id: str) -> str:
    """A look's material texture below ``assets/realmforge/``: ``textures/spell/material/<look>.png``."""
    return f"textures/spell/material/{look_id}.png"
