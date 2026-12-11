import numpy as np

from analysis.allan_deviation import allan_deviation, cluster_sizes, noise_parameters

PERIOD_S = 0.01


def white_noise(sigma: float, samples: int, seed: int = 1) -> np.ndarray:
    return np.random.default_rng(seed).normal(0.0, sigma, samples)


def test_white_noise_follows_minus_half_slope():
    # For white rate noise, sigma(tau) = sigma_sample x sqrt(tau0 / tau).
    sigma = 0.04
    taus, deviations = allan_deviation(white_noise(sigma, 200_000), PERIOD_S)
    expected = sigma * np.sqrt(PERIOD_S / taus)
    reliable = taus <= 10.0
    assert np.allclose(deviations[reliable], expected[reliable], rtol=0.1)


def test_angle_random_walk_read_at_one_second():
    sigma = 0.04
    taus, deviations = allan_deviation(white_noise(sigma, 200_000), PERIOD_S)
    arw = noise_parameters(taus, deviations).angle_random_walk_deg_per_sqrt_h
    assert abs(arw - sigma * np.sqrt(PERIOD_S) * 60) < 0.02


def test_constant_bias_has_no_allan_deviation():
    taus, deviations = allan_deviation(np.full(10_000, 0.8), PERIOD_S)
    assert np.allclose(deviations, 0.0, atol=1e-9)


def test_cluster_sizes_leave_enough_clusters():
    sizes = cluster_sizes(100_000)
    assert sizes[0] == 1
    assert sizes[-1] <= 100_000 // 9
    assert np.all(np.diff(sizes) > 0)
