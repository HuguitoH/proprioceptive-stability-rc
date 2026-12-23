"""Measurement uncertainty following the GUM (JCGM 100:2008).

Every result of the study is reported as value ± U, where U is the expanded
uncertainty at about 95 % coverage. The steps are those of the GUM:

1. Each source of uncertainty becomes a Component with a standard uncertainty u
   and its degrees of freedom. Type A components come from repeated readings
   (u = s / sqrt(n), n - 1 degrees of freedom). Type B components come from
   other knowledge, such as a tolerance or a judged bound (u = a / sqrt(3) for a
   rectangular distribution of half-width a, infinite degrees of freedom).
2. The components are combined in quadrature into u_c (GUM 5.1.2). Each u here is
   already in the units of the result, or relative, so the sensitivity
   coefficients are applied by the caller.
3. The effective degrees of freedom come from the Welch-Satterthwaite formula
   (GUM G.4.1), and the coverage factor k from the Student t distribution
   (GUM G.3). With few repetitions k is well above 2.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats

COVERAGE = 0.95


@dataclass(frozen=True)
class Component:
    name: str
    u: float                  # standard uncertainty, in the units of the result (or relative)
    dof: float = math.inf     # degrees of freedom, infinite for a Type B bound
    kind: str = "B"           # "A" or "B"


@dataclass(frozen=True)
class Budget:
    components: tuple[Component, ...]
    u_c: float                # combined standard uncertainty
    dof_eff: float            # Welch-Satterthwaite effective degrees of freedom
    k: float                  # coverage factor for COVERAGE
    U: float                  # expanded uncertainty, k * u_c


def type_a(values, name: str) -> Component:
    """Standard uncertainty of the mean of repeated readings (GUM 4.2)."""
    x = np.asarray(values, dtype=float)
    if x.size < 2:
        raise ValueError(f"{name}: a Type A evaluation needs at least two readings")
    return Component(name, float(x.std(ddof=1) / math.sqrt(x.size)), x.size - 1, "A")


def rectangular(half_width: float, name: str) -> Component:
    """Type B from a bound: the error lies within ±half_width, none more likely (GUM 4.3.7)."""
    if half_width < 0:
        raise ValueError(f"{name}: the half-width cannot be negative")
    return Component(name, half_width / math.sqrt(3), math.inf, "B")


def one_sided(bound: float, name: str) -> tuple[float, Component]:
    """Type B for a bias of known sign that lies anywhere between 0 and `bound`.

    Returns the correction to add (the middle of the interval, bound / 2) and the
    uncertainty left after it, that of a rectangle of half-width bound / 2.
    """
    return bound / 2, rectangular(bound / 2, name)


def coverage_factor(dof: float, coverage: float = COVERAGE) -> float:
    """Two-sided Student t factor. Tends to 1.96 as the degrees of freedom grow."""
    if math.isinf(dof):
        return float(stats.norm.ppf(0.5 + coverage / 2))
    return float(stats.t.ppf(0.5 + coverage / 2, dof))


def combine(components: list[Component], coverage: float = COVERAGE) -> Budget:
    """Combined and expanded uncertainty of independent components."""
    if not components:
        raise ValueError("an uncertainty budget needs at least one component")
    u_c = math.sqrt(sum(c.u ** 2 for c in components))
    finite = [c for c in components if not math.isinf(c.dof) and c.u > 0]
    if u_c == 0 or not finite:
        dof_eff = math.inf
    else:
        dof_eff = u_c ** 4 / sum(c.u ** 4 / c.dof for c in finite)
    k = coverage_factor(dof_eff, coverage)
    return Budget(tuple(components), u_c, dof_eff, k, k * u_c)
