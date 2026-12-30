#!/usr/bin/env python3
"""Slider quality, cross-talk, aesthetics & photo-likeness benchmark for Blood's web/sculpt.bin.

Runs 100% locally on laptop using ./build/eye_rel:
  1. Algebraic audit of web/sculpt.bin (rank, condition number, cross-tab isolation).
  2. Rendered cross-talk & slider sweep sheet (-1.2 .. +1.2 / 0.0 .. 1.0) across anatomical tabs.
  3. Diverse random-character aesthetics grid + 4 full 512px portraits for blind megacook-3d critic.
  4. Real-photo likeness benchmark (side-by-side Photo vs 64-slider fit + timing + pixel/structure metrics).
"""
import argparse
import os
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

LOCK_CENTRES = 72
WAYS = 281
NAMED = 39
KNOBS = 189
TONES = 56
FRESH_LEN = 155
BROW_LEN = 32
DRESS_LEN = 96
CURLS_LEN = 144
DYE_LEN = 48
WAYS_AT = 0
ASIDE_AT = WAYS_AT + WAYS
LOOK_AT = ASIDE_AT + NAMED
TONE_AT = LOOK_AT + KNOBS
FRESH_AT = TONE_AT + TONES
BROW_AT = FRESH_AT + FRESH_LEN
GAZE_AT = BROW_AT + BROW_LEN
DRESS_AT = GAZE_AT + 2
CURLS_AT = DRESS_AT + DRESS_LEN
DYE_AT = CURLS_AT + CURLS_LEN
FULL = DYE_AT + DYE_LEN
CUT_SIZE = 46 + 68 + 11 + DRESS_LEN + CURLS_LEN


def audit_sculpt_bin(path: Path):
    data = np.frombuffer(path.read_bytes(), dtype="<f4")
    assert np.isfinite(data).all(), "non-finite floats in sculpt.bin"
    end = LOCK_CENTRES + FULL
    cuts = int(round(float(data[end])))
    start = end + 1 + cuts * CUT_SIZE
    ncols = (len(data) - start) // (FULL + 1)
    sources = []
    cols = []
    for i in range(ncols):
        at = start + i * (FULL + 1)
        sources.append(int(round(float(data[at]))))
        cols.append(data[at + 1 : at + 1 + FULL].astype(np.float64))
    B = np.stack(cols, axis=0)
    norms = np.linalg.norm(B, axis=1)
    nonzero_b = B[norms > 1e-6]
    # Cosine similarity off-diagonal (orthogonality / entanglement check)
    U = nonzero_b / np.maximum(np.linalg.norm(nonzero_b, axis=1, keepdims=True), 1e-8)
    gram = np.abs(U @ U.T)
    np.fill_diagonal(gram, 0.0)
    sv = np.linalg.svd(B, compute_uv=False)
    eff_rank = float(np.exp(-np.sum((sv / sv.sum()) * np.log(np.maximum(sv / sv.sum(), 1e-12)))))
    pulls_b = B[:, WAYS_AT + 155 : WAYS_AT + WAYS]
    return {
        "bytes": len(data) * 4,
        "cuts": cuts,
        "ncols": ncols,
        "effective_rank": eff_rank,
        "max_pair_cos": float(gram.max()),
        "mean_pair_cos": float(gram.mean()),
        "dead_sliders": int((norms < 1e-4).sum()),
        "pulls_rms": float(np.sqrt((pulls_b ** 2).mean())),
        "pulls_nnz": int((np.abs(pulls_b) > 0.02).sum()),
        "avg_nnz": float((np.abs(B) > 1e-4).sum() / ncols),
    }


def render_eye(eye_bin: Path, out: Path, args: list[str], cwd: Path):
    cmd = [str(eye_bin), *args, f"out={out}"]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"eye failed ({r.returncode}): {r.stderr or r.stdout}")
    return time.time() - t0


