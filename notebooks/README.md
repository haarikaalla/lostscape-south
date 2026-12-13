# Notebooks

The notebooks are presentation and exploration layers over committed, public-safe results. Production computations remain in `src/` and `scripts/`.

## Colab results explorer

[`LostScape_South_Results_Explorer.ipynb`](LostScape_South_Results_Explorer.ipynb) rebuilds the core evidence views from `results/tables/`:

- random-versus-buffered spatial-validation inflation;
- synthetic-mechanism falsification and real-data overlay;
- source/state concentration;
- construction-pressure backtesting and survey allocation;
- water-reference detection and DEM-proxy cascade vulnerability;
- negative results and claim boundaries.

It contains no precise archaeological coordinates and fails rather than inventing a result when an expected table or column is absent.

To run in Colab, open the notebook from GitHub. The bootstrap cell clones the public repository when `results/tables/` is not already present. To select a non-default branch, set `REPO_BRANCH` before running the bootstrap cell.
