"""GraphCast_small forecasts for every start date in fetch.py. Saves 10 m wind and sea-level pressure."""
import dataclasses
import functools
import os
import sys
import time

import haiku as hk
import jax
import numpy as np
import pandas as pd
import xarray
from graphcast import autoregressive, casting, checkpoint, data_utils, graphcast, normalization, rollout

from fetch import LEVELS, STATIC, STEPS, SURFACE, P, U, V

with open("data/graphcast_small.npz", "rb") as f:
    ckpt = checkpoint.load(f, graphcast.CheckPoint)
stats = {k: xarray.load_dataset(f"data/{k}.nc")
         for k in ("diffs_stddev_by_level", "mean_by_level", "stddev_by_level")}


def model_input(first, steps):
    """Two real time steps, then empty slots for the future. Only sunlight and the calendar are filled in ahead."""
    n = steps + 2
    dates = pd.date_range(first.time.values[0], periods=n, freq="6h")
    batch = xarray.Dataset(coords={
        "lon": first.lon.astype(np.float32), "lat": first.lat.astype(np.float32),
        "level": first.level.astype(np.int32), "time": dates - dates[0],
        "datetime": (("batch", "time"), dates.values[None])})
    for v in STATIC:
        batch[v] = (("lat", "lon"), first[v].values)
    for v in SURFACE + LEVELS:
        dims = ("batch", "time") + (("level",) if v in LEVELS else ()) + ("lat", "lon")
        future = np.full((1, n) + first[v].shape[1:], np.nan, np.float32)
        future[0, :2] = first[v].values
        batch[v] = (dims, future)
    return data_utils.extract_inputs_targets_forcings(
        batch, target_lead_times=slice("6h", f"{steps * 6}h"), **dataclasses.asdict(ckpt.task_config))


@hk.transform_with_state
def run_forward(inputs, targets_template, forcings):
    predictor = graphcast.GraphCast(ckpt.model_config, ckpt.task_config)
    predictor = casting.Bfloat16Cast(predictor)
    predictor = normalization.InputsAndResiduals(predictor, **stats)
    predictor = autoregressive.Predictor(predictor)
    return predictor(inputs, targets_template=targets_template, forcings=forcings)


step = functools.partial(jax.jit(run_forward.apply), ckpt.params, {})


def run(first, steps):
    """first: two 6-hourly real states. Returns wind and pressure at the start and at each step after it."""
    inputs, template, forcings = model_input(first, steps)
    assert inputs.sizes["time"] == 2 and template.sizes["time"] == steps
    assert not any(inputs[v].isnull().any() for v in inputs) and all(template[v].isnull().all() for v in template)
    assert set(forcings) == {"toa_incident_solar_radiation", "year_progress_sin", "year_progress_cos",
                             "day_progress_sin", "day_progress_cos"}, set(forcings)
    kept = {v: [first[v].values[1]] for v in (U, V, P)}
    # The generator lets us keep three fields from each step instead of ~1 GB of full predictions.
    for chunk in rollout.chunked_prediction_generator(
            lambda **kw: step(**kw)[0], rng=jax.random.PRNGKey(0),
            inputs=inputs, targets_template=template, forcings=forcings):
        for v in kept:
            kept[v].append(np.asarray(jax.device_get(chunk[v]).transpose("batch", "time", "lat", "lon").values)[0, 0])
    out = xarray.Dataset({v: (("step", "lat", "lon"), np.stack(kept[v]).astype(np.float32)) for v in kept},
                         coords={"lat": first.lat, "lon": first.lon})
    assert out.sizes == {"step": steps + 1, "lat": 181, "lon": 360}
    assert all(np.isfinite(out[v]).all() for v in out)
    return out


if __name__ == "__main__":
    for start in sys.argv[1:] or STEPS:      # name start dates to run only those
        steps = STEPS[start]
        path = f"data/graphcast_{start}.nc"
        if os.path.exists(path):
            continue
        t0 = time.time()
        run(xarray.load_dataset(f"data/inputs_{start}.nc"), steps).to_netcdf(path + ".part")
        os.replace(path + ".part", path)
        print(f"{start}  {steps} steps  {time.time() - t0:.0f} s", flush=True)
