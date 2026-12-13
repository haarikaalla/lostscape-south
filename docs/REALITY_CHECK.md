# Spatial-validation reality check

This benchmark uses the same 696 private fine-scale samples and identical split definitions for logistic regression, random forest, gradient boosting, PU bagging, a small CNN and nnPU. Neural models use three fixed epochs for this benchmark only; no hyperparameter is selected on a test fold. Precise samples and predictions remain private.

## Main finding

Random point splitting substantially overstates performance for five of six model families. Random-minus-buffered-spatial PR-AUC inflation was 0.3000 for logistic regression, 0.6256 for random forest, 0.6285 for gradient boosting, 0.5702 for PU bagging and 0.3948 for the CNN. nnPU was already below prevalence under both designs, so its inflation was only 0.0036. Conservative interval bounds are in `results/tables/split_inflation.csv`.

Removing the 25-km buffer raised spatial PR-AUC by 0.0077–0.0404 depending on model. This is direct evidence that even block splits retain some local optimism without a buffer. The strongest buffered-spatial result was logistic regression (PR-AUC 0.3854; prevalence 0.25; lift 1.5416), while tree baselines fell below prevalence. Full bootstrap intervals and reliability flags are in `results/tables/reality_check_model_summary.csv`.

## Source dependence

Tamil Nadu contains 159/174 (91.4%) fine-scale positive labels. ASI-Bhuvan contributes 163/174 (93.7%) across the four states, including 150 Tamil Nadu labels. Holding out OSM or Wikidata yields fewer than 20 positives and is explicitly unreliable. With Tamil Nadu held out, only 15 positive labels remain for training; the resulting Tamil Nadu PR-AUC is 0.3665 at prevalence 0.25, but this is a sparse-training sensitivity result, not evidence of four-state representativeness. See `results/tables/source_bias_counts.csv` and `results/tables/source_bias_transfer_summary.csv`.

## Interpretation

The benchmark supports the methodological contribution that geographic separation materially changes archaeological susceptibility estimates. It does not establish archaeological identity, antiquity, or prospective discovery performance. Leave-one-cluster-out tests are enriched around known clusters and must not be compared directly with statewide prevalence without the reported lift.
