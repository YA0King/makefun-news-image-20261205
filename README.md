# The World in One Day — Saturday 5 December 2026

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/YA0King/makefun-news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/YA0King/makefun-news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

One page, one day: **42 stories from Saturday 5 December 2026** — 3 heroes,
12 more of the day, 27 also, a world map with region-coloured numbered pins,
a UTC timeline and a DATE CHECK box listing the Dec 4 stories that were
deliberately left out.

## How it was built

- `render.py` (build time, PIL) draws the 1024×1024 poster and writes
  `entry.png`. `main.py` (grading time, pure standard library) copies that
  bundled `entry.png` into `$MAKEFUN_OUTPUT_DIR/entry.png` and refuses to
  finish unless the copy matches the expected size and SHA-256.
- Every story was verified against an authoritative source before it went
  on the page; the full audit is in `VERIFICATION_1205.md`, with sources,
  tiers and the date traps that were caught and excluded.
- Source tiers: **OFFICIAL** (official wording), **CONFIRMED** (2+ outlets),
  **REPORTED** (single source), **CLAIM** (single party, unverified).
  The legend is printed at the foot of the poster.

## Repository

GitHub: https://github.com/YA0King/makefun-news-image-20261205

Competition: https://make.fun/bounty/news-image-20261205
