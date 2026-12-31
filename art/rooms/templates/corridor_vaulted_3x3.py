"""The vaulted corridor with doorways three wide and high: beside ``corridor_vaulted`` it shows what the doorway's size
does to a room (RLM-814, question 3)."""

from __future__ import annotations

from dataclasses import replace

from realmforge_tools.rooms.kit import QUARTZ, Room, load, preview

NAME = "corridor_vaulted_3x3"
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    return preview(TEMPLATE.template(replace(QUARTZ, door=(3, 3)), NAME))
