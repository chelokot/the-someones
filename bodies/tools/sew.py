import ctypes
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from cloth import Cloth, Shell, facing, layers, limbs_of, neighbours, pieces, rims, smoothed
from human import PARTS, SKIN_ENDS, person, smooth
from shelf import Garment

MODELS = {
    "woman": dict(sex=0, ideal=0.8), "man": dict(sex=1, ideal=0.8),
    "heavy_woman": dict(sex=0, ideal=0.6, weight=1, muscle=0.15), "heavy_man": dict(sex=1, ideal=0.6, weight=1, muscle=0.15),
}
SMALL = 100


@dataclass
class Cut:
    pattern: object
    takes: tuple = ()
    ease: dict = field(default_factory=dict)
    longer: float = 1.0
    wider: float = 1.0
    pins: dict = field(default_factory=dict)
    layered: float = 0.0
    slant: float = 3e-7
    bend: float = 2e-5
    grip: float = 0.4
    drag: float = 3.0
    frames: int = 90
    splits: int = 1
    under: dict = field(default_factory=dict)
    shape: object = None
    trims: tuple = ()
    hangs: float = 0.0
    peek: float = 0.045
    beyond: float = 0.045
    is_stiff: bool = False
    is_on_head: bool = False
    fine: int = 6400
    rough: int = 900


def by_part(held, amounts, usual):
    return sum(held[:, n] * amounts.get(part.partition(".")[0], usual) for n, part in enumerate(PARTS))


def rim_kind(rim, spots, held):
    middle, hold = spots[rim].mean(0), held[rim].mean(0)
    share = lambda *stems: sum(hold[n] for n, part in enumerate(PARTS) if part.partition(".")[0] in stems)
    if share("arm", "fore", "hand") > 0.5:
        return "cuff"
    if share("shin", "foot") > 0.4 and abs(middle[0]) > 0.04:
        return "ankle"
    return "neck" if share("chest", "neck", "collar") > 0.5 else "waist" if share("waist", "pelvis") > 0.8 else "hem"


def worn(human, packs, cut, wants, joints, body):
    if callable(cut.pattern):
        return cut.pattern(human, joints, body)
    garment = Garment(next(Path(packs).glob(f"*/clothes/{cut.pattern}")))
    raw, held = garment.on(human, wants)
    cloth = Cloth(human.wear(raw, held, wants), held, garment.faces, garment.uv, garment.uv_faces)
    label = pieces(cloth.triangles(), len(cloth.spots))
    return cloth.keep([n for n, face in enumerate(cloth.faces) if label[face[0]] in cut.takes])


def carried(small, was, now, faces):
    near = cKDTree(was[faces].mean(1)).query(small.mean(0))[1]
    def frame(spots):
        a, b, c = spots[faces[near]]
        side = (b - a) / np.linalg.norm(b - a)
        out = np.cross(b - a, c - a)
        out /= np.linalg.norm(out)
        return np.array([side, np.cross(out, side), out]), (a + b + c) / 3
    (old, old_at), (new, new_at) = frame(was), frame(now)
    return (small - old_at) @ old.T @ new + new_at


def settled(cloth, start, body, skin):
    return dict(start=start, spots=cloth.spots, faces=cloth.triangles(), held=cloth.held, uv=cloth.uv, uv_faces=cloth.uv_triangles(), tone=cloth.tone, body=body, body_faces=skin)


