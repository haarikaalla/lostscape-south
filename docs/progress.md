# Progress log

## 2026-11-10 — Phase 0 started

- Created the reproducible repository skeleton and configuration.
- Detected Python 3.14.6, Docker 29.7.2, Git 2.55.0, Make, and GitHub CLI.
- GitHub CLI is installed but not authenticated; manual `gh auth login` is required.
- Earth Engine API was absent from the base environment; it is pinned in `requirements.txt`. Manual authentication will be required after installation.
- Verified that Wikidata is reachable. The Overpass status endpoint returned HTTP 406 to a HEAD-like probe; the inventory script uses the supported POST interface and records the response.
- No GitHub repository URL was available; it must be supplied before publication.

## 2026-11-10 — Phase 1 completed; label gate failed

- Queried OpenStreetMap through Overpass separately for Karnataka, Andhra Pradesh, Tamil Nadu, and Kerala; cached the exact queries and local responses.
- Queried Wikidata separately by state and cached the exact SPARQL queries and local responses.
- Used geoBoundaries `gbOpen` India ADM1 boundaries and corrected diacritic-normalized state names before spatial validation.
- Removed records outside the four-state region and deduplicated records within 250 m.
- Produced a private precise inventory (gitignored), a public 10 km cell aggregation, a traceable count table, and a public-safe coarse density map.
- Final deduplicated inventory: 1,140 records. Primary megalithic-burial labels: 46 total — Karnataka 1, Andhra Pradesh 1, Tamil Nadu 39, Kerala 5.
- **LABEL GATE FAILED:** fewer than 100 total primary positives and three provisional blocks have fewer than 30. Modeling is paused pending a user decision.
- Discovery/documentation year coverage is sparse and comes only from available Wikidata inception/date statements; OSM contributed no discovery years. No dates were inferred.
- GitHub remote recorded as `https://github.com/haarikaalla/lostscape-south`; GitHub CLI remains unauthenticated and nothing has been pushed.

## 2026-11-10 — Phase 1 enrichment and authorized continuation

- Added the MIT-licensed `prachatos/asi-wikidata` ASI/Bhuvan coordinate compilation and cross-checked the current official ASI protected-monument list.
- Corrected a caught-before-modeling classifier defect: word-boundary matching now prevents `cistern` from being mislabeled as `cist`.
- Enriched deduplicated inventory: 1,465 coordinate-supported records. Primary megalithic-burial labels: 174 total — Karnataka 5, Andhra Pradesh 4, Tamil Nadu 159, Kerala 6.
- The total-positive threshold now passes, but the per-state/provisional-block threshold still fails outside Tamil Nadu.
- Following explicit user direction to preserve value across all four states and proceed, adopted a hierarchical design: quantitative megalithic modeling where labels support it, a broader archaeological-potential model across all states, and clearly identified sparse-label transfer/case-study results for Karnataka, Andhra Pradesh, and Kerala.
- No locality-only government-list record is promoted to a spatial label unless a defensible coordinate source is available.

## 2026-11-10 — Phase 2 setup and Earth Engine registration

- Registered and verified Google Earth Engine project `lostscape-south-123456`; all configured imagery/climate/land-cover collections responded to live probes.
- Replaced the deprecated Copernicus DEM asset with `USGS/SRTMGL1_003`.
- Added a resumable state/season observation-QA module. Two synchronous full-archive reductions (5 km and 20 km) exceeded the interactive time budget and were cancelled safely; no paid exports or storage tasks were launched.
- Detailed QA remains pending conversion to tiled asynchronous exports. This phase is not marked complete.
- Added a tracked-file privacy scanner for private/raw paths, precise coordinate patterns, credentials and files larger than 10 MiB.

## 2026-11-10 — Phase 2 asynchronous exports submitted

- Submitted four state-tiled 5 km private feature-table exports and one combined scene-metadata QA export to the private Google Drive folder `lostscape_south_private`.
- Feature stack includes dry/post-monsoon Sentinel-2 NDVI, NDWI and EVI medians/variability and valid counts; Sentinel-1 VV/VH medians/variability; SRTM elevation/slope/aspect; CHIRPS rainfall; ESA WorldCover; Dynamic World built probability; and grid-centre coordinates.
- Task IDs are cached under `results/tasks/` and can be monitored with `scripts/gee_task_status.py`.
- These are coarse Tier-1 tabular features. Fine 10 m patches and time-series trend exports remain pending after this resource-safe validation run.

