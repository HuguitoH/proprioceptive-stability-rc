"""Relative error of each hand turn against the size of the turn.

The error of putting the nose on a mark is the same for any turn, so its share
of the turn falls as 1/|θ|. If the scatter follows that funnel, it comes from
the marks and not from the sensor.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.ticker import NullLocator

from analysis.plotting import GREY, LIGHT, MARKERS, axis_label, figure, save


def draw(r: dict, out: Path, medium: str = "thesis") -> list[Path]:
    fig, ax = figure("half", medium)
    nominal = np.array([t["nominal_deg"] for t in r["turns"]])
    measured = np.array([t["measured_deg"] for t in r["turns"]])
    size, rel = np.abs(nominal), 100 * (measured / nominal - 1)
    e, U, tol = 100 * r["scale_error"], 100 * r["budget"]["U"], 100 * r["datasheet_tolerance"]
    two_sigma = 2 * r["sigma_deg"]

    ax.axhspan(e - U, e + U, color=LIGHT, lw=0, label=r"fitted scale error $\pm U$ (95 %)")
    ax.axhline(e, color="black")
    for s in (tol, -tol):
        ax.axhline(s, color="black", ls="--")
    x = np.geomspace(60, 1400, 200)
    ax.plot(x, 100 * two_sigma / x, color=GREY, ls=":", label=r"$\pm 2\sigma/|\theta_\mathrm{nom}|$, mark placement")
    ax.plot(x, -100 * two_sigma / x, color=GREY, ls=":")
    ccw, cw = nominal > 0, nominal < 0
    ax.plot(size[ccw], rel[ccw], ls="none", label="counter-clockwise", **MARKERS[0])
    ax.plot(size[cw], rel[cw], ls="none", label="clockwise", **MARKERS[1])

    ax.set_xscale("log")
    ax.set_xlim(60, 1400)
    ax.set_ylim(-1.5 * tol, 1.5 * tol)
    ticks = [90, 180, 360, 1080]               # quarter, half, one and three turns
    ax.set_xticks(ticks, [str(v) for v in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.text(0.98, tol, "datasheet tolerance", transform=ax.get_yaxis_transform(), ha="right", va="bottom",
            fontsize="small")
    ax.set_xlabel(axis_label(r"turn between marks, $|\theta_\mathrm{nom}|$", "deg"))
    ax.set_ylabel(axis_label(r"$\theta_\mathrm{meas}/\theta_\mathrm{nom} - 1$", "%"))
    fig.legend(loc="outside lower center", ncol=2, handlelength=1.4, columnspacing=1.0)
    return save(fig, out / "gyro_scale", medium)
