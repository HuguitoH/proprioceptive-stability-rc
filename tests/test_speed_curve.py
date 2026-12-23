import math

import numpy as np
import pytest

from analysis.speed_curve import (SpeedRun, battery_rel_u, fit_linear, per_pulse, window_mean, zone)


def run(pulse, v, order=1, rising=False, battery=8.0):
    return SpeedRun(f"log_{pulse}_{order}.csv", pulse, order, 5.0, v, rising, battery)


def line(p, a=0.042, p0=1549.0):
    return a * (p - p0)


def test_zones_follow_the_exploration():
    assert [zone(p) for p in (1560, 1565, 1575, 1580, 1600, 1610)] == [
        "dead", "transition", "transition", "linear", "linear", "above"]


def test_window_mean_takes_the_last_window_before_the_row():
    t = np.arange(0, 2_000_000, 10_000)
    speed = np.where(t < 1_000_000, 1.0, 2.0)
    assert window_mean(t, speed, len(t) - 1) == pytest.approx(2.0)
    assert window_mean(t, speed, len(t) - 1, 1_000_000) == pytest.approx(1.0)


def test_the_fit_recovers_a_known_line():
    runs = [run(p, line(p) + e, order=i + 1) for p in (1580, 1585, 1590, 1595, 1600)
            for i, e in enumerate((-0.01, 0.0, 0.01))]
    fit = fit_linear(runs, encoder_rel_u=0.0064, battery_rel_u=0.01)
    assert fit.slope == pytest.approx(0.042, rel=1e-6)
    assert fit.p0_us == pytest.approx(1549.0, abs=1e-3)
    assert fit.dof == 13 and fit.slope_U > 0 and fit.p0_U > 0


def test_runs_still_accelerating_stay_out_of_the_fit():
    runs = [run(p, line(p), order=i) for p in (1580, 1590, 1600) for i in (1, 2)]
    runs.append(run(1600, 5.0, order=3, rising=True))
    assert fit_linear(runs, 0.0, 0.0).slope == pytest.approx(0.042)


def test_a_pulse_where_every_run_is_rising_is_a_lower_bound():
    pulses = per_pulse([run(1610, 2.3, i, rising=True) for i in (1, 2, 3)], 0.006, 0.01)
    assert pulses[0].lower_bound and pulses[0].mean_mps == pytest.approx(2.3)
    assert pulses[0].U_mps is None


def test_one_rising_run_is_left_out_of_the_mean_and_counted():
    pulses = per_pulse([run(1595, 1.9, 1), run(1595, 1.92, 2), run(1595, 2.5, 3, rising=True)], 0.006, 0.01)
    p = pulses[0]
    assert not p.lower_bound and p.n == 2 and p.excluded == 1
    assert p.mean_mps == pytest.approx(1.91)


def test_battery_uncertainty_is_a_rectangle_over_the_half_range():
    runs = [run(1580, 1.2, battery=v) for v in (8.0, 8.2)]
    assert battery_rel_u(runs) == pytest.approx((0.2 / 16.2) / math.sqrt(3))


def test_the_fit_needs_three_steady_runs():
    with pytest.raises(ValueError):
        fit_linear([run(1580, 1.3), run(1590, 1.7)], 0.0, 0.0)
