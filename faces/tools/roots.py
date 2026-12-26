import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import bust
import head

CENTRE = np.array([0.0, 0.315, 0.02])
ROW = 128
KNOTS = 32
TURNS, RISES = 160, 96
LEADS = 260
rest, skin = head.rest, head.skin
flesh = skin & ~head.groups["ears"]


def rise(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


hairline = PchipInterpolator([0, 0.35, 0.60, 0.82, 1.02, 1.14, 1.22, 1.36, 1.46, 1.75, 1.92, 2.08, 2.4, np.pi], [0.3700, 0.3725, 0.3710, 0.3520, 0.3340, 0.3000, 0.2780, 0.2780, 0.3110, 0.3140, 0.2900, 0.2660, 0.2450, 0.2360])
lip_points = cKDTree(rest[(head.groups["upper_lip"] | head.groups["lower_lip"]) & skin])
nose_points = cKDTree(rest[head.groups["nose_region"] & skin])


def scalp(p):
    x = np.abs(p[:, 0])
    turn = np.arctan2(x, p[:, 2] - CENTRE[2])
    lift = np.arcsin(np.clip((p[:, 1] - CENTRE[1]) / np.linalg.norm(p - CENTRE, axis=1), -1, 1))
    crown = rise(0.55, 1.0, lift)
    front = rise(1.05, 0.55, turn) * rise(0.012, 0.055, p[:, 2])
    zones = np.stack([front, crown * (1 - front), (1 - crown) * rise(2.35, 1.95, turn) * (1 - front), (1 - crown) * rise(1.95, 2.35, turn) * rise(0.262, 0.295, p[:, 1]), (1 - crown) * rise(1.95, 2.35, turn) * rise(0.295, 0.262, p[:, 1])], 1)
    return zones / (zones.sum(1, keepdims=True) + 1e-9), p[:, 1] - hairline(np.clip(turn, 0, np.pi)), turn


def beard(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    lips = rise(0.0008, 0.0030, lip_points.query(p)[0])
    nose = rise(0.0002, 0.0025, nose_points.query(p)[0])
    front = rise(0.055, 0.075, z)
    cheek_line = np.interp(x, [0, 0.030, 0.045, 0.060, 0.075], [0.216, 0.226, 0.240, 0.262, 0.290])
    jaw_line = np.interp(x, [0, 0.02, 0.04, 0.056, 0.066], [0.187, 0.189, 0.197, 0.208, 0.222])
    face = rise(0.018, 0.030, z)
    lip = rise(0.038, 0.031, x) * rise(0.2150, 0.2230, y) * rise(0.2590, 0.2545, y) * front * np.maximum(rise(0.2350, 0.2375, y), rise(0.0245, 0.0275, x))
    chin = rise(0.040, 0.029, x) * rise(0.2275, 0.2235, y) * rise(0.176, 0.184, y) * front
    under = rise(jaw_line + 0.002, jaw_line - 0.006, y)
    jaw = rise(0.020, 0.032, x) * rise(cheek_line + 0.004, cheek_line - 0.004, y) * (1 - under) * face * (1 - lip)
    cheek = rise(0.028, 0.038, x) * rise(cheek_line - 0.004, cheek_line + 0.004, y) * rise(cheek_line + 0.030, cheek_line + 0.012, y) * face * rise(0.0, 0.004, 0.272 - y + 0.02 * (x > 0.06))
    neck = under * rise(0.150, 0.166, y) * rise(-0.005, 0.02, z) * (1 - chin)
    return np.stack([lip, chin * (1 - lip), jaw, cheek, neck], 1) * (lips * nose)[:, None]


brow_inner, brow_outer = 0.0125, 0.0560


browline = PchipInterpolator([0, 0.0125, 0.024, 0.034, 0.043, 0.050, 0.056, 0.062], [0.3180, 0.3185, 0.3195, 0.3205, 0.3208, 0.3200, 0.3180, 0.3140])


def brow(p):
    x = np.abs(p[:, 0])
    return (x - brow_inner) / (brow_outer - brow_inner), p[:, 1] - browline(np.clip(x, 0, 0.062))


def scatter(weight, count, dice):
    faces = head.faces[(flesh[head.faces]).all(1)]
    corner = rest[faces]
    area = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1)
    chance = area * weight(corner.mean(1))
    chosen = dice.choice(len(faces), count, p=chance / chance.sum())
    u, v = dice.random((2, count))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    return faces[chosen], np.stack([1 - u - v, u, v], 1)


def lash_line(side, upper):
    mid = np.array([0.0308, 0.3032, 0.0997])
    p = rest * [side, 1, 1]
    reach = np.linalg.norm(p - mid, axis=1)
    near = flesh & (reach > 0.0148 if upper else reach > 0.0143) & (reach < 0.0185) & (p[:, 2] > mid[2] + 0.004)
    rows = np.flatnonzero(near)
    x = p[rows, 0]
    found = []
    for at in np.linspace(mid[0] - 0.0070, mid[0] + 0.0108, 18):
        line = 0.3014 - (at - mid[0]) * 0.06
        close = rows[np.abs(x - at) < 0.0010]
        close = close[p[close, 1] > line] if upper else close[p[close, 1] <= line]
        if len(close):
            found.append(close[np.argmin(p[close, 1])] if upper else close[np.argmax(p[close, 1])])
    return np.array(found)


def spaced(spots, count):
    chosen, reach = [int(np.argmax(spots[:, 1]))], np.full(len(spots), np.inf)
    for _ in range(count - 1):
        reach = np.minimum(reach, ((spots - spots[chosen[-1]]) ** 2).sum(1))
        chosen.append(int(np.argmax(reach)))
    return np.array(chosen)


def sheet(*columns):
    full = np.zeros((-(-len(columns[0]) // ROW) * ROW, 4), np.float32)
    full[:len(columns[0])] = np.stack(columns, 1)
    return full


class Planted:
    def __init__(self, corners, shares):
        self.corners, self.shares, self.count = corners, shares, len(corners)
        self.rest = self.place(rest)

    def place(self, points):
        return np.einsum("nk,nkc->nc", self.shares, points[self.corners])


def plant(guides=2400, hairs=60000, beards=12000, brows=6000, seed=3):
    dice = np.random.default_rng(seed)
    hairy = lambda p: (scalp(p)[1] > -0.020) * 1.0
    corners, shares = scatter(hairy, 16000, dice)
    first = spaced(np.einsum("nk,nkc->nc", shares, rest[corners]), guides)
    where = [(corners[first], shares[first]), scatter(lambda p: beard(p).sum(1).clip(0, 1), beards, dice)]
    def near_brow(p):
        along, across = brow(p)
        return ((along > -0.18) & (along < 1.2) & (np.abs(across) < 0.0165) & (p[:, 2] > 0.06)) * 1.0
    where.append(scatter(near_brow, brows, dice))
    kinds = [np.zeros(guides), np.ones(beards), np.full(brows, 2.0)]
    for upper, count in ((True, 170), (False, 80)):
        for side in (1, -1):
            line = lash_line(side, upper)
            along = np.linspace(0, len(line) - 1.001, count) + dice.normal(size=count) * 0.03
            along = np.clip(along, 0, len(line) - 1.001)
            low = along.astype(int)
            where.append((np.stack([line[low], line[low + 1], line[low]], 1), np.stack([1 - (along - low), along - low, np.zeros(count)], 1)))
            kinds.append(np.full(count, 3.0 if upper else 4.0))
    kind = np.concatenate(kinds)
    order = np.concatenate([np.flatnonzero(kind == 0), *(dice.permutation(np.flatnonzero(kind == k)) for k in range(1, 5))])
    kind, led = kind[order], Planted(np.concatenate([w[0] for w in where])[order], np.concatenate([w[1] for w in where])[order])
    at, bearded = led.rest, kind == 1
    zones, line, turn = scalp(at)
    zones[bearded] = beard(at[bearded])
    along, across = brow(at)
    lead = np.arange(led.count)
    lead[:guides] = cKDTree(at[:LEADS]).query(at[:guides])[1]
    if beards:
        rows = np.flatnonzero(bearded)
        lead[rows] = rows[:260][cKDTree(at[rows[:260]]).query(at[rows])[1]]
    chance = dice.random((2, led.count))
    led.fixed = [sheet(*zones.T[:4]), sheet(zones[:, 4], np.where(kind == 2, along, line), lead, chance[1]), sheet(*at.T, np.where(kind == 2, across, turn))]
    led.living = lambda points, normals: (sheet(*led.place(points).T, chance[0]), sheet(*unit(led.place(normals)).T, kind))
    led.spans = {k: (int(np.flatnonzero(kind == k)[0]), int((kind == k).sum())) for k in range(5) if (kind == k).any()}
    crowd = Planted(*scatter(hairy, hairs, dice))
    zones, line, turn = scalp(crowd.rest)
    reach, near = cKDTree(at[:guides]).query(crowd.rest, k=3)
    share = np.exp(-(reach / 0.0035) ** 2) + 1e-6
    share /= share.sum(1, keepdims=True)
    luck = dice.random((2, hairs))
    crowd.fixed = [sheet(*zones.T[:4]), sheet(zones[:, 4], line, luck[1], near[:, 0]), sheet(*crowd.rest.T, turn), sheet(near[:, 1], near[:, 2], share[:, 0], share[:, 1])]
    crowd.living = lambda points, normals: (sheet(*crowd.place(points).T, luck[0]),)
    return led, crowd


def unit(ways):
    return ways / np.linalg.norm(ways, axis=1, keepdims=True)


turns, rises = np.meshgrid((np.arange(TURNS) + 0.5) / TURNS * 2 * np.pi - np.pi, (np.arange(RISES) + 0.5) / RISES * np.pi)
ways = np.stack([np.sin(turns) * np.sin(rises), np.cos(rises), np.cos(turns) * np.sin(rises)], -1).reshape(-1, 3)
hull = np.flatnonzero(flesh & (rest[:, 1] > 0.10))
worn = bust.bust(rest)[0]
worn = worn[(worn[:, 1] > -0.05) & (worn[:, 1] < 0.150)]
apart = np.concatenate([rest[hull], worn]) - CENTRE
distance = np.linalg.norm(apart, axis=1)
reached, near = cKDTree(apart / distance[:, None]).query(ways, k=24)
heavy = np.exp(-(reached / 0.035) ** 2) * np.exp((distance[near] - distance[near].max(1, keepdims=True)) / 0.012) + 1e-9
heavy /= heavy.sum(1, keepdims=True)


def shell(points):
    r = np.linalg.norm(np.concatenate([points[hull], bust.bust(points)[0]]) - CENTRE, axis=1)
    return (r[near] * heavy).sum(1).reshape(RISES, TURNS).astype(np.float32)
