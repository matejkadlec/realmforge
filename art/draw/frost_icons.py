"""The Frost Mage's ten spell icons, 22 x 22, and the icons of the effects they give, 18 x 18 (RLM-702, RLM-675).

The set is the Arms Warrior's (arms_icons.py): one bold subject on a painted ground, light from the upper left. Here the
ground is a winter night and the subject is ice, pale at its lit side and deep blue at its dark one, so the ten are
told apart by their outline: a bolt, a fan, a star, a hand, a broken crystal, a cloud, a shield, a lance, a heart, and
Improved Frostbolt's greater bolt.

    uv run rf art draw frost_icons
"""

from dwp import Along, Around, bezier

from realmforge_tools.art.draw import ramp
from realmforge_tools.art.icon_kit import EFFECT_SIZE, SPELL

ICE, MANA, GOLD = ramp("icon ice"), ramp("icon mana"), ramp("icon gold")
FROST_GROUND = ramp("ground frost")
part, ground, dots, both_sides = SPELL.part, SPELL.ground, SPELL.dots, SPELL.both_sides


def crystal(c, x, y, length, width, turn):
    """A cut crystal whose tip points up before it is turned: a lit face, a dark face and a bright ridge between."""
    with c.moved(x, y, turn=turn):
        half, shoulder = width / 2, -length * 0.62
        c.polygon(
            [(0, -length), (-half, shoulder), (-half * 0.55, 0), (0, 0)],
            Along((-half, 0), (0, 0), [0.8, 0.94]),
        )
        c.polygon(
            [(0, -length), (half, shoulder), (half * 0.55, 0), (0, 0)], Along((0, 0), (half, 0), [0.56, 0.36])
        )


def frostbolt():
    """A jagged bolt of ice in flight, the cold streaming off behind it."""

    def stream(c):
        for start, end, width in (
            ((9, 7), (0, 13), 2.4),
            ((11, 12), (1, 21.6), 3.4),
            ((15, 14), (10, 22), 2.4),
        ):
            c.line([start, end], (width, 0.8), Along(start, end, [0.85, 0.55, 0.25]))

    def head(c):
        lit = [(20.8, 1.2), (13, 2.6), (12.4, 4.6), (8.6, 5), (9.2, 7.6), (5.4, 10), (9, 11.4), (8, 14)]
        c.polygon(lit, Along((7, 5), (14, 10), [0.99, 0.86, 0.72]))
        dark = [
            (20.8, 1.2),
            (19.4, 9),
            (17.4, 9.6),
            (17, 13.4),
            (14.4, 12.8),
            (12, 16.6),
            (10.6, 13),
            (8, 14),
        ]
        c.polygon(dark, Along((11, 9), (18, 14), [0.62, 0.45, 0.3]))

    icon = part(ground(FROST_GROUND, 14, 8), stream, ICE, None)
    icon = part(icon, head, ICE)
    return dots(icon, ICE[5], (3, 7), (19, 14), (16, 18))


def cone_of_cold():
    """A fan of ice that bursts from the lower left corner."""

    def breath(c):
        c.polygon(
            [(0, 22), (0, 6), (8, 1), (19, 2), (21, 13), (16, 22)], Around(0, 22, 26, [0.5, 0.34, 0.2, 0.08])
        )

    icon = part(ground(FROST_GROUND, 6, 16, reach=0.9), breath, ICE, None)
    for length, width, turn in ((19, 5, -9), (19, 5, -81), (25.6, 7, -45)):
        icon = part(icon, lambda c, size=(length, width, turn): crystal(c, 1, 21, *size), ICE)

    def source(c):
        c.circle(0, 22, 5.4, Around(0, 22, 6, [0.99, 0.84, 0.6]))

    icon = part(icon, source, ICE, None)
    icon = dots(icon, ICE[6], (8, 6), (15, 13), (11, 3), (18, 10))
    return dots(icon, ICE[4], (9, 9), (12, 12), (14, 1), (20, 7))


def frost_nova():
    """A ring of ice that breaks out of the ground on every side."""

    def ring(c):
        for spike in range(8):
            turn = spike * 45
            crystal(c, 11, 11, 10.6 if spike % 2 == 0 else 9.4, 4.4, turn)

    def core(c):
        c.circle(11, 11, 3.6, Around(10, 10, 4, [0.99, 0.9, 0.7]))

    icon = part(ground(FROST_GROUND, 11, 11, rays=8), ring, ICE)
    return part(icon, core, ICE, None)


