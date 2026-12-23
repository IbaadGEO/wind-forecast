<div align="center">

# Ten days of wind

**GraphCast wind forecasts for 2022, verified against ERA5, ECMWF HRES and 1,159 weather stations**

[![Live globe](https://img.shields.io/badge/live_globe-ibaadgeo.github.io-1971c2?style=flat-square)](https://ibaadgeo.github.io/wind-forecast/) ![Data: public and cited](https://img.shields.io/badge/data-public_%26_cited-2f9e44?style=flat-square) [![Code: MIT](https://img.shields.io/badge/code-MIT-868e96?style=flat-square)](LICENSE)

<a href="https://ibaadgeo.github.io/wind-forecast/"><img src="docs/media/storm.webp" width="820" alt="Two globes over the North Atlantic, 3rd to 7th of January 2022. Left: GraphCast 10 m wind. Right: ERA5. Both show the storm track from the US coast to the sea between Greenland and Iceland."></a>

<sub>Atlantic storm of January 2022. Left: GraphCast, started at 00 UTC on the 1st. Right: ERA5.</sub>

| **17** | **10&nbsp;days** | **5** | **1,159** |
|:---:|:---:|:---:|:---:|
| forecasts | maximum lead time | storm forecasts | weather stations |

**[Open the live globe](https://ibaadgeo.github.io/wind-forecast/)** · [Storm](#january-2022-storm) · [Forecast skill](#forecast-skill) · [Strong wind](#strong-wind) · [Stations](#weather-stations) · [Method](#method) · [References](#references)

<sub>By [Ibaad Sidik](https://github.com/IbaadGEO)</sub>

</div>

I ran GraphCast_small, the 1° version of Google DeepMind's machine learning weather model (Lam et al., 2023), from 17 start dates in 2022 and scored its 10 m wind against ERA5 reanalysis. ECMWF's physics-based forecast, HRES, was scored in the same way for comparison.

## Main results

- GraphCast had a lower wind RMSE than HRES in all 12 monthly forecasts up to day 5: 0.88 against 1.20 m/s at day 1 and 2.44 against 2.96 m/s at day 5.
- GraphCast was more accurate than climatology for 8 days, and HRES for 7.
- For the storm of January 2022, forecasts started up to three days ahead matched the minimum pressure to within 3 hPa and the position to about 50 km.
- Peak storm wind was too low from every start date: 26 to 29 m/s, against 33 m/s in ERA5 and 46 m/s in the ECMWF analysis.
- The area with gale-force wind was 38% smaller than in ERA5.

## January 2022 storm

The storm formed near the US Gulf coast on the 3rd of January 2022. Its central pressure fell 42 hPa in 24 hours on the 4th and 5th, and reached a minimum of 932 hPa between Greenland and Iceland at 06 UTC on the 6th. GraphCast and HRES forecasts were compared for start dates from the 1st to the 5th.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/storm.png">
  <img src="docs/storm.webp" width="100%" alt="Central pressure and maximum wind of the storm in GraphCast and HRES, by start date. Both approach the ERA5 pressure minimum of 932 hPa. GraphCast maximum wind stays below 29 m/s; HRES reaches 35 to 51 m/s.">
</picture>

| Start date | GraphCast pressure | Track error | Peak wind | HRES pressure | Track error | Peak wind |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 1st of January | 943 hPa | 485&nbsp;km | 26 m/s | 933 hPa | 280&nbsp;km | 35 m/s |
| 2nd | 941 hPa | <100&nbsp;km | 27 m/s | 929 hPa | 209&nbsp;km | 44 m/s |
| 3rd | 935 hPa | <100&nbsp;km | 27 m/s | 926 hPa | 190&nbsp;km | 51 m/s |
| 4th | 932 hPa | <100&nbsp;km | 29 m/s | 928 hPa | <100&nbsp;km | 48 m/s |
| 5th | 932 hPa | <100&nbsp;km | 28 m/s | 931 hPa | <100&nbsp;km | 47 m/s |
| **ERA5** | **932 hPa** | | **33 m/s** | **932 hPa** | | **33 m/s** |
| **ECMWF analysis** | **932 hPa** | | **46 m/s** | **932 hPa** | | **46 m/s** |

<sub>Pressure and track error at 06 UTC on the 6th. Peak wind is the maximum within 700 km of the storm centre, 3rd to 7th of January. Grid spacing is about 100 km.</sub>

ERA5 and the ECMWF analysis agree on central pressure to within 2 hPa and differ by 13 m/s on peak wind. GraphCast is below both.

Charlton-Perez et al. (2024) reported the same result for Storm Ciarán: machine learning models reproduced the minimum pressure and underestimated the peak wind. Dacre et al. (2026) found low peak winds in all seven machine learning models they tested, over more than 1,000 cyclones.

## Forecast skill

Twelve 10-day forecasts were started at 00 UTC on the 15th of each month in 2022. GraphCast_small was trained on 1979 to 2015, so 2022 is outside its training period.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/wind_error.png">
  <img src="docs/wind_error.webp" width="100%" alt="Global 10 m wind RMSE by lead time. GraphCast rises from 0.9 m/s at day 1 to 4.5 at day 10, HRES from 1.2 to 4.7. Climatology is near 4 and persistence levels off near 5.5.">
</picture>

| Lead time (days) | GraphCast | HRES | Climatology | Persistence |
|:---:|:---:|:---:|:---:|:---:|
| 1 | **0.88** | 1.20 | 4.02 | 4.42 |
| 3 | **1.54** | 1.91 | 4.00 | 5.46 |
| 5 | **2.44** | 2.96 | 3.96 | 5.60 |
| 7 | **3.36** | 3.79 | 3.94 | 5.52 |
| 10 | 4.51 | 4.68 | **3.89** | 5.52 |

<sub>RMSE per wind component (m/s) against ERA5, the root mean square error of the east-west and north-south wind, weighted by area. Lowest in bold. Shading in the chart is the range of the 12 forecasts. Climatology is the ERA5 mean for 1990 to 2019 at that hour and day of year. Persistence holds the initial wind constant.</sub>

GraphCast's RMSE was 27% below HRES at day 1, 18% at day 5 and 4% at day 10. Two parts of the setup favour GraphCast. ERA5 initial states at 00 UTC include observations up to 9 hours later, against 3 hours for HRES, which is worth up to 5% of RMSE (Rasp et al., 2024) and could account for the whole difference at day 10. Scoring at single grid points also penalises HRES for small displacements of fine detail. Verifying HRES against ECMWF's own analysis barely changes its RMSE (1.14 m/s at day 1, 2.99 m/s at day 5).

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/regions.png">
  <img src="docs/regions.webp" width="100%" alt="Wind RMSE by region. At day 10 it reaches about 2 m/s in the tropics, 5 m/s in the northern mid-latitudes and 7 m/s in the southern mid-latitudes.">
</picture>

RMSE grew fastest in the southern mid-latitudes, reaching 6.6 m/s at day 10. In the tropics GraphCast remained below climatology at day 10 (2.08 against 2.16 m/s).

## Strong wind

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/gales.png">
  <img src="docs/gales.webp" width="100%" alt="Percentage of the globe with wind of 17.2 m/s or more. ERA5, HRES and the ECMWF analysis stay between 0.65 and 0.9. GraphCast falls from 0.77 to 0.33 by day 10.">
</picture>

Averaged over the 10 days, wind of 17.2 m/s or more (gale force) covered 0.43% of the globe in GraphCast and 0.70% in ERA5. The deficit was 17% on day 1 and 50% on day 10. HRES covered 0.77%, against 0.81% in the ECMWF analysis.

GraphCast is trained on mean squared error, which favours smooth fields where the forecast is uncertain. Bonavita (2024) documents the same smoothing in machine learning weather models, and Zhang et al. (2026) found that physics-based models remain more accurate for record-breaking extremes.

## Weather stations

ERA5 is a model constrained by observations, so the forecasts were also compared with wind speed measured at 1,159 NOAA stations.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/stations.png">
  <img src="docs/stations.webp" width="100%" alt="Left: wind speed RMSE at stations, rising from about 2.2 to 3 m/s for both forecasts, with GraphCast slightly lower. Right: bias for reports of 10 m/s or more, about -3 m/s in ERA5 and -6 m/s or more in both forecasts at day 10.">
</picture>

GraphCast had a lower RMSE than HRES at every lead time, by 0.12 m/s at day 1 and 0.05 m/s at day 10. At day 1 it matched ERA5 (2.18 m/s). For station reports of 10 m/s or more, ERA5 was about 3 m/s too low on average. By day 10 the bias was -6.5 m/s in GraphCast and -6.0 m/s in HRES.

## Method

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/method-dark.svg">
  <img src="docs/media/method.svg" alt="Workflow: ERA5 initial state at two times, GraphCast_small stepped 6 hours at a time, 17 start dates up to 10 days, baselines of HRES, climatology and persistence, verification against ERA5 and 1,159 weather stations.">
</picture>

GraphCast_small takes the weather at two times 6 hours apart and predicts the next 6 hours. Each output becomes the next input, for up to 40 steps. No observations enter after the initial state. Sampling, storm tracking, station selection and limitations are in [METHODS.md](METHODS.md).

| Item | Status | Source |
|---|---|---|
| Station wind | Observed | NOAA Integrated Surface Database |
| ERA5 wind and pressure | Reanalysis | Hersbach et al. (2020) |
| ECMWF analysis | Analysis | ECMWF, via Rasp et al. (2024) |
| GraphCast forecasts | Modelled for this project | Weights from Lam et al. (2023) |
| HRES forecasts | Modelled by ECMWF | ECMWF, via Rasp et al. (2024) |
| RMSE, storm track, gale area, station scores | Calculated for this project | [`evaluate.py`](evaluate.py) |

## Live globe

The [globe](https://ibaadgeo.github.io/wind-forecast/) shows the forecast started on the 1st of January, ERA5, or the difference between them, in 6-hour steps to day 10. It includes the storm track, pressure lines every 8 hPa and wind speed at any point. It is written in plain JavaScript and canvas.

## Run it

Requires [uv](https://docs.astral.sh/uv/), about 3 GB of disk space and 5 GB of free memory. Runs on a CPU.

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt
```

With the environment's Python:

```bash
python fetch.py          # model weights, ERA5, HRES and station data
python forecast.py       # 17 forecasts, about 13 minutes per 10-day forecast
python evaluate.py       # scores, written to results/
python charts.py         # charts, written to docs/
python export_globe.py   # globe data, written to docs/
python test_wind.py      # checks on synthetic fields
```

Open `docs/index.html` in a browser.

## References

<details>
<summary><b>14 sources</b>: papers, data and code</summary>

**Papers**

- Bonavita, M. (2024) 'On some limitations of current machine learning weather prediction models', *Geophysical Research Letters*, 51(12), e2023GL107377. doi:10.1029/2023GL107377.
- Charlton-Perez, A.J. et al. (2024) 'Do AI models produce better weather forecasts than physics-based models? A quantitative evaluation case study of Storm Ciarán', *npj Climate and Atmospheric Science*, 7, 93. doi:10.1038/s41612-024-00638-w.
- Dacre, H.F. et al. (2026) 'Northern Hemisphere midlatitude cyclone intensity biases in machine learning weather prediction models', *Bulletin of the American Meteorological Society*, 107(1), pp. E208–E221. doi:10.1175/BAMS-D-25-0129.1.
- Hersbach, H. et al. (2020) 'The ERA5 global reanalysis', *Quarterly Journal of the Royal Meteorological Society*, 146(730), pp. 1999–2049. doi:10.1002/qj.3803.
- Lam, R. et al. (2023) 'Learning skillful medium-range global weather forecasting', *Science*, 382(6677), pp. 1416–1421. doi:10.1126/science.adi2336.
- Rasp, S. et al. (2024) 'WeatherBench 2: a benchmark for the next generation of data-driven global weather models', *Journal of Advances in Modeling Earth Systems*, 16(6), e2023MS004019. doi:10.1029/2023MS004019.
- Zhang, Z. et al. (2026) 'Physics-based models outperform AI weather forecasts of record-breaking extremes', *Science Advances*, 12(18), eaec1433. doi:10.1126/sciadv.aec1433.

**Data and code**

- Copernicus Climate Change Service. *ERA5* and its 1990 to 2019 climatology, via WeatherBench 2.
- ECMWF. *HRES forecasts and analysis, 2022*, via WeatherBench 2.
- Google DeepMind. *GraphCast*, code v0.1.1. Available at: https://github.com/google-deepmind/graphcast.
- Google DeepMind. *GraphCast_small*, trained weights and normalisation statistics.
- Natural Earth. *1:110m land*. Available at: https://www.naturalearthdata.com/.
- NOAA National Centers for Environmental Information. *Integrated Surface Database Lite, 2022*.
- Beccario, C. *earth.nullschool.net*, inspiration for the globe. Available at: https://earth.nullschool.net/.

Versions and licences are in [sources.csv](sources.csv).

</details>

## Notices

This is a learning project. Contains modified Copernicus Climate Change Service information 2022. Neither the European Commission nor ECMWF is responsible for any use that may be made of it. HRES forecasts © ECMWF.

## Licence

© 2026 [Ibaad Sidik](https://github.com/IbaadGEO). Code: [MIT](LICENSE). Model weights and data keep their owners' terms, listed per file in [DATA-LICENCES.md](DATA-LICENCES.md).
