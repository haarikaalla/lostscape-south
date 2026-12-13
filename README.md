# LostScape-South

[![CI](https://github.com/haarikaalla/lostscape-south/actions/workflows/ci.yml/badge.svg)](https://github.com/haarikaalla/lostscape-south/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB.svg?logo=python&logoColor=white)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/code%20license-MIT-green.svg)](LICENSE)
[![Privacy scan](https://img.shields.io/badge/privacy%20scan-passing-0f766e.svg)](tests/test_privacy.py)
[![Evidence level](https://img.shields.io/badge/archaeological%20candidates-field%20verification%20required-orange.svg)](docs/ETHICS.md)

**Navigate:** [Results](#current-preregistered-v3-result) · [Datasets](#real-world-datasets-used) · [Completion](#completion-audit) · [Algorithms](#training-and-evaluation-algorithms) · [Figures and tables](#key-outputs) · [Run locally](#setup) · [Ethics](#data-and-ethics)

![LostScape-South architecture](results/figures/integrated_architecture.png)

LostScape-South is a public-safe, reproducible GeoAI research system for evaluating and ranking **generalized candidates for archaeological field verification** and for screening documented heritage landscapes for modern pressure across Andhra Pradesh, Karnataka, Kerala and Tamil Nadu. Its central finding is methodological: random validation can make archaeological models look much stronger than geographically separated validation, and the size of that effect depends on the task.

The repository contains executable pipelines, aggregate result tables, publication-quality figures, architecture diagrams, tests, provenance and responsible-release controls. The journal manuscript and compiled submission PDFs are deliberately kept local and are not part of the public repository.

| System architecture | Four-state evidence |
|---|---|
| ![Implemented model stack](results/figures/model_stack_architecture.png) | ![Four-state evidence dashboard](results/figures/four_state_evidence_dashboard.png) |

Detailed executable algorithm flows—including the implemented PyTorch CNN/nnPU path and explicitly blocked foundation/segmentation paths—are documented in [`docs/ALGORITHM_FLOW.md`](docs/ALGORITHM_FLOW.md).

The lightweight end-to-end release gate is `make release-check`. It rebuilds the evidence audit, verifies that archaeology and water transfer results contain all four states, hashes every result artifact, runs the test suite and performs the coordinate/privacy scan. Heavier model and Earth Engine stages remain separately resumable.

## Current preregistered V3 result

The strongest supported result is methodological: validation inflation depends on the task and scale. In a matched 50-km experiment with 174 positives per task, 1:3 controls and 100 draws, logistic-regression random-minus-buffered PR-AUC was 0.2869 for archaeological ranking but 0.0328 for water-reference screening. A broad equal-evidence archaeological benchmark used 126 positive 5-km cells per state and showed a smaller gradient-boosting decrease, from 0.5981 to 0.5001. At 225 km, only 7% of archaeological draws met the minimum-positive-per-fold rule, so that magnitude is explicitly unreliable. See [`results/tables_v3/PHASE_LOG.md`](results/tables_v3/PHASE_LOG.md) and [`results/RESULTS_SUMMARY.md`](results/RESULTS_SUMMARY.md).

LostScape-South has not discovered a lost city, empire, burial, tank or settlement. Scores prioritize generalized cells for verification; they cannot establish archaeological identity, date, damage, cultural affiliation or legal status. The requested Prithvi-EO/DINOv2 broad-task and water-segmentation comparisons remain unavailable because matched broad-site patches and polygon masks do not exist in the approved inputs.

[![Open results explorer in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haarikaalla/lostscape-south/blob/main/notebooks/LostScape_South_Results_Explorer.ipynb)

LostScape-South is a reproducible remote-sensing and positive-unlabeled learning framework for ranking **candidates for archaeological field verification** across Karnataka, Andhra Pradesh, Tamil Nadu, and Kerala. It integrates open site inventories, multi-sensor Earth observation, calibrated uncertainty, survey-bias analysis, and conservation risk. It does not claim discovery, and public products generalize unprotected locations to coarse cells.

The practical goal is twofold: help archaeologists decide **where limited survey effort may be most informative**, and help heritage managers identify **which documented areas deserve pressure monitoring first**. The system separates archaeological opportunity from modern-development pressure and records when a sophisticated model fails to outperform a simple baseline.

## Real-world datasets used

Only documented open or approved sources are used. Exact identifiers, date windows, licences, access dates and limitations are maintained in [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) and [`DATASHEET.md`](DATASHEET.md).

| Evidence layer | Dataset actually used | Role | Important limitation |
|---|---|---|---|
| Archaeological inventory | OpenStreetMap/Overpass (ODbL), Wikidata (CC0), ASI-Bhuvan WLM 2018 coordinate compilation, and approved government archaeology lists | Known-site inventory, source-bias audit and withheld-site tests | Documentation is incomplete and uneven; it is not archaeological prevalence |
| Administrative boundaries | geoBoundaries `gbOpen` India ADM1 (CC BY 4.0) | State clipping, transfer tests and public generalization | Boundary choice does not define cultural regions |
| Optical Earth observation | Earth Engine `COPERNICUS/S2_SR_HARMONIZED`, 2019–2026 tank features; Landsat Collection 2 from the 1980s onward | Seasonal indices, water response and historical pressure trends | Cloud, canopy and 10–30 m pixels limit archaeological observability |
| Radar | Earth Engine `COPERNICUS/S1_GRD`, 2019–2026 tank features | VV/VH context and seasonal variability | Radar response is not evidence of archaeological identity |
| Terrain and flow | Earth Engine `USGS/SRTMGL1_003` and `MERIT/Hydro/v1_0_1` | Elevation, slope, aspect, upstream-area/flow-direction proxies and Evidence-Level-1 network screening | DEM routing is not a validated ancient hydraulic network |
| Water comparison | `JRC/GSW1_4/GlobalSurfaceWater`, 1984–2021, plus OSM reservoir/tank references | Independent water persistence features and mapped-reference screening | Most references have unknown age; water presence is not antiquity |
| Rainfall, land cover and built context | `UCSB-CHG/CHIRPS/DAILY`, `ESA/WorldCover/v200`, `GOOGLE/DYNAMICWORLD/V1` | Environmental context, survey-bias and construction-pressure analysis | Context layers may encode accessibility and documentation bias |
| Geology sensitivity | Macrostrat API v2, CC BY 4.0; underlying Chorlton (2007) generalized geology | Coarse lithology sensitivity experiment | Units are thousands of square kilometres; null gain does not exclude local geology |

Raw downloads, exact archaeological coordinates and private patch tensors are excluded from Git. Public tables and maps contain generalized cells or aggregate statistics.

A coordinate-free four-state Earth Engine feature table is released at `data/processed/gee_features_four_states_public.csv.gz`. It contains environmental features for 21,732 grid samples but deliberately excludes coordinates, archaeological labels, source records and predictions. Metadata and upstream dataset identifiers are in `data/processed/gee_features_four_states_metadata.json`; regenerate it with `make gee-public-dataset` when the private exports are available.

## Current status

The public-safe four-state pilot, fine-resolution benchmark and synthetic validation study are complete. The coarse analysis contains 21,732 generalized 5-km cells and 140 observed-positive cells. A separate fine benchmark contains 696 private samples (174 positives and 522 unlabeled controls), 10-m optical/SAR patches and 30-m terrain features. Random splits inflated PR-AUC by 0.3000–0.6285 relative to buffered spatial evaluation. Yet 1,080 seeded synthetic landscapes produced mean inflation of only 0.0170–0.0243; every real-model value exceeded its corresponding simulated 97.5th percentile. The declared autocorrelation and road-recording-bias mechanisms therefore do **not** explain the real magnitude. These are recovery and validation results for documented cells, not evidence of discoveries. See `results/RESULTS_SUMMARY.md` and `docs/progress.md`.

### Completion audit

| Project area | Status | Public evidence |
|---|---|---|
| Four-state inventory, provenance and label gate | Complete for the approved sources | `results/tables/label_counts.csv`, `results/tables_v3/phase2_assignment_counts.csv` |
| Spatial leakage/reality-check benchmark | Complete | `results/tables_v3/phase1_model_runs.csv`, `results/figures/v3_split_inflation.png` |
| Equal-evidence broad four-state experiment | Complete | `results/tables_v3/phase2_model_runs.csv`, `results/figures/v3_broad_equal_n.png` |
| Early-stopped 10-m patch CNN | Complete for the narrow archive; negative/underpowered | `results/tables/converged_cnn_spatial_cv_summary.csv`; strict Tamil Nadu spatial PR-AUC 0.2159 versus 0.25 prevalence |
| Matched archaeology–water contrast at 50 and 225 km | Complete, with failed 225-km archaeology gate reported | `results/tables_v3/phase3_matched_contrast_summary.csv`, `results/figures/v3_matched_task_contrast.png` |
| Calibration, conformal uncertainty, ablations and sanity controls | Complete for implemented models | `results/tables/`, `results/RESULTS_SUMMARY.md` |
| Construction-pressure forecast and survey blind spots | Implemented but provisional | Backtesting shows weak/partial skill; see the forecast and survey-bias tables |
| Water-reference detector and DEM cascade proxy | Pilot complete, Evidence Level 1 | No antiquity or engineered-connectivity claim |
| Fine broad-task foundation-model comparison | Not completed | Matched broad-site 10-m patches and approved pretrained stack are unavailable |
| Water segmentation | Not completed | Available labels are centroids, not polygon masks suitable for IoU training |
| Water-segmentation readiness | Audited | 28,019 of 28,156 OSM reference objects are ways/relations potentially eligible for boundary retrieval, but zero closed geometries or raster masks are verified; no IoU is claimed |
| Temporal discovery holdout, field/expert validation and protected-site gap | Unavailable | Required dates, completed human review, field outcomes or approved polygons are absent |

All requested V3 phases that could be executed from the approved local evidence are complete. Blocked items are retained as explicit unavailable results rather than replaced with synthetic labels or unsupported claims. The detailed phase-by-phase record is [`results/tables_v3/PHASE_LOG.md`](results/tables_v3/PHASE_LOG.md).

The complete public-release and research-readiness assessment is in [`docs/PUBLIC_RELEASE_AUDIT.md`](docs/PUBLIC_RELEASE_AUDIT.md).

## What is genuinely new

- A controlled, public-safe comparison of six model families under random, spatial-block, buffered-block, leave-one-state-out and leave-one-cluster-out evaluation in a four-state South-Indian inventory.
- Explicit measurement of geographic leakage using buffer removal, nearest-training-positive and coordinates-only controls rather than relying only on headline model scores.
- A falsification-oriented simulation study that asks whether autocorrelation and accessibility-biased recording are sufficient to generate the observed optimism. They were not.
- Source-removal tests showing that the apparent megalith benchmark depends heavily on Tamil Nadu and ASI-Bhuvan documentation, which constrains claims of regional generalization.
- Positive–unlabeled learning, calibration and spatial conformal evaluation reported alongside simpler baselines, including null and failed results.
- Privacy-preserving outputs that generalize sensitive archaeological locations while retaining executable tests, aggregate evidence and complete result provenance.

The individual algorithms are established methods. The contribution is the integrated validation and falsification framework, the South-Indian evidence base, and the decision to treat failure under geographic transfer as a result rather than conceal it.

## High-value outcomes

- **Field-verification portfolio:** ten generalized Level-1 candidate zones per state selected using a lower-bound archaeological score and out-of-state documentation propensity. These are not sites until independently reviewed and field-verified.
- **Known-site conservation portfolio:** generalized cells ranked by robust 2025–2030 construction-pressure trend around documented sites. Exact magnitude forecasting has no demonstrated skill over persistence; the ranking recovers 36.4% of the observed top-growth decile in state-holdout backtesting.
- **Survey-bias evidence:** the documentation-propensity model transfers only weakly (weighted ROC-AUC 0.577), but its top-50 lists are stable across seeds. This makes the output useful for designing validation surveys, not for claiming absence.
- **Blind validation:** Hampi/Vijayanagara was excluded with a 75-km training buffer. Recovery was modest (mean PR-AUC 0.284; mean recall 0.213 in the top 10% of test area), providing a realistic benchmark rather than a showcase-only success.
- **Retrospective pseudo-discovery:** twelve dense, multi-class known-site clusters were completely withheld with a 75-km buffer. Mean cluster PR-AUC improved from 0.228 for random ranking to 0.314 for the full model (paired one-sided Wilcoxon p=0.021). Top-10%-area recall improved from 0.103 to 0.223, but that result was weaker (p=0.076). This tests recovery of known clusters, not prospective discovery.
- **Negative results with value:** PU learning did not beat gradient boosting, conformal coverage missed target, SAR added no coarse-scale value, and exact damage-change magnitude was best predicted by persistence.
- **Geology sensitivity:** Macrostrat added no reliable held-out-state or within-state gain. Its units span thousands of square kilometres, so this is a null result for a coarse global layer—not evidence that local lithology is irrelevant.

## What the project does not claim

LostScape-South has not discovered a lost city, empire, burial, tank, or settlement. Coarse remote-sensing susceptibility cannot establish archaeological identity, date, extent, cultural affiliation, or legal status. A real discovery claim requires independent imagery or historical convergence, expert assessment, permitted field verification, and authority review. The machine-readable claim register is `results/tables/candidate_claims_register.csv`.

Documented historical landscapes—including Vijayanagara/Hampi, the Chola monumental centres, Amaravati, and the Muziris heritage region—are included only as authoritative context or known-site validation cases. The model does not infer that any candidate belongs to those polities. See `docs/HISTORICAL_CONTEXT.md` and `results/tables/historical_context_scope.csv`.

## Training and evaluation algorithms

| Component | Algorithms | Purpose |
|---|---|---|
| Archaeological baselines | Regularized logistic regression (MaxEnt-style), random forest, histogram gradient boosting | Comparable state-transfer ranking baselines |
| Main incomplete-label model | Positive–unlabeled random-forest bagging with ensemble uncertainty and calibration | Avoid treating every unrecorded cell as a confirmed absence |
| Uncertainty | Seed ensembles, expected calibration error, spatial split-conformal prediction sets | Separate ranking from confidence and test nominal coverage |
| Spatial validation | Leave-one-state-out, 225-km blocks from empirical variograms, leave-one-land-cover-out, withheld known clusters | Reduce spatial leakage and test transfer |
| Construction pressure | Persistence, linear trend, robust Theil–Sen trend, temporal-context gradient boosting | Benchmark five-year built-pressure ranking before projecting 2025–2030 |
| Survey blind spots | Five-seed random-forest documentation-propensity model with out-of-state predictions | Down-rank well-documented cells and expose possible survey/digitization gaps |
| Interpretation | Ablations, shuffled-label control, distance-to-known-site baseline, failure diagnostics | Test whether apparent skill is plausible and useful |
| Leakage mechanisms | Coordinates-only and nearest-training-positive models; train–test distance diagnostics | Detect geographic memorization and quantify why random splits look optimistic |
| Synthetic stress test | Seeded Gaussian random fields with controlled autocorrelation, prevalence and road-recording bias | Test whether proposed mechanisms reproduce the real split inflation |

```mermaid
flowchart LR
    A[Real open inventories] --> B[EO + terrain + context features]
    B --> C1[LR / RF / gradient boosting]
    B --> C2[PU bagging]
    B --> C3[PyTorch CNN / nnPU]
    C1 & C2 & C3 --> D[Random vs buffered/state/cluster validation]
    D --> E[Calibration + uncertainty + block bootstrap]
    E --> F[Generalized verification and monitoring priorities]
```

## Modern AI, geospatial and reproducibility stack

| Layer | Implemented technology | Role and evidence boundary |
|---|---|---|
| Cloud Earth observation | Google Earth Engine; Sentinel-2 SR, Sentinel-1 GRD, Landsat, DEM, Dynamic World and JRC surface water | Resumable multi-sensor features and time series; imagery alone cannot date or identify archaeology |
| Geospatial engineering | GeoPandas, Shapely, PyArrow, Mercantile and vector-tile parsing | State joins, grids, blocks, distance features and compact cached data |
| Classical ML | scikit-learn logistic regression, random forest and histogram gradient boosting | Strong, interpretable baselines under identical splits |
| Incomplete-label ML | PU bagging and PyTorch nnPU | Avoid assuming that every unrecorded location is a true absence |
| Patch learning | PyTorch early-stopped CNN on 10-m optical/SAR patches; inner spatial validation, five seeds and fixed augmentation | Strict Tamil Nadu spatial PR-AUC was 0.2159 versus 0.25 prevalence. AP/KA/KL held-state tests have only 4/5/6 positives; the Tamil Nadu held-state model trained on only 15 positives. These runs are not evidence of robust state transfer. |
| Reliability | Seed ensembles, bootstrap intervals, ECE and spatial/block-wise conformal prediction | Quantify sampling uncertainty and expose calibration failures |
| Simulation | NumPy/SciPy Gaussian random fields with fixed seeds and saved configurations | Controlled mechanism tests, not synthetic evidence of archaeological sites |
| Water-network pilot | NetworkX plus DEM-derived flow proxies | Evidence-Level-1 cascade screening; no claim of antiquity or engineered connectivity |
| Reproducibility | Python 3.12, pinned packages, Docker, Make, pytest and GitHub Actions | One-command stages, regression tests and privacy checks |

The project does not present an LLM, foundation model or proprietary imagery as archaeological evidence. It does not create synthetic site labels for the real benchmark. Exact package versions are pinned in `requirements.txt`; the executable architecture and limitations are documented in `docs/TECH_STACK.md`.

## Position relative to recent work

Recent archaeological AI includes high-resolution Mask R-CNN mapping, CNN-based LiDAR detection, simulated-training-data pipelines and human-in-the-loop anomaly screening. Those studies demonstrate that modern computer vision can accelerate feature detection when imagery, labels and validation are adequate. LostScape-South addresses a different failure mode: susceptibility maps built from sparse, presence-only inventories can appear powerful under random splitting and then weaken sharply across space.

| Recent direction | What prior work establishes | LostScape-South contribution |
|---|---|---|
| Spatially valid archaeological prediction | Sampling design and autocorrelation can materially alter model performance | Extends the reality check across six models, geographic buffers, source removal, control ratios and a synthetic mechanism study |
| Deep learning for visible structures | Mask R-CNN/CNN pipelines can detect visible structures in high-resolution optical or LiDAR products | Tests a 10-m patch CNN but reports its limited spatial value; it does not imply that coarse imagery identifies site type or age |
| Simulated data for feature detectors | Procedural synthetic objects can reduce dependence on hand-labelled training imagery | Uses simulation for validation-mechanism falsification, not to manufacture archaeological training evidence |
| Human-in-the-loop anomaly screening | Multi-algorithm screening can organize candidate review but still requires archaeological interpretation | Produces generalized review candidates and uncertainty, while keeping evidence at Levels 1–2 until independent verification |
| Survey-visibility and documentation bias | Unequal visibility and sampling effort affect archaeological records | Quantifies state/source concentration and models documentation propensity, but does not equate it with measured field-survey effort |

The verified comparison, DOI links and claim-level limitations are maintained in `docs/NOVELTY_CHECK.md`. This is a scoped review, not a systematic review.

## Requested module status

| Module | Status | Evidence boundary |
|---|---|---|
| Five-to-ten-year site-damage forecast | **Partially implemented** | Backtested 2025–2030 construction-pressure ranking; exact magnitude has no skill over persistence, 2035 is withheld, quarry and actual damage outcomes are unavailable |
| Survey blind spots | **Implemented, provisional** | Out-of-state documentation propensity, lower-bound archaeological score and seed-stability analysis; not measured survey coverage |
| Water-reference and cascade pilot | **Implemented, Evidence Level 1** | 18 records have documented historic context; 28,156 OSM water references remain unknown age. The detector and DEM network cannot establish antiquity or engineered connections |
| Trade routes and river courses | **Not duplicated** | Remains in the Lost Settlements landscape design; no independent reconstructed route/paleo-river layer has yet been ingested |
| Burial cluster size | **Unavailable** | Inventory has subtype labels but no reliable cluster-size field |
| Discovery readiness | **Retrospectively tested** | Full model outperforms random PR-AUC on 12 withheld dense clusters; no prospective candidate is verified |
| Temporal discovery holdout | **Unavailable** | Zero primary records have a defensible discovery/documentation year |
| Local geology | **Still unavailable** | Macrostrat sensitivity is complete but too coarse; GSI 1:50,000 download remains registration-gated |

## Real-world use

- **Survey planning:** compare candidate cells at fixed area budgets and select diverse, low-documentation zones for archaeologist review.
- **Conservation triage:** screen documented-site regions for construction-pressure growth, then check planning records and current imagery before intervention.
- **Evidence-gap design:** identify states, land covers and site classes where new systematic survey would most improve the model.
- **Authority engagement:** provide generalized rankings and reproducible evidence without publicly exposing vulnerable coordinates.
- **Model procurement and peer review:** give researchers a leakage audit and validation checklist before accepting a high archaeological-AI score.
- **Historical-landscape monitoring:** compare documented areas through Landsat/Sentinel time series to prioritize imagery review; change signals indicate pressure, not confirmed heritage damage.

The system should not choose excavation locations autonomously, determine legal protection, infer cultural affiliation, or replace field survey. Its strongest deliverable is a testable, privacy-safe allocation of attention.

## Research-design strengths

The project combines temporal backtesting, spatial transfer, autocorrelation-informed blocks, PU learning, calibration/conformal checks, ablations, negative controls, retrospective pseudo-discovery, explicit survey-bias modelling, fine-resolution patches, synthetic mechanism tests and responsible coordinate generalization. Weak results are retained. The current evidence supports a rigorous methods/reality-check submission. Claims of archaeological discovery, operational precision, antiquity or conservation impact still require independent review and prospective field validation.

### Demonstrated value and AI contribution

The strongest contribution is a reproducible reality-check benchmark showing that random train/test splitting can greatly overstate archaeological susceptibility performance and change the apparent winning algorithm. The project compares logistic regression, random forest, gradient boosting, PU bagging, CNN and nnPU models and adds calibration, conformal uncertainty, geographic transfer, buffer-distance and control-ratio tests. AI ranks generalized areas for field verification and tests whether patterns transfer; it does not assign archaeological identity or age.

Practical outputs support validation design, documentation-bias auditing, survey-budget comparison, cautious candidate prioritization and an Evidence-Level-1 water-reference/cascade screening pilot. The integrated split-inflation, buffer, source-bias and prevalence audit is the principal methodological novelty in this four-state setting. Individual algorithms and remote-sensing water mapping are established methods. No lost city, empire, burial or ancient tank has been discovered, and field/expert verification remains necessary.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
earthengine authenticate
make test
```

Set `gee.project` in `config.yaml` to a registered noncommercial Earth Engine project. `make all` runs all locally available stages; private source tables remain gitignored and must be regenerated or supplied. Earth Engine stages are resumable with `make gee-submit` and `make gee-status`.

## Key outputs

- Generalized probability, uncertainty and provisional risk maps: `results/maps/`
- Complete public artifact catalogue: `results/RESULTS_INDEX.md`
- Implemented-model and evidence-flow diagrams: `results/figures/model_stack_architecture.*`, `docs/ALGORITHM_FLOW.md`
- Four-state archaeology, water and CNN dashboard: `results/figures/four_state_evidence_dashboard.*`
- Water-segmentation geometry audit: `results/figures/water_segmentation_readiness.*`, `docs/WATER_SEGMENTATION_PROTOCOL.md`
- Decision-grade evidence scorecard: `results/figures/release_evidence_scorecard.*`, `results/tables/release_evidence_scorecard.csv`
- Reproducibility manifest with SHA-256 hashes: `results/RESULT_INTEGRITY_MANIFEST.json`
- Five-seed spatial/state evaluation tables: `results/tables/`
- Result-led state profiles and negative findings: `results/state_profiles/HEADLINE_FINDINGS_ATLAS.md`
- Generalized candidate and conservation portfolios: `results/tables/high_value_candidate_portfolio.csv`, `results/tables/high_value_conservation_portfolio.csv`
- Forecast and survey-bias benchmarks: `results/tables/site_damage_forecast_model_comparison.csv`, `results/tables/survey_effort_model_cv.csv`
- Retrospective discovery-readiness tests: `results/tables/pseudo_discovery_summary.csv`, `results/tables/pseudo_discovery_significance.csv`
- Full traceability and unsupported claims: `results/RESULTS_SUMMARY.md`
- Historical context separated from model inference: `docs/HISTORICAL_CONTEXT.md`
- Submission-strength evidence audit and remaining validation gaps: `docs/RESEARCH_READINESS_AUDIT.md`
- Synthetic mechanism tables and real-data overlay: `results/tables/simulation_summary.csv`, `results/tables/simulation_real_overlay.csv`
- Reusable validation checklist: `docs/SPATIAL_VALIDATION_CHECKLIST.md`
- Colab-ready, evidence-traceable results explorer: `notebooks/LostScape_South_Results_Explorer.ipynb`

## Data and ethics

Precise archaeological coordinates and raw responses are gitignored. Public files contain only generalized aggregates. Candidate rankings require archaeologist review and field verification. Do not use this project to locate objects for collection, excavation, tourism promotion, or enforcement without heritage-authority involvement. See `docs/ETHICS.md`, `DATASHEET.md`, and `MODEL_CARD.md`.

## License

Code is MIT licensed. Source datasets retain their original licenses and attribution requirements.

