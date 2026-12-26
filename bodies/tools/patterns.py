import numpy as np

from scipy.spatial import cKDTree

from cloth import Cloth, Shell, facing, limbs_of, neighbours, rims, smoothed
from human import PARTS, smooth, unit


def held_by(count, **shares):
    held = np.zeros((count, len(PARTS)))
    for part, share in shares.items():
        held[:, PARTS.index(part.replace("_", "."))] = share
    return held


def sheet(spots, held, across, along, closed=False, tone=0):
    rows, columns = spots.shape[:2]
    at = lambda r, c: r * columns + c % columns
    flat = lambda r, c: r * (columns + 1) + c
    last = columns if closed else columns - 1
    faces = [[at(r, c), at(r, c + 1), at(r + 1, c + 1), at(r + 1, c)] for r in range(rows - 1) for c in range(last)]
    flats = [[flat(r, c), flat(r, c + 1), flat(r + 1, c + 1), flat(r + 1, c)] for r in range(rows - 1) for c in range(last)]
    across, along = np.broadcast_to(across, (rows, columns + 1)), np.broadcast_to(along, (rows, columns + 1))
    return Cloth(spots.reshape(-1, 3), held.reshape(rows * columns, -1), faces, np.stack([across, along], -1).reshape(-1, 2), flats, np.full(rows * columns, tone))


def shortened(cloth, joints, body):
    shin = cloth.held[:, [PARTS.index("shin.L"), PARTS.index("shin.R"), PARTS.index("foot.L"), PARTS.index("foot.R")]].sum(1)
    cloth = cloth.keep([n for n, face in enumerate(cloth.faces) if shin[face].mean() < 0.06])
    for rim in rims(cloth.triangles(), len(cloth.spots)):
        if cloth.spots[rim, 1].mean() < joints["leg.L"][1]:
            cloth.spots[rim, 1] = cloth.spots[rim, 1].mean()
    return cloth


def lengthened(line, times, wide):
    def shape(cloth, joints, body):
        spots, high = cloth.spots, joints["pelvis"][1] + line
        trunk = cloth.held[:, [n for n, part in enumerate(PARTS) if part.split(".")[0] in ("pelvis", "waist", "chest", "leg")]].sum(1) > 0.5
        deep = np.where(trunk, np.maximum(high - spots[:, 1], 0), 0)
        open_ = 1 + wide * smooth(0, 0.12, deep) + wide * deep * times
        spots[:, 1] -= deep * (times - 1)
        spots[:, 0] *= open_
        spots[:, 2] *= open_
        return cloth
    return shape