def frostbite():
    """A hand that freezes from its fingertips down."""

    def hand(c):
        for x, top, foot in ((6.6, 5, 12), (10, 2.6, 12), (13.4, 3.4, 12), (16.6, 6.4, 13)):
            c.line(
                [(x, top + 1), (x + (11.5 - x) * 0.15, foot)],
                2.7,
                Along((x - 1.3, 0), (x + 1.3, 0), [0.9, 0.6, 0.4]),
            )
        c.line([(3, 11.4), (7.6, 16)], 2.8, Along((3, 13), (6, 11), [0.5, 0.9]))
        palm = [(5.4, 11), (17.8, 11.4), (17, 16.6), (14.8, 19), (14.8, 22), (7.8, 22), (7.8, 19), (5.6, 16)]
        c.polygon(palm, Along((6, 11), (17, 20), [0.86, 0.62, 0.4, 0.24]))
        c.line([(8, 14.8), (12, 13.8), (15.6, 14.6)], 0.9, 0.2)

    def frost(c):
        for x, top, foot in ((6.6, 5, 8.6), (10, 2.6, 7), (13.4, 3.4, 8), (16.6, 6.4, 9.8)):
            c.line([(x, top + 1), (x + 0.2, foot)], 2.9, Along((x - 1.4, 0), (x + 1.4, 0), [0.99, 0.86, 0.6]))
        c.line([(3, 11.4), (4.8, 13.2)], 3, 0.9)

    icon = part(ground(FROST_GROUND, 11, 9), hand, MANA)
    return part(icon, frost, ICE, None)


def shatter():
    """A great crystal split by a crack, a corner of it breaking off."""

    def body(c):
        c.polygon(
            [(8.6, 0.8), (2, 6), (2, 14.6), (8.6, 21), (8.6, 0.8)], Along((2, 4), (8, 16), [0.99, 0.84, 0.66])
        )
        c.polygon(
            [(8.6, 0.8), (14.4, 5.4), (12, 9.4), (13.6, 12), (10.4, 15.4), (11.4, 18.4), (8.6, 21)], 0.5
        )
        c.polygon([(8.6, 0.8), (14.4, 5.4), (8.6, 7.6), (2, 6)], Along((3, 5), (13, 4), [0.95, 0.72]))

    def corner(c):
        c.polygon(
            [(17.6, 6.6), (20.8, 10), (20, 16.4), (14.4, 20.4), (13.8, 17), (16.4, 13), (15, 10)],
            Along((14, 8), (20, 18), [0.66, 0.24]),
        )

    def cracks(c):
        c.line([(11.6, 9.4), (8, 11), (9, 13), (5, 14.6)], 1.1, 0.0)
        c.line([(8, 11), (5.6, 9)], 1, 0.0)

    icon = part(ground(FROST_GROUND, 14, 10, rays=7), body, ICE)
    icon = part(part(icon, corner, ICE), cracks, ICE, None)
    icon = dots(icon, ICE[6], (17, 3), (20, 5), (12, 20))
    return dots(icon, ICE[4], (19, 2), (16, 5), (18, 20), (14, 2))


def improved_frostbolt():
    """A heavier bolt that climbs over two golden chevrons."""

    def bolt(c):
        for side in both_sides(c):
            lit = side < 0
            c.polygon([(0, 7), (7, 8), (4.4, 9.8), (5, 13.4), (0, 11.6)], 0.76 if lit else 0.34)
            tones = [0.99, 0.86] if lit else [0.6, 0.42]
            c.polygon([(0, 0.6), (4.4, 6.2), (2.8, 11.4), (0, 14)], Along((0, 0), (4, 0), tones))

    icon = ground(FROST_GROUND, 11, 8, rays=9)
    for y in (17.6, 13.6):

        def chevron(c, y=y):
            for _ in both_sides(c):
                c.polygon(
                    [(0, y - 1), (9, y + 3), (9, y + 5), (0, y + 1.4)],
                    Along((0, y - 1), (0, y + 4), [0.95, 0.5]),
                )

        icon = part(icon, chevron, GOLD)
    return part(icon, bolt, ICE)


