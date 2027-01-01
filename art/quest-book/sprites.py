"""The items and signs on the mock-ups, 16 x 16 (RLM-991).

In the game a quest shows its item's own picture. Here everything is drawn by us, stand-ins for vanilla's and other
mods' items too: no texture of theirs is copied, recoloured or looked at.
"""

import math
from functools import cache

import dwp
from dwp import Along, Around, arc, bezier
from kit import EDGE, GOLD, LEATHER, RUBY, SAPPHIRE, STEEL, TEXTURES

BONE = dwp.ramp("#4a4236", "#8a7f68", "#c2b698", "#e6dcc0", "#fbf6e4")
WOOD = dwp.ramp("#2c1a0c", "#553417", "#7d5026", "#a87440", "#cf9f66")
STONE = dwp.ramp("#26262a", "#47474c", "#6d6c70", "#96948f", "#c2beb2")
FLESH = dwp.ramp("#1e3518", "#35592b", "#4f7d40", "#75a15c", "#a2c584")
ASH = dwp.ramp("#2c3238", "#505a60", "#788488", "#a3adac", "#cdd3cc")
COPPER = dwp.ramp("#3c160a", "#74301a", "#ac5430", "#d88254", "#f6bc90")
VIOLET = dwp.ramp("#1e0e34", "#3e1f66", "#68399c", "#9a68cc", "#d0a8f0")
TEAL = dwp.ramp("#07282c", "#125054", "#26827e", "#56b8a4", "#a8ecd0")
LEAF = dwp.ramp("#0e2410", "#1e421c", "#356528", "#5a8c3a", "#8cb65a")
PAGE = dwp.ramp("#5c4426", "#a8905e", "#d6c08c", "#f0e2b6", "#fffbe8")
MEAT = dwp.ramp("#3c160c", "#6c2c16", "#9c4a26", "#c6743e", "#eaa868")
SLIME = dwp.ramp("#1e4a1a", "#38782e", "#5ca848", "#8cd070", "#c8f4a8")
DARK = dwp.ramp("#0c0a10", "#1e1a26", "#342e40", "#50485e", "#766c86")


def part(draw, ramp, edge=EDGE, swell=0):
    return dwp.relief(16, 16, draw, ramp, edge, swell=swell, cover=0.42)


def stack(*layers):
    picture = dwp.blank(16, 16)
    for layer in layers:
        picture = dwp.paste(picture, layer)
    return picture


def dots(picture, color, *places):
    for x, y in places:
        picture[y, x] = (*dwp.rgb(color), 255)
    return picture


def texture(name):
    return dwp.load(TEXTURES / f"{name}.png")


# Chapter 1's quests


def letter():
    def page(c):
        c.polygon([(2, 3.5), (13, 2), (14, 12), (3, 13.6)], Along((3, 3), (13, 13), [0.95, 0.8, 0.6]))

    def fold(c):
        c.line([(2.6, 4), (8.4, 8.6), (13.2, 2.8)], 1, 0.3)

    def seal(c):
        c.circle(8.2, 8.8, 2.4, Around(7.4, 8, 3, [0.95, 0.6, 0.3]))

    return stack(part(page, PAGE), part(fold, PAGE, None), part(seal, GOLD, "#4a2c0c"))


def boots():
    def boot(c, x, y, tones):
        shape = [(x, y), (x + 5, y), (x + 5, y + 6), (x + 8.4, y + 7.6), (x + 8.4, y + 10.4), (x, y + 10.4)]
        c.polygon(shape, Along((x, y), (x + 8, y + 10), tones))
        c.line([(x, y + 1), (x + 5, y + 1)], 1.4, 0.98)
        c.line([(x, y + 10), (x + 8.4, y + 10)], 1, 0.05)

    hide = dwp.ramp("#3a1f0e", "#6a3c1c", "#94592c", "#be8048", "#e0ac74")
    return stack(
        part(lambda c: boot(c, 6.4, 1.6, [0.6, 0.3]), hide),
        part(lambda c: boot(c, 1.6, 3.8, [0.85, 0.55]), hide),
    )


