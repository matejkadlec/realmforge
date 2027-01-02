"""The stone arena of Undervault, where whoever wants the realm's seal proves their strength: the catacombs' stones with
the Gatewrights' own bricks around them.

Matěj's answer (RLM-1016, question 2: A): Gatewright Bricks take the place of the smooth deepslate in the walls' bands
and door frames, the floors' borders and the piers, so the place belongs to the same country and is plainly built by
the people who built the gates. Everything else is the catacombs', the soul fire and the stone screens too.
"""

from __future__ import annotations

from dataclasses import replace

from realmforge_tools.rooms.kit import BRICK, load, shaped

CATACOMBS = load("catacombs/_look").LOOK
GATEWRIGHT = "realmforge:gatewright_bricks[generated=false,look=stone]"

LOOK = replace(
    CATACOMBS,
    name="stone_arena",
    wall_trim=GATEWRIGHT,
    floor_border=GATEWRIGHT,
    pillar=shaped(GATEWRIGHT, BRICK),
)
