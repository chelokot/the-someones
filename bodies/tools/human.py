import json
from pathlib import Path

import numpy as np

SKIN_ENDS = 13380
SIDES = (("R", -1.0), ("L", 1.0))
FINGERS = (1, 2, 3, 4, 5)
AGES = ("baby", "child", "young", "old")
SEXES = ("female", "male")
RACES = ("caucasian", "asian", "african")
SPREAD_ARM, SPREAD_LEG, BENT_ELBOW = 24.0, 3.0, 9.0
STEPS = 64


class Source:
    def __init__(self, root):
        self.root = Path(root) / "makehuman/data"
        spots, faces, groups, self.uvs, self.face_uvs, name = [], [], {}, [], [], None
        for line in open(self.root / "3dobjs/base.obj"):
            words = line.split()
            if not words:
                continue
            if words[0] == "v":
                spots.append([float(x) for x in words[1:]])
            elif words[0] == "vt":
                self.uvs.append([float(x) for x in words[1:3]])
            elif words[0] == "g":
                name = words[1]
            elif words[0] == "f":
                corners = [tuple(int(n) for n in word.split("/")[:2]) for word in words[1:]]
                faces.append((name, [c[0] - 1 for c in corners]))
                groups.setdefault(name, set()).update(c[0] - 1 for c in corners)
        self.spots = np.array(spots)
        self.faces = faces
        self.groups = {name: np.array(sorted(ids)) for name, ids in groups.items()}
        self.skeleton = json.load(open(self.root / "rigs/default.mhskel"))
        self.weights = json.load(open(self.root / "rigs/default_weights.mhw"))["weights"]
        self.known = {}

    def target(self, name):
        if name not in self.known:
            moved = np.zeros_like(self.spots)
            rows = [line.split() for line in open(self.root / "targets" / f"{name}.target") if line.strip() and line[0] != "#"]
            if rows:
                moved[[int(row[0]) for row in rows]] = [[float(x) for x in row[1:4]] for row in rows]
            self.known[name] = moved
        return self.known[name]

    def quads(self, group):
        return np.array([corners for name, corners in self.faces if name == group and len(corners) == 4])

    def joint(self, spots, name):
        return spots[..., self.groups[f"joint-{name}"], :].mean(-2)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def about(axis, degrees):
    a, (x, y, z) = np.radians(degrees), unit(np.asarray(axis, float))
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * cross + (1 - np.cos(a)) * cross @ cross


def between(a, b):
    a, b = unit(a), unit(b)
    axis = np.cross(a, b)
    return np.eye(3) if np.linalg.norm(axis) < 1e-9 else about(axis, np.degrees(np.arctan2(np.linalg.norm(axis), a @ b)))


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


PARTS = ["pelvis", "waist", "chest", "neck", "head"] + [f"{part}.{side}" for side, _ in SIDES for part in (
    "collar", "arm", "fore", "hand", *(f"finger{f}-{k}" for f in FINGERS for k in (1, 2, 3)), "leg", "shin", "foot", "toes")]
PLACES = {
    "pelvis": "pelvis", "waist": "spine-4", "chest": "spine-2", "neck": "neck", "head": "head",
    "collar": "clavicle", "arm": "shoulder", "fore": "elbow", "hand": "hand", "leg": "upper-leg", "shin": "knee", "foot": "ankle", "toes": "toe-3-1",
    **{f"finger{f}-{k}": f"finger-{f}-{k + (1 if f == 1 else 0)}" for f in FINGERS for k in (1, 2, 3)},
}
ABOVE = {
    "waist": "pelvis", "chest": "waist", "neck": "chest", "head": "neck", "collar": "chest", "arm": "collar", "fore": "arm", "hand": "fore",
    "leg": "pelvis", "shin": "leg", "foot": "shin", "toes": "foot",
    **{f"finger{f}-{k}": "hand" if k == 1 else f"finger{f}-{k - 1}" for f in FINGERS for k in (1, 2, 3)},
}


def part_above(part):
    stem, _, side = part.partition(".")
    above = ABOVE[stem]
    return f"{above}.{side}" if side and above not in ("pelvis", "waist", "chest") else above


