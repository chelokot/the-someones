# Working on The Someones

A Sims-like multiplayer game written in Blood. Read [README.md](README.md) for the map of the packages, [docs/keywords.md](docs/keywords.md) for the twenty words before you change how anybody behaves, [docs/principles.md](docs/principles.md) for what makes a new part of the world make sense, [docs/ambitions.md](docs/ambitions.md) for our long-term targets, [docs/face_pipeline.md](docs/face_pipeline.md) for the 64-slider face & identity pipeline, and [docs/face_benchmark_roster.md](docs/face_benchmark_roster.md) for the 348-entry identity & ±5-year age release bar.

## The world
- Behaviour grows out of the twenty words. A new part of the world uses the words that exist; it never talks to another part, and never gets a rule for one special case.
- Every deed keeps its reasons. If the news cannot answer "why", the deed is wrong.
- The town is integers and a clock. The same seed and the same commands give the same yard on every machine, however the time is cut. No floats, no wall clock and no unseeded chance in `town`, `parts`, `lobby`, `yard`.
- Everything takes time: a state has a start and a length. Nothing teleports, blinks or happens in an hourly step.
- Things are where they look to be: feet on the floor, hands on what they hold, doors people can walk through, chairs with legs.

- Everything passes the professional test: somebody who does this for a living would not say it makes no sense. Numbers stay in a real range and agree with each other.

## The looks
- Light, plants, houses and people should look made by hand: varied by seed, never the same box in another colour.
- The interface is ours, not a web page: calm, tactile, no frames, no generic cards.
- Look at what you made. `./look.sh` paints a frame to a PNG without a browser.

## The code
- Blood 0.0.23: `blood check PACKAGE`, `blood test --release PACKAGE`. Tests protect contracts, not details.
- Little code, readable names, no comments, no copies, no defensive checks for states the types rule out.
- `office/*` stays apart from the game until its meaning in the twenty words is decided.
- English everywhere.
