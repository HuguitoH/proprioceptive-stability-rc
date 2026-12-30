"""Turning radius: measured against the interval the bicycle model predicts, and, for the poster, the path of each circle."""
from __future__ import annotations

from pathlib import Path

from matplotlib.ticker import NullLocator

from analysis.plotting import GREY, INK, LIGHT, axis_label, figure, save


def _label(c: dict) -> str:
    return f"{c['side']} lock"


def draw(r: dict, out: Path, medium: str = "thesis") -> list[Path]:
    return _thesis(r, out) if medium == "thesis" else _poster(r, out)


def _thesis(r: dict, out: Path) -> list[Path]:
    """One row per 14-bit circle, the experiment the steering map was measured for.

    The 10-bit check of 16 Dec stays in the table and the notebook: its pulse is
    quantised (D28), so it is not the same experiment.
    """
    fig, ax = figure("half")
    used = [c for c in r["circles"] if not c["weak"] and c["prediction"] and c["pwm_bits"] == 14]
    rows = sorted(used, key=lambda c: (c["pwm_bits"] == 14, c["side"]))      # bottom to top
    for y, c in enumerate(rows):
        p = c["prediction"]
        ax.fill_betweenx([y - 0.28, y + 0.28], p["rear_m"], p["front_m"], color=LIGHT, lw=0)
        for x, name in ((p["rear_m"], "rear axle"), (p["front_m"], "front axle")):
            ax.plot([x, x], [y - 0.28, y + 0.28], color=GREY, lw=0.6)
            ax.text(x, y + 0.31, name, ha="center", va="bottom", fontsize="xx-small", color=GREY)
        ax.errorbar(c["radius_m"], y, xerr=c["radius_U"], fmt="s", color=INK, ms=3.5, capsize=2, lw=0.8)
    ax.set_yticks(range(len(rows)), [_label(c) for c in rows])
    ax.tick_params(axis="y", which="both", length=0)
    ax.set_ylim(-0.6, len(rows) - 0.25)
    lo = min(c["prediction"]["rear_m"] for c in rows)
    hi = max(c["prediction"]["front_m"] for c in rows)
    ax.set_xlim(lo - 0.15 * (hi - lo), hi + 0.15 * (hi - lo))    # room for the axle labels
    ax.set_xlabel(axis_label("turning radius", "m"))
    ax.minorticks_on()
    ax.yaxis.set_minor_locator(NullLocator())
    return save(fig, out / "turning_radius", "thesis")


def _poster(r: dict, out: Path) -> list[Path]:
    """The path of each 14-bit circle from above, on the ring the bicycle model predicts."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Wedge

    from analysis.plotting import MEDIA, NAVY, ORANGE, POSTER_TEXT

    plt.rcParams.update({**MEDIA["poster"], "axes.grid": False})
    shown = sorted((c for c in r["circles"] if c["pwm_bits"] == 14 and c.get("path") and c["prediction"]),
                   key=lambda c: c["side"])                           # left, then right
    fig, axs = plt.subplots(1, len(shown), figsize=(8 * len(shown), 8), layout="constrained", squeeze=False)
    reach = max(c["prediction"]["front_m"] for c in shown) * 1.12
    for ax, c in zip(axs[0], shown):
        colour = ORANGE if c["side"] == "left" else NAVY
        p = c["prediction"]
        ax.add_patch(Wedge((0, 0), p["front_m"], 0, 360, width=p["front_m"] - p["rear_m"], color=colour,
                           alpha=0.18, lw=0))
        for radius in (p["rear_m"], p["front_m"]):
            ax.add_patch(Circle((0, 0), radius, fill=False, ls=":", color=colour, lw=1.5))
        ax.plot(c["path"]["x_m"], c["path"]["y_m"], color=colour, lw=2.4)
        ax.plot(0, 0, "+", color=POSTER_TEXT, ms=16, mew=2)
        ax.text(0, -0.12, f"R = {c['radius_m']:.2f} m", ha="center", va="top", color=colour, fontsize=22,
                fontweight="bold")
        ax.text(0, 0.12, f"{c['side']} lock", ha="center", va="bottom", color=POSTER_TEXT, fontsize=18)
        ax.set_xlim(-reach, reach)
        ax.set_ylim(-reach, reach)
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
    axs[0][0].set_ylabel("y (m)")
    # one legend for both panels: a reader new to the figure needs to know which is measured and which predicted
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Line2D([], [], color=POSTER_TEXT, lw=2.4, label="measured path"),
               Patch(facecolor=POSTER_TEXT, alpha=0.18, edgecolor=POSTER_TEXT, ls=":", label="predicted by the model")]
    fig.legend(handles=handles, loc="outside lower center", ncol=2, fontsize=20, frameon=False)
    return save(fig, out / "turning_radius", "poster")