def skirt(long, flare, columns=132, rows=44):
    def pattern(human, joints, body):
        top = joints["pelvis"][1] + 0.085
        around = np.linspace(0, 2 * np.pi, columns, endpoint=False)
        ring = body[np.abs(body[:, 1] - top) < 0.012]
        ring = ring[np.abs(ring[:, 0]) < 0.24]
        way = np.stack([np.sin(around), np.cos(around)], 1)
        middle = ring[:, [0, 2]].mean(0) * [0, 1]
        far = ((ring[:, None, [0, 2]] - middle) * way).sum(-1).max(0) + 0.006
        hips = body[(body[:, 1] < top) & (body[:, 1] > joints["leg.L"][1] - 0.08) & (np.abs(body[:, 0]) < 0.26)]
        widest = ((hips[:, None, [0, 2]] - middle) * way).sum(-1).max(0) + 0.008
        down = np.linspace(0, 1, rows)[:, None]
        length = (top - joints["shin.L"][1]) * long
        reach = far + (np.maximum(widest, far) - far) * smooth(0, 0.22, down * length) + flare * np.maximum(down * length - 0.05, 0) * (1 + 0.12 * np.cos(around * 9 + 1))
        spots = np.stack([middle[0] + way[:, 0] * reach, np.broadcast_to(top - down * length, reach.shape), middle[1] + way[:, 1] * reach], -1)
        low = smooth(0.02, 0.2, down[..., None] * length)
        side = smooth(-0.06, 0.06, spots[..., :1])
        held = held_by(rows * columns).reshape(rows, columns, -1)
        held[..., PARTS.index("pelvis")] = 1 - 0.6 * low[..., 0]
        held[..., PARTS.index("leg.L")] = (0.6 * low * side)[..., 0]
        held[..., PARTS.index("leg.R")] = (0.6 * low * (1 - side))[..., 0]
        girth = np.linalg.norm(np.diff(np.vstack([spots[rows // 2], spots[rows // 2, :1]]), axis=0), axis=1).sum()
        return sheet(spots, held, np.linspace(0, girth, columns + 1), down * length, closed=True)
    return pattern


def apron(columns=58, rows=74):
    def pattern(human, joints, body):
        top, waist, low = joints["chest"][1] + 0.16, joints["waist"][1] + 0.02, joints["shin.L"][1] + 0.10
        high = np.linspace(top, low, rows)[:, None]
        half = np.where(high > waist, 0.115 + 0.085 * smooth(waist + 0.17, waist, high) ** 1.5, 0.20 + 0.04 * (waist - high))
        x = np.linspace(-1, 1, columns)[None] * half
        chest = body[(np.abs(body[:, 1] - waist) < 0.25) & (np.abs(body[:, 0]) < 0.2)][:, 2].max() + 0.03
        z = chest - 0.9 * np.maximum(np.abs(x) - 0.06, 0) ** 1.35
        spots = np.stack([x, np.broadcast_to(high, x.shape), z], -1)
        held = held_by(rows * columns).reshape(rows, columns, -1)
        up, down = smooth(waist, waist + 0.15, high), smooth(waist - 0.05, waist - 0.25, high)
        side = smooth(-0.08, 0.08, x)
        held[..., PARTS.index("chest")] = up
        held[..., PARTS.index("pelvis")] = (1 - up) * (1 - 0.6 * down)
        held[..., PARTS.index("leg.L")] = 0.6 * down * side
        held[..., PARTS.index("leg.R")] = 0.6 * down * (1 - side)
        flat = np.linspace(-1, 1, columns + 1)[None] * half
        panel = sheet(spots, held, flat, top - high)
        tied = np.zeros((rows, columns))
        tied[0, :5] = tied[0, -5:] = 1
        tied[np.abs(high[:, 0] - waist) < 0.02] = np.where(np.abs(np.linspace(-1, 1, columns)) > 0.94, 1, 0)
        panel.fixed = tied.ravel()
        return panel
    return pattern


HOOD = np.array([
    (-0.002, -0.006, 0), (0.001, 0.016, 0), (0.006, 0.034, 0), (0.018, 0.046, 0), (0.034, 0.046, 0), (0.048, 0.034, 0), (0.056, 0.014, 0), (0.060, 0.0, 0.12), (0.062, 0.0, 0.3),
    (0.062, 0.0, 0.5), (0.058, 0.0, 0.7), (0.050, 0.0, 0.86), (0.036, 0.0, 0.97), (0.018, 0.0, 1.0), (0.004, 0.0, 0.95),
])


def hood(cloth, joints, shell, columns=49):
    faces = cloth.triangles()
    rim = max(rims(faces, len(cloth.spots)), key=lambda rim: cloth.spots[rim, 1].mean())
    middle = cloth.spots[rim].mean(0)
    line = cloth.spots[rim] - middle
    turn = np.linspace(-2.95, 2.95, columns)
    around = np.arctan2(line[:, 0], -line[:, 2])
    order = np.argsort(around)
    ring = np.stack([np.interp(turn, around[order], line[order, k], period=2 * np.pi) for k in range(3)], 1) + middle
    out = np.stack([np.sin(turn), 0 * turn, -np.cos(turn)], 1)
    back = np.cos(turn / 2) ** 2
    deep = 0.022 + 0.135 * back ** 2.2
    full = 0.55 + 0.45 * back + 0.10 * np.cos(turn * 5) * back
    away, up, down = HOOD.T[:, :, None]
    crease = 1 - 0.35 * np.exp(-(turn / 0.16) ** 2) * down
    spots = ring + out * (away * full * crease)[..., None] + np.stack([0 * up * turn, up * (0.75 + 0.25 * back) - down * deep, 0 * up * turn], -1)
    spots[..., 0] *= 1 - 0.38 * down * back
    held = held_by(len(HOOD) * columns, chest=1).reshape(len(HOOD), columns, -1)
    neck = 0.35 * (1 - smooth(0, 0.4, down)) * np.ones(columns)
    held[..., PARTS.index("chest")] -= neck
    held[..., PARTS.index("neck")] += neck
    long = np.concatenate([[0], np.linalg.norm(np.diff(HOOD[:, :2], axis=0), axis=1).cumsum()])[:, None] + down * 0.13
    laid = sheet(spots, held, np.linspace(0, 0.6, columns + 1), long)
    under = Shell(cloth.spots, faces, cloth.held)
    falls = slice(6 * columns, None)
    limbs = limbs_of(laid.held)[falls]
    laid.spots[falls] = under.over(laid.spots[falls], limbs, 0.006, 3)
    laid.spots = smoothed(laid.spots, neighbours(laid.triangles(), len(laid.spots)), 2, np.repeat(np.where(down[:, 0] > 0, 0.4, 0), columns))
    yield laid


def disc(at, out, wide, thick, sides=10, tone=1, hold=None):
    across = unit(np.cross(out, [0.02, 1, 0.01]))
    along = np.cross(out, across)
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(turn)[:, None] * across + np.sin(turn)[:, None] * along
    spots = np.array([at + ring * wide - out * 0.001, at + ring * wide * 0.92 + out * thick, at + ring * wide * 0.5 + out * thick * 0.55, np.broadcast_to(at + out * thick * 0.5, ring.shape)])
    return sheet(spots, np.broadcast_to(hold, (4, sides, len(PARTS))).copy(), np.linspace(0, wide * 6, sides + 1), np.linspace(0, wide, 4)[:, None], closed=True, tone=tone)


def buttons(count, low, high, aside=0.0, wide=0.0055, thick=0.0025):
    def trim(cloth, joints, shell):
        out = facing(cloth.spots, cloth.triangles())
        foot, top = joints["pelvis"][1], joints["neck"][1]
        for share in np.linspace(low, high, count):
            y = foot + (top - foot) * share
            near = np.flatnonzero((np.abs(cloth.spots[:, 0] - aside) < 0.02) & (np.abs(cloth.spots[:, 1] - y) < 0.02) & (out[:, 2] > 0.3))
            spot = near[np.argmin(np.hypot(cloth.spots[near, 0] - aside, cloth.spots[near, 1] - y) - 2 * cloth.spots[near, 2])]
            yield disc(cloth.spots[spot], out[spot], wide, thick, hold=cloth.held[spot])
    return trim


def ribbon(path, outs, wide, tone, hold):
    path, outs = np.asarray(path), unit(np.asarray(outs))
    ahead = unit(np.gradient(path, axis=0))
    across = np.cross(ahead, outs) * wide / 2
    edges = np.array([path - across - outs * 0.0015, path - across * 0.94 + outs * 0.0015, path + across * 0.94 + outs * 0.0015, path + across - outs * 0.0015])
    long = np.concatenate([[0], np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()])
    return sheet(edges, np.broadcast_to(hold, (4, *hold.shape)).copy(), np.append(long, long[-1]), np.array([0, 0.001, wide, wide])[:, None], tone=tone)


def ties(cloth, joints, shell, columns=58, rows=74):
    grid = cloth.spots[: rows * columns].reshape(rows, columns, 3)
    waist = int(np.argmin(np.abs(grid[:, 0, 1] - joints["waist"][1] - 0.02)))
    collar = joints["neck"][1] - 0.03
    left, right, start, end = grid[0, 2], grid[0, -3], grid[waist, 0], grid[waist, -1]
    trunk = np.ones(60, int)
    for corners in (
        [left, [left[0] * 0.85, collar, 0.02], joints["neck"] + [0, -0.01, -0.075], [right[0] * 0.85, collar, 0.02], right],
        [start, [start[0] * 1.02, start[1], -0.02], [0, start[1] + 0.01, -0.2], [end[0] * 1.02, end[1], -0.02], end],
    ):
        corners = np.array(corners)
        path = np.stack([np.interp(np.linspace(0, 4, 60), range(5), corners[:, k]) for k in range(3)], 1)
        for _ in range(12):
            path[1:-1] = (path[:-2] + path[2:]) / 2
            near = shell.nearest(path, trunk)
            high = ((path - shell.dense[near]) * shell.dense_out[near]).sum(1)
            path[1:-1] += (shell.dense_out[near] * np.clip(0.005 - high, -0.02, 0.05)[:, None])[1:-1]
        near = shell.nearest(path, trunk)
        yield ribbon(path, shell.dense_out[near], 0.022, 0, shell.dense_held[near])


def patch(middle, size, tone=0, high=0.0035, columns=9, rows=10, point=0.0):
    def trim(cloth, joints, shell):
        faces = cloth.triangles()
        out = smoothed(facing(cloth.spots, faces), neighbours(faces, len(cloth.spots)), 2)
        x, y = middle[0], joints["pelvis"][1] + middle[1]
        sign = 1 if middle[2] > 0 else -1
        wide, tall = size
        across = x + np.linspace(-0.5, 0.5, columns)[None] * wide
        down = np.linspace(0.5, -0.5, rows)[:, None] * tall
        up = y + down - point * np.where(down < 0, 1 - np.abs(np.linspace(-1, 1, columns))[None], 0) * smooth(0, -tall / 2, down)
        fits = np.flatnonzero((out[:, 2] * sign > 0.1) & (np.abs(cloth.spots[:, 0] - x) < wide) & (np.abs(cloth.spots[:, 1] - y) < tall))
        far, near = cKDTree(cloth.spots[fits, :2]).query(np.stack(np.broadcast_arrays(across, up), -1).reshape(-1, 2), k=4)
        share = 1 / (far + 1e-4) ** 2
        share /= share.sum(1, keepdims=True)
        near = fits[near]
        lift = np.full((rows, columns), high)
        lift[-1] = lift[:, 0] = lift[:, -1] = -0.0005
        lift[0] = high + 0.001
        spots = (cloth.spots[near] * share[..., None]).sum(1) + unit((out[near] * share[..., None]).sum(1)) * lift.reshape(-1, 1)
        held = (cloth.held[near] * share[..., None]).sum(1)
        yield sheet(spots.reshape(rows, columns, 3), held.reshape(rows, columns, -1), np.linspace(0, wide, columns + 1), (tall / 2 - down), tone=tone)
    return trim
