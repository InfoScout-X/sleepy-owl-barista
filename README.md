[![make.fun · u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/InfoScout-X/sleepy-owl-barista/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/InfoScout-X/sleepy-owl-barista/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

- Competition: Brewed to Perfection: A Sleepy Owl Barista's First Latte Art
- Slug: `u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db`
- Prize: $2.01
- Deadline: 2026-12-20 08:02 (Beijing time, UTC+8)
- Entry: `main.py` (Python 3, standard library only) writes one
  1024x1024 PNG to `/output/entry.png`.

## The image

A ruffled sleepy owl in a teal cafe apron, one eye half-shut and Zzz drifting up, pours steamed milk from a steel pitcher into an oversized coral mug; the latte art is a crooked heart with one ballooned lobe and a wandering tail. Morning window, menu board, croissant and coffee beans complete the cafe.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No dependencies, no network, no input files: a supersampled scanline
rasteriser and a hand-rolled PNG encoder, all in `main.py`. Two runs
write byte-identical output.

## Notes

- The gag is contrast: a night owl who can barely stay awake,
  working the coffee counter anyway.
- Half-closed lids, not shut eyes; the owl is fighting sleep,
  not surrendering to it.
- Warm browns and cream on deep teal, so the scene reads as a
  midnight cafe and a dark wood at the same time.
- Apron and bow tie are the only props; anything more turns the
  owl into a mascot and dilutes the joke.
- Feather texture is layered scallop arcs, clean at 1024 pixels
  and fully deterministic between runs.
