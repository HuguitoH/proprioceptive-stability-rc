import math

import pytest

from analysis.uncertainty import Component, combine, coverage_factor, one_sided, rectangular, type_a


def test_type_a_is_the_standard_deviation_of_the_mean():
    c = type_a([192, 195, 198, 195], "count")
    assert c.u == pytest.approx(math.sqrt(6) / 2)
    assert c.dof == 3 and c.kind == "A"


def test_type_a_needs_two_readings():
    with pytest.raises(ValueError):
        type_a([195], "count")


def test_rectangular_divides_the_half_width_by_root_three():
    assert rectangular(3.0, "x").u == pytest.approx(math.sqrt(3))
    assert math.isinf(rectangular(1.0, "x").dof)


def test_one_sided_bias_is_corrected_by_half_and_keeps_half_as_a_rectangle():
    correction, c = one_sided(0.004, "path")
    assert correction == pytest.approx(0.002)
    assert c.u == pytest.approx(0.002 / math.sqrt(3))


def test_coverage_factor_follows_student_t():
    assert coverage_factor(3) == pytest.approx(3.182, abs=1e-3)
    assert coverage_factor(math.inf) == pytest.approx(1.960, abs=1e-3)


def test_components_add_in_quadrature():
    b = combine([Component("a", 3.0), Component("b", 4.0)])
    assert b.u_c == pytest.approx(5.0)
    assert b.k == pytest.approx(1.96, abs=1e-2)


def test_welch_satterthwaite_with_one_type_a_component():
    # A Type A component with 3 dof that dominates keeps about 3 effective dof
    b = combine([Component("a", 1.0, 3, "A"), Component("b", 0.1)])
    expected = (1.0 ** 2 + 0.1 ** 2) ** 2 / (1.0 ** 4 / 3)
    assert b.dof_eff == pytest.approx(expected)
    assert b.U == pytest.approx(b.k * b.u_c)


def test_an_empty_budget_is_an_error():
    with pytest.raises(ValueError):
        combine([])
