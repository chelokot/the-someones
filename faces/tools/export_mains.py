#!/usr/bin/env python3
"""Export a mains.py .npz model + crowd.json + base sculpt.bin anchors/cuts to Blood's sculpt.bin format."""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ANCHORS = 2940
FULL = 7985
NAMED = 39
FINE = 56
ACTS = 60
PULLS = 126
WAYS = NAMED + FINE + ACTS + PULLS
FIRST_PULL = NAMED + FINE + ACTS
KNOBS_NAMED = 121
KNOBS_COMBS = 68
KNOBS = KNOBS_NAMED + KNOBS_COMBS
CUT_SIZE = 46 + 68 + 11 + 24 * 4 + 24 * 6
MAX_CUTS = 9
DRESS = 1446
CURLS = 1590


def load_base_sculpt(path: Path):
    raw = path.read_bytes()
    if len(raw) % 4 != 0 or len(raw) < ANCHORS * 4:
        raise ValueError(f"{path}: invalid length {len(raw)}")
    data = np.frombuffer(raw, dtype="<f4")
    if not np.isfinite(data).all():
        raise ValueError(f"{path}: contains non-finite floats")
    anchors = data[:ANCHORS].copy()
    cuts = np.zeros((0, CUT_SIZE), dtype="<f4")
    if len(data) > ANCHORS:
        end = ANCHORS + FULL
        if len(data) <= end:
            raise ValueError(f"{path}: truncated before cut count")
        count_f = float(data[end])
        if count_f < 0 or count_f > MAX_CUTS or round(count_f) != count_f:
            raise ValueError(f"{path}: invalid cut count {count_f}")
        count = int(count_f)
        start = end + 1 + count * CUT_SIZE
        if len(data) < start:
            raise ValueError(f"{path}: truncated cuts section")
        if count > 0:
            cuts = data[end + 1 : start].reshape(count, CUT_SIZE).copy()
    return anchors, cuts


def map_main_to_source(main_idx: int, rows: list, next_pull: int):
    if main_idx < len(rows):
        row = rows[main_idx]
        kind = row["kind"]
        if kind == "way":
            place = int(row["place"])
            if not (0 <= place < WAYS):
                raise ValueError(f"way place {place} out of range 0..{WAYS}")
            return place, "way", row["key"], float(row["rest"]), float(row["reach"]), next_pull
        if kind == "look":
            if 194 <= main_idx < 194 + KNOBS_NAMED:
                knob_idx = main_idx - 194
                return WAYS + knob_idx, "look", row["key"], float(row["rest"]), float(row["reach"]), next_pull
            if 347 <= main_idx < 347 + KNOBS_COMBS:
                knob_idx = KNOBS_NAMED + (main_idx - 347)
                return WAYS + knob_idx, "look", row["key"], float(row["rest"]), float(row["reach"]), next_pull
            raise ValueError(f"look row {main_idx} ({row['key']}) is not a Blood knob")
        if next_pull >= WAYS:
            raise ValueError(f"ran out of pull slots ({PULLS}) for {kind} {row['key']}")
        return next_pull, kind, row["key"], 0.0, 1.0, next_pull + 1
    if next_pull >= WAYS:
        raise ValueError(f"ran out of pull slots ({PULLS}) for mixture {main_idx}")
    return next_pull, "mixture", f"mix_{main_idx}", 0.0, 1.0, next_pull + 1


def build_sculpt_bytes(npz_path: Path, crowd_path: Path, base_path: Path, max_columns: int = 0):
    anchors, cuts = load_base_sculpt(base_path)
    plan = json.loads(crowd_path.read_text())
    rows = plan["rows"]
    if len(rows) != FULL:
        raise ValueError(f"crowd.json has {len(rows)} rows, expected {FULL}")
    rest = np.array([r["rest"] for r in rows], dtype=np.float64)
    reach = np.array([r["reach"] for r in rows], dtype=np.float64)

    kept = np.load(npz_path, allow_pickle=False)
    mains = kept["mains"].astype(int).tolist()
    shares = kept["shares"].astype(np.float64)
    usual_norm = kept["usual"].astype(np.float64)
    titles = [str(t) for t in kept["titles"]] if "titles" in kept.files else [""] * len(mains)
    if usual_norm.shape != (FULL,):
        raise ValueError(f"usual shape {usual_norm.shape}, expected ({FULL},)")
    if shares.shape != (len(mains), FULL):
        raise ValueError(f"shares shape {shares.shape}, expected ({len(mains)}, {FULL})")

    if max_columns > 0:
        mains = mains[:max_columns]
        shares = shares[:max_columns]
        titles = titles[:max_columns]

    raw_usual = rest + usual_norm * reach
    usual_export = raw_usual.copy()
    columns = []
    mapping = []
    used_sources = set()
    next_pull = FIRST_PULL

    for k, main_idx in enumerate(mains):
        source, kind, key, rest_val, unit_reach, next_pull = map_main_to_source(main_idx, rows, next_pull)
        if source in used_sources:
            raise ValueError(f"duplicate source index {source} for main {main_idx} ({key})")
        used_sources.add(source)
        col = shares[k] * reach / unit_reach
        if source >= WAYS:
            usual_export -= rest_val * col
        columns.append((source, col.astype("<f4")))
        mapping.append((k, main_idx, source, kind, key, titles[k], float(np.abs(col).max())))

    parts = [
        anchors.astype("<f4"),
        usual_export.astype("<f4"),
        np.array([float(len(cuts))], dtype="<f4"),
    ]
    if len(cuts) > 0:
        parts.append(cuts.reshape(-1).astype("<f4"))
    for source, col in columns:
        parts.append(np.array([float(source)], dtype="<f4"))
        parts.append(col)

    blob = np.concatenate(parts).astype("<f4").tobytes()
    return blob, raw_usual.astype(np.float32), rest.astype(np.float32), len(cuts), mapping


