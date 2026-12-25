# sound

Every sound, piece of music and voice, computed from formulas at 32 kHz. No files, no capabilities. `Stage` mixes it all; everything else is a pure function or a source with `fill`.

```blood
let stage = sound.Stage {}
stage.surrounds(1, .Rain, sound.RIGHT_HERE)
stage.plays(2, sound.records()[0].score.clone(), seconds_since_it_started, heard)
stage.says(3, sound.Throat.of("anna", 30.0).says(["coffee", "party"], .Ask, .Flirting, seed), heard)
stage.strikes(stage.keeps(sound.take(door, variant)), door, heard)
stage.moves(2, acoustics.hear(listener, record_player, reach) ?? silent)
stage.fill(mut left, mut right)
```

`Speech.subtitle` is what a person says, `Speech.mouth(seconds)` is how open the mouth is. The same identity and age always give the same voice, the same topic always gives the same word.

## In a browser

The wasm package owns one `Stage` and needs `ffi: Ffi { symbols: ["ear_*"] }`:

```blood
@export("ear_opens") pub fn opens() -> u64 { std.hot.box_new(sound.Stage {}) }

@export("ear_fills") pub fn fills(ear: u64, mut left: [f32], mut right: [f32]) {
    let stage = std.hot.box_take<sound.Stage>(ear)
    stage.fill(mut left, mut right)
    std.hot.box_put<sound.Stage>(ear, move stage)
}
```

Each further order (`ear_plays`, `ear_says`, `ear_moves`) has the same three lines around one `Stage` call. The whole worklet:

```js
registerProcessor("ear", class extends AudioWorkletProcessor {
  constructor({ processorOptions: { module } }) {
    super()
    this.blood = new WebAssembly.Instance(module, {}).exports
    this.blood.__wasm_call_ctors?.()
    this.at = this.blood.blood_alloc(1024, 16) >>> 0
    this.ear = this.blood.ear_opens()
    this.port.onmessage = ({ data: [order, ...words] }) => this.blood[`ear_${order}`](this.ear, ...words)
  }
  process(_, [[left, right]]) {
    this.blood.ear_fills(this.ear, this.at, 128, this.at + 512, 128)
    const heard = new Float32Array(this.blood.memory.buffer, this.at, 256)
    left.set(heard.subarray(0, 128))
    right.set(heard.subarray(128))
    return true
  }
})
```

And the page, after a click:

```js
const module = await WebAssembly.compileStreaming(fetch("ear.wasm"))
const context = new AudioContext({ sampleRate: 32000 })
await context.audioWorklet.addModule("worklet.js")
const ear = new AudioWorkletNode(context, "ear", { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { module } })
ear.connect(context.destination)
ear.port.postMessage(["plays", 1n, 0, 0])
```

A `u64` is a BigInt. Text and samples go into memory from `blood_alloc` and are passed as address and length. A block lasts 4 ms and a short sound can take 10 ms to compute, so call `take` in a worker and hand the samples to `Stage.keeps`.