## 2026-11-10 — Phase 2 coarse feature ingestion completed; Phase 3 started

- Retrieved and validated all four completed private Earth Engine tables: 21,732 5-km cells (Andhra Pradesh 6,822; Karnataka 7,975; Kerala 1,594; Tamil Nadu 5,341), 28 columns each, with no missing exported values.
- Joined coordinate-supported megalithic inventory points to cells using the predeclared 3.6-km radius: 140 positive cells (6 Andhra Pradesh, 6 Karnataka, 8 Kerala, 120 Tamil Nadu). Exact coordinates and model tables remain gitignored.
- Ran 60 leave-one-state-out baseline evaluations (3 models x 4 held-out states x 5 seeds) with identical features and splits. Raw per-run results are in `results/tables/baseline_spatial_cv.csv`.
- Results confirm severe sparse-state uncertainty. Aggregate PR-AUC means were 0.0314 (histogram gradient boosting), 0.0257 (random forest), and 0.0113 (regularized logistic); these are observed-label metrics, not verified discovery precision.
- Fine patches, autocorrelation-based block finalization, PU variants, calibration/conformal evaluation, temporal holdout, and risk products remain pending. Phase 2 is complete only for the coarse tabular pilot, not the requested fine-resolution stack.

## 2026-11-10 — Phase 4 coarse PU, uncertainty and conformal experiments completed

- Ran PU bagging with spatially separated calibration blocks for five seeds and four held-out states (20 paired runs); saved raw metrics, uncertainty and private predictions.
- After finalizing 225-km blocks from the Phase-5 variograms and rerunning, coarse PU mean PR-AUC was 0.01502 versus 0.03136 for the best baseline (histogram gradient boosting). The paired Wilcoxon test was not significant (p=0.26110); LostScape-PU therefore does **not** outperform the baseline in this pilot.
- Observed-label split-conformal coverage averaged 0.84622 at nominal 0.90, with mean set size 0.87478. Some calibration folds contained zero positives. The conformal target therefore failed and is not valid evidence of coverage for undiscovered sites.
- Added shuffled-label controls and survey-efficiency tables/figures. Metrics count documented positive cells, not newly field-verified discoveries.

## 2026-11-10 — Phase 5 supported coarse experiments completed

- Sampled empirical feature variograms gave approximate 95%-sill ranges of 87.5–212.5 km; finalized the conservative spatial block size at 225 km and reran block-dependent experiments.
- Completed 120 five-seed ablation runs. Removing terrain caused the largest mean PR-AUC reduction (0.03136 to 0.01524); removing SAR slightly increased mean PR-AUC to 0.03237, so SAR added no demonstrated value at this coarse scale.
- Completed leave-one-WorldCover-class-out tests for five classes with at least five observed positives. These are land-cover transfer diagnostics, not independent discovery validation.
- Temporal holdout is not estimable: zero of 174 primary megalithic records have a defensible discovery/documentation year. Geology transfer remains unrun because no licensed lithology feature has yet been ingested.

## 2026-11-10 — Phase 6 coarse conservation and review products completed

- Trained a five-seed histogram-gradient-boosting ensemble on all coarse cells and generalized predictions to hashed ~10-km public cell identifiers.
- Produced probability, ensemble-uncertainty and provisional risk maps plus per-state top-risk tables. Risk uses only built-probability, cropland and bare-ground proxies; it is not a validated quarry-growth or heritage-loss product.
- Created a blinded 60-cell review sheet (40 high-ranked, 20 controls) and a non-simulating analysis script. Fine Sentinel-2/NDVI/hillshade chips remain pending fine-resolution exports, so expert review must not start yet.
- Protected-site gap analysis remains unavailable because no open protected-area polygon layer has been approved and ingested. Point protection status is not treated as an area boundary.

## 2026-11-10 — Phase 7 in progress: Hampi complete, historical exports complete