def run_sweeps(eye_bin: Path, out_dir: Path, repo: Path):
    # Clean knob sliders that eye_rel accepts directly via wears="key:val"
    sweeps = [
        ("Skin depth", "melanin", [0.05, 0.25, 0.50, 0.75, 0.95]),
        ("Skin age", "age", [0.0, 0.25, 0.50, 0.75, 1.0]),
        ("Smile folds", "fold_smile", [0.0, 0.25, 0.50, 0.75, 1.0]),
        ("Eye bags", "fold_bags", [0.0, 0.25, 0.50, 0.75, 1.0]),
        ("Brow height", "brow_high", [0.10, 0.30, 0.50, 0.70, 0.90]),
        ("Brow arch", "brow_arch", [0.05, 0.28, 0.50, 0.72, 0.95]),
        ("Eye colour", "iris_hue", [0.05, 0.28, 0.50, 0.75, 0.95]),
        ("Beard jaw", "beard_jaw", [0.0, 0.25, 0.50, 0.75, 1.0]),
    ]
    sw_dir = out_dir / "sweeps"
    sw_dir.mkdir(parents=True, exist_ok=True)
    tile = 224
    hdr = 22
    W = 5 * tile
    H = len(sweeps) * (tile + hdr)
    canvas = Image.new("RGB", (W, H), (24, 24, 26))
    draw = ImageDraw.Draw(canvas)

    # Anatomical pixel boxes on a 256x256 front portrait (y0, y1, x0, x1)
    boxes = {
        "brows": (72, 108, 68, 188),
        "eyes": (94, 132, 68, 188),
        "nose": (110, 158, 96, 160),
        "mouth": (158, 182, 96, 160),
        "chin": (190, 232, 74, 182),
    }
    target_box = {
        "brow_high": "brows",
        "brow_arch": "brows",
        "iris_hue": "eyes",
        "fold_bags": "eyes",
        "fold_smile": "mouth",
        "beard_jaw": "chin",
    }
    crosstalk = {}

    for r_idx, (label, key, vals) in enumerate(sweeps):
        y = r_idx * (tile + hdr)
        imgs = []
        for c_idx, v in enumerate(vals):
            p = sw_dir / f"{key}_{c_idx}.png"
            render_eye(
                eye_bin, p,
                ["width=256", "height=256", "face=2024", "turn=0.05", f"wears=Padme Twin Buns,{key}:{v:.2f}"],
                repo,
            )
            im = Image.open(p).convert("RGB")
            imgs.append(np.array(im, dtype=np.float32))
            canvas.paste(im.resize((tile, tile), Image.LANCZOS), (c_idx * tile, y + hdr))
            draw.text((c_idx * tile + 6, y + 4), f"{label}={v:.2f}", fill=(225, 225, 230))
        if key in target_box:
            # Smooth 3x3 box filter before diffing so 1-LSB stochastic film grain doesn't fake cross-talk
            a, b = imgs[0], imgs[-1]
            sm = lambda x: (x[:-2, :-2] + x[:-2, 1:-1] + x[:-2, 2:] + x[1:-1, :-2] + x[1:-1, 1:-1] + x[1:-1, 2:] + x[2:, :-2] + x[2:, 1:-1] + x[2:, 2:]) / 9.0
            diff = np.pad(np.abs(sm(b) - sm(a)).mean(axis=2), 1)
            tname = target_box[key]
            ty0, ty1, tx0, tx1 = boxes[tname]
            t_delta = float(diff[ty0:ty1, tx0:tx1].mean())
            leaks = {}
            for bname, (y0, y1, x0, x1) in boxes.items():
                if bname == tname:
                    continue
                leaks[bname] = float(diff[y0:y1, x0:x1].mean())
            max_leak = max(leaks.values())
            crosstalk[key] = {
                "target": tname,
                "target_delta": round(t_delta, 2),
                "max_other_delta": round(max_leak, 2),
                "leak_ratio": round(max_leak / max(t_delta, 1e-4), 3),
            }
    out_sheet = out_dir / "slider_sweeps.png"
    canvas.save(out_sheet)
    return out_sheet, crosstalk


def run_random_crowd(eye_bin: Path, out_dir: Path, repo: Path):
    cr_dir = out_dir / "crowd"
    cr_dir.mkdir(parents=True, exist_ok=True)
    # 12 diverse random characters across gender, age, ethnicity & hair
    specs = [
        ("f_young_01", "2024", "Padme Twin Buns"),
        ("m_young_02", "3025", "Crew cut"),
        ("f_mid_03", "4038", "Long waves"),
        ("m_mid_04", "5045", "Side part"),
        ("f_elder_05", "2072", "Long waves"),
        ("m_elder_06", "7075", "Crew cut"),
        ("f_young_07", "8022", "Padme Naboo Ringlets"),
        ("m_young_08", "9029", "Textured crop"),
        ("f_mid_09", "12034", "French Side Braid"),
        ("m_mid_10", "13041", "Swept short"),
        ("f_young_11", "14026", "Padme Floral Curls"),
        ("m_older_12", "15061", "Crew cut"),
    ]
    tile = 256
    hdr = 22
    cols = 4
    rows = 3
    canvas = Image.new("RGB", (cols * tile, rows * (tile + hdr)), (24, 24, 26))
    draw = ImageDraw.Draw(canvas)
    critic_shots = []
    for idx, (tag, seed, hair) in enumerate(specs):
        sz = "512" if idx < 4 else "256"
        p = cr_dir / f"{tag}.png"
        render_eye(eye_bin, p, [f"width={sz}", f"height={sz}", f"face={seed}", "turn=0.22", f"wears={hair}"], repo)
        if idx < 4:
            critic_shots.append(p)
        im = Image.open(p).convert("RGB").resize((tile, tile), Image.LANCZOS)
        r, c = idx // cols, idx % cols
        x, y = c * tile, r * (tile + hdr)
        draw.text((x + 6, y + 4), f"{tag} | {hair}", fill=(225, 225, 230))
        canvas.paste(im, (x, y + hdr))
    out_sheet = out_dir / "random_crowd.png"
    canvas.save(out_sheet)
    return out_sheet, critic_shots


