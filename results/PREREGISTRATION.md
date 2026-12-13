# LostScape-South v3 preregistration

**Frozen:** 2026-12-12, before any v3 experiment was run

**Scope:** final Q1 revision v3
**Primary thesis:** validation geometry changes the conclusion, and the size of the change depends on the task. Archaeological ranking is primary; mapped-water-reference screening is the contrast task.

This document fixes the v3 analysis plan. Existing v1/v2 outputs are inputs for comparison only. All v3 aggregate outputs will be written to `results/tables_v3/`; row-level predictions and exact coordinates will remain in `data/private/`. Deviations, failures and infeasible analyses will be logged rather than silently replaced.

## 1. Outcomes and reporting conventions

### 1.1 Primary metric

- Primary: pooled out-of-fold precision-recall area under the curve (PR-AUC), computed once after concatenating all held-out predictions within a design and seed/draw.
- Always reported alongside: unweighted mean of fold-level PR-AUC.
- Every result also reports test prevalence, random-baseline PR-AUC (= prevalence), lift (= pooled PR-AUC / prevalence), test size and positive count.
- Results with fewer than 20 held-out positives are labelled **unreliable** and are not used for affirmative conclusions.
- Accuracy is not a primary metric.

### 1.2 Confidence intervals

- Primary intervals use a spatial-block bootstrap, not a point bootstrap.
- Bootstrap unit: the held-out spatial block appropriate to the design.
- Replicates: 2,000 with master seed `20261212`.
- A bootstrap replicate is discarded if it contains only one class. The retained replicate count is reported.
- For leave-one-state-out summaries, state is not bootstrapped internally. Per-state block bootstrap intervals and an equal-state macro summary are reported separately.

### 1.3 Paired comparisons

- Models or tasks are compared using paired block permutation tests on held-out block contributions when at least 10 exchangeable block pairs exist.
- Wilcoxon signed-rank tests may be used only for genuinely distinct repeated partitions. Seed reruns on an effectively identical geographic partition are not treated as independent and receive no inferential p-value.
- Two-sided tests are primary. No multiple-testing adjustment is applied to exploratory secondary comparisons; those are labelled exploratory.

## 2. Fixed seeds and sampling

- Model seeds: `11, 29, 47, 71, 101`.
- Master sampling/bootstrap seed: `20261212`.
- One-hundred-draw analyses use deterministic seeds `20261212` through `20261311`.
- Sampling is without replacement.
- Labels are never duplicated, oversampled, synthetically generated or reweighted to change state balance.
- Primary positive:unlabelled control ratio is `1:3`. A `1:1` sensitivity is run only where specified.

## 3. Phase 1: audit of archaeological inflation

### 3.1 Deduplication rule

The input is the precise provenance-preserving master inventory in private storage. Names are Unicode-normalized, lower-cased, stripped of punctuation and collapsed to single spaces.

Two records are candidate representations of the same site only when:

1. geodesic separation is at most 250 m; and
2. normalized-name similarity (token-sort SequenceMatcher ratio) is at least 0.80.

Exact duplicate source IDs are duplicates regardless of name similarity. Connected components define duplicate groups. The retained representative is selected deterministically by: (1) protected/official ASI record, (2) Wikidata record, (3) OSM record; then non-empty name; then available documentation year; then lexical source ID. All removed records remain in a private crosswalk. Public outputs contain only counts by state/source and no coordinates or names.

No broader proximity-only deletion is allowed. Results are reported before and after deduplication.

### 3.2 Archaeological labels and models

Primary narrow label: `megalithic_burial`. Controls are the existing fixed unlabelled samples. The six predeclared model families are:

1. regularized logistic regression;
2. random forest;
3. histogram gradient boosting;
4. PU bagging;
5. the existing limited-budget CNN;
6. the existing limited-budget nnPU network.

