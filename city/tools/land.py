"""The land the city stands on: hills, the river and the bay, in metres, x to the east and y to the north."""
import json
import math
import random

import contourpy
import numpy as np
from shapely import affinity, make_valid
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon, box
from shapely.ops import polygonize, substring, unary_union
from shapely.strtree import STRtree

random.seed(14)
WIDE, TALL = 3600, 2600
FRAME = box(0, 0, WIDE, TALL)
OUTER = box(-160, -160, WIDE + 160, TALL + 160)


def smooth(points, step=12):
    p = np.array([points[0]] + list(points) + [points[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(np.hypot(*(c - b)) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return [tuple(q) for q in out]


def parts(shape, kind="Polygon"):
    if shape.is_empty:
        return []
    if shape.geom_type == kind:
        return [shape]
    return [g for g in getattr(shape, "geoms", []) for g in parts(g, kind)]


# ---------------------------------------------------------------- land and water

RIVER = smooth([(1180, 2790), (1120, 2460), (930, 2160), (850, 1810), (960, 1470), (1270, 1215), (1690, 1085), (2120, 1015), (2480, 905), (2790, 690), (3010, 420), (3200, 160), (3300, -200)])


def river_width(i):
    t = i / (len(RIVER) - 1)
    return 44 + 34 * min(1, t / .5) + 120 * max(0, (t - .66) / .34) ** 1.6


RIVER_BED = unary_union([LineString(RIVER[i:i + 2]).buffer((river_width(i)) / 2) for i in range(len(RIVER) - 1)])
BAY = Polygon(smooth([(2890, -200), (2960, 60), (3060, 300), (3170, 420), (3330, 470), (3520, 455), (3800, 500)]) + [(3800, -200)])
ISLAND = Polygon()
DOCKS = [affinity.rotate(box(3130 + 150 * i, 440, 3190 + 150 * i, 690), -8, origin=(3300, 470)) for i in range(3)]
SLIPS = [affinity.rotate(box(2590, 480 - 92 * i, 2830 + 50 * i, 524 - 92 * i), -38 + 6 * i, origin=(2850, 500 - 92 * i)) for i in range(3)]
CUT = Polygon([(2553, 860), (2577, 860), (2581, 1062), (2557, 1064)])
WATER = unary_union([RIVER_BED, BAY, *DOCKS, *SLIPS, CUT]).buffer(3).buffer(-3)


def height(x, y):
    hill = 50 * np.exp(-(((x - 420) / 250) ** 2 + ((y - 1950) / 260) ** 2)) + 30 * np.exp(-(((x - 180) / 330) ** 2 + ((y - 1560) / 330) ** 2)) + 24 * np.exp(-(((x - 160) / 300) ** 2 + ((y - 2420) / 260) ** 2))
    hill = hill + 2.6 * np.sin(x / 71 + 1) * np.cos(y / 94) * np.clip(hill / 16, 0, 1) + 3.4 * np.sin((x + y) / 133) * np.clip(hill / 16, 0, 1)
    rock = 17 * np.exp(-(((x - 1175) / 95) ** 2 + ((y - 1475) / 80) ** 2))
    rise = 24 * np.clip((y - 1500) / 1200, 0, 1) ** 1.3 + 13 * np.exp(-(((x - 420) / 420) ** 2 + ((y - 640) / 330) ** 2))
    ridge = 15 * np.exp(-(((x - 1950) / 380) ** 2 + ((y - 2330) / 200) ** 2))
    return 4 + hill + rock + rise + ridge


gx, gy = np.meshgrid(np.arange(-160, WIDE + 170, 20), np.arange(-160, TALL + 170, 20))
CONTOURS = contourpy.contour_generator(gx, gy, height(gx, gy))


def contour(level):
    return [LineString(l) for l in CONTOURS.lines(level) if len(l) > 3]
