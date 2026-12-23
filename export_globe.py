"""Pack the forecast wind, coastlines and error curve into docs/wind-data.js for the globe page."""
import base64
import json

import numpy as np
import pandas as pd

d = np.load("data/wind.npz")
assert d["lat"][0] == -90 and d["lat"][-1] == 90 and d["lon"][0] == 0 and d["lon"][-1] == 359
wind = np.stack([d["pred_u"], d["pred_v"]])        # [u/v, step, lat, lon]
scale = float(np.abs(wind).max()) / 127            # one byte per value
packed = np.round(wind / scale).astype(np.int8)

topo = json.load(open("data/land-110m.json"))      # Natural Earth coastlines, public domain
(sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
coast = []
for arc in topo["arcs"]:
    xy = np.cumsum(arc, axis=0) * [sx, sy] + [tx, ty]
    coast.append(np.round(xy, 2).tolist())

out = {"start": str(np.datetime64(d["time"][0], "m")) + "Z", "scale": scale, "coast": coast,
       "error": pd.read_csv("results/wind_error.csv").graphcast_rmse.round(2).tolist(),
       "wind": base64.b64encode(packed.tobytes()).decode()}
with open("docs/wind-data.js", "w") as f:
    f.write("const DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
print(f"max component {scale * 127:.1f} m/s, rounding error up to {scale / 2:.2f} m/s")