- Checked authoritative availability: USGS Landsat Collection 2 provides open Level-2 surface reflectance from 1982 onward. CORONA Declass-1 is public domain (1960–1972), but frames are not georeferenced, existing scans can be hundreds of megabytes, and EarthExplorer login is required.
- Completed a broader-inventory Hampi/Vijayanagara holdout: train cells within 75 km were excluded and 208 cells within 40 km formed the test area, containing 30 known inventory cells. Across five seeds, mean PR-AUC was 0.28390 and mean recall in the top 10% of area was 0.21333. This is modest recovery of documented cells, not discovery.
- Submitted and completed private Landsat five-year dry-season pressure-index exports for the approved Chennai-south, Tirupati–Srikalahasti and Thrissur pilots. The three CSVs are awaiting local retrieval from the private Drive folder before change rates can be computed.
- CORONA georeferencing and historical-map comparison remain pending EarthExplorer authentication, frame availability/quality review, and item-specific map rights checks.

## 2026-11-10 — Phase 7 Landsat analysis and lost-settlement holdouts

- Retrieved the three approved Landsat pilot tables directly into private storage and analysed eight five-year periods spanning 1985–2024. Results are spectral trends with 95% confidence intervals; they are not interpreted as counts of lost heritage features.
- The only pilot NDBI trend whose 95% interval excluded zero was Thrissur (+0.0311 per decade, 95% CI 0.0041 to 0.0581). Cross-sensor/compositing effects and regional averaging prevent causal attribution to built growth.
- Ran spatially buffered blind tests for verified settlement-mound records in Andhra Pradesh, Karnataka and Tamil Nadu. Kerala is marked insufficient data because the verified inventory contains no settlement-mound record. River-only comparison remains unavailable because river distance has not been ingested.

## 2026-11-10 — Headline Findings Atlas generated

- Generated result-led cross-state findings, four state profiles, coarse hotspot tables and Level-1 model-only candidate zones.
- No convergence randomization p-value was computed because no zone currently has two independent evidence layers. Historical, paleo-route and unlocated-place layers are absent; remote-sensing features already used by the model are not double-counted as independent evidence.
- Statewide pressure growth near known sites versus matched random controls and validated quarry growth remain explicitly unavailable.

## 2026-11-10 — Construction-pressure forecast and survey blind spots

- Exported annual 2016–2025 Dynamic World built probability smoothed within 2 km of all 1,465 documented sites at a resource-safe 1-km scale. Precise histories remain private; public rankings use hashed ~10-km cells.
- Backtested 2016–2020 linear trends against observed 2020–2025 change. Overall Spearman rank correlation was 0.2140 and MAE 0.02465 (bootstrap 95% CI 0.02322–0.02624). State rank correlations were -0.0946 Andhra Pradesh, 0.4408 Karnataka, 0.2388 Kerala and 0.0647 Tamil Nadu. The forecast is weak and is released only as a construction-pressure screening layer.
- Quarry forecasting and actual site-damage forecasting remain unavailable because no validated quarry model or longitudinal damage labels exist.
- Ranked 50 generalized survey blind-spot cells per state using model probability divided by one plus open-inventory record count. This is a documentation-density proxy, not measured survey effort; road/accessibility effort remains unavailable.
- Inventory contains only 18 ancient-tank records, so no separate optional water-system model was run. No reliable burial cluster-size labels exist.

## 2026-11-10 — Forecast and blind-spot methodology upgrade

- Replaced the single linear forecast with state-holdout comparison of persistence, linear trend, robust Theil–Sen trend and nonlinear temporal-context boosting.
- Persistence achieved the best weighted MAE (0.01213), demonstrating no skill for exact change magnitude beyond “no change.” Robust Theil–Sen achieved the best weighted top-decile recall (0.36442) and weighted Spearman correlation (0.22962), so it is retained only as a weak conservation-screening rank for 2025–2030. No 2035 result is released.
- Replaced raw documentation counts with a five-seed, leave-one-state-out documentation-propensity model. Weighted ROC-AUC was 0.57657; the correction is weak, although top-50 candidate ranks were stable across seeds (mean pairwise Jaccard 0.905–0.976).
- Generated separate public-safe portfolios for Level-1 field-verification candidates and known-site conservation screening. No zone was promoted to discovery, city, empire or Evidence Level 2.

## 2026-11-10 — Retrospective pseudo-discovery experiment

- Selected up to three dense, multi-class DBSCAN clusters per state using a predeclared 10-km clustering radius and minimum four records/two classes; twelve clusters were available.
- Excluded each complete cluster and a 75-km training buffer, then ranked a 30-km test area across five seeds. Compared with 100 random rankings per cluster and distance to remaining known sites.
- Full-model mean cluster PR-AUC was 0.31421 versus 0.22783 for random (paired one-sided Wilcoxon p=0.02124). Top-10%-area recall was 0.22313 versus 0.10272, but p=0.07568.
- The test supports limited retrospective recovery of dense known clusters. It does not validate isolated-site discovery and does not convert any current candidate into an archaeological discovery.

