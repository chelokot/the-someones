#!/usr/bin/env python3
"""Build and export the clean 64-slider anatomical face model (zero strokes/pokes/paint/scans/motifs)
into Blood's compact `web/sculpt.bin` format (`FULL = 1042`, `LOCK_CENTRES = 72`).

Supports two inputs:
  1. A trained `clean64*.npz` checkpoint from `train_64.py` (when available).
  2. A 328-person fitted dataset (`face96e.npz` + `crowd.json`), constructing the exact 64-slider
     7-tab anatomical linear basis via per-tab anchored ridge regression + orthogonal residual SVD.
"""

import argparse
import json
import os
from pathlib import Path

import numpy as np

# Legacy layout (only needed to read crowd.json / face96e.npz / old web/sculpt.bin cuts)
OLD_ANCHORS = 2940
OLD_FULL = 7985

# Clean unified layout (matches faces/sculpt.blood & faces/shares.blood)
NAMED = 39
FINE = 56
ACTS = 60
PULLS = 126
WAYS = NAMED + FINE + ACTS + PULLS  # 281
KNOBS_NAMED = 121
KNOBS_COMBS = 68
KNOBS = KNOBS_NAMED + KNOBS_COMBS  # 189
TONES = 56
FRESH_LEN = 155
BROW_LEN = 32
DRESS_LEN = 96
CURLS_LEN = 144
DYE_LEN = 48

LOCK_CENTRES = 72  # 24 * 3
WAYS_AT = 0
ASIDE_AT = WAYS_AT + WAYS          # 281
LOOK_AT = ASIDE_AT + NAMED         # 320
TONE_AT = LOOK_AT + KNOBS          # 509
FRESH_AT = TONE_AT + TONES         # 565
BROW_AT = FRESH_AT + FRESH_LEN     # 720
GAZE_AT = BROW_AT + BROW_LEN       # 752
DRESS_AT = GAZE_AT + 2             # 754
CURLS_AT = DRESS_AT + DRESS_LEN    # 850
DYE_AT = CURLS_AT + CURLS_LEN      # 994
FULL = DYE_AT + DYE_LEN            # 1042

CUT_SIZE = 46 + 68 + 11 + DRESS_LEN + CURLS_LEN  # 365
MAX_CUTS = 9


def read_legacy_base(path: Path):
    """Extract the 24 lock centres (72 floats) and 9 study cuts (9 x 365 floats) from an existing sculpt.bin."""
    data = np.frombuffer(path.read_bytes(), dtype="<f4")
    if not np.isfinite(data).all():
        raise ValueError(f"{path}: non-finite values")
    # Check clean format first (exact modular match)
    if len(data) > LOCK_CENTRES + FULL:
        c_end = LOCK_CENTRES + FULL
        cf = float(data[c_end])
        if 0.0 <= cf <= MAX_CUTS and round(cf) == cf:
            c_start = c_end + 1 + int(round(cf)) * CUT_SIZE
            if len(data) >= c_start and (len(data) - c_start) % (FULL + 1) == 0:
                centres = data[:LOCK_CENTRES].copy()
                cuts = data[c_end + 1 : c_start].reshape(int(round(cf)), CUT_SIZE).copy()
                return centres, cuts
    # Legacy format (2940 anchors, 7985 full)
    end = OLD_ANCHORS + OLD_FULL
    if len(data) <= end:
        raise ValueError(f"{path}: unrecognized sculpt.bin layout (len={len(data)})")
    count = int(round(float(data[end])))
    if count < 0 or count > MAX_CUTS:
        raise ValueError(f"{path}: invalid cut count {count}")
    centres = data[OLD_ANCHORS - LOCK_CENTRES : OLD_ANCHORS].copy()
    cuts = data[end + 1 : end + 1 + count * CUT_SIZE].reshape(count, CUT_SIZE).copy()
    return centres, cuts


