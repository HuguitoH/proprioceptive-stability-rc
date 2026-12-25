"""Steering map: wheel angle against the servo pulse for both wheels and both sweep directions, and its hysteresis."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from analysis.plotting import GREY, INK, LIGHT, MARKERS, NAVY, ORANGE, axis_label, figure, save

WHEEL_STYLE = {"right": (INK, MARKERS[1], MARKERS[0]), "left": (GREY, MARKERS[3], MARKERS[2])}


def draw(r: dict, out: Path, medium: str = "thesis") -> list[Path]:
    if medium == "thesis":
        return _map(r, out) + _hysteresis(r, out)
    return _poster(r, out)


def _map(r: dict, out: Path) -> list[Path]:
    fig, ax = figure("half")
    for wheel, (colour, filled, hollow) in WHEEL_STYLE.items():
        w = r["wheels"][wheel]
        ax.fill_between(w["pulses"], w["falling"], w["rising"], color=LIGHT, alpha=0.6, lw=0)
        ax.plot(w["pulses"], w["rising"], ls="-", lw=0.7, label=f"{wheel} wheel, from 999 µs",
                **{**filled, "color": colour, "mec": colour, "mfc": colour})
        ax.plot(w["pulses"], w["falling"], ls="--", lw=0.7, label=f"{wheel} wheel, from 1950 µs",
                **{**hollow, "color": colour, "mec": colour})
    ax.axhline(0, color=INK, lw=0.4)
    ax.axvline(r["straight_ahead_us"], color=INK, lw=0.4, ls=":")
    ax.text(r["straight_ahead_us"] + 12, -21, "straight\nahead", fontsize="x-small")
    ax.set_xlabel(axis_label("servo pulse", "µs"))
    ax.set_ylabel(axis_label("wheel angle, left positive", "°"))
    ax.minorticks_on()
    fig.legend(loc="outside lower center", ncol=2, handlelength=1.6, columnspacing=1.0)
    return save(fig, out / "steering_map", "thesis")


def _hysteresis(r: dict, out: Path) -> list[Path]:
    fig, ax = figure("half")
    for wheel, (colour, filled, _) in WHEEL_STYLE.items():
        w = r["wheels"][wheel]
        ax.plot(w["pulses"], w["hysteresis"], ls="-", lw=0.7, label=f"{wheel} wheel",
                **{**filled, "color": colour, "mec": colour, "mfc": colour})
    ax.axhline(0, color=INK, lw=0.4)
    for p in (min(r["wheels"]["right"]["pulses"]), max(r["wheels"]["right"]["pulses"])):
        ax.annotate("lock", (p, 0), xytext=(0, 8), textcoords="offset points", ha="center", fontsize="x-small")
    ax.set_ylim(-1, 11)
    ax.set_xlabel(axis_label("servo pulse", "µs"))
    ax.set_ylabel(axis_label("hysteresis, rising − falling", "°"))
    ax.minorticks_on()
    fig.legend(loc="outside lower center", ncol=2, handlelength=1.6)
    return save(fig, out / "steering_hysteresis", "thesis")


def _poster(r: dict, out: Path) -> list[Path]:
    """The loop of each wheel, filled: the gap between the two directions is the play in the steering."""
    fig, ax = figure("half", "poster")
    colours = {"right": NAVY, "left": ORANGE}
    for wheel, c in colours.items():
        w = r["wheels"][wheel]
        ax.fill_between(w["pulses"], w["falling"], w["rising"], color=c, alpha=0.18, lw=0)
        ax.plot(w["pulses"], w["rising"], color=c, lw=3)
        ax.plot(w["pulses"], w["falling"], color=c, lw=3, ls="--")
        i = w["pulses"].index(1509)
        x = 1490 if wheel == "right" else 1530
        ax.annotate("", (x, w["falling"][i]), (x, w["rising"][i]),
                    arrowprops={"arrowstyle": "<|-|>", "color": c, "lw": 2.5, "mutation_scale": 18})
        ax.text(x + (-14 if wheel == "right" else 14), (w["rising"][i] + w["falling"][i]) / 2,
                f"{w['hysteresis'][i]:.1f}°", color=c, fontsize=19, fontweight="bold", va="center",
                ha="right" if wheel == "right" else "left",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    ax.text(1000, -20, "solid: turning from left lock\ndashed: from right lock", fontsize=15, color="#2D3748")
    ax.text(1960, 15, "left wheel", color=ORANGE, ha="right", fontsize=16)
    ax.text(1960, 11.5, "right wheel", color=NAVY, ha="right", fontsize=16)
    ax.axhline(0, color="#2D3748", lw=1)
    ax.set_xlabel("steering pulse (µs)")
    ax.set_ylabel("wheel angle (°)")
    return save(fig, out / "steering_map", "poster")