## 2026-11-10 — Historical-context and research-readiness audit

- Added authoritative, source-backed context for Hampi/Vijayanagara, Amaravati, the Great Living Chola Temples and the Muziris heritage landscape.
- Kept historical identity strictly separate from model inference: only Hampi is used as a known-city withholding test; the other entries are contextual and cannot label candidates.
- Added a research-readiness audit distinguishing completed spatial/PU/backtesting evidence from required fine-patch, expert-review, prospective-field, quarry, protection, geology and historical-convergence validation.
- Rejected source-free “lost empire” claims. No candidate has archaeological identity, chronology or cultural affiliation without independent verification.

## 2026-11-11 — Course-correction Step 0 gap audit

- Audited the original fine-scale, geology, Lost Settlements, convergence, survey-efficiency, temporal, historical, review and protection requirements against tracked evidence.
- Added a reproducible prevalence and PR-AUC lift table covering the current main state, Hampi, dense-cluster, settlement-mound and land-cover tests.
- Confirmed that the twelve-cluster experiment has a deliberately enriched base rate and cannot be compared directly with statewide PR-AUC without prevalence or lift.
- No geology, CORONA, historical-map or protected-area download was initiated; their approval gates remain active.

## 2026-11-11 — Macrostrat geology sensitivity complete

- Acquired the approved Macrostrat CC BY 4.0 vector tiles privately and recorded API, source, checksum and licence metadata. GSI BHUKOSH remained registration-gated and inaccessible, so no GSI layer was used.
- Found only 5–13 distinct map units and three broad lithology classes per state; median mapped-unit intersections span 3,550–10,581 km².
- Completed with/without-geology state transfer for megalith-only and all-site labels, five seeds and 1,000-iteration stratified bootstrap intervals.
- Completed state-only, geology-only, state-plus-geology, full remote-sensing and combined proxy checks plus within-state block comparisons.
- No reliable incremental geology gain was observed. This does not rule out local geological controls because Macrostrat is too coarse.
- Confirmed severe source concentration: 150 of Tamil Nadu's 159 precise megalith records are from ASI-Bhuvan-WLM2018.

## 2026-11-12 — Fine-scale terrain, patch, PU, conformal and accessibility experiments

- Completed 30-m terrain extraction and 10-m, 64×64 Sentinel-2/Sentinel-1 patch parsing for 696 private samples with a 3:1 unlabeled ratio and fixed spatial blocks.
- Under strict Tamil Nadu spatial blocking, the CNN achieved PR-AUC 0.25444 and nnPU 0.26161 against prevalence 0.25; both intervals were wide and neither demonstrates robust spatial generalization.
- Fine PU bagging achieved PR-AUC 0.25750. Block-wise conformal coverage was 0.94457 for PU bagging but required mean set size 1.80352; nnPU coverage was 0.79118 against nominal 0.90.
- Built a private blinded 60-chip expert-review package with top-ranked, middle/low rank and known-site controls. No reviewer labels or results were simulated.
- Added OSM major-road and named-settlement proximity baselines from 1,692,986 road vertices and 84,215 settlement points. Raw locations remain private; public tables contain aggregate efficiency and spatial-block bootstrap intervals.
- All 11 repository tests passed. Private patches, accessibility coordinates, reviewer keys and exact locations remain ignored by git.

## 2026-11-12 — Part A reality-check benchmark complete

- Ran six model families under random-point, 225-km spatial-block, 25-km-buffered spatial-block, leave-one-state-out and leave-one-cluster-out designs with five seeds and identical samples.
- Random-minus-buffered-spatial PR-AUC inflation ranged from 0.3000 to 0.6285 for the five models that learned under random splitting; nnPU remained below prevalence in both designs.
- Removing the 25-km buffer increased spatial PR-AUC by 0.0077–0.0404, demonstrating residual local optimism without a buffer.
- Added prevalence, random PR-AUC, lift, bootstrap intervals and fewer-than-20-positive reliability rules to the unified table.
- Quantified source bias: Tamil Nadu supplies 159/174 positive labels and ASI-Bhuvan supplies 163/174. OSM and Wikidata source holdouts are statistically unreliable due to four and seven positives.
- Added the requested negative-results table and five journal-ready figures in PNG, PDF and SVG.

