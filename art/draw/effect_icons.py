"""Eight status effect icons, 18 x 18, in the style of the Arms Warrior's spell icons (RLM-754, RLM-701).

One bold subject on a painted ground, light from the upper left. The ground tells the kind at a glance: grey is stone,
blue is magic, red is anger and gold is courage. What an effect takes away is broken, crossed out or falling.

    uv run rf art draw effect_icons
"""

import dwp
from dwp import Along, Around, bezier
from dwp.minecraft import icons

from realmforge_tools.art.draw import ramp

SIZE = 18
STEEL, STONE, MANA = ramp("icon steel"), ramp("icon stone"), ramp("icon mana")
GOLD, FIRE, CLOTH, WOOD = ramp("icon gold"), ramp("icon fire"), ramp("icon cloth"), ramp("icon wood")
HIDE = ramp("icon hide")
RED_GROUND, GOLD_GROUND = ramp("ground red"), ramp("ground gold")
GREY_GROUND, BLUE_GROUND, BROWN_GROUND = ramp("ground grey"), ramp("ground blue"), ramp("ground brown")
EDGE = "#0e0808"  # the palette's "icon edge"


def part(icon, draw, colours, edge=EDGE):
    """One material laid over the icon."""
    return dwp.paste(icon, dwp.relief(SIZE, SIZE, draw, colours, edge, cover=0.42))


def ground(colours, x, y, reach=0.75, rays=0, seed=1):
    return icons.ground(
        SIZE, colours, middle=(x, y), reach=reach, rays=rays, clouds=0.12, bright=0.9, seed=seed
    )


def dots(icon, colour, *places):
    """Single pixels put where they belong: glowing eyes, sparks, chips."""
    for x, y in places:
        icon[y, x] = (*colour, 255)
    return icon


def both_sides(c):
    """The left half's shapes drawn on both sides of the middle: x counts from the middle outward."""
    for side in (1, -1):
        with c.moved(SIZE / 2, 0, size=(side, 1)):
            yield side


def weight_of_stone():
    """A boot that a boulder presses into the ground."""

    def boot(c):
        leg = [
            (3.4, 7),
            (9, 7),
            (9, 11.6),
            *bezier((9, 11.6), (13, 11.4), (16, 12.6), (16.4, 15.6)),
            (3, 15.6),
        ]
        c.polygon(leg, Along((3, 9), (14, 16), [0.99, 0.8, 0.58, 0.36]))
        c.line([(3.4, 10.4), (8.8, 10.4)], 0.9, 0.2)

    def sole(c):
        c.polygon([(2.4, 15.4), (16.8, 15.4), (16.4, 17.2), (2.4, 17.2)], 0.3)

    def boulder(c):
        rock = [(2.6, 1.8), (6, 0.8), (12.4, 0.8), (15.4, 3), (14.4, 7), (11, 8.4), (3, 8), (1.2, 5)]
        c.polygon(rock, Along((3, 1), (13, 9), [0.99, 0.78, 0.54, 0.32]))
        c.line([(9, 1.4), (7.8, 3.8), (9.6, 5.2), (9, 7.6)], 0.9, 0.05)

    icon = part(part(ground(GREY_GROUND, 9, 13), sole, WOOD), boot, HIDE)
    icon = part(icon, boulder, STONE)
    return dots(icon, STONE[4], (14, 10), (16, 9), (1, 11))


def dampened():
    """A drop of mana cracked through, its light running out."""

    def drop(c):
        shape = [
            *bezier((9, 0.8), (10.4, 5), (15, 7.4), (15, 11.6)),
            *bezier((15, 11.6), (15, 18.6), (3, 18.6), (3, 11.6)),
            *bezier((3, 11.6), (3, 7.4), (7.6, 5), (9, 0.8)),
        ]
        c.polygon(shape, Around(6.6, 9.4, 9, [0.99, 0.72, 0.46, 0.2]))

    def empty(c):
        half = [
            *bezier((9.6, 2.4), (10.6, 5.4), (15, 7.4), (15, 11.6)),
            *bezier((15, 11.6), (15, 15), (12.4, 16.8), (9.4, 16.9)),
        ]
        crack = [(10.8, 14), (8.2, 11.4), (10.6, 8.8), (8.4, 6)]
        c.polygon(half + crack, Along((9, 5), (15, 15), [0.52, 0.34, 0.16]))

    icon = part(part(ground(BLUE_GROUND, 7, 9), drop, MANA), empty, STONE)
    return dots(icon, MANA[5], (5, 9), (5, 10), (6, 8))