def map_old_to_clean_indices(rows):
    """Build mapping from crowd.json old row index -> clean 1042-float index."""
    old_to_clean = {}
    key_to_clean = {}
    clean_rest = np.zeros(FULL, dtype=np.float64)
    clean_reach = np.ones(FULL, dtype=np.float64)

    for i, r in enumerate(rows):
        kind = r["kind"]
        key = r["key"]
        ci = None
        if kind == "way":
            ci = WAYS_AT + int(r["place"])
        elif kind == "aside":
            ci = ASIDE_AT + int(r["place"])
        elif kind == "look":
            if 194 <= i < 194 + KNOBS_NAMED:
                ci = LOOK_AT + (i - 194)
            elif 315 <= i < 347:
                ci = FRESH_AT + (i - 315)
            elif 347 <= i < 347 + KNOBS_COMBS:
                ci = LOOK_AT + KNOBS_NAMED + (i - 347)
        elif kind == "tone":
            ci = TONE_AT + int(r["place"])
        elif kind == "fresh":
            ci = FRESH_AT + 32 + (i - 471)
        elif kind == "brow":
            ci = BROW_AT + int(r["place"])
        elif kind == "gaze":
            ci = GAZE_AT + int(r["place"])
        elif kind == "dress":
            ci = DRESS_AT + int(r["place"])
        elif kind == "curls":
            ci = CURLS_AT + int(r["place"])
        elif kind == "dye":
            ci = DYE_AT + int(r["place"])

        if ci is not None:
            old_to_clean[i] = ci
            key_to_clean[key] = ci
            clean_rest[ci] = float(r["rest"])
            clean_reach[ci] = float(r["reach"])

    # Pulls 0..125 live at WAYS_AT + 155 .. WAYS_AT + 280 with rest=0, reach=1
    for p in range(PULLS):
        key_to_clean[f"pull {p}"] = WAYS_AT + 155 + p
        clean_rest[WAYS_AT + 155 + p] = 0.0
        clean_reach[WAYS_AT + 155 + p] = 1.0

    return old_to_clean, key_to_clean, clean_rest, clean_reach


