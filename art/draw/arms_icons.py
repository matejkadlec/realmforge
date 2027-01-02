"""The Arms Warrior's spell icons, 22 x 22: one bold subject on a painted ground (RLM-701, RLM-702), and the icons of the
effects they give, 18 x 18.

Claude drew the first seven on 2026-12-27 as the sample Matěj compared with the generated icons and took on 2026-12-29
(RLM-792): Battle Stance, Charge, Execute, Overpower, Rend, Slam and Victory Rush. The other four follow them. Light
falls from the upper left, a subject fills the square, and red grounds are blood and anger, brown is the earth, gold is
glory.

    uv run rf art draw arms_icons
"""

import math

from dwp import Along, Around, bezier, rgb

from realmforge_tools.art.draw import ramp
from realmforge_tools.art.icon_kit import EDGE, EFFECT_SIZE, SPELL

STEEL, BONE, BLOOD, HIDE = ramp("icon steel"), ramp("icon bone"), ramp("icon blood"), ramp("icon hide")
WOOD, GOLD, FIRE, CLOTH = ramp("icon wood"), ramp("icon gold"), ramp("icon fire"), ramp("icon cloth")
RED_GROUND, BROWN_GROUND, GOLD_GROUND = ramp("ground red"), ramp("ground brown"), ramp("ground gold")
BLOOD_EDGE, FIRE_EDGE = BLOOD[0], CLOTH[0]
part, ground, dots, both_sides = SPELL.part, SPELL.ground, SPELL.dots, SPELL.both_sides


def battle_stance():
    """A horned steel helmet that stares at you."""

    def horns(c):
        for _ in both_sides(c):
            outer = bezier((5, 9), (10, 9.5), (10.5, 5), (8.6, 1))
            inner = bezier((8.6, 1), (8.6, 4.5), (7, 6), (4, 5.6))
            c.polygon(outer + inner, Along((5, 9), (9, 1), [0.35, 0.72, 0.99]))

    def helmet(c):
        dome = bezier((4.6, 10), (4.6, 1.6), (17.4, 1.6), (17.4, 10))
        jaw = [(17.4, 16), (14, 20.6), (12.2, 17), (9.8, 17), (8, 20.6), (4.6, 16)]
        c.polygon(dome + jaw, Along((5, 4), (17.5, 17), [0.92, 0.68, 0.44, 0.18]))
        c.polygon([(10, 3), (12, 3), (12.4, 14.5), (9.6, 14.5)], Along((9.6, 0), (12.4, 0), [0.99, 0.52]))
        c.polygon([(5.6, 10.2), (9.4, 11.2), (9.4, 13.2), (6.6, 12.8)], 0.02)
        c.polygon([(16.4, 10.2), (12.6, 11.2), (12.6, 13.2), (15.4, 12.8)], 0.02)
        c.line([(4.9, 8.7), (9.6, 9.7)], 1, 0.98)
        c.line([(12.4, 9.7), (17, 8.7)], 1, 0.5)

    icon = part(part(ground(RED_GROUND, 11, 10, 0.75, rays=8), horns, BONE), helmet, STEEL)
    icon = dots(icon, FIRE[4], (7, 11), (14, 11))
    return dots(icon, FIRE[2], (8, 12), (13, 12))


def charge():
    """A bull that runs at you, a golden ring in its nose."""
    icon = ground(RED_GROUND, 11, 12, 0.78)
    for y, start, end in ((3, 1, 6), (6, 0, 3), (4, 16, 21), (7, 19, 22), (18, 0, 4), (17, 18, 22)):
        icon[y, start:end, :3] = HIDE[4]  # the wind of its run

    def horns(c):
        for _ in both_sides(c):
            outer = bezier((4, 7), (8, 8), (10.4, 6), (9.8, 1.4))
            inner = bezier((9.8, 1.4), (9.2, 4), (7, 4.6), (3.6, 4))
            c.polygon(outer + inner, Along((4, 7), (10, 1), [0.3, 0.7, 0.99]))

    def head(c):
        for side in both_sides(c):
            c.polygon([(4, 8.4), (9.2, 8), (7.6, 11.4), (4.6, 11)], 0.28 if side > 0 else 0.42)
        skull = [
            *bezier((5.6, 6), (7, 3.6), (15, 3.6), (16.4, 6)),
            *bezier((16.4, 6), (17.2, 11), (14.6, 13), (14.4, 17)),
            *bezier((14.4, 17), (14.4, 20.6), (7.6, 20.6), (7.6, 17)),
            *bezier((7.6, 17), (7.4, 13), (4.8, 11), (5.6, 6)),
        ]
        c.polygon(skull, Along((6, 4), (16, 19), [0.86, 0.6, 0.4, 0.2]))
        c.polygon([(9, 4.4), (13, 4.4), (12, 12), (10, 12)], 0.8)
        c.circle(11, 17.4, (3.6, 2.5), 0.72)
        c.circle(9.4, 17, 0.8, 0.02)
        c.circle(12.6, 17, 0.8, 0.02)
        c.line([(6.8, 8.4), (9.6, 9.8)], 1.2, 0.08)
        c.line([(15.2, 8.4), (12.4, 9.8)], 1.2, 0.08)

    icon = part(part(icon, horns, BONE), head, HIDE)
    icon = dots(icon, FIRE[4], (7, 9), (14, 9))
    icon = dots(icon, FIRE[2], (8, 10), (13, 10))
    for x, y, tone in ((9, 19, 2), (9, 20, 3), (10, 21, 4), (11, 21, 5), (12, 20, 3), (12, 19, 2)):
        icon = dots(icon, GOLD[tone], (x, y))
    return icon