Phase 1 preserves the existing fixed feature set and fixed neural budget so that changes isolate deduplication/source structure rather than a new architecture. The limited neural comparison will be moved to the supplement in Phase 5. No v3 conclusion will generalize from it to deep learning as a field.

### 3.3 Split designs

- Random: stratified 75/25 point split.
- Spatial block: 225-km blocks, blocks kept indivisible.
- Buffered spatial block: the same 225-km test blocks with training samples within 25 km of any test sample removed.
- Leave-one-state-out: each state held out once.
- Leave-one-cluster-out: positive clusters defined by 50-km DBSCAN (`min_samples=3`); test context within 50 km; training exclusion 75 km.
- Site-level grouped split: site groups defined by 1-km DBSCAN over positive records; controls assigned to the nearest positive group only when within 1 km, otherwise to their own spatial group; three grouped folds.

Hyperparameters are either the frozen v2 values or selected on inner training folds only. The test fold cannot affect feature selection, imputation, calibration, early stopping or threshold selection.

### 3.4 Source-dominance analyses

The complete Phase 1 tabular benchmark is rerun under:

- ASI-Bhuvan removed;
- Tamil Nadu removed;
- Tamil Nadu positives subsampled without replacement to the next-largest state's post-deduplication positive count, with 100 draws. Controls remain at 1:3 within the retained sample and are redrawn without replacement per draw.

If a removal leaves fewer than 20 test positives or makes a split infeasible, the result is retained and flagged unreliable/blocked.

### 3.5 Proximity baseline

The nearest-training-positive score is negative geodesic distance to the closest training positive. It is recomputed within every outer split after deduplication and never uses test labels except to score the held-out result.

### 3.6 Extended synthetic mechanism study

The existing Gaussian-random-field design is retained and extended before seeing v3 outcomes:

- autocorrelation ranges: 20, 80, 150 and 250 km;
- positive counts: 100, 200 and 500;
- base road-recording bias: absent, low and high;
- source-cluster strength: absent, moderate and high;
- heterogeneous source intensity: homogeneous versus a fixed 4:1 high/low intensity ratio across source regions;
- 30 independent landscapes per complete setting;
- 1:3 controls;
- models: logistic regression, random forest, gradient boosting and PU bagging;
- random, 225-km block and 25-km-buffered block validation.

Source clusters are generated independently of the true presence field. Source-region parameters are fixed in the simulation configuration and logged. Real inflation is considered reproduced only when it falls inside the simulated 2.5th--97.5th percentile interval for the corresponding model. No parameters are tuned to match the real result.

### 3.7 Inflation attribution

For each model, the attribution table reports:

- original random-minus-buffered inflation;
- post-deduplication inflation;
- post-ASI-removal inflation;
- post-Tamil-Nadu-removal inflation;
- simulated range with source clustering/intensity;
- categorical attribution: duplication-supported, source-clustering-supported, spatial-structure-supported, partly explained, or unexplained.

Decision rules from the user request are applied verbatim: disappearance after deduplication changes the story to a data-quality artifact; persistence is reported as robust to the completed audit; partial reduction is reported as partial explanation.

## 4. Phase 2: four-state broad-class modelling

### 4.1 Label definition

Primary equal-evidence class: all verified `documented_archaeological_site` inventory records, including the existing classified subclasses. Megaliths remain a separate sub-analysis and are never silently pooled into a claim of equal megalith evidence.

Records are assigned to the nearest available 5-km feature-grid cell within 5 km. Multiple records assigned to one cell produce one positive cell; counts of collapsed records are reported. A state failing 20 unique positive cells is unreliable even if its record count exceeds 20.

### 4.2 Controls and models

- Controls: state-matched grid cells at least 10 km from any documented positive, sampled without replacement.
- Primary ratio: 1 positive to 3 unlabelled controls within each state.
- Models: logistic regression, random forest, histogram gradient boosting and PU bagging.
- Identical features, controls and outer splits are used across models.

### 4.3 Evaluation

