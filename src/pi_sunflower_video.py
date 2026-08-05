"""Render a vertical (Reel-format) animation of pi refusing to be a fraction.

Two sunflowers grow side by side. Each seed is placed a fixed turn further round
than the last: 22/7 of a turn in the first, pi turns in the second. They start
identical — seven clean arms, because pi really is close to 22/7. Then they part
company. The fraction's arms are rigid and stay seven forever, because after
seven seeds the angle comes back to exactly where it began. Pi's angle never
comes back, so its arms bend, break up, and reorganise into finer ones, which
break up in turn.

Run it with::

    python -m src.pi_sunflower_video --output pi_sunflower.mp4

The geometry and timing helpers below use nothing but the standard library, so
they can be tested without matplotlib installed.
"""

from __future__ import annotations

import argparse
import math

from .video_common import (
    BACKGROUND,
    FPS,
    SERIES,
    MonotoneSpline,
    locate_ffmpeg,
    new_figure,
    writer_for,
)

__all__ = ["render", "main", "spiral", "distinct_angles", "Growth"]

# --- The two sunflowers ----------------------------------------------------

RATIONAL = 22 / 7  # the fraction everybody is taught
SEEDS = 2500  # how many seeds each flower ends up with

RATIONAL_LABEL = r"$\frac{22}{7}$"
PI_LABEL = r"$\pi$"
RATIONAL_COLOR, PI_COLOR = SERIES[0], SERIES[1]

# --- Timing ----------------------------------------------------------------

DURATION = 30.0  # seconds

# (time in seconds, seeds placed). Slow at first, so the seven arms both flowers
# start with are unmistakable before pi's begin to bend.
SEED_KEYFRAMES = (
    (0.0, 3.0),
    (3.0, 60.0),
    (8.0, 180.0),
    (14.0, 500.0),
    (20.0, 1100.0),
    (26.0, 1900.0),
    (30.0, 2500.0),
)

# --- Layout ----------------------------------------------------------------

# Two squares stacked in the frame, each holding one flower.
TOP_BOX = (0.113, 0.525, 0.774, 0.435)
BOTTOM_BOX = (0.113, 0.045, 0.774, 0.435)
PANEL_PIXELS = 836  # roughly the side of a panel, for sizing the seeds

# A seed is drawn at a fraction of the gap to its neighbours, so the flower
# stays legible whether it holds sixty seeds or two thousand.
SEED_SHARE = 0.38
SEED_MIN_PX, SEED_MAX_PX = 6.0, 26.0


# --- Geometry --------------------------------------------------------------


def spiral(count: int, turn: float, total: int | None = None):
    """Seed positions for ``count`` seeds placed ``turn`` of a turn apart.

    The radius grows as the square root of the seed number, which is what keeps
    the seeds evenly spread instead of piling up at the rim. ``total`` scales
    the flower so it fills the same disc no matter how many seeds are in it.
    """
    if count < 1:
        raise ValueError("need at least one seed")
    total = count if total is None else total
    if total < count:
        raise ValueError("cannot scale a flower to fewer seeds than it has")

    places = []
    for seed in range(1, count + 1):
        angle = 2 * math.pi * seed * turn
        radius = math.sqrt(seed / total)
        places.append((radius * math.cos(angle), radius * math.sin(angle)))
    return places


def distinct_angles(count: int, turn: float, tolerance: float = 1e-9) -> list[float]:
    """The separate angles ``turn`` visits in ``count`` steps.

    A fraction p/q comes back to where it started every q steps, so it only ever
    visits q angles however long you run it. An irrational turn never repeats,
    so this list keeps growing with ``count`` — which is the whole difference
    between the two flowers.

    Angles closer together than ``tolerance`` count as one: a fraction like 22/7
    cannot be held exactly in binary, so its repeats drift by a hair instead of
    landing on the same number twice.
    """
    seen = sorted((seed * turn) % 1.0 for seed in range(1, count + 1))

    groups = [[seen[0]]]
    for angle in seen[1:]:
        if angle - groups[-1][-1] <= tolerance:
            groups[-1].append(angle)
        else:
            groups.append([angle])

    # A turn of one is a turn of none, so the two ends of the list may meet.
    if len(groups) > 1 and (1.0 - groups[-1][-1]) + groups[0][0] <= tolerance:
        groups.pop()
    return [group[0] for group in groups]


def closest_approach(count: int, turn: float) -> float:
    """The smallest gap between any two of the angles ``turn`` visits.

    Zero means the turn has come back to an angle it already used.
    """
    seen = sorted((seed * turn) % 1.0 for seed in range(1, count + 1))
    gaps = [b - a for a, b in zip(seen, seen[1:])]
    gaps.append(1.0 - seen[-1] + seen[0])  # the gap that wraps round
    return min(gaps)


# --- Timing ----------------------------------------------------------------


class Growth:
    """Turns a timestamp into how much of each flower has been planted."""

    def __init__(self):
        self._seeds = MonotoneSpline(SEED_KEYFRAMES)

    def seeds(self, t: float) -> int:
        return max(1, min(SEEDS, int(round(self._seeds(t)))))

    def seed_pixels(self, count: int) -> float:
        """Seed diameter in pixels, from how far apart the seeds are."""
        spacing = PANEL_PIXELS / math.sqrt(count)
        return min(SEED_MAX_PX, max(SEED_MIN_PX, SEED_SHARE * spacing))

    def seed_area(self, count: int, dpi: int = 100) -> float:
        """The same size in the points-squared matplotlib wants."""
        return (self.seed_pixels(count) * 72 / dpi) ** 2


# --- Rendering -------------------------------------------------------------


def render(output: str, *, title: str | None = None, fps: int = FPS, dpi: int = 100) -> str:
    """Render the animation to ``output`` (an .mp4 path) and return that path."""
    import matplotlib

    matplotlib.use("Agg")
    locate_ffmpeg(matplotlib)

    import numpy as np
    from matplotlib import pyplot as plt

    growth = Growth()
    # These are figures, not charts: no axes, no grid, nothing but the seeds.
    fig = new_figure(plt, dpi=dpi, title=title)

    seeds = np.arange(1, SEEDS + 1)
    flowers = []
    for box, turn, color, label in (
        (TOP_BOX, RATIONAL, RATIONAL_COLOR, RATIONAL_LABEL),
        (BOTTOM_BOX, math.pi, PI_COLOR, PI_LABEL),
    ):
        ax = fig.add_axes(box)
        ax.set_facecolor(BACKGROUND)
        ax.set_xlim(-1.08, 1.08)
        ax.set_ylim(-1.08, 1.08)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.text(
            0.01,
            0.99,
            label,
            transform=ax.transAxes,
            color=color,
            fontsize=52,
            ha="left",
            va="top",
        )

        angles = 2 * math.pi * seeds * turn
        cloud = ax.scatter([], [], color=color, linewidths=0, zorder=3)
        flowers.append((cloud, np.cos(angles), np.sin(angles)))

    def draw(t):
        count = growth.seeds(t)
        radius = np.sqrt(seeds[:count] / count)
        area = growth.seed_area(count, dpi)
        for cloud, cosines, sines in flowers:
            cloud.set_offsets(
                np.column_stack([radius * cosines[:count], radius * sines[:count]])
            )
            cloud.set_sizes(np.full(count, area))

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
    parser.add_argument("--output", default="pi_sunflower.mp4", help="output .mp4 path")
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
