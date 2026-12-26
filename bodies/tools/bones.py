import numpy as np

from human import FINGERS, PARTS, smooth

LIMB = ["collar", "deltoid", "arm", "biceps", "elbow", "fore", "wrist", "hand", *(f"finger{f}-{k}" for f in FINGERS for k in (1, 2, 3)), "groin", "leg", "knee", "shin", "foot", "toes"]
BONES = ["pelvis", "waist", "chest", "neck", "head", "hem", "skirt_back", "skirt.R", "skirt.L"] + [f"{name}.{side}" for side in "RL" for name in LIMB]


def through(shares, a, b, half):
    both = np.minimum(shares[a], shares[b])
    shares[half] = shares[half] + 2 * both
    shares[a] = shares[a] - both
    shares[b] = shares[b] - both


def spread(spots, held, joints, hangs):
    shares = {name: np.zeros(len(spots)) for name in BONES}
    for n, part in enumerate(PARTS):
        shares[part] = np.maximum(held[:, n], 0)
    for side in "RL":
        at = {part: joints[f"{part}.{side}"] for part in ("arm", "fore", "hand", "leg", "shin", "foot")}
        along = lambda a, b: np.clip((spots - at[a]) @ (at[b] - at[a]) / ((at[b] - at[a]) @ (at[b] - at[a])), 0, 1)
        arm, fore = f"arm.{side}", f"fore.{side}"
        trunk = shares["chest"] + shares[f"collar.{side}"]
        both = np.minimum(trunk, shares[arm])
        for name in ("chest", f"collar.{side}"):
            shares[name] = shares[name] - both * shares[name] / np.maximum(trunk, 1e-9)
        shares[arm] = shares[arm] - both
        shares[f"deltoid.{side}"] = 2 * both
        through(shares, arm, fore, f"elbow.{side}")
        low, upper = smooth(0.2, 0.9, along("arm", "fore")), shares[arm]
        shares[arm], shares[f"biceps.{side}"] = upper * (1 - low), upper * low
        turned, lower = along("fore", "hand") * 2, shares[fore]
        shares[fore] = lower * np.clip(1 - turned, 0, 1)
        shares[f"wrist.{side}"] = lower * np.clip(1 - np.abs(turned - 1), 0, 1)
        shares[f"hand.{side}"] = shares[f"hand.{side}"] + lower * np.clip(turned - 1, 0, 1)
        through(shares, "pelvis", f"leg.{side}", f"groin.{side}")
        through(shares, f"leg.{side}", f"shin.{side}", f"knee.{side}")
    if hangs:
        hem = joints["leg.L"][1]
        low = smooth(hem + 0.06, hem - 0.14, spots[:, 1]) * hangs
        turn = np.arctan2(spots[:, 2] - joints["leg.L"][2], np.abs(spots[:, 0]))
        side = smooth(-0.09, 0.09, spots[:, 0])
        back = smooth(-0.1, -0.9, turn)
        flank = 1 - back
        knee = joints["shin.L"][1]
        below = smooth(knee + 0.05, knee - 0.10, spots[:, 1])
        legs = [name for name in BONES if name.partition(".")[0] in ("pelvis", "groin", "leg", "knee", "shin")]
        loose = sum(shares[name] for name in legs)
        for name in legs:
            shares[name] = shares[name] * (1 - low)
        shares["hem"] = loose * low * below
        low = low * (1 - below)
        shares["skirt_back"] = loose * low * back
        shares["skirt.L"] = loose * low * flank * side
        shares["skirt.R"] = loose * low * flank * (1 - side)
    table = np.stack([shares[name] for name in BONES], 1)
    order = np.argsort(-table, 1)[:, :4]
    best = np.take_along_axis(table, order, 1)
    best /= best.sum(1, keepdims=True)
    whole = np.floor(best * 255).astype(int)
    whole[:, 0] += 255 - whole.sum(1)
    return order.astype(np.uint8), whole.astype(np.uint8)
