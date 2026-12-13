"""V3 Phase 1: deduplication and archaeological inflation audit."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.spatial.distance import cdist
from sklearn.cluster import DBSCAN
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, train_test_split

from src.eval.reality_check_benchmark import (
    ROOT, SEEDS, EARTH_KM, buffered_train, tabular_predictions, terrain_features,
)
from src.models.cnn_experiment import _cnn_predict, _normalize, _patch_statistics
from src.models.fine_pu_experiment import _nnpu_fit_predict, _pu_bagging

OUT = ROOT / "results/tables_v3"
PRIVATE = ROOT / "data/private/v3"
MODELS = ("logistic_regression", "random_forest", "gradient_boosting", "pu_bagging", "cnn", "nnpu")


def norm_name(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.sub(r"[^a-z0-9]+", " ", text).split()))


def similarity(a: str, b: str) -> float:
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def deduplicate() -> tuple[pd.DataFrame, set[str]]:
    data = pd.read_csv(ROOT / "data/private/master_inventory_precise.csv")
    lat0 = np.radians(data.lat.mean())
    xy = np.column_stack([data.lon * 111.32 * np.cos(lat0), data.lat * 110.57])
    distance = cdist(xy, xy) * 1000
    names = data.name.map(norm_name).to_numpy()
    parent = np.arange(len(data))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    def union(i, j):
        a, b = find(i), find(j)
        if a != b: parent[b] = a

    pairs = []
    for i, j in zip(*np.where(np.triu(distance <= 250, 1))):
        sim = similarity(names[i], names[j])
        same_id = data.iloc[i].source == data.iloc[j].source and data.iloc[i].source_id == data.iloc[j].source_id
        candidate = bool(sim >= .80 or same_id)
        pairs.append({"state": data.iloc[i].state, "source_a": data.iloc[i].source, "source_b": data.iloc[j].source,
                      "distance_m": distance[i, j], "name_similarity": sim, "same_site_candidate": candidate})
        if candidate: union(i, j)
    groups = {}
    for i in range(len(data)): groups.setdefault(find(i), []).append(i)
    priority = {"ASI-Bhuvan-WLM2018": 0, "Wikidata": 1, "OpenStreetMap": 2}
    keep, removed = [], []
    for members in groups.values():
        ordered = sorted(members, key=lambda i: (priority.get(data.iloc[i].source, 9), pd.isna(data.iloc[i].name),
                                                  pd.isna(data.iloc[i].discovery_year), str(data.iloc[i].source_id)))
        keep.append(ordered[0]); removed.extend(ordered[1:])
    dedup = data.iloc[keep].copy().reset_index(drop=True)
    dedup["dedup_version"] = "v3_250m_name080"
    PRIVATE.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    dedup.to_csv(PRIVATE / "master_inventory_precise_dedup_v3.csv", index=False)
    pd.DataFrame(pairs, columns=["state", "source_a", "source_b", "distance_m", "name_similarity", "same_site_candidate"]).to_csv(
        OUT / "phase1_duplicate_pairs.csv", index=False
    )
    rem = data.iloc[removed].groupby(["state", "source"]).size().rename("removed_n").reset_index() if removed else pd.DataFrame(columns=["state","source","removed_n"])
    rem.to_csv(OUT / "phase1_removed_counts.csv", index=False)
    kept_ids = set(dedup.source_id.astype(str))
    pd.DataFrame([{"input_n":len(data),"deduplicated_n":len(dedup),"removed_n":len(removed),"rule":"250m_and_name_similarity_ge_0.80"}]).to_csv(OUT/"phase1_dedup_summary.csv",index=False)
    return dedup, kept_ids


def load_samples(kept_ids: set[str]):
    z=np.load(ROOT/"data/private/patches_10m_64x64.npz")
    patches,y,ids,states,blocks=z["patches"],z["labels"].astype(int),z["sample_ids"].astype(str),z["states"].astype(str),z["spatial_blocks"].astype(str)
    manifest=pd.read_csv(ROOT/"data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    keep=(y==0)|manifest.source_record.astype(str).isin(kept_ids).to_numpy()
    patches,y,ids,states,blocks=patches[keep],y[keep],ids[keep],states[keep],blocks[keep]
    manifest=manifest.iloc[np.flatnonzero(keep)]
    coords=manifest[["latitude","longitude"]].to_numpy()
    x=np.concatenate([_patch_statistics(patches),terrain_features(ids)],axis=1)
    source=np.where(manifest.source_record.astype(str).str.startswith("ASI-"),"ASI-Bhuvan-WLM2018",
                    np.where(manifest.source_record.astype(str).str.startswith("Q"),"Wikidata",
                             np.where(manifest.source_record.astype(str).str.contains("/"),"OpenStreetMap","unlabelled")))
    return patches,y,ids,states,blocks,coords,x,source


def splits(y,states,blocks,coords,seed):
    idx=np.arange(len(y)); tr,te=train_test_split(idx,test_size=.25,stratify=y,random_state=seed); yield "random","random",0,tr,te
    for fold,(tr,te) in enumerate(GroupKFold(3).split(idx,y,blocks)):
        yield "block_225km",f"fold_{fold}",fold,tr,te
        yield "buffered_225km_25km",f"fold_{fold}",fold,buffered_train(tr,te,coords,25),te
    for state in sorted(set(states)):
        yield "leave_one_state_out",state,0,idx[states!=state],idx[states==state]
    pos=idx[y==1]; cl=DBSCAN(eps=50/EARTH_KM,min_samples=3,metric="haversine").fit_predict(np.radians(coords[pos]))
    for cluster in sorted(set(cl)-{-1}):
        members=pos[cl==cluster]; d=cdist(coords,coords[members]); te=idx[d.min(1)<=.45]; tr=idx[d.min(1)>.68]
        yield "leave_one_cluster_out",f"cluster_{cluster}",cluster,tr,te
    site=DBSCAN(eps=1/EARTH_KM,min_samples=1,metric="haversine").fit_predict(np.radians(coords[pos]))
    groups=np.arange(len(y))+100000
    groups[pos]=site
    for fold,(tr,te) in enumerate(GroupKFold(3).split(idx,y,groups)):
        yield "site_grouped",f"fold_{fold}",fold,tr,te


def predict(model,patches,x,y,tr,te,seed):
    if model in {"logistic_regression","random_forest","gradient_boosting"}: return tabular_predictions(model,x,y,tr,te,seed)
    if model=="pu_bagging": return _pu_bagging(x[tr],y[tr],x[te],3,seed,5)
    if model=="cnn": return _cnn_predict(patches,y,tr,te,seed)
    a,b=_normalize(patches[tr],patches[te]); return _nnpu_fit_predict(a,y[tr],b,.25,seed,3)


def benchmark(data, scenarios):
    patches,y,ids,states,blocks,coords,x,source=data; rows=[]
    for scenario,mask in scenarios.items():
        sub=np.flatnonzero(mask)
        scenario_models = MODELS if scenario == "deduplicated_full" else MODELS[:4]
        for seed in SEEDS:
            for design,held,fold,tr0,te0 in splits(y[sub],states[sub],blocks[sub],coords[sub],seed):
                tr,te=sub[tr0],sub[te0]
                if len(te)==0 or y[te].sum()==0 or y[tr].sum()<2 or (y[tr]==0).sum()<2: continue
                for model in scenario_models:
                    p=predict(model,patches,x,y,tr,te,seed)
                    rows.append(pd.DataFrame({"scenario":scenario,"design":design,"held_out":held,"fold":fold,"seed":seed,
                        "model":model,"sample_id":ids[te],"block":blocks[te],"y":y[te],"p":p}))
                train_pos=tr[y[tr]==1]; p=-cdist(coords[te],coords[train_pos]).min(1)
                rows.append(pd.DataFrame({"scenario":scenario,"design":design,"held_out":held,"fold":fold,"seed":seed,
                    "model":"nearest_training_positive","sample_id":ids[te],"block":blocks[te],"y":y[te],"p":p}))
    pred=pd.concat(rows,ignore_index=True); pred.to_csv(PRIVATE/"phase1_predictions.csv",index=False)
    out=[]
    for keys,g in pred.groupby(["scenario","design","model","seed"]):
        fold=[average_precision_score(f.y,f.p) for _,f in g.groupby("fold") if f.y.nunique()==2]
        ap=average_precision_score(g.y,g.p); prev=g.y.mean()
        out.append({"scenario":keys[0],"design":keys[1],"model":keys[2],"seed":keys[3],"pooled_pr_auc":ap,
                    "mean_fold_pr_auc":np.mean(fold) if fold else np.nan,"prevalence":prev,"lift":ap/prev,
                    "test_n":len(g),"test_positive_n":int(g.y.sum()),"reliable_n_ge_20":int(g.y.sum())>=20})
    pd.DataFrame(out).to_csv(OUT/"phase1_model_runs.csv",index=False)
    return pred


def attribution(pred):
    rows=[]
    for (scenario,model),g in pred.groupby(["scenario","model"]):
        values={}
        for design in ("random","buffered_225km_25km"):
            part=g[g.design.eq(design)]
            values[design]=np.mean([average_precision_score(s.y,s.p) for _,s in part.groupby("seed")]) if len(part) else np.nan
        rows.append({"scenario":scenario,"model":model,"random_pr_auc":values["random"],"buffered_pr_auc":values["buffered_225km_25km"],
                     "inflation":values["random"]-values["buffered_225km_25km"]})
    frame=pd.DataFrame(rows); frame.to_csv(OUT/"phase1_inflation_attribution.csv",index=False)


def main():
    dedup,kept=deduplicate(); data=load_samples(kept)
    y,states,source=data[1],data[3],data[7]
    scenarios={"deduplicated_full":np.ones(len(y),bool),
               "asi_removed":~((y==1)&(source=="ASI-Bhuvan-WLM2018")),
               "tamil_nadu_removed":states!="Tamil Nadu"}
    pred=benchmark(data,scenarios); attribution(pred)
    meta={"inventory_sha256":hashlib.sha256((PRIVATE/"master_inventory_precise_dedup_v3.csv").read_bytes()).hexdigest(),
          "seeds":SEEDS,"models":MODELS,"deduplicated_positive_n":int(data[1].sum())}
    (OUT/"phase1_metadata.json").write_text(json.dumps(meta,indent=2,default=list))

if __name__=="__main__":
    torch.set_num_threads(4); main()
