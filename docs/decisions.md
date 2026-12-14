# Decision log

## D001 — Public coordinate protection

**Date:** 2026-11-10  
**Decision:** Store source coordinates only under `data/private/`, which is gitignored. Public inventory products contain 10 km grid identifiers and aggregated counts, never exact point coordinates.  
**Reason:** Archaeological locations can create looting and disturbance risk. The public artifacts must remain useful for coverage assessment without exposing locations.

## D002 — Initial boundaries and blocks

**Date:** 2026-11-10  
**Decision:** Use geoBoundaries `gbOpen` ADM1 polygons for India and select Karnataka, Andhra Pradesh, Tamil Nadu, and Kerala. Treat states as provisional Phase-1 blocks only.  
**Reason:** Final modeling blocks must be set after label distribution and autocorrelation are observed. geoBoundaries provides an open, versioned boundary API.

## D003 — Inventory semantics

**Date:** 2026-11-10  
**Decision:** OSM and Wikidata records are evidence of documentation, not ground-truth absence/presence quality. Preserve source tags, map deterministically to broad classes, and report missing discovery years rather than infer them.  
**Reason:** Source coverage and tagging are heterogeneous and survey-biased.

## D004 — Stop at the label gate

**Date:** 2026-11-10
**Decision:** Do not begin Earth Engine feature export or model training with the current primary labels.
**Evidence:** The deduplicated open-source inventory contains 46 megalithic-burial records: Karnataka 1, Andhra Pradesh 1, Tamil Nadu 39, Kerala 5. The configured gate requires at least 100 total and 30 per provisional block.
**Reason:** Continuing would produce unstable spatial validation, misleading transfer claims, and poorly constrained PU estimates. Options requiring user choice are: merge defensible burial/archaeological classes; add approved public monument/inventory sources; widen the region; or treat Tamil Nadu as the primary study and Kerala as a qualitative case study.

## D005 — User-authorized hierarchical continuation across four states

**Date:** 2026-11-10
**Decision:** After the failed initial gate, the user authorized adding official/open inventories and proceeding while demonstrating value in all four states. Use two explicitly separated targets: (1) megalithic burial susceptibility where coordinate-supported labels permit quantitative modeling, and (2) broader archaeological-site potential across all four states. Treat sparse-state megalithic results as transfer or case-study evidence, not equally powered primary validation.
**Reason:** This preserves the primary scientific target without fabricating labels or silently merging unlike classes. State-specific sample sizes and uncertainty will remain visible in every result.

## D006 — Earth Engine project and stable DEM

**Date:** 2026-11-10
**Decision:** Use Earth Engine project `lostscape-south-123456`. Replace deprecated `COPERNICUS/DEM/GLO30` with `USGS/SRTMGL1_003` for the reproducible terrain baseline.
**Reason:** The Earth Engine API emitted a deprecation warning for the configured Copernicus collection during the live availability probe. SRTM is an allowed project source and avoids building new work on a deprecated asset.

## D007 — Coarse interactive QA scale

**Date:** 2026-11-10
**Decision:** Run the archive-wide state/season clear-observation diagnostic at 20 km, after the initial 5 km synchronous reduction exceeded three minutes. Preserve 10–30 m processing for tiled, resumable batch exports.
**Reason:** The QA statistic is a coverage diagnostic rather than a modeling feature. Coarsening it prevents an expensive interactive computation while retaining state and seasonal comparisons.

## D008 — Point-sampled archive QA

**Date:** 2026-11-10
**Decision:** Replace synchronous statewide raster reduction with 40 deterministic random interior sample points per state at 5 km evaluation scale.
**Reason:** Both 5 km and 20 km full-polygon reductions exceeded the interactive budget. Point sampling preserves an auditable state/season diagnostic while detailed rasters are produced later through tiled batch exports.

## D009 — Separate metadata and pixel-validity QA