def build_64_spec(key_to_clean):
    """Exact 64 anatomical zero-stroke sliders organized across 7 clean tabs (matching train_64.py)."""
    def w(places):
        return [WAYS_AT + p for p in places]

    def pl(places):
        return [WAYS_AT + 155 + p for p in places]

    def ks(keys):
        return [key_to_clean[k] for k in keys if k in key_to_clean]

    face_3d = w([0, 1, 2, 3, 4, 5, 6, 22, 23, 24, 31, 32, 33, 34, 35, 36, 37, 38]) + pl(list(range(0, 8)) + list(range(78, 116)))
    fine_3d = w(range(39, 95))
    asym_3d = list(range(ASIDE_AT, ASIDE_AT + NAMED))
    eyes_3d = w([10, 11, 12, 13, 14, 15]) + pl(list(range(15, 33)) + list(range(116, 126)))
    nose_3d = w([16, 17, 18, 19, 20, 21]) + pl(range(33, 58)) + ks(["z_tip_dark", "z_tip_red", "z_shine_nose"])
    mouth_3d = w([25, 26, 27, 28, 29, 30]) + pl(range(58, 78))
    mouth_app = ks(["t_lips", "z_lip_r", "z_lip_g", "z_lip_b", "z_lip_dark", "z_lip_red", "z_lip_wet", "teeth_white", "z_mouth_dark", "z_gum_dark", "z_tooth_light", "z_tooth_warm", "z_tooth_gap"])
    brows_all = w([7, 8, 9]) + pl(range(8, 15)) + list(range(BROW_AT, BROW_AT + BROW_LEN)) + ks(["brow_high", "brow_start", "brow_end", "brow_arch", "brow_peak", "brow_tail", "brow_slant", "brow_thick", "brow_dense", "brow_dark", "brow_red", "z_brow_dark", "z_brow_red", "z_brow_ash", "z_brow_long", "z_brow_wide", "z_brow_mess"])
    tone_all = list(range(TONE_AT, TONE_AT + TONES)) + ks(["z_cheek_dark", "z_cheek_red", "z_chin_dark", "z_chin_red", "z_brow_dark", "z_brow_red", "z_fold_dark", "z_fold_red", "z_neck_dark", "z_neck_red", "z_ear_dark", "z_ear_red", "freckles"])
    beard_all = ks(["beard_lip", "beard_chin", "beard_cheek", "beard_jaw", "beard_neck", "beard_long", "beard_side", "beard_lip_long", "beard_curl", "beard_dark", "beard_red", "z_beard_dark", "z_stubble"])

    def src_way(i):
        return i

    def src_pull(p):
        return 155 + p

    def src_look(k):
        return WAYS + (key_to_clean[k] - LOOK_AT)

    # (tab, title, blood_source, clean_anchor_or_None, allowed_clean_indices)
    spec = [
        # --- Tab 1: Face & Jaw (12) ---
        ("face", "Face width", src_way(0), WAYS_AT + 0, face_3d + fine_3d),
        ("face", "Face length", src_way(1), WAYS_AT + 1, face_3d + fine_3d),
        ("face", "Forehead", src_way(3), WAYS_AT + 3, face_3d + fine_3d),
        ("face", "Cheek fullness", src_way(24), WAYS_AT + 24, face_3d + fine_3d),
        ("face", "Cheekbones", src_way(22), WAYS_AT + 22, face_3d + fine_3d),
        ("face", "Jaw width", src_way(31), WAYS_AT + 31, face_3d + fine_3d),
        ("face", "Chin length", src_way(33), WAYS_AT + 33, face_3d + fine_3d),
        ("face", "Chin projection", src_way(35), WAYS_AT + 35, face_3d + fine_3d),
        ("face", "Face build", src_pull(0), None, face_3d + fine_3d),
        ("face", "Face contour", src_pull(1), None, face_3d + fine_3d),
        ("face", "Jaw & cheeks detail", src_pull(2), None, face_3d + fine_3d),
        ("face", "Natural asymmetry", src_pull(3), None, asym_3d),

        # --- Tab 2: Eyes & Lids (11) ---
        ("eyes", "Eye spacing", src_way(10), WAYS_AT + 10, eyes_3d),
        ("eyes", "Eye size", src_way(11), WAYS_AT + 11, eyes_3d),
        ("eyes", "Eye openness", src_way(12), WAYS_AT + 12, eyes_3d),
        ("eyes", "Eye tilt", src_way(13), WAYS_AT + 13, eyes_3d),
        ("eyes", "Eye depth", src_way(14), WAYS_AT + 14, eyes_3d),
        ("eyes", "Upper lid & hood", src_pull(122), WAYS_AT + 155 + 122, eyes_3d + ks(["z_lid_line", "z_lid_shade"])),
        ("eyes", "Lower lid & corners", src_pull(119), WAYS_AT + 155 + 119, eyes_3d),
        ("eyes", "Eye colour", src_look("iris_hue"), key_to_clean["iris_hue"], ks(["iris_hue", "z_iris_red", "z_iris_green", "z_iris_blue"])),
        ("eyes", "Eye darkness", src_look("iris_dark"), key_to_clean["iris_dark"], ks(["iris_dark", "z_iris_dark", "z_ring", "z_pupil", "z_iris_size"])),
        ("eyes", "Lashes & liner", src_look("lashes"), key_to_clean["lashes"], ks(["lashes", "z_liner", "z_lid_shade", "z_lash_long", "z_lash_thick", "z_lash_dye"])),
        ("eyes", "Eye shadow & circles", src_pull(4), key_to_clean["z_under_dark"], ks(["z_under_dark", "z_under_red", "z_lid_dark", "z_lid_red", "z_white_red", "z_white_dark"])),

        # --- Tab 3: Nose (8) ---
        ("nose", "Nose length", src_way(16), WAYS_AT + 16, nose_3d),
        ("nose", "Nose width", src_way(17), WAYS_AT + 17, nose_3d),
        ("nose", "Bridge height", src_way(19), WAYS_AT + 19, nose_3d),
        ("nose", "Bridge width", src_way(18), WAYS_AT + 18, nose_3d),
        ("nose", "Nose projection", src_way(20), WAYS_AT + 20, nose_3d),
        ("nose", "Nose tip angle", src_way(21), WAYS_AT + 21, nose_3d),
        ("nose", "Tip & nostrils", src_pull(5), None, nose_3d),
        ("nose", "Nose root & contour", src_pull(6), None, nose_3d),

        # --- Tab 4: Mouth & Lips (7) ---
        ("mouth", "Mouth width", src_way(25), WAYS_AT + 25, mouth_3d),
        ("mouth", "Mouth height", src_way(26), WAYS_AT + 26, mouth_3d),
        ("mouth", "Upper lip", src_way(27), WAYS_AT + 27, mouth_3d),
        ("mouth", "Lower lip", src_way(28), WAYS_AT + 28, mouth_3d),
        ("mouth", "Mouth corners & bow", src_way(30), WAYS_AT + 30, mouth_3d),
        ("mouth", "Lip colour", src_pull(7), key_to_clean["t_lips"], mouth_app),
        ("mouth", "Lip depth & gloss", src_pull(8), key_to_clean["z_lip_r"], mouth_app),

        # --- Tab 5: Eyebrows (6) ---
        ("brows", "Brow height", src_look("brow_high"), key_to_clean["brow_high"], brows_all),
        ("brows", "Brow arch", src_look("brow_arch"), key_to_clean["brow_arch"], brows_all),
        ("brows", "Brow slant & ridge", src_look("brow_slant"), key_to_clean["brow_slant"], brows_all),
        ("brows", "Brow thickness", src_look("brow_thick"), key_to_clean["brow_thick"], brows_all),
        ("brows", "Brow density", src_look("brow_dense"), key_to_clean["brow_dense"], brows_all),
        ("brows", "Brow darkness", src_look("brow_dark"), key_to_clean["brow_dark"], brows_all),

        # --- Tab 6: Skin, Complexion & Wrinkles (16) ---
        ("skin", "Skin depth", src_look("melanin"), key_to_clean["melanin"], ks(["melanin", "pattern"])),
        ("skin", "Skin redness", src_look("blood"), key_to_clean["blood"], ks(["blood", "t_red", "z_cheek_red"])),
        ("skin", "Skin warmth", src_look("warm"), key_to_clean["warm"], ks(["warm"])),
        ("skin", "Skin age", src_look("age"), key_to_clean["age"], ks(["age", "rugged", "detail", "t_relief"])),
        ("skin", "Pores & freckles", src_look("pores"), key_to_clean["pores"], ks(["pores", "freckles", "detail", "pattern", "t_mottle", "t_patches"])),
        ("skin", "Skin shine", src_look("shine"), key_to_clean["shine"], ks(["shine", "shine_brow", "z_rough", "z_shine_brow", "z_shine_cheek", "z_shine_chin", "z_shine_lid"])),
        ("skin", "Complexion tone 1", src_pull(9), None, tone_all),
        ("skin", "Complexion tone 2", src_pull(10), None, tone_all),
        ("skin", "Complexion tone 3", src_pull(11), None, tone_all),
        ("skin", "Complexion tone 4", src_pull(12), None, tone_all),
        ("skin", "Forehead & frown lines", src_look("fold_brow"), key_to_clean["fold_brow"], ks(["fold_brow", "fold_frown"])),
        ("skin", "Crow's feet", src_look("fold_eyes"), key_to_clean["fold_eyes"], ks(["fold_eyes"])),
        ("skin", "Eye bags", src_look("fold_bags"), key_to_clean["fold_bags"], ks(["fold_bags"]) + w([15]) + pl([31, 32])),
        ("skin", "Eyelid crease", src_look("fold_lid"), key_to_clean["fold_lid"], ks(["fold_lid", "z_lid_line"])),
        ("skin", "Smile & cheek folds", src_look("fold_smile"), key_to_clean["fold_smile"], ks(["fold_smile", "fold_cheek", "z_fold_dark"])),
        ("skin", "Mouth & chin lines", src_look("fold_mouth"), key_to_clean["fold_mouth"], ks(["fold_mouth", "fold_chin"])),

        # --- Tab 7: Beard (4) ---
        ("beard", "Beard stubble & fullness", src_look("beard_jaw"), key_to_clean["beard_jaw"], beard_all),
        ("beard", "Beard length", src_look("beard_long"), key_to_clean["beard_long"], beard_all),
        ("beard", "Moustache & shape", src_look("beard_lip"), key_to_clean["beard_lip"], beard_all),
        ("beard", "Beard colour", src_look("beard_dark"), key_to_clean["beard_dark"], beard_all),
    ]
    assert len(spec) == 64, f"Expected 64 sliders, got {len(spec)}"
    sources = [s[2] for s in spec]
    assert len(set(sources)) == 64, "Duplicate Blood source slots!"

    allowed = np.zeros((64, FULL), dtype=np.float64)
    for k, (_, _, _, anc, idxs) in enumerate(spec):
        for idx in idxs:
            allowed[k, idx] = 1.0
        if anc is not None:
            allowed[k, anc] = 1.0
    # Strict zero cross-talk on primary anchors
    for k, (_, _, _, anc, _) in enumerate(spec):
        if anc is not None:
            allowed[:, anc] = 0.0
            allowed[k, anc] = 1.0
    return spec, allowed


