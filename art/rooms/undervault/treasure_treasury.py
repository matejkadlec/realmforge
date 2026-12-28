"""The catacombs' treasury (chapter 2, Part 7; RLM-750): where the Gatewrights laid the ones who carried the
forge-stock down, with what they had made.

A grave, not a hoard. A crypt of three aisles: a worn path between four sarcophagi leads from the doorway to the
founder's statue, whose raised signet still shines on the chest of honour at its feet. The low aisles on both sides hold
the wall tombs, with a few pots, candles and forge tools set down in order. Over every arch stands a sign of the
Gatewrights' blocky script. The crystals in the corners, which once steered light from hall to hall, are dull.
"""

from __future__ import annotations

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
    dome,
    low,
    path,
    ring,
    shaped,
    tiles,
)

VAULTSTONE = "realmforge:vaultstone"
BRICKS = "realmforge:vaultstone_bricks"
SILTSTONE = "realmforge:siltstone"
MOTTLESTONE = "realmforge:mottlestone"
CORESLATE = "realmforge:coreslate"
GLOW = "minecraft:ochre_froglight"
LANTERN = "minecraft:soul_lantern[hanging=false]"
HANGING = "minecraft:soul_lantern[hanging=true]"

FLOOR = 2
MIDDLE = 12
BAYS = (8, 12, 16, 20)
"""The middle of each bay of the aisles, from the apse to the doorway."""
SPRINGING = 10

# The script over the arches, three by three to a sign, west side then east side.
SCRIPT = [
    ["k k", "kkk", "k  "],
    ["kkk", "  k", "kk "],
    ["k k", " k ", "kkk"],
    ["kk ", "k k", " kk"],
    ["kkk", "k k", "k k"],
    [" kk", "kk ", "  k"],
    ["k  ", "kkk", "k k"],
    ["kkk", " k ", "kk "],
]

# The signs on the lids: fewer strokes, so the pale stone stays the coffin's colour.
LIDS = [
    [" k ", " kk", "k  "],
    ["k  ", " k ", "k k"],
    ["  k", "kk ", " k "],
    ["k k", " k ", "  k"],
]


def build() -> Room:
    room = Room("treasure_treasury", (25, 16, 27))
    carve(room)
    surfaces(room)
    arcades(room)
    vaults(room)
    apse(room)
    tombs(room)
    aisles(room)
    nave_lights(room)
    crystals(room)
    room.doorway("south", FLOOR)
    room.marker("exit", (15, FLOOR, 21))
    room.camera("path", (12.5, FLOOR + 1.62, 20.5), (12.5, 5.5, 3))
    room.camera("honour", (12.5, FLOOR + 1.62, 9.5), (12.5, 6.5, 3))
    room.camera("aisle-west", (5.0, FLOOR + 1.62, 21.0), (3.2, 3.2, 8))
    room.camera("aisle-east", (20.0, FLOOR + 1.62, 7.5), (21.8, 3.2, 20))
    room.camera("tomb", (12.5, FLOOR + 1.62, 19.5), (8.2, 2.6, 15.5))
    room.camera("entrance", (12.5, FLOOR + 1.62, 8.5), (12.5, 5, 24))
    room.camera("script", (15.0, FLOOR + 1.62, 14.5), (6, 7.5, 12.5))
    room.camera("crystal", (11.5, FLOOR + 1.62, 11.5), (7.5, 4, 8.5))
    room.cut = 7
    return room


def carve(room: Room) -> None:
    room.carve(box((7, FLOOR, 6), (17, 14, 22)))
    for x0, x1 in ((2, 5), (19, 22)):
        room.carve(box((x0, FLOOR, 7), (x1, 6, 21)))
    room.carve(box((10, FLOOR, 23), (14, 6, 25)))


