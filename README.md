# The World Today — 5 December 2026

[![news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/Mrcl1998/news-image-20261205-entry/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/Mrcl1998/news-image-20261205-entry/reward.svg)](https://make.fun/bounty/news-image-20261205)

A make.fun entry for
[news-image-20261205](https://make.fun/bounty/news-image-20261205):
sum up 5 December's world news in one image.

`main.py` (pure Python 3.13 stdlib, no network, no clock, no randomness)
draws a broadsheet front page — "THE WORLD TODAY", Saturday 5 December
2026 — with its own PNG encoder, rasterizer and embedded 5x7 bitmap font.

Lead story: the fire at Russia's Sarov nuclear research centre that killed
five personnel. Also inside: Cuba's airspace-violation protest, the Fort
Hood execution, Papua unrest, the Bolton sentence, the Reko Diq hostages,
Madagascar's arrest warrant, the Tunisia boat sinking, plus a ticker of the
day's other news.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024, deterministic — two runs are
byte-identical).

## License

MIT — see [LICENSE](LICENSE).
