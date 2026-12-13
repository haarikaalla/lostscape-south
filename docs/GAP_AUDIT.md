# Original-plan gap audit

**Audit date:** 2026-11-11  
**Scope:** status before the course-correction build. “Done” means a reproducible tracked result exists; “partial” means only part of the requested evidence exists; “unavailable” means the necessary approved data or labels do not exist in the repository. No manuscript claims are made here.

## Required-module audit

| Original-plan item | Status | Evidence and reason |
|---|---|---|
| Fine 10 m Sentinel-1/Sentinel-2 patches and CNN | **Unavailable** | No patch tensors, patch-export task, CNN implementation or fine-scale evaluation is tracked. The existing 21,732-cell experiment is a 5-km contextual benchmark. Fine patches must be exported with positive/unlabeled buffers and frozen spatial splits before training. |
| Fine terrain model | **Unavailable** | Existing terrain variables are coarse cell summaries. No 30-m curvature, TPI, local relief, mound/depression feature set or matched fine-terrain experiment exists. Evidence of the current coarse ablation: `results/tables/ablations.csv`. |
| Lithology/geology and leave-one-geology-out transfer | **Unavailable** | No licensed geology layer has been approved or ingested. Recorded explicitly in `results/tables/unavailable_experiments.csv`. Availability and licensing must be reported before download. |
| Megalith-only versus all-site model | **Unavailable** | The inventory contains 174 primary megalithic records, but no like-for-like fine-scale class experiment exists. Counts: `results/tables/label_counts.csv`. |
| Fine-scale nnPU / PU bagging and tuned class prior | **Unavailable** | Coarse calibrated PU bagging exists, but nnPU and a defensible fine-scale class-prior study do not. Coarse result: `results/tables/lostscape_pu_spatial_cv.csv`. |
| Spatial/block-wise conformal correction | **Partial** | Spatial calibration was attempted, but observed-label coverage averaged 0.846 at nominal 0.90 and some folds had no calibration positives. Per-run evidence: `results/tables/conformal_coverage.csv`. A fine-scale block-wise redesign remains required. |
| Lost Settlements verified catalog | **Partial** | Three state-level settlement-mound holdout experiments exist; Kerala is unavailable. There is no reviewed four-state catalog of lost/abandoned/buried/submerged cities or ports, no unlocated-place catalog, and no paleo-route reconstruction. Evidence: `results/tables/lost_settlement_holdouts.csv`, `results/tables/lost_settlement_holdout_limitations.csv`. The proposed catalog must be shown to the user before model use. |
| Convergence zones | **Partial** | Level-1 model-only generalized zones exist, but historical, paleo-river/route, independent settlement, and unlocated-place layers are absent. Therefore no valid convergence randomization test exists. Evidence: `results/tables/convergence_zones.csv`, `results/tables/headline_unavailable_tests.csv`. |
| Survey-efficiency analysis | **Partial** | Sites per 100 km² at 1/2/5/10/20% budgets exists for LostScape-PU and random. Road- and settlement-proximity strategies and confidence intervals are missing. Evidence: `results/tables/survey_efficiency.csv`, `results/figures/survey_efficiency.png`. |
| Temporal discovery holdout | **Unavailable** | Zero of 174 primary records has a defensible discovery/documentation year, so a pre/post cutoff test cannot be estimated. Evidence: `results/tables/unavailable_experiments.csv`. |
| CORONA imagery | **Unavailable pending manual approval/action** | Dataset availability and public-domain status were checked, but no frames were downloaded or georeferenced. EarthExplorer authentication, scene inspection and user approval are required. Evidence: `docs/DATA_SOURCES.md`, `docs/progress.md`. |
| Historical maps | **Unavailable pending approval/rights check** | A Stanford map guide was identified, but no item was downloaded because item-specific reuse rights remain unresolved. Evidence: `docs/DATA_SOURCES.md`. |
| Time-Machine: Chennai south | **Partial** | Landsat 1985–2024 regional spectral trends exist; no CORONA/map feature inventory, georeferencing RMSE, verified feature-loss sample or loss rate exists. Evidence: `results/tables/landsat_pilot_trends.csv`, `results/tables/heritage_loss_availability.csv`. |
| Time-Machine: Tirupati–Srikalahasti | **Partial** | Same limitation: Landsat regional index trend only, not heritage loss. Evidence: `results/tables/landsat_pilot_trends.csv`, `results/tables/heritage_loss_availability.csv`. |
| Time-Machine: Thrissur | **Partial** | Landsat regional index trend only. Its NDBI trend is not evidence of damage to an archaeological feature. Evidence: `results/tables/landsat_pilot_trends.csv`, `results/tables/heritage_loss_availability.csv`. |
| Expert-review sheet and analysis | **Partial** | A blinded 60-cell sheet and analysis script exist, but real Sentinel-2/NDVI/hillshade chips and completed expert ratings do not. Evidence: `results/candidate_review/review_sheet.csv`, `src/eval/review_analysis.py`, `docs/REVIEW_PROTOCOL.md`. No reviewer result is claimed. |
| Protected-site gap analysis | **Unavailable pending approval** | Point-level protection metadata cannot represent protected-area boundaries. No approved authoritative polygon layer is ingested. Evidence: `results/tables/unavailable_experiments.csv`. |