def surfaces(room: Room) -> None:
    room.skin("wall", Mix(BRICKS, (VAULTSTONE, low(FLOOR, 3) * 0.8), seed=5))
    # The floor: tiles between borders, worn down where people walked in and out.
    slabs = tiles(["ssm", "sms", "mss"], {"s": SILTSTONE, "m": MOTTLESTONE})
    worn = path([(12, 26), (12, 14), (12, 8)], 2.6) * 0.75
    room.skin("floor", Mix(slabs, ("minecraft:cobbled_deepslate", worn), seed=9, grain=1.6))
    room.fill(ring((7, FLOOR - 1, 6), (17, FLOOR - 1, 22)), CORESLATE)
    for x in (10, 14):
        room.fill(box((x, FLOOR - 1, 7), (x, FLOOR - 1, 21)), CORESLATE)


def arcades(room: Room) -> None:
    """The two walls between the nave and the aisles: an arch to every bay, a column between them, a sign above."""
    for x, wall in ((6, "west"), (18, "east")):
        for z in BAYS:
            opening = barrel_vault(z + 0.5, 5, arch(1.5, 1.6), axis="x")
            room.sculpt(box((x, FLOOR, z - 1), (x, 6, z + 1)), opening, BRICK)
        for z in (6, 10, 14, 18, 22):
            room.fill(box((x, FLOOR, z), (x, 6, z)), "minecraft:polished_deepslate")
            room.put((x, FLOOR, z), "minecraft:chiseled_deepslate")
        signs = SCRIPT[:4] if wall == "west" else SCRIPT[4:]
        for z, sign in zip(BAYS, signs, strict=True):
            inscribe(room, sign, wall, (x, 9, z + 1 if wall == "west" else z - 1))

    # Three more over the way out.
    for index, sign in enumerate((SCRIPT[2], SCRIPT[5], SCRIPT[0])):
        inscribe(room, sign, "south", (17 - 4 * index, 11, 23))


def inscribe(room: Room, sign: list[str], wall: str, at: tuple[int, int, int]) -> None:
    """A sign of the script, dark stone let into the pale wall."""
    room.hang(Picture.drawn(sign, {"k": TILE.full}), wall, at)


def vaults(room: Room) -> None:
    web = shaped("minecraft:deepslate_tiles", TILE)
    nave = barrel_vault(MIDDLE + 0.5, SPRINGING, arch(5.5, 4.6))
    room.sculpt(box((7, SPRINGING, 6), (17, 15, 22)), nave, web, only="air", carve=False)
    room.fill({c for c in box((7, 14, 6), (17, 15, 22)) if c in room.rock}, "minecraft:deepslate_tiles")
    rib = barrel_vault(MIDDLE + 0.5, SPRINGING - 1, arch(5.5, 4.6))
    for z in (6, 10, 14, 18, 22):
        room.sculpt(box((7, SPRINGING - 1, z), (17, 14, z)), rib, shaped(BRICKS, POLISHED), carve=False)
    for middle, x0, x1 in ((4, 2, 5), (21, 19, 22)):
        aisle = barrel_vault(middle, 5, arch(2, 1.7))
        room.sculpt(box((x0, 5, 7), (x1, 6, 21)), aisle, BRICK, carve=False)
    entry = barrel_vault(MIDDLE + 0.5, 4.6, arch(2.5, 2.2))
    room.sculpt(box((10, 4, 23), (14, 6, 25)), entry, BRICK, carve=False)
    archway(room, (MIDDLE + 0.5, 0), FLOOR, "z", 2.5, 4.6, arch(2.5, 2.2), 1, (23, 23), BRICK)


