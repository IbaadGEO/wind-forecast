"""Draw the charts in docs/ from the tables in results/, as still PNGs and as animated WebPs."""
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

BG, INK, MUTED, GRID = "#07111d", "#eaf2f5", "#93a7b3", "#1c2b3a"
COLOUR = {"GraphCast": "#338ced", "HRES": "#c9941a", "Climatology": "#199e70", "Persistence": "#e76624"}
LABEL = {"HRES": "ECMWF HRES"}
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.labelcolor": MUTED, "axes.facecolor": BG, "figure.facecolor": BG})


def tidy(ax):
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)


def line(ax, x, y, colour, **kw):
    return ax.plot(x, y, color=colour, lw=2, solid_capstyle="round", **kw)[0]


def save(fig, name, frames=60):
    """Write the still chart, then an animation that draws every line along the time axis."""
    axes = [(ax, *ax.get_xlim(), list(ax.lines), plt.Rectangle((0, 0), 1, 1)) for ax in fig.axes]
    heads, cursors = [], []
    for ax, lo, hi, lines, _ in axes:
        cursors.append(ax.axvline(hi, color=MUTED, lw=1, alpha=0))
        heads.append([ax.plot([], [], "o", color=l.get_color(), ms=7, mec=BG, mew=1.5, clip_on=False, zorder=6)[0] for l in lines])

    def draw(share):
        """Show the chart up to this share of the time axis."""
        for (ax, lo, hi, lines, _), dots, cursor in zip(axes, heads, cursors):
            now = lo + share * (hi - lo)
            y0, y1 = ax.get_ylim()
            clip = plt.Rectangle((lo, y0), max(now - lo, 1e-6), y1 - y0, transform=ax.transData)
            for artist in lines + list(ax.collections):
                artist.set_clip_path(clip)
            for l, dot in zip(lines, dots):
                x, y = l.get_xdata(orig=False), l.get_ydata(orig=False)
                inside = x[0] <= now
                dot.set_data([min(now, x[-1])] if inside else [], [np.interp(now, x, y)] if inside else [])
            cursor.set_xdata([now, now])
            cursor.set_alpha(.6 if share < 1 else 0)
            if hasattr(ax, "names"):
                place_names(ax, now)

    def image(dpi):
        buffer = io.BytesIO()
        fig.savefig(buffer, dpi=dpi, facecolor=BG)
        return Image.open(buffer).convert("RGB")

    draw(1)
    fig.savefig(f"docs/{name}.png", dpi=170, facecolor=BG)
    pictures = [image(130)]                       # the complete chart comes first, for viewers that show one frame
    for k in range(frames + 1):
        draw(k / frames)
        pictures.append(image(130))
    pictures[0].save(f"docs/{name}.webp", save_all=True, append_images=pictures[1:], loop=0, quality=80, method=4,
                     duration=[3500] + [90] * frames + [2500])
    plt.close(fig)


def end_labels(ax, names, gap, x=.2):
    """Name each line at its leading end. names: [(line, text with an optional value)]."""
    ax.names, ax.gap, ax.offset = [(l, text, ax.text(0, 0, "", va="center", color=INK)) for l, text in names], gap, x


def place_names(ax, now):
    """Move the names to the current time, nudged apart so they never touch."""
    last = -1e9
    ends = sorted(((np.interp(now, l.get_xdata(orig=False), l.get_ydata(orig=False)), text, t) for l, text, t in ax.names),
                  key=lambda e: e[0])
    for y, text, t in ends:
        last = max(y, last + ax.gap)
        t.set(position=(now + ax.offset, last), text=text.format(y))


