#!/usr/bin/env python3
"""BTS 7-member fine-grained face-recognition benchmark (ArcFace buffalo_l).

Tests whether our 64-slider photo-to-face engine preserves real facial identity
within a tight demographic (7 young East Asian men across 4 different photos):
  1. Verifies ArcFace achieves 28/28 leave-one-photo-out accuracy on the real photos.
  2. Crops clean portrait headshots for each of the 7 members.
  3. Fits each member through `./build/eye_rel photo=...` (pure 64 sliders, zero photo pixels).
  4. Feeds every rendered 3D face into ArcFace and checks Rank-1 identification against:
       - Unseen real photos of all 7 members (leave-one-photo-out, zero hair/bg leakage)
       - Same-photo real crops
  5. Prints the 7x7 similarity matrix, Rank-1 accuracy (target: 7/7 = 100%), margin,
     and saves a side-by-side visual sheet (`bts_grid.png`).
"""
import argparse
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from PIL import Image, ImageDraw

MEMBERS = ["V", "Suga", "Jin", "Jungkook", "RM", "Jimin", "J-Hope"]
ROW_ORDERS = {
    "bts_01_grammy.png": ["V", "Suga", "Jin", "Jungkook", "RM", "Jimin", "J-Hope"],
    "bts_03_bw.png": ["RM", "J-Hope", "Jungkook", "Jimin", "Jin", "Suga", "V"],
    "bts_04_blue.png": ["V", "Suga", "J-Hope", "RM", "Jin", "Jungkook", "Jimin"],
}


def crop_portrait(img_bgr: np.ndarray, bbox: np.ndarray, scale: float = 2.5) -> Image.Image:
    h, w = img_bgr.shape[:2]
    x1, y1, x2, y2 = bbox
    cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2) - 0.04 * (y2 - y1)
    side = max(x2 - x1, y2 - y1) * scale
    half = side * 0.5
    ix1, iy1 = int(round(cx - half)), int(round(cy - half))
    ix2, iy2 = int(round(cx + half)), int(round(cy + half))
    pad_l, pad_t = max(0, -ix1), max(0, -iy1)
    pad_r, pad_b = max(0, ix2 - w), max(0, iy2 - h)
    crop = img_bgr[max(0, iy1) : min(h, iy2), max(0, ix1) : min(w, ix2)]
    if any((pad_l, pad_t, pad_r, pad_b)):
        crop = cv2.copyMakeBorder(crop, pad_t, pad_b, pad_l, pad_r, cv2.BORDER_REPLICATE)
    rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
    im = Image.fromarray(rgb)
    if im.width < 384:
        im = im.resize((384, 384), Image.LANCZOS)
    return im


def load_bts_gallery(app: FaceAnalysis, bts_dir: Path):
    embs = {m: {} for m in MEMBERS}
    bboxes = {m: {} for m in MEMBERS}
    images = {}

    for fname, order in ROW_ORDERS.items():
        img = cv2.imread(str(bts_dir / fname))
        assert img is not None, f"Missing {bts_dir / fname}"
        images[fname] = img
        faces = sorted(app.get(img), key=lambda f: f.bbox[0])
        assert len(faces) == 7, f"{fname}: expected 7 faces, got {len(faces)}"
        for m, f in zip(order, faces):
            embs[m][fname] = f.normed_embedding.astype(np.float64)
            bboxes[m][fname] = f.bbox.astype(np.float64)

    # Assign bts_02_pastel.png (2D huddle) via Hungarian-like greedy match to 3-photo centroids
    p2 = bts_dir / "bts_02_pastel.png"
    if p2.exists():
        img2 = cv2.imread(str(p2))
        images[p2.name] = img2
        faces2 = app.get(img2)
        if len(faces2) == 7:
            centroids = {}
            for m in MEMBERS:
                c = np.mean([embs[m][fn] for fn in ROW_ORDERS], axis=0)
                centroids[m] = c / np.linalg.norm(c)
            sim = np.array([[float(f.normed_embedding @ centroids[m]) for m in MEMBERS] for f in faces2])
            used_f, used_m = set(), set()
            for _ in range(7):
                best = None
                for fi in range(7):
                    if fi in used_f:
                        continue
                    for mi in range(7):
                        if mi in used_m:
                            continue
                        if best is None or sim[fi, mi] > best[0]:
                            best = (sim[fi, mi], fi, mi)
                _, fi, mi = best
                used_f.add(fi)
                used_m.add(mi)
                embs[MEMBERS[mi]][p2.name] = faces2[fi].normed_embedding.astype(np.float64)
                bboxes[MEMBERS[mi]][p2.name] = faces2[fi].bbox.astype(np.float64)

    # Verify leave-one-photo-out real-photo accuracy
    photo_names = list(images.keys())
    ok, tot = 0, 0
    for fn in photo_names:
        for m in MEMBERS:
            if fn not in embs[m]:
                continue
            q = embs[m][fn]
            scores = {}
            for m2 in MEMBERS:
                others = [embs[m2][f2] for f2 in photo_names if f2 != fn and f2 in embs[m2]]
                ref = np.mean(others, axis=0)
                ref /= np.linalg.norm(ref)
                scores[m2] = float(q @ ref)
            best = max(scores, key=scores.get)
            ok += int(best == m)
            tot += 1
    return images, embs, bboxes, (ok, tot)


