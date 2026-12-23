"""Draw the animated method figure in light and dark versions. Run from the repo root: python docs/method_figure.py"""
import io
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
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", facecolor=bg)
    path.write_text(buffer.getvalue().replace("</svg>", motion(fig, ax, accent) + "</svg>"), encoding="utf-8")
    plt.close(fig)


def motion(fig, ax, accent):
    """Each box lights up in turn, a dot moves to the next, and a dot circles the GraphCast box while it repeats its step."""
    def at(x, y):
        px, py = ax.transData.transform((x, y)) * 72 / fig.dpi
        return px, fig.get_figheight() * 72 - py

    n, total = len(STEPS), 12
    turn = 100 / n
    out = [f"<style>.box,.dot{{opacity:0;animation:{total}s linear infinite}}.box{{animation-name:light}}.dot{{animation-name:go}}"
           f"@keyframes light{{0%,{turn:.0f}%{{opacity:1}}{turn + 4:.0f}%,96%{{opacity:0}}100%{{opacity:1}}}}"
           f"@keyframes go{{0%,{turn - 6:.0f}%{{opacity:0;transform:translateX(0)}}{turn - 5:.0f}%{{opacity:1}}"
           f"{turn - 1:.0f}%{{opacity:1;transform:translateX({at(.25, 0)[0] - at(0, 0)[0]:.1f}px)}}{turn:.0f}%,100%{{opacity:0}}}}"
           "@media (prefers-reduced-motion:reduce){.box,.dot,.loop{animation:none;opacity:0}}</style>"]
    for i in range(n):
        delay = f'style="animation-delay:{i * total / n - total:.1f}s"'
        (x0, y0), (x1, y1) = at(i * 2 + .08, 2.07), at(i * 2 + 1.82, .28)
        shape = f'x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="9"'
        out.append(f'<rect class="box" {delay} {shape} fill="{accent}" fill-opacity=".16" stroke="{accent}" stroke-width="2.5"/>')
        if i == 1:
            edge = 2 * (x1 - x0 + y1 - y0)
            out.append(f'<style>.loop{{animation:run 1.2s linear infinite}}@keyframes run{{to{{stroke-dashoffset:-{edge:.0f}}}}}</style>'
                       f'<rect class="loop" {shape} fill="none" stroke="{accent}" stroke-width="5" stroke-linecap="round" '
                       f'stroke-dasharray="14 {edge - 14:.0f}"/>')
        if i < n - 1:
            x, y = at(i * 2 + 1.85, 1.18)
            out.append(f'<circle class="dot" {delay} cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{accent}"/>')
    return "".join(out)


if __name__ == "__main__":
    out = Path("docs/media")
    out.mkdir(parents=True, exist_ok=True)
    draw("#1b2a36", "#ffffff", "#1f6fc4", out / "method.svg")
    draw("#e2eaf0", "#0d1117", "#58a6f0", out / "method-dark.svg")
