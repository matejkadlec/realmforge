"""The seal chamber (chapter 2, Parts 9 and 10; RLM-750): the end of the stone arena, where Astone is fought.

What it tells, in the order a player meets it:

- a low vestibule, then a balcony over a great vaulted hall: the Gatewrights' pride, and the altar in the way down;
- straight ahead the shut seal gate with the signet's mark glowing at its heart, and grown out of the stone of its
  frame the Stonebound's face, eyes closed, tired and dignified;
- on the side walls the First Forging in four pictures, clockwise from the doorway (``_first_forging.py``);
- cracks that start at the face and run through the walls, the vault and the floor: his tiredness, made visible;
- the arena itself, wide and clear, with broken pillars as the only cover.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from realmforge_tools.rooms.kit import (
    BRICK,
    POLISHED,
    TILE,
    Mix,
    Picture,
    Room,
    arch,
    archway,
    barrel_vault,
    box,
    crack,
    low,
    niche,
    rings,
    shaped,
    skirt,
    speck,
    stairway,
    tiles,
)

sys.path.insert(0, str(Path(__file__).parent))
import _first_forging

VAULTSTONE = "realmforge:vaultstone"
BRICKS = "realmforge:vaultstone_bricks"
SILTSTONE = "realmforge:siltstone"
MOTTLESTONE = "realmforge:mottlestone"
CORESLATE = "realmforge:coreslate"
GATEWRIGHT = "realmforge:gatewright_bricks[generated=false,look=stone]"
GLOW = "minecraft:ochre_froglight"
LANTERN = "minecraft:soul_lantern[hanging=false]"

ARENA = 2
"""A player's feet on the arena floor, and on the balcony and in the doorway."""
BALCONY = 5
WEST, EAST, NORTH, SOUTH = 3, 41, 3, 35
"""The hall's open cells, from wall to wall."""
BOSS = (22, ARENA, 18)
ALTAR = (22, BALCONY, 34)
SPRINGING = 14
RISE = 8.5
MIDDLE = 22.5

PAINT = {
    "s": "minecraft:prismarine_bricks",
    "y": "minecraft:yellow_terracotta",
    "g": "minecraft:green_terracotta",
    "G": "minecraft:lime_terracotta",
    "n": "minecraft:black_terracotta",
    "t": "minecraft:terracotta",
    "d": "minecraft:brown_terracotta",
    "Y": GLOW,
    "W": "minecraft:white_terracotta",
    "w": "minecraft:white_terracotta",
    "r": "minecraft:red_terracotta",
    "R": "minecraft:red_terracotta",
    "o": "minecraft:orange_terracotta",
    "m": "minecraft:light_gray_terracotta",
}

MARK = [
    "  yyy  ",
    " y   y ",
    "y yyy y",
    "y y y y",
    "y y y y",
    " y   y ",
    "  yyy  ",
]
"""The signet's mark: a gate in a ring, as the signet pressed it into the Void."""


def build() -> Room:
    room = Room("boss_seal_chamber", (45, 24, 45))
    carve(room)
    surfaces(room)
    vault(room)
    walls(room)
    gate(room)
    face(room)
    balcony(room)
    floor(room)
    pillars(room)
    ends(room)
    cracks(room)
    room.doorway("south", BALCONY)
    room.marker("boss", BOSS)
    room.marker("altar", ALTAR)
    room.marker("exit", (26, BALCONY, 41))
    cameras(room)
    room.cut = 9
    return room


def carve(room: Room) -> None:
    room.carve(box((WEST, ARENA, NORTH), (EAST, 22, SOUTH)))
    # The vestibule, and the doorway's way in.
    room.carve(box((16, BALCONY, SOUTH + 1), (28, 12, 42)))
    room.carve(box((21, BALCONY, 43), (23, BALCONY + 2, 43)))


def surfaces(room: Room) -> None:
    damp = Mix(BRICKS, (VAULTSTONE, low(ARENA, 4) * 0.7), seed=11)
    room.skin("wall", damp)