def mirror():
    def rim(c):
        c.line([(9, 9), (3, 14)], 2.6, Along((9, 9), (3, 14), [0.8, 0.4]))
        c.circle(9.4, 6.4, 5.6, Along((5, 2), (14, 11), [0.98, 0.7, 0.35]))

    def glass(c):
        c.circle(9.4, 6.4, 3.8, Along((6, 3), (12, 10), [0.98, 0.7, 0.4]))
        c.line([(7.4, 7), (10, 3.8)], 1, 0.99)

    return stack(part(rim, GOLD), part(glass, SAPPHIRE, "#3a2208"))


def compass():
    return texture("item/wayfarers_compass_04")


def head(skin, draw_face):
    def box(c):
        c.polygon([(2.4, 4.6), (5, 2), (14, 2), (11.4, 4.6)], 0.95)
        c.polygon([(11.4, 4.6), (14, 2), (14, 11), (11.4, 13.8)], 0.3)
        c.rectangle(2.4, 4.6, 9, 9.2, Along((3, 5), (11, 13), [0.8, 0.6]))

    return draw_face(part(box, skin))


def zombie_head():
    return head(
        FLESH, lambda p: dots(p, "#10200c", (4, 8), (5, 8), (8, 8), (9, 8), (6, 11), (7, 11), (8, 11))
    )


def skull():
    return head(
        BONE,
        lambda p: dots(
            p, "#2a241a", (4, 8), (5, 8), (8, 8), (9, 8), (7, 10), *((x, 12) for x in range(4, 10))
        ),
    )


def creeper_head():
    face = (
        (4, 7),
        (5, 7),
        (8, 7),
        (9, 7),
        (4, 8),
        (5, 8),
        (8, 8),
        (9, 8),
        (6, 9),
        (7, 9),
        (5, 10),
        (6, 10),
        (7, 10),
        (8, 10),
        (5, 11),
        (8, 11),
    )
    return head(SLIME, lambda p: dots(p, "#0e2410", *face))


def cobweb():
    def web(c):
        for a, b in (((1, 1), (15, 15)), ((15, 1), (1, 15)), ((8, 0.6), (8, 15.4)), ((0.6, 8), (15.4, 8))):
            c.line([a, b], 0.9, 0.9)
        for r in (3, 6):
            k = r * 0.72
            ring = [
                (8, 8 - r),
                (8 + k, 8 - k),
                (8 + r, 8),
                (8 + k, 8 + k),
                (8, 8 + r),
                (8 - k, 8 + k),
                (8 - r, 8),
                (8 - k, 8 - k),
            ]
            c.line([*ring, ring[0]], 0.9, 0.7)

    return dwp.relief(16, 16, web, ASH[1:], cover=0.4)


def grave():
    def stone(c):
        c.polygon(
            [(3, 14), *bezier((3, 6), (3, 0.6), (13, 0.6), (13, 6)), (13, 14)],
            Along((3, 2), (13, 13), [0.95, 0.65, 0.35]),
        )

    def cross(c):
        c.line([(8, 4), (8, 11)], 1, 0.05)
        c.line([(5.6, 6.4), (10.4, 6.4)], 1, 0.05)

    def grass(c):
        c.polygon([(1, 15), (2, 12.6), (4, 13.6), (6, 12), (9, 13.6), (12, 12.2), (15, 15)], 0.7)

    return stack(part(stone, STONE), part(cross, STONE, None), part(grass, LEAF))


def tower():
    def wall(c):
        c.polygon([(4.4, 15), (5, 5), (11, 5), (11.6, 15)], Along((4, 8), (12, 8), [0.9, 0.55, 0.25]))
        c.rectangle(3.6, 2.6, 8.8, 3.2, Along((3, 3), (13, 4), [0.95, 0.4]))
        for x in (3.6, 6.9, 10.3):
            c.rectangle(x, 1, 2.1, 2.2, 0.8)

    return dots(part(wall, STONE), "#f0c060", (7, 7), (8, 7), (7, 8), (8, 8), (8, 12))


def illager():
    face = ((4, 7), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (5, 8), (8, 8))
    return dots(
        head(ASH, lambda p: dots(p, "#22262a", *face)),
        "#5c666a",
        (6, 9),
        (7, 9),
        (6, 10),
        (7, 10),
        (6, 11),
        (7, 11),
    )


def maze():
    def hedge(c):
        for line in (
            [(1.6, 1.8), (14.2, 1.8), (14.2, 14.2), (1.8, 14.2), (1.8, 5)],
            [(4.8, 11.2), (4.8, 4.9), (11.2, 4.9), (11.2, 11.2), (7.8, 11.2), (7.8, 8)],
        ):
            c.line(line, 1.9, Along((2, 2), (14, 14), [0.95, 0.4]))

    return part(hedge, LEAF)


