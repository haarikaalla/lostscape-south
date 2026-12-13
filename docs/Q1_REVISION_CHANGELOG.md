# Q1 revision change log

## Central thesis

The paper is reorganized around: **validation geometry changes the conclusion, and the size of the change depends on the task**. Archaeological ranking is primary; mapped-water-reference screening is the contrast. Cascade topology and pressure monitoring are supplementary.

## Added in this revision

- Class-by-state-by-source and staged class-selection audits.
- A 250 m plus name-similarity residual duplicate audit. It found no remaining pair meeting the predeclared same-site criterion in the already distance-deduplicated inventory.
- Ten attempted repeated stratified block allocations for the megalithic benchmark, pooled and mean-of-fold PR-AUC, block-resampled intervals, nearest-training-positive comparisons and paired tests. Because positive labels occupy only a few blocks, the feasible balanced allocation is effectively unique; the repeats are seed sensitivity, not ten independent geographic replications.
- Water random, unbuffered block, 25 km buffered and leave-one-state-out evaluation with the same PR-AUC inflation definition.
- An 18-record documentary-source water stress test. It is not presented as independent PR-AUC validation.
- Task-contrast, state-evidence and PR-AUC-convention figures.
- A complete unavailable-claims table.

## Headline-number changes

- Buffered logistic archaeological PR-AUC remains 0.3854 when held-out predictions are pooled. The unweighted fold mean is 0.3363. The difference is caused by nonlinear PR-AUC aggregation under unequal fold size and prevalence, not different predictions.
- Water gradient-boosting PR-AUC is 0.9182 for random splits and 0.9073 for 25 km buffered splits. The much smaller decrease than in archaeology supports the task-dependent thesis.
- Leave-one-state-out water PR-AUC is lowest for Kerala (0.8065) and Tamil Nadu (0.8501), compared with Andhra Pradesh (0.9118) and Karnataka (0.9401).
- Logistic regression exceeds the nearest-positive baseline in the repeated block sensitivity analysis, but the block geometry is too concentrated to interpret the ten repeats as independent evidence.

## Could not be added without new approval

Foundation-model weights, OpenCV, new archaeological inventories, polygon segmentation labels and an external replication dataset require new downloads, licences or dependencies. None was silently added.