def apse(room: Room) -> None:
    """The place of honour: two steps up, under a half dome, the founder and the chest at his feet."""
    centre = (MIDDLE + 0.5, 6.5)
    space = {
        (x, y, z)
        for x, y, z in box((7, FLOOR, 1), (17, 13, 5))
        if (x + 0.5 - centre[0]) ** 2 + (z + 0.5 - centre[1]) ** 2 < 5.1**2
    }
    room.carve(space)
    room.skin("wall", BRICKS, touched=False)
    room.sculpt(
        {c for c in space if c[1] >= 8},
        dome(centre, 5.3, 8, 5),
        shaped("minecraft:deepslate_tiles", TILE),
        carve=False,
    )
    room.fill({c for c in space if c[1] <= FLOOR + 1}, "minecraft:polished_deepslate")
    for z, y in ((6, FLOOR + 1), (7, FLOOR)):
        for x in range(8, 17):
            room.put((x, y, z), BRICK.stair("north"))
            if y > FLOOR:
                room.put((x, FLOOR, z), BRICK.full)
    top = FLOOR + 2
    # The founder, a Gatewright with a signet raised to the light.
    stone, stairs = "minecraft:stone_bricks", "minecraft:stone_brick_stairs"
    room.fill(box((11, top, 2), (13, top, 3)), "minecraft:chiseled_deepslate")
    for x, towards in ((11, "east"), (13, "west")):
        room.put((x, top + 1, 3), "minecraft:polished_andesite_stairs[facing=north,half=bottom]")
        room.put((x, top + 2, 3), f"{stairs}[facing={towards},half=bottom]")
        room.put((x, top + 4, 3), f"{stairs}[facing={towards},half=top]")
    room.fill(box((11, top, 1), (13, 12, 1)), BRICKS)
    room.fill(box((11, top + 1, 2), (13, top + 5, 2)), stone)
    room.fill(box((12, top + 2, 3), (12, top + 5, 3)), stone)
    room.put((12, top + 4, 3), "minecraft:chiseled_stone_bricks")
    room.put((11, top + 5, 3), f"{stairs}[facing=east,half=bottom]")
    room.put((13, top + 5, 3), stone)
    room.put((12, top + 6, 2), stone)
    room.put((12, top + 6, 3), "minecraft:smooth_stone")
    room.put((12, top + 7, 3), f"{stairs}[facing=north,half=bottom]")
    room.put((13, top + 6, 3), "minecraft:stone_brick_wall")
    room.put((13, top + 7, 3), GLOW)
    room.put((12, top + 6, 4), "minecraft:stone_button[face=wall,facing=south,powered=false]")
    # The chest of honour on its own step.
    room.put((12, top, 5), "minecraft:gilded_blackstone")
    for x, side in ((11, "east"), (13, "west")):
        room.put((x, top, 5), BRICK.stair(side))
    room.marker("reward", (12, top + 1, 5))
    for x in (9, 15):
        room.put((x, top, 5), "minecraft:deepslate_brick_wall")
        room.put((x, top + 1, 5), LANTERN)
    for x in (9, 15):
        room.marker("chest", (x, top, 3))


def sarcophagus(room: Room, a: tuple[int, int], b: tuple[int, int], sign: list[str]) -> None:
    """A stone coffin over the cells from ``a`` to ``b`` (x, z), its head to the north under a raised stone, a sign of
    the script let into its lid."""
    (x0, z0), (x1, z1) = a, b
    for x in range(x0, x1 + 1):
        room.put((x, FLOOR, z0), "minecraft:chiseled_tuff_bricks")
        room.put((x, FLOOR + 1, z0), "minecraft:polished_tuff_stairs[facing=north,half=bottom]")
        for z in range(z0 + 1, z1 + 1):
            row = sign[(z - z0 - 1) % len(sign)]
            stroke = row[(x - x0) % len(row)] == "k"
            room.put((x, FLOOR, z), "minecraft:deepslate_tiles" if stroke else "minecraft:polished_tuff")


def tombs(room: Room) -> None:
    """The four great sarcophagi beside the path, two and two, their heads towards the founder; between the two of a
    side stand the candles and the pots of those who buried them."""
    for x, signs, outer, inner in ((7, LIDS[:2], 7, 8), (15, LIDS[2:], 17, 16)):
        for z, sign in zip((10, 15), signs, strict=True):
            sarcophagus(room, (x, z), (x + 2, z + 3), sign)
        room.pot((outer, FLOOR, 14), "east" if outer == 7 else "west", "friend", "brewer")
        room.put((inner, FLOOR, 14), "minecraft:candle[candles=4,lit=true]")


