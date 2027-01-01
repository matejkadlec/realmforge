"""The Overworld as a Wayfarer's map: places inked on paper, drawn for chapter 1's real places (RLM-991).

Each place is a small ink drawing with a thin wash of colour. They stay pale, so the quests stand out on them.
"""

import dwp
import numpy as np
from dwp import Along, arc, bezier
from kit import RUBY

INK = "#7d5a36"
WASH = dwp.ramp("#8a6a44", "#b99a6c", "#d8c090", "#ecdcb0", "#fbf0cc")
GREEN = dwp.ramp("#6f7444", "#94955a", "#b6b378", "#d2cc98", "#e6e0b4")
SLATE = dwp.ramp("#70695e", "#98907e", "#bcb298", "#d8ceb0", "#ece2c4")
WATER = dwp.ramp("#7c9a98", "#a0b8ae", "#c0cebe", "#d6dcc6")
DUSK = dwp.ramp("#6c5468", "#927690", "#b69cac", "#d4c0c4", "#e8dcd4")


def ink(w, h, *layers):
    """Shapes with an ink outline each, one over the other: ``(draw, ramp)``, or ``(draw, ramp, None)`` without."""
    picture = dwp.blank(w, h)
    for draw, ramp, *edge in layers:
        picture = dwp.paste(picture, dwp.relief(w, h, draw, ramp, edge[0] if edge else INK, cover=0.42))
    return picture


def hill(w=34, h=14):
    def mound(c):
        c.polygon(
            [(1, h), *bezier((1, h), (w * 0.3, -h * 0.5), (w * 0.62, -h * 0.1), (w - 1, h))],
            Along((4, 2), (w - 4, h), [0.95, 0.75, 0.4]),
        )

    def strokes(c):
        for i in range(4):
            x = w * (0.55 + i * 0.09)
            c.line([(x, h * (0.42 + i * 0.1)), (x + 2, h * (0.7 + i * 0.06))], 0.8, 0.05)

    return ink(w, h, (mound, WASH), (strokes, WASH, None))


def mountain(w=40, h=30):
    def rock(c):
        c.polygon([(1, h), (w * 0.3, h * 0.36), (w * 0.4, h * 0.5), (w * 0.58, 1), (w - 1, h)], 0.95)

    def shade(c):
        c.polygon(
            [(w * 0.58, 2), (w - 2, h), (w * 0.66, h), (w * 0.55, h * 0.66), (w * 0.63, h * 0.44)], 0.25
        )
        c.polygon([(w * 0.3, h * 0.4), (w * 0.39, h * 0.55), (w * 0.34, h * 0.8)], 0.4)

    return ink(w, h, (rock, WASH), (shade, WASH, None))


def pine():
    def tree(c):
        c.rectangle(4.6, 11, 1.4, 3, 0.1)
        for top, reach in ((1, 2.6), (4, 3.6), (7, 4.4)):
            c.polygon(
                [(5.2, top), (5.2 + reach, top + 4.4), (5.2 - reach, top + 4.4)],
                Along((2, top), (9, top + 4), [0.75, 0.3]),
            )

    return ink(11, 15, (tree, GREEN))


def oak():
    def tree(c):
        c.rectangle(5.6, 8, 1.6, 5, 0.1)
        for x, y, r in ((4, 6, 2.8), (8.6, 6, 2.8), (6.4, 4, 3.2)):
            c.circle(x, y, r, Along((2, 2), (11, 9), [0.9, 0.35]))

    return ink(13, 14, (tree, GREEN))


def house(flip=False):
    def walls(c):
        c.rectangle(3, 8, 12, 7, Along((3, 8), (15, 15), [0.95, 0.7]))
        c.rectangle(7.4, 10.6, 3, 4.4, 0.1)

    def roof(c):
        c.polygon([(1, 8.6), (5, 2), (13, 2), (17, 8.6)], Along((2, 2), (16, 9), [0.7, 0.35]))

    picture = ink(18, 16, (walls, WASH), (roof, WASH))
    return picture[:, ::-1] if flip else picture


