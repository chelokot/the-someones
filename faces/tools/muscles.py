from functools import lru_cache

import numpy as np

import head
import lids

HINGE, JAW_TURN, JAW_SLIDES = np.array([0.0, 0.262, 0.012]), 0.19, 5.0
EYE, MOUTH = np.array([0.0308, 0.303, 0.0998]), np.array([0.0, 0.232, 0.115])
NAMES = "blink wide squint brow_in brow_out brow_down cheek sneer smile frown jaw pucker stretch upper lower press pout puff aside flare".split()

moods, rest = head.model["expression_basis"].astype(float), head.rest
regions = np.array([str(name).rsplit("_", 1)[0] for name in head.model["expression_names"]])
side = np.where(rest[:, 0] < 0, -1.0, 1.0)
folded = rest * np.stack([side, np.ones(len(rest)), np.ones(len(rest))], 1)
face = np.flatnonzero(head.skin)[::9]


def solved(wants, where, still, firm=0.3, is_mirrored=True):
    """The likeliest expression that brings some spots of the left half where they are wanted, in millimetres, while everything out of reach keeps still."""
    basis = moods[np.isin(regions, where)]
    if is_mirrored:
        wants = [want for at, goal, weight in wants for want in ((at, goal, weight), (head.mirrored(np.asarray(at)), np.asarray(goal, float) * [-1, 1, 1], weight))]
    rows, goals = [np.eye(len(basis)) * firm], [np.zeros(len(basis))]
    for at, goal, weight in [*wants, (face[still(folded[face])], [0.0, 0.0, 0.0], 0.25)]:
        rows.append(basis[:, at].reshape(len(basis), -1).T * 1000 * weight)
        goals.append(np.broadcast_to(np.asarray(goal, float), (len(at), 3)).ravel() * weight)
    rows, goals = np.concatenate(rows), np.concatenate(goals)
    share = np.linalg.solve(rows.T @ rows, rows.T @ goals)
    return np.tensordot(share, basis, 1)


def spread(at, goal, reach):
    """A soft push of the skin around a spot, for what the expressions of the model do not reach."""
    fall = np.exp(-(((folded - np.asarray(at)) / np.asarray(reach)) ** 2).sum(1)) * head.skin
    return fall[:, None] * np.asarray(goal, float) / 1000 * np.stack([side, np.ones(len(rest)), np.ones(len(rest))], 1)


def shut():
    upper, lower = lids.edges()[0]
    order = np.argsort(rest[lower][:, 0])
    met = np.stack([np.interp(rest[upper][:, 0], rest[lower][order, 0], rest[lower][order, k]) for k in range(3)], 1)
    return solved([(upper, (met - rest[upper]) * 1000, 3.0), (lower, [0, 0, 0], 2.0)], EYES, away(EYE, 0.028))


def dropped(points):
    x, y, z = (rest[points] - HINGE).T
    sin, cos = np.sin(JAW_TURN), np.cos(JAW_TURN)
    return np.stack([np.zeros(len(points)), y * (cos - 1) - z * sin, y * sin + z * (cos - 1)], 1) * 1000 + [0, 0, JAW_SLIDES]


EYES, LOWER = ["left_eye_region", "right_eye_region"], ["lower_face_region"]
away = lambda centre, reach: lambda spots: np.linalg.norm(spots - centre, axis=1) > reach


