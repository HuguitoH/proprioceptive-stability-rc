"""Steady speed against the throttle pulse: the zones, every run and the linear fit."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from analysis.plotting import GREY, LIGHT, MARKERS, axis_label, figure, save

XLIM = (1543, 1614)


def _line(r: dict, x: np.ndarray) -> np.ndarray:
    return r["fit"]["slope"] * (x - r["fit"]["p0_us"])


def draw(r: dict, out: Path, medium: str = "thesis") -> list[Path]:
    if medium == "thesis":
        return _thesis(r, out) + _thesis_traces(r, out)
    return _poster(r, out)


def _thesis_traces(r: dict, out: Path) -> list[Path]:
    """Speed against time for every run, grey from light (low pulse) to black (high)."""
    fig, ax = figure("half")
    pulses = [p["pulse_us"] for p in r["pulses"]]
    shade = {p: str(0.72 - 0.72 * i / (len(pulses) - 1)) for i, p in enumerate(pulses)}
    for run in r["runs"]:
        ax.plot(run["trace_s"], run["trace_mps"], color=shade[run["pulse_us"]], lw=0.6)
    for p in (pulses[0], pulses[-1]):
        traces = [x for x in r["runs"] if x["pulse_us"] == p and x["trace_s"]]
        end = max(traces, key=lambda x: x["trace_s"][-1])
        t_end = min(end["trace_s"][-1], 15.0)
        ax.text(t_end, np.interp(t_end, end["trace_s"], end["trace_mps"]) + 0.12, f"{p} µs",
                fontsize="x-small", ha="right")
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 2.6)
    ax.set_xlabel(axis_label("time after the throttle step", "s"))
    ax.set_ylabel(axis_label("wheel speed", "m/s"))
    ax.minorticks_on()
    return save(fig, out / "speed_traces", "thesis")


def _thesis(r: dict, out: Path) -> list[Path]:
    fig, ax = figure("half")
    t0, t1 = r["zones_us"]["transition"]
    l0, l1 = r["zones_us"]["linear"]
    ax.axvspan(XLIM[0], t0 - 2.5, color=LIGHT, lw=0)
    ax.axvspan(t0 - 2.5, t1 + 2.5, color=LIGHT, alpha=0.45, lw=0)
    for x, label in ((XLIM[0] + 1, "dead"), (t0 - 2, "transition"), (l0 - 2, "linear")):
        ax.text(x, 2.55, label, fontsize="x-small", va="top")

    fit = r["fit"]
    xs = np.linspace(l0, l1, 2)
    ax.plot(xs, _line(r, xs), color="black", label="linear fit, 1580 to 1600 µs")
    xe = np.linspace(fit["p0_us"], l0, 2)
    ax.plot(xe, _line(r, xe), color="black", ls="--", lw=0.7)
    ax.errorbar(fit["p0_us"], 0, xerr=fit["p0_U"], fmt="|", color="black", capsize=2, ms=6)

    for order, style in ((1, MARKERS[1]), (2, MARKERS[0]), (3, MARKERS[2])):
        runs = [x for x in r["runs"] if x["order"] == order and not x["accelerating"]]
        label = "first run after flashing" if order == 1 else f"run {order}"
        ax.plot([x["pulse_us"] + 0.6 * (order - 2) for x in runs], [x["speed_mps"] for x in runs],
                ls="none", label=label, **style)
    rising = [x for x in r["runs"] if x["accelerating"]]
    ax.plot([x["pulse_us"] + 0.6 * (x["order"] - 2) for x in rising], [x["speed_mps"] for x in rising],
            ls="none", marker=r"$\uparrow$", color=GREY, ms=7, label="still accelerating (lower bound)")

    ax.set_xlim(*XLIM)
    ax.set_ylim(-0.08, 2.6)
    ax.set_xlabel(axis_label("throttle pulse", "µs"))
    ax.set_ylabel(axis_label("steady speed", "m/s"))
    ax.minorticks_on()
    fig.legend(loc="outside lower center", ncol=2, handlelength=1.2, columnspacing=1.0)
    return save(fig, out / "speed_curve", "thesis")


def _poster(r: dict, out: Path) -> list[Path]:
    """Every run as speed against time, coloured by its pulse (viridis), labelled at the end of its lines."""
    from matplotlib import colormaps, patheffects

    fig, ax = figure("full", "poster")
    pulses = [p["pulse_us"] for p in r["pulses"]]
    cmap = colormaps["viridis"]
    colour = {p: cmap(0.05 + 0.85 * i / (len(pulses) - 1)) for i, p in enumerate(pulses)}
    for run in r["runs"]:
        ax.plot(run["trace_s"], run["trace_mps"], color=colour[run["pulse_us"]], lw=2.2, alpha=0.9)
    xmax = 15.0
    for p in pulses:
        traces = [x for x in r["runs"] if x["pulse_us"] == p and x["trace_s"]]
        end_t = min(max(x["trace_s"][-1] for x in traces), xmax)
        end_v = float(np.median([np.interp(end_t, x["trace_s"], x["trace_mps"]) if x["trace_s"][-1] >= end_t
                                 else x["trace_mps"][-1] for x in traces]))
        label = f"{p} µs" if p == pulses[-1] else f"{p}"
        # a white halo keeps a label readable where it crosses a longer trace
        ax.text(end_t + 0.15, end_v, label, color=colour[p], va="center", fontsize=17, clip_on=False,
                path_effects=[patheffects.withStroke(linewidth=5, foreground="white")])
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 2.6)
    ax.set_xlabel("time after the throttle step (s)")
    ax.set_ylabel("speed (m/s)")
    return save(fig, out / "speed_traces", "poster")

