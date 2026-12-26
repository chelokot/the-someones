import json
from pathlib import Path

import numpy as np

MODELS = Path.home() / "Documents/Projects/sigrid/saga/work/models/weights"
TRAITS = 170

model = np.load(MODELS / "gnm/gnm_head.npz")
groups = {str(name): model["vertex_groups"][i] > 0.5 for i, name in enumerate(model["vertex_group_names"])}
rest = model["template_vertex_positions"].astype(float)
traits = model["vertex_identity_basis"][:TRAITS].astype(float)
faces = model["triangles"]
marks = np.array(json.load(open(MODELS / "glr/metadata.json"))["signatures"][0]["tasks"][0]["landmarks"]["landmark_indices"])
skin = groups["skin_exterior"]


def spot(at, among, count=10):
    allowed = np.flatnonzero(among)
    return allowed[np.argsort(np.linalg.norm(rest[allowed] - at, axis=1))[:count]]


def furthest(among, way, count=10):
    allowed = np.flatnonzero(among)
    peak = allowed[np.argmax(rest[allowed] @ np.asarray(way, float))]
    return spot(rest[peak], among, count)


def mirrored(points):
    return model["mirror_indices"][points]


def eye_corner(side, outer):
    eye = groups["left_eye" if side > 0 else "right_eye"] & groups["eye_exteriors"]
    centre = rest[eye].mean(0)
    radius = np.linalg.norm(rest[eye] - centre, axis=1).max()
    near = skin & (np.linalg.norm(rest - centre, axis=1) < radius * 1.45) & (rest[:, 2] > centre[2])
    return centre, radius, near


SIDE = 1.0 if rest[groups["left_eye"]][:, 0].mean() > 0 else -1.0
middle = np.abs(rest[:, 0]) < 0.004
left = rest[:, 0] * SIDE > 0
centre, radius, lids = eye_corner(1.0, True)
nose = groups["nose_region"] & skin
upper, lower = groups["upper_lip"] & skin, groups["lower_lip"] & skin
chin = groups["chin_region"] & skin
ear = groups["ears"] & left
cheek = groups["left_cheek_region"] & skin
bone = groups["left_zygomatic_region"] & skin
brow = groups["left_brow_region"] & skin
temple = groups["left_temple_region"] & skin
parotid = groups["left_parotid_region"] & skin
forehead = groups["forehead_region"] & skin
under = groups["left_infraorbital_region"] & skin
edge = lids & (np.abs(np.linalg.norm(rest - centre, axis=1) - radius) < 0.0025)

tip = furthest(nose, (0, 0, 1))
wing = furthest(nose & left, (SIDE, -0.4, 0))
root = spot([0, centre[1] + 0.004, rest[nose][:, 2].mean() + 0.01], nose & middle)
base = furthest(nose & middle & (rest[:, 2] > np.quantile(rest[nose][:, 2], 0.4)), (0, -1, 0))
lip_corner = furthest((upper | lower) & left, (SIDE, 0, 0))
lip_top = furthest(upper & middle & (rest[:, 2] > np.quantile(rest[upper][:, 2], 0.5)), (0, 1, 0), 6)
lip_low = furthest(lower & middle & (rest[:, 2] > np.quantile(rest[lower][:, 2], 0.5)), (0, -1, 0), 6)
lip_up_front = furthest(upper & middle, (0, 0, 1), 6)
lip_down_front = furthest(lower & middle, (0, 0, 1), 6)
menton = furthest(chin & middle, (0, -1, 0.3))
pogonion = furthest(chin & middle, (0, 0, 1))
chin_side = furthest(chin & left, (SIDE, -0.6, 0.2))
gonion = furthest(parotid, (SIDE, -1.1, -0.3))
malar = furthest(bone, (SIDE, 0, 0.8))
hollow = spot(rest[cheek].mean(0), cheek, 24)
canthus_out = furthest(edge, (SIDE, 0, -0.4), 4)
canthus_in = furthest(edge, (-SIDE, 0, 0.2), 4)
lid_top = furthest(edge & (np.abs(rest[:, 0] - centre[0]) < 0.003), (0, 1, 0), 4)
lid_low = furthest(edge & (np.abs(rest[:, 0] - centre[0]) < 0.003), (0, -1, 0), 4)
brow_in = furthest(brow, (-SIDE, 0, 0), 14)
brow_out = furthest(brow, (SIDE, 0, 0), 14)
brow_mid = spot(rest[brow].mean(0), brow, 20)
temple_mid = spot(rest[temple].mean(0), temple, 20)
fore_top = furthest(forehead & middle, (0, 1, 0))
fore_mid = spot(rest[forehead & middle].mean(0), forehead & middle)
fore_side = furthest(forehead & left, (SIDE, 0, 0), 14)
crown = furthest(skin, (0, 1, 0), 20)
back = furthest(skin & (rest[:, 1] > centre[1] - 0.02), (0, 0, -1), 20)
wide = furthest(skin & left & ~groups["ears"] & (rest[:, 1] > centre[1] + 0.02), (SIDE, 0, 0), 20)
ear_top, ear_low = furthest(ear, (0, 1, 0)), furthest(ear, (0, -1, 0))
ear_out = furthest(ear, (SIDE, 0, -0.5))
bridge = [spot([SIDE * 0.009, y, np.interp(y, [rest[tip][:, 1].mean(), rest[root][:, 1].mean()], [rest[tip][:, 2].mean(), rest[root][:, 2].mean()]) - 0.007], nose & left, 1)[0] for y in np.linspace(rest[root][:, 1].mean(), rest[tip][:, 1].mean(), 6)[1:5]]
seam = 0.5 * (rest[furthest(upper & middle, (0, -1, 0), 3)][:, 1].mean() + rest[furthest(lower & middle, (0, 1, 0), 3)][:, 1].mean())
seam_top = spot([0, seam, rest[lip_up_front][:, 2].mean() - 0.002], upper & middle, 3)
seam_low = spot([0, seam, rest[lip_down_front][:, 2].mean() - 0.002], lower & middle, 3)
bag = spot(rest[under].mean(0), under, 20)
neck = furthest(skin & left & (np.abs(rest[:, 1] - (rest[menton][:, 1].mean() - 0.05)) < 0.006), (SIDE, 0, 0), 12)