@lru_cache
def fields():
    seam_top, seam_low = np.asarray(head.seam_top), np.asarray(head.seam_low)
    upper, lower = lids.edges()[0]
    brows, mouth = away(EYE + [0, 0.014, 0], 0.042), away(MOUTH, 0.085)
    eye = lambda *wants, still=away(EYE, 0.030): solved(wants, EYES, still)
    lips = lambda *wants, still=mouth, firm=0.3: solved(wants, LOWER, still, firm)
    held = [(seam_top, [0, 0, 0], 1.0), (seam_low, [0, 0, 0], 1.0)]
    bone = np.flatnonzero(head.groups["lower_teeth_and_gums"])[::12]
    chin = np.concatenate([head.menton, head.pogonion, head.chin_side])
    jaw = lips((bone, dropped(bone), 0.5), (chin, dropped(chin), 1.0), (seam_low, dropped(seam_low) * [1, 0.92, 1], 1.5), (seam_top, [0, 0.6, 0], 1.5), (head.lip_corner, [-2.0, -6.0, -2.5], 0.8), still=away(MOUTH, 0.095))
    for name, more in (("lower_teeth_and_gums", [0, 0, 0]), ("tongue", [0, -15.0, -9.0])):
        part = np.flatnonzero(head.groups[name])
        jaw[part] = (dropped(part) + more) / 1000
    whole = {
        "blink": shut(),
        "wide": eye((upper, [0, 2.3, -0.5], 1.5), (lower, [0, -0.5, 0], 1.0)),
        "squint": eye((lower, [0, 1.9, 0.2], 1.5), (upper, [0, -0.7, 0], 1.0), (head.bag, [0, 1.2, 0.5], 0.5)),
        "brow_in": eye((head.brow_in, [-0.8, 8.0, 0.6], 1.0), (head.brow_mid, [0, 3.0, 0.3], 0.7), (head.brow_out, [0, -1.0, 0], 0.7), (upper, [0, 0.6, 0], 0.5), still=brows),
        "brow_out": eye((head.brow_in, [0, 1.5, 0], 0.7), (head.brow_mid, [0, 6.5, 0.3], 0.8), (head.brow_out, [0, 6.5, 0], 1.0), (upper, [0, 0.8, 0], 0.5), still=brows),
        "brow_down": eye((head.brow_in, [-3.0, -6.0, 1.2], 1.0), (head.brow_mid, [-1.6, -4.4, 1.0], 0.8), (head.brow_out, [-0.4, 0.4, 0], 0.7), (upper, [0, -0.9, 0], 0.7), still=brows),
        "cheek": lips((head.malar, [1.2, 4.0, 2.6], 1.0), (head.bag, [0, 3.0, 1.4], 0.6), (head.lip_corner, [0, 0.4, 0], 1.0), *held),
        "sneer": lips((head.wing, [0.9, 3.0, -0.2], 1.0), (head.lip_top, [0, 2.4, 0], 0.7), (seam_top, [0, 1.8, 0], 0.7), (seam_low, [0, 0, 0], 1.0), (head.lip_corner, [0, 0.6, 0], 0.7)),
        "smile": lips((head.lip_corner, [6.6, 9.0, -4.5], 1.0), (head.hollow, [2.6, 3.8, 1.6], 0.6), (head.malar, [0.4, 1.6, 1.0], 0.4), (head.wing, [0.8, 0.4, 0], 0.5), *held),
        "frown": lips((head.lip_corner, [0.8, -6.0, -1.0], 1.0), (head.chin_side, [0, -0.8, 0], 0.4), *held),
        "jaw": jaw,
        "pucker": lips((head.lip_corner, [-9.5, 0, 3.5], 1.0), (head.lip_up_front, [0, 0.8, 4.5], 0.8), (head.lip_down_front, [0, -0.6, 4.5], 0.8), (seam_top, [0, 1.2, 3.5], 1.0), (seam_low, [0, -1.6, 3.5], 1.0)),
        "stretch": lips((head.lip_corner, [6.0, -0.4, -3.0], 1.0), (seam_top, [0, 0.9, -0.5], 1.0), (seam_low, [0, -1.8, -0.5], 1.0)),
        "upper": lips((head.lip_top, [0, 3.0, 0.3], 0.8), (seam_top, [0, 3.8, 0.2], 1.0), (seam_low, [0, 0, 0], 1.2), (head.wing, [0.3, 1.2, 0], 0.5), (head.lip_corner, [0, 0.8, 0], 0.8)),
        "lower": lips((head.lip_low, [0, -3.2, 0.3], 0.8), (seam_low, [0, -4.2, 0.2], 1.0), (seam_top, [0, 0, 0], 1.2), (head.lip_corner, [0.8, -1.0, 0], 0.8)),
        "press": lips((head.lip_top, [0, -1.6, -1.6], 0.8), (head.lip_low, [0, 1.6, -1.6], 0.8), (head.lip_up_front, [0, -0.6, -2.2], 0.8), (head.lip_down_front, [0, 0.6, -2.2], 0.8), (seam_top, [0, 0, -0.8], 1.0), (seam_low, [0, 0.2, -0.8], 1.0), (head.lip_corner, [0.8, 0, -0.8], 0.8)),
        "pout": lips((head.lip_low, [0, 2.4, 1.6], 0.8), (head.lip_down_front, [0, 2.4, 3.2], 0.8), (seam_low, [0, 1.4, 1.2], 1.0), (seam_top, [0, 1.4, 0.8], 1.0), (head.pogonion, [0, 2.6, 0.4], 0.8), (head.lip_corner, [-0.6, -1.6, 0], 0.8)),
        "puff": lips((head.hollow, [6.5, 0, 2.0], 1.0), *held) + spread([0.043, 0.232, 0.085], [2.5, 0, 1.0], [0.016, 0.018, 0.03]),
        "aside": solved([(head.lip_corner, [6.0, 0.8, -1.5], 1.0), (head.mirrored(head.lip_corner), [6.0, -0.4, 1.0], 1.0), (seam_top, [5.5, 0, 0], 1.0), (seam_low, [5.5, 0, 0], 1.0), (head.pogonion, [2.0, 0, 0], 0.6)], LOWER, mouth, 0.3, False),
        "flare": lips((head.wing, [2.0, 0.4, 0.4], 1.5), (head.lip_corner, [0, 0, 0], 1.0), *held),
    }
    still = head.groups["eyes"] | head.groups["upper_teeth_and_gums"]
    for field in whole.values():
        field[still] = 0
    return np.stack([whole[name] for name in NAMES])


if __name__ == "__main__":
    for name, field in zip(NAMES, fields()):
        print(f"{name:10}", " ".join(f"{part} {np.round(field[at].mean(0) * 1000, 1)}" for part, at in (("lid", lids.edges()[0][0]), ("low", head.lid_low), ("in", head.brow_in), ("out", head.brow_out), ("corner", head.lip_corner), ("top", head.seam_top), ("low", head.seam_low), ("chin", head.menton), ("teeth", np.flatnonzero(head.groups["lower_teeth_and_gums"])))))
