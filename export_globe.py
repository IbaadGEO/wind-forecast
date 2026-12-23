"""Pack the wind for the globe page: docs/wind-data.js (forecast, coastlines, errors) and docs/wind-era5.js (real wind)."""
import base64
import json

import numpy as np
import pandas as pd

d = np.load("data/wind.npz")
assert d["lat"][0] == -90 and d["lat"][-1] == 90 and d["lon"][0] == 0 and d["lon"][-1] == 359


def pack(name):
    wind = np.stack([d[name + "_u"], d[name + "_v"]])  # [u/v, step, lat, lon]
    scale = float(np.abs(wind).max()) / 127            # one byte per value
    print(f"{name}: max component {scale * 127:.1f} m/s, rounding error up to {scale / 2:.2f} m/s")
    return {"scale": scale, "wind": base64.b64encode(np.round(wind / scale).astype(np.int8).tobytes()).decode()}


topo = json.load(open("data/land-110m.json"))      # Natural Earth coastlines, public domain
(sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
coast = []
for arc in topo["arcs"]:
    xy = np.cumsum(arc, axis=0) * [sx, sy] + [tx, ty]
    coast.append(np.round(xy, 2).tolist())

out = {"start": str(np.datetime64(d["time"][0], "m")) + "Z", "coast": coast,
       "error": pd.read_csv("results/wind_error.csv").graphcast_rmse.round(2).tolist(), **pack("pred")}
with open("docs/wind-data.js", "w") as f:
    f.write("const DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
with open("docs/wind-era5.js", "w") as f:              # separate file: the page loads it only when asked for
    f.write("DATA.era5 = " + json.dumps(pack("era5"), separators=(",", ":")) + ";\n")
