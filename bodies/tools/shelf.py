import re
from pathlib import Path

import numpy as np


class Garment:
    def __init__(self, folder):
        folder = Path(folder)
        spots, self.uv, self.faces, self.uv_faces = [], [], [], []
        for line in open(next(folder.glob("*.obj")), errors="replace"):
            words = line.split()
            if not words:
                continue
            if words[0] == "v":
                spots.append([float(x) for x in words[1:4]])
            elif words[0] == "vt":
                self.uv.append([float(x) for x in words[1:3]])
            elif words[0] == "f":
                corners = [word.split("/") for word in words[1:]]
                self.faces.append([int(c[0]) - 1 for c in corners])
                self.uv_faces.append([int(c[1]) - 1 if len(c) > 1 and c[1] else 0 for c in corners])
        self.uv = np.array(self.uv)
        self.scale, rows, on = {}, [], False
        for line in open(next(folder.glob("*.mhclo")), errors="replace"):
            words = line.split()
            if not words:
                continue
            if found := re.match(r"([xyz])_scale", words[0]):
                self.scale["xyz".index(found[1])] = (int(words[1]), int(words[2]), float(words[3]))
            if words[0] == "verts":
                on = True
            elif on and re.fullmatch(r"\d+", words[0]):
                rows.append([float(x) for x in words] if len(words) > 1 else [float(words[0])] * 3 + [1, 0, 0, 0, 0, 0])
            elif rows:
                break
        rows = np.array(rows)
        self.anchors, self.shares, self.away = rows[:, :3].astype(int), rows[:, 3:6], rows[:, 6:9]

    def on(self, human, wants):
        raw = human.source.spots + human.moved(wants) * 10
        size = np.ones(3)
        for axis, (a, b, across) in self.scale.items():
            size[axis] = abs(raw[a, axis] - raw[b, axis]) / across
        spots = np.einsum("nk,nkj->nj", self.shares, raw[self.anchors]) + self.away * size
        held = np.einsum("nk,nkj->nj", self.shares, human.hold[self.anchors])
        return spots / 10, held
