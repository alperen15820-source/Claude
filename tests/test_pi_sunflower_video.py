"""Tests for the sunflower animation."""

import math

import pytest

from src import pi_sunflower_video as video


class TestSpiral:
    def test_places_one_seed_per_step(self):
        assert len(video.spiral(40, math.pi)) == 40

    def test_the_last_seed_sits_on_the_rim(self):
        x, y = video.spiral(60, math.pi)[-1]
        assert math.hypot(x, y) == pytest.approx(1.0)

    def test_seeds_spread_as_the_square_root_of_their_number(self):
        places = video.spiral(100, math.pi)
        for seed, (x, y) in enumerate(places, start=1):
            assert math.hypot(x, y) == pytest.approx(math.sqrt(seed / 100))

    def test_scaling_to_a_bigger_flower_pulls_the_seeds_in(self):
        small = video.spiral(50, math.pi)
        scaled = video.spiral(50, math.pi, total=200)
        for (x, y), (sx, sy) in zip(small, scaled):
            assert math.hypot(sx, sy) < math.hypot(x, y)

    def test_needs_a_seed_and_a_flower_big_enough_to_hold_it(self):
        with pytest.raises(ValueError):
            video.spiral(0, math.pi)
        with pytest.raises(ValueError):
            video.spiral(50, math.pi, total=10)


class TestTheClaim:
    """A fraction runs out of angles. Pi does not — that is the whole video."""

    def test_the_fraction_only_ever_visits_seven_angles(self):
        for count in (7, 50, 500, video.SEEDS):
            assert len(video.distinct_angles(count, video.RATIONAL)) == 7

    def test_pi_visits_a_new_angle_every_single_time(self):
        for count in (7, 50, 500, video.SEEDS):
            assert len(video.distinct_angles(count, math.pi)) == count

    def test_the_fraction_lands_back_on_an_angle_it_already_used(self):
        assert video.closest_approach(video.SEEDS, video.RATIONAL) < 1e-9

    def test_pi_never_lands_on_one_twice(self):
        # Small — pi is very nearly 355/113, so the angles crowd — but never
        # zero, and millions of times further from it than the fraction gets.
        gap = video.closest_approach(video.SEEDS, math.pi)
        assert gap > 1e-6
        assert gap > 1e6 * video.closest_approach(video.SEEDS, video.RATIONAL)

    def test_any_fraction_runs_out_of_angles_eventually(self):
        for numerator, denominator in ((22, 7), (355, 113), (3, 2), (17, 5)):
            angles = video.distinct_angles(4 * denominator, numerator / denominator)
            assert len(angles) == denominator

    def test_pi_and_the_fraction_start_out_agreeing(self):
        # The first arms look the same in both flowers; that is the setup.
        for seed in range(1, 8):
            apart = abs((seed * math.pi) % 1.0 - (seed * video.RATIONAL) % 1.0)
            around = min(apart, 1.0 - apart)  # they are angles, so 0.99 is 0.01
            assert around < 0.01


class TestGrowth:
    @pytest.fixture
    def growth(self):
        return video.Growth()

    def frames(self):
        return [step / video.FPS for step in range(int(video.DURATION * video.FPS) + 1)]

    def test_plants_the_whole_flower_and_no_more(self, growth):
        assert growth.seeds(0.0) >= 1
        assert growth.seeds(video.DURATION) == video.SEEDS

    def test_seeds_only_ever_accumulate(self, growth):
        previous = 0
        for t in self.frames():
            current = growth.seeds(t)
            assert current >= previous
            assert 1 <= current <= video.SEEDS
            previous = current

    def test_the_arms_are_readable_before_the_flower_fills_in(self, growth):
        # Pi's arms have to bend on screen, which needs the early frames slow.
        assert growth.seeds(4.0) < 120
        assert growth.seeds(video.DURATION / 2) < video.SEEDS / 3

    def test_seeds_shrink_as_the_flower_crowds(self, growth):
        assert growth.seed_pixels(2000) < growth.seed_pixels(200)

    def test_seed_size_stays_within_its_bounds(self, growth):
        for count in (1, 30, 200, 900, video.SEEDS):
            assert video.SEED_MIN_PX <= growth.seed_pixels(count) <= video.SEED_MAX_PX
            assert growth.seed_area(count) > 0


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