def fit_basis_from_people(X_clean, raw_usual, spec, allowed):
    """Build clean 64 x FULL basis from 328 fitted people using anchored ridge regression + orthogonal residual SVD."""
    N = X_clean.shape[0]
    Xc = X_clean - X_clean.mean(0, keepdims=True)
    B = np.zeros((64, FULL), dtype=np.float64)

    # 1) Anchored sliders: col[anc] = 1.0, plus gentle ridge-regularized anatomical correlations inside allowed[k]
    tab_anchors = {}
    for k, (tab, title, src, anc, _) in enumerate(spec):
        if anc is not None:
            B[k, anc] = 1.0
            tab_anchors.setdefault(tab, []).append((k, anc))

    for tab, items in tab_anchors.items():
        anc_cols = [anc for _, anc in items]
        A = Xc[:, anc_cols]  # (N, M)
        # Mild ridge regularization so tiny-variance knobs don't explode correlations
        var = (A ** 2).mean(0)
        ridge = np.diag(np.maximum(var * 0.35, 0.02)) * N
        # Solve for each allowed target column owned by this tab
        tab_ks = [k for k, _ in items]
        union_mask = allowed[tab_ks].sum(0) > 0
        for j in np.nonzero(union_mask)[0]:
            if j in anc_cols:
                continue
            owners = [idx_in_tab for idx_in_tab, (k, _) in enumerate(items) if allowed[k, j] > 0.5]
            if not owners:
                continue
            Ao = A[:, owners]
            ro = ridge[np.ix_(owners, owners)]
            w = np.linalg.solve(Ao.T @ Ao + ro, Ao.T @ Xc[:, j])
            # Clamp secondary correlation gain so moving any 1 slider stays physically natural
            w = np.clip(w, -0.85, 0.85)
            for idx_in_tab, val in zip(owners, w):
                k = items[idx_in_tab][0]
                if abs(val) > 0.015:
                    B[k, j] = val

    # 2) Unanchored sliders: orthogonal SVD of residual variance inside their allowed block
    groups = {}
    for k, (tab, title, src, anc, _) in enumerate(spec):
        if anc is None:
            mask_key = tuple(np.nonzero(allowed[k] > 0.5)[0].tolist())
            groups.setdefault(mask_key, []).append(k)

    # Subtract anchored predictions before taking SVD so unanchored sliders are purely complementary
    X_res = Xc.copy()
    for k, (_, _, _, anc, _) in enumerate(spec):
        if anc is not None:
            X_res -= Xc[:, anc : anc + 1] * B[k : k + 1, :]

    for col_tuple, ks in groups.items():
        cols = np.array(col_tuple, dtype=int)
        sub = X_res[:, cols]
        # Scale by per-column std floor so SVD finds balanced anatomical modes
        _, S, Vh = np.linalg.svd(sub, full_matrices=False)
        for j, k in enumerate(ks):
            if j < len(S) and S[j] > 1e-4:
                vec = Vh[j] * (S[j] / np.sqrt(N))
                norm = np.linalg.norm(vec)
                if norm > 2.2:
                    vec = vec * (2.2 / norm)
                B[k, cols] = vec

    # Re-enforce exact allowed mask and unit anchors
    B *= allowed
    for k, (_, _, _, anc, _) in enumerate(spec):
        if anc is not None:
            B[k, anc] = 1.0
    return B