def vault(room: Room) -> None:
    """A barrel vault from wall to wall, dark between pale ribs, and a lower one over the vestibule."""
    hall = barrel_vault(MIDDLE, SPRINGING, arch(19.5, RISE))
    web = shaped("minecraft:deepslate_tiles", TILE)
    cells = box((WEST, SPRINGING, NORTH), (EAST, 23, SOUTH))
    room.sculpt(cells, hall, web, only="air", carve=False)
    room.fill(
        {c for c in cells if hall(c[0] + 0.5, c[1] + 0.5, c[2] + 0.5)}, "minecraft:deepslate_tiles", "rock"
    )
    lower = barrel_vault(MIDDLE, SPRINGING - 1, arch(19.5, RISE))
    for z in (3, 4, 11, 18, 25, 32, 33):
        room.sculpt(
            box((WEST, SPRINGING - 1, z), (EAST, 22, z)), lower, shaped(BRICKS, POLISHED), carve=False
        )
    entry = barrel_vault(MIDDLE, 9, arch(6.5, 3.4))
    room.sculpt(box((16, 9, SOUTH + 1), (28, 12, 42)), entry, web, carve=False)


def walls(room: Room) -> None:
    """Pilasters, a stone bench along the foot, and the four pictures between them."""
    for side, x in (("west", WEST), ("east", EAST)):
        for z in (3, 4, 18, 32, 33):
            room.fill(box((x, ARENA, z), (x, SPRINGING - 1, z)), "minecraft:polished_deepslate")
        for z in range(NORTH, SOUTH + 1):
            if room.open((x, ARENA, z)):
                room.put((x, ARENA, z), BRICK.stair(side))
            if room.open((x, SPRINGING, z)):
                room.put((x, SPRINGING, z), BRICK.stair(side, "top"))
        # Lanterns on the bench light the pictures from below.
        for z in (5, 17, 19, 31):
            room.put((x, ARENA, z), "minecraft:polished_deepslate")
            room.put((x, ARENA + 1, z), LANTERN)
    first = [Picture.drawn(rows, PAINT, depth=1) for rows in (_first_forging.RAISING, _first_forging.SETTING)]
    last = [
        Picture.drawn(rows, PAINT, depth=1) for rows in (_first_forging.PRESSING, _first_forging.CARRYING)
    ]
    room.hang(first[0], "west", (2, 13, 31))
    room.hang(first[1], "west", (2, 13, 17))
    room.hang(last[0], "east", (42, 13, 5))
    room.hang(last[1], "east", (42, 13, 19))


def gate(room: Room) -> None:
    """The seal gate: a frame of Gatewright Bricks two blocks deep, its leaves shut, the mark at their heart."""
    for z in (3, 4):
        archway(room, (MIDDLE, 0), ARENA, "z", 4.5, 8, arch(4.5, 3.5), 2, (z, z), shaped(GATEWRIGHT, BRICK))
    leaves = barrel_vault(MIDDLE, 8, arch(4.5, 3.5))
    for x, y, z in box((18, ARENA, 2), (26, 11, 2)):
        if not leaves(x + 0.5, y + 0.5, z + 0.5):
            seam = x == 22
            room.put((x, y, z), "minecraft:deepslate_tiles" if seam else "minecraft:polished_deepslate")
    room.hang(Picture.drawn(MARK, {"y": GLOW}), "north", (19, 8, 2))


# The face, from the top row down, each row from the middle outwards; the other half mirrors it. The digit is how far a
# block stands out of the wall, the letter what it is: skin, light skin, shadow, black, and the frame's own dark stone,
# which is his hood and his beard.
FACE = [
    "2b 2b 2b 2b 2b 2b .. ..",
    "2s 2s 2s 2s 2s 2b 2b ..",
    "2s 2s 2s 2s 2s 3b 2b 2b",
    "2s 3l 3l 2s 2s 3b 2b 2b",
    "3s 1d 1d 3l 3l 3b 2b 2b",
    "3s 1d 2l 2l 1d 3b 2b 2b",
    "3s 2s 1k 1k 2s 3b 2b 2b",
    "4s 2s 2l 2l 1k 3b 2b 2b",
    "4l 3s 2s 2s 2s 3b 2b ..",
    "3p 4p 4p 3p 2b 3b 2b ..",
    "2k 2k 4p 4p 3p 3b 2b ..",
    "3p 3b 4p 3b 4p 3b .. ..",
    "3p 3b 4p .. .. .. .. ..",
]
SKIN = {
    "s": "minecraft:stone",
    "l": "minecraft:smooth_stone",
    "d": "minecraft:deepslate",
    "k": "minecraft:black_concrete",
    "b": GATEWRIGHT,
    "p": "minecraft:polished_deepslate",
}


