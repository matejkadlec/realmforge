"""The catacombs: where four ways meet round the founder. He holds his signet up as he did when he sealed the gate, and
candles still burn at his feet."""

from __future__ import annotations

from realmforge_tools.rooms.kit import Room, load

NAME = "cat_crossing_statue"
LOOK = load("catacombs/_look").LOOK
THINGS = load("catacombs/_things")
TEMPLATE = load("templates/crossing_statue")


def build() -> Room:
    room = TEMPLATE.template(LOOK.for_room(NAME), NAME, figure=False)
    room.content(pools=[], tags=["hallway", "crossing"])
    spots = room.spots
    THINGS.founder(room, room.spots.pop("plinth").pos, "south", 5)
    offerings(room)
    x, y, z = spots["northeast"].pos
    THINGS.crystal(room, (x, y, z), 4)
    THINGS.shard(room, (x - 1, y, z))
    return room


def offerings(room: Room) -> None:
    """A step before the plinth for those who bring him a light."""
    for x, count in ((7, 3), (8, 4), (9, 2)):
        room.put((x, 1, 10), LOOK.trim.full)
        THINGS.candles(room, (x, 2, 10), count)
