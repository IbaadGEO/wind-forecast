"""Score the forecast wind against ERA5 at each lead time. Writes results/ and the globe's error readout."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

d = np.load("data/wind.npz")
weights = np.cos(np.deg2rad(d["lat"]))[:, None] * np.ones(d["lon"].size)  # grid cells shrink towards the poles


def rmse(u, v):
    """Area-weighted RMSE of the u and v wind components together, one value per lead time."""
    squared = ((u - d["era5_u"]) ** 2 + (v - d["era5_v"]) ** 2) / 2
    return np.sqrt((squared * weights).sum((1, 2)) / weights.sum())


table = pd.DataFrame({
    "lead_hours": np.arange(len(d["pred_u"])) * 6,
    "graphcast_rmse": rmse(d["pred_u"], d["pred_v"]),
    "no_change_rmse": rmse(d["era5_u"][:1], d["era5_v"][:1]),  # keep the starting wind for all 10 days
})
assert table.graphcast_rmse[0] == 0  # step 0 is the real starting weather
# A uniform 1 m/s offset must score exactly 1, whatever the weighting.
assert np.allclose(rmse(d["era5_u"] + 1, d["era5_v"] - 1), 1, atol=1e-4)
table.round(3).to_csv("results/wind_error.csv", index=False)
print(table[table.lead_hours % 24 == 0].round(2).to_string(index=False))

BG, INK, MUTED, GRID = "#07111d", "#eaf2f5", "#93a7b3", "#1c2b3a"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": MUTED})
for name, size, left, right, title in (
        ("wind_error", (9, 4.8), .08, .82, "Wind error grows the further ahead the forecast goes"),
        ("wind_error_small", (4.8, 4.4), .12, .71, "Wind error grows with time")):
    fig, ax = plt.subplots(figsize=size, facecolor=BG)
    ax.set_facecolor(BG)
    days = table.lead_hours / 24
    for col, label, colour in (("no_change_rmse", "Assume no change", "#e76624"), ("graphcast_rmse", "GraphCast", "#338ced")):
        ax.plot(days, table[col], color=colour, lw=2, solid_capstyle="round")
        ax.plot(10, table[col].iloc[-1], "o", color=colour, ms=8, mec=BG, mew=2, clip_on=False, zorder=5)
        ax.text(10.18, table[col].iloc[-1], f"{label}\n{table[col].iloc[-1]:.1f} m/s", va="center", color=INK)
    ax.plot(1, table.graphcast_rmse[4], "o", color="#338ced", ms=8, mec=BG, mew=2)
    ax.annotate(f"{table.graphcast_rmse[4]:.1f} m/s after 1 day", (1, table.graphcast_rmse[4]), (10, -16),
                textcoords="offset points", color=INK)
    ax.set(xlim=(0, 10), ylim=(0, None), xticks=range(11), xlabel="Days ahead", ylabel="RMSE per wind component (m/s)")
    ax.grid(axis="y", color=GRID, lw=1)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title, loc="left", fontsize=14, weight="bold", pad=14)
    fig.subplots_adjust(left=left, right=right, top=.88, bottom=.13)
    fig.savefig(f"docs/{name}.png", dpi=170, facecolor=BG)