## Components retained as complete coarse evidence

- Public-safe inventory, 21,732 contextual cells, state holdouts, 225-km autocorrelation-informed blocks, baseline/PU models, ablations, privacy checks and CI.
- Hampi/Vijayanagara known-city withholding, twelve dense-cluster retrospective tests, construction-pressure screening, documentation-propensity blind spots, land-cover transfer and state profiles.
- Exact evidence files are indexed in `results/RESULTS_SUMMARY.md`.

## Class prevalence and lift over random

For binary ranking, the expected PR-AUC of a random ranking equals the positive prevalence in that test set. `results/tables/model_lift_over_random.csv` records prevalence, mean PR-AUC and `mean PR-AUC / prevalence` for every currently comparable model/test family. It is generated by `src/eval/lift_over_random.py`.

### Main state-holdout prevalence

| Held-out state | Positive cells / test cells | Random PR-AUC |
|---|---:|---:|
| Andhra Pradesh | 6 / 6,822 | 0.000880 |
| Karnataka | 6 / 7,975 | 0.000752 |
| Kerala | 8 / 1,594 | 0.005019 |
| Tamil Nadu | 120 / 5,341 | 0.022468 |

The strongest mean lift in each main state test was 3.29× in Andhra Pradesh (random forest), 2.92× in Karnataka (random forest), 3.22× in Kerala (histogram gradient boosting), and 4.74× in Tamil Nadu (histogram gradient boosting). The absolute PR-AUC remains low, especially in sparse states; lift does not turn unverified cells into sites.

### Why the twelve-cluster and main tests have different base rates

The main test ranks an entire held-out state, where documented positive cells are extremely rare: prevalence ranges from 0.000752 to 0.022468. The twelve-cluster experiment first selects dense, multi-class known-site clusters and evaluates only cells within a 30-km test radius. Its mean state-level run prevalence ranges from 0.032626 to 0.483304. This enrichment is intentional for testing recovery of known dense landscapes, but it makes cluster PR-AUC values incomparable to statewide PR-AUC without reporting prevalence and lift.

The cluster test also has selection limits: it does not represent isolated sites, unknown landscapes, small burials, canopy-obscured features or prospective discoveries. Random simulated rankings can have mean realized PR-AUC above the theoretical prevalence in small finite test sets; the table therefore reports both theoretical prevalence and the actual random-strategy rows.

## Immediate course-correction gates

1. Fine patch and terrain exports can proceed without changing public privacy rules, using precise inputs only inside `data/private/`.
2. Geology requires a source/license availability report **before download**.
3. The Lost Settlements catalog must be presented for user review **before it is used**.
4. CORONA and historical-map scene/item lists require user approval **before download**.
5. Protected-area data requires approval before scraping or bulk acquisition.
