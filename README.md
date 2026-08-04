# claude-demo

A small Python playground: a few example modules under `src/` with their tests
under `tests/`.

## Getting started

```bash
pip install -e ".[dev]"
pytest
```

## Exponential growth animation

`src/exponential_growth_video.py` renders a vertical (1080x1920, 30 s, 30 fps)
animation comparing a polynomial with an exponential:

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

```bash
pip install -e ".[video]"
python -m src.exponential_growth_video --output exponential_growth.mp4
```

Options:

| Flag | Default | Meaning |
| --- | --- | --- |
| `--output` | `exponential_growth.mp4` | where to write the video |
| `--fps` | `30` | frames per second |
| `--title` | none | optional headline above the plot |

Rendering takes about a minute and a half and needs an `ffmpeg` binary; if the
system has none, the script falls back to the one bundled with
`imageio-ffmpeg`.

The video is rendered without audio. To add your own soundtrack:

```bash
ffmpeg -i exponential_growth.mp4 -i soundtrack.m4a \
       -c:v copy -c:a aac -shortest exponential_growth_with_audio.mp4
```

### Tuning the animation

The constants at the top of the module control the whole thing: `BASE` and
`POWER` pick the two curves, `X_KEYFRAMES` describes how far the curves have
been drawn at each moment, `TIP_X` and `TIP_Y` place the tips in the frame,
`TRAIL_FRACTION` and `MIN_TRAIL` decide how much of the travelled axis stays in
shot behind them, and the `ZOOM_*` values set when the close-up starts, how
long it holds, and how tight it is.
`find_crossing()` and `find_early_crossing()` locate the two meeting points
numerically, so changing `BASE` or `POWER` moves the close-up and both captions
along with them.