def execute():
    """An executioner's axe that comes down through a sweep of blood."""

    def sweep(c):
        over = bezier((1, 8), (3, 1), (13, -1), (20, 5))
        under = bezier((20, 5), (13, 2.6), (6, 4), (4, 11))
        c.polygon(over + under, Along((1, 9), (20, 4), [0.15, 0.6, 0.99]))

    def handle(c):
        c.line([(4, 20), (15.5, 6)], 2.6, 0.35)
        c.line([(3.7, 19.6), (15, 5.8)], 1, 0.9)

    def head(c):
        blade = [
            *bezier((11.6, 5.4), (8, 5.4), (5.4, 4.4), (3.8, 2.4)),
            *bezier((3.8, 2.4), (3.4, 8), (6.6, 13.4), (12, 14.2)),
            *bezier((12, 14.2), (11.4, 12), (12.6, 9.8), (14.6, 8.8)),
        ]
        c.polygon(blade, Along((4, 8), (14, 6), [0.99, 0.78, 0.48, 0.34, 0.24]))
        back = [
            *bezier((15.2, 3), (17, 3.4), (19, 2.8), (20.2, 1.6)),
            *bezier((20.2, 1.6), (21, 5), (20, 8.4), (17.6, 10)),
            *bezier((17.6, 10), (17.2, 8.4), (16.6, 7.6), (15.8, 7)),
        ]
        c.polygon(back, Along((15, 4), (20.5, 6), [0.3, 0.55, 0.92]))
        c.polygon([(12, 4), (15, 2), (18, 6), (15, 9)], Along((12, 3), (18, 8), [0.75, 0.28]))
        c.circle(15, 5.6, 1, 0.98)

    icon = part(ground(RED_GROUND, 13, 8, 0.75), sweep, BLOOD, None)
    icon = part(part(icon, handle, WOOD), head, STEEL)
    icon = dots(icon, BLOOD[2], (7, 12), (8, 17))
    icon = dots(icon, BLOOD[3], (4, 7), (5, 9), (6, 11), (8, 13), (8, 15), (5, 13))
    return dots(icon, BLOOD[4], (5, 10), (6, 12), (8, 16))


def overpower():
    """A steel fist that breaks through in a burst of fire."""

    def burst(c):
        points = []
        for spike in range(20):
            angle = spike * math.pi / 10 - 0.15
            reach = 12.4 if spike % 4 == 0 else 10.4 if spike % 2 == 0 else 6.4
            points.append((11.4 + math.cos(angle) * reach, 9.6 + math.sin(angle) * reach))
        c.polygon(points, Around(13, 9, 11, [0.99, 0.88, 0.74, 0.5, 0.2]))

    def cuff(c):
        c.polygon(
            [(6.4, 21.6), (6.8, 16.4), (15.6, 16.4), (16, 21.6)], Along((6.4, 0), (16, 0), [0.92, 0.58, 0.22])
        )
        c.line([(6.8, 17.2), (15.4, 17.2)], 0.9, 0.99)

    def fist(c):
        hand = [(4.4, 8), (5.4, 5.4), (16.6, 5), (18.4, 7.6), (18, 14), (15.4, 17), (7.4, 17), (4.6, 13.6)]
        c.polygon(hand, Along((5, 5), (17, 16), [0.62, 0.44, 0.16]))
        for finger in range(4):
            x, y = 4.7 + finger * 3.4, 5 + 0.35 * abs(finger - 1.5)
            c.rectangle(x, y, 2.7, 6.6, Along((0, 5), (0, 11.6), [0.99, 0.8, 0.55, 0.3]))
            c.rectangle(x, y, 0.8, 5.6, 0.97)
        c.line([(6, 14), (11.6, 13.2), (14.6, 14.2)], 2.6, 0.6)
        c.line([(6, 13.2), (11.4, 12.5)], 0.9, 0.97)
        for gap in range(3):
            c.line([(7.75 + gap * 3.4, 5.6), (7.75 + gap * 3.4, 11)], 0.55, 0.02)

    icon = part(ground(RED_GROUND, 12, 10, 0.75), burst, FIRE, FIRE_EDGE)
    return part(part(icon, cuff, GOLD), fist, STEEL)


