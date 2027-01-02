"""A quadruped's generated animations (RLM-933, architecture 14.2), by the names the custom mobs play: ``misc.idle``,
``move.walk``, ``attack.swing`` (its bite or butt), ``attack.crouch`` and ``attack.curl`` (its casts), ``move.lunge``
(while it rushes or leaps) and ``misc.curled`` (the curl, held). Every pose is worked out from the model, its own or a
placeholder, so its feet stay on the ground and its curled legs and head lie inside its body whatever its proportions.
The bones' names are ``art/mob_models.QUADRUPED_BONES``.

Angles are degrees about the x axis as the JSON has them: a positive one turns a bone's front down (a head nods) and
what hangs down backwards (a leg steps back). GeckoLib negates x rotations as Bedrock's format does.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from realmforge_tools.art.mob_models import Box, MobModel, Triple

FRONT_LEGS = ("front_left_leg", "front_right_leg")
BACK_LEGS = ("back_left_leg", "back_right_leg")
LEGS = FRONT_LEGS + BACK_LEGS
# How far its head snaps down in a bite, in degrees, and its body forward, in model pixels.
BITE_TURN = 25
BITE_REACH = 2
# The crouch: how far the body lowers, in model pixels, and how far its front legs fold forward and its head goes down.
CROUCH_DROP = 3
CROUCH_FOLD = 45
CROUCH_HEAD = 20
CROUCH_SECONDS = 0.25
CURL_SECONDS = 0.3
# A boulder's roll: one turn forward in this time, drawn in this many steps.
ROLL_SECONDS = 0.4
ROLL_STEPS = 8
# How far a leaping hound's legs stretch, and its head lifts.
LEAP_STRETCH = 65
LEAP_HEAD = -10
# How far inside the body's faces curled legs and head lie, in model pixels: faces in one plane would flicker.
INSIDE = 0.5


@dataclass(frozen=True)
class Gait:
    """How a build walks: the seconds of two steps, how far its legs swing and its body leans to each side with them."""

    seconds: float
    swing: float
    lean: float


# A hound trots lightly, a boulder takes short heavy steps.
GAITS = {"hound": Gait(0.5, 30, 0), "boulder": Gait(0.9, 20, 2.5)}

# The head follows the mob's look in every animation that always plays (idle or walk): GeckoLib's molang queries give
# its pitch and its yaw from the body, and GeckoLib negates x and y rotations as Bedrock's format does.
LOOK = {"rotation": ["query.head_x_rotation", "query.head_y_rotation", 0]}

Channel = Iterable[float | str]


def keyframes(*frames: tuple[float, Channel]) -> dict[str, list[float | str]]:
    return {f"{time:g}" if time % 1 else f"{time:.1f}": list(value) for time, value in frames}


@dataclass(frozen=True)
class Extent:
    """How far a bone's cubes reach, seen from its side: in front of and behind the model's middle, down and up."""

    back: float
    front: float
    low: float
    high: float


def extent(cubes: list[Box], pivot: Triple, degrees: float = 0) -> Extent:
    """Where ``cubes`` reach once they have turned by ``degrees`` about ``pivot``."""
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    ahead, up = [], []
    for origin, size in cubes:
        for z in (origin[2], origin[2] + size[2]):
            for y in (origin[1], origin[1] + size[1]):
                # The model looks towards -z.
                forward, above = pivot[2] - z, y - pivot[1]
                ahead.append(forward * cos + above * sin - pivot[2])
                up.append(above * cos - forward * sin + pivot[1])
    return Extent(min(ahead), max(ahead), min(up), max(up))


def _number(value: float) -> float:
    # No -0.0 in the files.
    return round(value, 3) + 0.0


def _place(ahead: float, up: float) -> tuple[float, float, float]:
    """A bone moved ``ahead`` and ``up``, in model pixels, as the format's position."""
    return (0, _number(up), _number(-ahead))


def _nod(degrees: float) -> list[float | str]:
    """The head ``degrees`` below where the mob looks."""
    return [f"query.head_x_rotation + {degrees}", "query.head_y_rotation", 0]


def _turned(model: MobModel, bone: str, degrees: float = 0) -> Extent:
    return extent(model.cubes[bone], model.pivots[bone], degrees)


def _idle() -> dict[str, object]:
    """It breathes: its body sinks by less than a pixel, its feet staying where they are."""
    sink = 0.4

    def frames(up: float) -> dict[str, object]:
        return {"position": keyframes((0.0, (0, 0, 0)), (1.5, _place(0, up)), (3.0, (0, 0, 0)))}

    return {
        "loop": True,
        "animation_length": 3.0,
        "bones": {"body": frames(-sink), "head": LOOK} | {leg: frames(sink) for leg in LEGS},
    }


def _walk(model: MobModel, gait: Gait) -> dict[str, object]:
    """Diagonal pairs of legs swing against each other; the body rises and sinks so the lowest foot is on the ground."""
    quarter = gait.seconds / 4

    def swing(amplitude: float) -> dict[str, object]:
        return {
            "rotation": keyframes(
                (0.0, (amplitude, 0, 0)), (2 * quarter, (-amplitude, 0, 0)), (4 * quarter, (amplitude, 0, 0))
            )
        }

    lowest = min(_turned(model, leg, turn).low for leg in LEGS for turn in (-gait.swing, gait.swing))
    stretched, passing = _place(0, -lowest), (0, 0, 0)
    body: dict[str, object] = {
        "position": keyframes(
            (0.0, stretched),
            (quarter, passing),
            (2 * quarter, stretched),
            (3 * quarter, passing),
            (4 * quarter, stretched),
        )
    }
    if gait.lean:
        body["rotation"] = keyframes(
            (0.0, (0, 0, gait.lean)), (2 * quarter, (0, 0, -gait.lean)), (4 * quarter, (0, 0, gait.lean))
        )
    return {
        "loop": True,
        "animation_length": gait.seconds,
        "bones": {
            "body": body,
            "head": LOOK,
            "front_left_leg": swing(gait.swing),
            "back_right_leg": swing(gait.swing),
            "front_right_leg": swing(-gait.swing),
            "back_left_leg": swing(-gait.swing),
        },
    }