def ominous_bottle():
    def glass(c):
        c.circle(8, 10, 4.8, Around(6.4, 8, 7, [0.95, 0.6, 0.25]))
        c.rectangle(6.4, 3, 3.2, 4, 0.7)

    def cork(c):
        c.rectangle(6.2, 1.2, 3.6, 2.4, 0.7)

    def face(c):
        c.line([(5.6, 9.4), (7.2, 10)], 1, 0.02)
        c.line([(10.4, 9.4), (8.8, 10)], 1, 0.02)
        c.line([(6.4, 12.4), (9.6, 12.4)], 1, 0.02)

    return stack(part(glass, TEAL), part(cork, WOOD), part(face, TEAL, None))


def omen():
    def eye(c):
        c.polygon(
            [
                (1.4, 8),
                *bezier((1.4, 8), (5, 2.4), (11, 2.4), (14.6, 8)),
                *bezier((14.6, 8), (11, 13.6), (5, 13.6), (1.4, 8)),
            ],
            Around(8, 8, 7, [0.9, 0.5]),
        )

    def iris(c):
        c.circle(8, 8, 3.2, Around(7, 7, 4, [0.95, 0.4]))
        c.line([(8, 5.4), (8, 10.6)], 1.2, 0.02)

    return stack(part(eye, TEAL), part(iris, RUBY, "#1c0606"))


def banner(stripes):
    def pole(c):
        c.line([(3, 1.4), (3, 15)], 1.2, 0.7)
        c.line([(2, 2), (13, 2)], 1.2, 0.8)

    def cloth(c):
        c.polygon(
            [(4.4, 2.8), (13.4, 2.8), (13.4, 12), (8.9, 14.6), (4.4, 12)],
            Along((4, 3), (13, 13), [0.95, 0.6, 0.35]),
        )

    def sign(c):
        for i in range(stripes):
            c.line([(6.4, 5 + i * 2.6), (11.4, 5 + i * 2.6)], 1.1, 0.95)

    return stack(part(pole, WOOD), part(cloth, RUBY), part(sign, BONE, None))


def bell():
    def frame(c):
        c.line([(2, 15), (2, 2.4), (14, 2.4), (14, 15)], 1.8, Along((2, 2), (14, 15), [0.9, 0.3]))

    def metal(c):
        c.polygon(
            [(6.4, 4.6), (9.6, 4.6), (10.4, 9.4), (12, 11.6), (4, 11.6), (5.6, 9.4)],
            Along((5, 5), (12, 10), [0.98, 0.7, 0.35]),
        )
        c.circle(8, 12.8, 1.2, 0.6)

    return stack(part(frame, WOOD), part(metal, GOLD))


def fort():
    def wall(c):
        c.rectangle(1.2, 6.6, 13.6, 8, Along((1, 7), (15, 14), [0.9, 0.5]))
        for x in (1.2, 5, 8.8, 12.6):
            c.rectangle(x, 4.4, 2.2, 2.6, 0.9)

    def door(c):
        c.polygon(
            [(5.6, 14.6), (5.6, 10.6), *bezier((5.6, 10.6), (5.6, 8), (10.4, 8), (10.4, 10.6)), (10.4, 14.6)],
            0.1,
        )

    def flag(c):
        c.polygon([(8, 0.8), (13, 2.2), (8, 3.8)], 0.7)

    return stack(part(wall, ASH), part(door, ASH, None), part(flag, RUBY))


def hall():
    def dome(c):
        c.polygon(
            [(1.6, 8), *bezier((2.4, 8), (3, 1), (13, 1), (13.6, 8)), (14.4, 8)],
            Along((3, 2), (13, 8), [0.98, 0.7, 0.4]),
        )

    def columns(c):
        c.rectangle(1.2, 13, 13.6, 1.8, 0.8)
        for i in range(4):
            c.rectangle(2 + i * 3.4, 8.2, 1.8, 5, Along((2 + i * 3.4, 8), (4 + i * 3.4, 8), [0.95, 0.5]))

    return stack(part(columns, BONE), part(dome, GOLD))