def rend(size=None):
    """A jagged knife over the three cuts it has torn."""
    icon = ground(RED_GROUND, 10, 12, 0.75, size=size)
    for shift, length in ((0, 1), (4.6, 1.15), (9.2, 0.9)):
        x = 3 + shift

        def cut(c, x=x, length=length):
            left = bezier((x + 4, 3), (x + 3.6, 8), (x + 1.6, 13), (x - 1.6, 3 + 16 * length))
            right = bezier((x - 1.6, 3 + 16 * length), (x + 3, 14), (x + 5.6, 9), (x + 4, 3))
            c.polygon(left + right, Along((x, 3), (x + 3, 18), [0.55, 0.98, 0.5]))

        icon = part(icon, cut, BLOOD, BLOOD_EDGE)

    def blade(c):
        back = bezier((20.6, 1), (14, 1.6), (8.8, 6), (7.6, 12.6))
        teeth = [(10.8, 14.4), (13, 12.4), (12.4, 11.2), (15.2, 10.4), (14.6, 9.2)]
        teeth += [(17.2, 8.2), (16.6, 7), (19, 5.6), (18.6, 4.6)]
        c.polygon(back + teeth, Along((9, 5), (16, 11), [0.99, 0.8, 0.5, 0.34, 0.22]))
        c.line([(18.6, 2.6), (12.6, 6.4), (9.8, 12.4)], 0.8, 0.3)

    def guard(c):
        c.line([(6, 11.2), (12, 15.8)], 2, 0.62)
        c.line([(6, 10.8), (11.4, 15)], 0.8, 0.99)

    def grip(c):
        c.line([(8, 14.6), (4.4, 19.4)], 2.4, 0.4)
        c.line([(7.4, 14.6), (4, 19)], 0.8, 0.9)

    icon = part(part(part(icon, blade, STEEL), guard, GOLD), grip, WOOD)
    icon = part(icon, lambda c: c.circle(3.9, 20, 1.5, 0.8), GOLD)
    icon = dots(icon, BLOOD[3], (14, 15), (14, 17), (18, 12), (11, 18))
    icon = dots(icon, BLOOD[4], (14, 14), (18, 11), (11, 19))
    return dots(icon, BLOOD[5], (14, 16), (18, 13))


def slam():
    """A great sword driven into the ground, which cracks and throws up fire."""

    def cracks(c):
        for path in (
            [(11, 18), (6, 19), (3, 17.6), (0, 19)],
            [(11, 18), (15, 19.4), (18, 18), (22, 19.6)],
            [(9, 19), (7, 22)],
            [(13, 19), (15, 22)],
        ):
            c.line(path, 1.1, 0.8)

    def wave(c):
        for _ in both_sides(c):
            crest = [
                *bezier((1.6, 19), (4, 16.4), (6, 12), (10.6, 10.4)),
                *bezier((10.6, 10.4), (9, 13), (9.4, 15.4), (11, 17)),
                *bezier((11, 17), (7, 16.4), (4.4, 18), (1.6, 19)),
            ]
            c.polygon(crest, Along((2, 18), (10, 11), [0.98, 0.7, 0.25]))

    def blade(c):
        c.polygon(
            [(8.4, 7), (13.6, 7), (13, 15), (11, 19.4), (9, 15)],
            Along((8.4, 0), (13.6, 0), [0.99, 0.88, 0.42, 0.22]),
        )

    def guard(c):
        c.line([(5.6, 6.4), (16.4, 6.4)], 2, 0.6)
        c.line([(5.6, 5.8), (16, 5.8)], 0.8, 0.99)

    def grip(c):
        c.line([(11, 5), (11, 2)], 2.4, 0.45)
        c.line([(10.4, 5), (10.4, 2)], 0.8, 0.9)

    def pommel(c):
        c.circle(11, 1.6, 1.7, 0.7)
        c.circle(10.5, 1.1, 0.8, 0.99)

    icon = part(ground(BROWN_GROUND, 11, 16, 0.78), cracks, FIRE, EDGE)
    icon = part(part(icon, wave, FIRE, FIRE_EDGE), blade, STEEL)
    icon = part(part(part(icon, guard, GOLD), grip, WOOD), pommel, GOLD)
    return dots(icon, FIRE[4], (3, 12), (5, 8), (18, 7), (19, 12), (2, 15), (17, 10))