def face(room: Room) -> None:
    for row, line in enumerate(FACE):
        for column, cell in enumerate(line.split()):
            if cell == "..":
                continue
            for x in {22 - column, 22 + column}:
                for z in range(1, NORTH + 2):
                    room.put((x, 22 - row, z), SKIN[cell[1]] if z <= int(cell[0]) else "minecraft:air")
    # The crack across his forehead, where all the others start.
    for x, y in ((25, 22), (25, 21), (24, 21), (24, 20), (24, 19), (25, 19)):
        room.put((x, y, max(z for z in range(NORTH + 2) if not room.open((x, y, z)))), "minecraft:air")

    room.out_of_reach(box((14, 10, 1), (30, 23, 4)), "his brows, his beard and the frame of the gate")
    # Two lanterns before the hood, to see him by.
    for x in (17, 27):
        for y in range(20, 23):
            if room.open((x, y, 5)):
                room.put((x, y, 5), "minecraft:iron_chain[axis=y]")
        room.put((x, 19, 5), "minecraft:soul_lantern[hanging=true]")


def ends(room: Room) -> None:
    """The end walls: a founder's statue in its niche on one side of the gate, its fallen twin on the other, and blind
    arches in the wall the player comes from."""
    for x in (9, 35):
        room.carve(box((x - 2, ARENA, 2), (x + 2, 11, 2)))
        archway(room, (x + 0.5, 0), ARENA, "z", 2.5, 8, arch(2.5, 3), 1, (3, 3), BRICK)
        archway(room, (x + 0.5, 0), ARENA, "z", 2.5, 8, arch(2.5, 3), 1, (2, 2), BRICK)
        room.fill(
            {c for c in box((x - 2, ARENA, 1), (x + 2, 11, 1)) if room.open((c[0], c[1], 2))}, TILE.full
        )
        room.fill(box((x - 1, ARENA, 2), (x + 1, ARENA, 3)), "minecraft:polished_deepslate")
        skirt(room, (x - 1, 2, x + 1, 3), ARENA, BRICK)
        crown = next(y for y in range(9, 16) if room.open((x, y, 3)) and not room.open((x, y - 1, 3)))
        room.put((x, crown, 3), LANTERN)
    founder(room, 9)
    # Only the boots of the other one still stand; the rest lies before it.
    for x in (34, 36):
        room.put((x, ARENA + 1, 3), "minecraft:polished_andesite")
    for pos, state in {
        (33, ARENA, 6): "minecraft:stone_brick_stairs[facing=west,half=bottom]",
        (34, ARENA, 6): "minecraft:stone_bricks",
        (35, ARENA, 6): "minecraft:cracked_stone_bricks",
        (36, ARENA, 6): "minecraft:stone_brick_slab[type=bottom]",
        (35, ARENA, 7): "minecraft:stone_brick_slab[type=bottom]",
        (38, ARENA, 7): "minecraft:chiseled_stone_bricks",
        (37, ARENA, 5): "minecraft:cobblestone_slab[type=bottom]",
        (32, ARENA, 5): LANTERN,
    }.items():
        room.put(pos, state)
    for x in (6, 10, 34, 38):
        niche(room, (x, ARENA + 1, SOUTH + 1), "south", 3, 7, 1, BRICK)
        room.put((x, ARENA + 1, SOUTH + 1), LANTERN)
    room.hang(Picture.drawn(MARK, {"y": "minecraft:polished_deepslate"}), "south", (25, 20, SOUTH + 1))
    # A dark band follows the vault across the wall over the way in.
    edge = [barrel_vault(MIDDLE, SPRINGING - 0.5 - i, arch(19.5, RISE)) for i in range(2)]
    for x, y, z in box((WEST, SPRINGING, SOUTH + 1), (EAST, 22, SOUTH + 1)):
        if edge[1](x + 0.5, y + 0.5, z) and not edge[0](x + 0.5, y + 0.5, z) and not room.open((x, y, z)):
            room.put((x, y, z), TILE.full)


def founder(room: Room, x: int) -> None:
    """A Gatewright in a long robe who holds a signet up to the light; the boots are polished bright."""
    y = ARENA + 1
    stone, stairs = "minecraft:stone_bricks", "minecraft:stone_brick_stairs"
    for side in (-1, 1):
        room.put((x + side, y, 3), "minecraft:polished_andesite_stairs[facing=north,half=bottom]")
    room.fill(box((x - 1, y, 2), (x + 1, y + 4, 2)), stone)
    room.fill(box((x, y + 1, 3), (x, y + 4, 3)), stone)
    for side, towards in ((-1, "east"), (1, "west")):
        room.put((x + side, y + 1, 3), f"{stairs}[facing={towards},half=bottom]")
        room.put((x + side, y + 3, 3), f"{stairs}[facing={towards},half=top]")
    room.put((x, y + 3, 3), "minecraft:chiseled_stone_bricks")
    room.put((x - 1, y + 4, 3), f"{stairs}[facing=east,half=bottom]")
    room.put((x + 1, y + 4, 3), stone)
    # The hooded head, turned up to the signet in the raised hand.
    room.put((x, y + 5, 2), stone)
    room.put((x, y + 5, 3), "minecraft:smooth_stone")
    room.put((x, y + 6, 3), f"{stairs}[facing=north,half=bottom]")
    room.put((x, y + 6, 2), "minecraft:stone_brick_slab[type=bottom]")
    room.put((x + 1, y + 5, 3), "minecraft:stone_brick_wall")
    room.put((x + 1, y + 6, 3), GLOW)
    room.put((x, y + 5, 4), "minecraft:stone_button[face=wall,facing=south,powered=false]")