def brick():
    def body(c):
        c.polygon([(1.4, 7), (5, 3.4), (14.6, 3.4), (11, 7)], 0.95)
        c.polygon([(11, 7), (14.6, 3.4), (14.6, 9), (11, 12.8)], 0.3)
        c.rectangle(1.4, 7, 9.6, 5.8, Along((2, 7), (11, 13), [0.75, 0.5]))

    return dots(part(body, STONE), "#e8c470", (4, 9), (5, 10), (6, 9), (7, 10), (8, 9))


def sealstone():
    def body(c):
        c.polygon(
            [
                (4.6, 1.2),
                (11.4, 1.2),
                (14.8, 4.6),
                (14.8, 11.4),
                (11.4, 14.8),
                (4.6, 14.8),
                (1.2, 11.4),
                (1.2, 4.6),
            ],
            Along((2, 2), (14, 14), [0.95, 0.6, 0.3]),
        )

    def ring(c):
        c.circle(8, 8, 4.4, Along((5, 4), (12, 12), [0.4, 0.95]))

    def glow(c):
        c.circle(8, 8, 2.4, Around(7.4, 7.4, 3, [0.99, 0.5]))

    return stack(part(body, STONE), part(ring, GOLD, None), part(glow, TEAL, "#0c1c1c"))


def gate(lit=False):
    def frame(c):
        c.polygon(
            [(1.2, 15), (1.2, 2.6), (3, 1), (13, 1), (14.8, 2.6), (14.8, 15)],
            Along((2, 1), (14, 14), [0.95, 0.65, 0.35]),
        )

    def inside(c):
        c.polygon(
            [(4.4, 15), (4.4, 5), (5.6, 4), (10.4, 4), (11.6, 5), (11.6, 15)],
            Along((5, 5), (11, 14), [0.9, 0.5, 0.75] if lit else [0.02, 0.14]),
        )

    def key(c):
        c.polygon([(6.4, 1), (9.6, 1), (9, 3.6), (7, 3.6)], 0.8)

    return stack(part(frame, STONE), part(inside, TEAL if lit else DARK), part(key, GOLD, None))


def chief():
    def hood(c):
        c.polygon(
            [(1.4, 15), *bezier((2, 13), (1.4, 1), (14.6, 1), (14, 13)), (14.6, 15)],
            Along((3, 2), (13, 14), [0.95, 0.6, 0.3]),
        )

    def face(c):
        c.polygon([(4.6, 6), (11.4, 6), (11.4, 12), (8, 15), (4.6, 12)], Along((5, 6), (11, 13), [0.8, 0.5]))

    def crown(c):
        c.polygon(
            [(3.6, 6), (3, 1.4), (5.8, 3.6), (8, 0.6), (10.2, 3.6), (13, 1.4), (12.4, 6)],
            Along((4, 1), (12, 6), [0.98, 0.5]),
        )

    picture = stack(part(hood, VIOLET), part(face, ASH), part(crown, GOLD))
    return dots(picture, "#f4f0ff", (6, 9), (9, 9))


def signet():
    def hole(c):
        c.circle(8, 10.2, 2.8, 0.0)

    def plate(c):
        c.polygon(
            [(4.6, 1.2), (11.4, 1.2), (12.8, 4), (10.4, 7), (5.6, 7), (3.2, 4)],
            Along((4, 1), (12, 7), [0.95, 0.5]),
        )

    picture = part(lambda c: c.circle(8, 9.8, 5.2, Along((4, 6), (12, 14), [0.95, 0.6, 0.3])), GOLD)
    opening = part(hole, GOLD, None)[..., 3] > 0
    picture[opening] = 0
    picture = dwp.outline(picture, EDGE) if opening.any() else picture
    return dots(stack(picture, part(plate, STONE)), "#e8d8a0", (7, 3), (8, 3), (6, 4), (9, 4), (7, 5), (8, 5))


def shard():
    def chip(c):
        c.polygon(
            [(3, 5), (8, 1.4), (13, 4), (12, 10), (8.6, 14.6), (4.4, 11)],
            Along((3, 3), (12, 13), [0.95, 0.6, 0.3]),
        )

    def sign(c):
        c.line([*arc(8, 7.6, 3, 150, 380)], 1, 0.9)

    return stack(part(chip, STONE), part(sign, TEAL, None))


def dust():
    def heap(c):
        c.polygon(
            [(1.6, 13.8), (5, 9), (8, 6.6), (11.4, 9.4), (14.4, 13.8)],
            Along((3, 7), (13, 14), [0.95, 0.6, 0.35]),
        )

    return dots(part(heap, VIOLET), "#f4e0ff", (6, 4), (10, 3), (12, 6), (3, 7), (7, 10), (10, 12))


