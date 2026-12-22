[![make.fun · u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/inifikry/who-me-cat-mug-makefun/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/inifikry/who-me-cat-mug-makefun/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

# Who, Me?

A square picture of a house cat sitting calmly beside a freshly
knocked-over coffee mug, acting completely innocent.

An orange tabby sits upright and composed on a wooden table, huge
wide eyes pointed up and away from the scene, brows raised, sparkles
of innocence around its head. Beside it a red mug lies on its side,
coffee still streaming into a glossy pool on the table. The cat's
one raised paw hovers over the spill with a coffee stain on it and a
droplet caught mid-drip, and coffee paw-prints lead from the pool
straight back to the cat. A picture frame on the wall hangs crooked.
The cat clearly did not knock over that mug.

## How it works

`main.py` is a deterministic, standard-library-only procedural
illustration. It rasterizes the scene (gradient room, spotlight,
tabby cat, tipped mug, coffee pool, paw prints) with its own span
rasterizer at 2x resolution, box-downsamples to 1024x1024 for clean
anti-aliased edges, and writes the PNG with `zlib`/`struct`. No
network, no third-party packages, no randomness: every run produces
the identical file.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, under 1 MiB).
