import ctypes
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
from bones import BONES, spread
from cloth import Shell, facing, limbs_of, neighbours, pieces, rims, smoothed
from extras import Skull
from human import AGES, PARTS, SEXES, SKIN_ENDS, Human, person, smooth
from sew import MODELS
from wardrobe import WARDROBE

YEARS = {"baby": 1, "child": 11, "young": 25, "old": 85}
STEPS = (0, 0.5, 1)
CHIN, HEAD_TALL = 5296, 0.218
NECK_AXIS = 0.012
FINE, ROUGH = 6400, 900
GRAIN = 5e-5
SLEEVE_PEEK = 0.035
CUFF_PEEK = 0.006
TOP_PEEK = 0.045
LOWER_ARM = [n for n, part in enumerate(PARTS) if part.startswith(("fore", "hand", "finger"))]
LIES_ON_CLOTH = 0.6
CLEARANCE = 0.0035

both = lambda *names: [f"armslegs/{side}-{name}" for side in "lr" for name in names]
DETAILS = [
    ("Torso", "Shoulders", "shoulders", ["measure/measure-shoulder-dist-incr"], ["measure/measure-shoulder-dist-decr"], 1.0),
    ("Torso", "Chest", "chest", ["torso/torso-scale-depth-incr", "torso/torso-muscle-pectoral-incr"], ["torso/torso-scale-depth-decr", "torso/torso-muscle-pectoral-decr"], 0.6),
    ("Torso", "Bust", "bust", ["breast/female-young-averagemuscle-averageweight-maxcup-averagefirmness"], ["breast/female-young-averagemuscle-averageweight-mincup-averagefirmness"], 1.0),
    ("Torso", "Waist", "waist", ["measure/measure-waist-circ-incr"], ["measure/measure-waist-circ-decr"], 0.8),
    ("Torso", "Belly", "belly", ["stomach/stomach-pregnant-incr"], ["stomach/stomach-tone-incr"], 0.55),
    ("Torso", "Hips", "hips", ["measure/measure-hips-circ-incr"], ["measure/measure-hips-circ-decr"], 0.8),
    ("Torso", "Seat", "seat", ["buttocks/buttocks-volume-incr"], ["buttocks/buttocks-volume-decr"], 1.0),
    ("Arms", "Length", "arm_long", ["measure/measure-upperarm-length-incr", "measure/measure-lowerarm-length-incr"], ["measure/measure-upperarm-length-decr", "measure/measure-lowerarm-length-decr"], 0.5),
    ("Arms", "Thickness", "arm_thick", ["measure/measure-upperarm-circ-incr", *both("lowerarm-fat-incr")], ["measure/measure-upperarm-circ-decr", *both("lowerarm-fat-decr")], 0.8),
    ("Arms", "Hands", "hand_size", both("hand-scale-incr"), both("hand-scale-decr"), 0.6),
    ("Legs", "Length", "leg_long", ["measure/measure-upperleg-height-incr", "measure/measure-lowerleg-height-incr"], ["measure/measure-upperleg-height-decr", "measure/measure-lowerleg-height-decr"], 0.5),
    ("Legs", "Thickness", "leg_thick", ["measure/measure-thigh-circ-incr", "measure/measure-calf-circ-incr"], ["measure/measure-thigh-circ-decr", "measure/measure-calf-circ-decr"], 0.8),
    ("Legs", "Feet", "foot_size", both("foot-scale-incr"), both("foot-scale-decr"), 0.5),
    ("Neck", "Length", "neck_long", ["measure/measure-neck-height-incr"], ["measure/measure-neck-height-decr"], 0.6),
    ("Neck", "Thickness", "neck_thick", [], [], 1.0),
]


def native(name, **kinds):
    source = Path(__file__).with_name(f"{name}.c")
    built = Path(tempfile.gettempdir()) / f"{name}-{source.stat().st_mtime_ns}.so"
    if not built.exists():
        subprocess.run(["clang", "-O3", "-march=native", "-shared", "-fPIC", str(source), "-o", str(built), "-lm"], check=True)
    return ctypes.CDLL(str(built))


