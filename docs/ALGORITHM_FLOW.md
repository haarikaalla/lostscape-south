# Algorithm and evidence flow

These diagrams describe code paths that exist in the repository. Grey or blocked components are future work and are not represented as completed experiments.

## End-to-end public-safe workflow

```mermaid
flowchart LR
    A[Open documented inventories\nOSM · Wikidata · ASI/government lists] --> B[Coordinate validation\ndeduplication · source audit]
    C[Earth observation\nSentinel-2 · Sentinel-1 · Landsat] --> D[Seasonal optical/SAR/time-series features]
    E[Context\nSRTM · CHIRPS · WorldCover · Dynamic World · MERIT] --> F[Terrain · rainfall · land cover · pressure features]
    B --> G[Positive and unlabeled samples]
    D --> G
    F --> G
    G --> H1[LR / MaxEnt-style baseline]
    G --> H2[Random forest]
    G --> H3[Histogram gradient boosting]
    G --> H4[PU bagging]
    G --> H5[PyTorch CNN / nnPU\nnarrow 10 m patches]
    H1 & H2 & H3 & H4 & H5 --> I[Spatial evaluation\nblocks · buffers · state holdout · cluster holdout]
    I --> J[Calibration · conformal sets · block bootstrap]
    J --> K[Generalized probability · uncertainty · risk · review priorities]
    K --> L[Privacy scan and public aggregate release]
```

## Validation-geometry benchmark

```mermaid
flowchart TB
    S[Identical samples, features and model settings] --> R[Random point split]
    S --> B[Spatial blocks]
    S --> BF[Spatial blocks + geographic buffer]
    S --> ST[Leave-one-state-out]
    S --> CL[Leave-one-cluster-out]
    R & B & BF & ST & CL --> M[PR-AUC · prevalence · lift · recall-at-area]
    M --> I[Inflation = random PR-AUC - buffered PR-AUC]
    I --> P[Compare with coordinates-only and nearest-positive baselines]
    P --> Q[Accept, weaken or reject transfer claim]
```

## Implemented deep-learning path

```mermaid
flowchart LR
    P[Real 64×64 patches\n10 m optical/SAR channels] --> N[Training-fold normalization]
    N --> A[Deterministic flips]
    A --> C[Small PyTorch CNN]
    C --> V[Inner spatial validation block]
    V --> T[Learning-rate selection and early stopping]
    T --> O[Untouched outer spatial/state test]
    O --> R[Per-state PR-AUC · prevalence · lift · reliability flag]
    N --> U[nnPU CNN pilot]
    U --> O
```

The convergence-trained CNN remains a **narrow megalithic patch experiment**. Andhra Pradesh, Karnataka and Kerala have fewer than 20 positive test patches and are reported as unreliable. It is not a broad four-state foundation-model result.

## Water-reference contrast

```mermaid
flowchart LR
    OSM[OSM reservoir/tank references\nunknown age] --> W[Balanced references and controls]
    JRC[JRC Global Surface Water] --> X[Sentinel-1/2 + water persistence + terrain]
    SRTM[SRTM / MERIT proxies] --> X
    W --> X
    X --> G[Gradient boosting / logistic regression]
    G --> V[Random vs buffered vs state-holdout evaluation]
    V --> C[Mapped-water-reference screening]
    C --> N[No inference of age or ancient engineering]
```

## Explicitly unavailable DL components

| Component | Status | Blocking evidence requirement |
|---|---|---|
| Prithvi-EO/TerraTorch broad-site encoder | Blocked | Matched broad-site multispectral patch archive and verified weight/licence workflow |
| DINOv2/timm broad-site encoder | Blocked | Approved RGB band mapping and matched broad-site patches |
| Small U-Net water segmentation | Limited pilot complete | 302 OSM-derived masks; leave-one-state-out; not independent validation or evidence of age |
| SegFormer / independently validated tank segmentation | Blocked | Independent documentary polygon masks and sufficient Kerala imagery |
| Foundation-model claim | Not made | No comparable executed result under identical spatial splits |

Adding a framework dependency without the required labels would not constitute a scientific experiment. These components remain in the feasibility audit rather than the result ledger.
