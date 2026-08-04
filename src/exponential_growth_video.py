"""Render a vertical (Reel-format) animation of x**2 versus 1.1**x.

The animation shows a quadratic curve that dominates early on, gets caught by a
slow-looking exponential around x ~= 96, and is then left far behind. The camera
pans and rescales as x advances, pauses to zoom in on the crossing point, and
then zooms back out for the final reveal.

Run it with::

    python -m src.exponential_growth_video --output exponential_growth.mp4

The pure-math helpers below (crossing point, easing, camera keyframes) have no
third-party dependencies so they can be tested without matplotlib installed.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

# --- Animation constants ---------------------------------------------------

BASE = 1.1
POWER = 2

DURATION = 30.0  # seconds
FPS = 30
WIDTH, HEIGHT = 1080, 1920  # Instagram Reel / TikTok / Shorts

# Camera keyframes: (time in seconds, right edge of the x axis).
X_KEYFRAMES = ((0.0, 2.5), (10.0, 40.0), (16.0, 80.0), (19.0, 100.0), (30.0, 128.0))

# Zoom-in on the crossing point: fade in, hold, fade out.
ZOOM_IN_START, ZOOM_IN_END = 17.5, 19.0
ZOOM_OUT_START, ZOOM_OUT_END = 20.0, 21.5
ZOOM_HALF_WIDTH = 7.0  # x units on each side of the crossing
ZOOM_HALF_HEIGHT = 0.18  # fraction of the crossing's y value

HEADROOM = 1.12  # how much empty space to leave above the tallest curve
FLOOR = -0.035  # bottom of the y axis, as a fraction of the top

# --- Colours ---------------------------------------------------------------

BACKGROUND = "#0b0b12"
GRID = "#20202e"
AXIS = "#3a3a4d"
FOREGROUND = "#e8e8f2"
MUTED = "#8b8ba7"
QUAD_COLOR = "#22d3ee"
EXP_COLOR = "#f472b6"

DEFAULT_TITLE = "Üstel büyüme er ya da geç kazanır"


# --- Pure maths ------------------------------------------------------------


def quadratic(x: float) -> float:
    """The polynomial curve, y = x**POWER."""
    return x**POWER


def exponential(x: float) -> float:
    """The exponential curve, y = BASE**x."""
    return BASE**x


def find_crossing(low: float = 10.0, high: float = 400.0, tolerance: float = 1e-9) -> float:
    """Return the x where BASE**x overtakes x**POWER for good.

    Bisection on ``exponential(x) - quadratic(x)``, which is negative at ``low``
    and positive at ``high``. There is an earlier crossing near x = 1, so the
    search deliberately starts past it.
    """
    if exponential(low) >= quadratic(low):
        raise ValueError("the exponential already leads at x=%r" % low)
    if exponential(high) <= quadratic(high):
        raise ValueError("the exponential has not caught up by x=%r" % high)

    while high - low > tolerance:
        middle = (low + high) / 2
        if exponential(middle) < quadratic(middle):
            low = middle
        else:
            high = middle
    return (low + high) / 2


def smoothstep(edge0: float, edge1: float, value: float) -> float:
    """Ease from 0 to 1 as ``value`` moves from ``edge0`` to ``edge1``."""
    if edge1 == edge0:
        return 0.0 if value < edge0 else 1.0
    t = (value - edge0) / (edge1 - edge0)
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class MonotoneSpline:
    """Monotone cubic interpolation (Fritsch-Carlson) through keyframes.

    Plain linear interpolation makes the camera visibly jerk at every keyframe;
    a monotone spline keeps the motion smooth without ever backing up.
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
    """The visible rectangle of the plot at one instant."""

    x0: float
    x1: float
    y0: float
    y1: float


class Camera:
    """Turns a timestamp into the x range, y range and curve length to draw."""

    def __init__(self, crossing: float):
        self.crossing = crossing
        self.x_max = MonotoneSpline(X_KEYFRAMES)

    def zoom_weight(self, t: float) -> float:
        """How strongly the crossing close-up is applied at time ``t``."""
        fade_in = smoothstep(ZOOM_IN_START, ZOOM_IN_END, t)
        fade_out = smoothstep(ZOOM_OUT_START, ZOOM_OUT_END, t)
        return fade_in - fade_out

    def wide_view(self, t: float) -> View:
        """The framing that simply follows the leading curve."""
        x1 = self.x_max(t)
        top = HEADROOM * max(quadratic(x1), exponential(x1))
        return View(0.0, x1, FLOOR * top, top)

    def zoom_view(self) -> View:
        """The fixed close-up on the crossing point."""
        x = self.crossing
        y = quadratic(x)
        return View(
            x - ZOOM_HALF_WIDTH,
            x + ZOOM_HALF_WIDTH,
            y * (1 - ZOOM_HALF_HEIGHT),
            y * (1 + ZOOM_HALF_HEIGHT),
        )

    def view(self, t: float) -> View:
        """The framing at time ``t``, blending the wide shot and the close-up."""
        wide = self.wide_view(t)
        w = self.zoom_weight(t)
        if w <= 0:
            return wide

        close = self.zoom_view()
        blend = lambda a, b: (1 - w) * a + w * b  # noqa: E731
        # The tops differ by an order of magnitude, so blend them in log space
        # to keep the zoom feeling like a steady change of scale.
        top = math.exp(blend(math.log(wide.y1), math.log(close.y1)))
        return View(
            blend(wide.x0, close.x0),
            blend(wide.x1, close.x1),
            blend(wide.y0, close.y0),
            top,
        )

    def drawn_x(self, t: float) -> float:
        """How far along the x axis the curves have been drawn."""
        return self.x_max(t)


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


# --- Rendering -------------------------------------------------------------


