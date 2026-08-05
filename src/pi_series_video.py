"""Render a vertical (Reel-format) animation of two series converging on pi.

The famous one — 4(1 - 1/3 + 1/5 - ...) — zigzags across pi and never settles.
An obscure one from the same era lands on pi almost immediately. The camera
zooms in on pi by two orders of magnitude, and every time the scale tightens the
famous series is still visibly wrong, while the other has been a flat line for
the whole clip.

Run it with::

    python -m src.pi_series_video --output pi_series.mp4

The series and camera helpers below use nothing but the standard library, so
they can be tested without matplotlib installed.
"""

from __future__ import annotations

import argparse
import math

from .video_common import (
    BACKGROUND,
    FOREGROUND,
    FPS,
    MUTED,
    SERIES,
    View,
    MonotoneSpline,
    locate_ffmpeg,
    new_canvas,
    writer_for,
)

__all__ = ["render", "main", "leibniz", "nilakantha", "Camera"]

# --- Animation constants ---------------------------------------------------

DURATION = 30.0  # seconds
TERMS = 120  # how many terms of each series are ever drawn

# (time in seconds, how many terms have been added)
TERM_KEYFRAMES = (
    (0.0, 1.0),
    (3.0, 6.0),
    (7.0, 18.0),
    (12.0, 36.0),
    (18.0, 62.0),
    (24.0, 92.0),
    (30.0, 120.0),
)

# The drawn tips sit at a fixed spot across the frame and the window scrolls
# along behind them. Capping the window keeps the teeth of the zigzag far
# enough apart to count, however many terms have been added.
TIP_X = 0.72
WINDOW_TERMS = 24.0  # widest the window ever gets
MIN_WINDOW_TERMS = 6.0  # room for the first few terms to breathe

# The vertical zoom is not scripted; it follows the series. The tallest tooth on
# screen is held at this share of the half-window, so the camera tightens on pi
# exactly as fast as the series improves — which is the joke, because the
# picture then never changes. Only the decimals on the axis do.
TALLEST_TOOTH = 0.60

SLOW_COLOR, FAST_COLOR = SERIES[0], SERIES[1]

PLOT_BOX = (0.19, 0.12, 0.69, 0.78)
PLOT_BOX_WITH_TITLE = (0.19, 0.16, 0.69, 0.62)

SLOW_LABEL = r"$4\left(1-\frac{1}{3}+\frac{1}{5}-\frac{1}{7}+\cdots\right)$"
FAST_LABEL = r"$3+\frac{4}{2\cdot3\cdot4}-\frac{4}{4\cdot5\cdot6}+\cdots$"


# --- The series ------------------------------------------------------------


def leibniz(terms: int = TERMS) -> list[float]:
    """Partial sums of 4(1 - 1/3 + 1/5 - ...), the pretty, useless one."""
    if terms < 1:
        raise ValueError("need at least one term")
    total = 0.0
    sums = []
    for k in range(terms):
        total += (-1) ** k / (2 * k + 1)
        sums.append(4 * total)
    return sums


def nilakantha(terms: int = TERMS) -> list[float]:
    """Partial sums of 3 + 4/(2·3·4) - 4/(4·5·6) + ..., the workmanlike one."""
    if terms < 1:
        raise ValueError("need at least one term")
    total = 3.0
    sums = []
    for k in range(1, terms + 1):
        total += (-1) ** (k + 1) * 4 / ((2 * k) * (2 * k + 1) * (2 * k + 2))
        sums.append(total)
    return sums


def envelope(terms: float) -> float:
    """How far the alternating series still strays from pi after ``terms``.

    Truncating an alternating series costs at most the first term left out,
    4/(2n+1), and the partial sums straddle the limit, so they sit about half
    that away — near enough to 1/n to frame the shot with.
    """
    return 1.0 / max(1.0, terms)


def sample(sums, position: float) -> float:
    """The series' value part way between two terms, for a smooth tip."""
    if position <= 1:
        return sums[0]
    if position >= len(sums):
        return sums[-1]
    index = int(position)
    fraction = position - index
    return sums[index - 1] + (sums[index] - sums[index - 1]) * fraction


# --- Camera ----------------------------------------------------------------


