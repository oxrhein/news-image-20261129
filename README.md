[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/rhein/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard)
[![reward](https://make.fun/badge/news-image-20261129/rhein/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129)

# Sunday 29 November 2026: the world in one day — 35 stories, 10 regions, 12 scenes

**Kunar school blast toll hits 10, California quake rattles LA, Netanyahu offers Eisenkot PM first.**

A one-image broadsheet summing up the world's news of Sunday 29 November 2026:
35 real stories from 10 regions, led by the Kunar school blast in Afghanistan
(at least 10 killed, 100+ hurt), the 5.0-magnitude earthquake off California,
and Netanyahu's offer to let rival Eisenkot lead a unity government first —
plus a strip of 12 drawn scenes from the day.

Entry for the [make.fun](https://make.fun/bounty/news-image-20261129) bounty
"Sum up 29 November's world news in one image" ($100).

## Files

- `image.png` — the finished broadsheet, 1024×1024, drawn from the day's
  reporting (Reuters, BBC, The New York Times, The Hindu, Al Jazeera, AP).
- `build_image.py` — draws `image.png` with Pillow (local build step only).
- `main.py` — the graded entrypoint: standard library only, it copies
  `image.png` to `$MAKEFUN_OUTPUT_DIR/entry.png`.

## Run

```sh
python3 build_image.py image.png
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
