"""The player animations of casts (RLM-641, ADR 0073 decision 8): ``cast.player_animation`` in a spell, the
animation files of the core mod it may name, and the lengths the server and the client count on."""

from __future__ import annotations

import json
import re
import shutil

import pytest

from realmforge_tools.project import MOD_ID, REPO_ROOT, RepoPaths
from realmforge_tools.schema.spell import INSTANT_ANIMATION_TICKS
from realmforge_tools.validate import load_and_validate, player_animations
from tests.conftest import PLAYER_ANIMATIONS, write
from tests.test_spell_visuals import (
    CUBE,
    DATA,
    cube_model,
    generate,
    geo,
    problems_for,
    spell,
)

JAVA = "mod/src/main/java/io/github/matejkadlec/realmforge"
SPELL_EXPECTATIONS = (
    "qa-mod/src/generated/java/io/github/matejkadlec/realmforge/qa/generated/GeneratedSpellExpectations.java"
)
# A bolt without a model: its look's trail would draw it, and a spell without visuals needs neither.
EFFECTS = (
    "effects:\n"
    "  - type: realmforge:projectile\n"
    "    speed: 20\n"
    "    effects:\n"
    "      - {type: realmforge:damage, amount: 3}\n"
)
INSTANT = "cast: {type: instant, player_animation: realmforge:%s}\n" + EFFECTS
CAST_TIME = "cast: {type: cast_time, duration_seconds: 1.5, player_animation: realmforge:%s}\n" + EFFECTS
SWING = (
    "cast: {type: instant, animation_seconds: 0.5, hit_at_percent: 50, player_animation: realmforge:%s}\n"
    + EFFECTS
)
CHANNEL = (
    "cast: {type: channel, duration_seconds: 2, interval_seconds: 0.5, player_animation: realmforge:%s}\n"
    + EFFECTS
)


def animation(repo: RepoPaths, name: str, **emote: object) -> None:
    write(
        repo.root / PLAYER_ANIMATIONS / f"{name}.json",
        json.dumps({"name": name, "emote": {"beginTick": 0, "degrees": False, "moves": [], **emote}}),
    )


# The repository's animations


# The four of the cast types (RLM-641) and the Warrior's three weapon moves (RLM-444).
OURS = ("cast", "channel", "instant", "release", "shield_bash", "slam", "stab")


def test_the_core_mod_has_the_cast_types_animations_and_the_weapon_moves() -> None:
    animations = player_animations(RepoPaths())
    assert sorted(animations) == [f"{MOD_ID}:{name}" for name in OURS]
    assert animations[f"{MOD_ID}:cast"].loops, "a cast time's arms stay up for as long as it runs"
    assert animations[f"{MOD_ID}:channel"].loops, "and a channel's"
    instant = animations[f"{MOD_ID}:instant"]
    assert not instant.loops, "an instant spell's push plays once"
    assert instant.ticks == INSTANT_ANIMATION_TICKS, "and lasts exactly as long as its melee block"
    assert not animations[f"{MOD_ID}:release"].loops


def test_the_lengths_the_code_counts_on_are_the_animations_own() -> None:
    """The server blocks melee for ``SpellCast.PUSH_TICKS`` and the client lowers the arms after
    ``CastAnimation.RELEASE_TICKS``: both are numbers in Java that the animation files have to agree with."""
    animations = player_animations(RepoPaths())
    spell_cast = (REPO_ROOT / JAVA / "spell/SpellCast.java").read_text("utf-8")
    push = re.search(r"int PUSH_TICKS = (\d+);", spell_cast)
    assert push is not None
    assert int(push[1]) == INSTANT_ANIMATION_TICKS == animations[f"{MOD_ID}:instant"].ticks
    cast_animation = (REPO_ROOT / JAVA / "client/animation/CastAnimation.java").read_text("utf-8")
    release = re.search(r"int RELEASE_TICKS = (\d+);", cast_animation)
    assert release is not None
    assert int(release[1]) == animations[f"{MOD_ID}:release"].ticks
    for name in ("CAST", "CHANNEL", "INSTANT", "RELEASE"):
        assert f'Identifier {name} = Realmforge.id("{name.lower()}");' in cast_animation