**Date:** 2026-11-10
**Decision:** Use Sentinel-2 `CLOUDY_PIXEL_PERCENTAGE` only as a fast scene-level clear-observation proxy. Do not label it as pixel-validity percentage. Produce SCL-based valid-pixel QA through tiled batch exports.
**Reason:** Even the point-sampled count mosaic traversed the entire archive and exceeded the interactive budget. Separating the proxy from the definitive tiled product avoids misrepresenting metadata as pixel QA.

## D010 — Treat 5-km exports as a coarse pilot

**Date:** 2026-11-10
**Decision:** Use the completed 5-km state tables to validate ingestion, leakage controls, state transfer, and the experiment pipeline, but do not present them as the final archaeological candidate product.
**Reason:** A 5-km sample cannot resolve individual burials, tanks, or mounds. It is scientifically useful for regional susceptibility and pipeline validation only; final candidate ranking requires finer tiled features and patches.

## D011 — Preserve sparse-state results

**Date:** 2026-11-10
**Decision:** Retain all held-out state runs and report their low/unstable metrics. Do not pool away the imbalance or tune against held-out states.
**Evidence:** The coarse join produced 6, 6, 8, and 120 positive cells for Andhra Pradesh, Karnataka, Kerala, and Tamil Nadu respectively.
**Reason:** This directly exposes the open-inventory coverage limitation and prevents misleading generalization claims.

## D012 — Do not promote the coarse PU model as superior

**Date:** 2026-11-10
**Decision:** Report histogram gradient boosting as the stronger coarse pilot model and retain PU bagging as an evaluated, currently underperforming variant.
**Evidence:** After rerunning with final 225-km blocks, across 20 paired state/seed runs mean PR-AUC was 0.01502 for calibrated PU bagging and 0.03136 for histogram gradient boosting; paired Wilcoxon p=0.26110.
**Reason:** The project rules prohibit cherry-picking. PU assumptions and calibration are especially fragile under strong survey bias and sparse positives.

## D013 — Final coarse spatial block size

**Date:** 2026-11-10
**Decision:** Use 225-km spatial blocks for block-dependent coarse experiments.
**Evidence:** Sampled empirical 95%-sill ranges were 87.5 km for dry-season NDVI, 112.5 km for elevation, 137.5 km for rainfall, and 212.5 km for built probability.
**Reason:** Rounding the largest sampled range upward reduces leakage risk. It also exposes instability from very few calibration blocks, which is reported rather than hidden.

## D014 — Provisional threat proxy, not quarry detection

**Date:** 2026-11-10
**Decision:** Rank coarse conservation risk with a transparent proxy combining Dynamic World built probability, WorldCover cropland and bare-ground indicators. Label every output provisional.
**Reason:** The required multi-year quarry-growth classifier and 100-cell visual validation have not been completed. Calling the proxy a quarry layer or heritage-loss rate would overstate the evidence.

## D015 — Time-Machine pilots and source scope

**Date:** 2026-11-10
**Decision:** Pilot southern Chennai, Tirupati–Srikalahasti and the Thrissur belt. Use Landsat Collection 2 immediately; use CORONA only after authenticated frame inspection and georeferencing; do not download historical maps until item-specific reuse rights are verified.
**Reason:** These areas coincide with the strongest coarse provisional risk concentrations near documented megalithic records and represent contrasting development, dry-interior and humid-canopy conditions.

## D016 — Atlas evidence independence

**Date:** 2026-11-10
**Decision:** Assign only Evidence Level 1 to current Atlas zones and do not run a convergence randomization test.
**Reason:** Probability and settlement-scale satellite features share model inputs and are not independent. No verified historical-map/CORONA feature, paleo-route reconstruction, unlocated-place layer, expert review, or field verification is available.

## D017 — Forecast scope and release

**Date:** 2026-11-10
**Status:** Superseded by D019 after multi-model benchmarking.
**Decision:** Release only generalized construction-pressure trends and label the forecast weak; do not call the score a probability of site damage.
**Evidence:** The all-state 2016–2020 to 2020–2025 backtest produced Spearman correlation 0.2140, with a negative result in Andhra Pradesh and near-zero result in Tamil Nadu.
**Reason:** Built-probability trends omit actual damage outcomes, planned development, protection, permits and quarry validation. Weak backtesting does not support a stronger claim.