# The guide, rewards and the shop


def book(ramp=RUBY):
    def cover(c):
        c.rectangle(2.4, 1.6, 11, 12.8, Along((3, 2), (13, 14), [0.8, 0.5]))
        c.rectangle(2.4, 1.6, 2, 12.8, 0.2)

    def pages(c):
        c.rectangle(4, 12.2, 9.4, 1.6, 0.85)

    def sign(c):
        c.polygon([(9, 3.6), (11.6, 7), (9, 10.4), (6.4, 7)], Along((7, 4), (11, 10), [0.98, 0.4]))

    return stack(part(cover, ramp), part(pages, PAGE, None), part(sign, GOLD, None))


def experience():
    def glass(c):
        c.circle(8, 10, 4.9, Around(6.4, 8, 7, [0.99, 0.65, 0.3]))
        c.rectangle(6.4, 3.4, 3.2, 3, 0.8)

    def cork(c):
        c.rectangle(6, 1.2, 4, 2.6, 0.7)

    return dots(stack(part(glass, SLIME), part(cork, WOOD)), "#fbffd8", (6, 8), (6, 9), (7, 7), (9, 11))


def xp():
    """Our own sign for character XP: a star, so it is never taken for an item."""

    def star(c):
        points = []
        for i in range(10):
            r = 7 if i % 2 == 0 else 3.1
            a = math.radians(-90 + i * 36)
            points.append((8 + r * math.cos(a), 8.6 + r * math.sin(a)))
        c.polygon(points, Along((3, 2), (12, 14), [0.99, 0.7, 0.4]))

    return part(star, GOLD)


def sword():
    def blade(c):
        c.polygon(
            [(14.6, 1.4), (14.4, 4), (6.6, 11.8), (4.2, 9.4), (12, 1.6)], Along((8, 5), (11, 8), [0.95, 0.5])
        )

    def hilt(c):
        c.line([(3, 7.6), (8.4, 13)], 2, Along((3, 7), (8, 13), [0.9, 0.5]))
        c.line([(5, 11), (2, 14)], 2, 0.5)

    return stack(part(blade, STEEL), part(hilt, GOLD))


def chest():
    def box(c):
        c.rectangle(1.4, 7, 13.2, 7.4, Along((2, 7), (14, 14), [0.75, 0.45]))
        c.polygon(
            [(1.4, 7), *bezier((1.4, 7), (1.4, 2), (14.6, 2), (14.6, 7))], Along((2, 3), (14, 7), [0.95, 0.6])
        )

    def iron(c):
        c.line([(1.4, 7.2), (14.6, 7.2)], 1.2, 0.5)
        c.rectangle(6.6, 5.8, 2.8, 4, 0.9)

    return stack(part(box, WOOD), part(iron, GOLD, None))


def coin(ramp=COPPER):
    def disc(c):
        c.circle(8, 8, 6.2, Along((3, 3), (12, 13), [0.95, 0.65, 0.35]))

    def sign(c):
        c.circle(8, 8, 4, Along((5, 5), (11, 11), [0.3, 0.8]))
        c.polygon([(8, 5), (10.4, 8), (8, 11), (5.6, 8)], 0.97)

    return stack(part(disc, ramp), part(sign, ramp, None))


def small_coin(ramp):
    def disc(c):
        c.circle(4.5, 4.5, 3.3, Along((2, 2), (7, 7), [0.97, 0.65, 0.35]))
        c.line([(4.5, 3.4), (4.5, 5.6)], 1, 0.15)

    return dwp.relief(9, 9, disc, ramp, EDGE)


def backpack():
    def bag(c):
        c.polygon(
            [(3, 14), (2.4, 7), *bezier((3, 6), (4, 1.6), (12, 1.6), (13, 6)), (13.6, 7), (13, 14)],
            Along((3, 3), (13, 14), [0.95, 0.65, 0.4]),
        )

    def flap(c):
        c.polygon(
            [(3.4, 5.6), *bezier((3.4, 5.6), (4.4, 2.4), (11.6, 2.4), (12.6, 5.6)), (11, 8.4), (5, 8.4)], 0.85
        )
        c.rectangle(5, 10, 6, 3, 0.55)

    return dots(
        stack(part(bag, LEATHER[1:]), part(flap, WOOD, "#2c180c")), "#f0c868", (7, 8), (8, 8), (7, 9), (8, 9)
    )