def thinned(models, faces, panels, wanted, worst=1e9):
    spots = np.array(np.concatenate(models), np.float32, order="C")
    corners, masks = np.array(faces, np.int32, order="C"), np.array(panels, np.uint64, order="C")
    at = lambda a: ctypes.c_void_p(a.ctypes.data)
    left = native("thin").thin(len(models[0]), len(models), at(spots), at(masks), len(corners), at(corners), wanted, ctypes.c_double(worst))
    return corners[:left].copy()


class Neck:
    def __init__(self, path):
        model = np.load(path)
        self.spots, self.faces = model["template_vertex_positions"].astype(float), model["triangles"]
        out = facing(self.spots, self.faces)
        on = (self.spots[:, 1] < 0.215) & (self.spots[:, 1] > 0.09) & (out[:, 1] > -0.9)
        inner = np.hypot(self.spots[:, 0], self.spots[:, 2] + 0.012) > 0.045
        self.on, self.out = self.spots[on & inner], out[on & inner]
        self.nod = model["skinning_weights"][1, on & inner].astype(float)
        self.tree = cKDTree(self.on)

    @staticmethod
    def edge(spots):
        turn = np.arctan2(spots[:, 0], spots[:, 2] + 0.012)
        return 0.1665 - 0.0165 * (np.maximum(np.cos(turn) + 0.25, 0) / 1.25) ** 1.5

    def under(self, spots, rise):
        for _ in range(6):
            far, near = self.tree.query(spots, k=8)
            share = np.exp(-(far / 0.006) ** 2) + 1e-9
            share /= share.sum(1, keepdims=True)
            out = (self.out[near] * share[..., None]).sum(1)
            away = ((spots - (self.on[near] * share[..., None]).sum(1)) * out).sum(1)
            spots = spots - out * away[:, None]
        over = spots[:, 1] - self.edge(spots) - rise
        return spots - out * (0.0028 * smooth(-0.014, 0.008, over) + 0.007 * smooth(0.010, 0.030, over))[:, None]


def thickened(neck, girth):
    slim = 1 + (girth - 1) * smooth(0.200, 0.155, neck[:, 1]) * smooth(0.085, 0.066, neck[:, 2])
    return np.stack([neck[:, 0] * slim, neck[:, 1], (neck[:, 2] + NECK_AXIS) * slim - NECK_AXIS], 1)