def test_every_swing_of_the_repository_has_its_weapon_move_and_a_trail() -> None:
    # RLM-444: Slam's swing, Reckless Strike's stab, Shield Bash's bash; no other spell names an animation yet.
    content, _ = load_and_validate(RepoPaths())
    looks = {f"{MOD_ID}:{entry.model.id}": entry.model for entry in content.spell_looks}
    spells = [entry.model for entry in content.spells]
    named = {spell.id: spell.cast for spell in spells if spell.cast.player_animation is not None}
    assert {spell: cast.player_animation for spell, cast in named.items()} == {
        "slam": "realmforge:slam",
        "reckless_strike": "realmforge:stab",
        "shield_bash": "realmforge:shield_bash",
    }
    swings = [
        spell
        for spell in spells
        if getattr(spell.cast, "animation_seconds", None) is not None and not spell.id.startswith("test_")
    ]
    assert {spell.id for spell in swings} == set(named)
    for swing in swings:
        assert looks[swing.visuals.look].swing, f"{swing.id} leaves a trail"


@pytest.mark.parametrize("name", ["slam", "reckless_strike", "shield_bash"])
def test_a_weapon_move_strikes_on_its_spells_hit_moment(name: str) -> None:
    """The keyframe the blow is timed by sits on the tick the server deals the damage on (``SpellCast#hitTick``)."""
    content, _ = load_and_validate(RepoPaths())
    cast = next(entry.model.cast for entry in content.spells if entry.model.id == name)
    file = REPO_ROOT / PLAYER_ANIMATIONS / f"{cast.player_animation.removeprefix('realmforge:')}.json"
    emote = json.loads(file.read_text("utf-8"))["emote"]
    # SpellCast#hitTick: Math.round, half up.
    hit = int(cast.animation_seconds * 20 * cast.hit_at_percent / 100 + 0.5)
    assert hit in {move["tick"] for move in emote["moves"]}
    assert hit <= emote["endTick"], "before the arm eases back to rest"


@pytest.mark.parametrize("name", ["slam", "stab", "shield_bash"])
def test_a_weapon_move_keys_every_channel_of_the_arm_and_its_item(name: str) -> None:
    """Player Animation Library lets a lower layer's value through on a channel without a keyframe, and Better
    Combat's grip of a two-handed weapon turns the item: the blade then hung down instead of lying along the arm."""
    emote = json.loads((REPO_ROOT / PLAYER_ANIMATIONS / f"{name}.json").read_text("utf-8"))["emote"]
    side = "left" if name == "shield_bash" else "right"
    for move in emote["moves"]:
        for part in (f"{side}Arm", f"{side}Item"):
            assert set(move[part]) == {"x", "y", "z", "pitch", "yaw", "roll"}, (
                f"{part} on tick {move['tick']}"
            )


# A spell's own animation


