# claude-demo

A small Python playground: a few example modules under `src/` with their tests
under `tests/`, plus a couple of animated charts built for vertical video.

## Getting started

```bash
pip install -e ".[dev]"
pytest
```

## The videos

Both clips are 1080x1920, 30 seconds, 30 fps, silent, and rendered by the same
machinery in `src/video_common.py` — the dark palette, the easing helpers and
the matplotlib plumbing are shared; each module only describes what it animates.
Neither plot carries explanatory wording: the animation makes the argument, so
the clips work with the sound off and in any language.

```bash
pip install -e ".[video]"
python -m src.exponential_growth_video --output exponential_growth.mp4
python -m src.simpsons_paradox_video --output simpsons_paradox.mp4
```

Each script takes `--output`, `--fps` and an optional `--title`. Rendering takes
a minute or two and needs an `ffmpeg` binary; if the system has none, the
scripts fall back to the one bundled with `imageio-ffmpeg`. To add your own
soundtrack afterwards:

```bash
ffmpeg -i exponential_growth.mp4 -i soundtrack.m4a \
       -c:v copy -c:a aac -shortest exponential_growth_with_audio.mp4
```

### Exponential growth

`src/exponential_growth_video.py` sets a polynomial against an exponential:

- `y = 1.1ˣ` starts ahead — it is 1 at the origin while `y = x²` is 0 — and the
  video opens close enough in to show it,
- `y = x²` takes the lead at **x ≈ 1.05** and looks unbeatable for a long time,
- the two meet again at **x ≈ 95.7**, and from there the exponential leaves the
  polynomial behind — at x = 128 it is roughly twelve times higher.

The camera tracks the drawn tips of both curves, parking them at a fixed spot
in the frame — about two thirds across and four fifths up — so there is always
open coordinate space ahead of and above them, and the earlier part scrolls out
to the left as the axes rescale. It pauses for a close-up on the second
crossing, then zooms back out for the final reveal. Both crossings are ringed
as they pass. Beyond the two equations the plot carries no wording, so the
curves do the explaining.

The constants at the top of the module control the whole thing: `BASE` and
`POWER` pick the two curves, `X_KEYFRAMES` describes how far the curves have
been drawn at each moment, `TIP_X` and `TIP_Y` place the tips in the frame,
`TRAIL_FRACTION` and `MIN_TRAIL` decide how much of the travelled axis stays in
shot behind them, and the `ZOOM_*` values set when the close-up starts, how
long it holds, and how tight it is.
`find_crossing()` and `find_early_crossing()` locate the two meeting points
numerically, so changing `BASE` or `POWER` moves the close-up and both captions
along with them.

### Simpson's paradox

`src/simpsons_paradox_video.py` shows a scatter that means two opposite things
at once. A cloud of points arrives, a least-squares line is fitted through all
of it, and the relationship is clearly negative. Halfway through, the points
take on the colour of the group they belong to and each group gets its own fit —
and every one of those lines climbs. No point moves, none is added or removed;
only the grouping changes, and the conclusion flips with it.

The data is generated from a fixed seed, so the clip is identical on every run,
and the paradox is a tested property rather than a happy accident: the tests
assert that every group's slope is positive, that the pooled slope is negative,
and that both are steep enough to read on screen.

The three group colours are the first three slots of a categorical palette that
clears the all-pairs colour-vision and contrast checks against the dark
background — the cap for a scatter, where every pair of colours is compared at
once. Identity does not rest on hue alone either: the groups occupy separate
stretches of the x axis, which the tests also pin down.

Timing lives in the constants at the top: `POINTS_IN_*` for the arrival sweep,
`POOLED_DRAW_*` for the misleading line, `COLOUR_*` for the reveal, and
`GROUP_DRAW_*` with `GROUP_STAGGER` for the group lines. The reveal deliberately
lands after the halfway mark — the viewer has to be sold on the wrong answer
first.