class Body:
    def __init__(self, human, neck):
        self.human, self.neck = human, neck
        source = human.source
        quads = source.quads("body")
        faces = np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        usual = person(sex=0.5, ideal=0.8)
        spots, joints = human.stand(usual)
        size, at = self.head_of(spots)
        inside = (spots - at) / size
        cut = inside[:, 1] > np.minimum(neck.edge(inside) + 0.050, 0.188)
        kept = np.zeros(len(spots), bool)
        kept[:SKIN_ENDS] = ~cut[:SKIN_ENDS]
        faces = faces[kept[faces].all(1)]
        used = np.zeros(len(spots), bool)
        used[faces] = True
        self.skin = np.flatnonzero(used)
        self.cone = source.groups["helper-skirt"]
        self.ids = np.concatenate([self.skin, self.cone])
        place = np.zeros(len(spots), int)
        place[self.ids] = np.arange(len(self.ids))
        self.faces = place[faces]
        rounds = source.quads("helper-skirt")
        self.cone_faces = place[np.vstack([rounds[:, [0, 1, 2]], rounds[:, [0, 2, 3]]])]
        inside = inside[self.ids]
        self.lock = self.locked(inside, 0)
        self.sheath = neck.under(inside, 0)
        self.limb = human.hold[self.ids] * (1 - self.lock[:, None])
        nod = neck.nod[neck.tree.query(self.sheath)[1]]
        self.limb[:, PARTS.index("neck")] += self.lock * (1 - nod)
        self.limb[:, PARTS.index("head")] += self.lock * nod
        self.basis()

    def head_of(self, spots):
        tall = spots[:SKIN_ENDS, 1].max() - spots[CHIN, 1]
        size = 1.02 * (0.4 + 0.6 * tall / HEAD_TALL)
        return size, np.array([0, spots[CHIN, 1] - 0.187 * size, spots[CHIN, 2] - 0.115 * size])

    def neck_of(self, own):
        within = lambda low, high: (self.lock > 0.1) & (self.sheath[:, 1] > low) & (self.sheath[:, 1] < high)
        round_ = lambda spots: np.hypot(spots[:, 0], spots[:, 2] + NECK_AXIS)[within(0.158, 0.180)]
        shoulders = within(0.120, 0.150)
        return np.median(round_(own) / round_(self.sheath)), np.clip((own - self.sheath)[shoulders, 1].mean(), 0, 0.028)

    def row(self, wants, thicker=0.0):
        spots, joints = self.human.stand(wants)
        size, at = self.head_of(spots)
        inside = (spots[self.ids] - at) / size
        girth, rise = self.neck_of(inside)
        met = inside + (thickened(self.neck.under(thickened(inside, 1 / girth), rise), girth + thicker) - inside) * self.locked(inside, rise)[:, None]
        return np.vstack([at + size * met, [joints[part] for part in PARTS], at, [size, girth + thicker, rise], [spots[:SKIN_ENDS, 1].max(), 0, 0]])

    def locked(self, inside, rise):
        lock = smooth(-0.058, -0.018, inside[:, 1] - self.neck.edge(inside) - rise) * smooth(0.098, 0.080, np.hypot(inside[:, 0], inside[:, 2] + NECK_AXIS))
        lock[len(self.skin):] = 0
        return lock

    def basis(self):
        rows, mine = [], lambda **how: self.row(person(ideal=0.8, **how))
        for sex in range(2):
            for age in AGES:
                for muscle in STEPS:
                    for weight in STEPS:
                        rows.append(mine(sex=sex, age=YEARS[age], muscle=muscle, weight=weight))
        for sex in range(2):
            for age in AGES:
                plain = rows[(sex * 4 + AGES.index(age)) * 9 + 4]
                rows += [mine(sex=sex, age=YEARS[age], height=height) - plain for height in (0, 1)]
        middle = person(sex=0.5, ideal=0.8)
        plain = self.row(middle)
        for _, _, key, more, less, strong in DETAILS:
            for names in (less, more):
                rows.append(self.row({**middle, **{name: strong for name in names}}, 0.0 if names else 0.14 if names is more else -0.12) - plain)
        rows = np.array(rows)
        self.middle = rows[:72].mean(0)
        rows[:72] -= self.middle
        flat = rows.reshape(len(rows), -1)
        u, s, v = np.linalg.svd(flat, full_matrices=False)
        for count in range(16, len(s), 2):
            away = np.abs((u[:, :count] * s[:count]) @ v[:count] - flat)
            worst = away.max()
            if worst < 0.006 and np.sqrt((away ** 2).mean(1)).max() < 0.0007:
                break
        reach = np.abs(v[:count]).max(1)
        self.ways, self.shares = v[:count] / reach[:, None], u[:, :count] * s[:count] * reach
        print(f"body: {len(self.skin)} spots, {len(self.faces)} faces, {count} ways, worst {worst * 1000:.2f} mm")

    def shaped(self, model):
        return self.row(person(**MODELS[model]))[: len(self.ids)]


