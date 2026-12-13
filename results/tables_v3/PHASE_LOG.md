# V3 phase log

All public tables in this directory are aggregate-only. Precise sample predictions are retained under `data/private/v3/` and excluded from version control.

## Status

| Phase | Status | Completed evidence | Limitations carried forward |
|---|---|---|---|
| 0 | Complete | Preregistration frozen; matched archaeology–water contrasts added at 50 km and 225 km before experiments. | None. |
| 1 | Complete | 1,465 inventory records audited; the preregistered 250 m plus name-similarity rule removed 0 additional records. Six requested model families and nearest-positive baseline evaluated across random, 225 km block, 225 km plus 25 km buffer, leave-state-out, leave-cluster-out and site-grouped splits. | ASI-removed and Tamil-Nadu-removed test sets contain fewer than 20 positives and are explicitly statistically unreliable. The current inventory had already been consolidated before this additional audit; zero removals does not prove absence of source clustering. |
| 2 | Complete | All 1,465 broad documented-site records were mapped to the existing 5 km feature grid; 1,463 were within 5 km, yielding 929 unique positive cells. Four models were evaluated with random, 100 km + 25 km buffered and leave-one-state-out designs; equal-n sensitivity used 126 cells per state for 100 draws. | This is a broad documented-site task, not a megalith-only task. Controls are unlabelled rather than confirmed absences. Two Tamil Nadu records fell outside the 5 km assignment tolerance. |
| 3 | Complete | Archaeology and water were matched at 174 positives, 1:3 and 1:1 controls, logistic/gradient-boosting models, 50 km and 225 km blocks, a 25 km buffer, and 100 draws. | At 225 km only 7% of archaeology draws met the preregistered requirement of at least 20 positives in every fold; those results are unreliable and valid-only statistics are reported separately. A third fort/town task is blocked because no approved matched 10 m patch archive meets its threshold. |
| 4 | Complete with preregistered blocks | Added 2,000-replicate spatial-block bootstrap intervals for headline Phase 1 and full-sample Phase 2 results; published across-draw intervals and validity fractions for Phase 3. Audited the requested DL stack and matched inputs. | Phase 1 block-bootstrap intervals are wide (for example buffered LR approximately 0.09--0.69 across seed-specific resamples), reflecting only 14 coarse blocks. Phase 3 intervals are explicitly across draws, not mislabeled as block-bootstrap CIs. Prithvi-EO, DINOv2, TorchGeo broad-task loading, convergence ResNet and water segmentation are blocked because broad matched patches and polygon masks do not exist; several optional packages are also absent. |
| 5 | Complete | Rewrote the Springer-format paper around the supported task-dependent validation result; added five V3 figures, V3 provenance in the supplement, README and results-summary updates, and final manuscript/supplement PDFs. | Main PDF is 22 pages and approximately 6,339 extracted words including references, below the requested 8,000--11,000-word target; no filler was added to reach length. Human author, affiliation and declarations remain TODOs. |

## V2 versus V3 result changes