def cut_for(human, packs, cut, model):
    wants = person(**MODELS[model])
    body, joints = human.stand(wants)
    body, hold = body[:SKIN_ENDS], human.hold[:SKIN_ENDS]
    skin = human.source.quads("body")
    skin = np.vstack([skin[:, [0, 1, 2]], skin[:, [0, 2, 3]]])
    cloth = worn(human, packs, cut, wants, joints, body)
    if cut.shape:
        cloth = cut.shape(cloth, joints, body)
    if cut.is_stiff:
        return settled(cloth, cloth.spots, body, skin)
    for _ in range(cut.splits):
        cloth = cloth.split()
    faces, count = cloth.triangles(), len(cloth.spots)
    near, label = neighbours(faces, count), pieces(faces, count)
    big = np.bincount(label)[label] > SMALL * 4 ** cut.splits / 2
    double = smoothed(layers(cloth.spots, faces, near), near, 3)
    open_ = rims(faces, count)
    edge = np.zeros(count, bool)
    for rim in open_:
        edge[rim] = True
    spots = smoothed(cloth.spots, near, 2, np.where(edge, 0, 0.5) * (1 - np.clip(double, 0, 1)))
    out = smoothed(facing(spots, faces), near, 6)
    eased = spots + out * smoothed(by_part(cloth.held, cut.ease, 0.004), near, 6)[:, None]
    collider = body + facing(body, skin) * by_part(hold, cut.under, 0.0)[:, None]
    shell, limbs = Shell(collider, skin, hold), limbs_of(cloth.held)
    start = shell.over(eased, limbs, 0.004)
    pins = np.maximum(np.clip(double, 0, 1) * cut.layered, cloth.fixed)
    for rim in open_:
        kind = rim_kind(rim, start, cloth.held)
        if kind in cut.pins and not cloth.fixed[rim].any():
            strong, wide = cut.pins[kind]
            pins = np.maximum(pins, strong * (1 - smooth(wide * 0.4, wide, cKDTree(start[rim]).query(start)[0])))
    rest = (start if cloth.rest is None else cloth.rest) * [cut.wider, cut.longer, cut.wider]
    on = big[faces[:, 0]]
    place = np.cumsum(big) - 1
    quads = [[place[c] for c in face] for face in cloth.faces if big[face[0]]]
    hung = start.copy()
    hung[big] = drape(start[big], rest[big], quads, place[faces[on]], pins[big], limbs[big], shell, cut)
    for n in np.unique(label[~big]):
        hung[label == n] = carried(cloth.spots[label == n], cloth.spots, hung, faces[on])
    cloth.spots = hung
    cloth.tone[~big] = 1
    for trim in cut.trims:
        for more in list(trim(cloth, joints, shell)):
            cloth = cloth.with_(more)
    return settled(cloth, start, body, skin)


def solver():
    source = Path(__file__).with_name("drape.c")
    built = Path(tempfile.gettempdir()) / f"drape-{source.stat().st_mtime_ns}.so"
    if not built.exists():
        subprocess.run(["clang", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", str(source), "-o", str(built), "-lm"], check=True)
    return ctypes.CDLL(str(built)).drape


def threads(rest, quads, faces, cut):
    sides = np.array([[face[i], face[(i + 1) % len(face)]] for face in quads for i in range(len(face))])
    slants = np.array([[face[i], face[i + 2]] for face in quads for i in range(len(face) - 2)])
    across = {}
    for face in faces:
        for i in range(3):
            across.setdefault(tuple(sorted((face[i], face[(i + 1) % 3]))), []).append(face[(i + 2) % 3])
    bends = np.array([pair for pair in across.values() if len(pair) == 2])
    ends = [np.unique(np.sort(pairs, 1), axis=0) for pairs in (sides, slants, bends)]
    gives = np.repeat([1e-9, cut.slant, cut.bend], [len(pairs) for pairs in ends])
    ends = np.vstack(ends)
    mixed = np.random.default_rng(1).permutation(len(ends))
    ends, gives = ends[mixed], gives[mixed]
    return ends, np.linalg.norm(rest[ends[:, 0]] - rest[ends[:, 1]], axis=1), gives


def drape(spots, rest, quads, faces, pins, limbs, shell, cut):
    ends, lengths, gives = threads(rest, quads, faces, cut)
    whole, real = lambda a: np.array(a, np.int32, order="C"), lambda a: np.array(a, np.float32, order="C")
    kept = [real(spots), real(spots), real(pins), whole(ends), real(lengths), real(gives), whole(limbs), real(shell.dense), real(shell.dense_out), whole(shell.limbs)]
    at = [ctypes.c_void_p(a.ctypes.data) for a in kept]
    number = ctypes.c_float
    solver()(
        len(spots), at[0], at[1], at[2], len(ends), at[3], at[4], at[5], at[6], len(shell.dense), at[7], at[8], at[9],
        number(0.004), number(cut.grip), number(0.007), number(9.8), number(cut.drag), cut.frames, 24,
    )
    return kept[0].astype(float)


def sew(human, packs, wardrobe, names, room, hands=8):
    room = Path(room)
    room.mkdir(exist_ok=True)
    solver()
    def hang(job):
        name, model = job
        np.savez(room / f"{name}.{model}.npz", **cut_for(human, packs, wardrobe[name], model))
    with ThreadPoolExecutor(hands) as pool:
        list(pool.map(hang, [(name, model) for name in names for model in MODELS]))