def shaded(spots, faces, around, rays=96, cell=0.009, near=0.014):
    out = facing(spots, faces)
    solid = np.concatenate([around, spots, spots[faces].mean(1)])
    seen, total = np.zeros(len(spots)), np.zeros(len(spots))
    turn = np.arange(rays) * 2.399963
    up = 1 - 2 * (np.arange(rays) + 0.5) / rays
    for way in np.stack([np.cos(turn) * np.sqrt(1 - up * up), up, np.sin(turn) * np.sqrt(1 - up * up)], 1):
        across = np.cross(way, [0.31, 0.9, 0.3])
        across /= np.linalg.norm(across)
        flat = np.stack([across, np.cross(way, across)], 1)
        grid = lambda p: np.floor((p @ flat + 2.5) / cell).astype(int) @ [int(5 / cell), 1]
        cells = grid(solid)
        deep = np.full(int(5 / cell) ** 2, -9.0)
        np.maximum.at(deep, cells, solid @ way)
        lit = np.maximum(out @ way, 0) * (1.2 if way[1] > 0 else 0.8)
        moved = spots + out * 0.004
        seen += lit * smooth(near + 0.02, near, deep[grid(moved)] - moved @ way)
        total += lit
    return smoothed(seen / np.maximum(total, 1e-9), neighbours(faces, len(spots)), 1, 0.5)


def charts(cloth):
    faces, flat, uv = cloth["faces"], cloth["uv_faces"], cloth["uv"].astype(float).copy()
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    pairs = np.concatenate([flat[:, [0, 1]], flat[:, [1, 2]]])
    _, label = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), (len(uv), len(uv))), directed=False)
    names, chart = np.unique(label[flat[:, 0]], return_inverse=True)
    spots = cloth["spots"]
    for n, name in enumerate(names):
        mine = chart == n
        f, g = faces[mine], flat[mine]
        a, b = uv[g[:, 1]] - uv[g[:, 0]], uv[g[:, 2]] - uv[g[:, 0]]
        p, q = spots[f[:, 1]] - spots[f[:, 0]], spots[f[:, 2]] - spots[f[:, 0]]
        area = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        real = np.linalg.norm(np.cross(p, q), axis=1)
        scale = np.sqrt(real.sum() / max(np.abs(area).sum(), 1e-12))
        safe = np.where(np.abs(area) < 1e-14, 1, area)
        down = np.stack([p[:, 1] * b[:, 1] - q[:, 1] * a[:, 1], q[:, 1] * a[:, 0] - p[:, 1] * b[:, 0]], 1) / safe[:, None]
        lead = -(down * real[:, None]).sum(0)
        lead /= np.linalg.norm(lead) + 1e-12
        used = np.unique(g)
        own = (uv[used] - uv[used].mean(0)) * scale
        uv[used] = np.stack([own @ [lead[1], -lead[0]], own @ lead], 1)
    return chart, uv


def outward(spots, faces, flat, on):
    out = facing(spots, faces)
    away = spots - on[cKDTree(on).query(spots)[1]]
    piece = pieces(faces, len(spots))
    turned = np.bincount(piece, (out * away).sum(1))[piece[faces[:, 0]], None] < 0
    return np.where(turned, faces[:, ::-1], faces), np.where(turned, flat[:, ::-1], flat)


def bound(spots, held, body, on, faces):
    middles = on[faces].mean(1)
    limb = body.limb[faces].sum(1)
    on_arm, for_arm = limb[:, LOWER_ARM].sum(1) > 1.5, held[:, LOWER_ARM].sum(1) > 0.5
    far, near = np.zeros((len(spots), 24)), np.zeros((len(spots), 24), int)
    for side in np.unique(for_arm):
        group, mine = np.flatnonzero(on_arm == side), for_arm == side
        far[mine], picked = cKDTree(middles[group]).query(spots[mine], k=24)
        near[mine] = group[picked]
    fits = np.einsum("nkp,np->nk", limb[near] / 3, held)
    flat = np.cross(on[faces[:, 1]] - on[faces[:, 0]], on[faces[:, 2]] - on[faces[:, 0]])
    flat /= np.linalg.norm(flat, axis=1, keepdims=True) + 1e-12
    way = spots[:, None] - middles[near]
    slant = np.linalg.norm(way - flat[near] * (way * flat[near]).sum(-1, keepdims=True), axis=-1)
    cost = far + slant * 1.5 + 0.06 * (1 - np.minimum(fits * 1.5, 1))
    best = near[np.arange(len(spots)), cost.argmin(1)]
    three = faces[best]
    a, b, c = on[three[:, 0]], on[three[:, 1]], on[three[:, 2]]
    ab, ac, ap = b - a, c - a, spots - a
    d00, d01, d11, d20, d21 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1), (ap * ab).sum(1), (ap * ac).sum(1)
    under = d00 * d11 - d01 * d01 + 1e-18
    v, w = np.clip((d11 * d20 - d01 * d21) / under, 0, 1), np.clip((d00 * d21 - d01 * d20) / under, 0, 1)
    v, w = v / np.maximum(v + w, 1), w / np.maximum(v + w, 1)
    return three, np.round(np.stack([v, w], 1) * 255).astype(np.uint8)