def blizzard():
    """A storm cloud that throws down blades of ice."""

    def blades(c):
        for x, y, length in ((6.6, 10, 9.6), (12.4, 11, 11.4), (18, 9.6, 9)):
            crystal(c, x, y, length, 3.8, 158)

    def cloud(c):
        for x, y, radius in ((5.4, 7.4, 4), (16.6, 7, 4), (11, 5, 4.6), (9, 8.4, 3.4), (14, 8.4, 3.4)):
            c.circle(x, y, radius, Around(x - 1.6, y - 2, radius * 1.7, [0.99, 0.78, 0.52, 0.34]))

    icon = part(ground(FROST_GROUND, 11, 14), blades, ICE)
    icon = part(icon, cloud, MANA)
    return dots(icon, ICE[6], (2, 14), (8, 20), (20, 19), (14, 13), (1, 19))


def ice_barrier(size=None):
    """A shield cut from one piece of ice, a snow crystal in its field."""

    def shield(c):
        for side in both_sides(c):
            lit = side < 0
            c.polygon([(0, 1.4), (9, 3.2), (8.8, 11), (5.4, 17), (0, 20.8)], 0.86 if lit else 0.42)
            c.polygon([(0, 4), (6.6, 5.2), (6.4, 10.6), (4, 15), (0, 17.8)], 0.4 if lit else 0.2)
            c.line([(0, 1.9), (8.6, 3.6)], 1.1, 0.99 if lit else 0.72)

    def flake(c):
        for turn in (0, 60, 120):
            with c.moved(11, 10.4, turn=turn):
                c.line([(0, -5), (0, 5)], 1.3, 0.99)
        c.circle(11, 10.4, 1.7, 0.99)

    icon = part(ground(FROST_GROUND, 11, 10, rays=10, size=size), shield, ICE)
    return part(icon, flake, ICE, None)


def ice_lance():
    """A barbed lance of ice that strikes down from the sky."""

    def shaft(c):
        c.line([(8, 14), (22, 0)], 2.6, Along((13, 6), (15.6, 8.6), [0.99, 0.66, 0.3]))

    def head(c):
        c.polygon(
            [(1, 21), (3, 10.6), (6.4, 12), (8.6, 7.6), (11.4, 10.6)], Along((3, 11), (8, 15), [0.99, 0.8])
        )
        c.polygon(
            [(1, 21), (11.4, 10.6), (14.4, 13.4), (10, 15.6), (11.4, 19)],
            Along((7, 15), (11, 18), [0.56, 0.3]),
        )

    icon = part(ground(FROST_GROUND, 7, 15, rays=9), shaft, ICE)
    icon = part(icon, head, ICE)
    icon = dots(icon, ICE[6], (1, 13), (8, 20), (0, 17), (4, 21))
    return dots(icon, ICE[4], (15, 17), (4, 6), (18, 9), (12, 4))


def icy_veins(size=None):
    """A heart of ice with the cold glowing in its veins."""

    def heart(c):
        shape = [
            *bezier((11, 6.4), (9, 0.6), (1.2, 1), (1.4, 8)),
            *bezier((1.4, 8), (1.8, 13.6), (7, 17), (11, 20.8)),
            *bezier((11, 20.8), (15, 17), (20.2, 13.6), (20.6, 8)),
            *bezier((20.6, 8), (20.8, 1), (13, 0.6), (11, 6.4)),
        ]
        c.polygon(shape, Along((3, 3), (18, 17), [0.78, 0.55, 0.38, 0.2]))

    def veins(c):
        c.line([(11, 7.6), (10.4, 11), (11.4, 14), (11, 18)], 1.4, 0.99)
        c.line([(10.4, 10.6), (7.4, 9), (5.6, 5.6)], 1.2, 0.95)
        c.line([(7.4, 9), (4, 10)], 1, 0.9)
        c.line([(11.2, 13), (14.6, 10.6), (15.4, 6)], 1.2, 0.95)
        c.line([(14.6, 10.6), (18, 9.6)], 1, 0.9)
        c.line([(11.4, 14.6), (7.6, 13.4)], 1, 0.9)

    icon = part(ground(FROST_GROUND, 11, 10, rays=8, size=size), heart, MANA)
    return part(icon, veins, ICE, None)


def draw():
    spells = (
        blizzard,
        cone_of_cold,
        frost_nova,
        frostbite,
        frostbolt,
        ice_barrier,
        ice_lance,
        icy_veins,
        improved_frostbolt,
        shatter,
    )
    effects = (ice_barrier, icy_veins)
    return {f"spell/{icon.__name__}": icon() for icon in spells} | {
        f"effect/{icon.__name__}": icon(EFFECT_SIZE) for icon in effects
    }
