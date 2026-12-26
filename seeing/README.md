# seeing

Runs a trained network on one thread, natively and in a browser. It knows nothing about faces: a net is a file.

```blood
let net = seeing.Net.read(file)?
let run = net.starts(picture)
while !run.steps(net, 300) { draws_a_frame() }
let points = run.found("landmarks_pixel")?
let blur = run.found("landmarks_variances")?
```

- `web/landmarks.net` takes 448 x 448 pixels of red, green and blue from 0 to 255 and gives `landmarks_pixel` (729 points, x and y) and `landmarks_variances`.
- `web/parts.net` takes 256 x 256 pixels from 0 to 1 and gives `Identity`: six scores a pixel for background, hair, body, face, clothes and other. The highest one wins.
- `web/beard.net` takes two inputs, so it starts with `net.starts_with([sights, poses])`: eight sheets of 56 x 56 numbers, one sheet after another, and six numbers of the pose. It gives `told` (nine words about the beard) and `trust`.
- `steps` takes a budget in millions of multiplications. On an i5-12500H 10 ms are about 700 natively and 300 in WebAssembly.

## A new net

```sh
python seeing/tools/pack.py model.onnx web/model.net --list
```

`--bytes` keeps a weight in one byte instead of two: half the file, the same speed. The beard bears it (0.004 off at worst on 8 photos), the landmarks do not (up to 17 pixels off).

`pack.py` needs `onnx` and `numpy`. It lays every picture as rows of pixels, folds scales and activations into the convolutions, and works out in which order the rows are made and where they lie in memory. It stops with a message at an ONNX operation it does not know.

## Why it is fast

- **Rows, not layers.** An operation makes one row as soon as the rows it needs are there, so most pictures never exist as a whole and stay in the cache.
- **Whole numbers of 16 bits.** One instruction multiplies twice as many of them as floats.
- **No sum can overflow.** As vectors, the weights of an output are at most 65536 long and a row of input is at most 32767 long. A product of two vectors, or of any part of them, is never more than the product of their lengths, which is less than 2^31.
