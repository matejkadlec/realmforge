"""The room kit's sample (RLM-781): one small hall that uses every part of the kit once, for its tests, for the
game's own check of the block states, and as the first thing to copy from. No dungeon uses it.

A nave under a rib vault with a pointed profile, a dais five steps up at its north end, a picture of a mountain in the
wall above the dais, two niches a side, and a floor worn down the middle where people walked.
"""

from __future__ import annotations

from realmforge_tools.rooms.kit import (
    BRICK,
    POLISHED,
    TILE,
    Ink,
    Mix,
    Picture,
    Room,
    arch,
    archway,
    box,
    column,
    groin_vault,
    hanging_lantern,
    low,
    niche,
    path,
    ribs,
    ring,
    shaped,
    skirt,
    stairway,
    tiles,
)

VAULTSTONE = "realmforge:vaultstone"
BRICKS = "realmforge:vaultstone_bricks"
FLOOR = 2
"""The height of a player's feet on the hall's floor."""
SPRINGING = 7

PICTURE = [
    "  ooooo  ",
    " ooWWWoo ",
    "ooWnnnWoo",
    "oWsnnnnWo",
    "oWnnmnnWo",
    "oWnmmmnWo",
    "oWmmMmmWo",
    "oWMMMMMWo",
]
"""A mountain under a star, in a frame that stands out of the wall."""
INKS = {
    "o": "minecraft:deepslate_tiles",
    "W": Ink("minecraft:polished_deepslate", -1),
    "n": Ink("minecraft:blue_terracotta", 1),
    "s": Ink("minecraft:ochre_froglight", 1),
    "m": Ink("minecraft:light_gray_terracotta", 1),
    "M": Ink("minecraft:brown_terracotta", 1),
}


def build() -> Room:
    room = Room("kit_sample", (17, 15, 25))
    room.carve(box((2, FLOOR, 2), (14, 12, 22)))
    room.carve(box((7, FLOOR, 23), (9, FLOOR + 2, 23)))

    # The vault: three bays, pointed both ways, with ribs on the groins.
    bays = [(8.5, 5.5), (8.5, 12.5), (8.5, 19.5)]
    for x, z in bays:
        cells = box((2, SPRINGING, int(z - 3.5)), (14, 12, int(z + 3)))
        vault = groin_vault((x, z), SPRINGING, arch(6.5, 5, "pointed"), arch(3.5, 5, "pointed"))
        groin = ribs(vault, lambda px, pz, x=x, z=z: abs(abs(px - x) / 6.5 - abs(pz - z) / 3.5) < 0.16, 0.6)
        room.sculpt(cells, groin, POLISHED, carve=False)
        room.sculpt(cells, vault, shaped("minecraft:deepslate_tiles", TILE), only="rock", carve=False)
        room.sculpt(cells, vault, shaped("minecraft:deepslate_tiles", TILE), only="air", carve=False)

    # The surfaces: bricks on a plain base, damp near the floor; a border and worn tiles down the middle.
    walls = Mix(BRICKS, (VAULTSTONE, low(FLOOR, 5) * 0.8), seed=1)
    room.skin("wall", VAULTSTONE, box((0, FLOOR, 0), (16, FLOOR, 24)))
    room.skin("wall", walls)
    pattern = tiles(["ss", "sm"], {"s": "realmforge:siltstone", "m": "realmforge:mottlestone"})
    worn = path([(8, 24), (8, 9)], 2.5) * 0.7
    room.fill(ring((2, FLOOR - 1, 2), (14, FLOOR - 1, 22)), "realmforge:coreslate")
    room.skin("floor", Mix(pattern, ("minecraft:cobbled_deepslate", worn), seed=2, grain=1.5))

    # The dais, with a flight of steps in its middle and a wall to each side of them.
    room.fill(box((2, FLOOR, 2), (14, FLOOR + 2, 5)), "minecraft:polished_deepslate")
    stairway(room, (8, FLOOR, 8), "north", 3, 5, BRICK)
    for x in (2, 3, 13, 14):
        room.put((x, FLOOR + 3, 5), "minecraft:deepslate_brick_wall")
    for x in (3, 13):
        room.put((x, FLOOR + 4, 5), "minecraft:soul_lantern[hanging=false]")
        room.put((x, FLOOR, 6), "minecraft:soul_lantern[hanging=false]")
    for x in (5, 11):
        for z in range(6, 9):
            room.put((x, FLOOR, z), "minecraft:deepslate_bricks")
            room.put((x, FLOOR + 1, z), "minecraft:deepslate_brick_wall")

    # Columns under the vault's feet, niches between them, an arch round the doorway, the picture over the dais.
    for z in (9, 16):
        for x in (2, 14):
            column(room, (x, z, x, z), FLOOR, SPRINGING - 1, "minecraft:polished_deepslate", BRICK)
    for side, x in (("west", 1), ("east", 15)):
        for z in (12, 19):
            for _, y, inner in niche(room, (x, FLOOR, z), side, 3, 3):
                if inner == z:
                    room.put((x, y, inner), "minecraft:soul_lantern[hanging=false]")
    archway(room, (8.5, 0), FLOOR, "z", 1.5, FLOOR + 2, arch(1.5, 1), 1, (22, 22), BRICK)
    room.hang(Picture.drawn(PICTURE, INKS), "north", (4, FLOOR + 10, 1))

    # A plinth with a light on it, seen from the doorway, and lanterns under the crowns of the vault.
    room.put((8, FLOOR + 3, 3), "minecraft:chiseled_deepslate")
    skirt(room, (8, 3, 8, 3), FLOOR + 3, BRICK)
    room.put((8, FLOOR + 4, 3), "minecraft:soul_lantern[hanging=false]")
    for _, z in bays:
        top = next(y for y in range(12, FLOOR, -1) if room.open((8, y, int(z))))
        hanging_lantern(
            room, (8, top - 1, int(z)), "minecraft:soul_lantern", holder="minecraft:polished_deepslate"
        )

    # Lanterns on the capitals and on both sides of the way in.
    for x, z in ((3, 9), (13, 9), (3, 16), (13, 16)):
        if room.open((x, SPRINGING, z)):
            room.put((x, SPRINGING, z), "minecraft:soul_lantern[hanging=false]")
    for x in (6, 10):
        room.put((x, FLOOR, 21), "minecraft:soul_lantern[hanging=false]")

    room.doorway("south", FLOOR)
    room.marker("chest", (12, FLOOR + 3, 3))
    room.camera("picture", (8.5, FLOOR + 4.6, 9.5), (8.5, FLOOR + 6.5, 1.5))
    return room
