# LostScape-South

[![CI](https://github.com/haarikaalla/lostscape-south/actions/workflows/ci.yml/badge.svg)](https://github.com/haarikaalla/lostscape-south/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB.svg?logo=python&logoColor=white)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/code%20license-MIT-green.svg)](LICENSE)
[![Privacy scan](https://img.shields.io/badge/privacy%20scan-passing-0f766e.svg)](tests/test_privacy.py)
[![Evidence](https://img.shields.io/badge/candidates-field%20verification%20required-orange.svg)](docs/ETHICS.md)

LostScape-South is a public-safe GeoAI benchmark for ranking generalized archaeological field-verification candidates and screening documented heritage landscapes across Andhra Pradesh, Karnataka, Kerala and Tamil Nadu. It tests how validation geometry, incomplete labels and documentation bias change apparent model performance. It does **not** claim archaeological discovery.

## Contents

- [Limitations first](#limitations-first)
- [Headline results](#headline-results)
- [Claim–evidence register](#claimevidence-register)
- [Data and methods](#data-and-methods)
- [Technical contribution](#technical-contribution)
- [Four reproduction tiers](#four-reproduction-tiers)
- [Outputs, governance and citation](#outputs-governance-and-citation)

## Limitations first

- No lost city, empire, burial, settlement or ancient tank has been discovered or field-verified.
- Earth Engine provides **features only**. Archaeological labels come from OSM, Wikidata, ASI-Bhuvan and approved public lists; unlabelled cells are not confirmed absences.
- Tamil Nadu and ASI-Bhuvan dominate the narrow megalith labels. AP/KA/KL narrow CNN tests have fewer than 20 positives and are unreliable.
- Water-reference models identify mapped/image-visible water, not antiquity. The cascade output is a DEM proxy, not verified engineered connectivity.
- Construction-pressure ranking is provisional: magnitude does not beat persistence, and actual damage/quarry outcomes are unavailable.
- Temporal discovery holdout, protected-site polygons, expert/field results, verified water masks and burial cluster-size labels are unavailable.
- AlphaEarth embeddings were tested only on the narrow benchmark. Water segmentation is a limited OSM-derived pilot, not independent validation. Broad foundation encoders, CORONA/historical-map reconstruction and independent paleo-route layers are **Planned, not executed**.

## Headline results

| Result | Estimate | Interpretation | File |
|---|---:|---|---|
| Matched 50-km archaeology split inflation | 0.2869 PR-AUC | Random validation was substantially more optimistic than buffered validation | [`phase3_matched_contrast_summary.csv`](results/tables_v3/phase3_matched_contrast_summary.csv) |
| Matched 50-km water split inflation | 0.0328 PR-AUC | Validation geometry affected the more observable water task less | [`phase3_matched_contrast_summary.csv`](results/tables_v3/phase3_matched_contrast_summary.csv) |
| Broad equal-n gradient boosting | 0.5981 random; 0.5001 buffered | Four-state broad benchmark shows a smaller but material spatial gap | [`phase2_model_runs.csv`](results/tables_v3/phase2_model_runs.csv) |
| Narrow early-stopped CNN, strict TN blocks | 0.2159 PR-AUC; prevalence 0.25 | Negative result; no spatial advantage | [`converged_cnn_spatial_cv_summary.csv`](results/tables/converged_cnn_spatial_cv_summary.csv) |
| Water-reference gradient boosting | 0.9129 PR-AUC | Mapped-reference discrimination, not independent tank validation or dating | [`tank_detector_spatial_cv_summary.csv`](results/tables/tank_detector_spatial_cv_summary.csv) |
| Withheld dense-cluster recovery | 0.3142 model; 0.2278 random; p=0.0212 | Retrospective recovery of 12 known clusters, not prospective discovery | [`pseudo_discovery_summary.csv`](results/tables/pseudo_discovery_summary.csv) |
| Pressure magnitude forecast | persistence MAE 0.0121 | No demonstrated magnitude gain over persistence | [`site_damage_forecast_model_comparison.csv`](results/tables/site_damage_forecast_model_comparison.csv) |

Full results, including negative findings and reliability flags, are in [`results/RESULTS_SUMMARY.md`](results/RESULTS_SUMMARY.md).

Known historical reference landscapes—Hampi/Vijayanagara, Amaravati, the Chola monumental centres and Muziris—are documented separately in [`docs/HISTORICAL_CONTEXT.md`](docs/HISTORICAL_CONTEXT.md). None is presented as a new discovery or as a city proven to have vanished from imagery.

| Architecture | Four-state evidence |
|---|---|
| ![Model architecture](results/figures/model_stack_architecture.png) | ![Four-state dashboard](results/figures/four_state_evidence_dashboard.png) |

## Claim–evidence register

| Claim | Evidence strength | Boundary | Files |
|---|---|---|---|
| Validation geometry changes archaeological ranking conclusions | Strong internal validation | Applies to this documented inventory and tested feature space | [`v3_split_inflation.png`](results/figures/v3_split_inflation.png), [`phase1_model_runs.csv`](results/tables_v3/phase1_model_runs.csv) |
| The size of validation inflation depends on the task | Supported at 50 km | The 225-km archaeology gate failed; that estimate is unreliable | [`v3_matched_task_contrast.png`](results/figures/v3_matched_task_contrast.png) |
| Four-state broad transfer is measurable | Supported | State labels reflect documentation, not archaeological prevalence | [`v3_state_transfer.png`](results/figures/v3_state_transfer.png), [`phase2_assignment_counts.csv`](results/tables_v3/phase2_assignment_counts.csv) |
| PU bagging did not outperform gradient boosting in the tested benchmark | Supported negative finding | This rejects the planned improvement claim for the implemented features and splits; it is not a universal result about PU learning | [`significance_tests.csv`](results/tables/significance_tests.csv) |
| Documentation-propensity modelling identifies provisional survey blind spots | Supported as a proxy analysis | Documentation propensity is not directly measured survey effort, so cells remain review priorities rather than verified survey gaps | [`survey_effort_model_cv.csv`](results/tables/survey_effort_model_cv.csv) |
| Known-site construction pressure can be ranked for 2025–2030 review | Supported as a screening workflow | The ranking was backtested, but it is not a probability of physical damage and magnitude did not beat persistence | [`site_damage_forecast_selection.csv`](results/tables/site_damage_forecast_selection.csv) |
| State-transfer features show strong covariate shift | Supported diagnostic | Adversarial ROC-AUC is 0.847–0.978; this measures separability, not archaeological skill | [`item13_adversarial_area_applicability.csv`](results/tables_v4/item13_adversarial_area_applicability.csv) |
| Derived burial/megalith cluster sizes are strongly radius-sensitive | Supported sensitivity finding | DBSCAN clusters are derived analytical units, not recorded archaeological cluster-size attributes | [`item09_derived_burial_cluster_size.csv`](results/tables_v4/item09_derived_burial_cluster_size.csv) |
| AlphaEarth embeddings did not demonstrate a clear narrow-benchmark gain | Supported negative finding | Gradient boosting mean PR-AUC was 0.3148, but the interval overlaps prevalence; unbuffered groups prevent a broad or buffered claim | [`alphaearth_probe_summary.csv`](results/tables_v4/alphaearth_probe_summary.csv), [`v4_alphaearth_probe.png`](results/figures/v4_alphaearth_probe.png) |
| A verified OSM-derived water-segmentation pilot is feasible | Supported limited pilot | 798/800 sampled ways closed and 302 masks passed gates. U-Net usually did not beat NDWI; Kerala has only 14 test patches. Water presence is not antiquity. | [`water_segmentation_loso_summary.csv`](results/tables_v4/water_segmentation_loso_summary.csv), [`v4_water_segmentation.png`](results/figures/v4_water_segmentation.png) |
| Broad documented-site water context is testable in all four states | Supported four-state analysis | AP/KA/KL/TN have 139/326/126/338 positive cells. Karnataka and Tamil Nadu are closer to mapped water; AP and Kerala intervals include zero. Narrow megalith results remain unreliable in three states. | [`archaeology_osm_water_association.csv`](results/tables_v4/archaeology_osm_water_association.csv), [`v4_water_archaeology_landscape.png`](results/figures/v4_water_archaeology_landscape.png) |
| Imagery-derived water and DEM connectivity cannot establish tank antiquity | Supported evidence boundary | The implemented outputs screen water presence and topographic connectivity only | [`candidate_claims_register.csv`](results/tables/candidate_claims_register.csv) |
| Model outputs are field-verification candidates, not archaeological discoveries | Supported release conclusion | No prospective candidate has independent review or field verification | [`candidate_claims_register.csv`](results/tables/candidate_claims_register.csv) |

## Data and methods

Labels and features are deliberately separated:

- **Labels:** OSM/Overpass (ODbL), Wikidata (CC0), ASI-Bhuvan WLM 2018 compilation and approved public archaeology lists.
- **Earth Engine features:** Sentinel-2 SR Harmonized, Sentinel-1 GRD, SRTM, CHIRPS, ESA WorldCover, Dynamic World, JRC Global Surface Water, MERIT Hydro and Landsat Collection 2.
- **Models:** logistic regression, random forest, histogram gradient boosting, PU bagging, PyTorch CNN and nnPU.
- **Evaluation:** random, spatial-block, buffered-block, leave-one-state-out and leave-one-cluster-out splits; seed ensembles, bootstrap intervals, calibration, conformal checks, ablations and negative controls.

Every Earth Engine asset’s ID, dates, scale, CRS, mask, reducer, bands, licence, consumers and limitations are listed in [`docs/EE_ASSET_CATALOG.md`](docs/EE_ASSET_CATALOG.md). Field definitions are in [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md); provenance is in [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md).

## Technical contribution

The repository's contribution is an integrated, public-safe validation system rather than a new universal classifier. It combines incomplete-label learning, buffered spatial evaluation, state and cluster transfer, calibration and conformal diagnostics, AlphaEarth embedding probes, PyTorch patch models, OSM-derived water segmentation, sensor-disagreement analysis and generalized survey/risk decision layers. Every public claim links to a result table, and privacy tests prevent precise archaeological coordinates from entering a release.

Originality and third-party boundaries are documented in [`docs/IP_AND_ORIGINALITY.md`](docs/IP_AND_ORIGINALITY.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Public datasets:

- [`generalized_5km_benchmark.csv.gz`](data/processed/generalized_5km_benchmark.csv.gz): 21,732 coordinate-free cells, primary presence/unlabelled indicator and fixed random/spatial/state split IDs.
- [`gee_features_four_states_public.csv.gz`](data/processed/gee_features_four_states_public.csv.gz): environmental features only; no coordinates, archaeological labels or predictions.

## Four reproduction tiers

### 1. Browse

Open the [results index](results/RESULTS_INDEX.md), [Colab explorer](https://colab.research.google.com/github/haarikaalla/lostscape-south/blob/main/notebooks/LostScape_South_Results_Explorer.ipynb) and [`results/RESULTS_SUMMARY.md`](results/RESULTS_SUMMARY.md). No installation is required.

### 2. Regenerate figures from public aggregates

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make release-assets
make release-check
```

### 3. Rerun on the public generalized 5-km benchmark

Use `data/processed/generalized_5km_benchmark.csv.gz` with its fixed `split_*` columns. Do not retune on held-out blocks. The random fold is diagnostic; buffered/spatial/state results are the defensible estimates. Dataset regeneration from private exports is `make generalized-benchmark`.

### 4. Full Earth Engine pipeline

Register/authenticate a noncommercial Earth Engine project, set `gee.project` in `config.yaml`, then run:

```bash
earthengine authenticate
make gee-submit
make gee-status
make all
```

Exports are resumable and remain private until generalized. Raw imagery, precise sites and private patches are not committed.

## Outputs, governance and citation

- Figures/maps: [`results/figures`](results/figures), [`results/maps`](results/maps)
- Aggregate tables and per-table terms: [`results/tables`](results/tables), [`results/TABLE_LICENSES.csv`](results/TABLE_LICENSES.csv)
- Integrity manifest: [`results/RESULT_INTEGRITY_MANIFEST.json`](results/RESULT_INTEGRITY_MANIFEST.json)
- Ethics/model documentation: [`docs/ETHICS.md`](docs/ETHICS.md), [`MODEL_CARD.md`](MODEL_CARD.md), [`DATASHEET.md`](DATASHEET.md)
- Contribution/security/history: [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md), [`CHANGELOG.md`](CHANGELOG.md)
- IP/originality and upstream notices: [`docs/IP_AND_ORIGINALITY.md`](docs/IP_AND_ORIGINALITY.md), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)

Code is MIT licensed. Data retain upstream terms; `results/TABLE_LICENSES.csv` records the applicable terms or absence of an additional data licence for every result CSV. Cite the software using [`CITATION.cff`](CITATION.cff). Precise archaeological coordinates remain private.