def part_of(bone):
    name, _, side = bone.partition(".")
    stem = name.rstrip("0123456789-")
    if stem in ("clavicle", "shoulder"): part = "collar"
    elif stem == "upperarm": part = "arm"
    elif stem == "lowerarm": part = "fore"
    elif stem in ("wrist", "metacarpal"): part = "hand"
    elif stem == "finger": part = name
    elif stem == "upperleg": part = "leg"
    elif stem == "lowerleg": part = "shin"
    elif stem == "foot": part = "foot"
    elif stem == "toe": part = "toes"
    elif stem in ("root", "pelvis") or name == "spine05": return "pelvis"
    elif name in ("spine04", "spine03"): return "waist"
    elif name in ("spine02", "spine01") or stem == "breast": return "chest"
    elif name in ("neck01", "neck02"): return "neck"
    else: return "head"
    return f"{part}.{side}"


class Human:
    def __init__(self, root):
        self.source = source = Source(root)
        self.hold = np.zeros((len(source.spots), len(PARTS)))
        for bone, pairs in source.weights.items():
            for spot, weight in pairs:
                self.hold[spot, PARTS.index(part_of(bone))] += weight
        self.rest = self.spots_of(source.spots)
        self.turns = self.pose(self.rest + self.moved(self.usual()))
        lost = self.hold.sum(1) < 0.5
        from scipy.spatial import cKDTree
        near = cKDTree(self.rest[:SKIN_ENDS]).query(self.rest[lost], k=8)[1]
        self.hold[lost] = self.hold[:SKIN_ENDS][near].mean(1)
        self.hold /= self.hold.sum(1, keepdims=True)
        self.rolls = {side: np.array([about(axis, angle * t / STEPS) @ self.turns[f"fore.{side}"] for t in range(STEPS + 1)]) for side, (axis, angle) in self.twist.items()}
        _, joints, spots = self.grounded(self.usual())
        self.ways = self.along(spots, joints)

    @staticmethod
    def spots_of(raw):
        return raw / 10

    def moved(self, wants):
        return sum(self.source.target(name) * share for name, share in wants.items()) / 10

    @staticmethod
    def usual():
        return {f"macrodetails/{race}-{sex}-young": 1 / 6 for race in RACES for sex in SEXES}

    def joints(self, spots):
        def at(part):
            stem, _, side = part.partition(".")
            place = PLACES[stem]
            if side:
                place = f"{side.lower()}-{place}"
            return self.source.joint(spots, place)
        return {part: at(part) for part in PARTS}

    def pose(self, spots):
        at = self.joints(spots)
        turns = {part: np.eye(3) for part in PARTS}
        self.twist = {}
        for side, out in SIDES:
            arm, fore = at[f"fore.{side}"] - at[f"arm.{side}"], at[f"hand.{side}"] - at[f"fore.{side}"]
            low = about((0, 0, 1), out * SPREAD_ARM) @ np.array([0, -1.0, 0])
            first = between(arm, low)
            bent = about((1, 0, 0), -BENT_ELBOW) @ low
            second = between(first @ fore, bent) @ first
            knuckles = second @ (at[f"finger2-1.{side}"] - at[f"finger5-1.{side}"])
            flat = knuckles - bent * (knuckles @ bent)
            wished = np.array([0, 0, 1.0]) - bent * bent[2]
            angle = np.degrees(np.arctan2(np.cross(flat, wished) @ bent, flat @ wished))
            turns[f"arm.{side}"] = first
            turns[f"fore.{side}"] = second
            turns[f"hand.{side}"] = about(bent, angle) @ second
            straight = turns[f"hand.{side}"] @ (at[f"finger3-1.{side}"] - at[f"hand.{side}"])
            turns[f"hand.{side}"] = between(straight, bent) @ turns[f"hand.{side}"]
            for f in FINGERS:
                for k in (1, 2, 3):
                    turns[f"finger{f}-{k}.{side}"] = turns[f"hand.{side}"]
            leg, shin = at[f"shin.{side}"] - at[f"leg.{side}"], at[f"foot.{side}"] - at[f"shin.{side}"]
            down = about((0, 0, 1), out * SPREAD_LEG) @ np.array([0, -1.0, 0])
            turns[f"leg.{side}"] = between(leg, down)
            turns[f"shin.{side}"] = between(shin, down)
            ahead = at[f"toes.{side}"] - at[f"foot.{side}"]
            turn = np.degrees(np.arctan2(ahead[0], ahead[2]))
            turns[f"foot.{side}"] = turns[f"toes.{side}"] = about((0, 1, 0), out * 5.0 - turn)
            self.twist[side] = (bent, angle)
        return turns

    def posed(self, spots, joints, hold, along):
        new = {"pelvis": joints["pelvis"]}
        for part in PARTS[1:]:
            above = part_above(part)
            new[part] = new[above] + self.turns[above] @ (joints[part] - joints[above])
        out = np.zeros_like(spots)
        for n, part in enumerate(PARTS):
            on = hold[:, n] > 0
            stem, _, side = part.partition(".")
            away = spots[on] - joints[part]
            turned = np.einsum("nij,nj->ni", self.rolls[side][along[side][on]], away) if stem == "fore" else away @ self.turns[part].T
            out[on] += hold[on, n, None] * (turned + new[part])
        return out, new

    def along(self, spots, joints):
        steps = {}
        for side, _ in SIDES:
            elbow, axis = joints[f"fore.{side}"], joints[f"hand.{side}"] - joints[f"fore.{side}"]
            steps[side] = np.round(smooth(0.05, 1.0, (spots - elbow) @ axis / (axis @ axis)) * STEPS).astype(int)
        return steps

    def grounded(self, wants):
        spots = self.rest + self.moved(wants)
        ground = self.source.joint(spots, "ground")
        return ground, {part: at - ground for part, at in self.joints(spots).items()}, spots - ground

    def stand(self, wants):
        _, joints, spots = self.grounded(wants)
        return self.posed(spots, joints, self.hold, self.ways)

    def wear(self, spots, hold, wants):
        ground, joints, _ = self.grounded(wants)
        spots = spots - ground
        return self.posed(spots, joints, hold, self.along(spots, joints))[0]


