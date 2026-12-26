import struct
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

import bust
import head
import lids
import points
import roots

ACTS, HAIRS, BEARDS, BROWS = 60, 60000, 30000, 15000
GUIDES = (800, 2400)
STEPS = 5000
REACH, SHELL_NEAR, FAR_FACES = 0.5, 12, (9000, 2600)
GROUPS = ["left_eye", "right_eye", "eyes", "teeth", "gums", "tongue", "mouth_sock", "eye_sockets", "ears", "upper_lip", "lower_lip", "skin_exterior", "chin_region", "nose_region", "hockey_mask"]


class Chest:
    def __init__(self):
        self.parts = []

    def puts(self, name, values, kind):
        values = np.asarray(values)
        assert kind != "<u2" or values.min() >= 0, name
        self.parts.append((name, values.astype(kind).tobytes()))

    def closes(self, path):
        body = b"".join(struct.pack("<H", len(name)) + name.encode() + struct.pack("<II", len(data), len(packed)) + packed for name, data in self.parts for packed in [self.pressed(name, data)])
        Path(path).write_bytes(b"FACE" + struct.pack("<I", len(self.parts)) + body)

    @staticmethod
    def pressed(name, data):
        return data if name.startswith("skin ") else zlib.compress(data, 9)


def tree(faces, count):
    links = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    links = np.concatenate([links, links[:, ::-1]])
    links = links[np.argsort(links[:, 0], kind="stable")]
    first = np.searchsorted(links[:, 0], np.arange(count + 1))
    parent, order, seen = np.full(count, -1), [], np.zeros(count, bool)
    for start in range(count):
        if seen[start]:
            continue
        seen[start], queue = True, [start]
        while queue:
            now = queue.pop(0)
            order.append(now)
            for other in links[first[now]:first[now + 1], 1]:
                if not seen[other]:
                    seen[other], parent[other] = True, now
                    queue.append(other)
    return parent, np.array(order)


def sunk(field, scale):
    return np.round(field / scale * STEPS).astype(int)


def simpler(spots, faces, goal):
    import fast_simplification
    made, corners = fast_simplification.simplify(spots.astype(np.float32), faces.astype(np.int32), target_count=goal)
    used = cKDTree(spots).query(made)[1]
    corners = used[corners]
    return corners[(corners[:, 0] != corners[:, 1]) & (corners[:, 1] != corners[:, 2]) & (corners[:, 2] != corners[:, 0])]