def crafting_upgrade():
    def plate(c):
        c.rectangle(1.6, 1.6, 12.8, 12.8, Along((2, 2), (14, 14), [0.95, 0.5]))

    def grid(c):
        for x in range(3):
            for y in range(3):
                c.rectangle(4 + x * 2.8, 4 + y * 2.8, 2, 2, 0.1)

    return stack(part(plate, WOOD), part(grid, WOOD, None))


def steak():
    def meat(c):
        c.polygon(
            [
                *bezier((2, 9), (2, 3), (8, 1.6), (13, 3.6)),
                *bezier((13, 3.6), (16, 8), (10, 14.8), (5, 13.6)),
                (2, 11),
            ],
            Around(7, 6, 8, [0.95, 0.6, 0.3]),
        )

    def grill(c):
        c.line([(5, 11), (10, 4.4)], 1, 0.05)
        c.line([(8.4, 12), (12.4, 6.4)], 1, 0.05)

    return stack(part(meat, MEAT), part(grill, MEAT, None))


def gem(ramp=SAPPHIRE):
    def stone(c):
        c.polygon([(8, 1.2), (8, 8), (2, 6)], 0.95)
        c.polygon([(8, 1.2), (14, 6), (8, 8)], 0.75)
        c.polygon([(2, 6), (8, 8), (8, 15)], 0.5)
        c.polygon([(14, 6), (8, 15), (8, 8)], 0.2)

    return part(stone, ramp)


def splendor():
    return gem(dwp.ramp("#5a2c06", "#a85c10", "#e29a28", "#f8d468", "#fff6cc"))


def weighing_stone():
    def stone(c):
        c.polygon(
            [(3.4, 14), (2, 9), (4.4, 6), (11.6, 6), (14, 9), (12.6, 14)],
            Along((3, 6), (13, 14), [0.95, 0.6, 0.3]),
        )

    def ring(c):
        c.line([*arc(8, 4.6, 2.6, 180, 360), (10.6, 6)], 1.5, 0.8)

    return dots(
        stack(part(ring, GOLD), part(stone, STONE)),
        "#e8c470",
        (7, 9),
        (8, 9),
        (6, 10),
        (9, 10),
        (7, 11),
        (8, 11),
    )


def key():
    def metal(c):
        c.line([(6.4, 6.4), (13.4, 13.4)], 2, Along((6, 6), (13, 13), [0.9, 0.5]))
        c.line([(10.6, 13), (12.6, 11)], 1.8, 0.6)
        c.circle(5, 5, 3.6, Along((2, 2), (8, 8), [0.95, 0.5]))

    return dots(part(metal, GOLD), "#2a1a0a", (4, 4), (5, 4), (4, 5), (5, 5))


def scroll(ramp):
    def page(c):
        c.polygon([(3.4, 4), (12.4, 4), (12.4, 12.4), (3.4, 12.4)], Along((3, 4), (12, 12), [0.95, 0.7]))
        c.line([(2.2, 3), (13.8, 3)], 2.6, Along((2, 2), (2, 4.4), [0.95, 0.4]))
        c.line([(2.2, 13), (13.8, 13)], 2.6, Along((2, 12), (2, 14.4), [0.95, 0.4]))

    def sign(c):
        c.polygon([(8, 5), (10.6, 8), (8, 11), (5.4, 8)], Along((6, 5), (10, 11), [0.95, 0.4]))

    return stack(part(page, PAGE), part(sign, ramp, None))


def rotten_flesh():
    def strip(c):
        c.polygon(
            [(2, 6), (6, 2.4), (9, 4), (13.6, 3), (14, 8), (10.4, 13.4), (6, 12), (3, 13)],
            Along((3, 3), (13, 13), [0.9, 0.5, 0.7]),
        )

    return dots(part(strip, MEAT), "#6a8a3c", (5, 6), (6, 6), (6, 7), (10, 5), (11, 6), (9, 10), (8, 10))


def bone():
    def shaft(c):
        c.line([(4.4, 11.6), (11.6, 4.4)], 2.2, 0.8)
        for x, y in ((3, 11), (5, 13), (11, 3), (13, 5)):
            c.circle(x, y, 1.7, 0.95)

    return part(shaft, BONE)


