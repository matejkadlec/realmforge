"""The icons of the player spells outside the two M1 trees, 22 x 22, and of the effect Fireball gives, 18 x 18 (RLM-702).

Arcane Missiles, Fireball, Reckless Strike, Shield Bash and the Human's Will To Survive, in the style of the Arms
Warrior's icons (arms_icons.py): one bold subject on a painted ground, light from the upper left. The ground is the
school's: violet for the arcane, ember red for fire, blood red and brown for steel, gold for a will that holds.

    uv run rf art draw spell_icons
"""

import math

from dwp import Along, Around, bezier

from realmforge_tools.art.draw import ramp
from realmforge_tools.art.icon_kit import EFFECT_SIZE, SPELL

STEEL, GOLD, FIRE, WOOD = ramp("icon steel"), ramp("icon gold"), ramp("icon fire"), ramp("icon wood")
ARCANE, CLOTH, BLOOD = ramp("icon arcane"), ramp("icon cloth"), ramp("icon blood")
ARCANE_GROUND, FIRE_GROUND = ramp("ground arcane"), ramp("ground fire")
RED_GROUND, BROWN_GROUND, GOLD_GROUND = ramp("ground red"), ramp("ground brown"), ramp("ground gold")
part, ground, dots = SPELL.part, SPELL.ground, SPELL.dots


def star(x, y, reach, hollow, spikes, turn=0.0):
    """The points of a burst round (x, y)."""
    points = []
    for step in range(spikes * 2):
        angle = turn + step * math.pi / spikes
        length = reach if step % 2 == 0 else hollow
        points.append((x + math.cos(angle) * length, y + math.sin(angle) * length))
    return points


def arcane_missiles():
    """Three darts of arcane light, the first ahead of the others."""
    icon = ground(ARCANE_GROUND, 13, 9, rays=7)
    for x, y, length in ((11, 3.4, 11), (18.6, 11, 11), (19.4, 2.6, 23)):

        def trail(c, x=x, y=y, length=length):
            far = (x - length * 0.71, y + length * 0.71)
            c.line([(x - 2, y + 2), far], (2.8, 0.9), Along((x, y), far, [0.8, 0.55, 0.25]))

        def dart(c, x=x, y=y):
            c.polygon([(x + 1.8, y - 1.8), (x - 4, y - 0.4), (x - 2.6, y + 2.6)], 0.99)
            c.polygon([(x + 1.8, y - 1.8), (x + 0.4, y + 4), (x - 2.6, y + 2.6)], 0.68)

        icon = part(part(icon, trail, ARCANE), dart, ARCANE)
    return dots(icon, ARCANE[5], (2, 9), (13, 20), (19, 18))


def fireball(size=None):
    """A ball of fire in flight, its flames torn off behind it."""

    def flames(c):
        tongues = [(15, 0.8), (8.6, 3), (9.6, 5.4), (3, 7.6), (6.4, 9.6), (0.4, 15.4), (5, 14.8), (0.6, 21.4)]
        tongues += [(7.4, 17.8), (7.2, 21.6), (12, 15.8), (14, 18.8), (16.6, 12.6), (21, 7)]
        c.polygon(tongues, Along((17, 5), (2, 20), [0.82, 0.6, 0.38, 0.12]))

    def heart(c):
        c.polygon(
            bezier((11, 4), (8, 9), (7, 12), (3.4, 17.6)) + bezier((3.4, 17.6), (10, 14), (14, 13), (18, 11)),
            0.72,
        )

    def ball(c):
        c.circle(15.2, 6.8, 5.4, Around(14.4, 5.8, 6.4, [0.99, 0.92, 0.76, 0.6]))

    icon = part(ground(FIRE_GROUND, 14, 8, size=size), flames, FIRE, CLOTH[0])
    icon = part(part(icon, heart, FIRE, None), ball, FIRE, FIRE[1])
    return dots(icon, FIRE[3], (3, 4), (18, 17), (11, 20))


