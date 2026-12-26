import numpy as np

from cloth import Shell, facing, limbs_of, neighbours, pieces, smoothed
from human import PARTS, SKIN_ENDS, smooth, unit
from patterns import ribbon, sheet

USUAL_FOOT = 0.143
SOCK = 2


def foot_frame(joints, side):
    ankle, toes = joints[f"foot.{side}"], joints[f"toes.{side}"]
    ahead = unit((toes - ankle) * [1, 0, 1])
    return ankle, ahead, np.cross([0, 1, 0], ahead), np.linalg.norm(toes - ankle) / USUAL_FOOT


def soled(*line):
    ahead_of, high = np.array(line).T
    def shape(cloth, joints, body):
        for side in "RL":
            ankle, ahead, _, size = foot_frame(joints, side)
            mine = (cloth.spots[:, 0] < 0) == (side == "R")
            low = np.interp((cloth.spots - ankle) @ ahead / size, ahead_of, high) * size
            cloth.tone[mine & (cloth.spots[:, 1] < low)] = 1
        piece, ankle = pieces(cloth.triangles(), len(cloth.spots)), joints["foot.R"][1]
        sock = (np.bincount(piece, cloth.spots[:, 1]) / np.bincount(piece))[piece] > ankle * 1.2
        if sock.all():
            return cloth
        cloth.tone[sock] = SOCK
        return cloth.keep([n for n, face in enumerate(cloth.faces) if not sock[face[0]] or cloth.held[face][:, [PARTS.index("shin.R"), PARTS.index("shin.L")]].sum(1).mean() > 0.3])
    return shape


def sneakers(human, joints, body, columns=56, rows=17):
    skin = human.source.quads("body")
    skin = np.vstack([skin[:, [0, 1, 2]], skin[:, [0, 2, 3]]])
    hold = human.hold[:SKIN_ENDS]
    shell = Shell(body, skin, hold)
    whole = None
    for side in "RL":
        ankle, ahead, across, size = foot_frame(joints, side)
        out = across * (-1 if side == "R" else 1)
        floor = lambda p: np.stack([(p - ankle) @ out, p[:, 1], (p - ankle) @ ahead], 1)
        world = lambda p: ankle * [1, 0, 1] + p[..., :1] * out + p[..., 1:2] * [0, 1, 0] + p[..., 2:] * ahead
        foot = floor(body[(hold[:, PARTS.index(f"foot.{side}")] + hold[:, PARTS.index(f"toes.{side}")]) > 0.5])
        foot = foot[foot[:, 1] < 0.05 * size]
        turn = np.linspace(0, 2 * np.pi, columns, endpoint=False)
        ways = np.stack([np.sin(turn), np.cos(turn)], 1)
        far = (foot[:, [0, 2]] @ ways.T).max(0) + 0.006 * size
        for _ in range(3):
            far = (np.roll(far, 1) + 2 * far + np.roll(far, -1)) / 4
        slope = (np.roll(far, -1) - np.roll(far, 1)) / (2 * turn[1])
        line = ways * far[:, None] + np.stack([np.cos(turn), -np.sin(turn)], 1) * slope[:, None]
        middle = line.mean(0)
        ring = lambda grow, high: np.stack([line[:, 0] + (line[:, 0] - middle[0]) * grow, np.broadcast_to(high, columns) * size, line[:, 1] + (line[:, 1] - middle[1]) * grow * 0.5], 1)
        front = np.cos(turn)
        toe_spring = 0.007 * smooth(0.55, 1, front)
        sole = [ring(-0.55, -0.024 + toe_spring * 0.6), ring(-0.06, -0.024 + toe_spring), ring(0.05, -0.021 + toe_spring), ring(0.09, -0.008 + toe_spring), ring(0.08, 0.005 + toe_spring), ring(0.05, 0.0075 + toe_spring), ring(-0.02, 0.006 + toe_spring)]
        neck = np.stack([np.sin(turn) * 0.036, 0.074 + 0.012 * front + 0.012 * smooth(0.5, 1, front) - 0.012 * (1 - front ** 2), front * 0.050 + 0.012 + 0.016 * smooth(0.6, 1, front)], 1) * size
        base, rise = ring(-0.02, 0.006 + toe_spring), np.linspace(0, 1, rows)[:, None, None]
        over = base * [1, 0, 1] + np.array([0, 1.0, 0]) * (0.05 - 0.010 * front)[:, None] * size
        upper = base * (1 - rise) ** 2 + over * 2 * rise * (1 - rise) + neck * rise ** 2
        lined = [neck * [0.88, 1, 0.92] - [0, 0.003, 0], neck * [0.84, 1, 0.9] - [0, 0.02 * size, 0]]
        grid = world(np.array([*sole, *upper[1:], *lined]))
        held = np.zeros((*grid.shape[:2], len(PARTS)))
        bends = joints[f"toes.{side}"]
        toes = smooth(-0.022, 0.018, (grid - bends) @ ahead)
        held[..., PARTS.index(f"toes.{side}")] = toes
        held[..., PARTS.index(f"foot.{side}")] = 1 - toes
        long = np.concatenate([[0], np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()])
        shoe = sheet(grid, held, np.append(long, long[-1] + long[1]), np.linspace(0, 0.13, len(grid))[:, None], closed=True)
        count = len(sole)
        shoe.tone[: count * columns] = 1
        above = slice((count + 1) * columns, (count + rows - 1) * columns)
        faces = shoe.triangles()
        limbs = limbs_of(shoe.held)
        near = neighbours(faces, len(shoe.spots))
        free = np.zeros(len(shoe.spots))
        free[above] = 0.5
        for _ in range(3):
            shoe.spots[above] = shell.over(shoe.spots[above], limbs[above], 0.004, 2)
            shoe.spots = smoothed(shoe.spots, near, 2, free)
        shoe.spots[above] = shell.over(shoe.spots[above], limbs[above], 0.003, 2)
        outs = facing(shoe.spots, faces).reshape(*grid.shape)
        if (outs[count + 3] * (grid[count + 3] - grid[count + 3].mean(0))).sum() < 0:
            outs = -outs
        spots = shoe.spots.reshape(*grid.shape)
        reach = np.arange(-6, 7)
        for row in range(count + rows - 9, count + rows - 2):
            shoe = shoe.with_(ribbon(spots[row, reach] + outs[row, reach] * 0.0024, outs[row, reach], 0.0055 * size, 1, held[row, reach]))
        whole = shoe if whole is None else whole.with_(shoe)
    return whole
