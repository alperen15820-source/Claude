"""Render a vertical (Reel-format) animation of Simpson's paradox.

A cloud of points appears, a line is fitted through all of it, and the trend is
clearly downward. Then the points are coloured by the group they belong to and
each group gets its own line — and every one of them goes up. Nothing moves and
no point is added or removed; only the grouping changes, and the conclusion
reverses with it.

Run it with::

    python -m src.simpsons_paradox_video --output simpsons_paradox.mp4

The data and timing helpers below use nothing but the standard library, so they
can be tested without matplotlib installed.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

from .video_common import (
    BACKGROUND,
    FOREGROUND,
    FPS,
    MUTED,
    SERIES,
    View,
    locate_ffmpeg,
    new_canvas,
    smoothstep,
    writer_for,
)

__all__ = ["render", "main", "make_points", "fit_line", "Timeline"]

# --- The data --------------------------------------------------------------

SEED = 7
PER_GROUP = 22

# Each group sits further right and lower than the last, which is what drags the
# pooled line down; inside a group the relationship runs the other way.
GROUP_STEP_X = 9.0
GROUP_STEP_Y = -16.0
FIRST_CENTRE = (6.0, 62.0)
WITHIN_SLOPE = 1.5
X_SPREAD = 3.2  # half-width of a group's cloud
Y_NOISE = 3.5  # standard deviation of the vertical scatter

# --- Timing (seconds) ------------------------------------------------------

DURATION = 30.0

POINTS_IN_START, POINTS_IN_END = 0.4, 4.6  # the cloud arrives, left to right
POINT_FADE = 0.5  # how long a single point takes to appear
POOLED_DRAW_START, POOLED_DRAW_END = 6.5, 10.0  # the misleading line is fitted
COLOUR_START, COLOUR_END = 15.5, 18.0  # the grouping is revealed
GROUP_DRAW_START, GROUP_DRAW_END = 18.5, 23.5  # each group's own line
GROUP_STAGGER = 1.4  # delay between one group's line and the next

# --- Layout ----------------------------------------------------------------

PLOT_BOX = (0.15, 0.12, 0.73, 0.78)
PLOT_BOX_WITH_TITLE = (0.15, 0.16, 0.73, 0.62)
MARGIN = 0.08  # empty space around the cloud, as a fraction of its span

NEUTRAL = MUTED  # the colour points wear before the grouping is revealed
POOLED_COLOR = FOREGROUND


# --- Data ------------------------------------------------------------------


@dataclass(frozen=True)
class Point:
    x: float
    y: float
    group: int


def make_points(seed: int = SEED, per_group: int = PER_GROUP) -> list[Point]:
    """Build the scatter: rising groups arranged along a falling line.

    Seeded, so the same clip is produced on every machine and every run.
    """
    rng = random.Random(seed)
    points = []
    for group in range(len(SERIES)):
        centre_x = FIRST_CENTRE[0] + GROUP_STEP_X * group
        centre_y = FIRST_CENTRE[1] + GROUP_STEP_Y * group
        for _ in range(per_group):
            x = centre_x + rng.uniform(-X_SPREAD, X_SPREAD)
            y = centre_y + WITHIN_SLOPE * (x - centre_x) + rng.gauss(0, Y_NOISE)
            points.append(Point(x, y, group))
    points.sort(key=lambda p: p.x)
    return points


def fit_line(points) -> tuple[float, float]:
    """Least-squares slope and intercept for ``points``."""
    points = list(points)
    if len(points) < 2:
        raise ValueError("need at least two points to fit a line")

    n = len(points)
    mean_x = sum(p.x for p in points) / n
    mean_y = sum(p.y for p in points) / n
    variance = sum((p.x - mean_x) ** 2 for p in points)
    if variance == 0:
        raise ValueError("points share a single x; the fit is vertical")

    slope = sum((p.x - mean_x) * (p.y - mean_y) for p in points) / variance
    return slope, mean_y - slope * mean_x


def by_group(points) -> list[list[Point]]:
    """The points split into their groups, in group order."""
    groups = [[] for _ in SERIES]
    for point in points:
        groups[point.group].append(point)
    return groups


def bounds(points) -> View:
    """The plot rectangle: the cloud plus a margin on every side."""
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    pad_x = MARGIN * (max(xs) - min(xs))
    pad_y = MARGIN * (max(ys) - min(ys))
    return View(min(xs) - pad_x, max(xs) + pad_x, min(ys) - pad_y, max(ys) + pad_y)


# --- Timing ----------------------------------------------------------------


class Timeline:
    """Turns a timestamp into the state of every element on screen."""

    def __init__(self, count: int):
        self.count = count

    def point_alpha(self, index: int, t: float) -> float:
        """How far point ``index`` has faded in, sweeping left to right."""
        if self.count < 2:
            start = POINTS_IN_START
        else:
            span = POINTS_IN_END - POINT_FADE - POINTS_IN_START
            start = POINTS_IN_START + span * index / (self.count - 1)
        return smoothstep(start, start + POINT_FADE, t)

    def pooled_progress(self, t: float) -> float:
        """How much of the all-points line has been drawn."""
        return smoothstep(POOLED_DRAW_START, POOLED_DRAW_END, t)

    def colour_weight(self, t: float) -> float:
        """How far the points have turned from neutral to their group colour."""
        return smoothstep(COLOUR_START, COLOUR_END, t)

    def group_progress(self, group: int, t: float) -> float:
        """How much of one group's own line has been drawn."""
        start = GROUP_DRAW_START + GROUP_STAGGER * group
        span = (GROUP_DRAW_END - GROUP_STAGGER * (len(SERIES) - 1)) - GROUP_DRAW_START
        return smoothstep(start, start + span, t)