def crypt():
    """An arch in a hill with stones before it: the Catacombs."""

    def mound(c):
        c.polygon(
            [(1, 29), *bezier((1, 29), (8, -4), (34, -2), (43, 29))],
            Along((6, 4), (40, 29), [0.95, 0.75, 0.4]),
        )

    def arch(c):
        c.polygon([(14, 29), (14, 17), *bezier((14, 17), (15, 9), (29, 9), (30, 17)), (30, 29)], 0.8)

    def door(c):
        c.polygon([(18, 29), (18, 19), *bezier((18, 19), (18.6, 14), (25.4, 14), (26, 19)), (26, 29)], 0.0)

    def stones(c):
        for x, y in ((4, 23), (9, 25), (35, 24)):
            c.polygon(
                [
                    (x, y + 6),
                    (x, y + 1),
                    *bezier((x, y + 1), (x + 0.4, y - 1), (x + 3.6, y - 1), (x + 4, y + 1)),
                    (x + 4, y + 6),
                ],
                0.8,
            )

    return ink(44, 30, (mound, GREEN), (arch, SLATE), (door, SLATE, None), (stones, SLATE))


def fortress():
    """A broken wall with two towers: the Fortress of the Undead."""

    def wall(c):
        c.polygon(
            [(8, 30), (8, 16), (14, 14), (18, 17), (24, 15), (30, 18), (36, 15), (36, 30)],
            Along((8, 14), (36, 30), [0.9, 0.55]),
        )

    def towers(c):
        for x, top in ((3, 8), (31, 5)):
            c.rectangle(x, top + 3, 9, 27 - top, Along((x, 0), (x + 9, 0), [0.95, 0.4]))
            for i in range(3):
                c.rectangle(x - 0.6 + i * 3.8, top, 2.6, 4, 0.85)

    def holes(c):
        c.polygon([(18, 30), (18, 24), *bezier((18, 24), (18, 20), (26, 20), (26, 24)), (26, 30)], 0.0)
        c.rectangle(6.6, 15, 1.6, 4, 0.0)
        c.rectangle(34.6, 13, 1.6, 4, 0.0)

    return ink(44, 31, (wall, SLATE), (towers, SLATE), (holes, SLATE, None))


def cave():
    """A dark mouth with threads across it: the Spider Cave."""

    def mound(c):
        c.polygon(
            [(1, 26), (5, 14), (12, 8), (18, 2), (28, 4), (34, 12), (39, 26)],
            Along((6, 4), (36, 26), [0.95, 0.75, 0.4]),
        )

    def mouth(c):
        c.polygon([(10, 26), *bezier((10, 26), (11, 8), (28, 8), (30, 26))], 0.0)

    def web(c):
        for a, b in (((12, 17), (24, 26)), ((17, 12), (20, 26)), ((27, 15), (15, 26)), ((12, 20), (28, 18))):
            c.line([a, b], 0.9, 0.95)

    return ink(40, 27, (mound, SLATE), (mouth, SLATE, None), (web, WASH, None))


def dungeon():
    """Steps into the ground between two pillars: the Large Dungeon."""

    def frame(c):
        c.polygon([(3, 22), (3, 7), (17, 1), (31, 7), (31, 22)], Along((3, 2), (31, 22), [0.95, 0.5]))

    def steps(c):
        c.rectangle(8, 9, 18, 13, 0.0)
        for i in range(4):
            c.rectangle(9 + i, 19 - i * 3, 16 - i * 2, 1.6, 0.6 - i * 0.12)

    return ink(34, 23, (frame, SLATE), (steps, SLATE, None))