def _locate_ffmpeg(matplotlib) -> None:
    """Point matplotlib at an ffmpeg binary if the system does not provide one."""
    import shutil

    if shutil.which(matplotlib.rcParams["animation.ffmpeg_path"]):
        return
    try:
        import imageio_ffmpeg
    except ImportError:
        return
    matplotlib.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()


def render(output: str, *, title: str | None = DEFAULT_TITLE, fps: int = FPS, dpi: int = 100) -> str:
    """Render the animation to ``output`` (an .mp4 path) and return that path."""
    import matplotlib

    matplotlib.use("Agg")
    _locate_ffmpeg(matplotlib)

    import numpy as np
    from matplotlib import pyplot as plt
    from matplotlib.animation import FFMpegWriter
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    crossing = find_crossing()
    camera = Camera(crossing)

    fig = plt.figure(figsize=(WIDTH / dpi, HEIGHT / dpi), dpi=dpi, facecolor=BACKGROUND)
    ax = fig.add_axes((0.14, 0.16, 0.74, 0.62))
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
    ax.yaxis.set_major_formatter(FuncFormatter(compact))
    ax.xaxis.set_major_formatter(FuncFormatter(compact))

    if title:
        fig.text(0.5, 0.905, title, color=FOREGROUND, fontsize=34, ha="center", va="center")
        fig.text(
            0.5,
            0.862,
            "y = x²  ile  y = 1,1ˣ  yarışıyor",
            color=MUTED,
            fontsize=23,
            ha="center",
            va="center",
        )

    def curve_pair(color):
        """A wide, faint line under a bright thin one, for a soft glow."""
        glow = ax.plot([], [], color=color, linewidth=13, alpha=0.16, solid_capstyle="round")[0]
        core = ax.plot([], [], color=color, linewidth=4.5, solid_capstyle="round")[0]
        head = ax.plot([], [], color=color, marker="o", markersize=13, linestyle="none")[0]
        return glow, core, head

    quad_glow, quad_core, quad_head = curve_pair(QUAD_COLOR)
    exp_glow, exp_core, exp_head = curve_pair(EXP_COLOR)

    def label(text, color):
        return ax.annotate(
            text,
            xy=(0, 0),
            xytext=(18, 10),
            textcoords="offset points",
            color=color,
            fontsize=36,
            fontweight="bold",
            annotation_clip=False,
        )

    quad_label = label("$y = x^{2}$", QUAD_COLOR)
    exp_label = label("$y = 1.1^{\\,x}$", EXP_COLOR)

    marker = ax.plot(
        [crossing],
        [quadratic(crossing)],
        marker="o",
        markersize=18,
        markerfacecolor="none",
        markeredgecolor=FOREGROUND,
        markeredgewidth=3,
        linestyle="none",
    )[0]
    crossing_note = ax.annotate(
        f"kesişim  x ≈ {crossing:.1f}",
        xy=(crossing, quadratic(crossing)),
        xytext=(-26, -20),
        textcoords="offset points",
        color=FOREGROUND,
        fontsize=28,
        ha="right",
        va="top",
        annotation_clip=False,
    )

    samples = 1500

    def place_label(lbl, point, view):
        """Flip the label around its anchor so it never leaves the frame."""
        fx = (point[0] - view.x0) / (view.x1 - view.x0)
        fy = (point[1] - view.y0) / (view.y1 - view.y0)
        dx, ha = (-20, "right") if fx > 0.55 else (20, "left")
        dy, va = (-18, "top") if fy > 0.84 else (14, "bottom")
        lbl.set_ha(ha)
        lbl.set_va(va)
        lbl.set_position((dx, dy))

    def anchor(xs, ys, view):
        """Last point of a curve that is still inside the visible rectangle."""
        inside = (xs >= view.x0) & (xs <= view.x1) & (ys >= view.y0) & (ys <= view.y1)
        indices = np.flatnonzero(inside)
        if indices.size == 0:
            return None
        last = indices[-1]
        return float(xs[last]), float(ys[last])

    def draw(t):
        view = camera.view(t)
        xs = np.linspace(0.0, camera.drawn_x(t), samples)
        quad_ys = xs**POWER
        exp_ys = BASE**xs

        for glow, core, ys in ((quad_glow, quad_core, quad_ys), (exp_glow, exp_core, exp_ys)):
            glow.set_data(xs, ys)
            core.set_data(xs, ys)

        ax.set_xlim(view.x0, view.x1)
        ax.set_ylim(view.y0, view.y1)

        for head, lbl, ys in ((quad_head, quad_label, quad_ys), (exp_head, exp_label, exp_ys)):
            point = anchor(xs, ys, view)
            if point is None:
                head.set_data([], [])
                lbl.set_alpha(0.0)
                continue
            head.set_data([point[0]], [point[1]])
            lbl.xy = point
            lbl.set_alpha(1.0)
            place_label(lbl, point, view)

        highlight = camera.zoom_weight(t)
        marker.set_alpha(highlight)
        crossing_note.set_alpha(highlight)

    writer = FFMpegWriter(
        fps=fps,
        codec="libx264",
        bitrate=-1,
        extra_args=["-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium"],
    )
    frames = int(round(DURATION * fps))
    with writer.saving(fig, output, dpi):
        for frame in range(frames + 1):
            draw(frame / fps)
            writer.grab_frame()

    plt.close(fig)
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", default="exponential_growth.mp4", help="output .mp4 path")
    parser.add_argument("--fps", type=int, default=FPS, help="frames per second")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="headline shown above the plot")
    parser.add_argument(
        "--no-title", action="store_const", const=None, dest="title", help="render without a headline"
    )
    args = parser.parse_args(argv)

    path = render(args.output, title=args.title, fps=args.fps)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
