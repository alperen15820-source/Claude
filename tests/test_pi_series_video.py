"""Tests for the pi series animation."""

import math

import pytest

from src import pi_series_video as video


class TestSeries:
    def test_both_head_for_pi(self):
        assert video.leibniz()[-1] == pytest.approx(math.pi, abs=0.01)
        assert video.nilakantha()[-1] == pytest.approx(math.pi, abs=1e-6)

    def test_the_famous_one_straddles_pi_forever(self):
        sums = video.leibniz()
        for above, below in zip(sums, sums[1:]):
            assert above > math.pi > below or above < math.pi < below

    def test_the_famous_one_is_still_wrong_in_the_third_decimal(self):
        # The whole video rests on this: 120 terms buys barely two digits.
        assert abs(video.leibniz()[-1] - math.pi) > 0.005

    def test_the_other_one_is_orders_of_magnitude_better(self):
        slow = video.leibniz()
        fast = video.nilakantha()
        for n in (5, 20, 60, video.TERMS):
            slow_error = abs(slow[n - 1] - math.pi)
            fast_error = abs(fast[n - 1] - math.pi)
            assert fast_error < slow_error / 100

    def test_they_return_one_value_per_term(self):
        assert len(video.leibniz(9)) == 9
        assert len(video.nilakantha(9)) == 9

    def test_they_need_a_term_to_sum(self):
        with pytest.raises(ValueError):
            video.leibniz(0)
        with pytest.raises(ValueError):
            video.nilakantha(0)


class TestEnvelope:
    def test_bounds_the_error_of_every_partial_sum(self):
        # The camera is framed with this, so it has to hold for the real data.
        sums = video.leibniz()
        for n, value in enumerate(sums, start=1):
            assert abs(value - math.pi) <= video.envelope(n)

    def test_is_positive_and_shrinking(self):
        previous = video.envelope(1)
        for n in range(2, video.TERMS + 1):
            current = video.envelope(n)
            assert 0 < current < previous
            previous = current

    def test_holds_flat_below_the_first_term(self):
        assert video.envelope(0.4) == video.envelope(1.0)


class TestSample:
    def test_returns_the_endpoints_outside_the_range(self):
        sums = video.leibniz(5)
        assert video.sample(sums, 0.5) == sums[0]
        assert video.sample(sums, 99) == sums[-1]

    def test_walks_the_line_between_two_terms(self):
        sums = video.leibniz(5)
        assert video.sample(sums, 2.0) == pytest.approx(sums[1])
        assert video.sample(sums, 2.5) == pytest.approx((sums[1] + sums[2]) / 2)


class TestCamera:
    @pytest.fixture
    def camera(self):
        return video.Camera()

    def frames(self):
        return [step / video.FPS for step in range(int(video.DURATION * video.FPS) + 1)]

    def test_draws_every_term_and_no_more(self, camera):
        assert camera.drawn_terms(0.0) == pytest.approx(1.0)
        assert camera.drawn_terms(video.DURATION) == pytest.approx(video.TERMS)

    def test_terms_only_ever_accumulate(self, camera):
        previous = 0.0
        for t in self.frames():
            current = camera.drawn_terms(t)
            assert current >= previous - 1e-9
            previous = current

    def test_the_window_grows_then_settles(self, camera):
        assert camera.window(0.0) == video.MIN_WINDOW_TERMS
        assert camera.window(video.DURATION) == video.WINDOW_TERMS
        for t in self.frames():
            assert video.MIN_WINDOW_TERMS <= camera.window(t) <= video.WINDOW_TERMS

    def test_the_view_is_always_centred_on_pi(self, camera):
        for t in self.frames():
            view = camera.view(t)
            assert (view.y0 + view.y1) / 2 == pytest.approx(math.pi)

    def test_the_tip_sits_where_it_was_asked_to(self, camera):
        for t in (6.0, 15.0, video.DURATION):
            view = camera.view(t)
            across = (camera.drawn_terms(t) - view.x0) / (view.x1 - view.x0)
            assert across == pytest.approx(video.TIP_X)

    def test_the_origin_stays_in_shot_until_it_is_pushed_out(self, camera):
        assert camera.view(0.0).x0 == 0.0

    def test_no_tooth_is_ever_clipped(self, camera):
        """Every drawn term that is on screen has to fit inside the frame."""
        sums = video.leibniz()
        for t in self.frames():
            view = camera.view(t)
            drawn = camera.drawn_terms(t)
            first = max(1, math.ceil(view.x0))
            for n in range(first, int(drawn) + 1):
                assert view.y0 <= sums[n - 1] <= view.y1

    def test_the_zigzag_keeps_filling_the_frame(self, camera):
        """The zoom has to track the error, or the joke dies on screen."""
        sums = video.leibniz()
        for t in (8.0, 16.0, 24.0, video.DURATION):
            view = camera.view(t)
            drawn = camera.drawn_terms(t)
            first = max(1, math.ceil(view.x0))
            tallest = max(
                abs(sums[n - 1] - math.pi) for n in range(first, int(drawn) + 1)
            )
            assert 0.4 < tallest / (view.y1 - math.pi) < 1.0

    def test_the_zoom_is_deep_and_never_lurches(self, camera):
        assert camera.half_height(0.0) / camera.half_height(video.DURATION) > 50
        previous = camera.view(0.0)
        for t in self.frames()[1:]:
            current = camera.view(t)
            assert abs(current.x1 - previous.x1) < 1.5
            assert abs(math.log(current.y1 - math.pi) - math.log(previous.y1 - math.pi)) < 0.1
            previous = current


class TestFineTicks:
    @pytest.mark.parametrize(
        "span, expected",
        [(2.0, "3.1"), (0.3, "3.14"), (0.03, "3.142"), (0.003, "3.1416")],
    )
    def test_shows_the_decimals_the_zoom_deserves(self, span, expected):
        ticks = video.FineTicks()
        ticks.span = span
        assert ticks(math.pi) == expected

    def test_never_drops_to_whole_numbers(self):
        ticks = video.FineTicks()
        ticks.span = 400.0
        assert ticks(math.pi) == "3.1"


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
