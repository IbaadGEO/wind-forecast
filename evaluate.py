"""Score GraphCast and ECMWF's HRES against ERA5 and weather stations. Writes the tables in results/."""
import numpy as np
import pandas as pd
import xarray
from scipy.ndimage import minimum_filter

from fetch import MONTHLY, STORM, P, U, V, valid_times

GALE = 17.2                       # m/s, Beaufort force 8
REGIONS = {"Global": (-90, 90), "Northern mid-latitudes": (30, 60), "Tropics": (-20, 20),
           "Southern mid-latitudes": (-60, -30)}
EARTH = 6371                      # km
SEARCH, NEAR = 1000, 700          # km: storm centre around ERA5's, strongest wind around the centre


def area_weights(lat):
    """Share of the globe in each latitude row. Rows are 1 degree tall, half that at the poles."""
    edges = np.clip(np.stack([lat - .5, lat + .5]), -90, 90)
    w = np.diff(np.sin(np.deg2rad(edges)), axis=0)[0]
    return w / w.sum()


def wind_mse(a, b, weights):
    """Area-weighted mean squared error of the u and v wind components together, one value per step."""
    squared = ((a[U].values - b[U].values) ** 2 + (a[V].values - b[V].values) ** 2) / 2
    return (squared.mean(-1) * weights).sum(-1) / weights.sum()


def speed(ds):
    return np.hypot(ds[U].values, ds[V].values)


def distance(lat, lon, lats, lons):
    """Great-circle distance in km from one point to every grid point."""
    a, b, c, d = map(np.deg2rad, (lat, lon, lats, lons))
    cos = np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d)
    return EARTH * np.arccos(np.clip(cos, -1, 1))


def storm_state(field, centre, search):
    """Deepest low within `search` km of `centre`, and the strongest wind within NEAR km of it.

    A low is a point with no lower neighbour, so the edge of a neighbouring one can't be picked up."""
    lons, lats = np.meshgrid(field.lon.values, field.lat.values)
    p = field[P].values / 100
    inside = (distance(*centre, lats, lons) < search) & (p == minimum_filter(p, 3, mode=("nearest", "wrap")))
    p = np.where(inside, p, np.inf)
    i = np.unravel_index(p.argmin(), p.shape)
    if not np.isfinite(p[i]):
        return dict.fromkeys(("lat", "lon", "pressure", "wind"), np.nan)
    low = float(lats[i]), float(lons[i])
    wind = np.where(distance(*low, lats, lons) < NEAR, speed(field), 0)
    return {"lat": low[0], "lon": low[1], "pressure": float(p[i]), "wind": float(wind.max())}


def storm_track(era5):
    """Follow the low back and forward from its deepest point, looking within 900 km of the last position."""
    times = pd.date_range("2022-01-03T00", "2022-01-07T00", freq="6h")
    deepest = pd.Timestamp("2022-01-06T06")
    track = {deepest: storm_state(era5.sel(time=deepest), (62, 329), 900)}
    for order in (times[times < deepest][::-1], times[times > deepest]):
        last = track[deepest]
        for t in order:
            last = track[t] = storm_state(era5.sel(time=t), (last["lat"], last["lon"]), 900)
    return pd.DataFrame(track).T.sort_index()


def at_points(field, lat, lon):
    """Bilinear value of a [step, lat, lon] array on the 1 degree grid at each point."""
    lon = np.asarray(lon) % 360
    y, x = np.clip(np.floor(lat + 90).astype(int), 0, 179), np.floor(lon).astype(int) % 360
    fy, fx, x1 = lat + 90 - y, lon - np.floor(lon), (x + 1) % 360
    return ((field[:, y, x] * (1 - fx) + field[:, y, x1] * fx) * (1 - fy)
            + (field[:, y + 1, x] * (1 - fx) + field[:, y + 1, x1] * fx) * fy)


def load():
    era5, analysis, stations = (xarray.load_dataset(f"data/{n}.nc") for n in ("era5", "hres_t0", "stations"))
    climatology = xarray.load_dataset("data/climatology.nc")
    return era5, analysis, stations, climatology


