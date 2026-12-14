# Research-readiness audit

This audit evaluates whether the repository supports a strong remote-sensing/ML research submission. It does not claim acceptance by any journal and is not manuscript text.

## Evidence already complete

| Requirement | Status | Traceable evidence |
|---|---|---|
| Four-state open inventory with privacy protection | Complete, state-imbalanced | `results/tables/label_counts.csv`, `results/tables/label_gate.json` |
| Multi-sensor coarse Earth-observation features | Complete | `results/tables/gee_observation_qa.csv`, `docs/DATA_SOURCES.md` |
| Spatial/state transfer evaluation with fixed seeds | Complete | `results/tables/baseline_spatial_cv.csv` |
| PU learning, calibration, uncertainty, conformal audit | Complete; PU and conformal results are negative/weak | `results/tables/lostscape_pu_spatial_cv.csv`, `results/tables/conformal_coverage.csv` |
| Ablations and sanity controls | Complete at coarse scale | `results/tables/ablations.csv`, `results/tables/sanity_checks.csv` |
| Known-city and dense-cluster withholding | Complete retrospectively | `results/tables/hampi_withheld_case.csv`, `results/tables/pseudo_discovery_summary.csv` |
| Survey-bias and blind-spot screening | Complete but weak | `results/tables/survey_effort_model_cv.csv` |
| Construction-pressure backtest | Complete; useful only for weak ranking | `results/tables/site_damage_forecast_model_comparison.csv` |
| Reproducible public-safe code, tests and CI | Complete | `.github/workflows/ci.yml`, `tests/`, `scripts/run_all.sh` |

## Evidence that remains incomplete

| Gap | Why it matters | Minimum completion standard |
|---|---|---|
| Broad-task 10-m patches and pretrained embeddings | Real AlphaEarth embeddings now exist for the narrow megalith benchmark only | Matched broad labels/patches and licensed Prithvi/Clay weights remain unavailable |
| Independent expert review | Model rank is not archaeological identification | Blinded review of real chips, controls, inter-rater agreement and precision at k |
| Prospective field validation | Retrospective recovery can overestimate operational value | Freeze candidates before permitted survey; report every visited cell and outcome |
| Validated quarry-change labels | Bare ground is not equivalent to quarrying or damage | At least 100 independently checked cells and temporal backtest |
| Protected-area polygons | Point protection flags cannot measure spatial gaps | Licensed authoritative boundaries and documented overlay rules |
| Geology transfer | Lithology may dominate megalith preservation/detectability | Licensed lithology layer and leave-one-geology-out evaluation |
| Historical/CORONA convergence | Independent historical support is absent | Authenticated acquisition, georeferencing residuals, blinded feature protocol |
| Discovery-year temporal holdout | Current labels have no defensible dates | Source-backed documentation years with adequate pre/post sample size |

## V4 completion audit

| Requested gap | Status | Evidence |
|---|---|---|
| Multi-buffer four-model rerun | Partially solved | Existing logistic 0–100 km sweep retained; comparable four-model 225-km metrics are unavailable (`results/tables_v4/item01_model_buffer_sweep.csv`) |
| State/source/land-cover/subtype inflation | Partially solved | State/source counts available; common land-cover/subtype predictions unavailable (`item02_stratified_inflation.csv`) |
| Buffer and control-ratio sweeps | Partially solved | Buffer and 1:1/1:3 rows exist; 1:10 unavailable (`item03_buffer_control_sweeps.csv`) |
| Basin/ecoregion holdouts | Still unavailable | No approved assignment layers (`item04_basin_ecoregion_holdouts.csv`) |
| Ranking stability | Partially solved | Top-50 seed stability exists; cross-model/buffer archive absent (`item05_ranking_stability.csv`) |
| Water segmentation | Limited pilot complete | 302 verified OSM-derived masks; single-seed LOSO U-Net mostly did not beat NDWI; Kerala n=14 unreliable (`water_segmentation_loso_summary.csv`) |
| Archaeology–water landscape association | Complete for broad four-state class | All broad state samples exceed 20 positives; KA/TN associations supported, AP/KL null. Narrow megalith remains sparse; analysis cannot date water or establish causation |
| Multi-sensor water disagreement | Complete as diagnostic | State-stratified JRC/Sentinel/SAR agreement; no layer is treated as independent ground truth |
| Broad patches/embeddings | Partially solved | Narrow AlphaEarth probe executed; broad matched experiment remains unavailable (`alphaearth_probe_summary.csv`) |
| Temporal holdout | Still unavailable | Zero verified years (`item08_temporal_holdout.csv`) |
| Burial cluster size | Solved as derived sensitivity | DBSCAN at 5/10/25 km, explicitly not recorded size (`item09_derived_burial_cluster_size.csv`) |
| Local geology | Partially solved/null retained | Macrostrat null; no approved finer layer (`item10_local_geology.csv`) |
| Routes/paleo-rivers | Still unavailable | No approved independent layer (`item11_routes_paleorivers.csv`) |
| Inflation regression | Partially solved | Existing range/bias regression; requested joint predictors unavailable (`item12_inflation_regression.csv`) |
| Adversarial validation/AOA | Solved | Four-state adversarial ROC-AUC and outside-AOA fractions (`item13_adversarial_area_applicability.csv`) |
| Weighted conformal | Still unavailable | Existing conformal is unweighted; weighting scheme not preregistered (`item14_weighted_conformal.csv`) |
| Budgeted survey selection | Partially solved | LostScape/random/road/settlement comparisons; common nearest-site row absent (`item15_budgeted_survey_selection.csv`) |

The item-by-item log is `results/tables_v4/PHASE_LOG.md`. “Solved” means computable from approved evidence, not externally or field validated.

## Defensible contribution now

The present contribution is a reproducible, privacy-safe evaluation framework that exposes how coarse archaeological susceptibility models behave under state transfer, label incompleteness, spatial autocorrelation, calibration checks, bias correction, withheld known landscapes, and conservation-pressure backtesting. It demonstrates both limited retrospective cluster-recovery value and important failures. It does not yet provide the independent validation required for a prospective archaeological-discovery claim.

## Claim policy

Every quantitative claim must cite a tracked file under `results/`. Historical statements require an authoritative source. Candidate identity, chronology, cultural affiliation, and physical condition are unavailable until independently verified. No journal tier, impact, acceptance, or discovery is claimed.