def tall_tower(ramp=SLATE, flag=False):
    """Five floors with lit windows: the Tower of the Undead and, with a flag, the Illusioner's."""

    def wall(c):
        c.polygon([(6, 49), (7, 15), (21, 15), (22, 49)], Along((6, 30), (22, 30), [0.98, 0.7, 0.3]))
        c.rectangle(4.4, 11, 19.2, 5, Along((5, 11), (23, 15), [0.95, 0.45]))
        for i in range(4):
            c.rectangle(4.4 + i * 5.2, 7.6, 3.4, 4, 0.85)

    def windows(c):
        for y in (19, 27, 35):
            c.rectangle(11, y, 1.8, 4, 0.0)
            c.rectangle(16, y + 3, 1.8, 4, 0.0)
        c.polygon([(11, 49), (11, 45), (14, 42.6), (17, 45), (17, 49)], 0.0)

    layers = [(wall, ramp), (windows, ramp, None)]
    if flag:
        layers += [
            (lambda c: c.line([(14, 8), (14, 0.6)], 1, 0.2), WASH, None),
            (lambda c: c.polygon([(14, 0.8), (22, 3), (14, 5.4)], 0.5), RUBY),
        ]
    return ink(28, 50, *layers)


def hideout():
    """A hole under a hill, hung with red banners: the Illager Hideout."""

    def mound(c):
        c.polygon(
            [(1, 24), *bezier((1, 24), (10, -2), (30, 0), (41, 24))],
            Along((6, 2), (38, 24), [0.95, 0.75, 0.4]),
        )

    def hole(c):
        c.polygon([(15, 24), (16, 13), (26, 13), (27, 24)], 0.0)

    def cloth(c):
        for x in (9, 29):
            c.polygon(
                [(x, 10), (x + 5, 10), (x + 5, 18), (x + 2.5, 20), (x, 18)],
                Along((x, 10), (x + 5, 19), [0.8, 0.5]),
            )

    return ink(42, 25, (mound, WASH), (hole, WASH, None), (cloth, RUBY))


def maze():
    """Dark oaks round a maze: the Monster Maze."""

    def hedge(c):
        for line in (
            [(3, 20), (3, 4), (33, 4), (33, 20), (21, 20)],
            [(15, 20), (8, 20), (8, 9), (28, 9), (28, 15), (20, 15)],
            [(13, 14), (15, 14), (15, 20)],
        ):
            c.line(line, 2, Along((3, 4), (33, 20), [0.6, 0.15]))

    return ink(36, 24, (hedge, GREEN))


def outpost():
    """A wooden watchtower on legs: the pillager outpost."""

    def legs(c):
        for a, b in (((7, 32), (9, 15)), ((21, 32), (19, 15)), ((8, 28), (20, 20)), ((20, 28), (8, 20))):
            c.line([a, b], 1.5, 0.3)

    def room(c):
        c.rectangle(5, 9, 18, 7, Along((5, 9), (23, 16), [0.9, 0.55]))
        c.polygon([(3, 9.4), (14, 2), (25, 9.4)], Along((4, 3), (24, 9), [0.7, 0.3]))

    return ink(28, 33, (legs, WASH), (room, WASH))


def fort():
    """The Illager Fort with its red flags."""

    def wall(c):
        c.rectangle(4, 14, 40, 15, Along((4, 14), (44, 29), [0.95, 0.5]))
        for i in range(8):
            c.rectangle(4 + i * 5.2, 11, 3.2, 4, 0.85)

    def keep(c):
        c.rectangle(16, 5, 16, 14, Along((16, 5), (32, 19), [0.98, 0.5]))
        c.polygon([(20, 29), (20, 23), *bezier((20, 23), (20, 19), (28, 19), (28, 23)), (28, 29)], 0.0)

    def flags(c):
        for x in (17, 30):
            c.polygon([(x, 0.6), (x + 6, 2.4), (x, 4.4)], 0.55)

    return ink(48, 30, (wall, SLATE), (keep, SLATE), (flags, RUBY))