def victory_rush():
    """A red banner with a golden star in the light of the victory."""

    def pole(c):
        c.line([(4.6, 21), (4.6, 3)], 2, 0.4)
        c.line([(4.1, 21), (4.1, 3)], 0.8, 0.92)

    def banner(c):
        cloth = [
            *bezier((5.6, 3.4), (9, 1.6), (12, 5.4), (20.6, 3)),
            (18, 8.4),
            *bezier((20.8, 13.8), (13, 16.6), (10, 12.4), (5.6, 14.6)),
        ]
        c.polygon(cloth, Along((5.6, 0), (20.6, 0), [0.4, 0.78, 0.5, 0.28, 0.66, 0.36]))
        c.line([(5.8, 3.9), (9, 2.9), (13, 4.6), (19.6, 3.9)], 0.9, 0.98)

    def star(c):
        upper = [(12, 5), (13.1, 7.6), (15.8, 7.8), (13.7, 9.6), (14.4, 12.4)]
        lower = [(12, 10.8), (9.6, 12.4), (10.3, 9.6), (8.2, 7.8), (10.9, 7.6)]
        c.polygon(upper + lower, Along((8, 5), (16, 12), [0.99, 0.78, 0.45]))

    def tip(c):
        c.polygon([(4.6, -0.4), (6.4, 2), (4.6, 4), (2.8, 2)], Along((3, 0), (6, 4), [0.99, 0.4]))

    icon = part(ground(GOLD_GROUND, 12, 9, 0.78, rays=9), pole, WOOD)
    icon = part(part(icon, banner, CLOTH), star, GOLD, CLOTH[1])
    return part(icon, tip, GOLD)


def battle_shout(size=None):
    """A bearded warrior who roars, the shout ringing from his mouth."""

    def face(c):
        profile = [
            (4, 6),
            (13, 6),
            (13.4, 8.6),
            (16, 11.2),
            (13.6, 12.2),
            (13.6, 13.6),
            (8, 13.6),
            (8, 19),
            (4, 19),
        ]
        c.polygon(profile, Along((5, 7), (14, 14), [0.6, 0.9, 0.7]))

    def mouth(c):
        c.polygon([(9, 13), (13.6, 13), (13, 17), (9, 17)], 0.0)

    def beard(c):
        jaw = [
            (2, 9),
            (5.4, 9),
            (7.4, 13),
            (9.2, 16.4),
            (13.4, 16.6),
            (13.6, 19),
            (10.6, 22),
            (2.6, 22),
            (1, 16),
        ]
        c.polygon(jaw, Along((2, 12), (12, 21), [0.95, 0.66, 0.38]))

    def helmet(c):
        dome = bezier((1.6, 9), (0.8, 0), (12, -1.6), (13.8, 6))
        c.polygon([*dome, (7, 6.4), (5.6, 9.4)], Along((3, 1), (12, 9), [0.99, 0.78, 0.5, 0.3]))
        c.line([(6, 6.6), (13.8, 6)], 1.3, 0.85)

    def shout(c):
        for reach, tone in ((3, 0.95), (5.6, 0.7), (8, 0.45)):
            x = 14 + reach * 0.8
            c.line([(x - 1, 15 - reach), (x + 0.6, 15), (x - 1, 15 + reach)], 1.4, tone)

    icon = part(ground(RED_GROUND, 15, 14, rays=9, size=size), shout, FIRE, None)
    icon = part(part(part(icon, face, BONE), mouth, BLOOD, None), beard, WOOD)
    return dots(part(icon, helmet, STEEL), rgb(EDGE), (10, 8), (11, 8))


