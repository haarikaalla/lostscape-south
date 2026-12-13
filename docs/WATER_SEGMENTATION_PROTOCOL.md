# Water segmentation: evidence gate and executable design

## Current evidence

The approved OSM archive contains 28,156 mapped water/tank/reservoir reference objects. Most are ways or relations and are therefore candidates for polygon retrieval, but the stored export contains only centroids. A way or relation is not automatically a valid closed water polygon. Consequently, no raster mask, pixel-level IoU, U-Net result or SegFormer result is currently claimed.

The aggregate, coordinate-free audit is in `results/tables/water_segmentation_readiness.csv`. It is regenerated with:

```bash
python -m src.eval.water_segmentation_readiness
```

## Required evidence gate

1. Retrieve boundary geometry only for the already approved OSM object IDs, respecting ODbL and Overpass limits.
2. Record retrieval date, tags, geometry validity, closure status and repair operations.
3. Remove nodes, invalid rings, tiny artefacts, duplicates and polygons crossing the study boundary.
4. Rasterize verified polygons against matched Sentinel-2/Sentinel-1/DEM chips; preserve a private object-to-mask key.
5. Split by 50-km spatial blocks and by state before augmentation. No polygon or touching chip may cross splits.
6. Compare NDWI, JRC occurrence, morphology/edge baselines and a small U-Net under identical splits.
7. Report IoU, Dice/F1, boundary F1, precision and recall with spatial-block bootstrap intervals.
8. Repeat evaluation on the 18 documentary references separately, but mark it statistically unreliable.

## Claim boundary

Even successful segmentation would detect mapped or image-visible water boundaries. It would not establish that a tank is ancient, engineered, archaeologically associated or currently functional. Dating requires documentary or field evidence.
