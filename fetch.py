"""Download the model, the weather it is compared with and the station records into data/.

Every field is taken at whole degrees (every 4th point of the 0.25 degree grid). That is how DeepMind made
GraphCast_small's 1 degree sample file: the values match it exactly. WeatherBench's own 1 degree files are
area averages and do not.
"""
import gzip
import io
import os
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests
import xarray

WB = "https://storage.googleapis.com/weatherbench2/datasets/"
STORES = {
    "era5": "era5/1959-2023_01_10-wb13-6h-1440x721.zarr",
    "hres": "hres/2016-2022-0012-1440x721.zarr",
    "hres_t0": "hres_t0/2016-2022-6h-1440x721.zarr",
    "climatology": "era5-hourly-climatology/1990-2019_6h_1440x721.zarr",
}
BUCKET = "https://storage.googleapis.com/dm_graphcast/graphcast/"
FILES = {                                           # copied as they are
    "graphcast_small.npz": BUCKET + "params/GraphCast_small - ERA5 1979-2015 - resolution 1.0 - pressure levels 13 - "
                                    "mesh 2to5 - precipitation input and output.npz",
    **{f"{n}.nc": f"{BUCKET}stats/{n}.nc" for n in ("diffs_stddev_by_level", "mean_by_level", "stddev_by_level")},
    "land-110m.json": "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/land-110m.json",
}
ISD = "https://noaa-isd-pds.s3.amazonaws.com/"      # NOAA hourly weather stations
U, V, P = "10m_u_component_of_wind", "10m_v_component_of_wind", "mean_sea_level_pressure"
SURFACE = ["2m_temperature", P, V, U, "total_precipitation_6hr"]
LEVELS = ["temperature", "geopotential", "u_component_of_wind", "v_component_of_wind", "vertical_velocity",
          "specific_humidity"]
STATIC = ["geopotential_at_surface", "land_sea_mask"]

# One start a month in 2022, run for 10 days, for the skill scores.
MONTHLY = [f"2022-{month:02d}-15T00" for month in range(1, 13)]
# Five daily starts before the January 2022 Atlantic storm. Each runs to 00 UTC on the 8th or later.
STORM = [f"2022-01-{day:02d}T00" for day in range(1, 6)]
STEPS = {**dict.fromkeys(MONTHLY, 40), **{s: 28 - 4 * i for i, s in enumerate(STORM)}, STORM[0]: 40}


def valid_times(start):
    """The start and every 6-hour step after it."""
    return pd.date_range(start, periods=STEPS[start] + 1, freq="6h")


def store(name):
    return xarray.open_zarr(WB + STORES[name], chunks=None)


def grid(array):
    """Whole-degree points, south to north, as float32 with lat and lon last."""
    a = array.transpose(..., "latitude", "longitude")
    if a.latitude[0] > a.latitude[-1]:
        a = a.isel(latitude=slice(None, None, -1))
    a = a.isel(latitude=slice(None, None, 4), longitude=slice(None, None, 4)).load().astype(np.float32)
    return a.rename(latitude="lat", longitude="lon").drop_vars([c for c in a.coords if c not in a.dims])


def save(path, make):
    """Skip files that are already there; never leave a half-written one."""
    if not os.path.exists(path):
        make().to_netcdf(path + ".part")
        os.replace(path + ".part", path)
        print(path, flush=True)


def download(name, url):
    path = f"data/{name}"
    if not os.path.exists(path):
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        with open(path + ".part", "wb") as f:
            f.write(r.content)
        os.replace(path + ".part", path)
        print(path, flush=True)


def inputs(start):
    era5 = store("era5")
    times = pd.date_range(end=start, periods=2, freq="6h")
    out = xarray.Dataset({v: grid(era5[v].sel(time=times)) for v in SURFACE + LEVELS})
    return out.assign({v: grid(era5[v]) for v in STATIC})


def forecast_hres(start):
    hres = store("hres").sel(time=start).isel(prediction_timedelta=slice(0, STEPS[start] + 1))
    lead = hres.prediction_timedelta.values.astype("timedelta64[h]").astype(int)
    assert (lead == np.arange(len(lead)) * 6).all()
    out = xarray.Dataset({v: grid(hres[v]) for v in (U, V, P)})
    return out.rename(prediction_timedelta="step").drop_vars("step")


