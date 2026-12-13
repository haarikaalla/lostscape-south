# Public release and research-completeness audit

Audit date: 2026-12-13. This document evaluates the tracked, public-safe repository. It does not assess the private manuscript text or claim journal acceptance.

## Overall assessment

LostScape-South is a substantial, reproducible research-code release with real four-state data provenance, executable spatial-validation experiments, saved aggregate predictions/metrics, publication-quality result figures, explicit negative results, privacy tests and a responsible-use boundary. It is strongest as a **validation-geometry and documentation-bias benchmark for archaeological GeoAI**, with water-reference screening as a contrast task.

It is not a complete archaeological discovery system. It has not prospectively discovered or field-verified a site, dated a water body, validated an ancient cascade, reconstructed a trade route, or demonstrated expert-reviewed operational precision. Those are evidence gaps, not software defects, and must remain visible.

## V3 phase completion

| Phase | Assessment | Evidence |
|---|---|---|
| 0: preregistration | Complete | `results/PREREGISTRATION.md`; separate 50/225-km amendment commit |
| 1: deduplication and narrow benchmark | Complete | Six model families, proximity baseline and multiple split geometries in `results/tables_v3/phase1_*` |
| 2: broad equal-evidence four-state benchmark | Complete | 929 unique positive cells; 100 equal-n draws in `results/tables_v3/phase2_*` |
| 3: matched archaeology–water contrast | Complete with failed-scale finding | Both block scales and both control ratios completed; 225-km archaeology fails the positive-count gate |
| 4: geographic uncertainty and DL feasibility | Complete as an audit | Spatial-block bootstrap completed; unavailable DL/segmentation inputs are explicitly recorded |
| 5: result-led interpretation and release QA | Complete | README/results summary updated; tests and privacy checks pass; manuscript remains local-only |

## High-level repository requirements

| Requirement | Status | Notes |
|---|---|---|
| Real-data provenance and licences | Present | `docs/DATA_SOURCES.md`, `DATASHEET.md`; item-specific restrictions retained |
| Four-state evidence | Present | Per-state inventory and broad-cell counts; megalith-only imbalance is not hidden |
| Spatial validation and leakage controls | Strong | Random, grouped, buffered, state and cluster holdouts; coordinate/proximity controls |
| Model breadth | Strong for classical/PU comparison; narrow CNN is a negative result | LR, RF, gradient boosting, PU bagging and nnPU, plus an early-stopped five-seed PyTorch CNN. Strict Tamil Nadu spatial PR-AUC is 0.2159 versus 0.25 prevalence; other state-transfer tests are underpowered. |
| Fine-resolution EO features | Partial | Existing narrow 10-m patch archive and 30-m terrain were evaluated; no broad-task matched patch archive exists |
| Foundation-model comparison | Unavailable | Prithvi-EO/DINOv2/TerraTorch inputs and approved reproducible weights were not established |
| Water detection | Pilot present | Multi-source centroid-reference model; not polygon segmentation and not evidence of age |
| Calibration and conformal inference | Present, with failures reported | Nominal coverage shortfalls and large sets are retained |
| Temporal analysis | Partial | Landsat/Sentinel pressure trends exist; discovery-year holdout and verified heritage-loss rates do not |
| Forecasting | Partial | Construction-pressure rank backtest exists; magnitude does not beat persistence |
| Survey-efficiency and blind spots | Partial/provisional | Budget baselines and documentation propensity exist; measured systematic survey effort does not |
| Historical validation | Partial | Hampi and dense-cluster retrospective tests exist; CORONA/map reconstruction is deferred |
| Protected-site gap | Unavailable | No approved, complete protection polygon source was ingested |
| Human/expert/field validation | Unavailable | Review packages exist but no results are simulated or claimed |
| Reproducibility | Strong for public/local stages | Docker, pinned requirements, Makefile, resumable scripts, fixed seeds and CI |
| Privacy and ethics | Strong | Precise records/private tensors ignored; automated coordinate scan; ethics/model-card/datasheet |
| Public results and diagrams | Present | CSV/JSON tables, PNG/PDF/SVG figures and architecture diagram remain tracked |
| Journal manuscript in public Git | Excluded | `paper/` and `output/pdf/` are ignored and kept only on the local workstation |

## Public release contents that should remain

- Source code in `src/` and orchestration scripts in `scripts/`.
- Aggregate evidence under `results/tables/` and `results/tables_v3/`.
- Public-safe maps and publication-quality figures under `results/maps/` and `results/figures/`.
- Architecture diagrams, validation diagrams and figure-generation code.
- Preregistration, phase log, result summary, data provenance, novelty audit and verified literature list.
- Tests, CI, Docker, pinned dependencies, model card, datasheet, ethics and release documentation.
- The Colab results explorer, provided it continues to use public aggregate files only.

## Items that must remain private or unavailable

- Exact archaeological coordinates and private inventory joins.
- Private Sentinel patch tensors and review keys.
- Journal manuscript sources, author/declaration details and compiled submission PDFs.
- Credentials, Earth Engine tokens, raw restricted downloads and unreviewed precise candidates.
- Any claimed expert, reviewer or field result until a real person completes the relevant protocol.

## Submission-readiness conclusion

V4 status is recorded item-by-item in `results/tables_v4/PHASE_LOG.md`. New completed evidence is limited to derived burial-cluster sensitivity and state-transfer adversarial/area-of-applicability diagnostics. Other V4 requests are marked partially solved or unavailable when common predictions, verified masks, years, licensed layers or approved weights do not exist.

The repository supports a credible methods/reality-check paper and a reusable public benchmark release. Its strongest defensible contribution is not an archaeological discovery claim; it is evidence that validation geometry, label provenance and task observability materially change GeoAI conclusions. A stronger applied archaeology or operational conservation claim still requires independent labels, human review and prospective field or planning-record validation.
