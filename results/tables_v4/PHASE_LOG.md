# V4 phase log

| Item | Status | Table | Note |
|---:|---|---|---|
| 1 | partially solved | `item01_model_buffer_sweep.csv` | Existing logistic sweep covers 0–100 km; a comparable four-model 225-km rerun is not present. |
| 2 | partially solved | `item02_stratified_inflation.csv` | State/source evidence retained; land-cover and subtype inflation are unavailable on common predictions. |
| 3 | partially solved | `item03_buffer_control_sweeps.csv` | Buffer curve and 1:1/1:3 exist; 1:10 was not run. |
| 4 | unavailable | `item04_basin_ecoregion_holdouts.csv` | No approved basin or ecoregion assignment exists in the current inputs. |
| 5 | partially solved | `item05_ranking_stability.csv` | Top-50 seed stability exists; common cross-model/buffer cell predictions do not. |
| 6 | solved as limited pilot | `water_segmentation_geometry_audit.csv`, `water_segmentation_loso_summary.csv` | 798/800 sampled OSM ways closed; 302 masks retained. Single-seed small U-Net generally did not beat validation-tuned NDWI; Kerala n=14 unreliable. |
| 7 | partially solved | `item07_broad_patches_embeddings.csv`, `alphaearth_probe_summary.csv` | Real 2024 AlphaEarth embeddings evaluated on the narrow sample. Broad-site patches and licensed Prithvi/Clay comparisons remain unavailable. |
| 7a | completed with weak result | `alphaearth_probe_runs.csv` | AlphaEarth probes used five seeds and existing 225-km groups; large variability and unbuffered folds limit inference. |
| 8 | unavailable | `item08_temporal_holdout.csv` | Zero primary labels have a verified discovery/documentation year; OSM edit time is not discovery time. |
| 9 | solved as derived sensitivity | `item09_derived_burial_cluster_size.csv` | Cluster size is algorithmically derived, not a recorded archaeological attribute. |
| 10 | partially solved | `item10_local_geology.csv` | Macrostrat coarse-layer null result retained; no finer approved lithology is locally available. |
| 11 | unavailable | `item11_routes_paleorivers.csv` | No approved independent historical-route or paleo-river layer exists in the current inputs. |
| 12 | partially solved | `item12_inflation_regression.csv` | Existing range/bias regression retained; Moran, clustering and source concentration are not jointly available across independent tasks. |
| 13 | solved | `item13_adversarial_area_applicability.csv` | State-transfer covariate shift measured without coordinates in public outputs. |
| 14 | unavailable | `item14_weighted_conformal.csv` | Existing conformal results are unweighted; no validated covariate-shift weighting scheme was preregistered for these folds. |
| 15 | partially solved | `item15_budgeted_survey_selection.csv` | Random, road, settlement and LostScape strategies exist; common nearest-site row unavailable. |
| 16 | solved for broad four-state class | `archaeology_osm_water_association.csv` | Broad AP/KA/KL/TN counts are 139/326/126/338; all pass n≥20. Karnataka and Tamil Nadu show closer mapped-water context, AP/Kerala null. Narrow megalith remains unreliable in three states. |
| 17 | solved as data-quality diagnostic | `water_cross_sensor_disagreement.csv`, `water_cross_sensor_correlations.csv` | JRC, Sentinel-2, MNDWI and SAR rank agreement quantified by state; disagreement is not classification error without independent truth. |