def build_from_clean64_npz(npz_path: Path, rows, old_to_clean, key_to_clean, clean_rest, clean_reach, default_spec):
    """Import a trained clean64*.npz checkpoint from train_64.py / train_64_v3.py directly."""
    d = np.load(npz_path, allow_pickle=True)
    B_ext = d["B"].astype(np.float64)        # (64, OLD_FULL + 126)
    u_ext = d["usual"].astype(np.float64)    # (OLD_FULL + 126,)
    n_cols = B_ext.shape[0]
    raw_usual = clean_rest.copy()
    B_clean = np.zeros((n_cols, FULL), dtype=np.float64)

    for old_i, ci in old_to_clean.items():
        raw_usual[ci] = clean_rest[ci] + u_ext[old_i] * clean_reach[ci]
        B_clean[:, ci] = B_ext[:, old_i] * clean_reach[ci]
    for p in range(PULLS):
        ci = WAYS_AT + 155 + p
        raw_usual[ci] = u_ext[OLD_FULL + p]
        B_clean[:, ci] = B_ext[:, OLD_FULL + p]

    # Build spec directly from checkpoint metadata (supports both v2 and v3 layouts)
    if "anchors" in d.files and "tabs" in d.files and "titles" in d.files:
        ckpt_anchors = [int(a) for a in d["anchors"].tolist()]
        ckpt_tabs = [str(t) for t in d["tabs"].tolist()]
        ckpt_titles = [str(t) for t in d["titles"].tolist()]
        used_sources = set()
        mapped_anchors = []
        mapped_sources = [None] * n_cols
        for k, a in enumerate(ckpt_anchors):
            if a < 0:
                mapped_anchors.append(None)
                continue
            if a >= OLD_FULL:
                p = a - OLD_FULL
                ci = WAYS_AT + 155 + p
                src = 155 + p
            elif a in old_to_clean:
                ci = old_to_clean[a]
                if WAYS_AT <= ci < WAYS_AT + WAYS:
                    src = ci - WAYS_AT
                elif LOOK_AT <= ci < LOOK_AT + KNOBS:
                    src = WAYS + (ci - LOOK_AT)
                else:
                    src = None
            else:
                ci, src = None, None
            mapped_anchors.append(ci)
            if src is not None and src not in used_sources:
                mapped_sources[k] = src
                used_sources.add(src)
        # Assign spare pull slots (0..125) to unanchored or non-way/non-look-anchored columns
        next_pull = 0
        for k in range(n_cols):
            if mapped_sources[k] is None:
                while (155 + next_pull) in used_sources:
                    next_pull += 1
                assert next_pull < PULLS, "Ran out of pull source slots"
                mapped_sources[k] = 155 + next_pull
                used_sources.add(155 + next_pull)
        spec = [(ckpt_tabs[k], ckpt_titles[k], mapped_sources[k], mapped_anchors[k], []) for k in range(n_cols)]
    else:
        spec = default_spec

    # Convert slider unit from normalized to Blood's natural unit for anchored look & way columns
    B_clean[:, DRESS_AT:FULL] = 0.0
    for k, (_, _, src, anc, _) in enumerate(spec):
        if anc is not None and (src >= WAYS or src < 155):
            # Look knobs have tiny empirical sigma (~0.12) vs full [0,1] Studio range, so floor denominator
            # to avoid 8x amplification of secondary shader correlations (e.g. exp(z_brow_long)).
            denom = max(clean_reach[anc], 0.35 if src >= WAYS else 0.45)
            B_clean[k] = B_clean[k] / denom
            B_clean[k, anc] = 1.0
            if src >= WAYS:
                B_clean[k, WAYS_AT : WAYS_AT + WAYS] = np.clip(B_clean[k, WAYS_AT : WAYS_AT + WAYS], -0.8, 0.8)
                B_clean[k, BROW_AT : BROW_AT + BROW_LEN] = np.clip(B_clean[k, BROW_AT : BROW_AT + BROW_LEN], -0.5, 0.5)
                for j in range(LOOK_AT, LOOK_AT + KNOBS):
                    if j != anc:
                        B_clean[k, j] = float(np.clip(B_clean[k, j], -1.0, 1.0))

    # Bound exponential shader multipliers across all columns so extreme Studio sweeps stay physical
    for key, cap in [
        ("z_brow_long", 0.40),
        ("z_brow_wide", 0.40),
        ("z_brow_mess", 0.50),
        ("z_lash_long", 0.45),
        ("z_lash_thick", 0.45),
        ("z_iris_red", 0.65),
        ("z_iris_green", 0.65),
        ("z_iris_blue", 0.65),
        ("z_iris_dark", 0.65),
    ]:
        if key in key_to_clean:
            ci = key_to_clean[key]
            B_clean[:, ci] = np.clip(B_clean[:, ci], -cap, cap)
    return raw_usual, B_clean, spec


