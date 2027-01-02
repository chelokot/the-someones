# Face Basis, Identity Fitter & Benchmark Pipeline

How *The Someones* turns a single photo into a pure-slider 3D character (**zero photo pixels baked onto the face**) and how every change is measured.

## Runtime Assets

- **`web/faces.bin`** — The head mould (`39` named + `56` fine ways, `60` acts of the face, `126` pulls at single spots), the detail of the skin, `520` modes of its colours, and the sliders of the editor.
- **`web/sculpt.bin`** (`271,176` bytes, `FULL = 1042`) — Clean 64-slider anatomical basis with **zero** strokes, pokes, paint, scans, or motifs. Read by `faces/shares.blood` and exported by `faces/tools/export_clean64.py`.
- **`web/parts.net`**, **`web/landmarks.net`**, **`web/beard.net`** — Segmentation, 2D facial landmarks, and beard detection networks packed for Blood's CPU runtime (`seeing`).
- **`web/identity.net`** (`3.7 MB`, 8-bit quantized MobileFaceNet `w600k_mbf`) — Packed via `seeing/tools/pack.py --bytes`. Used inside `likeness/identity.blood` and `likeness/match.blood` on the face laid straight into a square of 112×112. Swapping to any commercially licensed 112×112 ONNX embedder (e.g. AuraFace) requires only repacking `web/identity.net`.

## The Sliders

A face is kept as 995 numbers, but nobody turns those. The editor has 82 sliders (`faces/sliders.blood`): **75 for the face**, 5 for make-up and 2 for the beard, in the order of how much they tell about a person. Each one moves many of the 995 numbers at once, counted from the average face.

- The first nine describe the whole face (skin, masculine, older, fuller, long, East Asian, stern, baby face, gaunt). Each is what stays of a word when all the others are held still, learned on 519 people.
- All others have one place. Whatever they would do to the colour of the rest of the face is taken out of them, so the size of the ears changes the ears.
- `Sliders.reads` tells where the sliders stand for any face, `Sliders.makes` builds a face of nothing but sliders, `Sliders.strays` thinks up people whose features go together as on real ones.
- A photo only ever sets these sliders. The marks of the photo put them roughly in place, and `likeness/match.blood` then moves all of them at once: towards the picture, mostly its colours at large, and towards whom a net takes the photo for. There is no finer hidden face on the way, so nothing can be lost at the end.
- To learn how the sliders change whom a face is taken for, the net is not asked once for every slider. It looks once, `seeing/back.blood` follows the answer back to the pixels, and the pixels tell of all 82 sliders. How the sliders go together in this is known beforehand as an average over people (`slider pairs`) and gets corrected by every step that is made.

`faces/tools/sliders.py` puts a trained table into `web/faces.bin`.

## The Shape of the Head

The tab `head` has 75 sliders of its own, each moving one named place of the skull, the jaw, the ears or the face wider, higher or further out, and the skin around follows as on real heads. `faces/tools/clay.py` makes them from `faces/tools/clay.txt`. 30 more paint light and shade on places of the face.

## The Hair

A haircut is about fifty sliders and nothing else: there are no drawn haircuts in the game, so everything between two ready ones can be made too.

- Up to 420 leaders start evenly over the scalp, just within the hairline (`faces/tress.blood`). Each one grows step by step: the comb turns it, its stiffness holds it, its weight pulls it down, the head and the shoulders are in the way (`faces/field.blood`).
- 48,000 hairs lie each on a way of its own between the three leaders around it. A leader that goes elsewhere or starts across the parting has no say. The card lays them all in one go (`COMB` in `faces/locks.blood`).
- Hairs then gather into small locks, those into middling ones and those into large ones, but never with hairs that go another way. Waves and curls belong to a lock, some hairs stray from it.
- A tied leader runs over the head to the knot and goes on inside a tail, a braid or a bun, one or two of them. `Fringe` leaves the front out of all this and combs it over the forehead.
- Short hairs hardly gather, so a crew cut is a brush and not a row of scales.
- Hair grows again with every move of a slider. The same sliders always give the same hair.

Ready haircuts are rows of slider values (`HAIRCUTS` in `faces/looks.blood`).

## The Tabs

`face`, `head`, `make-up`, `hair`, `beard`, `body` and `clothes` change the person. `view` (camera, expression, light, background) changes only how they are looked at.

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
