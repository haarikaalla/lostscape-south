# Earth Engine asset catalogue

Earth Engine supplies environmental and remote-sensing **features only**. Archaeological labels come from OpenStreetMap, Wikidata, ASI-Bhuvan and approved public lists. Water references come from OSM and the 18 documentary inventory records; JRC is a comparison feature. Imagery cannot establish archaeological identity or age.

Core samples use `EPSG:4326` at 5,000 m. Fine/tank samples use the native image projection through `sampleRegions` at 10 or 30 m. Consumers below are repository modules.

| Asset ID | Dates | Scale / CRS | Mask | Reducer / bands | Licence/terms | Consumers | Limitation |
|---|---|---|---|---|---|---|---|
| `COPERNICUS/S2_SR_HARMONIZED` | 2017-03-28–2026-11-10 core; 2019-01-01–2026-11-10 water | 5 km core; 10–30 m fine; EPSG:4326 core | SCL excludes 3, 8, 9, 10, 11 | Jan–Mar and Oct–Dec median/stdDev; B2/B3/B4/B8/B11; NDVI, NDWI, EVI/MNDWI, valid counts | Copernicus Sentinel terms | `gee_submit`, `gee_fine_exports`, `gee_tank_features` | Cloud/canopy and resolution limit visibility; indices do not date archaeology |
| `COPERNICUS/S1_GRD` | 2015-01-01–2026-11-10 core; 2019 onward water | 5 km core; 10–30 m fine | IW mode; requires VV and VH | median/stdDev of VV/VH | Copernicus Sentinel terms | core, fine and water features | Backscatter is not archaeological identity |
| `USGS/SRTMGL1_003` | Static | 30 m native; sampled 5 km/30 m | Source mask; missing unmasked only for export retention | elevation, slope, aspect, local residual/depression/bund proxies, relief, hillshade | NASA/USGS open-data terms | all terrain modules | Voids and 30 m resolution; DEM bund proxy is not verified engineering |
| `UCSB-CHG/CHIRPS/DAILY` | 2015-01-01–2025-12-31 | 5 km, EPSG:4326 | Source validity | temporal mean `precipitation` | CHG/UCSB terms | core contextual features | Long-term mean suppresses extremes |
| `ESA/WorldCover/v200` | 2021 | 10 m native; 5 km sample | Source validity | mosaic, `Map` class | ESA WorldCover terms | land-cover transfer/context | Single-year categorical snapshot |
| `GOOGLE/DYNAMICWORLD/V1` | 2015-01-01–2026-11-10 | 10 m native; 5 km sample | Source probability support | mean `built` probability | Dynamic World terms | built context and pressure | Probability is not construction damage |
| `JRC/GSW1_4/GlobalSurfaceWater` | 1984–2021 | 30 m | Source validity | occurrence, seasonality, recurrence, max extent | Copernicus/JRC terms | water detector/comparison | Water occurrence does not establish tank age or type |
| `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` | 2024 annual image | 10 m native UTM; sampled at existing private points | Provider analysis-ready embedding; mosaic used at UTM boundaries | point sample of `A00`–`A63` | CC BY 4.0; Google and Google DeepMind attribution | `gee_alphaearth_samples`, `alphaearth_probe` | Embeddings are not archaeological labels; present test is narrow and uses unbuffered 225-km groups |
| `MERIT/Hydro/v1_0_1` | Static | 90 m | Missing exported as sentinel | `dir`, `upa` sampled at references | MERIT Hydro terms | cascade proxy | Centroid D8 proxy is not traced hydraulic connectivity |
| `LANDSAT/LT05/C02/T1_L2`, `LE07`, `LC08`, `LC09` | 1984 onward where available | 30 m source; pilot summaries at 1 km | QA_PIXEL cloud/shadow mask in history module | scaled SR bands; NDVI/NDBI/brightness mean/stdDev | USGS Landsat terms | Landsat pilot history | Regional spectral trend is not verified heritage loss |

Exact upstream terms and access dates are also recorded in `docs/DATA_SOURCES.md`. AlphaEarth embeddings were executed only for the narrow benchmark. A small U-Net pilot used the 2024 Sentinel-2 composite and verified OSM-way masks; SegFormer and independent polygon validation remain planned. Prithvi/Clay encoders, CORONA and historical-map ingestion are **Planned, not executed**.
