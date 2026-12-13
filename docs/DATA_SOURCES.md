# Data sources

Access date for Phase 1 sources: **2026-11-10**.

| Dataset | Exact source | Coverage/date range | License / terms | Use |
|---|---|---|---|---|
| OpenStreetMap | Overpass API, `https://overpass-api.de/api/interpreter` | Current database snapshot at access time | ODbL 1.0; attribution required | Archaeological sites, megaliths, tombs, ruins, forts, quarries |
| Wikidata | SPARQL endpoint, `https://query.wikidata.org/sparql` | Current statements at access time | CC0 1.0 | Archaeological/heritage items with coordinates and metadata |
| geoBoundaries | API and `gbOpen` India ADM1 | Current release returned by API | CC BY 4.0 | State boundaries and spatial validation |
| ASI/Bhuvan monument coordinate compilation | `prachatos/asi-wikidata`, `monuments_min.csv`, derived from ASI WLM 2018 and Bhuvan | 2018 compilation; accessed 2026-11-10 | Repository MIT license; upstream ASI/Bhuvan attribution retained | Centrally protected monument inventory and coordinate enrichment |
| ASI centrally protected monuments list | `https://asi.nic.in/pdf/CPM_List.pdf` | Published 2025; accessed 2026-11-10 | Government information; source attribution retained | Official names, localities, districts and protection status validation |
| Tamil Nadu Department of Archaeology | Excavation and district-wise monument pages at `tnarch.gov.in` | Page contents available 2026-11-10 | Government information; source attribution retained | Cross-check of excavation type/year and state-protected sites |
| Kerala Department of Archaeology | 2023 centrally protected monuments PDF | 2023; accessed 2026-11-10 | Government information; source attribution retained | Cross-check of prehistoric umbrella stones and burial caves |
| USGS Landsat Collection 2 | `https://www.usgs.gov/landsat-missions/landsat-collections` | Level-2 surface reflectance from 1982 onward; accessed 2026-11-10 | USGS no-cost open data | Approved historical-change source for pilot areas |
| USGS Declassified Satellite Imagery 1 (CORONA/ARGON/LANYARD) | `https://doi.org/10.5066/F78P5XZM` | 1960–1972; availability must be checked per frame in EarthExplorer | Public domain; existing digital files free, on-demand scans may cost money | Approved availability check; no frames downloaded yet |
| Stanford South Asian Studies map guide | `https://guides.library.stanford.edu/c.php?g=1325856&p=11218656` | Describes 1980s–1990s India 1:50,000 map scans; accessed 2026-11-10 | Item-specific rights must be checked before download/release | Historical-map discovery only; no map downloaded |
| UNESCO World Heritage Centre — Hampi | `https://whc.unesco.org/en/list/241/` | Authoritative property description; accessed 2026-11-10 | UNESCO web terms; attribution retained | Historical context and interpretation of the known-city holdout only |
| UNESCO World Heritage Centre — Great Living Chola Temples | `https://whc.unesco.org/en/list/250/` | Authoritative property description; accessed 2026-11-10 | UNESCO web terms; attribution retained | Historical context only; never used to assign candidate identity |
| Archaeological Survey of India — Amaravati Circle | `https://asi.nic.in/pages/Amaravati-Circle` | Official ASI institutional/site context; accessed 2026-11-10 | Government information; attribution retained | Historical context only |
| Government of Kerala — Muziris Heritage Project | `https://www.keralatourism.org/muziris/muziris-project` | Official heritage-project description; accessed 2026-11-10 | Government information; attribution retained | Historical context only; never used to localize or classify candidates |
| Macrostrat integrated geologic map | API v2 and `https://tiles.macrostrat.org/carto/`; source 154 in southern India | Accessed 2026-11-11; small-scale global bedrock units | CC BY 4.0; Macrostrat and original source attribution required | Approved geology sensitivity experiment; cached privately |
| Macrostrat underlying source 154 | Chorlton (2007), *Generalized Geology of the World*, Geological Survey of Canada Open File 5529, DOI `10.4095/223767` | Global generalized bedrock geology | Reference returned with every Macrostrat feature | Underlying attribution; only three broad classes in the study region |
| GSI BHUKOSH geology | Preferred `Geology 50K — Lithology`, fallback `Geology 2M` | Four-state coverage not yet retrieved | BHUKOSH OGD catalog is under GODL-India; item-level download remains registration-gated | Approved primary geology source, but not acquired or used |
| Sentinel-2 SR Harmonized — core feature grid | Earth Engine `COPERNICUS/S2_SR_HARMONIZED` | 2017-03-28 to 2026-11-10; dry season Jan–Mar and post-monsoon Oct–Dec | Copernicus Sentinel data terms | NDVI, NDWI, EVI medians/variability and valid-observation counts |
| Sentinel-1 GRD — core feature grid | Earth Engine `COPERNICUS/S1_GRD` | 2015-01-01 to 2026-11-10; IW mode, VV/VH | Copernicus Sentinel data terms | Backscatter medians and variability |
| SRTM DEM | Earth Engine `USGS/SRTMGL1_003` | Static approximately 30 m elevation product; accessed 2026-11-10 | NASA/USGS open-data terms; attribution retained | Elevation, slope, aspect and terrain derivatives |
| CHIRPS Daily | Earth Engine `UCSB-CHG/CHIRPS/DAILY` | 2015-01-01 to 2025-12-31 mean used by the core grid | CHG/UCSB data terms; attribution retained | Rainfall context |
| ESA WorldCover v200 | Earth Engine `ESA/WorldCover/v200` | 2021 product; accessed 2026-11-10 | ESA WorldCover terms; attribution required | Land-cover context and transfer strata |
| Dynamic World V1 | Earth Engine `GOOGLE/DYNAMICWORLD/V1` | 2015-01-01 to 2026-11-10 in core features; annual 2016–2025 built probability in pressure backtesting | Dynamic World/Google and partner attribution terms | Built-context feature and construction-pressure history |
| MERIT Hydro | Earth Engine `MERIT/Hydro/v1_0_1` | Static hydrography product; accessed 2026-11-12 | MERIT Hydro licence/attribution terms | Upstream-area and D8-direction proxies for the Evidence-Level-1 tank network pilot |
| Landsat Collection 2 Level 2 archive | Earth Engine `LANDSAT/LT05/C02/T1_L2`, `LANDSAT/LE07/C02/T1_L2`, `LANDSAT/LC08/C02/T1_L2`, `LANDSAT/LC09/C02/T1_L2` | Five-year dry-season periods from 1985 through 2025 in three approved pilots | USGS open-data terms | NDVI, NDBI and bare-soil-index historical pressure trends; not site-loss labels |
| OpenStreetMap water references | Overpass API; `water=reservoir`, `landuse=reservoir`, selected tank-name patterns and water infrastructure tags | Snapshot accessed 2026-11-12; 28,156 unique objects assigned to the nearest in-state grid cell | ODbL 1.0; attribution and share-alike obligations apply to a database release | Tank reference candidates of unknown age; not archaeological labels |
| JRC Global Surface Water v1.4 | Earth Engine `JRC/GSW1_4/GlobalSurfaceWater` | 1984–2021 occurrence, seasonality, recurrence and maximum extent | Copernicus/JRC open data; attribution required | Independent water reference/comparison features for the tank pilot |
| Sentinel-2 SR Harmonized — tank pilot | Earth Engine `COPERNICUS/S2_SR_HARMONIZED` | 2019-01-01 to 2026-11-10; dry and post-monsoon statistics at 30 m sample scale | Copernicus Sentinel data terms | Seasonal NDWI/MNDWI/NDVI and water-frequency features |
| Sentinel-1 GRD — tank pilot | Earth Engine `COPERNICUS/S1_GRD` | 2019-01-01 to 2026-11-10; VV/VH median and variability | Copernicus Sentinel data terms | Radar water/context features |
| AlphaEarth Foundations Satellite Embedding | Earth Engine `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` | 2024 annual 64-dimensional embedding at 10 m; accessed 2026-12-13 | CC BY 4.0; produced by Google and Google DeepMind | Narrow megalith linear-probe and gradient-boosting comparison; embeddings are features, not labels |

## Public derived four-state feature table

`data/processed/gee_features_four_states_public.csv.gz` contains 21,732 coordinate-free environmental rows derived from the core Sentinel-2, Sentinel-1, SRTM, CHIRPS and WorldCover exports. It contains no coordinates, geometry, archaeological labels, source identifiers or predictions. Dataset-specific upstream licences and attribution requirements listed above continue to apply; metadata are in `data/processed/gee_features_four_states_metadata.json`.

Raw API responses and exact queries are cached locally. Precise point data are placed only in gitignored `data/private/`. Public releases use aggregated 10 km cells.