def sanitize_usual(raw_usual, clean_rest, key_to_clean, spec):
    """Keep calibrated skin/fresh realism while guaranteeing Studio default sliders rest cleanly at knob.usual."""
    u = raw_usual.copy()
    # Keep lighting, hair, background, clothes, acts, gaze at Blood's clean rest defaults
    for ci in range(WAYS_AT + 95, WAYS_AT + 155):
        u[ci] = 0.0
    u[GAZE_AT : GAZE_AT + 2] = 0.0
    # Keep ALL look knobs at clean_rest on usual face so Features.usual() matches Studio defaults exactly
    u[LOOK_AT : LOOK_AT + KNOBS] = clean_rest[LOOK_AT : LOOK_AT + KNOBS]
    # Keep ways/aside/tone and non-study hair curls/dress/dye clean on the neutral face
    u[WAYS_AT : WAYS_AT + WAYS] *= 0.25
    u[ASIDE_AT : ASIDE_AT + NAMED] = 0.0
    u[TONE_AT : TONE_AT + TONES] = 0.0
    u[DRESS_AT : DRESS_AT + DRESS_LEN] = 0.0
    u[CURLS_AT : CURLS_AT + CURLS_LEN] = 0.0
    u[DYE_AT : DYE_AT + DYE_LEN] = 0.0
    # Sanitize fresh calibrations (keep real-photo calibration, preserve sharp real scan skin texture & natural eyes/lips)
    for k, lo, hi in [
        ("t_picture", 0.52, 0.62),
        ("t_relief", 0.54, 0.64),
        ("t_bleed", 0.48, 0.60),
        ("t_hollow", 0.48, 0.58),
        ("t_glint", 0.46, 0.58),
        ("t_lips", 0.48, 0.54),
        ("t_iris", 0.48, 0.58),
        ("t_white", 0.48, 0.56),
        ("t_brow_soft", 0.45, 0.58),
        ("z_ao", -0.02, 0.10),
        ("z_gamma", -0.03, 0.03),
        ("z_rough", 0.0, 0.08),
        ("z_lid_dark", -0.05, 0.05),
        ("z_lid_red", -0.03, 0.03),
        ("z_lid_shade", -0.02, 0.03),
        ("z_under_dark", -0.05, 0.05),
        ("z_under_red", -0.03, 0.03),
        ("z_cheek_dark", -0.06, 0.06),
        ("z_cheek_red", -0.04, 0.07),
        ("z_ear_dark", -0.06, 0.08),
        ("z_lip_r", -0.06, 0.06),
        ("z_lip_g", -0.08, 0.06),
        ("z_lip_b", -0.06, 0.06),
        ("z_liner", -0.04, 0.02),
        ("z_brow_wide", -0.18, 0.15),
        ("z_lash_long", -0.08, 0.12),
        ("z_lash_thick", -0.08, 0.12),
        ("z_iris_edge", -0.12, 0.12),
        ("z_iris_heart", -0.10, 0.15),
    ]:
        if k in key_to_clean:
            ci = key_to_clean[k]
            u[ci] = float(np.clip(u[ci], lo, hi))
    # Zero camera/photo-only and phantom-stubble/backwards-SSS z_* knobs so Studio lighting stays pure
    for k in ["z_low", "z_low_warm", "z_sky_side", "z_sky_front", "z_flash", "z_rim_turn", "z_lamp_warm",
              "z_dark_warm", "z_dark_green", "z_light_warm", "z_light_green", "z_vignette", "z_glint", "z_glint_x", "z_glint_y",
              "z_stubble", "z_melt_r", "z_melt_g", "z_melt_b", "z_edge_red",
              "g_on", "g_wide", "g_high", "g_square", "g_thick", "g_up", "g_apart", "g_out", "g_drop", "g_cat", "g_bow", "g_light", "g_warm", "g_metal"]:
        if k in key_to_clean:
            u[key_to_clean[k]] = clean_rest[key_to_clean[k]]
    return u


