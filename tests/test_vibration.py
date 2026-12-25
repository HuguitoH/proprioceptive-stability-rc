import math

import numpy as np
import pytest

from analysis.vibration import (FS_HZ, StandLog, delay_ms, filter_coefficients, segment_noise, share_above,
                                tradeoff)

rng = np.random.default_rng(1)


def test_segment_noise_of_white_noise():
    x = rng.normal(0, 0.5, 3000)
    s, u, dof = segment_noise(x)
    assert s == pytest.approx(0.5, rel=0.05)
    assert 0 < u < 0.05 and dof == 29


def test_segment_noise_needs_two_blocks():
    with pytest.raises(ValueError):
        segment_noise(np.zeros(150))


def test_share_above_splits_a_slow_and_a_fast_sine():
    t = np.arange(4000) / FS_HZ
    slow = np.sin(2 * math.pi * 2 * t)
    fast = np.sin(2 * math.pi * 30 * t)
    assert share_above(slow) < 0.05
    assert share_above(fast) > 0.95
    assert share_above(slow + fast) == pytest.approx(0.5, abs=0.05)


def test_first_order_delay_at_low_frequency_is_pole_over_one_minus_pole_samples():
    # y[n] = alpha x[n] + (1 - alpha) y[n-1]: delay at DC is (1 - alpha) / alpha samples.
    # At 100 Hz this is shorter than the continuous-time 1 / (2 pi fc), since fc is a tenth of fs.
    b, a = filter_coefficients("first order", 10.0)
    pole = -a[1]
    assert delay_ms(b, a, 0.1) == pytest.approx(pole / (1 - pole) / FS_HZ * 1000, rel=0.01)


def test_lower_cutoff_leaves_less_noise_and_more_delay():
    on = rng.normal(0, 0.6, 3000)
    points = [p for p in tradeoff([StandLog("x", 1600, 40.0, on, on)]) if p.kind == "first order"]
    noise = [p.noise_dps for p in sorted(points, key=lambda p: p.cutoff_hz)]
    delay = [p.delay_ms for p in sorted(points, key=lambda p: p.cutoff_hz)]
    assert noise == sorted(noise) and delay == sorted(delay, reverse=True)


def test_unknown_filter_is_an_error():
    with pytest.raises(ValueError):
        filter_coefficients("chebyshev", 10.0)