def balcony(room: Room) -> None:
    """The vestibule's floor reaches into the hall as a balcony with the altar at its front; the ways down lie to its
    left and right, along the south wall."""
    top = BALCONY - 1
    room.fill(box((15, ARENA, 33), (29, top, SOUTH)), "minecraft:polished_deepslate")
    room.fill(box((15, top, 33), (29, top, SOUTH)), SILTSTONE)
    room.fill(box((16, top, SOUTH + 1), (28, top, 43)), SILTSTONE)
    for side, x in (("east", 12), ("west", 32)):
        stairway(room, (x, ARENA, 34), side, 3, 3, BRICK, headroom=5)
    archway(
        room, (MIDDLE, 0), BALCONY, "z", 6.5, 9, arch(6.5, 3.4), 2, (SOUTH, SOUTH), shaped(GATEWRIGHT, BRICK)
    )
    # A low kerb, so the gate shows whole from the doorway.
    for x in range(15, 30):
        room.put((x, BALCONY, 33), "minecraft:deepslate_brick_slab[type=bottom]")
    for x in (15, 18, 26, 29):
        room.put((x, BALCONY, 33), "minecraft:polished_deepslate")
        room.put((x, BALCONY + 1, 33), LANTERN)
    for x, side in ((21, "east"), (23, "west")):
        room.put((x, BALCONY, 34), BRICK.stair(side))
    # The vestibule: posts and ribs, a lantern on a bench between them.
    lower = barrel_vault(MIDDLE, 8, arch(6.5, 3.4))
    for z in (36, 39, 42):
        room.sculpt(box((16, 8, z), (28, 12, z)), lower, shaped(BRICKS, POLISHED), carve=False)
        for x in (16, 28):
            room.fill(box((x, BALCONY, z), (x, 8, z)), "minecraft:polished_deepslate")
    for x, side in ((16, "west"), (28, "east")):
        for z in (37, 38, 40, 41):
            room.put((x, BALCONY, z), BRICK.stair(side))
        room.put((x + (1 if x == 16 else -1), BALCONY, 39), LANTERN)
    for x in (20, 24):
        room.put((x, BALCONY, 42), LANTERN)
    for x in (17, 27):
        room.put((x, 12, SOUTH), "minecraft:polished_deepslate")
        room.put((x, 13, SOUTH), LANTERN)
    room.out_of_reach(box((12, 10, SOUTH), (32, 16, SOUTH)), "the arch's own back")


def floor(room: Room) -> None:
    pattern = rings(
        (MIDDLE, 18.5),
        [
            (3.4, SILTSTONE),
            (4.4, CORESLATE),
            (8.2, MOTTLESTONE),
            (9.2, CORESLATE),
            (13.6, SILTSTONE),
            (14.6, CORESLATE),
        ],
        tiles(["ccccc", "cmmmm", "cmmmm", "cmmmm", "cmmmm"], {"c": SILTSTONE, "m": MOTTLESTONE}, (2, 3)),
    )
    room.skin("floor", pattern, box((WEST, ARENA - 1, NORTH), (EAST, ARENA - 1, SOUTH)), touched=True)
    for i in range(8):
        turn = math.radians(45 * i)
        for step in range(5, 9):
            x, z = round(22 + step * math.sin(turn)), round(18 - step * math.cos(turn))
            room.put((x, ARENA - 1, z), CORESLATE)
    for x, z in ((16, 12), (28, 12), (16, 24), (28, 24)):
        room.put((x, ARENA - 1, z), GLOW)