def bloodthirst():
    """Bared fangs, and the drop of blood they are after."""

    def maw(c):
        c.polygon([(0, 0), (22, 0), (22, 22), (0, 22)], 0.0)
        c.polygon(
            [(0, 0), (22, 0), (22, 5), (16, 6.6), (11, 5), (6, 6.6), (0, 5)],
            Along((0, 0), (20, 6), [0.6, 0.46, 0.3]),
        )
        c.polygon(
            [(0, 22), (22, 22), (22, 17.6), (16, 16.4), (11, 18), (6, 16.4), (0, 17.6)],
            Along((0, 17), (20, 22), [0.44, 0.26]),
        )

    def fangs(c):
        for x, top, length, width in (
            (2.2, 4.8, 4.4, 3),
            (6.4, 5.6, 9.4, 4),
            (15.6, 5.6, 9.4, 4),
            (19.8, 4.8, 4.4, 3),
        ):
            c.polygon(
                [(x - width / 2, top), (x + width / 2, top), (x, top + length)],
                Along((x - width / 2, 0), (x + width / 2, 0), [0.99, 0.85, 0.5]),
            )
        for x, foot, length in ((3.4, 18, 5), (11, 18.4, 3.4), (18.6, 18, 5)):
            c.polygon(
                [(x - 1.5, foot), (x + 1.5, foot), (x, foot - length)],
                Along((x - 1.5, 0), (x + 1.5, 0), [0.92, 0.45]),
            )

    def drop(c):
        shape = [
            *bezier((11, 5), (11.6, 8), (14, 9.4), (14, 11.8)),
            *bezier((14, 11.8), (14, 15.4), (8, 15.4), (8, 11.8)),
            *bezier((8, 11.8), (8, 9.4), (10.4, 8), (11, 5)),
        ]
        c.polygon(shape, Around(10, 11, 5, [0.99, 0.72, 0.5]))

    icon = part(ground(RED_GROUND, 11, 11), maw, CLOTH, None)
    return part(part(icon, fangs, BONE), drop, BLOOD)


def deep_wounds(size=None):
    """Three deep slashes, torn by one blow, that bleed."""

    def runs(c):
        for x, top, foot in ((3.6, 16, 20.4), (10.4, 15, 21), (17.6, 12, 18.6)):
            c.line([(x, top), (x, foot)], 1.8, 0.66)

    icon = part(ground(RED_GROUND, 11, 10, size=size), runs, BLOOD, BLOOD_EDGE)
    for x, top, foot in ((-0.6, 2.6, 17), (6, 0.8, 19.4), (12.6, 1.6, 17)):

        def slash(c, x=x, top=top, foot=foot):
            outer = bezier((x + 8.6, top), (x + 3.4, top + 4), (x + 1, foot - 7), (x + 1.6, foot))
            inner = bezier((x + 1.6, foot), (x + 5.4, foot - 5), (x + 7.4, top + 7), (x + 8.6, top))
            c.polygon(outer + inner, Along((x + 1.6, 9), (x + 7, 11), [0.99, 0.72, 0.5]))

        icon = part(icon, slash, CLOTH)
    return dots(icon, BLOOD[5], (3, 20), (10, 21), (17, 18))


def two_handed_weapon_specialization():
    """A great sword and a war hammer, crossed."""

    def sword(c):
        c.polygon(
            [(1.6, 1.4), (6, 2.4), (15.4, 12), (12, 15.4), (2.4, 6)],
            Along((6, 9), (10, 5), [0.4, 0.66, 0.99]),
        )
        c.line([(3, 3), (13, 13)], 0.9, 0.3)

    def guard(c):
        c.line([(10.6, 17.4), (17.4, 10.6)], 2, Along((10, 17), (17, 10), [0.6, 0.95]))

    def grip(c):
        c.line([(14.8, 14.8), (19.4, 19.4)], 2.2, 0.5)

    def shaft(c):
        c.line([(3, 20), (15, 7)], 2.4, Along((8, 12), (10, 14), [0.95, 0.4]))

    def head(c):
        c.polygon(
            [(10.4, 4.4), (14.4, 0.8), (21.2, 7.6), (17.6, 11.6)],
            Along((12, 2), (19, 10), [0.99, 0.72, 0.45, 0.25]),
        )
        c.line([(13, 6.8), (16.8, 3.2)], 1, 0.2)

    icon = part(ground(GOLD_GROUND, 11, 11, rays=9), sword, STEEL)
    icon = part(part(icon, guard, GOLD), grip, WOOD)
    icon = part(icon, lambda c: c.circle(19.6, 19.6, 1.5, 0.8), GOLD)
    return part(part(icon, shaft, WOOD), head, STEEL)


def draw():
    spells = (
        battle_shout,
        battle_stance,
        bloodthirst,
        charge,
        deep_wounds,
        execute,
        overpower,
        rend,
        slam,
        two_handed_weapon_specialization,
        victory_rush,
    )
    effects = (battle_shout, deep_wounds, rend)
    return {f"spell/{icon.__name__}": icon() for icon in spells} | {
        f"effect/{icon.__name__}": icon(EFFECT_SIZE) for icon in effects
    }