@pytest.mark.parametrize(("body", "name"), [(INSTANT, "instant"), (CAST_TIME, "channel"), (CHANNEL, "cast")])
def test_a_casts_own_animation_reaches_its_data_and_its_expectations(
    repo: RepoPaths, body: str, name: str
) -> None:
    spell(repo, body % name)
    files = generate(repo)
    cast = json.loads(files[f"{DATA}/spell/test_shot.json"])["cast"]
    assert cast["player_animation"] == f"realmforge:{name}"
    assert f'Optional.of("realmforge:{name}")' in files[SPELL_EXPECTATIONS].decode()
    # A spell that names none has none in its data: its cast type's own plays.
    assert "player_animation" not in json.loads(files[f"{DATA}/spell/frostbolt.json"])["cast"]


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            INSTANT % "wave",
            "content/spells/test_shot.yaml: cast.player_animation: no player animation realmforge:wave: "
            "assets/realmforge/player_animations/ of the core mod has realmforge:cast, realmforge:channel, "
            "realmforge:half_loop, realmforge:instant, realmforge:long, realmforge:release, "
            "realmforge:shield_bash, realmforge:slam, realmforge:stab, realmforge:tail",
        ),
        (
            INSTANT % "cast",
            "cast.player_animation: an instant spell's animation plays once and is over within 10 ticks, the time "
            "its caster's melee is blocked; realmforge:cast loops",
        ),
        (
            INSTANT % "long",
            "an instant spell's animation plays once and is over within 10 ticks, the time its caster's melee is "
            "blocked; realmforge:long lasts 14 ticks",
        ),
        (
            # PlayerAnimatorLoader: without a stopTick past its endTick, it lasts 3 ticks more than its endTick.
            INSTANT % "tail",
            "realmforge:tail lasts 11 ticks",
        ),
        (
            CAST_TIME % "instant",
            "cast.player_animation: a cast_time animation loops for as long as the cast runs; realmforge:instant "
            "plays once",
        ),
        (
            CHANNEL % "release",
            "a channel animation loops for as long as the cast runs; realmforge:release plays once",
        ),
        (
            SWING % "release",
            "cast.player_animation: a swing's animation plays once and lasts as long as the swing, 10 ticks "
            "(animation_seconds); realmforge:release lasts 5 ticks",
        ),
        (
            SWING % "cast",
            "lasts as long as the swing, 10 ticks (animation_seconds); realmforge:cast loops",
        ),
        (
            # isLoop without a returnTick plays once in Player Animation Library.
            CHANNEL % "half_loop",
            "realmforge:half_loop plays once",
        ),
    ],
)
def test_an_animation_that_is_missing_or_does_not_fit_the_cast_is_refused(
    repo: RepoPaths, body: str, expected: str
) -> None:
    animation(repo, "long", isLoop=False, endTick=10, stopTick=14)
    animation(repo, "tail", isLoop=False, endTick=8)
    animation(repo, "half_loop", isLoop=True, endTick=20, stopTick=20)
    spell(repo, body)
    problems = problems_for(repo)
    assert any(expected in problem for problem in problems), problems


def test_an_animation_that_fits_is_accepted(repo: RepoPaths) -> None:
    animation(repo, "flick", isLoop=False, endTick=5, stopTick=10)
    animation(repo, "hold", isLoop=True, returnTick=4, endTick=20, stopTick=20)
    spell(repo, INSTANT % "flick", name="test_flick")
    spell(repo, CAST_TIME % "hold", name="test_hold")
    load_and_validate(repo)


def test_a_file_that_cannot_be_read_names_no_animation(repo: RepoPaths) -> None:
    write(repo.root / PLAYER_ANIMATIONS / "broken.json", "{not json")
    write(repo.root / PLAYER_ANIMATIONS / "nameless.json", '{"emote": {}}')
    assert sorted(player_animations(repo)) == [f"{MOD_ID}:{name}" for name in OURS]
    spell(repo, INSTANT % "broken")
    assert any("no player animation realmforge:broken" in problem for problem in problems_for(repo))


def test_a_checkout_without_the_core_mods_animations_refuses_a_named_one(repo: RepoPaths) -> None:
    shutil.rmtree(repo.root / PLAYER_ANIMATIONS)
    assert player_animations(repo) == {}
    spell(repo, INSTANT % "instant")
    assert any(
        "no player animation realmforge:instant: assets/realmforge/player_animations/ of the core mod has none"
        in problem
        for problem in problems_for(repo)
    )


def test_a_swings_weapon_move_reaches_its_data_and_its_expectations(repo: RepoPaths) -> None:
    animation(repo, "chop", isLoop=False, endTick=7, stopTick=10)
    spell(repo, SWING % "chop")
    files = generate(repo)
    assert json.loads(files[f"{DATA}/spell/test_shot.json"])["cast"] == {
        "type": "instant",
        "animation_ticks": 10,
        "hit_at": 0.5,
        "player_animation": "realmforge:chop",
    }
    assert 'Optional.of("realmforge:chop")' in files[SPELL_EXPECTATIONS].decode()


# The review notes this part took over (RLM-640's pull request)


def test_nothing_says_forming_still_waits_for_its_renderer() -> None:
    for path in (
        "tools/realmforge_tools/schema/spell.py",
        "tools/schemas/spells.schema.json",
        f"{JAVA}/spell/Visuals.java",
    ):
        text = (REPO_ROOT / path).read_text("utf-8")
        assert "Until the forming renderer" not in text, path
        assert "hands shows nothing" not in text, path


def test_a_cube_without_inflate_or_with_none_is_accepted(repo: RepoPaths) -> None:
    cube_model(repo, geo([CUBE, {**CUBE, "inflate": 0}], inflate=0.0))
    load_and_validate(repo)
