"""One figure style for the thesis and the poster, in the conventions of engineering papers.

A figure shows the evidence; the caption and the text state the conclusion. So
the figures carry no title, use a Times-like serif (STIX, as in IEEE papers, with
every glyph such as − and ± in plain text, which Computer Modern lacks),
are black and grey, tell series apart by marker so they survive a black and
white print, have ticks on all four sides pointing in, and label axes as
quantity / unit (ISO 80000-1). A result of a few numbers is a table, not a
figure (analysis.tables).

Two media, the same style:
- thesis: drawn at the printed size, so its text is 9 pt with no scaling
- poster: the same figure, larger text and thicker lines, read from 1 to 2 m on A1

Each figure is saved as PDF (vector, for LaTeX and the poster) and PNG (GitHub).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


TEXT_WIDTH_IN = 6.3     # A4 with 25 mm margins (about 160 mm). Change it if the thesis class differs

INK = "black"
GREY = "0.35"           # references and secondary lines
LIGHT = "0.85"          # uncertainty bands

# open and filled markers, in the order series are drawn
MARKERS = ({"marker": "o", "mfc": "white", "mec": INK, "color": INK},
           {"marker": "s", "mfc": INK, "mec": INK, "color": INK},
           {"marker": "^", "mfc": "white", "mec": INK, "color": INK},
           {"marker": "D", "mfc": INK, "mec": INK, "color": INK})

_BASE = {
    "font.family": "serif",
    "font.serif": ["STIXGeneral"],
    "mathtext.fontset": "stix",
    "axes.formatter.use_mathtext": True,
    "axes.unicode_minus": True,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "legend.frameon": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,                    # text stays text in the PDF
}

MEDIA = {
    "thesis": {**_BASE, "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
               "legend.fontsize": 7.5, "axes.linewidth": 0.6, "lines.linewidth": 0.9, "lines.markersize": 3.5,
               "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.4,
               "ytick.minor.width": 0.4},
    "poster": {**_BASE, "font.size": 20, "axes.labelsize": 20, "xtick.labelsize": 17, "ytick.labelsize": 17,
               "legend.fontsize": 16, "axes.linewidth": 1.2, "lines.linewidth": 2.0, "lines.markersize": 9,
               "xtick.major.width": 1.2, "ytick.major.width": 1.2, "xtick.major.size": 7,
               "ytick.major.size": 7, "xtick.minor.size": 4, "ytick.minor.size": 4},
}

# width, height in inches for each medium: a thesis column, a poster panel
SIZES = {
    "thesis": {"full": (TEXT_WIDTH_IN, 2.6), "half": (TEXT_WIDTH_IN / 2 - 0.1, 2.5)},
    "poster": {"full": (16.0, 7.0), "half": (10.0, 7.0)},
}


def axis_label(quantity: str, unit: str | None = None) -> str:
    return quantity if unit is None else f"{quantity} / {unit}"


def figure(width: str = "half", medium: str = "thesis"):
    plt.rcParams.update(MEDIA[medium])
    return plt.subplots(figsize=SIZES[medium][width], layout="constrained")


def save(fig, stem: Path, medium: str = "thesis") -> list[Path]:
    """Writes stem.pdf and stem.png (stem_poster.* for the poster) and closes the figure."""
    stem.parent.mkdir(parents=True, exist_ok=True)
    if medium != "thesis":
        stem = stem.with_name(f"{stem.name}_{medium}")
    paths = [stem.with_suffix(".pdf"), stem.with_suffix(".png")]
    fig.savefig(paths[0])
    fig.savefig(paths[1], dpi=300)
    plt.close(fig)
    return paths