def arrow():
    def shaft(c):
        c.line([(3.4, 12.6), (12, 4)], 1.2, 0.8)

    def tip(c):
        c.polygon([(14.6, 1.4), (13.6, 5.6), (10.4, 2.4)], 0.8)

    def feather(c):
        c.polygon([(1.4, 11.4), (4, 9), (5.2, 10.8), (7, 12), (4.6, 14.6)], 0.9)

    return stack(part(feather, BONE), part(shaft, WOOD), part(tip, STEEL))


def string():
    def thread(c):
        c.line(
            [*bezier((2, 13), (4, 2), (9, 2), (7, 9)), *bezier((7, 9), (6, 14), (13, 13), (14, 3))], 1.3, 0.9
        )

    return part(thread, BONE)


def spider_eye():
    def ball(c):
        c.circle(7.6, 8.4, 5.4, Around(6, 6, 8, [0.95, 0.6, 0.25]))

    return dots(part(ball, RUBY), "#2c0606", (7, 8), (8, 8), (7, 9), (8, 9), (8, 7))


def gunpowder():
    def heap(c):
        c.polygon(
            [(1.6, 13.4), (4.6, 9), (8, 6.4), (11.4, 9), (14.4, 13.4)],
            Along((3, 7), (13, 14), [0.95, 0.6, 0.35]),
        )

    return dots(part(heap, STONE), "#e0dccc", (6, 9), (9, 10), (5, 12), (11, 12))


def slime_ball():
    return dots(
        part(lambda c: c.circle(8, 8.4, 5.6, Around(6, 6, 8, [0.99, 0.65, 0.3])), SLIME),
        "#f4ffe4",
        (6, 6),
        (6, 5),
        (5, 6),
    )


def membrane():
    def wing(c):
        c.polygon(
            [(2, 12), (4, 4), (9, 2), (14, 4), (12, 8), (13, 13), (8, 10.6)],
            Along((3, 3), (13, 13), [0.95, 0.5]),
        )

    return part(wing, ASH)


def log():
    def body(c):
        c.polygon(
            [(2, 5), (6, 2.6), (14, 6), (14, 11), (10, 14), (2, 10)], Along((3, 3), (13, 13), [0.7, 0.4])
        )

    def end(c):
        c.polygon([(10, 8.4), (14, 6), (14, 11.4), (10, 14)], 0.9)

    return stack(part(body, WOOD), part(end, PAGE, "#2c1a0c"))


# Signs of the book itself


def realm(ramp, sign):
    """A realm's round mark in gold: the Overworld's tree, Undervault's stones."""

    def rim(c):
        c.circle(8, 8, 7, Along((2, 2), (14, 14), [0.95, 0.65, 0.35]))

    def field(c):
        c.circle(8, 8, 5.4, Along((4, 3), (12, 13), [0.45, 0.25]))

    return stack(part(rim, GOLD), part(field, ramp, None), part(sign, ramp, None))


def overworld():
    def tree(c):
        c.rectangle(7.4, 9, 1.4, 3.4, 0.1)
        c.polygon([(8, 3), (11.4, 9.6), (4.6, 9.6)], 0.95)

    return realm(LEAF, tree)


def undervault():
    def stones(c):
        c.polygon([(3.6, 11.6), (6.2, 5), (8.6, 11.6)], 0.95)
        c.polygon([(7.6, 11.6), (10, 7), (12.4, 11.6)], 0.7)

    return realm(STONE, stones)


def trials():
    def blades(c):
        for flip in (1, -1):
            with c.moved(8, 8, size=(flip, 1)):
                c.polygon(
                    [(6.4, -6.4), (6, -3.6), (-3.4, 5.4), (-5.2, 3.6), (4, -6)],
                    Along((-2, -2), (2, 2), [0.95, 0.5]),
                )
                c.line([(-6, 2), (-2, 6)], 1.6, 0.3)
                c.line([(-4.6, 4.6), (-6.4, 6.4)], 1.6, 0.2)

    return part(blades, STEEL)