## 2026-11-12 — Part B1 tank references and B2 export submission

- Counted 18 documented tank records: Andhra Pradesh 3, Karnataka 9, Kerala 1 and Tamil Nadu 5. These remain the only records with documentary historical context.
- Retrieved 28,156 unique OSM reservoir/tank reference objects under ODbL: Andhra Pradesh 3,692, Karnataka 4,972, Kerala 14,874 and Tamil Nadu 4,618. Every OSM object is labeled unknown age.

## 2026-11-12 — Tank detector, author-review package and cascade proxy

- Completed corrected four-state GEE features for 2,418 samples and a five-seed spatially blocked tank-reference benchmark. Gradient boosting reached PR-AUC 0.91292 and F1 0.83110, but this is mapped-reference discrimination rather than independent validation.
- Built 330 review rows covering 300 unique cases and 30 blinded repeats. The sheet is intentionally unscored; no reviewer result was simulated.
- Sampled MERIT Hydro flow direction/upstream area for 1,218 references and ran an Evidence-Level-1 DEM cascade vulnerability proxy. Connectivity-ordered removal affected a larger downstream share than random removal, especially at the 10% budget (0.1972 versus 0.1524 averaged across states).
- Added native PNG/PDF/SVG figures and public tables without coordinates; precise edges and image chips remain private.
- Created a fixed pilot sample of 300 OSM references and 300 spatially separated unlabeled controls per state, plus the 18 documented records.
- Two direct Earth Engine computations timed out. Submitted four resumable state batch exports for Sentinel-2, Sentinel-1, JRC Global Surface Water and terrain features. Detector metrics remain unavailable until those real exports finish.

## 2026-12-11 — Synthetic spatial-validation mechanism study

- Audited the apparent 0.3854 versus 0.3363 logistic discrepancy: the former is pooled-fold PR-AUC within seed, while the latter is an unweighted fold mean. Added an explicit provenance table and manuscript explanation.
- Completed 1,080 seeded Gaussian-random-field landscapes (30 replicates per 36 settings) and 19,440 model-design evaluations across four autocorrelation ranges, three road-recording bias strengths and three positive counts.
- Added logistic regression, random forest, gradient boosting, PU bagging, coordinates-only and nearest-training-positive models under random, block and buffered-block evaluation.
- The simulation did not reproduce the observed real-data inflation. Mean synthetic inflation was 0.0170-0.0243, and all real values exceeded their simulated 97.5th percentiles. Simple range/bias regressions had R-squared 0.0167-0.0276.
- Real proximity baselines showed severe spatial memorization, but the declared simulation mechanisms were insufficient to explain its magnitude. Claims were weakened accordingly.
- Moved the water-system analysis to the supplement and added a reusable one-page validation checklist.

## 2026-12-11 — Evidence-led repository positioning update

- Updated the README to distinguish the genuinely novel validation/falsification contribution from established archaeological prediction, deep-learning detection and water-mapping methods.
- Added a technical-stack document covering Earth Engine, multi-sensor features, classical ML, PU learning, PyTorch patch models, reliability checks, simulation, network analysis and public-coordinate safeguards.
- Extended the scoped novelty comparison with verified 2025–2026 work on Mask R-CNN structure mapping, LiDAR deep learning, open-data survey visibility, simulated training data and human-in-the-loop anomaly screening.
- Made the failed synthetic reproduction prominent: it strengthens the warning about random splits but prevents attribution of the real inflation to the simulated mechanisms alone.
- Retained explicit boundaries: no discovery, antiquity, cultural-affiliation, legal-status, expert-validation or field-validation claims.

## 2026-12-11 — Colab evidence explorer

- Added a Colab-ready notebook that rebuilds the principal public results directly from committed CSV tables without accessing private coordinates.
- Added runtime schema checks so missing files or columns stop execution instead of producing placeholder or fabricated values.
- Integrated spatial-inflation, simulation, source-bias, pressure-backtest, survey-efficiency, tank-reference and cascade-proxy evidence in one reproducible view.
- Marked ancient-well detection unavailable because the inventory lacks a sufficiently documented independent well-label set.
- Kept water-system outputs explicitly separate from claims of antiquity, archaeological identity and engineered connectivity.