- Leave-one-state-out for Andhra Pradesh, Karnataka, Kerala and Tamil Nadu.
- State-stratified 100-km spatial blocks with a 25-km training buffer, three folds.
- Equal-n sensitivity: each state is subsampled to the smallest state's unique positive-cell count; 100 draws; controls remain 1:3 within state.
- Random versus buffered inflation for the broad class.

Per-state pooled and fold-mean PR-AUC, block-bootstrap CI, prevalence, lift and positive count are reported. Macro-average gives each state equal weight; pooled results are separately labelled **pooled**.

## 5. Phase 3: matched task contrast

### 5.1 Matched settings

Archaeology and water are compared only after matching:

- models: logistic regression and histogram gradient boosting;
- block sizes: 50 km and 225 km, both reported as co-primary matched-contrast geometries;
- buffer: 25 km;
- fold construction: three grouped folds at each block size, with blocks indivisible;
- primary control ratio: 1:3; 1:1 sensitivity;
- positives per task: 174, matching the archaeology sample;
- 100 water draws without replacement;
- identical random and buffered evaluation definitions.

Training preprocessing and model selection occur inside the training geography. A task draw is invalid if any test fold has fewer than 20 positives; invalid-draw counts are reported and never replaced based on performance.

### 5.2 Third task

A third task is attempted only from already-approved, already-present records and feature grids. Candidate: documented fort/town-ruin cells. It must reach at least 20 unique positive cells per evaluated state/design and use the same 50-km/25-km/1:3 pipeline. If these conditions fail, the task is marked **BLOCKED** and the paper thesis is softened to “in two contrasting tasks.”

### 5.3 Contrast inference

Random-minus-buffered PR-AUC change is computed within each draw/model/task and separately for 50-km and 225-km blocks. Spatial-block bootstrap intervals are reported. Paired task comparisons use shared draw indices and block permutation only when exchangeability requirements are met. The block-size dependence is reported rather than selecting the more favorable geometry. If matching removes or materially shrinks the contrast, the thesis and abstract are revised accordingly.

## 6. Phase 4: statistics, DL and water

- All headline confidence intervals are replaced by spatial-block-bootstrap intervals.
- At least 10 repeated spatial partitions are attempted only where the block/positive distribution permits distinct valid assignments. Effective unique partition count is reported. If fewer than 10 distinct valid partitions exist, repeated-CV inference is marked infeasible.
- Model selection uses inner spatial folds only.
- Lift and nearest-positive baselines accompany every archaeological result.
- The 18 non-OSM documentary water positives are a score/recall stress test only; no PR-AUC, specificity or independent-validation claim is permitted without independent negatives.
- One pretrained/foundation embedding with linear probe and early stopping is allowed only if matching patches exist and the model licence and weights are explicitly approved. Otherwise it is **BLOCKED**.
- OpenCV morphology/Hough features are optional and non-headline. They require no new data but any new dependency installation must be approved.

## 7. Phase 5: manuscript and release gates

The manuscript is not edited until the user approves the v3 numbers. After approval:

- abstract, results and discussion are rewritten from `results/tables_v3/` only;
- every headline number receives a v2-versus-v3 diff row and traceable source path;
- main text contains 6--8 figures and 4--5 tables;
- cascade, pressure, survey allocation, limited-budget CNN/nnPU and secondary diagnostics remain supplementary;
- author, declaration, ethics and DOI fields remain TODO;
- final tests cover leakage, metrics and coordinate exposure;
- a numbers-to-files audit must pass before PDF delivery.

## 8. Fixed blocking and reporting rules

- New licences, downloads, paid imagery, credentials, GPU budget or human review require explicit user approval.
- A blocked analysis is recorded in `results/tables_v3/unavailable_or_blocked.csv` with the attempted step, reason and required action.
- No unavailable result is approximated from a different task or older output.
- Every phase ends with a status table and a headline-number diff table verified by rereading files.
