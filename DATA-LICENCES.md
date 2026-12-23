# Data licences

The MIT licence in [`LICENSE`](LICENSE) covers the code. Files made from other people's data keep the terms of their source. Full source details are in [`sources.csv`](sources.csv).

| Published file | Made from | Terms | Requirement |
|---|---|---|---|
| `docs/wind-data.js` | GraphCast_small weights run on ERA5 | CC BY 4.0 (weights); Copernicus licence (ERA5) | Credit Google DeepMind and the Copernicus Climate Change Service |
| `docs/wind-era5.js`, `docs/pressure.js` | ERA5; the pressure file also holds the GraphCast forecast | Copernicus licence; CC BY 4.0 (weights) | Same credits; state that the data were modified (sampled at 1° or 2° and rounded) |
| `results/*.csv`, charts in `docs/` | Scores calculated here from GraphCast, ERA5, HRES and NOAA stations | Attribution to each source | Credit ECMWF for HRES and NOAA for the stations as well |
| `docs/globe.png`, `docs/media/storm.webp` | The live globe: GraphCast forecast and ERA5 | CC BY 4.0 (weights); Copernicus licence | Same credits as above |
| Coastlines inside `docs/wind-data.js` | Natural Earth | Public domain | None |

No raw HRES fields or station records are republished here; `fetch.py` downloads them from their public homes.

Credit lines:

- Contains modified Copernicus Climate Change Service information 2022. Neither the European Commission nor ECMWF is responsible for any use that may be made of it.
- HRES forecasts: © ECMWF, via WeatherBench 2.
- Station observations: NOAA National Centers for Environmental Information, Integrated Surface Database.