## 2026-12-11 — Four-state paper synthesis and exportable Colab figures

- Updated the Colab notebook to save four figures as 300-dpi PNG plus PDF and three result tables, with an automatically generated output manifest.
- Added a four-state evidence synthesis to the paper: complete inventory counts, state reliability boundaries, withheld-cluster recovery, pressure-ranking backtesting and provisional survey-blind-spot performance.
- Compared the regional 10-m susceptibility task with verified 2025–2026 work on WorldView-3 Mask R-CNN, airborne-LiDAR CNN detection and simulated training objects, while explaining why their evidence scopes differ.
- Expanded the archaeologist-facing use case to model rejection, survey-budget design, deliberately diversified validation, pressure triage and uncertainty-aware field-review portfolios.
- Explicitly recorded that historical Landsat trends are not heritage-loss counts and that no adequate ancient-well labels exist.
- Rebuilt and visually inspected the Springer-format manuscript; no clipping, overlap, broken figures or unresolved citations were observed.

## 2026-12-11 — Final integrated four-state manuscript

- Built one 21-page Springer-format main paper plus a four-page evidence supplement integrating every completed research stream under a task-specific heritage GeoAI architecture.
- Expanded the related-work comparison across predictive archaeology, spatial validation, deep learning, presence-only bias, tank mapping and heritage monitoring, and added an explicit prior-work--gap--evidence matrix that distinguishes locally addressed, partly addressed and still-open claims.
- Included all four states through the broad inventory, state/source reliability audit, balanced water-reference experiment, cascade sensitivity, survey allocation and pressure monitoring.
- Retained the complete archaeological reality check, simulation, Hampi and withheld-cluster tests, PU/CNN/nnPU negatives, conformal results, ablations and coarse-geology null result.
- Added a reproducible architecture diagram and a companion supplement covering all completed, negative and unavailable experiments with result-file provenance.
- Kept archaeological opportunity, mapped-water confidence and modern pressure as separate evidence targets; no ancient-water, discovery or damage claim was introduced.

## 2026-12-12 — Validation-geometry Q1 revision

- Reframed the main study around task-dependent validation geometry, with archaeology primary and mapped-water-reference screening as the contrast task.
- Added staged four-state class/source counts, a residual 250-m/name duplicate audit, repeated-block sensitivity with block-resampled intervals, paired nearest-positive tests, matched water random/block/buffer/state-holdout evaluation and an 18-record documentary-source stress test.
- Added three reproducible revision figures, an unavailable-claims register, Zenodo-ready metadata, an 18-page revised main PDF and a four-page supplement.
- Retained the finding that the narrow megalithic class is unreliable in three states. Equal-evidence DL, foundation embeddings, polygon segmentation and external replication were not claimed because approved inputs are absent.

## 2026-12-12 — v3 Phase 0 preregistration

- Froze the v3 metrics, models, split geometries, block sizes, buffers, control ratios, seeds, spatial-block bootstrap, source-removal tests, extended simulation and decision rules before running any v3 experiment.
- Created an isolated `results/tables_v3/` area. Existing v1/v2 results and the manuscript remain unchanged during Phases 0--4.

## 2026-12-13 — Four-state public evidence and convergence-controlled CNN audit

- Added a public-safe four-state dashboard spanning broad documented-site transfer, water-reference transfer and the narrow patch CNN; the panels remain explicitly separate tasks.
- Trained a small PyTorch CNN with learning-rate selection and early stopping on inner spatial validation, deterministic augmentation and five fixed seeds. Test folds were never used for tuning.
- The strict Tamil Nadu spatial result was negative (mean PR-AUC 0.21592 versus 0.25 prevalence). Andhra Pradesh, Karnataka and Kerala state holdouts contain only 4, 5 and 6 positive patches; the Tamil Nadu holdout trains on only 15 positives. These results do not establish deep-learning transfer.
- Added a complete public results index, executable architecture/algorithm diagrams and explicit unavailable status for foundation encoders and water segmentation.

## 2026-12-13 — Water-segmentation evidence gate

- Audited the existing 28,156-object OSM water-reference archive without downloading new data.
- Found 28,019 way/relation objects potentially eligible for boundary retrieval across all four states, but the stored archive contains centroids only.
- Added a coordinate-free readiness table, publication-quality figure and a leakage-safe polygon-to-mask/U-Net protocol. Pixel-level IoU remains unavailable until real closed geometries and matched raster masks exist.