def error_chart():
    t = pd.read_csv("results/wind_error.csv")
    t = t[t.region == "Global"].set_index("forecast")
    for name, size, left, right, title in (("wind_error", (9, 4.8), .08, .79, "Global 10 m wind RMSE, 12 forecasts in 2022"),
                                           ("wind_error_small", (4.8, 4.6), .12, .66, "Global 10 m wind RMSE")):
        fig, ax = plt.subplots(figsize=size)
        ends = []
        for f, colour in COLOUR.items():
            d = t.loc[f]
            days = d.lead_hours / 24
            if f in ("GraphCast", "HRES"):
                ax.fill_between(days, d.lowest_start, d.highest_start, color=colour, alpha=.18, lw=0)
            ends.append((line(ax, days, d.rmse, colour), LABEL.get(f, f) + "  {:.1f}"))
        ax.set(xlim=(0, 10), ylim=(0, None), xticks=range(11), xlabel="Lead time (days)", ylabel="RMSE per wind component (m/s)")
        end_labels(ax, ends, .33, x=.35)
        tidy(ax)
        ax.set_title(title, loc="left", fontsize=14, weight="bold", pad=14)
        fig.subplots_adjust(left=left, right=right, top=.88, bottom=.13)
        save(fig, name)


def region_chart():
    t = pd.read_csv("results/wind_error.csv")
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.9), sharey=True)
    for ax, region in zip(axes, ("Tropics", "Northern mid-latitudes", "Southern mid-latitudes")):
        for f in ("GraphCast", "HRES", "Climatology"):
            d = t[(t.region == region) & (t.forecast == f)]
            line(ax, d.lead_hours / 24, d.rmse, COLOUR[f], label=LABEL.get(f, f))
        ax.set(xlim=(0, 10), xticks=(0, 5, 10), xlabel="Lead time (days)")
        ax.set_title(region, loc="left", fontsize=12, weight="bold")
        tidy(ax)
    axes[0].set(ylim=(0, None), ylabel="RMSE per wind component (m/s)")
    axes[0].legend(frameon=False, loc="upper left", labelcolor=INK, handlelength=1.4)
    fig.subplots_adjust(left=.08, right=.98, top=.9, bottom=.15, wspace=.1)
    save(fig, "regions")


def gale_chart():
    t = pd.read_csv("results/strong_wind.csv")
    t["day"] = (t.lead_hours + 18) // 24          # day 1 is the average of hours 6 to 24
    t = t.groupby(["forecast", "day"]).percent.mean()
    styles = {"HRES analysis": ("#ffffff", (1, 1.6), "ECMWF analysis"), "ERA5": ("#ffffff", (4, 2), "ERA5"),
              "HRES": (COLOUR["HRES"], (), "ECMWF HRES"), "GraphCast": (COLOUR["GraphCast"], (), "GraphCast")}
    for name, size, left, right, title in (("gales", (9, 4.4), .08, .81, "Area with wind of 17.2 m/s or more"),
                                           ("gales_small", (4.8, 4.4), .13, .97, "Area with wind of 17.2 m/s or more")):
        fig, ax = plt.subplots(figsize=size)
        ends = []
        for f, (colour, dashes, label) in styles.items():
            ends.append((line(ax, t[f].index, t[f], colour, dashes=dashes or (None, None), label=label), label))
        ax.set(xlim=(0, 10), ylim=(0, 1), xticks=range(11), xlabel="Lead time (days)", ylabel="% of the globe")
        if name == "gales":
            end_labels(ax, ends, .06)
        else:
            ax.legend(frameon=False, loc="lower left", labelcolor=INK, handlelength=2.2, ncols=2, fontsize=9)
        tidy(ax)
        ax.set_title(title, loc="left", fontsize=14, weight="bold", pad=14)
        fig.subplots_adjust(left=left, right=right, top=.88, bottom=.14)
        save(fig, name)


