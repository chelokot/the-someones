"""Adds to the chest of faces the ways in which the named places of a head go while the rest of it follows as it does on people.

clay.txt holds one slider a row: group|title|key|a point of the head. The key ends in the way it goes: wide, up or out."""
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from bake import STEPS
from head import groups, model, rest

SPREAD, SURE, REACH, LEVELS = 5.0, 0.0004, 0.5, 1000
WAYS = ("wide", "up", "out")
SIDES = np.array([-1.0, 1.0, 1.0])


def people():
    """How heads differ, the same on both sides, less what only carries a whole head, nods it or makes it bigger."""
    traits = model["vertex_identity_basis"].astype(float)
    traits = (traits + traits[:, model["mirror_indices"]] * SIDES) / 2
    face = np.flatnonzero(groups["hockey_mask"])
    off = rest - rest[face].mean(0)
    whole = np.stack([np.eye(3)[1] + 0 * off, np.eye(3)[2] + 0 * off, np.stack([0 * off[:, 0], -off[:, 2], off[:, 1]], 1), off])
    seen = whole[:, face].reshape(4, -1)
    share = np.linalg.solve(seen @ seen.T, seen @ traits[:, face].reshape(len(traits), -1).T)
    return traits - np.tensordot(share.T, whole, 1)


def fields(rows):
    traits = people()
    ways = [WAYS.index(row[2].rsplit("_", 1)[1]) for row in rows]
    told = np.stack([traits[:, int(row[3]), way] * (1 if way else -1) for row, way in zip(rows, ways)])
    alone = told.T @ np.linalg.inv(told @ told.T + np.eye(len(rows)) * SURE ** 2)
    return np.tensordot((alone * np.linalg.norm(told, axis=1) * SPREAD).T, traits, 1)


def unpacked(path):
    data, at, parts = Path(path).read_bytes(), 8, {}
    for _ in range(struct.unpack_from("<I", data, 4)[0]):
        long = struct.unpack_from("<H", data, at)[0]
        name = data[at + 2:at + 2 + long].decode()
        size, packed = struct.unpack_from("<II", data, at + 2 + long)
        at += long + 10
        parts[name] = (size, data[at:at + packed])
        at += packed
    return parts


def main(path):
    rows = [row.split("|") for row in Path(__file__).with_suffix(".txt").read_text().splitlines()]
    parts = unpacked(path)
    opened = lambda name, kind: np.frombuffer(zlib.decompress(parts[name][1]), kind)
    ours = opened("rest", "<i2").reshape(-1, 3) / 32767 * REACH
    parent = opened("parent", "<u2").astype(int)
    made = fields(rows)[:, cKDTree(rest).query(ours)[1]]
    t = np.clip((ours[:, 1] - 0.100) / 0.030, 0, 1)
    made *= (t * t * (3 - 2 * t))[None, :, None]
    scales = np.abs(made).max((1, 2))
    steps = np.round(made / scales[:, None, None] * LEVELS).astype(int)
    left = steps - np.where((parent != np.arange(len(parent)))[:, None], steps[:, parent], 0)
    wide = np.abs(left) > 126
    for name, values in (("clay scales", (scales * STEPS / LEVELS).astype("<f4")), ("clay steps", np.where(wide, -127, left).astype("i1")), ("clay leaps", left[wide].astype("<i2"))):
        parts[name] = (values.nbytes, zlib.compress(values.tobytes(), 9))
    body = b"".join(struct.pack("<H", len(name)) + name.encode() + struct.pack("<II", size, len(packed)) + packed for name, (size, packed) in parts.items())
    Path(path).write_bytes(b"FACE" + struct.pack("<I", len(parts)) + body)
    print(len(rows), "sliders", sum(len(parts[name][1]) for name in parts if name.startswith("clay")), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
