# Technical stack and reliability boundaries

## Purpose

This project uses modern geospatial computation and machine learning to rank generalized areas for survey or monitoring. The stack is designed around spatial validation, uncertainty and reproducibility. It is not an automated archaeological identification system.

## Implemented stack

| Function | Implementation | Reliability measure |
|---|---|---|
| Multi-sensor feature engineering | Google Earth Engine with Sentinel-2 SR, Sentinel-1 GRD, Landsat, elevation, land-cover and water products | Dataset IDs, dates, scales and availability are recorded; exports are tiled and resumable |
| Vector and raster geography | GeoPandas, Shapely, Mercantile, Mapbox vector tiles and PyArrow | Region checks, generalized grids, deterministic caching and leakage buffers |
| Tabular prediction | Regularized logistic regression, random forest and histogram gradient boosting in scikit-learn | Identical split definitions, fixed seeds, bootstrap intervals and prevalence-adjusted lift |
| Positive–unlabeled learning | Random-forest PU bagging and PyTorch nnPU | Avoids calling unlabeled cells confirmed absences; compared directly with ordinary baselines |
| Patch prediction | PyTorch convolutional network on 64×64, 10-m optical/SAR patches; early stopping on an inner spatial fold, learning-rate selection without test access, deterministic flips and five seeds | Strict Tamil Nadu spatial PR-AUC was below prevalence; state-transfer runs outside Tamil Nadu have fewer than 20 positive test patches and Tamil Nadu transfer has only 15 training positives |
| Analysis-ready satellite embeddings | 2024 AlphaEarth Foundations Satellite Embedding, linear probe and histogram gradient boosting | Narrow 225-km-group test only; PR-AUC intervals overlap prevalence, so no clear gain is claimed |
| Water-boundary segmentation | Small PyTorch U-Net on verified OSM-way masks and 2024 Sentinel-2 patches; validation-tuned NDWI comparator | Leave-one-state-out evaluation; U-Net wins only in Tamil Nadu, Kerala `n=14` is unreliable, and OSM-derived masks are not independent truth |
| Cross-sensor water diagnostics | State-normalized JRC occurrence, Sentinel-2 frequency, post-monsoon MNDWI and Sentinel-1 backscatter ranks | Disagreement is reported as QA evidence rather than classification error; no sensor is treated as ground truth |
| Probability reliability | Calibration, expected calibration error and spatial/block-wise conformal sets | Empirical coverage is reported even when it misses the nominal target or sets become uninformative |
| Mechanism simulation | Seeded Gaussian random fields with controlled spatial range, sample size and road-recording bias | Configurations, seeds and aggregate outputs are saved; synthetic results are never treated as site evidence |
| Network screening | NetworkX on DEM-derived downstream proxies | Described as a cascade vulnerability proxy without gauge, capacity or engineering validation |
| Reproducible delivery | Python 3.12, pinned requirements, Docker, Make targets, pytest and GitHub Actions | Automated metric, split, conformal and coordinate-privacy tests |

## Why the AI is useful

The system compresses large multi-sensor landscapes into transparent, testable rankings. It can help allocate limited review effort, identify poorly documented geographic regimes, compare survey strategies at fixed budgets and prioritize known-site regions for pressure monitoring. Its main scientific value is diagnostic: it reveals when a model is learning geographic proximity or documentation patterns instead of transferable archaeological relationships.

## What the AI cannot establish

- Archaeological identity, period, cultural affiliation or legal status.
- Whether a remote-sensing anomaly is anthropogenic.
- Whether a water body or earthwork is ancient.
- Whether mapped construction pressure caused physical heritage damage.
- Whether an unrecorded cell truly lacks prior survey.

## Reliability controls

1. Random-split scores are never used alone.
2. Spatial blocks, geographic buffers, state holdouts and cluster holdouts test transfer.
3. Coordinates-only and nearest-positive baselines expose spatial memorization.
4. All scores include prevalence, random-baseline PR-AUC and bootstrap uncertainty where available.
5. Test sets with fewer than 20 positives are flagged statistically unreliable.
6. Shuffled labels, ablations, source removal and synthetic stress tests challenge favorable interpretations.
7. Public outputs generalize sensitive coordinates, and automated tests scan tracked files.
8. Unsupported outputs remain explicitly unavailable rather than being imputed or simulated.

## Current technical conclusion

The sophisticated models do not consistently outperform simpler baselines under strict geographic transfer. AlphaEarth embeddings do not demonstrate a clear narrow-benchmark gain, and the small U-Net usually does not beat validation-tuned NDWI across states. The synthetic study also fails to reproduce the extreme real split inflation from autocorrelation and road-recording bias alone. The safe conclusion is that documentation concentration, local proximity and mechanisms not represented in the simulation materially affect the benchmark. This strengthens the project as a validation and decision-support study while weakening any claim of deployment-ready archaeological identification.
