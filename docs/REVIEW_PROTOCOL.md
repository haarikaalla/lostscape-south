# Expert review protocol

## Status

Protocol prepared; no reviews have been collected or simulated.

Reviewers receive a stratified, randomized set of generalized candidate identifiers with Sentinel-2 true colour, NDVI, and hillshade chips. The set includes top-ranked cells across states/ecozones and a blinded low-ranked control sample. Exact coordinates are shared only through an approved private channel when necessary.

The current coarse pilot sheet contains 40 high-ranked cells and 20 blinded low-ranked controls. Image chips are not yet attached because the completed export is a 5-km tabular sample rather than the required fine-resolution patch export. Review must not begin until real chips have been generated.

Fixed labels: **likely site**, **likely natural**, **likely modern disturbance**, **unclear**. Reviewers record confidence, visible cues, likely confounder, and whether field verification is recommended. They must not see model rank or control status.

Analysis reports precision at fixed budgets, class distribution, missing responses, and inter-rater agreement with confidence intervals. Reviewer identities may be pseudonymized. No consensus label is created without a documented adjudication rule.

After reviewers fill the sheet, run `python -m src.eval.review_analysis`. The script exits without producing results when no ratings exist; it never creates simulated reviews.

## Tank author-review addendum

The tank package is an **author-labeled, single-rater** exercise, not expert validation. It contains 300 unique cases (200 model detections and 100 model nondetections) plus 30 blinded repeat presentations for intra-rater consistency. Panels show Sentinel-2 true colour, NDVI and hillshade without coordinates.

Allowed labels are: `bunded reservoir/tank`, `temple tank`, `other artificial water body`, `natural water body`, `modern/non-water feature`, and `unclear`. The author also records confidence 1–5, visible bund, water persistence, modern/natural indicators and notes.

After every row is filled, run `src/eval/score_tank_author_review.py`. It reports detection precision with a Wilson 95% interval and Cohen's kappa for repeated pairs. An incomplete sheet produces no result. Field and specialist verification remain required.