def person(sex=0.5, age=25, weight=0.5, muscle=0.5, height=0.5, ideal=0.5, **details):
    def ladder(value, knots):
        shares = {}
        for (low, a), (high, b) in zip(knots, knots[1:]):
            if low <= value <= high:
                t = (value - low) / (high - low)
                shares[a] = shares.get(a, 0) + 1 - t
                shares[b] = shares.get(b, 0) + t
                return shares
        return {knots[0][1]: 1.0} if value < knots[0][0] else {knots[-1][1]: 1.0}
    ages = ladder(age, ((1, "baby"), (11, "child"), (25, "young"), (85, "old")))
    sexes = {"female": 1 - sex, "male": sex}
    muscles = ladder(muscle, ((0, "min"), (0.5, "average"), (1, "max")))
    weights = ladder(weight, ((0, "min"), (0.5, "average"), (1, "max")))
    wants = {}
    def add(name, share):
        if share > 0:
            wants[name] = wants.get(name, 0) + share
    for s, a in sexes.items():
        for y, b in ages.items():
            for race in RACES:
                add(f"macrodetails/{race}-{s}-{y}", a * b / 3)
            for m, c in muscles.items():
                for w, d in weights.items():
                    add(f"macrodetails/universal-{s}-{y}-{m}muscle-{w}weight", a * b * c * d)
            if height != 0.5:
                add(f"macrodetails/height/{s}-{y}-averagemuscle-averageweight-{'max' if height > 0.5 else 'min'}height", a * b * abs(height * 2 - 1))
            if y != "baby" and ideal != 0.5:
                add(f"macrodetails/proportions/{s}-{y}-averagemuscle-averageweight-{'ideal' if ideal > 0.5 else 'uncommon'}proportions", a * b * abs(ideal * 2 - 1))
    wants.update({name.replace("__", "/"): share for name, share in details.items()})
    return wants