def skill(era5, analysis, climatology):
    """Mean squared error by start, region and lead time, and how much of the globe has gale-force wind."""
    lat = era5.lat.values
    w = area_weights(lat)
    errors, gales = [], []
    for start in MONTHLY:
        times = valid_times(start)
        real, own = era5.sel(time=times), analysis.sel(time=times)
        fields = {"GraphCast": xarray.open_dataset(f"data/graphcast_{start}.nc").load(),
                  "HRES": xarray.open_dataset(f"data/hres_{start}.nc").load(),
                  "Climatology": climatology.sel(start=start),
                  "Persistence": real.isel(time=[0])}
        lead = np.arange(len(times)) * 6
        for region, (south, north) in REGIONS.items():
            rw = w * ((lat >= south) & (lat <= north))
            for name, f in fields.items():
                errors.append(pd.DataFrame({"start": start, "region": region, "forecast": name, "lead_hours": lead,
                                            "mse": wind_mse(f, real, rw)}))
            errors.append(pd.DataFrame({"start": start, "region": region, "forecast": "HRES vs own analysis",
                                        "lead_hours": lead, "mse": wind_mse(fields["HRES"], own, rw)}))
        for name, f in {"GraphCast": fields["GraphCast"], "HRES": fields["HRES"], "ERA5": real, "HRES analysis": own}.items():
            gales.append(pd.DataFrame({"start": start, "forecast": name, "lead_hours": lead,
                                       "percent": 100 * ((speed(f) > GALE).mean(-1) * w).sum(-1),
                                       "mean_speed": (speed(f).mean(-1) * w).sum(-1)}))
    return pd.concat(errors), pd.concat(gales)


def storm(era5, analysis):
    """The January 2022 storm in ERA5, the HRES analysis and every forecast that ran before it."""
    track = storm_track(era5)
    rows = []

    def follow(name, start, get):
        for t, real in track.iterrows():
            if start is None or t >= pd.Timestamp(start):
                state = storm_state(get(t), (real.lat, real.lon), SEARCH)
                away = float(distance(real.lat, real.lon, state["lat"], state["lon"]))
                rows.append({"source": name, "start": start or "", "time": t, **state, "km_from_era5": away})
    follow("ERA5", None, lambda t: era5.sel(time=t))
    follow("HRES analysis", None, lambda t: analysis.sel(time=t))
    for start in STORM:
        for name, prefix in (("GraphCast", "graphcast"), ("HRES", "hres")):
            f = xarray.load_dataset(f"data/{prefix}_{start}.nc").assign_coords(time=("step", valid_times(start))).swap_dims(step="time")
            follow(name, start, lambda t: f.sel(time=t))
    return pd.DataFrame(rows)


def station_scores(era5, stations):
    """Forecast minus observed wind speed at the stations, all winds and observed strong winds (10 m/s or more)."""
    lat, lon = stations.lat.values, stations.lon.values
    rows = []
    for start in MONTHLY:
        times = valid_times(start)
        seen = stations.speed.sel(time=times).transpose("time", "station").values
        for name, f in (("ERA5", era5.sel(time=times)), ("GraphCast", xarray.load_dataset(f"data/graphcast_{start}.nc")),
                        ("HRES", xarray.load_dataset(f"data/hres_{start}.nc"))):
            made = np.hypot(at_points(f[U].values, lat, lon), at_points(f[V].values, lat, lon))
            for group, chosen in (("All", np.isfinite(seen)), ("10 m/s or more", seen >= 10)):
                diff = np.where(chosen, made - np.nan_to_num(seen), 0)
                rows.append(pd.DataFrame({"start": start, "source": name, "observed": group, "lead_hours": np.arange(len(times)) * 6,
                                          "n": chosen.sum(1), "sum": diff.sum(1), "sum_sq": (diff ** 2).sum(1)}))
    return pd.concat(rows)


def pooled_stations(rows):
    t = rows.groupby(["observed", "source", "lead_hours"])[["n", "sum", "sum_sq"]].sum()
    return pd.DataFrame({"n": t.n, "bias": t["sum"] / t.n, "rmse": np.sqrt(t.sum_sq / t.n)}).reset_index()


if __name__ == "__main__":
    era5, analysis, stations, climatology = load()
    errors, gales = skill(era5, analysis, climatology)
    errors["rmse"] = np.sqrt(errors.mse)
    errors.drop(columns="mse").round(3).to_csv("results/error_by_start.csv", index=False)
    by = errors.groupby(["region", "forecast", "lead_hours"])
    summary = pd.DataFrame({"rmse": np.sqrt(by.mse.mean()), "lowest_start": by.rmse.min(), "highest_start": by.rmse.max()})
    summary.round(3).reset_index().to_csv("results/wind_error.csv", index=False)
    gales.round(3).to_csv("results/strong_wind.csv", index=False)
    storm(era5, analysis).round(2).to_csv("results/storm.csv", index=False)
    pooled_stations(station_scores(era5, stations)).round(3).to_csv("results/stations.csv", index=False)
    print(summary.rmse.xs("Global").unstack("forecast").loc[[24, 72, 120, 168, 240]].round(2))
