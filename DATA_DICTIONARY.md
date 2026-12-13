# Data dictionary

## Public benchmark tables

### `data/processed/generalized_5km_benchmark.csv.gz`

| Field | Type | Meaning |
|---|---|---|
| `public_cell_id` | string | Opaque deterministic identifier; cannot be used to recover coordinates |
| `state` | category | Andhra Pradesh, Karnataka, Kerala or Tamil Nadu |
| `label_positive` | integer | 1 = documented primary megalith occurs in the private source cell; 0 = unlabelled, not a confirmed absence |
| `distance_to_known_megalith_km` | float | Distance-derived baseline feature computed privately; public coordinates are absent |
| `dry_*`, `post_*` | float | Seasonal optical medians, variability and valid-observation counts |
| `vv_*`, `vh_*` | float | Sentinel-1 backscatter median and variability |
| `elevation_m`, `slope`, `aspect` | float | SRTM terrain attributes |
| `rain_daily_mean_mm` | float | CHIRPS daily-mean rainfall over the configured period |
| `worldcover` | integer | ESA WorldCover class code |
| `built_probability` | float | Mean Dynamic World built-class probability |
| `split_random_5fold` | integer | Fixed 0–4 diagnostic split; unsuitable for headline spatial claims |
| `split_block_50km`, `split_block_100km`, `split_block_225km` | string | Opaque fixed spatial group IDs |
| `split_state_holdout` | category | Fixed leave-one-state-out grouping |

### `data/processed/gee_features_four_states_public.csv.gz`

Coordinate-free environmental-only version of the feature table. It excludes `label_positive`, distance-to-site features and all split geometry. `public_cell_id` is an opaque identifier. Its feature fields follow the definitions above.

## Missing values and units

Earth Engine sentinel value `-9999` is converted to missing before publication. Continuous features are rounded to five decimal places. Sentinel-1 values are in the source GRD backscatter representation; spectral indices are dimensionless; elevation is metres; slope/aspect are degrees; rainfall is millimetres per day.

## Result tables

Every CSV under `results/tables/` and `results/tables_v3/` has a row in `results/TABLE_LICENSES.csv`. Metric columns follow scikit-learn definitions unless a table-specific metadata or scope file says otherwise. `PR-AUC` is average precision; `lift` is PR-AUC divided by test prevalence. `reliable_n_ge_20=false` means the test has fewer than 20 observed positives and is not statistically reliable.

## Privacy boundary

No public table contains precise archaeological coordinates, names linked to coordinates, geometries or private review keys. The public cell table supports reproducible model comparison with fixed split IDs, not reconstruction of site locations.
