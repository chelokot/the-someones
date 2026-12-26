import numpy as np
from scipy.spatial import cKDTree

from cloth import Shell
from human import PARTS, SKIN_ENDS, smooth, unit
from patterns import held_by, sheet

MIDDLE = np.array([0, 0.30, 0.025])
EAR = np.array([0.074, 0.283, 0.012])
EYE = np.array([0.0325, 0.300])


class Skull:
    def __init__(self, spots):
        ears = (np.abs(spots[:, 0]) > 0.076) & (spots[:, 1] < 0.325)
        self.lines = spots[~ears & (spots[:, 1] > 0.24)] - MIDDLE

    def reach(self, ways):
        ways = unit(np.asarray(ways, float))
        long = np.linalg.norm(self.lines, axis=1)
        near = ways.reshape(-1, 3) @ self.lines.T > 0.988 * long
        return (near @ long / near.sum(1)).reshape(ways.shape[:-1]) + 0.0015


def on_head(*sheets):
    whole = sheets[0]
    for one in sheets[1:]:
        whole = whole.with_(one)
    return whole


def bare_held(*shape):
    return held_by(int(np.prod(shape)), head=1).reshape(*shape, -1)


def panelled(cloth, rows, columns, panels):
    wide = columns // panels
    flat = lambda r, c, p: (p * (wide + 1) + c - p * wide) * rows + r
    cloth.uv_faces = [[flat(r, c, c // wide), flat(r, c + 1, c // wide), flat(r + 1, c + 1, c // wide), flat(r + 1, c, c // wide)] for r in range(rows - 1) for c in range(columns)]
    grid = cloth.uv.reshape(rows, columns + 1, 2)
    cloth.uv = np.concatenate([grid[:, p * wide + c] for p in range(panels) for c in range(wide + 1)])
    return cloth


def dome(skull, low, profile, columns, flat=1.0):
    turn = np.linspace(0, 2 * np.pi, columns, endpoint=False)
    level = np.stack([np.sin(turn), 0 * turn, np.cos(turn)], 1)
    rim = low(turn)[:, None]
    start = np.arctan2(rim[:, 0] - MIDDLE[1], 0.085)
    share, off = np.array(profile).T
    rise = start + (np.pi / 2 - start) * share[:, None]
    ways = level * np.cos(rise)[..., None] + np.array([0, 1, 0]) * np.sin(rise)[..., None]
    far = skull.reach(ways)
    far = (far + np.roll(far, 1, 1) + np.roll(far, -1, 1)) / 3
    spots = MIDDLE + ways * (far + off[:, None])[..., None]
    spots[..., 1] = np.minimum(spots[..., 1], spots[..., 1].max() * flat + spots[..., 1] * (1 - flat))
    along = np.concatenate([[0], np.linalg.norm(np.diff(spots[:, 0], axis=0), axis=1).cumsum()])
    return sheet(spots, bare_held(len(share), columns), np.linspace(0, 0.58, columns + 1), along[:, None], closed=True)


def beanie(skull):
    low = lambda turn: 0.322 + 0.040 * np.cos(turn) - 0.012 * np.cos(turn * 2)
    cuff = [(0.10, 0.003), (0.02, 0.004), (-0.02, 0.007), (0.0, 0.0105), (0.08, 0.0125), (0.2, 0.0125), (0.3, 0.012), (0.34, 0.0105), (0.33, 0.0075)]
    top = [(share, 0.0065 + 0.010 * smooth(0.35, 0.85, share)) for share in np.linspace(0.37, 0.995, 16)]
    return dome(skull, low, cuff + top, 72)


def cap(skull):
    low = lambda turn: 0.331 + 0.016 * np.cos(turn) - 0.006 * np.cos(turn * 2)
    rows = [(0.05, 0.002), (0.0, 0.0025), (0.0, 0.004)] + [(share, 0.0045 + 0.019 * np.sin(np.pi * share * 0.62) ** 1.3) for share in np.linspace(0.05, 0.995, 18)]
    crown = panelled(dome(skull, low, rows, 72), len(rows), 72, 6)
    top = crown.spots.reshape(len(rows), 72, 3)[-1].mean(0)
    button = turned_shape(top, [0, 1, 0], [(0.0085, -0.001), (0.008, 0.002), (0.005, 0.0036), (0.0002, 0.004)], 12)
    turn = np.linspace(-1.12, 1.12, 33)
    level = np.stack([np.sin(turn), (low(turn) - MIDDLE[1]) / 0.09, np.cos(turn)], 1)
    root = MIDDLE + unit(level) * (skull.reach(level) + 0.0035)[:, None]
    long = 0.071 * np.cos(turn / 1.12 * np.pi / 2) ** 0.55
    out = np.concatenate([np.linspace(0, 1, 7), np.linspace(1, 0, 7)])[:, None]
    under = np.repeat([0, 1], 7)[:, None]
    ahead = root[:, 2] + long * out
    x = root[:, 0] * (1 + 0.05 * out)
    y = root[:, 1] + 0.0042 - 0.20 * long * out - 2.6 * x ** 2 * out - 0.0026 * under
    brim = sheet(np.stack(np.broadcast_arrays(x, y, ahead), -1), bare_held(14, 33), np.linspace(-0.09, 0.09, 34), (out + under * 2 * (1 - out)) * 0.071)
    return on_head(crown, button, brim)


def turned_shape(at, out, profile, sides, tone=0, squash=1.0):
    out = unit(np.asarray(out, float))
    up = unit(np.cross(out, [0.02, 0.1, 1]))
    across, along = up * squash, np.cross(out, up)
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(turn)[:, None] * across + np.sin(turn)[:, None] * along
    wide, high = np.array(profile).T
    spots = np.asarray(at) + ring[None] * wide[:, None, None] + out * high[:, None, None]
    long = np.concatenate([[0], np.hypot(np.diff(wide), np.diff(high)).cumsum()])
    return sheet(spots, bare_held(len(profile), sides), np.linspace(0, wide.max() * 6.28, sides + 1), long[:, None], closed=True, tone=tone)


def swept(path, out, wide, deep, closed=False, tone=0, sides=8, hold=None):
    path = np.asarray(path, float)
    ahead = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    ahead = unit(ahead)
    out = np.broadcast_to(out, path.shape)
    out = unit(out - ahead * (out * ahead).sum(1, keepdims=True))
    side = np.cross(ahead, out)
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False) + np.pi / sides
    square = lambda v: np.sign(v) * np.abs(v) ** 0.6
    wide, deep = np.broadcast_to(wide, len(path))[:, None], np.broadcast_to(deep, len(path))[:, None]
    spots = path[:, None] + side[:, None] * (square(np.cos(turn)) * wide / 2)[..., None] + out[:, None] * (square(np.sin(turn)) * deep / 2)[..., None]
    if closed:
        spots = np.vstack([spots, spots[:1]])
        hold = hold if hold is None else np.vstack([hold, hold[:1]])
    long = np.concatenate([[0], np.linalg.norm(np.diff(spots.mean(1), axis=0), axis=1).cumsum()])
    held = bare_held(len(spots), sides) if hold is None else np.repeat(hold[:, None], sides, 1)
    return sheet(spots, held, np.linspace(0, 0.02, sides + 1), long[:, None], closed=True, tone=tone)


def glasses(outline):
    def pattern(skull):
        turn = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        front = lambda x, y: 0.1335 - 2.6 * np.maximum(np.abs(x) - 0.012, 0) ** 2 - 0.10 * (0.312 - y)
        rims = []
        for side in (-1, 1):
            x, y = outline(turn)
            x, y = side * (EYE[0] + x), EYE[1] + y
            rims.append(swept(np.stack([x, y, front(x, y)], 1), [0, 0, 1], 0.0030, 0.0036, closed=True))
        inner = EYE[0] - np.abs(outline(np.array([np.pi]))[0][0])
        x = np.linspace(-inner, inner, 9)
        y = EYE[1] + 0.006 + 0.004 * (1 - (x / inner) ** 2)
        rims.append(swept(np.stack([x, y, front(x, y) + 0.0005], 1), [0, 0, 1], 0.0030, 0.0034))
        edge = EYE[0] + outline(np.array([0.35]))[0][0]
        for side in (-1, 1):
            z = np.array([front(edge, 0.309), 0.117, 0.112, 0.09, 0.065, 0.04, 0.022, 0.008, -0.004, -0.014, -0.022])
            hinge = np.array([edge - 0.001, max(edge + 0.007, 0.0665), max(edge + 0.0085, 0.069)])
            x = np.concatenate([hinge, [0.0735, 0.0775, 0.0790, 0.0790, 0.0785, 0.0775, 0.0755, 0.073]])
            y = np.array([0.309, 0.3095, 0.3095, 0.310, 0.3105, 0.311, 0.3105, 0.307, 0.300, 0.290, 0.278])
            path = np.stack([side * x, y, z], 1)
            fine = np.linspace(0, len(z) - 1, 26)
            path = np.stack([np.interp(fine, range(len(z)), path[:, k]) for k in range(3)], 1)
            for _ in range(2):
                path[1:-1] = path[1:-1] / 2 + (path[:-2] + path[2:]) / 4
            rims.append(swept(path, [side, 0, 0.001], np.linspace(0.0055, 0.0034, 26), 0.0024))
        return on_head(*rims)
    return pattern


def round_(turn):
    return 0.0235 * np.cos(turn), 0.0215 * np.sin(turn)


def square(turn):
    bend = lambda v: np.sign(v) * np.abs(v) ** 0.55
    return 0.0262 * bend(np.cos(turn)) * (1 + 0.06 * np.sin(turn)), 0.0185 * bend(np.sin(turn))


def headphones(skull):
    turn = np.linspace(-1.50, 1.50, 41)
    way = np.stack([np.sin(turn), np.cos(turn), 0 * turn - 0.02], 1)
    top = np.array([0, 0.30, 0.012])
    far = 0.0940 + 0.034 * np.cos(turn) ** 1.5
    path = top + way * far[:, None]
    hoop = swept(path, way, 0.024 * (0.62 + 0.38 * np.cos(turn)), 0.0055 + 0.002 * np.cos(turn))
    pad = swept(path[10:31] - way[10:31] * 0.0055, way[10:31], 0.022, 0.008, tone=1)
    cups = [pad]
    for side in (-1, 1):
        at, out = EAR * [side, 1, 1], [side, 0.10, 0.06]
        shell = [(0.031, 0.022), (0.0355, 0.026), (0.036, 0.032), (0.033, 0.038), (0.024, 0.041), (0.012, 0.0415), (0.0002, 0.0415)]
        cushion = [(0.018, 0.012), (0.021, 0.007), (0.028, 0.004), (0.035, 0.007), (0.0375, 0.014), (0.035, 0.022), (0.030, 0.024)]
        cups += [turned_shape(at, out, shell, 28, squash=1.18), turned_shape(at, out, cushion, 28, tone=1, squash=1.18)]
    return on_head(hoop, *cups)


def skin_of(human, body):
    faces = human.source.quads("body")
    return Shell(body, np.vstack([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]), human.hold[:SKIN_ENDS])


def laid(shell, path, high, times=10):
    trunk = np.ones(len(path), int)
    for _ in range(times):
        path[1:-1] = path[1:-1] / 2 + (path[:-2] + path[2:]) / 4
        near = shell.nearest(path, trunk)
        up = ((path - shell.dense[near]) * shell.dense_out[near]).sum(1)
        path = path + shell.dense_out[near] * np.maximum(high - up, 0)[:, None]
    return path, shell.dense_out[shell.nearest(path, trunk)]


def scarf(human, joints, body, columns=80):
    shell, neck = skin_of(human, body), joints["neck"]
    turn = np.linspace(0, 2 * np.pi, columns, endpoint=False)
    level = np.stack([np.sin(turn), 0 * turn, np.cos(turn)], 1)
    ring = body[(np.abs(body[:, 1] - neck[1] - 0.045) < 0.012) & (np.abs(body[:, 0]) < 0.08)]
    middle = ring.mean(0)
    far = ((ring[:, None] - middle) * level).sum(-1).max(0)
    loops = []
    for low, off, seed, tilt in ((-0.044, 0.013, 0.0, 0.034), (-0.012, 0.012, 2.1, 0.020)):
        around = np.linspace(0, 2 * np.pi, 22)
        fold = 1 + 0.16 * np.cos(around * 3 + turn[:, None] * 2 + seed) + 0.07 * np.cos(around * 5 - turn[:, None] * 3 + seed)
        front = np.cos(turn / 2) ** 2
        thick, tall = 0.014 * fold * (0.85 + 0.35 * front[:, None]), 0.030 * fold * (0.95 + 0.2 * front[:, None])
        center = middle + level * (far + off + 0.006 * front)[:, None] + np.array([0, 1, 0]) * (low - tilt * front)[:, None]
        spots = center[:, None] + level[:, None] * (np.cos(around) * thick)[..., None] + np.array([0, 1, 0]) * (np.sin(around) * tall)[..., None]
        spots = np.vstack([spots, spots[:1]]).transpose(1, 0, 2)
        hold = held_by(spots.shape[0] * spots.shape[1], chest=0.6, neck=0.4).reshape(*spots.shape[:2], -1)
        loops.append(sheet(spots[:, :-1], hold[:, :-1], np.linspace(0, 0.5, columns + 1), np.linspace(0, 0.16, 22)[:, None], closed=True))
    rows, wide = 34, 25
    for x, long, lean in ((0.030, 0.33, 0.10), (-0.012, 0.25, -0.12)):
        down = np.linspace(0, 1, rows)[:, None]
        across = np.linspace(-1, 1, wide)[None]
        start = middle + [x, -0.062, far[0] + 0.022]
        pleat = 0.0055 * np.cos(across * 9.5 + x * 60) * (1 - 0.45 * down)
        half = 0.034 + 0.022 * smooth(0, 0.8, down)
        flat = np.stack([start[0] + across * half + lean * down * long * 0.4, start[1] - down * long + 0 * across, start[2] + 0.03 * down + 0 * across], -1).reshape(-1, 3)
        limbs = np.ones(rows * wide, int)
        flat[:, 2] = np.interp(flat[:, 1], *front_of(body))
        flat = shell.over(flat, limbs, 0.024 if x > 0 else 0.031)
        flat = flat.reshape(rows, wide, 3)
        flat[..., 2] = np.maximum(flat[..., 2], np.minimum.accumulate(flat[..., 2].mean(1))[:, None] * 0.6 + flat[..., 2] * 0.4) + pleat + 0.004 * (1 - down)
        hold = held_by(rows * wide, chest=1).reshape(rows, wide, -1)
        loops.append(sheet(flat, hold, np.linspace(0, 0.13, wide + 1), down * long))
    return on_head(*loops)


def front_of(body):
    chest = body[(np.abs(body[:, 0]) < 0.10) & (body[:, 2] > 0)]
    levels = np.arange(chest[:, 1].min(), chest[:, 1].max(), 0.02)
    return levels, np.array([chest[np.abs(chest[:, 1] - level) < 0.02][:, 2].max(initial=0) for level in levels])


def bag(human, joints, body):
    shell, hip = skin_of(human, body), joints["leg.L"]
    out = unit(np.array([0.80, 0, -0.60]))
    side = np.array([-out[2], 0, out[0]])
    foot = hip + [0, 0.045, 0]
    skin = body[(np.abs(body[:, 1] - foot[1]) < 0.12) & (body[:, 0] > 0) & (body[:, 0] < 0.8 * joints["hand.L"][0])]
    at = foot * [0, 1, 0] + out * ((skin @ out).max() + 0.052)
    wide, tall, deep = 0.118, 0.088, 0.026
    turn = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    bend = lambda v: np.sign(v) * np.abs(v) ** 0.32
    loop = np.stack([bend(np.cos(turn)) * wide, bend(np.sin(turn)) * tall], 1)
    slices = [(-1.0, 0.02), (-1.0, 0.5), (-1.0, 0.93), (-0.86, 0.985), (-0.5, 1.0), (0.5, 1.0), (0.86, 0.985), (1.0, 0.93), (1.05, 0.5), (1.06, 0.02)]
    place = lambda across, up, away: at + side * np.asarray(across)[..., None] + np.array([0, 1, 0]) * np.asarray(up)[..., None] + out * np.asarray(away)[..., None]
    skin_hold = lambda count, **shares: held_by(count, **shares)
    box = np.stack([place(loop[:, 0] * size, loop[:, 1] * size, np.full(48, away * deep)) for away, size in slices])
    around = np.linspace(0, 0.8, 49)
    whole = sheet(box, skin_hold(480, pelvis=1).reshape(10, 48, -1), around, np.linspace(0, 0.2, 10)[:, None], closed=True)
    rows, columns = 14, 25
    fall = np.linspace(0, 1, rows)[:, None]
    over = np.linspace(-1, 1, columns)[None]
    bow = 1 - 0.18 * np.abs(over) ** 6 * smooth(0.7, 1, fall)
    flap = place(over * wide * 0.985, tall * (1.02 - 1.22 * np.maximum(fall - 0.16, 0) * bow), deep * np.where(fall < 0.16, -0.9 + fall / 0.16 * 2.0, 1.0 + 0.16 * smooth(0.16, 0.3, fall)) + 0.002 - 0.006 * np.abs(over) ** 8)
    whole = whole.with_(sheet(flap, skin_hold(rows * columns, pelvis=1).reshape(rows, columns, -1), np.linspace(-wide, wide, columns + 1), fall * 0.22))
    ends = [place(np.array(sign * wide * 0.99), np.array(tall * 0.75), np.array(0.0)) for sign in (1, -1)]
    shoulder = joints["neck"] + [-0.085, 0.03, -0.01]
    corners = np.array([ends[1], [0.10, joints["waist"][1], -0.16], [-0.02, joints["chest"][1] + 0.05, -0.16], shoulder, [-0.02, joints["chest"][1] + 0.03, 0.15], [0.12, joints["waist"][1] - 0.02, 0.14], ends[0]])
    if (ends[0] - ends[1])[2] < 0:
        corners[[0, -1]] = corners[[-1, 0]]
    count = 90
    path = np.stack([np.interp(np.linspace(0, len(corners) - 1, count), range(len(corners)), corners[:, k]) for k in range(3)], 1)
    path, outs = laid(shell, path, 0.030, 24)
    near = cKDTree(shell.dense).query(path)[1]
    hold = shell.dense_held[near].copy()
    hold[:, [n for n, part in enumerate(PARTS) if part.split(".")[0] in ("arm", "fore", "hand")]] = 0
    hold[:, PARTS.index("chest")] += 0.01
    hold /= hold.sum(1, keepdims=True)
    whole = whole.with_(swept(path, outs, 0.026, 0.0035, hold=hold))
    for end in ends:
        whole = whole.with_(ring(end + [0, 0.004, 0], side, 0.011))
    return whole


def ring(at, out, wide):
    turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    across = np.cross([0, 1, 0], out)
    path = at + np.cos(turn)[:, None] * across * wide + np.sin(turn)[:, None] * np.array([0, 1, 0]) * wide
    return swept(path, out, 0.003, 0.003, closed=True, tone=1, hold=held_by(16, pelvis=1))