def _bite(seconds: float) -> dict[str, object]:
    snap = round(seconds * 0.4, 4)
    return {
        "animation_length": seconds,
        "bones": {
            "body": {
                "position": keyframes((0.0, (0, 0, 0)), (snap, _place(BITE_REACH, 0)), (seconds, (0, 0, 0)))
            },
            "head": {"rotation": keyframes((0.0, _nod(0)), (snap, _nod(BITE_TURN)), (seconds, _nod(0)))},
        },
    }


@dataclass(frozen=True)
class Pose:
    """One bone's place in a held pose: turned by ``degrees``, then moved."""

    degrees: float = 0
    position: tuple[float, float, float] = (0, 0, 0)

    def held(self) -> dict[str, object]:
        return {"rotation": [self.degrees, 0, 0], "position": list(self.position)}


def _taken(poses: dict[str, Pose], seconds: float, head: list[float | str]) -> dict[str, object]:
    """A cast's pose: taken in ``seconds`` and held for the rest of the cast (``CustomMob`` plays it so). The head goes
    from where the mob looks to ``head``."""
    bones = {
        bone: {
            "rotation": keyframes((0.0, (0, 0, 0)), (seconds, (pose.degrees, 0, 0))),
            "position": keyframes((0.0, (0, 0, 0)), (seconds, pose.position)),
        }
        for bone, pose in poses.items()
    }
    bones["head"]["rotation"] = keyframes((0.0, _nod(0)), (seconds, head))
    return {"loop": "hold_on_last_frame", "animation_length": seconds, "bones": bones}


def _crouched(model: MobModel) -> dict[str, Pose]:
    """The body lowered, the front legs folded forward and every foot still on the ground, up into the body where the
    leg is too short to fold so far."""
    poses = {"body": Pose(0, _place(0, -CROUCH_DROP)), "head": Pose(CROUCH_HEAD)}
    for leg in LEGS:
        fold = -CROUCH_FOLD if leg in FRONT_LEGS else 0
        poses[leg] = Pose(fold, _place(0, max(0, CROUCH_DROP - _turned(model, leg, fold).low)))
    return poses


def _curled(model: MobModel) -> dict[str, Pose]:
    """The body on the ground, its legs folded flat into it, towards each other, and its head turned under and into
    it."""
    body = _turned(model, "body")
    floor = body.low + INSIDE

    def within(bone: str, degrees: float, front: float) -> Pose:
        """``bone`` turned and moved up to the body's floor, no farther ahead than ``front`` nor out of its back."""
        reach = _turned(model, bone, degrees)
        ahead = min(0, front - reach.front)
        ahead += max(0, body.back + INSIDE - reach.back - ahead)
        return Pose(degrees, _place(ahead, floor - reach.low))

    poses = {
        "body": Pose(0, _place(0, -body.low)),
        "head": within("head", 180, body.front - 2 * INSIDE),
    }
    for leg in LEGS:
        poses[leg] = within(leg, 90 if leg in FRONT_LEGS else -90, body.front - INSIDE)
    return poses


def _leap() -> dict[str, object]:
    """A hound in the air: its front legs stretched forward, its back legs back."""
    poses = {"body": Pose(), "head": Pose(LEAP_HEAD)}
    poses |= {leg: Pose(-LEAP_STRETCH if leg in FRONT_LEGS else LEAP_STRETCH) for leg in LEGS}
    return _still(poses)


def _roll(model: MobModel) -> dict[str, object]:
    """A boulder rolling: curled up, turning forward about its body's pivot, its lowest edge on the ground."""
    bones = {bone: pose.held() for bone, pose in _curled(model).items()}
    steps = [(step / ROLL_STEPS * ROLL_SECONDS, step / ROLL_STEPS * 360) for step in range(ROLL_STEPS + 1)]
    bones["body"] = {
        "rotation": keyframes((0.0, (0, 0, 0)), (ROLL_SECONDS, (360, 0, 0))),
        "position": keyframes(
            *((round(time, 4), _place(0, -_turned(model, "body", turn).low)) for time, turn in steps)
        ),
    }
    return {"loop": True, "animation_length": ROLL_SECONDS, "bones": bones}


def _still(poses: dict[str, Pose]) -> dict[str, object]:
    return {
        "loop": True,
        "animation_length": 1.0,
        "bones": {bone: pose.held() for bone, pose in poses.items()},
    }


def animations(model: MobModel, build: str, swing_seconds: float) -> dict[str, object]:
    """The seven animations of a quadruped with ``model``, moving as its ``build`` does, its bite ``swing_seconds``
    long."""
    curled = _curled(model)
    return {
        "format_version": "1.8.0",
        "animations": {
            "misc.idle": _idle(),
            "move.walk": _walk(model, GAITS[build]),
            "attack.swing": _bite(swing_seconds),
            "attack.crouch": _taken(_crouched(model), CROUCH_SECONDS, _nod(CROUCH_HEAD)),
            "attack.curl": _taken(curled, CURL_SECONDS, [curled["head"].degrees, 0, 0]),
            "move.lunge": _roll(model) if build == "boulder" else _leap(),
            "misc.curled": _still(curled),
        },
    }