class Camera:
    """Turns a timestamp into the visible rectangle and how much to draw."""

    def __init__(self):
        self.terms = MonotoneSpline(TERM_KEYFRAMES)

    def drawn_terms(self, t: float) -> float:
        """How many terms of each series have been plotted by time ``t``."""
        return self.terms(t)

    def window(self, t: float) -> float:
        """How many terms are on screen at once — it grows, then stops."""
        return max(MIN_WINDOW_TERMS, min(WINDOW_TERMS, self.drawn_terms(t) / TIP_X))

    def oldest_on_screen(self, t: float) -> float:
        """The earliest term still in shot, and so the tallest tooth in it."""
        return max(0.0, self.drawn_terms(t) - TIP_X * self.window(t))

    def half_height(self, t: float) -> float:
        """Half the height of the window around pi at time ``t``."""
        return envelope(self.oldest_on_screen(t)) / TALLEST_TOOTH

    def view(self, t: float) -> View:
        x0 = self.oldest_on_screen(t)
        half = self.half_height(t)
        return View(x0, x0 + self.window(t), math.pi - half, math.pi + half)


class FineTicks:
    """Formats y ticks with as many decimals as the current zoom deserves."""

    def __init__(self):
        self.span = 1.0

    def decimals(self) -> int:
        return max(1, math.ceil(-math.log10(self.span)) + 1)

    def __call__(self, value: float, _pos=None) -> str:
        return f"{value:.{self.decimals()}f}"


# --- Rendering -------------------------------------------------------------


def render(output: str, *, title: str | None = None, fps: int = FPS, dpi: int = 100) -> str:
    """Render the animation to ``output`` (an .mp4 path) and return that path."""
    import matplotlib

    matplotlib.use("Agg")
    locate_ffmpeg(matplotlib)

    import numpy as np
    from matplotlib import pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    slow = leibniz()
    fast = nilakantha()
    camera = Camera()

    fig, ax = new_canvas(plt, PLOT_BOX_WITH_TITLE if title else PLOT_BOX, dpi=dpi, title=title)
    ticks = FineTicks()
    ax.yaxis.set_major_formatter(FuncFormatter(ticks))
    ax.yaxis.set_major_locator(MaxNLocator(5))

    # pi itself: the line both series are aiming at.
    ax.axhline(math.pi, color=FOREGROUND, linewidth=2.2, linestyle=(0, (7, 6)), zorder=2)
    pi_mark = ax.annotate(
        r"$\pi$",
        xy=(0, math.pi),
        xytext=(16, 0),
        textcoords="offset points",
        color=FOREGROUND,
        fontsize=40,
        va="center",
        annotation_clip=False,
    )

    backdrop = dict(facecolor=BACKGROUND, edgecolor="none", alpha=0.8, pad=5)

    def series_line(color):
        glow = ax.plot([], [], color=color, linewidth=11, alpha=0.15, solid_capstyle="round")[0]
        core = ax.plot([], [], color=color, linewidth=3.6, solid_capstyle="round")[0]
        head = ax.plot(
            [],
            [],
            color=color,
            marker="o",
            markersize=18,
            markeredgecolor=BACKGROUND,
            markeredgewidth=4,
            linestyle="none",
        )[0]
        return glow, core, head

    slow_glow, slow_core, slow_head = series_line(SLOW_COLOR)
    fast_glow, fast_core, fast_head = series_line(FAST_COLOR)

    # Each series is named by its own formula rather than by any wording, and
    # they sit still in the corners: both tips crowd the pi line, so a label
    # chasing either one would collide with the other.
    for y, text, color in ((0.965, SLOW_LABEL, SLOW_COLOR), (0.055, FAST_LABEL, FAST_COLOR)):
        ax.text(
            0.5,
            y,
            text,
            transform=ax.transAxes,
            color=color,
            fontsize=27,
            ha="center",
            va="center",
            bbox=backdrop,
            zorder=6,
        )

    def draw(t):
        view = camera.view(t)
        drawn = camera.drawn_terms(t)
        whole = max(1, int(drawn))

        for sums, glow, core, head in (
            (slow, slow_glow, slow_core, slow_head),
            (fast, fast_glow, fast_core, fast_head),
        ):
            xs = list(range(1, whole + 1)) + [drawn]
            ys = sums[:whole] + [sample(sums, drawn)]
            glow.set_data(xs, ys)
            core.set_data(xs, ys)
            head.set_data([drawn], [ys[-1]])

        ax.set_xlim(view.x0, view.x1)
        ax.set_ylim(view.y0, view.y1)
        ticks.span = view.y1 - view.y0
        pi_mark.xy = (view.x1, math.pi)

    writer = writer_for(fps)
    frames = int(round(DURATION * fps))
    with writer.saving(fig, output, dpi):
        for frame in range(frames + 1):
            draw(frame / fps)
            writer.grab_frame()

    plt.close(fig)
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", default="pi_series.mp4", help="output .mp4 path")
    parser.add_argument("--fps", type=int, default=FPS, help="frames per second")
    parser.add_argument(
        "--title", default=None, help="optional headline above the plot (off by default)"
    )
    args = parser.parse_args(argv)

    path = render(args.output, title=args.title, fps=args.fps)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