def pack_sculpt(centres, raw_usual, cuts, spec, B_clean, clean_rest):
    usual_export = raw_usual.copy()
    columns = []
    for k, (tab, title, src, anc, _) in enumerate(spec):
        col = B_clean[k].copy()
        if src >= WAYS:
            knob_ci = LOOK_AT + (src - WAYS)
            usual_export -= clean_rest[knob_ci] * col
        columns.append((src, col.astype("<f4")))

    parts = [
        centres.astype("<f4"),
        usual_export.astype("<f4"),
        np.array([float(len(cuts))], dtype="<f4"),
    ]
    if len(cuts) > 0:
        parts.append(cuts.reshape(-1).astype("<f4"))
    for src, col in columns:
        parts.append(np.array([float(src)], dtype="<f4"))
        parts.append(col)
    blob = np.concatenate(parts).astype("<f4").tobytes()
    return blob, usual_export


def verify_blob(blob: bytes, raw_usual: np.ndarray, clean_rest: np.ndarray, expected_cuts: int):
    data = np.frombuffer(blob, dtype="<f4")
    assert np.isfinite(data).all(), "non-finite floats"
    end = LOCK_CENTRES + FULL
    count = int(round(float(data[end])))
    assert count == expected_cuts, f"cuts {count} != {expected_cuts}"
    start = end + 1 + count * CUT_SIZE
    assert (len(data) - start) % (FULL + 1) == 0, "misaligned columns"
    ncols = (len(data) - start) // (FULL + 1)
    assert ncols == 64, f"expected 64 columns, got {ncols}"

    mixed = data[LOCK_CENTRES:end].copy()
    seen = set()
    for i in range(ncols):
        at = start + i * (FULL + 1)
        src = int(round(float(data[at])))
        assert 0 <= src < WAYS + KNOBS and src not in seen
        seen.add(src)
        col = data[at + 1 : at + 1 + FULL]
        if src >= WAYS:
            mixed += clean_rest[LOOK_AT + (src - WAYS)] * col
    err = float(np.max(np.abs(mixed - raw_usual)))
    assert err < 1e-4, f"usual round-trip error {err}"
    return ncols, err


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=Path(os.path.expanduser("~/.cache/gan/run/face96e.npz")),
                    help="Path to clean64*.npz (from train_64.py) OR fitted crowd npz (face96e.npz)")
    ap.add_argument("--crowd", type=Path, default=Path(os.path.expanduser("~/.cache/gan/run/crowd.json")))
    ap.add_argument("--base", type=Path, default=Path("web/sculpt.bin"))
    ap.add_argument("-o", "--out", type=Path, default=Path("web/sculpt.bin"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    centres, cuts = read_legacy_base(args.base)
    rows = json.loads(args.crowd.read_text())["rows"]
    old_to_clean, key_to_clean, clean_rest, clean_reach = map_old_to_clean_indices(rows)
    spec, allowed = build_64_spec(key_to_clean)

    d = np.load(args.source, allow_pickle=True)
    if "B" in d.files:
        raw_usual, B_clean, spec = build_from_clean64_npz(args.source, rows, old_to_clean, key_to_clean, clean_rest, clean_reach, spec)
        mode = "trained clean64"
    else:
        X_norm = d["usual"][None, :] + d["s"] @ d["shares"]
        X_clean = np.tile(clean_rest[None, :], (X_norm.shape[0], 1))
        for old_i, ci in old_to_clean.items():
            X_clean[:, ci] = clean_rest[ci] + X_norm[:, old_i] * clean_reach[ci]
        raw_usual = X_clean.mean(0)
        B_clean = fit_basis_from_people(X_clean, raw_usual, spec, allowed)
        mode = f"328-person SVD ({X_clean.shape[0]} faces)"

    raw_usual = sanitize_usual(raw_usual, clean_rest, key_to_clean, spec)
    blob, _ = pack_sculpt(centres, raw_usual, cuts, spec, B_clean, clean_rest)
    ncols, err = verify_blob(blob, raw_usual, clean_rest, len(cuts))

    nnz = np.count_nonzero(np.abs(B_clean) > 1e-4) / 64.0
    print(f"Built clean 64-slider sculpt.bin ({mode}): {len(blob):,} bytes ({len(blob)//4:,} floats), cuts={len(cuts)}, cols={ncols}, avg_nnz={nnz:.1f}, roundtrip_err={err:.2e}")
    by_tab = {}
    for k, (tab, title, src, anc, _) in enumerate(spec):
        by_tab[tab] = by_tab.get(tab, 0) + 1
    print("Tabs:", by_tab)
    for k in [0, 8, 11, 17, 19, 20, 44, 45, 50, 54, 60]:
        tab, title, src, anc, _ = spec[k]
        slot = f"ways[{src}]" if src < WAYS else f"look[{src - WAYS}]"
        nz = int(np.count_nonzero(np.abs(B_clean[k]) > 1e-4))
        print(f"  [{k:2d}] {tab:5s} | {title:26s} -> {slot:10s} | nnz={nz:3d} peak={np.abs(B_clean[k]).max():.3f}")

    if not args.dry_run:
        args.out.write_bytes(blob)
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