## D018 — Skip optional tank and cluster-size models

**Date:** 2026-11-10
**Decision:** Do not train a separate ancient-water-system model from 18 tank records, and do not model burial cluster size.
**Reason:** The tank sample is too small for the required spatial evaluation and the inventory has no reliable cluster-size label.

## D019 — Separate magnitude prediction from priority ranking

**Date:** 2026-11-10
**Decision:** Treat persistence as the winning magnitude baseline and robust Theil–Sen as a weak ranking screen; release no 2035 forecast.
**Evidence:** Persistence weighted MAE is 0.01213. Robust Theil–Sen weighted top-decile recall is 0.36442 and weighted Spearman is 0.22962, but its weighted MAE is 0.02402.
**Reason:** Conservation triage is a ranking task, but low magnitude skill prohibits interpreting the rank as a calibrated damage amount or probability.

## D020 — Propensity-based blind spots remain provisional

**Date:** 2026-11-10
**Decision:** Use out-of-state documentation propensity and lower-bound archaeological score for blind-spot ranking, while retaining an explicit weak-evidence label.
**Evidence:** Weighted effort-model ROC-AUC is 0.57657. Top-50 rankings are seed-stable, but discrimination is only slightly above random.
**Reason:** Modeled open-source documentation is more defensible than raw record count alone, but it is not observed survey coverage and lacks roads/settlement accessibility.

## D021 — Pseudo-discovery is a readiness test, not a discovery claim

**Date:** 2026-11-10
**Decision:** Report retrospective recovery of withheld dense clusters as discovery-readiness evidence only. Do not describe any unverified candidate as a site, city or empire.
**Evidence:** Full-model cluster PR-AUC exceeded random with p=0.02124, while the top-10%-area recall comparison did not reach 0.05 (p=0.07568).
**Reason:** The selected clusters are known, dense and multi-class. Prospective claims require independent evidence, expert review and permitted field verification.

## D022 — Separate historical context from model inference

**Date:** 2026-11-10
**Decision:** Mention documented historical landscapes only with authoritative sources and never transfer their cultural identity to model-ranked cells.
**Evidence:** `results/tables/historical_context_scope.csv` records the authority, URL and permitted role of each reference case.
**Reason:** Remote-sensing similarity cannot establish chronology, function or affiliation. Source-free “lost empire” language would be scientifically invalid and conflict with the project's discovery-claim policy.

## D023 — Report PR-AUC with test prevalence and lift

**Date:** 2026-11-11
**Decision:** Every model comparison must report the positive prevalence (the theoretical random-ranking PR-AUC) and lift over prevalence for its own test set.
**Reason:** The statewide tests are extremely sparse, while the withheld-cluster tests are deliberately enriched around dense known clusters. Raw PR-AUC values across those designs are not directly comparable.

## D024 — Treat Macrostrat as sensitivity, not local geology

**Date:** 2026-11-11
**Decision:** Use Macrostrat source 154 only as an openly licensed coarse sensitivity layer and do not interpret its null result as evidence against local geological controls.
**Evidence:** `results/tables/macrostrat_polygon_resolution.csv` shows only three broad classes and median state-intersection polygon areas of thousands of square kilometres. All paired incremental intervals in `results/tables/geology_increment.csv` include zero for the full remote-sensing comparisons.
**Reason:** GSI 1:50,000 remains registration-gated. Macrostrat cannot resolve laterite, local contacts, stone availability or fine substrate differences relevant to archaeological preservation and construction.

## D025 — Treat fine patch models as negative pilot evidence

**Date:** 2026-11-12
**Decision:** Retain the CNN, nnPU and fine PU outputs, but do not claim improvement because strict spatial-block PR-AUC is close to the 0.25 test prevalence and bootstrap intervals are wide.
**Evidence:** `results/tables/cnn_patch_model_comparison.csv` and `results/tables/fine_pu_model_comparison.csv`.
**Reason:** Random or weakly separated evaluations would overstate image-model performance under strong spatial and source dependence.

