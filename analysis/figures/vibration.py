"""Vibration: spectra on the stand and on the floor, and the noise left by a low-pass filter against its delay."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from analysis.plotting import GREY, INK, MARKERS, axis_label, figure, save


def draw(r: dict, out: Path, medium: str = "thesis") -> list[Path]:
    return _spectra(r, out) + _tradeoff(r, out)


def _spectra(r: dict, out: Path) -> list[Path]:
    """Yaw-rate spectrum: stand with the motor off, stand at the top pulse, and the floor at the same pulse."""
    fig, ax = figure("half")
    top = max(r["stand"], key=lambda s: s["pulse_us"])
    room = [x for x in r["room"] if x["pulse_us"] == top["pulse_us"]]
    f, p = top["psd_rest"]
    ax.semilogy(f, p, color=GREY, ls=":", label="stand, motor off")
    f, p = top["psd_on"]
    ax.semilogy(f, p, color=INK, label=f"stand, {top['pulse_us']} µs, wheels in the air")
    if room:
        f = np.array(room[0]["psd"][0])
        p = np.mean([x["psd"][1] for x in room], axis=0)
        ax.semilogy(f, p, color=GREY, label=f"floor, {top['pulse_us']} µs, mean of {len(room)} runs")
    ax.axvline(r["split_hz"], color=INK, lw=0.5, ls="--")
    ax.axvline(top["wheel_hz"], color=GREY, lw=0.5)
    ax.text(top["wheel_hz"] + 0.5, 0.98, "wheel, stand", fontsize="x-small", rotation=90, va="top",
            transform=ax.get_xaxis_transform())
    ax.set_xlim(0, r["fs_hz"] / 2)
    ax.set_xlabel(axis_label("frequency", "Hz"))
    ax.set_ylabel(axis_label("yaw-rate PSD", "(°/s)²/Hz"))
    fig.legend(loc="outside lower center", ncol=1, handlelength=1.6)
    return save(fig, out / "vibration_spectra", "thesis")


def _tradeoff(r: dict, out: Path) -> list[Path]:
    """Noise of the stand signal left after each filter, against its delay at the controller frequency."""
    fig, ax = figure("half")
    for style, kind, label in ((MARKERS[0], "first order", "first order"),
                               (MARKERS[1], "butterworth 2", "2nd-order Butterworth")):
        pts = sorted((p for p in r["filters"] if p["kind"] == kind), key=lambda p: p["delay_ms"])
        ax.plot([p["delay_ms"] for p in pts], [p["noise_dps"] for p in pts], ls="-", lw=0.6, label=label, **style)
        for p in pts:
            ax.annotate(f"{p['cutoff_hz']:.0f}", (p["delay_ms"], p["noise_dps"]), xytext=(3, 3),
                        textcoords="offset points", fontsize="x-small")
    raw = np.mean([s["on_dps"] for s in r["stand"]])
    ax.axhline(raw, color=GREY, ls=":", lw=0.8)
    ax.text(0.98, raw, "no filter", transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontsize="x-small")
    ax.axvline(10, color=GREY, lw=0.5, ls="--")
    ax.text(10.5, 0.05, "one control period", transform=ax.get_xaxis_transform(), fontsize="x-small", rotation=90)
    ax.set_xlim(0, 95)
    ax.set_ylim(0, raw * 1.15)
    ax.set_xlabel(axis_label(f"delay at {r['delay_at_hz']:.0f} Hz", "ms"))
    ax.set_ylabel(axis_label("yaw-rate noise left", "°/s"))
    fig.legend(loc="outside lower center", ncol=2, handlelength=1.6)
    return save(fig, out / "vibration_filter", "thesis")
