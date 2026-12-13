# Geology sensitivity results

Macrostrat was used as the approved openly licensed alternative while GSI BHUKOSH remained inaccessible and registration-gated. This is a sensitivity experiment on a small-scale global layer, not a substitute for GSI 1:50,000 lithology.

## Resolution and coverage

Macrostrat covered 98.1–99.9% of the four-state coarse grid, but southern India resolved to only one underlying source: source 154, *Generalized Geology of the World*, reported by Macrostrat at `tiny` scale. Each state contained only 5–13 distinct map units and three broad classes: igneous, metamorphic and sedimentary. Median state-intersection polygon sizes were 3,550–10,581 km². Sources: `results/tables/macrostrat_coverage.csv`, `results/tables/macrostrat_polygon_resolution.csv`.

## Held-out-state results

Adding Macrostrat did not reliably improve PR-AUC in any held-out state. For all-site labels the paired mean changes were -0.00358 Andhra Pradesh, -0.00028 Karnataka, -0.02677 Kerala and -0.00147 Tamil Nadu; every 95% bootstrap interval included zero. For the statistically reliable Tamil Nadu megalith test, the change was -0.00183 with a 95% interval of -0.02291 to 0.01989. Andhra Pradesh, Karnataka and Kerala megalith tests each contained fewer than 20 positives and are explicitly unreliable. Sources: `results/tables/geology_state_transfer_summary.csv`, `results/tables/geology_increment.csv`.

## State-proxy checks

In pooled spatial-block tests, adding geology beyond remote sensing plus state changed PR-AUC by only +0.00097 for all sites and +0.00003 for megaliths; both intervals included zero. Within-state geology increments also included zero in every comparison. A state-only model was stronger than geology-only for pooled megalith labels, demonstrating substantial regional/source structure rather than geological evidence. Sources: `results/tables/geology_proxy_checks.csv`, `results/tables/geology_increment.csv`.

Tamil Nadu contains 159 of the 174 precise megalith records, and 150 of its 159 records (94.3%) originate from the ASI-Bhuvan-WLM2018 compilation. This is documentation/source concentration and cannot be interpreted as true archaeological density. Source: `results/tables/megalith_source_bias.csv`.

## Claim boundary

The experiment found no reliable incremental value from the available Macrostrat layer. Because its mapped units span thousands of square kilometres, this null result does **not** rule out an effect of local lithology, laterite, weathering, stone availability or geological contacts. A meaningful test still requires accessible, item-licensed GSI 1:50,000 data or another genuinely regional geological map.