## D026 — Keep expert chips and accessibility geometry private

**Date:** 2026-11-12
**Decision:** Publish reproducible generators, aggregate manifests and performance tables, but retain exact OSM-derived distances, patch imagery, reviewer blinding keys and sample locations in `data/private/`.
**Reason:** Fine candidate imagery can disclose sensitive locations, while the scientific comparisons do not require publication of precise coordinates.

## D027 — Make buffered spatial evaluation the primary reality check

**Date:** 2026-11-12
**Decision:** Treat random-point results as an inflation demonstration, not primary evidence. Use 225-km geographic groups plus a 25-km training exclusion buffer for the principal fine-scale benchmark.
**Evidence:** `results/tables/split_inflation.csv` shows random-minus-buffered-spatial PR-AUC inflation of 0.3000–0.6285 for logistic regression, random forest, gradient boosting, PU bagging and CNN.
**Reason:** Nearby samples and source-concentrated landscapes share environmental and imaging characteristics that violate independent random-split assumptions.

## D028 — Single-rater validation is not expert validation

**Date:** 2026-11-12
**Decision:** Future tank review outputs will be described as author-labeled, single-rater, with a blinded repeated subset for intra-rater consistency. No output will be called expert-validated.
**Reason:** The user explicitly excluded outside experts and organizations; independent public references, multi-source agreement, temporal persistence and sensitivity analysis are the permitted validation routes.

## D029 — Separate water-body detection from antiquity

**Date:** 2026-11-12
**Decision:** Treat OSM/JRC/Sentinel outputs as tank or reservoir candidates of unknown age. Only the 18 pre-existing inventory records retain documented historic context.
**Evidence:** `results/tables/tank_reference_coverage_unique.csv` and `results/tables/tank_sample_counts.csv`.

## D020 — Restrict cascade claims to a DEM topology proxy

**Decision:** Report the tank network as an Evidence-Level-1 vulnerability proxy only. Do not call its links documented cascades and do not interpret its storage proxy as volume.

**Reason:** MERIT D8 direction sampled at reference centroids, a 30-km nearest-downstream rule and incomplete OSM references cannot reproduce engineered channels, operating rules or measured capacity. Public node IDs are hashed and precise edges remain private.
**Reason:** 10–30 m imagery can indicate water, embankments and persistence but cannot date construction or establish cultural function.

## D030 — Do not attribute real inflation to autocorrelation alone

**Date:** 2026-12-11
**Decision:** Retain the observed split-inflation result but describe feature autocorrelation, road-biased recording and spatial proximity as candidate mechanisms rather than established causes.
**Evidence:** Across 1,080 synthetic landscapes, mean inflation was 0.0170-0.0243 and all four real values exceeded their corresponding synthetic 97.5th percentile. Range/block ratio plus recording-bias strength explained at most 2.76% of replicate-level variance. The real nearest-positive baseline nevertheless fell from PR-AUC 0.9546 to 0.2156 under buffered evaluation.
**Reason:** The simulation failed to reproduce the real magnitude. Honest mechanism bounds are stronger evidence than a post-hoc causal narrative.

# 2026-12-12 — v3 preregistration and manuscript freeze

- The v3 primary metric is pooled out-of-fold PR-AUC; unweighted mean-of-fold PR-AUC is always reported alongside it.
- Spatial-block bootstrap replaces point bootstrap for v3 headline intervals.
- The manuscript is frozen until the user approves Phase 1--4 v3 numbers.
- All v3 aggregate outputs go to `results/tables_v3/`; v1/v2 outputs are not overwritten.
- Before v3 experiments, the matched contrast was amended to require both 50-km and 225-km block geometries; neither geometry may be selected post hoc.

## D020 — Keep four-state tasks separate and report the CNN null result