def pillars(room: Room) -> None:
    """Six pillars that once held the vault, broken at different heights; pieces of them lie towards the walls, and
    the heads of three still hang from it."""
    for turn, height in ((35, 4), (90, 2), (145, 3), (215, 4), (270, 3), (325, 2)):
        angle = math.radians(turn)
        x, z = round(21.5 + 11.5 * math.sin(angle)), round(17.5 - 11.5 * math.cos(angle))
        square = (x, z, x + 1, z + 1)
        room.fill(box((x, ARENA, z), (x + 1, ARENA + height - 2, z + 1)), "minecraft:polished_deepslate")
        skirt(room, square, ARENA, BRICK)
        for px in (x, x + 1):
            for pz in (z, z + 1):
                broken = speck((px, turn, pz), 5)
                y = ARENA + height - 1
                if broken < 0.35:
                    room.put((px, y, pz), "minecraft:polished_deepslate")
                elif broken < 0.75:
                    room.put((px, y, pz), "minecraft:polished_deepslate_slab[type=bottom]")
        if turn in (90, 145, 270):
            head = box((x, 16, z), (x + 1, 22, z + 1))
            for px, y, pz in head:
                if room.open((px, y, pz)) and (y > 17 or speck((px, y, pz), 9) < 0.5):
                    room.put((px, y, pz), "minecraft:polished_deepslate")
        room.put((x, ARENA + height - 1, z), "minecraft:polished_deepslate")
        room.put((x, ARENA + height, z), LANTERN)
        for step in range(1, 4):
            rx = round(x + (2 + step) * math.sin(angle) + (speck((turn, step), 1) - 0.5) * 4)
            rz = round(z - (2 + step) * math.cos(angle) + (speck((turn, step), 2) - 0.5) * 4)
            if room.open((rx, ARENA, rz)):
                room.put(
                    (rx, ARENA, rz),
                    "minecraft:cobbled_deepslate"
                    if step == 1
                    else "minecraft:cobbled_deepslate_slab[type=bottom]",
                )


def cracks(room: Room) -> None:
    """From the face down through the gate, over the floor to the pillars, up the walls and along the vault."""
    lines = [
        [(25, 3), (24, 10), (30, 17), (33, 27), (38, 31)],
        [(24, 10), (17, 14), (12, 22), (6, 24)],
        [(30, 17), (36, 14), (40, 12)],
    ]
    for seed, points in enumerate(lines):
        for x, z in crack(points, seed + 3):
            if room.open((x, ARENA, z)) and not room.open((x, ARENA - 1, z)):
                room.put((x, ARENA - 1, z), "minecraft:deepslate_tile_slab[type=bottom]")
    for seed, points in enumerate(
        [
            [(16, 18), (13, 19), (10, 15), (5, 13), (3, 9)],
            [(12, 18), (8, 19), (6, 17)],
            [(28, 16), (31, 17), (33, 13), (38, 14), (41, 11)],
            [(32, 15), (31, 10), (30, 5)],
        ]
    ):
        for x, y in crack(points, seed + 20):
            if not room.open((x, y, 2)) and room.open((x, y, 3)):
                room.put((x, y, 2), "minecraft:air")
                room.put((x, y, 1), "minecraft:blackstone")
    # Through the gate's leaf and its ring.
    for x, y in crack([(26, 11), (25, 7), (26, 4), (25, 2)], 41):
        room.put((x, y, 2), "minecraft:air")
        room.put((x, y, 1), "minecraft:blackstone")
    # Along the vault, where the dark lining fell off.
    for x, z in crack([(24, 8), (27, 11), (21, 16), (23, 24), (17, 30)], 51):
        y = next(y for y in range(12, 24) if not room.open((x, y, z)))
        room.put((x, y, z), VAULTSTONE)
    # On into the pictures beside the gate, one crack to a wall.
    for seed, (x, behind, points) in enumerate(
        [(2, 1, [(3, 12), (8, 11), (13, 13)]), (42, 43, [(3, 12), (6, 10), (8, 13)])]
    ):
        for z, y in crack(points, seed + 30):
            room.put((x, y, z), "minecraft:air")
            room.put((behind, y, z), "minecraft:blackstone")


def cameras(room: Room) -> None:
    room.camera("balcony", (22.5, BALCONY + 1.62, 36.5), (22.5, 11, 3))
    room.camera("gate", (22.5, ARENA + 1.62, 22.5), (22.5, 11, 3))
    room.camera("murals-west", (24.5, ARENA + 1.62, 18.5), (2, 8, 18.5), 90)
    room.camera("murals-east", (20.5, ARENA + 1.62, 18.5), (42, 8, 18.5), 90)
    room.camera("back", (22.5, ARENA + 1.62, 8.5), (22.5, 7, 36))