def covering(cloth, held, faces, body, on, peek, beyond):
    skin = on[: len(body.skin)]
    out = facing(on, body.faces)[: len(skin)]
    on_limb = lambda hold, *stems: hold[:, [n for n, part in enumerate(PARTS) if part.partition(".")[0] in stems]].sum(1)
    sleeve, leg = (on_limb(body.limb[: len(skin)], *stems) > 0.5 for stems in (("fore", "hand"), ("leg", "shin")))
    arm = on_limb(held, "fore", "hand")
    edges = [rim for rim in rims(faces, len(cloth)) if len(rim) > 24]
    edge = np.concatenate(edges or [np.flatnonzero(cloth[:, 1] > cloth[:, 1].max() - 0.004)])
    up, near = cKDTree(skin).query(cloth[edge])
    is_open = cKDTree(np.concatenate([cloth, *(cloth[faces[:, corners]].mean(1) for corners in ([0, 1, 2], [0, 1], [1, 2]))])).query(skin[near])[0] > up * LIES_ON_CLOTH
    edge, up = edge[is_open], up[is_open]
    high, along = np.zeros(len(skin)), np.zeros(len(skin))
    for mine, fits in ((sleeve, arm > 0.2), (~sleeve, arm < 0.8)):
        rim = fits[edge]
        if not rim.any():
            continue
        tree, own = cKDTree(np.concatenate([cloth[fits], cloth[faces[fits[faces].all(1)]].mean(1)])), np.zeros(mine.sum())
        for lift in np.arange(0.0, 0.30, 0.006):
            far, _ = tree.query(skin[mine] + out[mine] * lift)
            own = np.where((own == 0) & (far < 0.011 + lift * 0.08), lift + 0.001, own)
        far, nearest = cKDTree(cloth[edge[rim]]).query(skin[mine])
        high[mine], along[mine] = own, np.sqrt(np.maximum(far ** 2 - up[rim][nearest] ** 2, 0))
    hides_skin = (high > 0) & (along > np.where(sleeve, SLEEVE_PEEK, np.where(leg, peek, min(peek, TOP_PEEK))))
    hides_cloth = (high > 0) & (along > np.where(sleeve, CUFF_PEEK, min(peek, TOP_PEEK)))
    lined = np.flatnonzero(high)
    far, near = cKDTree(skin[lined]).query(skin)
    high = np.where((high == 0) & (far < beyond), high[lined[near]], high)
    return np.where(high > 0, np.clip(np.round(high * 1000), 1, 63), 0).astype(np.uint8) | np.where(hides_skin, 128, 0).astype(np.uint8) | np.where(hides_cloth, 64, 0).astype(np.uint8)


def off_the_skin(cloth, held, faces, skin, body):
    raised = Shell(skin, body.faces, body.limb[: len(skin)]).over(cloth, limbs_of(held), CLEARANCE)
    return np.where(np.linalg.norm(raised - cloth, axis=1, keepdims=True) > 0, raised, cloth + smoothed(raised - cloth, neighbours(faces, len(cloth)), 4))