def main(nets, out):
    chest, rest = Chest(), head.rest
    gone = head.groups["eye_exteriors"] | (rest[:, 1] < 0.099)
    faces = head.faces[~gone[head.faces].any(1)]
    kept = np.unique(faces)
    where = np.full(len(rest), -1)
    where[kept] = np.arange(len(kept))
    faces = where[faces]
    parent, order = tree(faces, len(kept))
    where = where.copy()
    place = np.empty(len(kept), int)
    place[order] = np.arange(len(kept))
    where[kept] = place[where[kept]]
    kept, faces = kept[order], place[faces]
    parent = np.where(parent[order] < 0, -1, place[parent[order]])
    count = len(kept)
    print("points", count, "faces", len(faces))
    chest.puts("rest", np.round(rest[kept] / REACH * 32767), "<i2")
    chest.puts("faces", faces, "<u2")
    for k, goal in enumerate(FAR_FACES):
        solid = faces[~(head.groups["mouth_sock"] | head.groups["tongue"] | head.groups["gums"] | head.groups["eye_sockets"])[kept][faces].all(1)]
        chest.puts(f"faces {k + 1}", simpler(rest[kept], solid, goal), "<u2")
    chest.puts("parent", np.where(parent < 0, np.arange(count), parent), "<u2")
    chest.puts("groups", sum((head.groups[name][kept].astype(int) << k) for k, name in enumerate(GROUPS)), "<u2")
    chest.puts("mirror", where[head.model["mirror_indices"][kept]], "<i4")

    fields = np.concatenate([np.einsum("sk,kvc->svc", basis, head.traits) for basis in (head.sliders, head.fine)] + [strongest(), points.fields, lively()])[:, kept]
    scales = np.abs(fields).max((1, 2))
    steps = np.stack([sunk(field, scale) for field, scale in zip(fields, scales)])
    left = steps - np.where(parent[:, None] >= 0, steps[:, np.maximum(parent, 0)], 0)
    wide = np.abs(left) > 126
    print("fields", len(fields), "written wide", wide.mean())
    chest.puts("scales", scales, "<f4")
    chest.puts("steps", np.where(wide, -127, left), "i1")
    chest.puts("leaps", left[wide], "<i2")
    chest.puts("names", np.frombuffer("\n".join(head.names + points.names).encode(), np.uint8), "u1")
    chest.puts("leans", head.sliders @ head.sliders.T, "<f4")

    zones, line, turn = roots.scalp(rest)
    ears = head.groups["ears"]
    zones[ears] = 0
    beards = roots.beard(rest) * (head.skin & ~ears)[:, None]
    along, across = roots.brow(rest)
    across = np.where(rest[:, 2] > 0.05, across, 1.0)
    lips = ((head.groups["upper_lip"] | head.groups["lower_lip"]) & head.skin).astype(float)
    links = np.concatenate([head.faces[:, [0, 1]], head.faces[:, [1, 2]], head.faces[:, [2, 0]]])
    total, near = np.zeros(len(rest)), np.zeros(len(rest))
    np.add.at(total, links[:, 0], lips[links[:, 1]])
    np.add.at(near, links[:, 0], 1)
    lips = 0.5 * lips + 0.5 * total / np.maximum(near, 1)
    kind = np.zeros(len(rest))
    for value, names in ((1, ["eyes"]), (2, ["teeth"]), (3, ["gums", "tongue", "mouth_sock"]), (4, ["eye_sockets"])):
        for name in names:
            kind[head.groups[name]] = value
    open_ = np.load(nets / "open.npy")
    chest.puts("shares", np.round(np.concatenate([kind[:, None] / 255, open_[:, None], lips[:, None], zones, beards], 1)[kept] * 255), "u1")
    chest.puts("nod", np.round(np.clip(np.where(head.skin, head.model["skinning_weights"][1], 1.0), 0, 1)[kept] * 255), "u1")
    chest.puts("lines", np.stack([np.where(ears, -1, line), turn, along, across], 1)[kept], "<f4")

    led, crowd = roots.plant(GUIDES[1], HAIRS, BEARDS, BROWS)
    for name, planted in (("led", led), ("crowd", crowd)):
        chest.puts(f"{name} corners", where[planted.corners], "<u2")
        chest.puts(f"{name} weights", np.round(planted.shares[:, :2] * 65535), "<u2")
        chest.puts(f"{name} fixed", np.concatenate(planted.fixed[:3], 1)[:planted.count], "<f4")
        chest.puts(f"{name} chance", planted.living(rest, rest)[0][:planted.count, 3], "<f4")
    chest.puts("spans", [value for k in range(5) for value in led.spans[k]], "<u4")
    chest.puts("kinds", led.living(rest, np.ones_like(rest))[1][:led.count, 3], "u1")
    for guides in GUIDES:
        reach, near = cKDTree(led.rest[:guides]).query(crowd.rest, k=3)
        share = np.exp(-(reach / (0.0035 * np.sqrt(GUIDES[1] / guides))) ** 2) + 1e-6
        share /= share.sum(1, keepdims=True)
        chest.puts(f"near {guides}", near, "<u2")
        chest.puts(f"near shares {guides}", np.round(share[:, :2] * 65535), "<u2")
    leads = cKDTree(led.rest[:roots.LEADS]).query(led.rest[:GUIDES[1]])[1]
    chest.puts("leads", leads, "<u2")

    corners, shares = bust.held()
    worn, _ = bust.bust(rest)
    fixed = bust.body.reshape(-1, 3)
    chest.puts("bust", fixed, "<f4")
    chest.puts("bust corners", where[corners], "<u2")
    chest.puts("bust shares", shares, "<f4")
    chest.puts("bust rings", bust.up, "<f4")
    chest.puts("bust faces", bust.faces, "<u2")

    hull = roots.hull
    order = np.argsort(-roots.heavy, 1)[:, :SHELL_NEAR]
    share = np.take_along_axis(roots.heavy, order, 1)
    chest.puts("shell hull", where[hull], "<u2")
    dressed = np.flatnonzero((worn[:, 1] > -0.05) & (worn[:, 1] < 0.150))
    rows = np.concatenate([np.arange(len(hull)), len(hull) + dressed])
    chest.puts("shell near", rows[np.take_along_axis(roots.near, order, 1)], "<u2")
    chest.puts("shell shares", np.round(share / share.sum(1, keepdims=True) * 65535), "<u2")

    for name, edge in zip(("upper", "lower"), lids.edges()[0]):
        chest.puts(f"lid {name}", where[edge], "<u2")
        chest.puts(f"lid {name} mirrored", where[head.mirrored(edge)], "<u2")
    upper = np.flatnonzero(head.groups["upper_teeth_and_gums"])
    upper = upper[np.linspace(0, len(upper) - 1, 90).astype(int)]
    chest.puts("jaw upper", where[upper], "<u2")
    chest.puts("jaw solved", np.linalg.pinv(np.c_[rest[upper], np.ones(len(upper))]), "<f4")
    lower = np.zeros(len(rest), bool)
    lower[head.groups["lower_teeth_and_gums"] | head.groups["tongue"]] = True
    chest.puts("jaw lower", where[np.flatnonzero(lower)], "<u2")
    chest.puts("seam", [*where[head.seam_top], *where[head.seam_low]], "<u2")
    chest.puts("bite", where[np.flatnonzero(head.groups["upper_teeth_and_gums"] & head.groups["teeth"] & (np.abs(rest[:, 0]) < 0.006))], "<u2")
    fitted(chest, where)

    known = np.load(nets / "skins.npz")["known"]
    for k, sheet in enumerate(known):
        chest.parts.append((f"skin {k:02}", cv2.imencode(".jpg", sheet[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])[1].tobytes()))
    tones = np.load(nets / "tones.npz")
    small = lambda field: cv2.resize(field.astype(np.float32), (80, 256), interpolation=cv2.INTER_AREA)
    ways = np.stack([small(way) for way in tones["ways"]]) * tones["scale"][:, None, None, None] / 127
    scale = np.abs(ways).max((1, 2, 3))
    chest.puts("tone usual", small(tones["mean"]), "<f4")
    chest.puts("tone scales", scale, "<f4")
    chest.puts("tone ways", np.round(ways / scale[:, None, None, None] * 127), "i1")
    chest.closes(out)
    for name, data in chest.parts:
        print(f"{name:20} {len(data):9} {len(Chest.pressed(name, data)):9}")
    print("all", Path(out).stat().st_size)