def run_benchmark(args):
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(640, 640))

    images, embs, bboxes, (real_ok, real_tot) = load_bts_gallery(app, args.bts_dir)
    print(f"=== REAL BTS GALLERY CHECK (ArcFace buffalo_l) ===")
    print(f"  Leave-one-photo-out real-photo Rank-1: {real_ok}/{real_tot} ({100.0 * real_ok / real_tot:.1f}%)")

    args.out.mkdir(parents=True, exist_ok=True)
    crops_dir = args.out / "crops"
    fits_dir = args.out / "fits"
    crops_dir.mkdir(exist_ok=True)
    fits_dir.mkdir(exist_ok=True)

    source_photo = args.source_photo
    assert source_photo in images, f"Unknown source photo {source_photo}"

    # Build unseen-photo reference centroids (all photos EXCEPT source_photo)
    unseen_refs = {}
    same_refs = {}
    for m in MEMBERS:
        others = [embs[m][fn] for fn in images if fn != source_photo and fn in embs[m]]
        c = np.mean(others, axis=0)
        unseen_refs[m] = c / np.linalg.norm(c)
        same_refs[m] = embs[m][source_photo]

    print(f"\n=== FITTING 7 BTS MEMBERS FROM {source_photo} ===")
    render_embs = {}
    crop_paths = {}
    fit_paths = {}
    timings = {}

    for m in MEMBERS:
        crop = crop_portrait(images[source_photo], bboxes[m][source_photo])
        cp = crops_dir / f"{m}.png"
        crop.save(cp)
        crop_paths[m] = cp

        fp = fits_dir / f"{m}_fit.png"
        fit_paths[m] = fp
        t0 = time.time()
        r = subprocess.run(
            [str(args.eye), "width=512", "height=512", f"photo={cp}", f"out={fp}"],
            cwd=args.repo,
            capture_output=True,
            text=True,
        )
        dt = time.time() - t0
        if r.returncode != 0:
            raise RuntimeError(f"eye failed on {m}: {r.stderr or r.stdout}")
        timings[m] = dt

        rendered = cv2.imread(str(fp))
        det = app.get(rendered)
        if not det:
            print(f"  {m:9s}: {dt:5.1f}s  NO FACE DETECTED in render!")
            render_embs[m] = None
        else:
            det.sort(key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)
            render_embs[m] = det[0].normed_embedding.astype(np.float64)
            print(f"  {m:9s}: {dt:5.1f}s  face detected (score={det[0].det_score:.3f})")

    def evaluate(title, refs):
        print(f"\n=== {title} ===")
        hdr = "Render \\ Real | " + " ".join(f"{m:>8s}" for m in MEMBERS) + " | Pred      Margin"
        print(hdr)
        print("-" * len(hdr))
        hits = 0
        true_cos = []
        margins = []
        results = {}
        for m in MEMBERS:
            e = render_embs[m]
            if e is None:
                print(f"{m:13s} | (no face)")
                results[m] = ("NONE", 0.0, 0.0, False)
                continue
            row = [float(e @ refs[m2]) for m2 in MEMBERS]
            idx_true = MEMBERS.index(m)
            idx_best = int(np.argmax(row))
            other_best = max(row[j] for j in range(len(MEMBERS)) if j != idx_true)
            margin = row[idx_true] - other_best
            ok = idx_best == idx_true
            hits += int(ok)
            true_cos.append(row[idx_true])
            margins.append(margin)
            pred = MEMBERS[idx_best]
            results[m] = (pred, row[idx_true], margin, ok)
            mark = "OK" if ok else "XX"
            vals = " ".join(f"{v:8.3f}" for v in row)
            print(f"{m:13s} | {vals} | {pred:8s} {margin:+.3f} {mark}")
        print(
            f"Rank-1: {hits}/{len(MEMBERS)} ({100.0 * hits / len(MEMBERS):.1f}%) | "
            f"mean_true_cos={np.mean(true_cos):.3f} | mean_margin={np.mean(margins):+.3f}"
        )
        return hits, results

    unseen_hits, unseen_res = evaluate("CROSS-PHOTO UNSEEN GALLERY (render vs OTHER 3 real photos)", unseen_refs)
    same_hits, same_res = evaluate("SAME-PHOTO GALLERY (render vs source photo crop)", same_refs)

    # Build visual comparison grid
    tile = 256
    hdr_h = 34
    canvas = Image.new("RGB", (len(MEMBERS) * tile, 2 * (tile + hdr_h)), (22, 22, 25))
    draw = ImageDraw.Draw(canvas)
    for idx, m in enumerate(MEMBERS):
        x = idx * tile
        src_im = Image.open(crop_paths[m]).convert("RGB").resize((tile, tile), Image.LANCZOS)
        fit_im = Image.open(fit_paths[m]).convert("RGB").resize((tile, tile), Image.LANCZOS)
        pred, cos_v, margin, ok = unseen_res[m]
        draw.text((x + 6, 8), f"REAL | {m}", fill=(230, 230, 235))
        canvas.paste(src_im, (x, hdr_h))
        col = (90, 235, 130) if ok else (255, 105, 95)
        draw.text((x + 6, tile + hdr_h + 4), f"FIT {timings[m]:.1f}s | id={pred}", fill=col)
        draw.text((x + 6, tile + hdr_h + 18), f"cos={cos_v:.3f} margin={margin:+.3f}", fill=col)
        canvas.paste(fit_im, (x, tile + 2 * hdr_h))
    grid_path = args.out / "bts_grid.png"
    canvas.save(grid_path)
    print(f"\nSaved {grid_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path("/var/home/chelokot/Documents/Projects/the-someones"))
    ap.add_argument("--eye", type=Path, default=Path("/var/home/chelokot/Documents/Projects/the-someones/build/eye_rel"))
    ap.add_argument(
        "--bts-dir",
        type=Path,
        default=Path("/var/home/chelokot/Documents/Projects/the-someones-visual/result/december28/hair_cook/bar/bts"),
    )
    ap.add_argument("--source-photo", default="bts_01_grammy.png")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    run_benchmark(args)


if __name__ == "__main__":
    main()
