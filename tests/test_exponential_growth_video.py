"""Tests for the exponential-vs-polynomial animation."""

import math

import pytest

from src import exponential_growth_video as video


class TestFindCrossing:
    def test_lands_between_the_last_sign_change(self):
        crossing = video.find_crossing()
        assert video.exponential(crossing - 0.01) < video.quadratic(crossing - 0.01)
        assert video.exponential(crossing + 0.01) > video.quadratic(crossing + 0.01)

    def test_curves_are_equal_at_the_crossing(self):
        crossing = video.find_crossing()
        assert video.quadratic(crossing) == pytest.approx(video.exponential(crossing), rel=1e-6)

    def test_rejects_a_bracket_that_does_not_contain_the_crossing(self):
        with pytest.raises(ValueError):
            video.find_crossing(low=200.0, high=400.0)
        with pytest.raises(ValueError):
            video.find_crossing(low=10.0, high=20.0)


class TestSmoothstep:
    def test_clamps_outside_the_edges(self):
        assert video.smoothstep(2.0, 4.0, 1.0) == 0.0
        assert video.smoothstep(2.0, 4.0, 9.0) == 1.0

    def test_is_symmetric_around_the_midpoint(self):
        assert video.smoothstep(0.0, 1.0, 0.5) == pytest.approx(0.5)
        assert video.smoothstep(0.0, 1.0, 0.25) == pytest.approx(
            1 - video.smoothstep(0.0, 1.0, 0.75)
        )

    def test_degenerate_edges_behave_like_a_step(self):
        assert video.smoothstep(3.0, 3.0, 2.9) == 0.0
        assert video.smoothstep(3.0, 3.0, 3.1) == 1.0


class TestMonotoneSpline:
    def test_passes_through_every_keyframe(self):
        spline = video.MonotoneSpline(video.X_KEYFRAMES)
        for t, value in video.X_KEYFRAMES:
            assert spline(t) == pytest.approx(value)

    def test_is_monotone_and_never_overshoots(self):
        spline = video.MonotoneSpline(video.X_KEYFRAMES)
        previous = spline(0.0)
        for step in range(1, 601):
            current = spline(step * 0.05)
            assert current >= previous - 1e-9
            previous = current
        assert previous <= video.X_KEYFRAMES[-1][1] + 1e-9

    def test_holds_the_end_values_outside_the_range(self):
        spline = video.MonotoneSpline(video.X_KEYFRAMES)
        assert spline(-5.0) == video.X_KEYFRAMES[0][1]
        assert spline(999.0) == video.X_KEYFRAMES[-1][1]

    def test_requires_two_keyframes(self):
        with pytest.raises(ValueError):
            video.MonotoneSpline([(0.0, 1.0)])

    def test_flat_segments_stay_flat(self):
        spline = video.MonotoneSpline([(0.0, 5.0), (1.0, 5.0), (2.0, 9.0)])
        assert spline(0.5) == pytest.approx(5.0)


class TestCamera:
    @pytest.fixture
    def camera(self):
        return video.Camera(video.find_crossing())

    def test_zoom_weight_rises_holds_and_falls(self, camera):
        assert camera.zoom_weight(0.0) == 0.0
        assert camera.zoom_weight(video.ZOOM_IN_END) == pytest.approx(1.0)
        assert camera.zoom_weight(video.ZOOM_OUT_START) == pytest.approx(1.0)
        assert camera.zoom_weight(video.DURATION) == pytest.approx(0.0)

    def test_zoom_weight_stays_within_bounds(self, camera):
        for step in range(int(video.DURATION * 30) + 1):
            assert 0.0 <= camera.zoom_weight(step / 30) <= 1.0

    def test_wide_view_leaves_headroom_above_both_curves(self, camera):
        view = camera.wide_view(12.0)
        tallest = max(video.quadratic(view.x1), video.exponential(view.x1))
        assert view.y1 > tallest
        assert view.y0 < 0

    def test_view_is_the_wide_shot_before_the_zoom(self, camera):
        assert camera.view(5.0) == camera.wide_view(5.0)

    def test_view_is_the_close_up_at_full_zoom(self, camera):
        view = camera.view(video.ZOOM_OUT_START)
        close = camera.zoom_view()
        assert view.x0 == pytest.approx(close.x0)
        assert view.x1 == pytest.approx(close.x1)
        assert view.y1 == pytest.approx(close.y1)

    def test_close_up_contains_the_crossing(self, camera):
        close = camera.zoom_view()
        assert close.x0 < camera.crossing < close.x1
        assert close.y0 < video.quadratic(camera.crossing) < close.y1

    def test_view_never_jumps_between_frames(self, camera):
        previous = camera.view(0.0)
        for frame in range(1, int(video.DURATION * video.FPS) + 1):
            current = camera.view(frame / video.FPS)
            span = previous.y1 - previous.y0
            assert abs(current.x1 - previous.x1) < 2.0
            assert abs(math.log(current.y1) - math.log(previous.y1)) < 0.12
            assert span > 0
            previous = current

    def test_drawn_x_reaches_the_final_keyframe(self, camera):
        assert camera.drawn_x(video.DURATION) == pytest.approx(video.X_KEYFRAMES[-1][1])


class TestCompact:
    @pytest.mark.parametrize(
        "value, expected",
        [
            (0, "0"),
            (7.5, "7.5"),
            (40, "40"),
            (1000, "1K"),
            (7500, "7.5K"),
            (160_000, "160K"),
            (1_200_000, "1.2M"),
            (-2500, "-2.5K"),
        ],
    )
    def test_formats_axis_ticks(self, value, expected):
        assert video.compact(value) == expected


class TestRender:
    def test_writes_a_playable_file(self, tmp_path, monkeypatch):
        pytest.importorskip("matplotlib")
        pytest.importorskip("numpy")

        # A full render is 30 seconds of video; a two-frame stub exercises the
        # same drawing code in a fraction of the time.
        monkeypatch.setattr(video, "DURATION", 1.0)
        output = tmp_path / "stub.mp4"

        try:
            video.render(str(output), fps=1)
        except FileNotFoundError:  # pragma: no cover - no ffmpeg on this machine
            pytest.skip("ffmpeg is not available")

        assert output.exists()
        assert output.stat().st_size > 0

    def test_main_reports_the_output_path(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(video, "render", lambda output, **kwargs: output)
        assert video.main(["--output", str(tmp_path / "out.mp4"), "--no-title"]) == 0
        assert "out.mp4" in capsys.readouterr().out
