import math

import numpy as np
import pytest

from analysis.turning_radius import (Circle, block_scatter, effective_wheelbase, predict, reconstruct_path,
                                     side_difference, steady_radius)


def test_steady_circle_gives_v_over_w():
    t = np.arange(0, 20, 0.01)
    speed = np.full(t.size, 0.8)
    yaw = np.full(t.size, math.degrees(0.8 / 0.875))
    radius, steady = steady_radius(t, speed, yaw)
    assert steady.sum() > 1500
    assert np.median(radius) == pytest.approx(0.875, rel=1e-3)


def test_straight_driving_is_not_steady_turning():
    t = np.arange(0, 10, 0.01)
    _, steady = steady_radius(t, np.full(t.size, 1.0), np.zeros(t.size))
    assert not steady.any()


def test_block_scatter_needs_two_blocks():
    assert block_scatter(np.ones(150))[1] == 0
    u, dof = block_scatter(np.random.default_rng(0).normal(0.87, 0.01, 1000))
    assert dof == 9 and 0 < u < 0.01


def test_prediction_spans_rear_to_front_axle():
    lock = {"delta_deg": 19.7, "radius_U": 0.026, "k": 2.07}
    p = predict(lock)
    d = math.radians(19.7)
    assert p.rear_m == pytest.approx(0.30 / math.tan(d))
    assert p.front_m == pytest.approx(0.30 / math.sin(d))
    assert p.front_m > p.rear_m and p.front_U > 0


def circle(r):
    return Circle("x", "2026-12-18", "right", 1950, 1580, 14, 0.6, 40.0, 20.0, r, 0.011, 2.0, False)


def test_effective_wheelbase_is_l_at_the_rear_and_l_over_cos_at_the_front():
    p = predict({"delta_deg": 19.7, "radius_U": 0.026, "k": 2.07})
    assert effective_wheelbase(circle(p.rear_m), p)[0] == pytest.approx(0.30)
    assert effective_wheelbase(circle(p.front_m), p)[0] == pytest.approx(0.30 / math.cos(math.radians(19.7)))


def test_reconstructed_path_is_a_circle_of_radius_v_over_w_around_the_origin():
    t = np.arange(0, 20, 0.01)
    speed = np.full(t.size, 0.8)
    yaw = np.full(t.size, math.degrees(0.8 / 0.875))
    _, steady = steady_radius(t, speed, yaw)
    path = reconstruct_path(t, speed, yaw, steady)
    r = np.hypot(path["x_m"], path["y_m"])
    assert np.median(r) == pytest.approx(0.875, rel=0.01)


def test_a_difference_smaller_than_its_uncertainty_is_not_significant():
    pred = {"delta_deg": 19.0, "rear_U": 0.026}
    a = {"log": "a", "l_ef_m": 0.308, "u_scatter": 0.004, "radius_m": 0.86, "prediction": pred}
    b = {"log": "b", "l_ef_m": 0.300, "u_scatter": 0.004, "radius_m": 0.88, "prediction": pred}
    d = side_difference(a, b)
    assert d["difference_m"] == pytest.approx(0.008)
    assert not d["significant"]
    assert side_difference({**a, "l_ef_m": 0.360}, b)["significant"]
