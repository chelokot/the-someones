"""Puts the sliders of the face into the chest of faces: python sliders.py faces.bin export.npz"""
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

SHELVES = {
    "Character": "skin, light to dark=Skin: light to dark;masculine=Masculine;age=Older;fullness=Fuller;long face=Long face;east asian=East Asian;stern=Stern;baby face=Baby face;gaunt=Gaunt",
    "Eyes": "Eyes: Apart=Apart;Eyes: Open=Open;Eyes: Deep set=Deep set;Eyes: Width=Width;Eyes: Tilt=Tilt;Eyes: Bags=Bags;Eyelids: Hooded=Open upper lid;Eyes: Outer corners=Outer corners up;Eyelids: Fold height=Eyelid fold up;Dark circles=Dark circles;Eyes: Darkness=Light to dark eyes;Eyes: Blue to amber=Blue to amber",
    "Nose": "Nose: Width=Width;Nose: Length=Length;Nose: Bridge width=Bridge width;Nose: Bridge height=Bridge height;Nose: Reach=Reaches out;Nose: Tip up=Tip up;Nostrils: Width=Nostrils wide;Nose: Root width=Wide at the eyes;Nose tip: Hangs=Under the tip up",
    "Mouth": "Mouth: Lower=Lower;Lips: Cupid's bow=Cupid's bow;Mouth: Width=Width;Mouth: Upper lip=Upper lip;Mouth: Corners up=Corners up;Mouth: Lower lip=Lower lip;Mouth: Forward=Forward;Lips: Darker=Dark lips",
    "Jaw and chin": "Jaw: Chin long=Short chin;Jaw: Width=Jaw width;Chin: Short below=Chin lifted;Jaw: Angle low=Low jaw angle;Jaw: Chin forward=Chin forward;Jaw: Chin wide=Chin width;Neck: Double chin=Tight neck",
    "Forehead and head": "Forehead: Temples=Temples;Forehead: Width=Forehead width;Head: Width=Head width;Forehead: Height=Forehead height;Head: Depth=Head depth;Head: Height=Head height;Forehead: Slope=Forehead slope;Forehead: Sides=Forehead sides",
    "Cheeks": "Cheeks: Full=Full cheeks;Cheeks: Bones wide=Wide cheekbones;Cheeks: Bones high=High cheekbones;Cheeks: Bones forward=Cheekbones out;Rosy cheeks=Rosy cheeks",
    "Eyebrows": "Brows: Ridge=Brow ridge;Eyebrows: Arch=Arch;Eyebrows: Slant=Slant;Brow bone: Inner=Inner brow bone;Eyebrows: Redder=Ginger;Eyebrows: Darker=Darker;Eyebrows: Thick=Thick",
    "Skin": "Skin: Redness=Redness;Skin: Warmth=Warmth;Smile lines=Mouth shadow;Lines: Cheek hollows=Cheek lines;Lines: Frown=Frown lines;Lines: Forehead=Forehead lines;Lines: Beside eyes=Eye lines;Skin: Freckles=Freckles",
    "Ears": "Ears: Stick out=Stick out;Ears: Size=Size",
    "Beard": "Beard=Beard;Shaved shadow=Shaved shadow",
    "Make-up": "Made up=Made up;Lipstick=Lipstick;Eye shadow=Eye shadow;Red under the eyes=Red under eyes;Eyes: Lashes=Lashes",
}


def puts(path, parts):
    """Puts parts into a chest, in place of those of the same names."""
    chest = path.read_bytes()
    count, start = struct.unpack_from("<I", chest, 4)[0], 8
    kept = []
    for _ in range(count):
        long = struct.unpack_from("<H", chest, start)[0]
        name = chest[start + 2:start + 2 + long].decode()
        packed = struct.unpack_from("<I", chest, start + 6 + long)[0]
        end = start + 10 + long + packed
        if name not in parts:
            kept.append(chest[start:end])
        start = end
    for name, data in parts.items():
        packed = zlib.compress(data, 9)
        kept.append(struct.pack("<H", len(name)) + name.encode() + struct.pack("<II", len(data), len(packed)) + packed)
    path.write_bytes(chest[:4] + struct.pack("<I", len(kept)) + b"".join(kept))
    return sum(map(len, kept))


def main(path, source):
    made = np.load(source)
    names = [str(name) for name in made["names"]]
    shown = [(group, *word.split("=")) for group, words in SHELVES.items() for word in words.split(";")]
    assert sorted(key for _, key, _ in shown) == sorted(names), set(names) ^ {key for _, key, _ in shown}
    at = [names.index(key) for _, key, _ in shown]
    keep = made["keep"]
    spread = (made["spread"] @ made["spread"].T)[np.ix_(at, at)]
    known = [names.index(key) for key in ("skin, light to dark", "masculine", "age")]
    known = [at.index(i) for i in known]
    kin = spread[:, known] @ np.linalg.inv(spread[np.ix_(known, known)])
    rest = spread - kin @ spread[known]
    assert not ((keep >= 95) & (keep < 281)).any()
    parts = {
        "slider names": "\n".join(f"{group}|{title}" for group, _, title in shown).encode(),
        "slider places": np.where(keep >= 281, keep - 126, keep).astype("<u2").tobytes(),
        "slider mean": made["mean"].astype("<f4").tobytes(),
        "slider ways": made["ways"][at].astype("<f4").tobytes(),
        "slider sights": made["sights"][at].astype("<f4").tobytes(),
        "slider ends": np.stack([made["low"][at], made["high"][at]], 1).astype("<f4").tobytes(),
        "slider pairs": made["pairs"][np.ix_(at, at)].astype("<f4").tobytes(),
        "slider kin": kin.astype("<f4").tobytes(),
        "slider spread": np.linalg.cholesky(rest + 1e-4 * np.eye(len(at))).astype("<f4").tobytes(),
    }
    print(len(shown), "sliders,", puts(Path(path), parts), "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:])
