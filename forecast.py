"""10-day GraphCast_small forecast from two ERA5 time steps. Saves the 10 m wind to data/wind.npz."""
import dataclasses
import functools
import time

import haiku as hk
import jax
import numpy as np
import xarray
from graphcast import autoregressive, casting, checkpoint, data_utils, graphcast, normalization, rollout

STEPS = 40
U, V = "10m_u_component_of_wind", "10m_v_component_of_wind"

with open("data/graphcast_small.npz", "rb") as f:
    ckpt = checkpoint.load(f, graphcast.CheckPoint)
stats = {k: xarray.load_dataset(f"data/{k}.nc")
         for k in ("diffs_stddev_by_level", "mean_by_level", "stddev_by_level")}
batch = xarray.load_dataset("data/era5_2022-01-01_steps-40.nc")
valid_time = batch.datetime.values[0]

inputs, targets, forcings = data_utils.extract_inputs_targets_forcings(
    batch, target_lead_times=slice("6h", f"{STEPS * 6}h"), **dataclasses.asdict(ckpt.task_config))
assert inputs.sizes["time"] == 2 and targets.sizes["time"] == STEPS
# Forcings are sunlight and clock/calendar values, known in advance. No future weather gets in.
assert set(forcings) == {"toa_incident_solar_radiation", "year_progress_sin", "year_progress_cos",
                         "day_progress_sin", "day_progress_cos"}, set(forcings)
template = targets * np.nan
start = {k: inputs[k].isel(time=-1, batch=0).values for k in (U, V)}
truth = {k: targets[k].isel(batch=0).transpose("time", "lat", "lon").values for k in (U, V)}
del batch, targets


@hk.transform_with_state
def run_forward(inputs, targets_template, forcings):
    predictor = graphcast.GraphCast(ckpt.model_config, ckpt.task_config)
    predictor = casting.Bfloat16Cast(predictor)
    predictor = normalization.InputsAndResiduals(predictor, **stats)
    predictor = autoregressive.Predictor(predictor)
    return predictor(inputs, targets_template=targets_template, forcings=forcings)


step = functools.partial(jax.jit(run_forward.apply), ckpt.params, {})
pred = {U: [], V: []}
t0 = time.time()
# The generator lets us keep only the wind from each step instead of ~1 GB of full predictions.
for i, chunk in enumerate(rollout.chunked_prediction_generator(
        lambda **kw: step(**kw)[0], rng=jax.random.PRNGKey(0),
        inputs=inputs, targets_template=template, forcings=forcings), 1):
    for k in pred:
        pred[k].append(np.asarray(jax.device_get(chunk[k]).transpose("batch", "time", "lat", "lon").values)[0, 0])
    print(f"step {i}/{STEPS}  +{i * 6} h  {time.time() - t0:.0f} s", flush=True)


def field(first, rest):
    out = np.concatenate([first[None], rest]).astype(np.float32)
    assert out.shape == (STEPS + 1, 181, 360) and np.isfinite(out).all()
    return out


# Index 0 is the last input step (real ERA5) in both sets; 1..40 are +6 h..+240 h.
np.savez_compressed("data/wind.npz", time=valid_time[1:], lat=inputs.lat.values, lon=inputs.lon.values,
                    pred_u=field(start[U], pred[U]), pred_v=field(start[V], pred[V]),
                    era5_u=field(start[U], truth[U]), era5_v=field(start[V], truth[V]))