def enraged():
    """Two burning eyes and bared teeth in a dark face."""

    def face(c):
        head = [
            *bezier((1.4, 5), (4, 0), (14, 0), (16.6, 5)),
            *bezier((16.6, 5), (17, 11), (14.6, 16), (12, 17)),
            *bezier((12, 17), (9.6, 17.4), (8.4, 17.4), (6, 17)),
            *bezier((6, 17), (3.4, 16), (1, 11), (1.4, 5)),
        ]
        c.polygon(head, Along((3, 2), (15, 16), [0.95, 0.68, 0.45, 0.25]))
        for _ in both_sides(c):
            c.polygon([(1, 7.6), (7.4, 3.6), (7.4, 6), (1.6, 9.4)], 0.04)
        c.polygon([(3.8, 11.4), (14.2, 11.4), (12.6, 15.8), (5.4, 15.8)], 0.0)

    def eyes(c):
        for _ in both_sides(c):
            c.polygon([(1.6, 9), (6.4, 6), (5.8, 9.4), (2.8, 10.2)], Along((2, 6), (6, 10), [0.99, 0.7]))

    def teeth(c):
        for x in (5.0, 7.2, 9.4, 11.6):
            c.polygon([(x, 11.4), (x + 1.7, 11.4), (x + 0.85, 13.8)], 0.95)
        for x in (6.1, 8.3, 10.5):
            c.polygon([(x, 15.8), (x + 1.7, 15.8), (x + 0.85, 13.9)], 0.8)

    icon = part(ground(RED_GROUND, 9, 8, rays=8), face, CLOTH)
    icon = part(icon, eyes, FIRE, None)
    return part(icon, teeth, ramp("icon bone"), None)


def stone_ward():
    """A shield cut from stone, a spell's light in its three marks."""

    def shield(c):
        rim = [
            (2, 2.6),
            (9, 0.8),
            (16, 2.6),
            *bezier((16, 2.6), (16.4, 10), (13.6, 14.8), (9, 17.2)),
            *bezier((9, 17.2), (4.4, 14.8), (1.6, 10), (2, 2.6)),
        ]
        c.polygon(rim, Along((3, 2), (15, 14), [0.99, 0.8, 0.5, 0.3]))
        field = [
            (4.2, 4.2),
            (9, 3),
            (13.8, 4.2),
            *bezier((13.8, 4.2), (14, 9.6), (12, 13), (9, 14.8)),
            *bezier((9, 14.8), (6, 13), (4, 9.6), (4.2, 4.2)),
        ]
        c.polygon(field, Along((4, 4), (13, 13), [0.34, 0.5, 0.64]))

    def marks(c):
        for x, top, bottom in ((6.4, 5.6, 9.6), (9, 5.2, 12.4), (11.6, 5.6, 9.6)):
            c.line([(x, top), (x, bottom)], 1.3, Along((0, top), (0, bottom), [0.99, 0.62]))

    icon = part(ground(BROWN_GROUND, 9, 9, rays=7), shield, STONE)
    return part(icon, marks, GOLD, EDGE)


def rallied():
    """A war horn at the call, bound in red and gold."""

    def horn(c):
        path = bezier((1.6, 9.4), (3.4, 17.4), (13.6, 17), (13.8, 6.6))
        for step, (x, y) in enumerate(path):
            grown = step / (len(path) - 1)
            c.circle(x, y, 0.9 + 2.9 * grown, Along((x - 2, y - 3), (x + 2, y + 3), [0.99, 0.72, 0.42, 0.28]))

    def mouth(c):
        c.circle(13.6, 4.8, (3.9, 1.8), 0.7)
        c.circle(13.6, 5, (2.4, 0.8), 0.0)

    def band(c):
        c.line([(5.8, 11.6), (4.2, 15)], 1.4, Along((5, 11), (5, 15), [0.95, 0.5]))

    def calls(c):
        for start, end in (((7.4, 5.4), (4.6, 3.6)), ((9, 3), (7.4, 0.6)), ((6.8, 8), (3.8, 7.4))):
            c.line([start, end], 1.1, 0.95)

    icon = part(ground(GOLD_GROUND, 8, 5, rays=9), horn, ramp("icon bone"))
    icon = part(part(icon, band, CLOTH), mouth, GOLD)
    return part(icon, calls, FIRE, None)


