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

- `y = x²` shoots ahead immediately and looks unbeatable,
- `y = 1.1ˣ` crawls along the axis for a long time,
- the two meet at **x ≈ 95.7**, and from there the exponential leaves the
  polynomial behind — at x = 128 it is roughly twelve times higher.

The camera follows the leading curve, rescaling the axes as the numbers grow,
pauses for a close-up on the crossing point, then zooms back out for the final
reveal.

```bash
pip install -e ".[video]"
python -m src.exponential_growth_video --output exponential_growth.mp4
```

Options:

| Flag | Default | Meaning |
| --- | --- | --- |
| `--output` | `exponential_growth.mp4` | where to write the video |
| `--fps` | `30` | frames per second |
| `--title` | `Üstel büyüme er ya da geç kazanır` | headline above the plot |
| `--no-title` | – | render the plot on its own, without a headline |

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
`POWER` pick the two curves, `X_KEYFRAMES` describes how far along the x axis
the camera has travelled at each moment, and the `ZOOM_*` values set when the
close-up starts, how long it holds, and how tight it is. `find_crossing()`
locates the meeting point numerically, so changing `BASE` or `POWER` moves the
close-up along with it.
