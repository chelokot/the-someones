import numpy as np
from scipy.spatial import cKDTree

import head
import lids

POINTS = [
    ("Forehead", "Middle", 0, 340, 15, "yz"), ("Forehead", "Side", 34, 340, 14, "xz"), ("Forehead", "Temple", 62, 318, 13, "xz"), ("Forehead", "Between brows", 0, 318, 7, "yz"),
    ("Brow bone", "Inner", 13, 316, 6, "yz"), ("Brow bone", "Middle", 31, 321, 7, "yz"), ("Brow bone", "Outer", 50, 314, 7, "xyz"),
    ("Eyes", "Inner corner", 13.5, 301, 4, "xyz"), ("Eyes", "Lid fold inside", 21, 312, 4, "yz"), ("Eyes", "Lid fold middle", 31, 313.5, 4, "yz"), ("Eyes", "Lid fold outside", 42, 310, 4.5, "yz"), ("Eyes", "Outer corner", 50, 302, 4.5, "xyz"),
    ("Eyes", "Under, inside", 21, 291, 4.5, "yz"), ("Eyes", "Under, outside", 38, 290, 5, "yz"), ("Eyes", "Bag", 28, 281, 6, "yz"),
    ("Nose", "Root", 0, 303, 5, "yz"), ("Nose", "Root side", 8.5, 301, 4, "xz"), ("Nose", "Bridge", 0, 289, 5, "yz"), ("Nose", "Bridge side", 8, 287, 4.5, "xz"), ("Nose", "Above the tip", 0, 277, 4, "yz"), ("Nose", "Tip", 0, 267, 4, "yz"),
    ("Nose", "Tip side", 6.5, 267, 3.5, "xyz"), ("Nose", "Under the tip", 0, 257, 3.2, "yz"), ("Nose", "Wing", 16, 262, 4, "xyz"), ("Nose", "Wing bottom", 13, 255, 3, "xyz"), ("Nose", "Beside the wing", 21, 266, 4.5, "xz"),
    ("Mouth", "Under the nose", 0, 246, 4, "yz"), ("Mouth", "Above the lip", 13, 246, 5, "yz"), ("Mouth", "Upper lip middle", 0, 238, 3, "yz"), ("Mouth", "Upper lip peak", 5.5, 239, 3, "xyz"), ("Mouth", "Upper lip side", 14, 236, 3.5, "yz"),
    ("Mouth", "Corner", 24, 231, 4, "xyz"), ("Mouth", "Lower lip middle", 0, 226, 3.5, "yz"), ("Mouth", "Lower lip side", 11, 227, 3.5, "yz"), ("Mouth", "Beside the mouth", 32, 233, 7, "xz"),
    ("Chin", "Under the lip", 0, 216, 5, "yz"), ("Chin", "Front", 0, 203, 6, "yz"), ("Chin", "Bottom", 0, 189, 6, "yz"), ("Chin", "Corner", 15, 193, 6, "xyz"), ("Chin", "Side", 25, 207, 7, "xz"),
    ("Jaw", "Front edge", 34, 199, 8, "xyz"), ("Jaw", "Middle edge", 47, 206, 9, "xyz"), ("Jaw", "Angle", 57, 217, 10, "xyz"), ("Jaw", "Below the ear", 63, 240, 10, "x"),
    ("Neck", "Side", 55, 168, 20, "xz"), ("Neck", "Front", 0, 168, 18, "yz"), ("Neck", "Under the jaw", 34, 184, 13, "xy"),
    ("Cheeks", "Bone", 52, 284, 8, "xyz"), ("Cheeks", "Bone back", 65, 280, 9, "x"), ("Cheeks", "Apple", 36, 270, 8, "xyz"), ("Cheeks", "Fold", 27, 252, 6, "xz"), ("Cheeks", "Hollow", 46, 246, 10, "xz"),
]
LIMIT = {"Neck": 0.0050}


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def moves():
    rest, front = head.rest, np.flatnonzero(head.skin & ~head.groups["ears"] & (head.rest[:, 2] > 0.035))
    eyes = cKDTree(rest[head.groups["eye_exteriors"]]).query(rest)[0]
    seam = (rest[head.seam_top][:, 1].mean() + rest[head.seam_low][:, 1].mean()) / 2
    solid = ~(head.groups["eyes"] | head.groups["eye_sockets"] | head.groups["teeth"] | head.groups["gums"] | head.groups["tongue"])
    names, fields = [], []
    for part, name, x, y, wide, axes in POINTS:
        spot = rest[front[np.argmin(np.hypot(rest[front, 0] - x / 1000, rest[front, 1] - y / 1000))]] * [1, 1, 1]
        spot[0] = x / 1000
        pull = np.zeros((2, len(rest)))
        for k, side in enumerate((1, -1)):
            pull[k] = np.exp(-(((rest - spot * [side, 1, 1]) / (wide * 1.25 / 1000)) ** 2).sum(1))
        if x == 0:
            pull[1] = 0
        pull *= solid * smooth(0.0002, 0.0040, eyes)
        if part == "Mouth" and "lip" in name.lower() and "Above" not in name:
            above = smooth(-0.0012, 0.0012, rest[:, 1] - seam)
            pull *= above if "Upper" in name else 1 - above
        for axis in axes:
            field = np.zeros((len(rest), 3))
            field[:, "xyz".index(axis)] = pull[0] - pull[1] if axis == "x" else pull[0] + pull[1]
            names.append(f"{part}: {name} {dict(x='wide', y='up', z='out')[axis]}")
            fields.append(field * LIMIT.get(part, 0.0016))
    more, slides = lids.slides()
    return names + more, np.concatenate([np.stack(fields), slides])


names, fields = moves()