def garment(job):
    name, room, body = job
    cut = WARDROBE[name]
    if cut.is_on_head:
        worn = cut.pattern(Skull(body.neck.spots))
        models = [dict(spots=worn.spots, faces=worn.triangles(), held=worn.held, uv=worn.uv, uv_faces=worn.uv_triangles(), tone=worn.tone)] * len(MODELS)
    else:
        models = [np.load(Path(room) / f"{name}.{model}.npz") for model in MODELS]
    first = models[1]
    chart, uv = charts(first)
    faces, flat = outward(first["spots"], first["faces"], first["uv_faces"], body.neck.spots if cut.is_on_head else body.models["man"])
    panels = np.zeros(len(first["spots"]), np.uint64)
    for k in range(3):
        np.bitwise_or.at(panels, faces[:, k], np.uint64(1) << (chart % 64).astype(np.uint64))
    shapes = [model["spots"] if cut.is_stiff or cut.is_on_head else off_the_skin(model["spots"], first["held"], faces, on[: len(body.skin)], body) for model, on in zip(models, body.models.values())]
    fine = thinned(shapes, faces, panels, cut.fine)
    rough = thinned(shapes, fine, panels, cut.rough)
    where = {}
    for f, g, c in zip(faces, flat, chart):
        for spot, flat_spot in zip(f, g):
            where[spot, c % 64] = flat_spot
    masks = [int(m) for m in panels]
    def panel_of(face):
        shared = masks[face[0]] & masks[face[1]] & masks[face[2]]
        return (shared & -shared).bit_length() - 1
    corners, places = {}, []
    def dress(faces):
        rows = []
        for face in faces:
            panel = panel_of(face)
            rows.append([corners.setdefault((spot, panel), len(corners)) for spot in face])
        return np.array(rows, np.uint16)
    fine, rough = dress(fine), dress(rough)
    spots = np.array([spot for spot, _ in corners])
    flats = np.array([where[key] for key in corners])
    seam = np.zeros(len(panels), bool)
    seam[[n for n, m in enumerate(masks) if m & (m - 1)]] = True
    for rim in rims(faces, len(panels)):
        seam[rim] = True
    away = cKDTree(shapes[1][seam]).query(shapes[1][spots])[0] if seam.any() else np.full(len(spots), 1.0)
    held = first["held"]
    bodies = [body.models[model] for model in MODELS]
    cone = (cut.hangs > 0) & (shapes[1][spots, 1] < bodies[1][len(body.skin):, 1].max() - 0.075) & (held[spots][:, LOWER_ARM].sum(1) < 0.5)
    three, share = bound(shapes[1][spots], held[spots], body, bodies[1], body.faces)
    if cone.any():
        three[cone], share[cone] = bound(shapes[1][spots][cone], held[spots][cone], body, bodies[1], body.cone_faces)
    v, w = share[:, 0] / 255, share[:, 1] / 255
    offs = [shape[spots] - (0 if cut.is_on_head else on[three[:, 0]] * (1 - v - w)[:, None] + on[three[:, 1]] * v[:, None] + on[three[:, 2]] * w[:, None]) for shape, on in zip(shapes, bodies)]
    around = [body.neck.spots] if cut.is_on_head else [on[: len(body.skin)] for on in bodies[:2]]
    open_ = sum(shaded(shape, faces, on) for shape, on in zip(shapes, around))[spots] / len(around)
    bones, weights = spread(shapes[1][spots], held[spots], body.joints, cut.hangs)
    cover = np.zeros(len(body.skin), np.uint8) if cut.is_on_head else covering(shapes[1], held, faces, body, bodies[1], cut.peek, cut.beyond)
    _, twin = np.unique(spots, return_index=True)
    twins = twin[np.unique(spots, return_inverse=True)[1]]
    print(f"{name}: {len(spots)} spots, {len(fine)} and {len(rough)} faces, offsets to {max(np.abs(o).max() for o in offs) * 1000:.0f} mm")
    return dict(
        name=name, three=three.astype(np.uint16), share=share, offs=np.stack(offs, 1), bones=bones, weights=weights, twins=twins.astype(np.uint16),
        uv=uv[flats], open=np.round(open_ * 255).astype(np.uint8), tone=first["tone"][spots].astype(np.uint8), away=np.clip(away * 4000, 0, 255).astype(np.uint8),
        cover=cover, fine=fine, rough=rough, is_on_head=cut.is_on_head,
    )