def analysis(name):
    times = pd.DatetimeIndex(sorted({t for s in STEPS for t in valid_times(s)}))
    ds = store(name)
    where = ds.indexes["time"].get_indexer(times)    # looked up here because pandas lookups are not thread-safe
    assert (where >= 0).all()
    with ThreadPoolExecutor(4) as pool:              # one chunk per time, so fetch a few at once
        parts = list(pool.map(lambda i: xarray.Dataset({v: grid(ds[v].isel(time=[i])) for v in (U, V, P)}), where))
    return xarray.concat(parts, "time")


def climatology():
    """The 1990-2019 average for the same hour and day of the year, for the monthly starts."""
    ds = store("climatology")

    def one(start):
        t = valid_times(start)
        days = {v: grid(ds[v].sel(dayofyear=slice(t[0].dayofyear, t[-1].dayofyear))) for v in (U, V)}
        pick = {"hour": xarray.Variable("step", t.hour), "dayofyear": xarray.Variable("step", t.dayofyear)}
        return xarray.Dataset({v: days[v].sel(pick).drop_vars(["hour", "dayofyear"]).transpose("step", "lat", "lon")
                               for v in days})
    return xarray.concat([one(s) for s in MONTHLY], pd.Index(MONTHLY, name="start"))


def station_list():
    """One low-lying station per 3 degree box (narrower boxes towards the poles), taking the one that reported most."""
    sizes, token = {}, None
    while True:
        page = requests.get(ISD, {"list-type": 2, "prefix": "isd-lite/data/2022/", "continuation-token": token}, timeout=60)
        page.raise_for_status()
        sizes.update((k, int(n)) for k, n in re.findall(r"<Key>isd-lite/data/2022/([\w-]+)-2022\.gz</Key>.*?<Size>(\d+)<", page.text))
        token = re.search(r"<NextContinuationToken>(.*?)<", page.text)
        if not token:
            break
        token = token[1]
    s = pd.read_csv(ISD + "isd-history.csv", dtype=str)
    s.index = s.USAF + "-" + s.WBAN
    s = pd.DataFrame({"name": s["STATION NAME"], "lat": s.LAT.astype(float), "lon": s.LON.astype(float),
                      "elevation": s["ELEV(M)"].astype(float), "size": pd.Series(sizes)}).dropna()
    s = s[s.elevation.between(-50, 500) & ~((s.lat == 0) & (s.lon == 0))]
    s = s[~s.index.str.startswith("999999")]         # includes the US climate network, which measures wind at 1.5 m
    row = np.floor(s.lat / 3)
    column = np.floor(s.lon * np.cos(np.deg2rad(row * 3 + 1.5)) / 3)
    return s.sort_values("size").groupby([row, column]).tail(1).sort_index()


def stations():
    """Observed wind speed (m/s) at the forecast times."""
    listed = station_list()
    times = pd.DatetimeIndex(sorted({t for s in STEPS for t in valid_times(s)}))

    def one(name):
        r = requests.get(f"{ISD}isd-lite/data/2022/{name}-2022.gz", timeout=60)
        r.raise_for_status()
        t = pd.read_csv(io.BytesIO(gzip.decompress(r.content)), sep=r"\s+", header=None, na_values=-9999)
        t.index = pd.to_datetime(dict(year=t[0], month=t[1], day=t[2], hour=t[3]))
        wind = (t[8] / 10)[~t.index.duplicated()].reindex(times)
        return wind.where(wind <= 50).to_numpy(np.float32)      # a few reports are impossible
    with ThreadPoolExecutor(8) as pool:
        speed = np.stack(list(pool.map(one, listed.index)))
    keep = np.isfinite(speed).mean(1) >= .8
    listed, speed = listed[keep], speed[keep]
    return xarray.Dataset({"speed": (("station", "time"), speed)}, coords={
        "station": listed.index, "time": times, **{c: ("station", listed[c]) for c in ("name", "lat", "lon", "elevation")}})


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    for name, url in FILES.items():
        download(name, url)
    for s in STEPS:
        save(f"data/inputs_{s}.nc", lambda: inputs(s))
        save(f"data/hres_{s}.nc", lambda: forecast_hres(s))
    for name in ("era5", "hres_t0"):
        save(f"data/{name}.nc", lambda: analysis(name))
    save("data/climatology.nc", climatology)
    save("data/stations.nc", stations)