| Item | V2 | V3 after Phase 1 | Interpretation |
|---|---|---|---|
| Inventory duplicate audit | No separately frozen 250 m + name-similarity output | 1,465 input; 1,465 retained; 0 removed | The specified additional rule did not explain the validation gap. |
| Logistic regression, 225 km + 25 km buffer | PR-AUC 0.3854 | PR-AUC 0.385390 | Reproduced; the earlier value was not changed by the additional deduplication pass. |
| Logistic random–buffered difference | Approximately 0.30 | 0.299996 | Reproduced to rounding. |
| Nearest-positive random–buffered difference | Approximately 0.79 | 0.785298 | Strong evidence that random splitting rewards geographic/source proximity. This is a diagnostic baseline, not an archaeological predictor. |
| Source/state robustness | Incomplete | Removing ASI labels or Tamil Nadu leaves fewer than 20 buffered test positives | These sensitivity runs cannot support stable quantitative conclusions. Documentation inequality is itself a result. |
| Four-state equal evidence | Not available | Unique broad positive cells: Andhra Pradesh 139, Karnataka 326, Kerala 126, Tamil Nadu 338; equal-n uses 126 per state | The broader class meets the reliability gate in all states without duplicating labels. |
| Broad-task gradient boosting | Not available | Full random PR-AUC 0.6480; buffered PR-AUC 0.5411; equal-n random 0.5981; equal-n buffered 0.5001 | The random–buffered gap is materially smaller than for the narrow megalith task, supporting task-dependent validation sensitivity. |
| Broad-task cross-state transfer | Not available | Gradient-boosting PR-AUC: AP 0.4035, KA 0.3815, KL 0.4243, TN 0.6347 at prevalence 0.25 | Transfer varies strongly by held-out state. No state is hidden by pooled reporting. |
| Matched archaeology, LR, 50 km, 1:3 | Not matched on task size | Random 0.6863; buffered 0.3994; difference 0.2869 | Large geometry sensitivity persists at the finer block scale. Only 45% of buffered draws satisfy the per-fold positive gate. |
| Matched water, LR, 50 km, 1:3 | Not matched on task size | Random 0.7480; buffered 0.7153; difference 0.0328 | Water-reference screening is much less geometry-sensitive under matched sample size and prevalence. |
| Matched archaeology, LR, 225 km, 1:3 | Earlier 225 km narrow benchmark 0.6854 versus 0.3854 | Random 0.6863; buffered 0.3519; difference 0.3344 | Only 7% of draws are valid by the preregistered per-fold gate; do not use as a stable headline estimate. |
| Matched water, LR, 225 km, 1:3 | Not matched on task size | Random 0.7480; buffered 0.7024; difference 0.0456 | 97% of draws pass the per-fold gate. |

## Phase 1 decision-rule outcome

The central inflation signal persists after the preregistered deduplication audit, but most of it is also reproduced by a nearest-training-positive baseline. The evidence therefore supports a validation-geometry/source-clustering explanation more strongly than a claim of spatially transferable archaeological discrimination. The manuscript thesis must retain this caveat.

## Phase 2 decision-rule outcome

The equal-evidence broad task reaches the preregistered minimum in every state. Gradient boosting has the strongest full and equal-n average performance, but its random-to-buffered decrease (about 0.107 full and 0.098 equal-n) is substantially smaller than the narrow megalithic decrease. This supports the revised thesis that validation geometry changes conclusions by task and label construction; it does not establish archaeological identity at unlabelled cells.

## Phase 3 decision-rule outcome

The task contrast survives matching at 50 km: logistic-regression inflation is about 0.287 for archaeology and 0.033 for water at the 1:3 ratio. The water task remains strong under buffering, whereas archaeology weakens substantially. The 225 km archaeology estimate is not dependable because the available 174 positives cannot populate all three coarse folds reliably. The defensible thesis is therefore specifically supported at 50 km and only qualitatively consistent at 225 km.

## Phase 4 decision-rule outcome

Spatial-block uncertainty is much larger than point-based uncertainty, so the manuscript must not present narrow point-bootstrap intervals as geographic generalization guarantees. The requested pretrained encoders and segmentation models cannot be trained or compared fairly from the approved local inputs: installing software would not create the missing broad-task Sentinel patch tensor or polygon masks. These items are reported as unavailable rather than silently substituted with the existing narrow, three-epoch patch experiment.

## Phase 5 decision-rule outcome

The final thesis is narrower than the requested technology stack but stronger than a fabricated completion: validation inflation is task-dependent at the 50-km matched scale; the broad four-state task shows smaller inflation; the 225-km archaeological contrast is unreliable; and no foundation-model or segmentation performance is claimed. The paper retains negative results, failed gates and missing-input blocks in the main text and supplement.