def hall():
    """The Lodge's hall: a wide dome over five gates."""

    def body(c):
        c.rectangle(3, 20, 46, 11, Along((3, 20), (49, 31), [0.95, 0.6]))
        c.rectangle(1, 30, 50, 3, 0.8)

    def dome(c):
        c.polygon(
            [(6, 20), *bezier((6, 20), (9, 1), (43, 1), (46, 20))],
            Along((8, 4), (46, 20), [0.98, 0.75, 0.35]),
        )
        c.rectangle(24.6, 0.8, 2.8, 4, 0.6)

    def gates(c):
        for i in range(5):
            x = 6.4 + i * 8.6
            c.polygon(
                [(x, 30), (x, 25), *bezier((x, 25), (x, 21.6), (x + 5, 21.6), (x + 5, 25)), (x + 5, 30)], 0.0
            )
        c.line([(27, 7), (29, 11), (26.6, 14), (28.4, 19)], 0.9, 0.1)

    return ink(52, 34, (body, WASH), (dome, WASH), (gates, WASH, None))


def frame():
    """The gate a Wayfarer raises, still dark."""

    def stones(c):
        c.polygon(
            [(2, 27), (2, 3), (4, 1), (22, 1), (24, 3), (24, 27)],
            Along((2, 2), (24, 27), [0.98, 0.6]),
            holes=[[(7, 27), (7, 6), (19, 6), (19, 27)]],
        )

    def joints(c):
        for y in (8, 14, 20):
            c.line([(3, y), (6.4, y)], 0.8, 0.0)
            c.line([(19.6, y + 2), (23, y + 2)], 0.8, 0.0)
        c.rectangle(10.6, 1.8, 4.8, 3.6, 0.1)

    return ink(26, 28, (stones, SLATE), (joints, SLATE, None))


def raven():
    def bird(c):
        c.polygon(
            [
                *bezier((1, 9), (8, 0), (12, 4), (14, 7)),
                (20, 2),
                (26, 5),
                *bezier((26, 5), (20, 7), (17, 9), (16, 11)),
                (19, 14),
                (12, 13),
                *bezier((12, 13), (9, 10), (5, 9), (1, 9)),
            ],
            0.05,
        )

    return ink(28, 16, (bird, WASH, None))


def rose():
    """A compass rose."""

    def points(c):
        for i in range(8):
            with c.moved(21, 21, turn=i * 45):
                reach = 18 if i % 2 == 0 else 9
                c.polygon([(0, -reach), (2.6, -3), (0, 0)], 0.1)
                c.polygon([(0, -reach), (-2.6, -3), (0, 0)], 0.9)

    def ring(c):
        c.line([*arc(21, 21, 12.4, 0, 360)], 0.9, 0.3)

    return ink(42, 42, (ring, WASH, None), (points, WASH))


def river(screen, points, strength=0.75):
    """Water in two strokes along Bézier curves: a start, then two pulls and an end for each."""
    w, h = screen.w, screen.h
    line = [p for i in range(0, len(points) - 1, 3) for p in bezier(*points[i : i + 4])]
    screen.put(dwp.relief(w, h, lambda c: c.line(line, 6, 0.5), WATER, "#8aa39a", detail=4), 0, 0, strength)
    screen.put(
        dwp.relief(w, h, lambda c: c.line([(x + 1, y - 1) for x, y in line], 1.4, 0.98), WATER, detail=4),
        0,
        0,
        strength,
    )


def grasses(screen, x, y, w, h, count, seed=3, color="#a8925c"):
    """Small strokes of grass, so that no part of the map looks forgotten."""
    rng = np.random.default_rng(seed)
    tuft = dwp.sprite(["g.g", ".g."], {"g": color})
    for _ in range(count):
        screen.put(tuft, x + int(rng.integers(0, w)), y + int(rng.integers(0, h)), 0.6)