def merchant():
    def bag(c):
        c.polygon(
            [
                (5.6, 5),
                (10.4, 5),
                *bezier((10.4, 5), (15.6, 10), (13, 14.8), (8, 14.8)),
                *bezier((8, 14.8), (3, 14.8), (0.4, 10), (5.6, 5)),
            ],
            Along((4, 5), (13, 14), [0.95, 0.65, 0.35]),
        )
        c.polygon([(4.6, 1.6), (8, 3), (11.4, 1.6), (10.2, 5), (5.8, 5)], 0.85)

    def tie(c):
        c.line([(5, 5), (11, 5)], 1.4, 0.8)
        c.circle(8, 10, 2.2, Along((6, 8), (10, 12), [0.98, 0.5]))

    return stack(part(bag, WOOD), part(tie, GOLD, None))


def builder():
    def shaft(c):
        c.line([(3, 14), (9, 7)], 2, Along((3, 14), (9, 7), [0.5, 0.9]))

    def block(c):
        c.polygon([(5.4, 4.4), (8.6, 1.2), (14.8, 7.4), (11.6, 10.6)], Along((6, 3), (13, 9), [0.95, 0.45]))

    return stack(part(shaft, WOOD), part(block, STEEL))


def road_map():
    """The map's sign: a folded page with a road and a cross."""

    def page(c):
        c.polygon(
            [(1.4, 3), (7.6, 1.4), (14.4, 3), (20.6, 1.4), (20.6, 13), (14.4, 14.6), (7.6, 13), (1.4, 14.6)],
            Along((1, 2), (20, 14), [0.95, 0.7, 0.9]),
        )

    def road(c):
        c.line([(4, 11), (8, 8), (12, 9), (16, 5)], 1, 0.9)

    picture = dwp.relief(22, 16, page, PAGE, EDGE)
    picture = dwp.paste(
        picture, dwp.relief(22, 16, lambda c: c.line([(4, 11), (8, 8), (12, 9), (15, 6)], 1, 0.4), RUBY)
    )
    return dwp.paste(picture, dwp.sprite(["r.r", ".r.", "r.r"], {"r": "#a83630"}), 15, 4)


def coins_sign():
    picture = dwp.blank(22, 16)
    for ramp, x, y in ((GOLD, 10, 1), (COPPER, 3, 5), (STEEL, 12, 7)):
        picture = dwp.paste(picture, small_coin(ramp), x, y)
    return picture


def gift():
    def box(c):
        c.rectangle(2, 7, 12, 7.4, Along((2, 7), (14, 14), [0.8, 0.4]))
        c.rectangle(1.2, 4.6, 13.6, 3, 0.9)

    def ribbon(c):
        c.rectangle(7, 4.6, 2, 10, 0.8)
        c.line([(8, 4.4), (4.6, 1.8), (4.2, 4), (8, 4.4), (11.4, 1.8), (11.8, 4), (8, 4.4)], 1.1, 0.95)

    return stack(part(box, RUBY), part(ribbon, GOLD, None))


def glass():
    """Search."""

    def handle(c):
        c.line([(9.6, 9.6), (13.6, 13.6)], 2.2, 0.6)

    def rim(c):
        c.circle(6.4, 6.4, 4.8, Along((2, 2), (10, 10), [0.95, 0.5]))

    def lens(c):
        c.circle(6.4, 6.4, 3.2, Along((4, 4), (9, 9), [0.99, 0.6]))

    return stack(part(handle, WOOD), part(rim, GOLD), part(lens, SAPPHIRE, None))


def gear():
    def wheel(c):
        for i in range(8):
            a = math.radians(i * 45)
            c.line([(8, 8), (8 + 6.6 * math.cos(a), 8 + 6.6 * math.sin(a))], 2.2, 0.6)
        c.circle(8, 8, 4.8, Along((4, 4), (12, 12), [0.9, 0.5]))

    def hole(c):
        c.circle(8, 8, 1.8, 0.0)

    return stack(part(wheel, STEEL), part(hole, DARK, None))


@cache
def all_items():
    """Every item picture by name."""
    made = {
        name: make()
        for name, make in globals().items()
        if callable(make) and getattr(make, "__module__", "") == __name__ and name not in _MAKERS
    }
    made |= {f"wave_{n}": banner(n) for n in (1, 2, 3)}
    made |= {"gate_lit": gate(True), "guide": book(), "silver": coin(STEEL), "gold": coin(GOLD)}
    made |= {"oblivion": scroll(VIOLET), "respec": scroll(SAPPHIRE), "rebirth": scroll(GOLD)}
    return made


_MAKERS = {"part", "stack", "dots", "texture", "head", "banner", "small_coin", "scroll", "realm", "all_items"}
