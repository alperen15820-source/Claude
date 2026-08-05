"""Pieces shared by the animated chart videos in this package.

Canvas size, the dark palette, the easing and interpolation helpers and the
matplotlib plumbing all live here so each video module only has to describe the
thing it is actually animating.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# --- Canvas ----------------------------------------------------------------

FPS = 30
WIDTH, HEIGHT = 1080, 1920  # Instagram Reel / TikTok / Shorts

# --- Colours ---------------------------------------------------------------

BACKGROUND = "#0b0b12"
GRID = "#20202e"
AXIS = "#3a3a4d"
FOREGROUND = "#e8e8f2"
MUTED = "#8b8ba7"

# Categorical slots, in fixed order, for marks that stand for separate groups.
# These are the first three slots of the reference dark palette; they clear the
# all-pairs colour-vision and contrast checks against BACKGROUND, which the
# adjacent-pairs-only orderings do not. Scatter plots compare every pair at
# once, so three is the cap — a fourth group folds into "other" or gets its own
# frame rather than a new hue.
SERIES = ("#3987e5", "#d95926", "#199e70")


# --- Easing and interpolation ----------------------------------------------


def smoothstep(edge0: float, edge1: float, value: float) -> float:
    """Ease from 0 to 1 as ``value`` moves from ``edge0`` to ``edge1``."""
    if edge1 == edge0:
        return 0.0 if value < edge0 else 1.0
    t = (value - edge0) / (edge1 - edge0)
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class MonotoneSpline:
    """Monotone cubic interpolation (Fritsch-Carlson) through keyframes.

    Plain linear interpolation makes a camera visibly jerk at every keyframe; a
    monotone spline keeps the motion smooth without ever backing up.
    """

    def __init__(self, points):
        points = sorted(points)
        if len(points) < 2:
            raise ValueError("need at least two keyframes")
        self.xs = [p[0] for p in points]
        self.ys = [p[1] for p in points]
        self.slopes = self._slopes()

    def _slopes(self):
        xs, ys = self.xs, self.ys
        n = len(xs)
        deltas = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]

        slopes = [deltas[0]] + [0.0] * (n - 2) + [deltas[-1]]
        for i in range(1, n - 1):
            if deltas[i - 1] * deltas[i] <= 0:
                slopes[i] = 0.0
            else:
                slopes[i] = (deltas[i - 1] + deltas[i]) / 2

        # Clamp so the curve cannot overshoot between keyframes.
        for i, delta in enumerate(deltas):
            if delta == 0:
                slopes[i] = slopes[i + 1] = 0.0
                continue
            alpha, beta = slopes[i] / delta, slopes[i + 1] / delta
            magnitude = math.hypot(alpha, beta)
            if magnitude > 3:
                scale = 3 / magnitude
                slopes[i] = scale * alpha * delta
                slopes[i + 1] = scale * beta * delta
        return slopes

    def __call__(self, x: float) -> float:
        xs, ys, slopes = self.xs, self.ys, self.slopes
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]

        i = 0
        while x > xs[i + 1]:
            i += 1

        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        t2, t3 = t * t, t * t * t
        return (
            (2 * t3 - 3 * t2 + 1) * ys[i]
            + (t3 - 2 * t2 + t) * h * slopes[i]
            + (-2 * t3 + 3 * t2) * ys[i + 1]
            + (t3 - t2) * h * slopes[i + 1]
        )


@dataclass(frozen=True)
class View:
    """The visible rectangle of a plot at one instant."""

    x0: float
    x1: float
    y0: float
    y1: float


def compact(value: float, _pos=None) -> str:
    """Format an axis tick as 12, 7.5K or 1.2M."""
    magnitude = abs(value)
    if magnitude >= 1_000_000:
        return f"{value / 1_000_000:.1f}M".replace(".0M", "M")
    if magnitude >= 1_000:
        return f"{value / 1_000:.1f}K".replace(".0K", "K")
    if magnitude >= 10 or value == int(value):
        return f"{value:.0f}"
    return f"{value:.1f}"


# --- Matplotlib plumbing ---------------------------------------------------


def locate_ffmpeg(matplotlib) -> None:
    """Point matplotlib at an ffmpeg binary if the system does not provide one."""
    import shutil

    if shutil.which(matplotlib.rcParams["animation.ffmpeg_path"]):
        return
    try:
        import imageio_ffmpeg
    except ImportError:
        return
    matplotlib.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()


def new_figure(plt, *, dpi=100, title=None):
    """An empty dark portrait figure, with a headline if one was asked for."""
    fig = plt.figure(figsize=(WIDTH / dpi, HEIGHT / dpi), dpi=dpi, facecolor=BACKGROUND)
    if title:
        fig.text(0.5, 0.89, title, color=FOREGROUND, fontsize=34, ha="center", va="center")
    return fig


def new_canvas(plt, box, *, dpi=100, title=None):
    """A dark portrait figure with one recessive-looking axes on it."""
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    fig = new_figure(plt, dpi=dpi, title=title)
    ax = fig.add_axes(box)
    ax.set_facecolor(BACKGROUND)

    ax.grid(True, color=GRID, linewidth=1.2)
    ax.tick_params(colors=MUTED, labelsize=24, length=6, width=1.4, pad=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(1.6)
    ax.xaxis.set_major_locator(MaxNLocator(6, integer=True))
    ax.yaxis.set_major_locator(MaxNLocator(6))
    ax.xaxis.set_major_formatter(FuncFormatter(compact))
    ax.yaxis.set_major_formatter(FuncFormatter(compact))
    return fig, ax


def writer_for(fps: int):
    """The h264 writer used for every clip here."""
    from matplotlib.animation import FFMpegWriter

    return FFMpegWriter(
        fps=fps,
        codec="libx264",
        bitrate=-1,
        extra_args=["-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium"],
    )