class Book:
    def __init__(self):
        self.pages = [b"SOMEBODY"]

    def number(self, *values):
        self.pages.append(struct.pack(f"<{len(values)}i", *values))

    def real(self, values):
        self.pages.append(np.ascontiguousarray(values, "<f4").tobytes())

    def words(self, text):
        raw = text.encode()
        self.pages.append(struct.pack("<B", len(raw)) + raw)

    def raw(self, values, kind):
        self.pages.append(np.ascontiguousarray(values, kind).tobytes())


def main(sources, head, out):
    sources = Path(sources)
    human = Human(sources / "mh")
    body = Body(human, Neck(head))
    body.models = {model: body.shaped(model) for model in MODELS}
    body.joints = human.stand(person(**MODELS["man"]))[1]
    panels = np.zeros(len(body.ids), np.uint64)
    shapes = [body.models[model] for model in MODELS]
    fine = thinned(shapes, body.faces, panels, 11000, 1e-7)
    rough = thinned(shapes, fine, panels, 2200)
    bones, weights = spread(body.models["man"], body.limb, body.joints, 0)
    open_ = sum(shaded(shape[: len(body.skin)], body.faces, shape[:0]) for shape in shapes[:2]) / 2
    print(f"skin: {len(np.unique(fine))} spots, {len(fine)} and {len(rough)} faces")
    with ProcessPoolExecutor(8) as pool:
        clothes = list(pool.map(garment, [(name, sources / "hung", body) for name in WARDROBE]))
    book = Book()
    skins, all_ = len(body.skin), len(body.ids)
    book.number(all_, skins, len(PARTS), len(body.ways), len(body.shares), len(DETAILS), len(BONES), len(clothes))
    reach = np.abs(body.ways[:, : all_ * 3]).max(1)
    book.real(body.middle)
    book.real(body.shares * reach[None])
    book.real(body.ways[:, all_ * 3:] / reach[:, None])
    is_fine = np.abs(body.shares * reach[None]).max(0) > 0.02
    book.raw(is_fine, "u1")
    for way, far, is_wide in zip(body.ways[:, : all_ * 3], reach, is_fine):
        book.raw(np.round(way / far * (32767 if is_wide else 127)), "<i2" if is_wide else "i1")
    book.raw(bones[:skins], "u1")
    book.raw(weights[:skins], "u1")
    book.raw(np.round(open_ * 255), "u1")
    for faces in (fine, rough):
        book.number(len(faces))
        book.raw(faces, "<u2")
    for one in clothes:
        book.words(one["name"])
        book.number(len(one["three"]), len(one["fine"]), len(one["rough"]), one["is_on_head"])
        book.raw(one["three"], "<u2")
        book.raw(one["share"], "u1")
        book.raw(np.clip(np.round(one["offs"] / GRAIN), -32767, 32767), "<i2")
        book.raw(one["bones"], "u1")
        book.raw(one["weights"], "u1")
        book.raw(one["twins"], "<u2")
        book.raw(np.clip(np.round(one["uv"] / 2 * 32767), -32767, 32767), "<i2")
        for key in ("open", "tone", "away", "cover"):
            book.raw(one[key], "u1")
        book.raw(one["fine"], "<u2")
        book.raw(one["rough"], "<u2")
    whole = b"".join(book.pages)
    Path(out).write_bytes(whole)
    print(f"{out}: {len(whole) / 1e6:.2f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
