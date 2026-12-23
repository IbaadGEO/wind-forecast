# Methods

Sources are in [`sources.csv`](sources.csv) and licence terms in [`DATA-LICENCES.md`](DATA-LICENCES.md).

## Forecasts

GraphCast_small (Lam et al., 2023) runs on a 1° grid with 13 pressure levels and was trained on ERA5 from 1979 to 2015. I used DeepMind's published weights without further training.

- **Monthly forecasts:** 00 UTC on the 15th of each month in 2022, 10 days (40 steps).
- **Storm forecasts:** 00 UTC on the 1st to the 5th of January 2022. The first runs for 10 days and is shown on the globe. The others end at 00 UTC on the 8th.

Initial states are ERA5 at the start time and 6 hours earlier, from the 0.25° archive in WeatherBench 2 (Rasp et al., 2024), sampled at every fourth grid point. The fields compared with DeepMind's own 1° sample file were identical. WeatherBench 2 also provides 1° files, but these are area averages, and their vertical velocity differs from the sample by 39% of its standard deviation.

Future time steps are set to NaN before each run, and `forecast.py` checks this. Solar radiation and calendar variables are the only future inputs.

## RMSE

RMSE is calculated per wind component at 10 m. The squared errors of the east-west and north-south wind are averaged, weighted by grid-cell area, and square-rooted. WeatherBench 2 sums the two components, so its wind vector RMSE is √2 times larger. Scores for the 12 monthly forecasts are pooled as the root of the mean squared error.

Baselines:

- **HRES:** ECMWF's operational physics-based forecast from the same start time.
- **Climatology:** ERA5 mean for 1990 to 2019 at the same hour and day of year.
- **Persistence:** initial wind held constant.

All fields are sampled at the same whole-degree points.

## Limitations of the comparison

**Reference data.** GraphCast is trained on and initialised from ERA5. HRES starts from ECMWF's own analysis, so it differs from ERA5 at hour zero (RMSE 0.93 m/s). WeatherBench 2 verifies HRES against that analysis for this reason. [`results/wind_error.csv`](results/wind_error.csv) gives HRES against both references: 1.20 and 1.14 m/s at day 1, 2.96 and 2.99 m/s at day 5.

**Initial states.** The ERA5 state at 00 UTC includes observations up to 9 hours later, against 3 hours for HRES (Lam et al., 2023; Rasp et al., 2024). DeepMind started GraphCast at 06 and 18 UTC to avoid this. The archived HRES forecasts start at 00 and 12 UTC, so 00 UTC was used here. Rasp et al. (2024) put the effect at up to 5% of GraphCast's RMSE. GraphCast's RMSE is 27% below HRES at day 1, 18% at day 5 and 4% at day 10, so the day 10 difference is within this effect.

**Grid-point scoring.** WeatherBench 2 averages all fields to 1.5° before scoring. Scoring at points penalises small displacements of fine detail, which HRES has more of.

**Sample size.** Twelve start dates in one year. The charts and tables give the range across them.

## Storm

1. The ERA5 track starts from the pressure minimum near 62° N 31° W at 06 UTC on the 6th of January and is followed backwards and forwards in 6-hour steps. Each step searches within 900 km of the previous position, because the storm moved more than 600 km in one step.
2. In each forecast, the storm is the deepest local pressure minimum within 1,000 km of the ERA5 position at the same time. A local minimum is a grid point with no lower neighbour. Track error is the distance between the two.
3. Peak wind is the maximum 10 m wind within 700 km of the storm centre in the same dataset.

Step 2 returns a low even if the forecast has no equivalent storm. This matters most on the 3rd of January, when the storm was weak.

Sampling at 1° can miss the true maximum wind, so peak winds are underestimates in every dataset. ERA5 and the ECMWF analysis agree on central pressure to within 2 hPa but give peak winds of 33 and 46 m/s, so both are reported.

## Gale-force area

Percentage of the globe with 10 m wind above 17.2 m/s, weighted by area and averaged over the 12 monthly forecasts. The measure depends on wind strength only and does not test position.

## Weather stations

Hourly reports for 2022 come from NOAA's Integrated Surface Database. One station was kept per 3° box, the one with the most reports. Excluded were stations above 500 m, stations with fewer than 80% of the required hours, reports above 50 m/s, and station IDs starting 999999, which include a US network measuring wind at 1.5 m. This left 1,159 stations.

Forecast and ERA5 wind are interpolated bilinearly to each station and compared by speed.

- A 1° grid cell represents a much larger area than a station, so some of the error is a scale mismatch. The ERA5 score indicates its size.
- ERA5 assimilates surface observations, so stations are not fully independent of it.
- Selecting station reports of 10 m/s or more favours exposed sites and high readings, which gives a negative bias in every dataset. Differences between datasets are more informative than the bias itself.
- Most stations are on land and in higher-income countries.

## Globe

Wind is stored in 8-bit integers (rounding error up to 0.2 m/s) and interpolated linearly between 6-hour steps. Pressure is stored on a 2° grid in steps of 0.75 hPa and contoured every 8 hPa. Trails move at 4 times the playback speed. The Error view shows the length of the vector difference, about 1.4 times the RMSE per component.

## Reproducing

Commands are in the [README](README.md#run-it). `python test_wind.py` checks the area weights, RMSE, storm tracker, distances and station interpolation on synthetic fields with known answers.
