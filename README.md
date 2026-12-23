<div align="center">

# Ten days of wind

[Open the live globe](https://ibaadgeo.github.io/wind-forecast/) · [Results](#results) · [Run it](#run-it) · [Sources](#sources)

<a href="https://ibaadgeo.github.io/wind-forecast/"><img src="docs/globe.png" width="820" alt="Globe centred on the Atlantic showing the wind forecast five days ahead. Colour shows wind speed and white trails show direction, with a strong storm between Greenland and Iceland."></a>

<sub>By [Ibaad Sidik](https://github.com/IbaadGEO)</sub>

</div>

How far ahead can a trained AI model forecast the wind before it drifts from what really happened?

I ran Google DeepMind's GraphCast from the weather at 00:00 and 06:00 UTC on the 1st of January 2022. It predicts the next 6 hours, then takes its own prediction as input, 40 times over. I compared each step with the real ERA5 wind and drew both on a globe you can turn, with a switch between the forecast and the real wind. I used DeepMind's trained weights and did no training myself.

## Results

RMSE per wind component:

| Days ahead | GraphCast | Assume no change |
|:---:|:---:|:---:|
| 1 | 0.92 m/s | 4.16 m/s |
| 3 | 1.61 m/s | 5.34 m/s |
| 5 | 2.37 m/s | 5.54 m/s |
| 7 | 3.59 m/s | 5.54 m/s |
| 10 | 4.43 m/s | 6.08 m/s |

By day 10 the forecast wind is also too calm: the average over grid points is 5.5 m/s, against 6.0 m/s in ERA5.

![Line chart: GraphCast wind error rises from 0.9 m/s after 1 day to 4.4 m/s after 10 days, staying below the error from assuming no change, which ends at 6.1 m/s.](docs/wind_error.png)

- **What the model sees.** Two real time steps, plus sunlight and calendar values that are known in advance. The slots for future weather are filled with NaN.
- **Error** is the RMSE per wind component (east-west and north-south, pooled) at 10 m, weighted by grid-cell area. It counts wrong direction as well as wrong speed. The error of the full wind arrow is about 1.4 times larger.
- **"Assume no change"** keeps the starting wind for all 10 days.
- **One forecast.** This is a single start date, so it shows how error grows in this case, not the model's average skill.
- **Trails** on the globe run 4 times faster than real wind would at that playback speed. Wind is blended between the 6-hour steps.

## Run it

You need [uv](https://docs.astral.sh/uv/), about 1.1 GB for the data and about 5 GB of free memory. No GPU is needed.

```
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt
```

Put these in a new `data/` folder, from the public [dm_graphcast bucket](https://console.cloud.google.com/storage/browser/dm_graphcast/graphcast):

| File in the bucket | Save as |
|---|---|
| `params/GraphCast_small - ERA5 1979-2015 - resolution 1.0 - ...npz` | `graphcast_small.npz` |
| `stats/diffs_stddev_by_level.nc`, `mean_by_level.nc`, `stddev_by_level.nc` | same names |
| `dataset/source-era5_date-2022-01-01_res-1.0_levels-13_steps-40.nc` | `era5_2022-01-01_steps-40.nc` |
| [Natural Earth land, 1:110m](https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/land-110m.json) | `land-110m.json` |

Then, with the environment's Python:

```
python forecast.py       # about 15 minutes on a desktop CPU
python evaluate.py       # error by lead time: results/wind_error.csv, docs/wind_error.png
python export_globe.py   # docs/wind-data.js, docs/wind-era5.js
```

Open `docs/index.html` in a browser.

## Sources

Model and weights: [GraphCast](https://github.com/google-deepmind/graphcast) by Google DeepMind, from [Lam et al., Learning skillful medium-range global weather forecasting](https://arxiv.org/abs/2212.12794). Weather: [ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5), as supplied with GraphCast. Coastlines: [Natural Earth](https://www.naturalearthdata.com/). Globe inspired by [earth.nullschool.net](https://earth.nullschool.net/).

## Notices

A learning project, not for real weather decisions.

Contains modified Copernicus Climate Change Service information. Neither the European Commission nor ECMWF is responsible for any use of it.

## Licence

© 2026 [Ibaad Sidik](https://github.com/IbaadGEO). The code is available under the [MIT licence](LICENSE). The forecast in `docs/wind-data.js` was made with GraphCast weights and ERA5 data, and `docs/wind-era5.js` is ERA5 wind. Both sources are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Natural Earth coastlines are in the public domain.