def silenced():
    """A mouth under lock: a golden padlock hangs over it (Matěj, 2026-12-31, instead of a sewn one)."""

    def lips(c):
        shape = [
            (0.8, 9),
            (5, 3.2),
            (7, 3),
            (9, 5),
            (11, 3),
            (13, 3.2),
            (17.2, 9),
            *bezier((17.2, 9), (13, 18.6), (5, 18.6), (0.8, 9)),
        ]
        c.polygon(shape, Along((5, 4), (12, 15), [0.9, 0.7, 0.52, 0.32]))
        c.line([(2, 9.2), (9, 9.8), (16, 9.2)], 1.3, 0.0)
        c.line([(4, 12), (6, 14)], 1, 0.98)

    def shackle(c):
        arch = [(6.5, 10), (6.5, 6.5), (7.5, 5.5), (10.5, 5.5), (11.5, 6.5), (11.5, 10)]
        c.line(arch, 1, Along((6, 5), (12, 9), [0.99, 0.75, 0.5]))

    def body(c):
        c.polygon([(5, 9), (13, 9), (13, 14), (5, 14)], Along((5, 9), (13, 14), [0.99, 0.8, 0.6, 0.4]))

    icon = part(ground(BLUE_GROUND, 9, 9, reach=0.8), lips, CLOTH)
    icon = part(part(icon, shackle, GOLD), body, GOLD)
    return dots(icon, dwp.rgb(EDGE), (8, 10), (9, 10), (8, 11), (9, 11), (8, 12), (9, 12))


def disarmed():
    """A sword broken in two."""

    def hilt_half(c):
        c.polygon(
            [(4.4, 10.8), (9, 6.2), (9.6, 8.2), (11.6, 8.8), (7.2, 13.4)],
            Along((5.4, 8), (9.6, 12), [0.99, 0.8, 0.45, 0.25]),
        )

    def point_half(c):
        c.polygon(
            [(11.4, 3.4), (16.8, 1), (14.6, 6.4), (12.6, 8), (12.4, 6), (10.2, 5.6)],
            Along((12, 2), (15, 6), [0.99, 0.8, 0.4]),
        )

    def guard(c):
        c.line([(3, 9.8), (8.2, 15)], 2, Along((3, 9.8), (8.2, 15), [0.99, 0.5]))

    def grip(c):
        c.line([(4.8, 13.2), (2.2, 15.8)], 2.2, 0.5)

    def pommel(c):
        c.circle(1.9, 16.1, 1.4, 0.8)

    icon = ground(RED_GROUND, 10, 8, rays=0, seed=3)
    icon = part(part(part(icon, hilt_half, STEEL), grip, WOOD), guard, GOLD)
    icon = part(part(icon, pommel, GOLD), point_half, STEEL)
    return dots(icon, STEEL[5], (14, 11), (12, 13), (7, 3), (9, 2), (15, 9))


def petrified():
    """A face turned to stone, cracked from the brow down."""

    def head(c):
        skull = [
            *bezier((2.6, 7), (2.6, -0.4), (15.4, -0.4), (15.4, 7)),
            (14.8, 12),
            (12, 17),
            (6, 17),
            (3.2, 12),
        ]
        c.polygon(skull, Along((4, 2), (15, 14), [0.99, 0.8, 0.54, 0.3]))
        c.polygon([(3.8, 7), (8, 7.6), (7.8, 10), (4.6, 9.6)], 0.0)
        c.polygon([(14.2, 7), (10, 7.6), (10.2, 10), (13.4, 9.6)], 0.0)
        c.line([(3.8, 6.2), (8, 6.8)], 1, 0.99)
        c.line([(10, 6.8), (14.2, 6.2)], 1, 0.7)
        c.polygon([(8.4, 7.6), (9.8, 7.6), (10.4, 12), (7.8, 12)], Along((7.8, 0), (10.4, 0), [0.98, 0.4]))
        c.circle(9, 14.4, (2, 1.1), 0.0)

    def crack(c):
        c.line([(11, 0.8), (9.8, 3), (12, 4.6), (11.2, 6.2)], 0.9, 0.0)
        c.line([(12.4, 10.4), (11.6, 12.6), (13, 14)], 0.9, 0.0)

    return part(part(ground(GREY_GROUND, 6, 6, rays=0, seed=4), head, STONE), crack, STONE, None)


def draw():
    return {
        f"effect/{icon.__name__}": icon()
        for icon in (
            dampened,
            disarmed,
            enraged,
            petrified,
            rallied,
            silenced,
            stone_ward,
            weight_of_stone,
        )
    }