**Date:** 2026-12-13
**Decision:** Display broad archaeology, mapped-water screening and narrow-patch CNN evidence for all four states in one dashboard, but never combine their scores or imply that they share labels. Treat the early-stopped CNN as a negative/underpowered experiment.
**Reason:** The tasks have different observability and reference construction. Combining them would create a misleading four-state headline. The strict spatial CNN result is below prevalence and the state-transfer patch tests do not meet adequate positive-count support.

## D021 — Require verified boundaries before water-segmentation claims

**Date:** 2026-12-13
**Decision:** Treat OSM ways and relations only as candidates for boundary retrieval. Do not infer polygon masks from centroids or report U-Net/SegFormer/IoU results before geometry validation and spatially disjoint mask construction.
**Reason:** Centroid classification measures reference-level discrimination, not boundary delineation. Converting it into a segmentation claim would fabricate pixel labels and overstate the evidence.

## D022 — Release readiness is a tested output

**Date:** 2026-12-13
**Decision:** Require the public release workflow to verify four-state coverage, result-file integrity, tests and privacy in one command. Grade evidence separately from software completion.
**Reason:** A pipeline can be technically complete while field verification or required labels remain unavailable. Conflating those conditions would overstate scientific readiness.

## D023 — Release Earth Engine features without spatial or archaeological linkage

**Date:** 2026-12-13
**Decision:** Publish a coordinate-free four-state environmental feature table and retain raw exports, geometry and all site-linked rows privately.
**Reason:** This supports reproducibility and feature-distribution analysis while preventing reconstruction of sensitive archaeological locations. Upstream licences remain attached to each source dataset.

## D024 — Public benchmark uses opaque fixed split IDs

**Date:** 2026-12-13
**Decision:** Release environmental features and the observed primary presence/unlabelled indicator with opaque fixed split IDs, but no coordinates, geometry, names or source-record identifiers.
**Reason:** This permits exact split reuse and model benchmarking without publishing reconstructable archaeological locations. The random fold remains diagnostic; spatial/state splits remain the evidentiary standard.

## D025 — V4 reports coverage, not artificial completion

**Date:** 2026-12-13
**Decision:** Generate a traceable artifact for every requested V4 item, but mark analyses partial or unavailable when approved inputs do not support the requested comparison.
**Reason:** Reusing non-comparable predictions or inventing basin, mask, year, route, embedding or subtype labels would violate the project’s evidence and privacy rules.

## 2026-12-13 — Use analysis-ready AlphaEarth embeddings without model weights

**Decision:** use Earth Engine asset `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` (2024, CC BY 4.0) at the already approved private sample locations. Release only aggregate evaluation.

**Reason:** this adds a real modern remote-sensing representation without downloading third-party model weights or manufacturing patch labels. The experiment is explicitly narrow and unbuffered within existing 225-km groups; it does not close the broad-task or segmentation gaps.

## 2026-12-13 — Limit water segmentation to verified OSM polygons

**Decision:** train only after confirming closed OSM way geometries and raster-mask quality. Use a small early-stopped U-Net and validation-tuned NDWI comparator under leave-one-state-out testing.

**Reason:** genuine polygon masks make pixel IoU measurable, but OSM-derived labels remain source-dependent and cannot date water structures. The single-seed run is a limited-budget pilot; Kerala's 14 patches are explicitly unreliable.

## 2026-12-13 — Treat water proximity and sensor disagreement as diagnostics

**Decision:** publish matched, coordinate-free water-context associations and cross-sensor rank disagreement. Apply the existing `n<20` state reliability rule.

**Reason:** these analyses provide practical survey and QA information from approved data, but OSM water can be modern and none of the sensor layers is independent archaeological truth. They cannot establish antiquity, function or causal settlement choice.

## 2026-12-14 — Use the preregistered broad class for four-state water association

**Decision:** report both scopes: narrow megalith and broad documented archaeological site. Use the broad class for equal four-state inference because every state exceeds 20 independent positive grid cells.

**Reason:** this resolves sample-size inequality using real deduplicated records already approved in Phase V3, without oversampling or manufacturing labels. Class breadth is explicit, and state null results are retained.