def storm_chart(small=False):
    s = pd.read_csv("results/storm.csv", parse_dates=["time"], keep_default_na=False)
    real, own = s[s.source == "ERA5"], s[s.source == "HRES analysis"]
    if small:                                     # one column for narrow screens
        fig, axes = plt.subplots(4, 1, figsize=(4.8, 13))
        axes = axes.reshape(2, 2).T
        for pair in axes:
            pair[0].sharey(pair[1])
    else:
        fig, axes = plt.subplots(2, 2, figsize=(9, 6.6), sharex=True, sharey="row")
    # Later starts are lighter: one hue, ordered.
    shades = {"GraphCast": ("#1d4f86", "#2a6db4", "#4b96e6", "#6fabef", "#94c2f5"),
              "HRES": ("#6b4d0a", "#937019", "#c9941a", "#d9ac45", "#e8c878")}
    for col, f in enumerate(("GraphCast", "HRES")):
        for start, colour in zip(sorted(s[s.source == f].start.unique()), shades[f]):
            d = s[(s.source == f) & (s.start == start)]
            day = int(start[8:10])
            for ax, v in zip(axes[:, col], ("pressure", "wind")):
                line(ax, d.time, d[v], colour, label=f"{day}{'st' if day == 1 else 'nd' if day == 2 else 'rd' if day == 3 else 'th'}")
        for ax, v in zip(axes[:, col], ("pressure", "wind")):
            ax.plot(real.time, real[v], color="#ffffff", lw=2.6, label="ERA5", dashes=(4, 2), zorder=5)
            tidy(ax)
        # The two records agree on pressure to 2 hPa, so the second one is drawn for wind only.
        line(axes[1, col], own.time, own.wind, "#ffffff", label="ECMWF analysis", dashes=(1, 1.6))
        axes[1, col].set_yticks(range(0, 51, 10))
        axes[1, col].legend(*[h[-2:] for h in axes[1, col].get_legend_handles_labels()], frameon=False, loc="upper left",
                            labelcolor=INK, handlelength=2.2, fontsize=9.5)
        axes[0, col].set_title(LABEL.get(f, f), loc="left", fontsize=13, weight="bold")
        axes[0, col].legend(frameon=False, loc="lower left", labelcolor=INK, title="Initialised, January", handlelength=2.2,
                            fontsize=9.5, title_fontsize=9.5, alignment="left")
        ticks = pd.date_range("2022-01-03", "2022-01-07")
        for ax in axes[:, col] if small else axes[1:, col]:
            ax.set_xticks(ticks, [f"{t.day} Jan" for t in ticks])
            ax.get_xticklabels()[-1].set_ha("right")   # clear of the next panel
            ax.tick_params(axis="x", pad=8)
            ax.set_xlim(ticks[0], ticks[-1])
        if small or col == 0:
            axes[0, col].set_ylabel("Central pressure (hPa)")
            axes[1, col].set_ylabel("Maximum wind (m/s)")
    axes[1, 0].set_ylim(0, 68)
    if small:
        fig.subplots_adjust(left=.14, right=.97, top=.975, bottom=.03, hspace=.28)
    else:
        fig.subplots_adjust(left=.08, right=.98, top=.94, bottom=.07, wspace=.08, hspace=.1)
    save(fig, "storm_small" if small else "storm")


def station_chart():
    t = pd.read_csv("results/stations.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.1))
    for ax, group, v, title in ((axes[0], "All", "rmse", "Wind speed RMSE, all reports"),
                                (axes[1], "10 m/s or more", "bias", "Wind speed bias, reports of 10 m/s or more")):
        for f, colour in (("ERA5", "#ffffff"), ("GraphCast", COLOUR["GraphCast"]), ("HRES", COLOUR["HRES"])):
            d = t[(t.observed == group) & (t.source == f)]
            line(ax, d.lead_hours / 24, d[v], colour, label=LABEL.get(f, f))
        ax.set(xlim=(0, 10), xticks=range(0, 11, 2), xlabel="Lead time (days)", ylabel="m/s")
        ax.set_title(title, loc="left", fontsize=12, weight="bold")
        tidy(ax)
    axes[0].set_ylim(0, None)
    axes[1].set_ylim(None, 0)
    axes[0].legend(frameon=False, loc="lower right", labelcolor=INK, handlelength=1.4)
    fig.subplots_adjust(left=.07, right=.98, top=.9, bottom=.14, wspace=.18)
    save(fig, "stations")


if __name__ == "__main__":
    error_chart()
    region_chart()
    gale_chart()
    storm_chart()
    storm_chart(small=True)
    station_chart()
