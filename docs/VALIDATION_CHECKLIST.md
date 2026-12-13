# Spatial-validation checklist for archaeological AI

1. Define the deployment question and geographic extrapolation distance before modelling.
2. Publish positive counts by geography, source and class; flag thin strata.
3. Treat unsurveyed locations as unlabelled, not confirmed absences.
4. Estimate feature and residual autocorrelation from training data only.
5. Compare random, blocked and buffered designs on identical samples and predictors.
6. Report retained training size and nearest train-test distance for every split.
7. Keep tuning, feature selection and calibration inside training geography.
8. Report test prevalence, PR-AUC, lift over prevalence and uncertainty together.
9. Add coordinates-only and nearest-training-positive mechanism baselines.
10. Test sensitivity to block size, buffer distance and control ratio.
11. Flag test sets with fewer than 20 positives as statistically unreliable.
12. Separate retrospective ranking from prospective discovery and require field verification.

This checklist is a quality-control aid, not a substitute for archaeological review, permits or field validation.
