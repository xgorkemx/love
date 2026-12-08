"""Timing helpers for the procedural creature actions (build_creatures.py,
build_monsters.py). An attack is built from phases on the normalised time
t (0..1 over the action):

  wind-up      the creature gathers itself (crouch, rear, raise, cock)
  strike       fast, with an overshoot (back easing), landing at HIT
  follow       the bite thrashes, the sting quivers, the body squashes
  recovery     a slow ease back to the rest pose

The game applies the damage at the same moment (CreatureModel.HIT_TIME).
"""
import math


def c01(x):
    return max(0.0, min(1.0, x))


def sm(x):
    """Smoothstep 0..1."""
    x = c01(x)
    return x * x * (3.0 - 2.0 * x)


def ph(t, a, b):
    """Progress of t through [a, b], 0..1."""
    return c01((t - a) / (b - a))


def back(x, s=1.9):
    """Ease-out with an overshoot (goes a little past 1, then settles)."""
    x = c01(x) - 1.0
    return x * x * ((s + 1.0) * x + s) + 1.0


def env(t, a, b, c, d, rise=sm):
    """0 before a, rises to 1 at b, holds, falls back to 0 between c and d."""
    return rise(ph(t, a, b)) * (1.0 - sm(ph(t, c, d)))


def snap(t, a, b, c, d):
    """A strike: a fast rise with an overshoot (a..b), then a slow fall."""
    return env(t, a, b, c, d, rise=back)


def wobble(t, a, b, cycles):
    """A shake (thrash, quiver) between a and b that fades in and out."""
    if t <= a or t >= b:
        return 0.0
    k = ph(t, a, b)
    return math.sin(k * cycles * 2.0 * math.pi) * env(t, a, a + (b - a) * 0.15, b - (b - a) * 0.4, b)