# --- Rendering -------------------------------------------------------------


def render(output: str, *, title: str | None = None, fps: int = FPS, dpi: int = 100) -> str:
    """Render the animation to ``output`` (an .mp4 path) and return that path."""
    import matplotlib

    matplotlib.use("Agg")
    locate_ffmpeg(matplotlib)

    import numpy as np
    from matplotlib import pyplot as plt
    from matplotlib.colors import to_rgb

    points = make_points()
    groups = by_group(points)
    view = bounds(points)
    timeline = Timeline(len(points))

    fig, ax = new_canvas(plt, PLOT_BOX_WITH_TITLE if title else PLOT_BOX, dpi=dpi, title=title)
    ax.set_xlim(view.x0, view.x1)
    ax.set_ylim(view.y0, view.y1)

    xs = np.array([p.x for p in points])
    ys = np.array([p.y for p in points])
    neutral = np.array(to_rgb(NEUTRAL))
    # Identity is carried by position as much as by hue here: the groups occupy
    # separate stretches of the x axis, so the colours label clusters the eye has
    # already separated rather than being the only thing telling them apart.
    group_rgb = np.array([to_rgb(SERIES[p.group]) for p in points])

    # A ring of background colour keeps overlapping marks readable.
    cloud = ax.scatter(
        xs,
        ys,
        s=230,
        linewidths=2,
        edgecolors=BACKGROUND,
        zorder=3,
    )

    def trend(color, width, zorder):
        return ax.plot(
            [], [], color=color, linewidth=width, solid_capstyle="round", zorder=zorder
        )[0]

    pooled_line = trend(POOLED_COLOR, 6.0, 5)
    group_lines = [trend(SERIES[g], 5.0, 4) for g in range(len(SERIES))]

    def segment(line, members, slope, intercept, progress):
        """Draw a fitted line across ``members``, revealed left to right."""
        if progress <= 0:
            line.set_data([], [])
            return
        low = min(p.x for p in members)
        high = max(p.x for p in members)
        end = low + (high - low) * progress
        edge = np.array([low, end])
        line.set_data(edge, slope * edge + intercept)

    pooled_fit = fit_line(points)
    group_fits = [fit_line(members) for members in groups]

    def draw(t):
        alphas = np.array([timeline.point_alpha(i, t) for i in range(len(points))])
        weight = timeline.colour_weight(t)
        colours = neutral + (group_rgb - neutral) * weight
        cloud.set_facecolors(np.column_stack([colours, alphas]))
        cloud.set_edgecolors(np.column_stack([np.tile(to_rgb(BACKGROUND), (len(points), 1)), alphas]))

        segment(pooled_line, points, *pooled_fit, timeline.pooled_progress(t))
        for group, (line, members, fit) in enumerate(zip(group_lines, groups, group_fits)):
            segment(line, members, *fit, timeline.group_progress(group, t))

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
    parser.add_argument("--output", default="simpsons_paradox.mp4", help="output .mp4 path")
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
