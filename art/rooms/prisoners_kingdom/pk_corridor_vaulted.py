"""Prisoner's Kingdom: the vaulted corridor of the Old Gaol. The middle beam has let go on one side, and nobody took
down the chain or what sat under it."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, box, hanging_chain, load

NAME = "pk_corridor_vaulted"
LOOK = load("prisoners_kingdom/_look").LOOK
THINGS = load("prisoners_kingdom/_things")
TEMPLATE = load("templates/corridor_vaulted")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME)
    room.content(pools=[], tags=["hallway", "straight"])
    broken_beam(room)
    spots = room.spots
    room.pot(spots["west_first"].pos, "east", "danger", "skull")
    x, y, z = spots["east_last"].pos
    room.skull((x, y, z), 11)
    hanging_chain(room, (x, y + 1, z))
    room.barrel("east_corner")
    return room


def broken_beam(room: Room) -> None:
    """The rib in the middle ends in the air: its western foot is gone, the vault shows, and the piece lies below."""
    room.copy(box((1, 1, 5), (2, 5, 5)), (1, 1, 5), (1, 1, 6))
    room.put((3, 5, 6), "minecraft:dark_oak_stairs[facing=east,half=top]")
    THINGS.timber(room, (1, 1, 7), "z", 2)
    room.put((1, 1, 6), "minecraft:brick_slab[type=bottom]")
