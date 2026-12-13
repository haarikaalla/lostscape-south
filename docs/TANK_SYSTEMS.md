# Tank and water-architecture pilot

## Reference scope

The repository contains 18 documented historic/archaeological tank records: Andhra Pradesh 3, Karnataka 9, Kerala 1 and Tamil Nadu 5. This is too small for a historic-tank detector. Separately, an OSM query returned 28,156 unique reservoir/tank reference objects assigned to the nearest in-state grid cell: Andhra Pradesh 3,692; Karnataka 4,972; Kerala 14,874; Tamil Nadu 4,618. All OSM- or imagery-derived objects are **unknown age**. Imagery cannot establish antiquity.

The training pilot uses a reproducible subset of 300 OSM references and 300 spatially separated unlabeled controls per state, plus all 18 documented records. JRC Global Surface Water v1.4 is an independent comparison feature, not an archaeological ground truth. Sources and licences are recorded in `docs/DATA_SOURCES.md`.

## Completed detector and review package

Corrected four-state exports contain 1,218 sampled OSM/documented references and 1,200 spatial controls. Under five-seed spatial GroupKFold evaluation, gradient boosting achieved precision 0.84508, recall 0.81840, F1 0.83110 and PR-AUC 0.91292 at prevalence 0.50372 (`results/tables/tank_detector_spatial_cv_summary.csv`). This measures discrimination of sampled mapped water references from controls. It is not independent tank validation and does not establish antiquity. Polygon IoU is unavailable because the reference extraction is centroid-based.

The author-review package contains 300 unique cases (200 detections and 100 non-detections) plus 30 blinded repeats, with true-colour, NDVI and hillshade panels. It remains unlabelled. Precision must not be reported until the user completes the rubric; any eventual result must be described as author-labelled, single-rater.

## DEM-derived cascade proxy

MERIT Hydro D8 direction and upstream area were sampled for the 1,218 positive references. A directed edge was assigned only to the nearest reference within 30 km that was lower, had equal or greater upstream area, and lay within 45 degrees of the sampled D8 direction. This is a sparse proxy network, not traced hydrological routing.

At removal budgets of 1%, 5%, 10% and 20%, ordering by downstream reach/betweenness affected mean four-state shares of 0.0403, 0.0937, 0.1972 and 0.3160 of sampled references, versus 0.0216, 0.0837, 0.1524 and 0.2797 under 100 random removals (`results/tables/tank_cascade_robustness.csv`). These differences are exploratory. The sample is incomplete, connections are DEM-inferred, and the storage proxy is JRC occurrence multiplied by local depression—not capacity. All outputs remain Evidence Level 1.

Public outputs contain hashed identifiers without tank coordinates. Precise sampled edges and image chips remain under `data/private/`.
