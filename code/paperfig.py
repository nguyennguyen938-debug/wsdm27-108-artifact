"""Shared figure style. Colours follow the entity across every figure (fixed categorical
order, colourblind-validated adjacent pairs on white), identity is also carried by marker
shape so the figures survive greyscale printing."""
import matplotlib as mpl

BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"
YELLOW = "#eda100"
MAGENTA = "#e87ba4"
GREEN = "#008300"
GRAY = "#6b6a66"

OP_COLOR = {"BASE": GRAY, "ATTR": BLUE, "WRAP": AQUA, "RELABEL": ORANGE, "REORDER": YELLOW, "NAVMOVE": MAGENTA, "ALL": GREEN}
OP_MARK = {"BASE": "o", "ATTR": "s", "WRAP": "^", "RELABEL": "D", "REORDER": "v", "NAVMOVE": "P", "ALL": "X"}


def apply_style():
    mpl.rcParams.update({
        "font.size": 7.5, "font.family": "sans-serif",
        "axes.titlesize": 8, "axes.labelsize": 7.5,
        "xtick.labelsize": 7, "ytick.labelsize": 7,
        "legend.fontsize": 6.4, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "grid.linewidth": 0.5, "grid.alpha": 0.30,
        "lines.linewidth": 1.2, "lines.markersize": 3.6,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "pdf.fonttype": 42,
    })