def run_photo_bench(eye_bin: Path, out_dir: Path, repo: Path, photos: list[Path]):
    ph_dir = out_dir / "photos"
    ph_dir.mkdir(parents=True, exist_ok=True)
    tile = 320
    hdr = 24
    W = len(photos) * tile
    H = 2 * (tile + hdr)
    canvas = Image.new("RGB", (W, H), (24, 24, 26))
    draw = ImageDraw.Draw(canvas)
    stats = []
    for idx, ph in enumerate(photos):
        out = ph_dir / f"fit_{ph.stem}.png"
        dt = render_eye(eye_bin, out, ["width=512", "height=512", f"photo={ph}"], repo)
        src = Image.open(ph).convert("RGB")
        w, h = src.size
        s = min(w, h)
        src_sq = src.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((tile, tile), Image.LANCZOS)
        fit = Image.open(out).convert("RGB").resize((tile, tile), Image.LANCZOS)
        # Center-face MAE (rough pixel fidelity proxy alongside visual check)
        a = np.array(src_sq, dtype=np.float32)[64:256, 64:256]
        b = np.array(fit, dtype=np.float32)[64:256, 64:256]
        mae = float(np.abs(a - b).mean())
        stats.append({"photo": ph.name, "sec": round(dt, 2), "center_mae": round(mae, 2)})
        x = idx * tile
        draw.text((x + 6, 5), f"PHOTO | {ph.name}", fill=(225, 225, 230))
        canvas.paste(src_sq, (x, hdr))
        draw.text((x + 6, tile + hdr + 5), f"64-SLIDER FIT | {dt:.1f}s", fill=(225, 225, 190))
        canvas.paste(fit, (x, tile + 2 * hdr))
    out_sheet = out_dir / "photo_bench.png"
    canvas.save(out_sheet)
    return out_sheet, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path("/var/home/chelokot/Documents/Projects/the-someones"))
    ap.add_argument("--eye", type=Path, default=Path("/var/home/chelokot/Documents/Projects/the-someones/build/eye_rel"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--skip-photos", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    audit = audit_sculpt_bin(args.repo / "web/sculpt.bin")
    print("=== SCULPT.BIN ALGEBRAIC AUDIT ===")
    for k, v in audit.items():
        print(f"  {k:16s}: {v}")

    sw_sheet, xtalk = run_sweeps(args.eye, args.out, args.repo)
    print("\n=== RENDERED CROSS-TALK (target vs max other region delta) ===")
    for k, v in xtalk.items():
        print(f"  {k:12s} ({v['target']:5s}): target={v['target_delta']:5.2f}  max_other={v['max_other_delta']:5.2f}  leak_ratio={v['leak_ratio']:.3f}")
    print(f"Saved {sw_sheet}")

    cr_sheet, critic_shots = run_random_crowd(args.eye, args.out, args.repo)
    print(f"\nSaved {cr_sheet} (4 critic portraits in {args.out / 'crowd'})")

    if not args.skip_photos:
        candidates = [
            Path("/var/home/chelokot/Documents/Projects/the-someones-visual/result/december28/hair_cook/bar/photo/ph_twin_buns.jpg"),
            Path(os.path.expanduser("~/.cache/gan/run/000.jpg")),
            Path(os.path.expanduser("~/.cache/gan/run/001.jpg")),
            Path(os.path.expanduser("~/.cache/gan/run/003.jpg")),
        ]
        photos = [p for p in candidates if p.exists()]
        if photos:
            ph_sheet, stats = run_photo_bench(args.eye, args.out, args.repo, photos)
            print("\n=== REAL PHOTO LIKENESS BENCHMARK ===")
            for s in stats:
                print(f"  {s['photo']:18s}: {s['sec']:5.2f}s  center_mae={s['center_mae']:.2f}")
            print(f"Saved {ph_sheet}")


if __name__ == "__main__":
    main()