## 2026-12-13 — End-to-end public release gate

- Added a lightweight `make release-check` workflow that rebuilds the evidence audit, enforces four-state archaeology and water-transfer coverage, runs 21 tests and executes the privacy scan.
- Added an evidence-strength scorecard that separates internally validated, provisional, Evidence-Level-1 and unavailable capabilities.
- Added a SHA-256 integrity manifest covering 239 public result artifacts so figures and tables can be checked against the released files.

## 2026-12-13 — Public four-state Earth Engine feature dataset

- Released 21,732 coordinate-free environmental feature rows: Andhra Pradesh 6,822, Karnataka 7,975, Kerala 1,594 and Tamil Nadu 5,341.
- Included 24 derived optical, SAR, terrain, rainfall, built-context and land-cover attributes per row with source identifiers and regeneration code.
- Excluded coordinates, geometries, archaeological labels, source records and predictions. Added automated state/count/privacy tests.

## 2026-12-13 — Compact README and public fixed-split benchmark

- Reduced README duplication to one headline-results table and one claim–evidence–file table; moved limitations to the top and added four reproduction tiers.
- Published a coordinate-free 21,732-row 5-km benchmark with fixed random, 50-km, 100-km, 225-km and state split IDs only after the privacy scan passed.
- Added a data dictionary, complete Earth Engine asset catalogue, per-table terms register, changelog, security and contribution guidance.

## 2026-12-13 — V4 existing-evidence extension

- Produced a table, PNG/PDF/SVG figure and phase-log status for each of 15 requested V4 items.
- Added real four-state adversarial validation and area-of-applicability diagnostics. Adversarial ROC-AUC ranges from 0.847 to 0.978, confirming substantial state covariate shift; Kerala has the largest outside-AOA fraction (0.290).
- Added DBSCAN burial/megalith cluster-size sensitivity at 5, 10 and 25 km. Values are explicitly derived and highly radius-dependent, not recorded archaeological cluster sizes.
- Retained existing buffer, control-ratio, source, stability, geology, inflation-regression and survey-budget evidence. Missing common predictions, masks, years, layers, embedding exports and weighted-conformal design are marked partial or unavailable.

## 2026-12-13 — AlphaEarth embedding comparison

- Exported the 2024 64-band AlphaEarth Satellite Embedding for 696 existing private sample locations; coordinates remain gitignored.
- Ran five-seed linear and gradient-boosting probes with the existing 225-km spatial groups and produced public aggregate tables and a three-format figure.
- Marked the result partial: the broad-site patch task and genuinely buffered foundation-encoder comparison remain unavailable.

## 2026-12-13 — Water-boundary segmentation pilot

- Retrieved a deterministic four-state pilot of 800 already approved OSM reservoir ways through the read-only API; 798 were valid closed polygons.
- Built 302 usable private 64×64 Sentinel-2/mask pairs after imagery and mask gates (AP 98, KA 96, KL 14, TN 94).
- Evaluated a small early-stopped U-Net against a validation-tuned NDWI baseline using leave-one-state-out tests. The U-Net generally did not beat NDWI; Kerala is unreliable at n=14.
- Public results contain aggregate metrics and a non-geolocated example only. They establish mapped-water boundary screening, not antiquity or archaeological identity.

## 2026-12-13 — Water landscape association and disagreement

- Added matched documented-site versus control distances to mapped OSM water, controlling within state, land cover and elevation strata and matching built context.
- Only Tamil Nadu meets the ≥20-positive reliability gate; AP, Karnataka and Kerala remain explicitly unreliable.
- Added four-layer, state-stratified rank disagreement for JRC occurrence, Sentinel-2 water frequency, post-monsoon MNDWI and Sentinel-1 backscatter.
- Interpreted both as landscape/data-quality diagnostics, never as antiquity, discovery or causation.

## 2026-12-14 — Four-state broad water-context analysis

- Reused the preregistered broad documented-site assignment to avoid the narrow megalith sample-size failure.
- All four states exceed the reliability gate (AP 139, KA 326, KL 126, TN 338 positive cells).
- Karnataka and Tamil Nadu show closer mapped-water context after matching; Andhra Pradesh and Kerala are null results.
- Preserved the narrow-class results separately and did not reinterpret modern OSM water as ancient infrastructure.

