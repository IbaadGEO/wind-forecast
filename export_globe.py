"""Pack the forecast from the 1st of January 2022 for the globe page: GraphCast and ERA5 wind, pressure and the storm's track."""
import base64
import json

import numpy as np
import pandas as pd
import xarray

from evaluate import area_weights, wind_mse
from fetch import STORM, P, U, V, valid_times

START = STORM[0]
times = valid_times(START)
forecast = xarray.load_dataset(f"data/graphcast_{START}.nc")
real = xarray.open_dataset("data/era5.nc").sel(time=times).load()
assert forecast.lat[0] == -90 and forecast.lat[-1] == 90 and forecast.lon[0] == 0 and forecast.lon[-1] == 359


def text(array):
    return base64.b64encode(array.tobytes()).decode()


def pack_wind(ds):
    wind = np.stack([ds[U].values, ds[V].values])      # [u/v, step, lat, lon]
    scale = float(np.abs(wind).max()) / 127            # one byte per value
    print(f"max component {scale * 127:.1f} m/s, rounding error up to {scale / 2:.2f} m/s")
    return {"scale": scale, "wind": text(np.round(wind / scale).astype(np.int8))}


def pack_pressure(ds):
    """Every 2 degrees, one byte per value, in steps of 0.75 hPa from 890 hPa."""
    steps = (ds[P].values[:, ::2, ::2] / 100 - 890) / .75
    assert steps.min() >= 0 and steps.max() <= 255
    return text(np.round(steps).astype(np.uint8))


def storm_path(rows):
    step = ((pd.to_datetime(rows.time) - times[0]) / pd.Timedelta("6h")).astype(int)
    return [[int(k), *map(float, r)] for k, r in zip(step, rows[["lat", "lon", "pressure", "wind"]].values)]


topo = json.load(open("data/land-110m.json"))          # Natural Earth coastlines, public domain
(sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
coast = [np.round(np.cumsum(arc, axis=0) * [sx, sy] + [tx, ty], 2).tolist() for arc in topo["arcs"]]

storm = pd.read_csv("results/storm.csv", keep_default_na=False)
out = {"start": f"{START}:00Z", "coast": coast,
       "error": np.sqrt(wind_mse(forecast, real, area_weights(real.lat.values))).round(2).tolist(),
       "storm": {"real": storm_path(storm[storm.source == "ERA5"]),
                 "forecast": storm_path(storm[(storm.source == "GraphCast") & (storm.start == START)])},
       **pack_wind(forecast)}
for path, name, value in (("wind-data", "const DATA", out), ("wind-era5", "DATA.era5", pack_wind(real)),
                          ("pressure", "DATA.pressure", {"forecast": pack_pressure(forecast), "era5": pack_pressure(real)})):
    with open(f"docs/{path}.js", "w", newline="\n") as f:   # separate files: the page loads the last two when asked for
        f.write(f"{name} = " + json.dumps(value, separators=(",", ":")) + ";\n")
