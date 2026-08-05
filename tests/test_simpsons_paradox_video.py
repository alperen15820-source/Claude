"""Tests for the Simpson's paradox animation."""

import pytest

from src import simpsons_paradox_video as video


class TestMakePoints:
    def test_builds_one_cloud_per_colour_slot(self):
        points = video.make_points()
        groups = video.by_group(points)
        assert len(groups) == len(video.SERIES)
        assert all(len(members) == video.PER_GROUP for members in groups)

    def test_is_reproducible_from_its_seed(self):
        first = video.make_points()
        assert first == video.make_points()
        assert first != video.make_points(seed=video.SEED + 1)

    def test_points_arrive_left_to_right(self):
        xs = [p.x for p in video.make_points()]
        assert xs == sorted(xs)

    def test_groups_occupy_separate_stretches_of_the_axis(self):
        # Position, not just hue, is what tells the groups apart on screen.
        spans = [
            (min(p.x for p in members), max(p.x for p in members))
            for members in video.by_group(video.make_points())
        ]
        for (_, earlier_high), (later_low, _) in zip(spans, spans[1:]):
            assert earlier_high < later_low


class TestTheParadox:
    """The whole video rests on these two facts pointing opposite ways."""

    @pytest.fixture
    def points(self):
        return video.make_points()

    def test_every_group_on_its_own_trends_upwards(self, points):
        for members in video.by_group(points):
            slope, _ = video.fit_line(members)
            assert slope > 0

    def test_all_the_points_together_trend_downwards(self, points):
        slope, _ = video.fit_line(points)
        assert slope < 0

    def test_the_reversal_is_large_enough_to_read_on_screen(self, points):
        pooled, _ = video.fit_line(points)
        weakest = min(video.fit_line(members)[0] for members in video.by_group(points))
        assert weakest > 1.0
        assert pooled < -1.0


class TestFitLine:
    def test_recovers_a_line_it_is_given(self):
        points = [video.Point(x, 3 * x - 4, 0) for x in range(5)]
        slope, intercept = video.fit_line(points)
        assert slope == pytest.approx(3.0)
        assert intercept == pytest.approx(-4.0)

    def test_is_unmoved_by_symmetric_noise(self):
        points = [video.Point(x, 2 * x + (1 if x % 2 else -1), 0) for x in range(10)]
        slope, _ = video.fit_line(points)
        assert slope == pytest.approx(2.0, abs=0.2)

    def test_needs_two_points(self):
        with pytest.raises(ValueError):
            video.fit_line([video.Point(1.0, 1.0, 0)])

    def test_rejects_a_vertical_fit(self):
        with pytest.raises(ValueError):
            video.fit_line([video.Point(2.0, 1.0, 0), video.Point(2.0, 9.0, 0)])


class TestBounds:
    def test_leaves_a_margin_around_every_point(self):
        points = video.make_points()
        view = video.bounds(points)
        assert view.x0 < min(p.x for p in points)
        assert view.x1 > max(p.x for p in points)
        assert view.y0 < min(p.y for p in points)
        assert view.y1 > max(p.y for p in points)


class TestTimeline:
    @pytest.fixture
    def timeline(self):
        return video.Timeline(len(video.make_points()))

    def test_the_cloud_is_empty_at_the_start_and_complete_by_the_end(self, timeline):
        assert timeline.point_alpha(0, 0.0) == 0.0
        for index in range(timeline.count):
            assert timeline.point_alpha(index, video.POINTS_IN_END) == pytest.approx(1.0)

    def test_points_arrive_in_order(self, timeline):
        halfway = (video.POINTS_IN_START + video.POINTS_IN_END) / 2
        alphas = [timeline.point_alpha(i, halfway) for i in range(timeline.count)]
        assert alphas == sorted(alphas, reverse=True)

    def test_a_single_point_still_fades_in(self):
        lonely = video.Timeline(1)
        assert lonely.point_alpha(0, 0.0) == 0.0
        assert lonely.point_alpha(0, video.POINTS_IN_END) == pytest.approx(1.0)

    def test_the_pooled_line_lands_before_the_colours_appear(self, timeline):
        assert timeline.pooled_progress(video.POOLED_DRAW_START) == 0.0
        assert timeline.pooled_progress(video.COLOUR_START) == pytest.approx(1.0)
        assert timeline.colour_weight(video.POOLED_DRAW_END) == 0.0

    def test_the_group_lines_come_after_the_colours(self, timeline):
        assert timeline.group_progress(0, video.COLOUR_END) == 0.0
        assert timeline.colour_weight(video.GROUP_DRAW_START) == pytest.approx(1.0)

    def test_the_group_lines_are_staggered(self, timeline):
        midway = video.GROUP_DRAW_START + video.GROUP_STAGGER
        progress = [timeline.group_progress(g, midway) for g in range(len(video.SERIES))]
        assert progress == sorted(progress, reverse=True)

    def test_everything_is_finished_with_time_left_to_hold(self, timeline):
        for group in range(len(video.SERIES)):
            assert timeline.group_progress(group, video.GROUP_DRAW_END) == pytest.approx(1.0)
        assert video.GROUP_DRAW_END < video.DURATION - 5

    def test_the_reveal_lands_in_the_second_half(self, timeline):
        # The viewer has to be sold on the wrong answer first.
        assert timeline.colour_weight(video.DURATION / 2) == 0.0

    def test_every_weight_stays_within_bounds(self, timeline):
        for step in range(int(video.DURATION * video.FPS) + 1):
            t = step / video.FPS
            assert 0.0 <= timeline.pooled_progress(t) <= 1.0
            assert 0.0 <= timeline.colour_weight(t) <= 1.0
            for group in range(len(video.SERIES)):
                assert 0.0 <= timeline.group_progress(group, t) <= 1.0
            for index in (0, timeline.count // 2, timeline.count - 1):
                assert 0.0 <= timeline.point_alpha(index, t) <= 1.0


class TestRender:
    def test_writes_a_playable_file(self, tmp_path, monkeypatch):
        pytest.importorskip("matplotlib")
        pytest.importorskip("numpy")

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
        assert video.main(["--output", str(tmp_path / "out.mp4")]) == 0
        assert "out.mp4" in capsys.readouterr().out
