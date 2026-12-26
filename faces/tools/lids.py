from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

import head

KNOTS = np.linspace(-0.011, 0.012, 9)
SIDES = ("left_eye", "right_eye")


def outlined():
    rest, skin, side = head.rest, head.skin, 400
    middle, reach = rest[head.groups["left_eye"]].mean(0), 0.018
    deep, kind = np.full((side, side), -1.0), np.zeros((side, side), int)
    across = np.linspace(-reach, reach, side)
    faces = head.faces[~head.groups["eye_exteriors"][head.faces].any(1)]
    middles = rest[faces].mean(1) - middle
    for face in faces[(np.abs(middles[:, :2]) < 0.022).all(1) & (middles[:, 2] > -0.02)]:
        p = rest[face] - middle
        (ax, ay), (bx, by), (cx, cy) = (p[:, :2] / reach * 0.5 + 0.5) * (side - 1)
        whole = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        left, right, low, high = (int(v) for v in np.clip([min(ax, bx, cx), max(ax, bx, cx) + 1, min(ay, by, cy), max(ay, by, cy) + 1], 0, side - 1))
        if abs(whole) < 1e-9 or right < left or high < low:
            continue
        x, y = np.meshgrid(np.arange(left, right + 1), np.arange(low, high + 1))
        u, v = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / whole, ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / whole
        z = u * p[0, 2] + v * p[1, 2] + (1 - u - v) * p[2, 2]
        seen = (u > -1e-3) & (v > -1e-3) & (u + v < 1.001) & (z > deep[y, x])
        deep[y[seen], x[seen]], kind[y[seen], x[seen]] = z[seen], 2 if head.groups["eyes"][face].all() else 1
    close = np.flatnonzero(skin & (np.linalg.norm(rest - middle, axis=1) < 0.017) & (rest[:, 2] > 0.09))
    tree, lines = cKDTree(rest[close, :2] - middle[:2]), ([], [])
    for column in range(side):
        ball = np.flatnonzero(kind[:, column] == 2)
        if len(ball) < 6:
            continue
        for line, edge, way in ((lines[0], ball.max(), 1), (lines[1], ball.min(), -1)):
            spot = np.array([across[column], across[edge] + way * 0.0002])
            near = close[tree.query_ball_point(spot, 0.0012)]
            if len(near):
                line.append(near[np.argmax(rest[near, 2] - 3 * np.linalg.norm(rest[near, :2] - middle[:2] - spot, axis=1))])
    return [np.array(list(dict.fromkeys(line))) for line in lines]


@lru_cache
def edges():
    left = outlined()
    return left, [np.array(head.mirrored(line)) for line in left]


def opened(points):
    balls, heights = [], []
    for side, name, lines in zip((1, -1), SIDES, edges()):
        middle = points[head.groups[name]].mean(0)
        balls.append(middle)
        for line in lines:
            across, high = (points[line, 0] - middle[0]) * side, points[line, 1] - middle[1]
            order = np.argsort(across)
            knots = np.exp(-(((KNOTS[:, None] - across[order]) / 0.0011) ** 2)) + 1e-9
            heights.append((knots @ high[order]) / knots.sum(1))
    return np.array(balls), np.concatenate(heights)


def slides():
    rest, names, fields = head.rest, [], []
    middle = rest[head.groups["left_eye"]].mean(0)
    from_ball = (rest - middle) * [1, 1, 1]
    near = head.skin & (np.linalg.norm(from_ball, axis=1) < 0.026) & (rest[:, 2] > 0.085)
    spin = np.stack([np.zeros(len(rest)), from_ball[:, 2], -from_ball[:, 1]], 1)
    spin /= np.linalg.norm(spin[:, 1:], axis=1, keepdims=True) + 1e-9
    upper, lower = (rest[line] - middle for line in edges()[0])
    high, low = (np.interp(from_ball[:, 0], *line[np.argsort(line[:, 0])][:, :2].T) for line in (upper, lower))
    split, spread = 0.5 * (high + low), (np.clip(high - low, 0, None) / (high - low)[near].max()) ** 0.8
    for title, line, way, reach in (("Upper", upper, 1, 0.0075), ("Lower", lower, -1, 0.0070)):
        order = np.argsort(line[:, 0])
        above = (from_ball[:, 1] - np.interp(from_ball[:, 0], line[order, 0], line[order, 1])) * way
        own = (from_ball[:, 1] - split) * way > 0
        fall = np.where(above < 0.0015, 1, np.clip(1 - (above - 0.0015) / reach, 0, 1)) ** 2
        for name, at in (("inside", -0.0065), ("middle", 0.0), ("outside", 0.0070)):
            field = spin * (np.exp(-(((from_ball[:, 0] - at) / 0.0042) ** 2)) * fall * near * own * spread)[:, None] * 0.0014
            other = np.zeros_like(field)
            other[head.mirrored(np.arange(len(rest)))] = field * [-1, 1, 1]
            names.append(f"Eyelids: {title}, {name}")
            fields.append(field + other)
    order = np.argsort(upper[:, 0])
    above = from_ball[:, 1] - np.interp(from_ball[:, 0], upper[order, 0], upper[order, 1])
    for name, at, high, way in (("Hood, middle", 0.0, 0.0055, (0, -0.8, 0.6)), ("Hood, outside", 0.0085, 0.0050, (0, -0.8, 0.6)), ("Fold, inside", -0.0070, 0.0035, (0, 0.3, -0.95)), ("Fold, middle", 0.0010, 0.0045, (0, 0.3, -0.95))):
        pull = np.exp(-(((from_ball[:, 0] - at) / 0.0060) ** 2) - ((above - high) / 0.0024) ** 2) * np.clip((above - 0.0008) / 0.0016, 0, 1) * near
        field = pull[:, None] * np.array(way) * 0.0012
        other = np.zeros_like(field)
        other[head.mirrored(np.arange(len(rest)))] = field
        names.append(f"Eyelids: {name}")
        fields.append(field + other)
    return names, np.stack(fields)