def lively():
    moods, rest = head.model["expression_basis"].astype(float), head.rest
    centre = rest[head.groups["left_eye"]].mean(0)
    left = head.groups["skin_exterior"]
    upper, lower = lids.edges()[0]
    order = np.argsort(rest[lower][:, 0])
    met = np.stack([np.interp(rest[upper][:, 0], rest[lower][order, 0], rest[lower][order, k]) for k in range(3)], 1)
    calm = np.flatnonzero(left)[::9]

    def solved(wants, firm):
        rows, goals = [np.eye(len(moods)) * firm], [np.zeros(len(moods))]
        for at, goal, weight in wants:
            rows.append(moods[:, at].reshape(len(moods), -1).T * 1000 * weight)
            goals.append(np.broadcast_to(goal, (len(at), 3)).ravel() * 1000 * weight)
        share = np.linalg.lstsq(np.concatenate(rows), np.concatenate(goals), rcond=None)[0]
        return np.tensordot(share, moods, 1)

    shut = [(upper, met - rest[upper], 3.0), (lower, 0.0, 2.0)]
    shut += [(head.mirrored(at), np.asarray(goal) * [-1, 1, 1] if np.ndim(goal) else goal, weight) for at, goal, weight in shut]
    away = calm[np.linalg.norm(rest[calm] * [np.sign(rest[calm][:, :1]).ravel()[0], 1, 1] - centre, axis=1) > 0]
    away = away[np.minimum(*(np.linalg.norm(rest[away] - centre * [side, 1, 1], axis=1) for side in (1, -1))) > 0.028]
    still = lambda reach: calm[np.linalg.norm(rest[calm] - [0, 0.225, 0.09], axis=1) > reach]
    corner = lambda out, up, back: [(head.lip_corner, [out * head.SIDE, up, back], 1.0), (head.mirrored(head.lip_corner), [-out * head.SIDE, up, back], 1.0)]
    speech = [(head.menton, [0, -0.013, -0.004], 1.5), (head.pogonion, [0, -0.012, -0.004], 1.5), (np.asarray(head.seam_low), [0, -0.012, -0.003], 1.5), (np.asarray(head.seam_top), [0, 0.0004, 0], 1.5), (still(0.085), 0.0, 0.2)]
    smile = [*corner(0.006, 0.006, -0.004), (head.hollow, [0.002 * head.SIDE, 0.002, 0.001], 0.5), (head.mirrored(head.hollow), [-0.002 * head.SIDE, 0.002, 0.001], 0.5), (np.asarray(head.seam_low), 0.0, 1.0), (np.asarray(head.seam_top), 0.0, 1.0), (still(0.10), 0.0, 0.2)]
    made = [solved(shut + [(away, 0.0, 0.3)], 0.3), solved(speech, 0.3), solved(smile, 0.3)]
    print("shut", np.abs(made[0][upper] - met + rest[upper]).max() * 1000, "speech", made[1][head.menton].mean(0) * 1000, "smile", made[2][head.lip_corner].mean(0) * 1000)
    return np.stack(made)


def strongest():
    moods, on = head.model["expression_basis"].astype(float), useful()
    return moods[np.argsort(-np.linalg.norm(moods[:, on].reshape(len(moods), -1), axis=1))[:ACTS]]


def useful():
    rest, marks = head.rest, head.marks
    throat = rest[head.menton][:, 1].mean() + 0.12 * (rest[head.tip][:, 1].mean() - rest[head.menton][:, 1].mean())
    near = (rest[marks][:, 2] > rest[head.menton][:, 2].mean() - 0.055) & (rest[marks][:, 1] > rest[head.menton][:, 1].mean() - 0.006)
    return marks[near | (rest[marks][:, 1] > throat + 0.03)]


def fitted(chest, where):
    on = useful()
    chest.puts("marks", where[on], "<u2")
    chest.puts("marks kept", np.flatnonzero(np.isin(head.marks, on)), "<u2")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
