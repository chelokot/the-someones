from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator

import head

AROUND, BODY, COLLAR = 160, 56, 22
RINGS = BODY + COLLAR
HIGH = np.array([-0.140, -0.080, -0.010, 0.030, 0.058, 0.078, 0.094, 0.108, 0.120, 0.131])
WIDE = np.array([0.178, 0.184, 0.194, 0.201, 0.201, 0.193, 0.178, 0.161, 0.147, 0.135])
DEEP = np.array([0.120, 0.118, 0.114, 0.109, 0.103, 0.097, 0.090, 0.084, 0.080, 0.0770])
AHEAD = np.array([0.012, 0.009, 0.002, -0.003, -0.007, -0.010, -0.011, -0.012, -0.012, -0.012])
MIDDLE = np.array([0.0, 0.0, -0.012])
turn = np.linspace(0, 2 * np.pi, AROUND, endpoint=False)
front = np.cos(turn)
top = 0.1745 - 0.0165 * np.clip(front + 0.25, 0, 1.25) ** 1.5 / 1.25 ** 1.5
ring, step = np.meshgrid(np.arange(RINGS - 1), np.arange(AROUND), indexing="ij")
a, b = ring * AROUND + step, ring * AROUND + (step + 1) % AROUND
faces = np.concatenate([np.stack([a, b, b + AROUND], -1).reshape(-1, 3), np.stack([a, b + AROUND, a + AROUND], -1).reshape(-1, 3)])
up = np.repeat(np.r_[np.linspace(0, 0.7, BODY), 0.7 + 0.3 * np.arange(1, COLLAR + 1) / COLLAR], AROUND)


def trunk():
    share = np.linspace(0, 1, BODY)
    along = PchipInterpolator(np.linspace(0, 1, len(HIGH)), np.arange(len(HIGH)))(share)
    high, wide, deep, ahead = (PchipInterpolator(np.arange(len(HIGH)), row)(along) for row in (HIGH, WIDE, DEEP, AHEAD))
    side, power = np.sin(turn), 2 / (2.0 + 0.7 * np.clip(1 - share * 1.0, 0, 1))[:, None]
    x = wide[:, None] * np.sign(side) * np.abs(side) ** power
    z = ahead[:, None] + deep[:, None] * np.sign(front) * np.abs(front) ** power
    y = high[:, None] - (0.012 + 0.006 * share[:, None] ** 6) * np.clip(front, 0, 1) ** 2 + 0.010 * np.clip(-front, 0, 1) ** 2 * share[:, None]
    return np.stack([x, np.broadcast_to(y, x.shape), z], -1)


@lru_cache
def held():
    near = head.faces[(head.skin[head.faces] & (head.rest[head.faces][..., 1] < 0.21)).all(1)]
    corner = head.rest[near]
    first, second = corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    corners, shares = [], []
    for low in (0.010, 0.0):
        for angle, high in zip(turn, top - low):
            way, start = np.array([np.sin(angle), 0, np.cos(angle)]), MIDDLE + [0, high, 0]
            cross = np.cross(way, second)
            whole = (first * cross).sum(1)
            whole = np.where(np.abs(whole) < 1e-15, 1e-15, whole)
            gap = start - corner[:, 0]
            u, other = (gap * cross).sum(1) / whole, np.cross(gap, first)
            v, far = other @ way / whole, (second * other).sum(1) / whole
            hits = np.flatnonzero((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (far > 0.01))
            k = hits[np.argmin(far[hits])]
            corners.append(near[k])
            shares.append([1 - u[k] - v[k], u[k], v[k]])
    return np.array(corners), np.array(shares)


body = trunk()


def bust(points):
    corners, shares = held()
    low, high = np.einsum("nk,nkc->nc", shares, points[corners]).reshape(2, AROUND, 3)
    way = np.stack([np.sin(turn), np.zeros(AROUND), np.cos(turn)], 1)
    knots = np.stack([body[-4], body[-1], low + way * 0.0060, high + way * 0.0042, high + way * 0.0036 + [0, 0.0016, 0], high + way * 0.0014 + [0, 0.0012, 0]])
    along = PchipInterpolator([-1.5, 0, 0.62, 0.90, 0.95, 1.0], knots)(np.arange(1, COLLAR + 1) / COLLAR)
    full = np.concatenate([body, along]).reshape(-1, 3)
    corner = full[faces]
    area = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    normals = np.stack([np.bincount(faces.ravel(), np.repeat(area[:, k], 3), len(full)) for k in range(3)], 1)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return full, normals * np.sign((normals[: BODY * AROUND] * (full[: BODY * AROUND] - [0, 0.02, 0])).sum(1).mean())
