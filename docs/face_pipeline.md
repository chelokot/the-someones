# Face Basis, Identity Fitter & Benchmark Pipeline

How *The Someones* turns a single photo into a pure-slider 3D character (**zero photo pixels baked onto the face**) and how every change is measured.

## Runtime Assets

- **`web/faces.bin`** — Base head mould (`281` anatomical ways: `39` named + `56` fine + `60` expressions/acts + `126` micro-pulls), MakeHuman skin detail texture, and Congress tone basis.
- **`web/sculpt.bin`** (`284,608` bytes, `FULL = 1042`, `LOCK_CENTRES = 72`) — Clean 64-slider anatomical basis with 9 study haircuts and **zero** strokes, pokes, paint, scans, or motifs. Read by `faces/shares.blood` and exported by `faces/tools/export_clean64.py`.
- **`web/parts.net`**, **`web/landmarks.net`**, **`web/beard.net`** — Segmentation, 2D facial landmarks, and beard detection networks packed for Blood's CPU runtime (`seeing`).
- **`web/identity.net`** (`3.7 MB`, 8-bit quantized MobileFaceNet `w600k_mbf`) — Packed via `seeing/tools/pack.py --bytes`. Used inside `likeness/identity.blood` and `likeness/match.blood` via 5-point Umeyama alignment to 112×112 ArcFace coordinates, contributing a 64×512 identity Jacobian into Gauss-Newton photo fitting (`ID_WEIGHT = 1.8`, `COL_NUDGE = 0.25`, `leash = 6 * LOOSE`). Swapping to any commercially licensed 112×112 ONNX embedder (e.g. AuraFace) requires only repacking `web/identity.net`.

## Studio `View` Tab

Tab 10 (`VIEW_TAB` in `client/studio.blood` / `client/shelves.blood`) groups all preview-only controls — **Camera** (`Turn`, `Height`, `Zoom`, `Gaze side`, `Gaze up`), **Expression** (10 `faces.MUSCLES` preview sliders), **Light**, **Background**, and **Clothes** — without mutating the character's saved `face` appearance.

## Training & Exporting `web/sculpt.bin`

1. Train `clean64_v4.npz` on the GPU server (`train_64_v4.py`, 256×256 `bf16`, VRAM-cached 304 learners + 24 unseen strangers, differentiable WebFace600K ArcFaceR50 + `e4e` + FaceNet, distilled from the clean+pulls teacher).
2. Export cleanly into `web/sculpt.bin` (sanitizing neutral hair/fresh defaults and bounding exponential shader multipliers so extreme Studio sweeps stay physical):
   ```sh
   python3 faces/tools/export_clean64.py --source /path/to/clean64_v4.npz -o web/sculpt.bin
   blood test --release faces likeness seeing client
   ```

## Local Verification & Hard Quality Gates

- **Slider audit, sweeps, cross-talk, random crowd & 4-photo bench:**
  ```sh
  blood build --release eye.main -o build/eye_rel
  python3 faces/tools/eval_sliders.py --out /tmp/slider_eval
  ```
- **Fine-grained BTS 7-member ArcFace Rank-1 benchmark:**
  ```sh
  uv run --with insightface --with onnxruntime --with opencv-python-headless --with pillow --with numpy \
    python faces/tools/eval_bts_id.py --source-photo bts_01_grammy.png --out /tmp/bts_eval
  ```
- **Full target gauntlet:** See [face_benchmark_roster.md](face_benchmark_roster.md) — **100% Rank-1 identity across all 348 people/characters** + **±5 years age accuracy on every fit** (MiVOLO v2).