X, Y, Z = 0, 1, 2


def at(points, axis):
    row = np.zeros((len(rest), 3))
    np.add.at(row, (np.asarray(points), axis), 0.5 / len(points))
    np.add.at(row, (mirrored(np.asarray(points)), axis), (-0.5 if axis == X else 0.5) / len(points))
    return row * (SIDE if axis == X else 1.0)


SLIDERS = [
    ("Head", "Width", at(wide, X)), ("Head", "Height", at(crown, Y) - at(menton, Y)), ("Head", "Depth", at(fore_mid, Z) - at(back, Z)),
    ("Forehead", "Height", at(fore_top, Y) - at(brow_mid, Y)), ("Forehead", "Width", at(fore_side, X)), ("Forehead", "Slope", at(fore_mid, Z) - at(brow_in, Z)), ("Forehead", "Temples", at(temple_mid, X)),
    ("Brows", "Height", at(brow_mid, Y) - at(lid_top, Y)), ("Brows", "Ridge", at(brow_mid, Z) - at(canthus_out, Z)), ("Brows", "Arch", at(brow_out, Y) - at(brow_in, Y)),
    ("Eyes", "Apart", at(canthus_in, X)), ("Eyes", "Width", at(canthus_out, X) - at(canthus_in, X)), ("Eyes", "Open", at(lid_top, Y) - at(lid_low, Y)), ("Eyes", "Tilt", at(canthus_out, Y) - at(canthus_in, Y)), ("Eyes", "Deep set", at(root, Z) - at(canthus_in, Z)), ("Eyes", "Bags", at(bag, Z) - at(canthus_out, Z)),
    ("Nose", "Length", at(root, Y) - at(base, Y)), ("Nose", "Width", at(wing, X)), ("Nose", "Bridge width", at(bridge, X)), ("Nose", "Bridge height", at(bridge, Z) - 0.5 * at(root, Z) - 0.5 * at(tip, Z)), ("Nose", "Reach", at(tip, Z) - at(wing, Z)), ("Nose", "Tip up", at(tip, Y) - at(base, Y)),
    ("Cheeks", "Bones wide", at(malar, X)), ("Cheeks", "Bones forward", at(malar, Z) - at(temple_mid, Z)), ("Cheeks", "Full", at(hollow, X)),
    ("Mouth", "Width", at(lip_corner, X)), ("Mouth", "Lower", at(base, Y) - at(lip_top, Y)), ("Mouth", "Upper lip", at(lip_top, Y) - at(seam_top, Y)), ("Mouth", "Lower lip", at(seam_low, Y) - at(lip_low, Y)), ("Mouth", "Forward", at(lip_up_front, Z) - at(lip_corner, Z)), ("Mouth", "Corners up", at(lip_corner, Y) - 0.5 * at(lip_top, Y) - 0.5 * at(lip_low, Y)),
    ("Jaw", "Width", at(gonion, X)), ("Jaw", "Angle low", at(lip_corner, Y) - at(gonion, Y)), ("Jaw", "Chin long", at(lip_low, Y) - at(menton, Y)), ("Jaw", "Chin wide", at(chin_side, X)), ("Jaw", "Chin forward", at(pogonion, Z) - at(lip_low, Z)), ("Jaw", "Neck", at(neck, X)),
    ("Ears", "Size", at(ear_top, Y) - at(ear_low, Y)), ("Ears", "Stick out", at(ear_out, X) - at(wide, X)),
]
reads = np.array([np.einsum("kvc,vc->k", traits, row) for _, _, row in SLIDERS])
spread = np.linalg.norm(reads, axis=1)
reads /= spread[:, None]
sliders = np.linalg.pinv(reads).T
names = [f"{part}: {name}" for part, name, _ in SLIDERS]
fine = np.linalg.svd(reads)[2][len(SLIDERS):]
FINEST = 56
spread_ = np.einsum("fk,kvc->fvc", fine, traits[:, skin & (rest[:, 1] > 0.15)])
fine = np.linalg.eigh(np.einsum("fvc,gvc->fg", spread_, spread_))[1][:, ::-1].T[:FINEST] @ fine

if __name__ == "__main__":
    for name, wide_mm, one in zip(names, spread * 1000, sliders):
        print(f"{name:24} spread {wide_mm:5.2f} mm   strain {np.linalg.norm(one):5.2f}")
    move = np.einsum("sk,kvc->svc", sliders, traits)
    print("each slider moves only itself, worst leak:", np.abs(reads @ sliders.T - np.eye(len(SLIDERS))).max())
    share = 1 - np.linalg.norm(fine, axis=1).sum() / TRAITS
    skin_marks = marks[np.isin(marks, np.flatnonzero(skin))]
    whole = np.einsum("kvc,kvc->", traits[:, skin_marks], traits[:, skin_marks])
    kept = np.linalg.pinv(sliders) @ sliders
    held = np.einsum("jk,kvc->jvc", kept, traits[:, skin_marks])
    print("share of all face variation the named sliders reach:", np.einsum("kvc,kvc->", held, traits[:, skin_marks]) / whole)
