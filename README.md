# Integrated Spatial Assessment of Photovoltaic Potential and Climate Risk for Solar Development in Armenia

**Research question.** *Across Armenia's regions, cities and villages, which
locations maximize year round photovoltaic energy generation, and when energy
yield is combined with resource quality, inter annual reliability and climatic
hazard criteria, where should utility scale solar development be prioritized?*

This repository contains everything needed to reproduce the project: the climate
dataset, analysis code, figures, IEEE format paper.


## Table of Contents

- [Quicksetup](#quicksetup)
- [Objective](#objective)
- [Data](#data)
- [Method](#method)
- [Key results](#key-results)
- [Limitations and next steps](#limitations-and-next-steps)
- [License](#license)

## Quicksetup

Needed setup before running any of the scripts:

```bash
git clone https://github.com/Kalashyan-1/Solar-Research.git

cd Solar-Research/scripts

python3.11 -m venv .venv

pip install -r requirements.txt
```
Install R packages:

```R
install.packages(c(
  "ggplot2",
  "dplyr",
  "tidyr",
  "readr",
  "scales",
  "forcats",
  "stringr",
  "ggrepel",
  "viridis",
  "patchwork",
  "sf",
  "rnaturalearth"
))
```


## Objective

Translate raw satellite climate data for Armenia into a defensible, physically
grounded ranking of candidate solar sites, and package the result as a
reproducible screening tool and scientific paper.

## Data

**Source.** NASA POWER Daily API .

**Coverage.** 59 locations across all 11 regions; 2020-01-01 to 2025-12-31
(2,192 days each); 20 variables; **129,328 daily records**. The analysis uses
only complete calendar years, so partial 2026 data are excluded to avoid biased
annual yield, snow and reliability estimates.

**Variables** include GHI, DNI, diffuse, clear sky GHI, clearness index,
air temperature (mean, max, min), dew point, surface skin temperature,
humidity, wind at 2/10/50 m, precipitation, snowfall, snow depth, surface
albedo, cloud amount, and surface pressure. All names and paths are centralized
in `scripts/defines.py`. The snowfall, snow depth and albedo variables drive the
snow loss model and the measured ground reflectance.

## Method

1. **Physics based PV yield** (`pv_yield_model.py`): Liu Jordan transposition,
   per site tilt optimization, measured daily surface albedo for ground
   reflectance, Faiman cell temperature, PVWatts losses, and a measured snow
   cover loss gated by an elevation corrected temperature. Reports both gross
   resource yield and net operational yield.
2. **AHP MCDM** (`ahp_mcdm.py`): six criteria weighted by Saaty's AHP into the
   Composite Solar Suitability Index; plus k means micro zoning, a sensitivity
   sweep, and a four viewpoint consensus ranking (energy first, resource quality,
   operational robustness, balanced expert).
3. **Validation** (`validate.py`): against 4 SREP ground stations.


## Key results

- Net specific yield **1,265 to 1,623 kWh/kWp/yr** (capacity factor 14.4 to
  18.5 %); gross resource yield 1,349 to 1,645.
- **Top sites (balanced CSSI):** Meghri and Agarak (Syunik), followed by Gyumri
  (Shirak), Vedi and Ararat (Ararat).
- **Snow bias resolved:** cold snowy plateaus lose 4.9 to 16.4 % of yield to
  snow. Amasia remains strong (6th balanced, 4th resource quality), while Ashotsk
  drops to 13th under operational robustness because it has about 75 snow covered
  days per year.
- Four micro zones: **Premium** (10 sites), High (11), Moderate (29), Marginal (9).
- Validation MAPE **11.35 %**; systematic satellite underestimation corrected by
  factor **1.1419**. Rank correlation on the small benchmark set is weak and is
  reported as a limitation.


## Limitations and next steps

NASA POWER's coarse grid (about 55 km) smooths high albedo volcanic plateaus and
assigns the same irradiance and snow depth to neighbouring sites in one cell, so
the snow gate uses an elevation correction to recover the most important local
contrast. The analysis resolves the climatic and technical pillar with a measured
snow overlay, but not the non meteorological GIS layers. A full siting decision
should also use terrain slope, land use and protected areas, distance to
substations and roads, Global Solar Atlas 250 m irradiance, and local measured
data.


## License

This project is released under the [MIT License](LICENSE).
