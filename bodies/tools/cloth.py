import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from human import PARTS, unit

LIMBS = {"trunk": 1, "arm.L": 2, "arm.R": 4, "leg.L": 8, "leg.R": 16}


class Cloth:
    def __init__(self, spots, held, faces, uv, uv_faces, tone=None, fixed=None):
        self.spots, self.held, self.faces, self.uv, self.uv_faces = spots, held, faces, uv, uv_faces
        self.tone = np.zeros(len(spots), int) if tone is None else tone
        self.fixed = np.zeros(len(spots)) if fixed is None else fixed
        self.rest = None

    def keep(self, faces):
        used = np.unique(np.concatenate([self.faces[f] for f in faces]))
        place = np.zeros(len(self.spots), int)
        place[used] = np.arange(len(used))
        return Cloth(self.spots[used], self.held[used], [[place[c] for c in self.faces[f]] for f in faces], self.uv, [self.uv_faces[f] for f in faces], self.tone[used], self.fixed[used])

    def with_(self, other):
        more, more_uv = len(self.spots), len(self.uv)
        both = Cloth(
            np.vstack([self.spots, other.spots]), np.vstack([self.held, other.held]), self.faces + [[c + more for c in f] for f in other.faces],
            np.vstack([self.uv, other.uv]), self.uv_faces + [[c + more_uv for c in f] for f in other.uv_faces], np.concatenate([self.tone, other.tone]), np.concatenate([self.fixed, other.fixed]),
        )
        if self.rest is not None or other.rest is not None:
            both.rest = np.vstack([own.spots if own.rest is None else own.rest for own in (self, other)])
        return both

    def split(self):
        edges, uv_edges = {}, {}
        spots, held, tone, fixed, uv = (list(own) for own in (self.spots, self.held, self.tone, self.fixed, self.uv))
        def half(a, b):
            key = (min(a, b), max(a, b))
            if key not in edges:
                edges[key] = len(spots)
                spots.append((spots[a] + spots[b]) / 2)
                held.append((held[a] + held[b]) / 2)
                tone.append(tone[a])
                fixed.append((fixed[a] + fixed[b]) / 2)
            return edges[key]
        def half_uv(a, b):
            key = (min(a, b), max(a, b))
            if key not in uv_edges:
                uv_edges[key] = len(uv)
                uv.append((uv[a] + uv[b]) / 2)
            return uv_edges[key]
        faces, uv_faces = [], []
        for face, flat in zip(self.faces, self.uv_faces):
            n, middle, flat_middle = len(face), len(spots), len(uv)
            spots.append(np.mean([self.spots[c] for c in face], 0))
            held.append(np.mean([self.held[c] for c in face], 0))
            tone.append(self.tone[face[0]])
            fixed.append(np.mean([self.fixed[c] for c in face]))
            uv.append(np.mean([self.uv[c] for c in flat], 0))
            sides = [half(face[i], face[(i + 1) % n]) for i in range(n)]
            flats = [half_uv(flat[i], flat[(i + 1) % n]) for i in range(n)]
            faces += [[face[i], sides[i], middle, sides[i - 1]] for i in range(n)]
            uv_faces += [[flat[i], flats[i], flat_middle, flats[i - 1]] for i in range(n)]
        finer = Cloth(np.array(spots), np.array(held), faces, np.array(uv), uv_faces, np.array(tone), np.array(fixed))
        if self.rest is not None:
            halves = np.array(list(edges))
            finer.rest = np.empty((len(spots), 3))
            finer.rest[:len(self.rest)] = self.rest
            finer.rest[list(edges.values())] = self.rest[halves].mean(1)
            finer.rest[[face[2] for face in faces]] = [self.rest[face].mean(0) for face in self.faces for _ in face]
        return finer

    def triangles(self):
        return np.array([[f[0], f[i], f[i + 1]] for f in self.faces for i in range(1, len(f) - 1)])

    def uv_triangles(self):
        return np.array([[f[0], f[i], f[i + 1]] for f in self.uv_faces for i in range(1, len(f) - 1)])


def neighbours(faces, count):
    rows = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    rows = np.concatenate([rows, rows[:, ::-1]])
    near = coo_matrix((np.ones(len(rows)), rows.T), (count, count)).tocsr()
    near.data[:] = 1
    return near


def pieces(faces, count):
    return connected_components(neighbours(faces, count), directed=False)[1]


def rims(faces, count):
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
    kinds, times = np.unique(edges, axis=0, return_counts=True)
    open_ = kinds[times == 1]
    if not len(open_):
        return []
    _, label = connected_components(coo_matrix((np.ones(len(open_)), open_.T), (count, count)), directed=False)
    on = np.zeros(count, bool)
    on[open_] = True
    return [np.flatnonzero(on & (label == n)) for n in np.unique(label[on])]


def smoothed(values, near, times, free=1.0):
    step = diags(1 / np.asarray(near.sum(1)).ravel()) @ near
    free = free if np.isscalar(free) else free.reshape(-1, *[1] * (values.ndim - 1))
    for _ in range(times):
        values = values + (step @ values - values) * free
    return values


def facing(spots, faces):
    flat = np.cross(spots[faces[:, 1]] - spots[faces[:, 0]], spots[faces[:, 2]] - spots[faces[:, 0]])
    out = np.zeros_like(spots)
    for k in range(3):
        np.add.at(out, faces[:, k], flat)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def limbs_of(held):
    limbs = np.zeros(len(held), int)
    for n, part in enumerate(PARTS):
        stem, _, side = part.partition(".")
        kind = "arm" if stem in ("arm", "fore", "hand") or stem.startswith("finger") else "leg" if stem in ("leg", "shin", "foot", "toes") else "trunk"
        limbs[held[:, n] > 0.12] |= LIMBS[kind if kind == "trunk" else f"{kind}.{side}"]
    return limbs


class Shell:
    def __init__(self, spots, faces, held):
        self.spots, self.faces = spots, faces
        self.out = facing(spots, faces)
        self.dense = np.concatenate([spots, spots[faces].mean(1)])
        self.dense_out = np.concatenate([self.out, unit(self.out[faces].sum(1))])
        self.dense_held = np.concatenate([held, held[faces].mean(1)])
        self.limbs = limbs_of(self.dense_held)
        self.trees = [(limb, on, cKDTree(self.dense[on])) for limb in LIMBS.values() for on in [np.flatnonzero(self.limbs & limb)]]

    def nearest(self, spots, limbs):
        far, near = np.full(len(spots), np.inf), np.zeros(len(spots), int)
        for limb, on, tree in self.trees:
            mine = np.flatnonzero(limbs & limb)
            if len(mine):
                away, found = tree.query(spots[mine])
                closer = away < far[mine]
                far[mine[closer]], near[mine[closer]] = away[closer], on[found[closer]]
        return near

    def over(self, spots, limbs, gap, times=4):
        for _ in range(times):
            near = self.nearest(spots, limbs)
            high = ((spots - self.dense[near]) * self.dense_out[near]).sum(1)
            spots = spots + self.dense_out[near] * np.maximum(gap - high, 0)[:, None]
        return spots


def layers(spots, faces, near):
    ring = near + near @ near + near @ near @ near
    pairs = cKDTree(spots).query_pairs(0.007, output_type="ndarray")
    found = np.zeros(len(spots))
    if len(pairs):
        found[pairs[np.asarray(ring[pairs[:, 0], pairs[:, 1]]).ravel() == 0].ravel()] = 1
    return found
