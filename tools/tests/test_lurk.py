"""Mobs that lurk (RLM-934, ``idle: lurk``): what the game gets of their YAML, and what validation refuses."""

from __future__ import annotations

import pytest

from realmforge_tools.generate import generate_all
from realmforge_tools.problems import ValidationFailed
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.mob import MobDef
from realmforge_tools.validate import load_and_validate
from tests.conftest import write
from tests.test_mobs import EXPECTATIONS, REGISTRATIONS

RULE = {"wake_range_blocks": 4.5, "wake_seconds": 1.5, "sleep_after_seconds": 10}
BODY = """id: cave_rock
name: {en_us: Cave Rock}
archetype: melee
size: {width: 1.8, height: 1.6}
attributes: {max_health: 30, attack_damage: 5, movement_speed: 0.2}
"""
QUADRUPED = 'model: {rig: quadruped, build: boulder, color: "#86807D"}\n'
BIPED = 'model: {build: golem, color: "#86807D"}\n'
LURK = "idle: lurk\nlurk: {wake_range_blocks: 4.5, wake_seconds: 1.5, sleep_after_seconds: 10%s}\n"


def _mob(**fields: object) -> MobDef:
    return MobDef.model_validate(
        {
            "id": "cave_rock",
            "name": {"en_us": "Cave Rock"},
            "archetype": "melee",
            "size": {"width": 1.8, "height": 1.6},
            "attributes": {"max_health": 30, "attack_damage": 5, "movement_speed": 0.2},
            "model": {"rig": "quadruped", "build": "boulder", "color": "#86807D"},
            **fields,
        }
    )


def _write(repo: RepoPaths, body: str) -> None:
    write(repo.content / "mobs" / "cave_rock.yaml", BODY + body)


def _problems(repo: RepoPaths) -> list[str]:
    with pytest.raises(ValidationFailed) as excinfo:
        load_and_validate(repo)
    return [str(problem) for problem in excinfo.value.problems]


def test_a_lurker_reaches_the_game(repo: RepoPaths) -> None:
    _write(repo, LURK % ", wake_sound: minecraft:block.stone.break" + QUADRUPED)
    content, _ = load_and_validate(repo)
    files = {
        repo.rel(path): data.decode()
        for path, data in generate_all(content, repo).items()
        if path.suffix == ".java"
    }
    assert (
        "CustomMobSpec.Idle.LURK, Optional.of(new CustomMobSpec.Lurk(4.5, 30, 200, "
        'CustomMobSpec.id("minecraft:block.stone.break")))' in files[REGISTRATIONS]
    )
    assert '4.5, 30, 200, "minecraft:block.stone.break")' in files[EXPECTATIONS]


def test_the_wake_sound_is_optional_and_exists(repo: RepoPaths) -> None:
    _write(repo, LURK % "" + QUADRUPED)
    content, _ = load_and_validate(repo)
    registrations = generate_all(content, repo)[repo.root / REGISTRATIONS].decode()
    assert "new CustomMobSpec.Lurk(4.5, 30, 200, Optional.empty())" in registrations
    _write(repo, LURK % ", wake_sound: minecraft:block.stone.crack" + QUADRUPED)
    assert any(
        "lurk.wake_sound: unknown id 'minecraft:block.stone.crack'" in text for text in _problems(repo)
    )


def test_only_a_model_that_curls_up_lurks(repo: RepoPaths) -> None:
    _write(repo, LURK % "" + BIPED)
    assert any(
        "idle: a mob that lurks lies curled up, and only the model of a quadruped can" in text
        for text in _problems(repo)
    )


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (
            {
                "archetype": "caster",
                "caster": {"spells": ["realmforge:stoneform"]},
                "idle": "lurk",
                "lurk": RULE,
            },
            "idle: lurk is only for archetype melee, not caster",
        ),
        ({"lurk": RULE}, "lurk is only for a mob with idle: lurk"),
        ({"idle": "guard", "lurk": RULE}, "lurk is only for a mob with idle: lurk"),
        ({"idle": "lurk"}, "a mob with idle: lurk says how"),
        ({"idle": "lurk", "lurk": RULE | {"wake_range_blocks": 17}}, "less than or equal to 16"),
        ({"idle": "lurk", "lurk": RULE | {"wake_range_blocks": 0.5}}, "greater than or equal to 1"),
        ({"idle": "lurk", "lurk": RULE | {"wake_seconds": 0.2}}, "wake_seconds is 0.25 to 5 seconds"),
        ({"idle": "lurk", "lurk": RULE | {"wake_seconds": 5.5}}, "wake_seconds is 0.25 to 5 seconds"),
        ({"idle": "lurk", "lurk": RULE | {"sleep_after_seconds": 0.5}}, "sleep_after_seconds is 1 to 60"),
        ({"idle": "lurk", "lurk": RULE | {"sleep_after_seconds": 61}}, "sleep_after_seconds is 1 to 60"),
    ],
)
def test_what_lurks_says_how(fields: dict, expected: str) -> None:
    with pytest.raises(ValueError, match=expected):
        _mob(**fields)


def test_the_bounds_themselves_are_fine() -> None:
    for wake_range, wake, sleep in ((1, 0.25, 1), (16, 5, 60)):
        rule = {"wake_range_blocks": wake_range, "wake_seconds": wake, "sleep_after_seconds": sleep}
        assert _mob(idle="lurk", lurk=rule).lurk is not None