def reckless_strike():
    """A sword swung with no thought of defence, its arc red behind it."""

    def arc(c):
        outer = bezier((3, 1.4), (14, -1.4), (23, 7), (20.4, 20.6))
        inner = bezier((20.4, 20.6), (18.6, 11), (13, 6), (3, 1.4))
        c.polygon(outer + inner, Along((3, 1), (20, 20), [0.99, 0.8, 0.5, 0.25]))

    def blade(c):
        c.polygon([(1.4, 2), (3, 7.6), (11.6, 16.2), (13.4, 14.4)], 0.62)
        c.polygon([(1.4, 2), (7, 3.6), (15.6, 12.2), (13.4, 14.4)], 0.99)
        c.line([(4, 4.6), (13, 13.6)], 0.9, 0.34)

    def guard(c):
        c.line([(10, 18), (17.4, 10.6)], 2.2, Along((10, 18), (17, 10), [0.55, 0.99]))

    def grip(c):
        c.line([(14.6, 15.2), (18.6, 19.2)], 2.4, 0.5)

    icon = part(ground(RED_GROUND, 13, 9), arc, CLOTH, BLOOD[0])
    icon = part(part(part(icon, grip, WOOD), blade, STEEL), guard, GOLD)
    icon = part(icon, lambda c: c.circle(19, 19.6, 1.5, 0.8), GOLD)
    return dots(icon, CLOTH[5], (3, 12), (6, 15), (5, 19), (2, 16))


def shield_bash():
    """A round shield slammed into its target, which rings in a burst of light."""

    def burst(c):
        c.polygon(star(16, 7, 10.4, 5, 9, 0.25), Around(16, 7, 10, [0.99, 0.85, 0.6, 0.3]))

    def rim(c):
        c.circle(9.4, 12.4, 8.6, Along((3, 6), (16, 19), [0.99, 0.72, 0.45, 0.25]))

    def boards(c):
        c.circle(9.4, 12.4, 6.4, Along((4, 7), (14, 18), [0.95, 0.68, 0.4]))
        for x in (6.4, 12.4):
            c.line([(x, 6), (x, 19)], 0.8, 0.1)

    def boss(c):
        c.circle(9.4, 12.4, 2.8, Around(8.4, 11.4, 4, [0.99, 0.75, 0.4]))

    icon = part(ground(BROWN_GROUND, 15, 8), burst, FIRE, CLOTH[0])
    return part(part(part(icon, rim, STEEL), boards, WOOD, None), boss, GOLD)


def will_to_survive():
    """A chain that snaps in a burst of golden light."""

    def burst(c):
        c.polygon(star(11, 11, 10.4, 3.4, 4, 0), Around(11, 11, 10, [0.99, 0.9, 0.6, 0.3]))
        c.circle(11, 11, 4.4, Around(11, 11, 5, [0.99, 0.85]))

    def half(c, x, y, turn):
        """A link torn open at its right end."""
        with c.moved(x, y, turn=turn):
            c.line([(4.4, -3.2), (-1, -3.6), (-3.6, -2.4), (-4.4, 0)], 2.5, 0.95)
            c.line([(-4.4, 0), (-3.6, 2.4), (-1, 3.6), (2.8, 3.4)], 2.5, 0.5)

    def whole(c, x, y, turn):
        """The next link, seen from its edge."""
        with c.moved(x, y, turn=turn):
            c.line([(-5, 0), (2.4, 0)], 2.6, Along((0, -1.3), (0, 1.3), [0.9, 0.4]))

    icon = part(ground(GOLD_GROUND, 11, 11, rays=10), burst, FIRE, None)
    for x, y, turn in ((6, 16, 45), (16, 6, 225)):
        icon = part(icon, lambda c, at=(x, y, turn): half(c, *at), STEEL)
        side = -1 if turn == 45 else 1
        icon = part(icon, lambda c, at=(x + side * 4, y - side * 4, turn): whole(c, *at), STEEL)
    return dots(icon, FIRE[5], (5, 6), (16, 15), (8, 4), (13, 18))


def draw():
    spells = (arcane_missiles, fireball, reckless_strike, shield_bash, will_to_survive)
    # Burning is Fireball's fire, so it shows the ball.
    return {f"spell/{icon.__name__}": icon() for icon in spells} | {"effect/burning": fireball(EFFECT_SIZE)}
