"""Draw the method figure in light and dark versions. Run from the repo root: python docs/method_figure.py"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

STEPS = [
    ("Initial state", "ERA5 at two times,\n6 hours apart,\n1° grid"),
    ("GraphCast", "6-hour step, output\nfed back as input"),
    ("Forecasts", "17 start dates,\nup to 10 days"),
    ("Baselines", "ECMWF HRES,\nclimatology,\npersistence"),
    ("Verification", "ERA5 and 1,159\nweather stations"),
]


def draw(ink, bg, accent, path):
    plt.rcParams["svg.fonttype"] = "path"
    fig, ax = plt.subplots(figsize=(12, 2.8))
    fig.patch.set_facecolor(bg)
    ax.set(xlim=(0, len(STEPS) * 2), ylim=(0, 2.2))
    ax.axis("off")
    for i, (title, body) in enumerate(STEPS):
        x = i * 2 + .1
        edge = accent if i in (1, 2) else ink
        ax.add_patch(FancyBboxPatch((x, .3), 1.7, 1.75, boxstyle="round,pad=0.02,rounding_size=0.12", fc=bg, ec=edge, lw=1.8))
        ax.text(x + .85, 1.68, title, ha="center", va="center", color=edge, fontsize=12.5, fontweight="bold")
        ax.text(x + .85, .92, body, ha="center", va="center", color=ink, fontsize=10.5, linespacing=1.35)
        if i < len(STEPS) - 1:
            ax.annotate("", xy=(x + 2.0, 1.18), xytext=(x + 1.75, 1.18), arrowprops={"arrowstyle": "-|>", "color": ink, "lw": 1.4})
    ax.text(len(STEPS), .02, "Blue: no observations enter after the initial state.", ha="center", va="bottom", color=ink, fontsize=10.5)
    fig.savefig(path, format="svg", facecolor=bg, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out = Path("docs/media")
    out.mkdir(parents=True, exist_ok=True)
    draw("#1b2a36", "#ffffff", "#1f6fc4", out / "method.svg")
    draw("#e2eaf0", "#0d1117", "#58a6f0", out / "method-dark.svg")
