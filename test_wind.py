"""Self-check: python test_wind.py"""
import numpy as np
import pandas as pd
import xarray

from evaluate import EARTH, area_weights, at_points, distance, pooled_stations, storm_state, wind_mse
from fetch import MONTHLY, STEPS, STORM, P, U, V, valid_times

lat, lon = np.arange(-90, 91.), np.arange(0, 360.)
LON, LAT = np.meshgrid(lon, lat)


def field(u, v, p=None):
    shape = (1, 181, 360)
    ds = {U: u, V: v, P: 101000. if p is None else p}
    return xarray.Dataset({k: (("step", "lat", "lon"), np.broadcast_to(x, shape).astype(float)) for k, x in ds.items()},
                          coords={"lat": lat, "lon": lon})


# Start dates: 12 monthly runs of 10 days, and storm runs that all reach the storm's last tracked day.
assert len(MONTHLY) == 12 and all(STEPS[s] == 40 for s in MONTHLY)
assert all(valid_times(s)[-1] >= pd.Timestamp("2022-01-07") for s in STORM)

# Area weights cover the globe once, and match the true area of a latitude band.
w = area_weights(lat)
assert np.isclose(w.sum(), 1)
assert np.isclose(w[np.abs(lat) <= 30].sum(), np.sin(np.deg2rad(30.5)))

# A 1 m/s offset in both components scores exactly 1. In one component only, it scores half the squared error.
still = field(0, 0)
assert np.isclose(wind_mse(field(1, -1), still, w)[0], 1)
assert np.isclose(wind_mse(field(1, 0), still, w)[0], .5)
# Error confined to the tropics does not leak into another region's score.
assert wind_mse(field(5. * (np.abs(LAT) < 20), 0), still, w * (lat > 30))[0] == 0

# Distances: a quarter of the way round the globe, and across the 0/360 line.
assert np.isclose(distance(0, 0, 0, 90), EARTH * np.pi / 2)
assert np.isclose(distance(60, 359, 60, 1), distance(60, 10, 60, 12))

# The tracker finds a low across the 0/360 line and ignores a deeper one that is too far away.
low = 100000 - 5000 * np.exp(-(distance(60, 359, LAT, LON) / 500) ** 2) - 9000 * np.exp(-(distance(-50, 100, LAT, LON) / 500) ** 2)
wind = 30. * (distance(57, 1, LAT, LON) < 50) + 50. * (distance(-50, 100, LAT, LON) < 300)
s = storm_state(field(wind, 0, low).isel(step=0), (60, 3), 1000)
assert (s["lat"], s["lon"]) == (60, 359) and np.isclose(s["pressure"], 950) and s["wind"] == 30

# The slope of a deeper low just outside the search circle is not mistaken for the storm.
low = 100000 - 3000 * np.exp(-(distance(50, 20, LAT, LON) / 300) ** 2) - 9000 * np.exp(-(distance(50, 40, LAT, LON) / 500) ** 2)
s = storm_state(field(0, 0, low).isel(step=0), (50, 20), 1000)
assert distance(50, 20, s["lat"], s["lon"]) < 150

# Reading the grid at a point: exact for a plane, and continuous across the 0/360 line and at the poles.
plane = (2 * LAT + 3)[None]
assert np.allclose(at_points(plane, np.array([12.3, 90., -90.]), np.array([-7.7, 0, 359.9])), [[27.6, 183, -177]])
wave = np.cos(np.deg2rad(LON))[None]
assert np.isclose(at_points(wave, np.array([0.]), np.array([-.5]))[0, 0], at_points(wave, np.array([0.]), np.array([.5]))[0, 0])

# Station scores pool every reading, not the average of each start's score.
rows = pd.DataFrame({"observed": "All", "source": "x", "lead_hours": 6, "n": [1, 3], "sum": [4., 0.], "sum_sq": [16., 0.]})
t = pooled_stations(rows).iloc[0]
assert t.bias == 1 and t.rmse == 2 and t.n == 4
print("ok")