def aisles(room: Room) -> None:
    """To every bay a niche in the outer wall: a chest among grave goods, or a tomb below it, turn about."""
    for side, face, inner, east in (("west", 1, 2, False), ("east", 23, 22, True)):
        for index, z in enumerate(BAYS):
            room.carve(box((face, FLOOR + 1, z - 1), (face, FLOOR + 3, z + 1)))
            for dz, towards in ((-1, "north"), (1, "south")):
                room.put((face, FLOOR + 3, z + dz), BRICK.stair(towards, "top"))
            if (index % 2 == 0) != east:
                room.marker("chest", (face, FLOOR + 1, z))
                room.pot((face, FLOOR + 1, z - 1), "east" if not east else "west", "miner", "prize")
                room.put((face, FLOOR + 1, z + 1), LANTERN)
            else:
                x0, x1 = (inner, inner + 1) if not east else (inner - 1, inner)
                sarcophagus(room, (x0, z - 1), (x1, z + 1), [row[:2] for row in LIDS[index]])
                room.skull((face, FLOOR + 1, z), 4 if not east else 12)
                room.put((face, FLOOR + 1, z - 1), "minecraft:candle[candles=2,lit=true]")
                room.put((face, FLOOR + 1, z + 1), "minecraft:candle[candles=3,lit=true]")
        x = 4 if side == "west" else 20
        for z in (10, 14, 18):
            room.put((x, 6, z), HANGING)
        # Both ends: a sign in the wall, and under the southern one what the dead worked with.
        first = 2 if side == "west" else 19
        inscribe(room, SCRIPT[1 if east else 6], "north", (first, 5, 6))
        inscribe(room, SCRIPT[3 if east else 4], "south", (first + 3, 5, 22))
        tool = "damaged_anvil[facing=east]" if side == "west" else "grindstone[face=floor,facing=east]"
        outer = 2 if side == "west" else 22
        room.put((outer, FLOOR, 21), "minecraft:" + tool)


def nave_lights(room: Room) -> None:
    """Three lanterns on long chains over the path, and two beside the way in."""
    for z in (10, 14, 18):
        top = next(y for y in range(15, FLOOR, -1) if room.open((MIDDLE, y, z)))
        room.fill(box((MIDDLE, 9, z), (MIDDLE, top, z)), "minecraft:iron_chain[axis=y]")
        room.put((MIDDLE, 8, z), HANGING)
    for x in (9, 15):
        room.put((x, FLOOR, 22), "minecraft:polished_deepslate")
        room.put((x, FLOOR + 1, 22), LANTERN)


def crystals(room: Room) -> None:
    """A dull crystal in every corner of the nave, on a foot of pale stone: clouded, with nothing left to shine."""
    core, skin, tip = (
        "minecraft:calcite",
        "minecraft:white_stained_glass",
        "minecraft:white_stained_glass_pane",
    )
    for x, z, dx, dz, height in (
        (7, 8, 1, -1, 4),
        (17, 8, -1, -1, 3),
        (7, 21, 1, -1, 3),
        (17, 21, -1, -1, 4),
    ):
        for foot in ((x, z), (x + dx, z), (x, z + dz)):
            room.put((foot[0], FLOOR, foot[1]), "minecraft:calcite")
        room.fill(box((x, FLOOR + 1, z), (x, FLOOR + height - 1, z)), core)
        room.put((x, FLOOR + height, z), skin)
        room.put((x, FLOOR + height + 1, z), tip)
        room.put((x + dx, FLOOR + 1, z), skin)
        room.put((x + dx, FLOOR + 2, z), tip)
        room.put((x, FLOOR + 1, z + dz), core)
        room.put((x, FLOOR + 2, z + dz), skin)