def verify_sculpt_bytes(blob: bytes, raw_usual: np.ndarray, rest: np.ndarray, expected_cuts: int, expected_cols: int):
    if len(blob) % 4 != 0 or len(blob) < ANCHORS * 4:
        raise ValueError(f"verify: bad byte length {len(blob)}")
    data = np.frombuffer(blob, dtype="<f4")
    if not np.isfinite(data).all():
        raise ValueError("verify: non-finite values present")
    end = ANCHORS + FULL
    count_f = float(data[end])
    if count_f < 0.0 or count_f > MAX_CUTS or round(count_f) != count_f:
        raise ValueError(f"verify: invalid cut count {count_f}")
    count = int(count_f)
    if count != expected_cuts:
        raise ValueError(f"verify: cut count {count} != {expected_cuts}")
    start = end + 1 + count * CUT_SIZE
    if len(data) < start or (len(data) - start) % (FULL + 1) != 0:
        raise ValueError(f"verify: bad trailing column length ({len(data) - start})")
    ncols = (len(data) - start) // (FULL + 1)
    if ncols != expected_cols:
        raise ValueError(f"verify: column count {ncols} != {expected_cols}")

    usual = data[ANCHORS:end].copy()
    usual_look = np.concatenate([rest[194 : 194 + KNOBS_NAMED], rest[347 : 347 + KNOBS_COMBS]])
    mixed = usual.copy()
    seen_sources = set()
    for i in range(ncols):
        at = start + i * (FULL + 1)
        src_f = float(data[at])
        if src_f < 0.0 or src_f >= WAYS + KNOBS or round(src_f) != src_f:
            raise ValueError(f"verify: column {i} source {src_f} out of [0, {WAYS + KNOBS})")
        src = int(src_f)
        if src in seen_sources:
            raise ValueError(f"verify: duplicate source {src}")
        seen_sources.add(src)
        col = data[at + 1 : at + 1 + FULL]
        by = 0.0 if src < WAYS else float(usual_look[src - WAYS])
        if by != 0.0:
            mixed += by * col

    max_err = float(np.max(np.abs(mixed - raw_usual)))
    if max_err > 1e-3:
        raise ValueError(f"verify: Shares.mixed(usual) drifted by {max_err}")
    return max_err


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("npz", type=Path, help="Path to mains.py .npz file (e.g. ~/.cache/gan/run/face48.npz)")
    ap.add_argument("--crowd", type=Path, default=Path(os.path.expanduser("~/.cache/gan/run/crowd.json")))
    ap.add_argument("--base", type=Path, default=Path("web/sculpt.bin"))
    ap.add_argument("-o", "--out", type=Path, default=None, help="Output sculpt.bin path")
    ap.add_argument("--max-columns", type=int, default=0, help="Optional cap on exported columns")
    ap.add_argument("--dry-run", action="store_true", help="Verify layout and print mapping without writing")
    args = ap.parse_args()

    if not args.dry_run and args.out is None:
        ap.error("--out is required unless --dry-run is set")

    blob, raw_usual, rest, cuts_count, mapping = build_sculpt_bytes(args.npz, args.crowd, args.base, args.max_columns)
    max_err = verify_sculpt_bytes(blob, raw_usual, rest, cuts_count, len(mapping))

    by_kind = {}
    for _, _, _, kind, *_ in mapping:
        by_kind[kind] = by_kind.get(kind, 0) + 1
    print(f"Verified {len(blob):,} bytes ({len(blob) // 4:,} floats): anchors={ANCHORS}, usual={FULL}, cuts={cuts_count}, columns={len(mapping)} ({by_kind}), usual round-trip max_err={max_err:.2e}")
    for k, m, src, kind, key, title, peak in mapping[:12]:
        slot = f"ways[{src}]" if src < WAYS else f"look[{src - WAYS}]"
        print(f"  col {k:2d}: main={m:5d} -> {slot:10s} ({kind:7s} {key:16s}) peak={peak:.3f} {title}")
    if len(mapping) > 12:
        print(f"  ... ({len(mapping) - 12} more columns)")

    if not args.dry_run:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(blob)
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
