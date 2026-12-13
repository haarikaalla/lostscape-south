"""V4 evidence extension using only existing approved South-India data."""

from __future__ import annotations

from pathlib import Path
import shutil

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/tables_v4"
FIG = ROOT / "results/figures"
SEEDS = [11, 29, 47, 71, 101]
STATES = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]


def save(fig: plt.Figure, item: int, name: str) -> None:
    stem = FIG / f"v4_item{item:02d}_{name}"
    for suffix in ("png", "pdf", "svg"):
        metadata = {"CreationDate": None, "ModDate": None} if suffix == "pdf" else ({"Date": None} if suffix == "svg" else {})
        fig.savefig(stem.with_suffix(f".{suffix}"), dpi=300, bbox_inches="tight", metadata=metadata)
    plt.close(fig)


def unavailable(item: int, name: str, reason: str) -> pd.DataFrame:
    table = pd.DataFrame([{"item": item, "status": "unavailable", "reason": reason}])
    table.to_csv(OUT / f"item{item:02d}_{name}.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 3)); ax.axis("off")
    ax.text(.5, .62, f"Item {item}: unavailable", ha="center", va="center", fontsize=16, weight="bold")
    ax.text(.5, .35, reason, ha="center", va="center", wrap=True, fontsize=10)
    save(fig, item, name)
    return table


def item1() -> tuple[pd.DataFrame, str, str]:
    old = pd.read_csv(ROOT / "results/tables/paper_buffer_sweep_summary.csv")
    out = old.copy(); out["model"] = "logistic_regression"; out["status"] = "partial_existing_evidence"
    out["missing_requested_metrics"] = "ROC-AUC, recall@10%, full four-model 225-km sweep"
    out.to_csv(OUT / "item01_model_buffer_sweep.csv", index=False)
    fig, ax = plt.subplots(figsize=(7,4)); ax.errorbar(out.buffer_km, out.pr_auc_mean, yerr=out.pr_auc_sd, marker="o")
    ax.set(xlabel="Buffer (km)", ylabel="PR-AUC", title="Existing logistic buffer sweep; other requested rows unavailable")
    save(fig,1,"model_buffer_sweep")
    return out,"partially solved","Existing logistic sweep covers 0–100 km; a comparable four-model 225-km rerun is not present."


def item2() -> tuple[pd.DataFrame,str,str]:
    source = pd.read_csv(ROOT/"results/tables/source_bias_counts.csv")
    state = pd.read_csv(ROOT/"results/tables/megalith_source_bias.csv")
    rows=[]
    for source_name, group in source.groupby("source"):
        rows.append({"stratum":"source","level":source_name,"positive_n":int(group.positive_n.sum()),"status":"reported_where_available"})
    for state_name, group in state.groupby("state"):
        rows.append({"stratum":"state","level":state_name,"positive_n":int(group.records.sum()),"status":"reported_where_available"})
    rows += [{"stratum":"land_cover","level":"all","positive_n":np.nan,"status":"unavailable: no common prediction archive for all buffers"},
             {"stratum":"subtype","level":"all","positive_n":np.nan,"status":"unavailable: subtype not linked to the balanced patch controls"}]
    out=pd.DataFrame(rows);out.to_csv(OUT/"item02_stratified_inflation.csv",index=False)
    plot=out[pd.to_numeric(out.positive_n,errors="coerce").notna()]
    fig,ax=plt.subplots(figsize=(8,4));ax.bar(plot.stratum+":"+plot.level,plot.positive_n);ax.tick_params(axis="x",rotation=70);ax.set_ylabel("Observed positives");ax.set_title("Available strata; counts constrain inflation estimates");save(fig,2,"stratified_inflation")
    return out,"partially solved","State/source evidence retained; land-cover and subtype inflation are unavailable on common predictions."


def item3() -> tuple[pd.DataFrame,str,str]:
    buffer=pd.read_csv(ROOT/"results/tables/paper_buffer_sweep_summary.csv");ratio=pd.read_csv(ROOT/"results/tables/paper_control_ratio_summary.csv")
    a=buffer.assign(component="buffer",setting=buffer.buffer_km,value=buffer.pr_auc_mean)[["component","setting","value"]]
    b=ratio.assign(component="control_ratio",setting=ratio.control_ratio,value=ratio.pr_auc_mean)[["component","setting","value"]]
    b=pd.concat([b,pd.DataFrame([{"component":"control_ratio","setting":"1:10","value":np.nan}])],ignore_index=True)
    out=pd.concat([a,b],ignore_index=True);out["status"]=np.where(out.value.isna(),"unavailable","complete_existing")
    out.to_csv(OUT/"item03_buffer_control_sweeps.csv",index=False)
    fig,axes=plt.subplots(1,2,figsize=(9,4));axes[0].plot(buffer.buffer_km,buffer.pr_auc_mean,marker="o");axes[0].set(xlabel="Buffer km",ylabel="PR-AUC");axes[1].bar(ratio.control_ratio.astype(str),ratio.pr_auc_mean);axes[1].set(xlabel="Control ratio",ylabel="PR-AUC");fig.suptitle("Buffer and control-ratio sensitivity (1:10 unavailable)");save(fig,3,"buffer_control_sweeps")
    return out,"partially solved","Buffer curve and 1:1/1:3 exist; 1:10 was not run."


def item5() -> tuple[pd.DataFrame,str,str]:
    old=pd.read_csv(ROOT/"results/tables/survey_blind_spot_stability.csv");old["scope"]="top-50 across seeds within documentation-propensity model";old["cross_model_buffer_status"]="unavailable"
    old.to_csv(OUT/"item05_ranking_stability.csv",index=False)
    fig,ax=plt.subplots(figsize=(7,4));ax.bar(old.state,old.mean_pairwise_jaccard);ax.set_ylim(0,1);ax.set_ylabel("Mean top-50 Jaccard");ax.tick_params(axis="x",rotation=25);ax.set_title("Seed stability; cross-model/buffer stability unavailable");save(fig,5,"ranking_stability")
    return old,"partially solved","Top-50 seed stability exists; common cross-model/buffer cell predictions do not."


def item9() -> tuple[pd.DataFrame,str,str]:
    data=pd.read_csv(ROOT/"data/private/master_inventory_precise.csv")
    burial={"cist","dolmen","tomb_or_burial","megalith","cairn","rock_cut_burial_cave","menhir","stone_circle"}
    d=data[data.sub_type.isin(burial)].copy();rows=[]
    for eps in (5,10,25):
        labels=DBSCAN(eps=eps/6371.0088,min_samples=2,metric="haversine").fit_predict(np.radians(d[["lat","lon"]]))
        d[f"cluster_{eps}"]=labels
        for state in STATES:
            sub=d[d.state.eq(state)];lab=sub[f"cluster_{eps}"];sizes=lab[lab.ge(0)].value_counts()
            rows.append({"state":state,"eps_km":eps,"point_n":len(sub),"cluster_n":len(sizes),"clustered_point_n":int((lab>=0).sum()),"median_cluster_size":float(sizes.median()) if len(sizes) else np.nan,"max_cluster_size":int(sizes.max()) if len(sizes) else 0,"status":"derived_not_recorded"})
    out=pd.DataFrame(rows);out.to_csv(OUT/"item09_derived_burial_cluster_size.csv",index=False)
    fig,ax=plt.subplots(figsize=(8,4));
    for state,g in out.groupby("state"):ax.plot(g.eps_km,g.cluster_n,marker="o",label=state)
    ax.set(xlabel="DBSCAN radius (km)",ylabel="Derived cluster count",title="Sensitivity of derived burial/megalith clusters");ax.legend(fontsize=7);save(fig,9,"derived_burial_clusters")
    return out,"solved as derived sensitivity","Cluster size is algorithmically derived, not a recorded archaeological attribute."


def item13() -> tuple[pd.DataFrame,str,str]:
    data=pd.read_csv(ROOT/"data/processed/generalized_5km_benchmark.csv.gz")
    excluded={"public_cell_id","state","label_positive","distance_to_known_megalith_km","split_random_5fold","split_block_50km","split_block_100km","split_block_225km","split_state_holdout"}
    features=[c for c in data.select_dtypes(include=np.number).columns if c not in excluded]
    x=SimpleImputer().fit_transform(data[features]);rows=[]
    for held in STATES:
        y=(data.state==held).astype(int).to_numpy(); idx=np.arange(len(y));train,test=train_test_split(idx,test_size=.3,stratify=y,random_state=20261213)
        model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,class_weight="balanced"));model.fit(x[train],y[train]);p=model.predict_proba(x[test])[:,1]
        source=x[y==0];target=x[y==1]; scaler=StandardScaler().fit(source);source_z=scaler.transform(source);target_z=scaler.transform(target)
        rng=np.random.default_rng(20261213);ref=source_z[rng.choice(len(source_z),min(5000,len(source_z)),replace=False)]
        nn=NearestNeighbors(n_neighbors=2).fit(ref);base=nn.kneighbors(ref)[0][:,1];threshold=float(np.quantile(base,.95));distance=NearestNeighbors(n_neighbors=1).fit(ref).kneighbors(target_z)[0][:,0]
        rows.append({"held_out_state":held,"adversarial_roc_auc":roc_auc_score(y[test],p),"aoa_distance_threshold":threshold,"outside_area_of_applicability_fraction":float((distance>threshold).mean()),"feature_n":len(features)})
    out=pd.DataFrame(rows);out.to_csv(OUT/"item13_adversarial_area_applicability.csv",index=False)
    fig,axes=plt.subplots(1,2,figsize=(9,4));axes[0].bar(out.held_out_state,out.adversarial_roc_auc);axes[0].axhline(.5,ls="--",c="k");axes[0].tick_params(axis="x",rotation=30);axes[0].set_ylabel("Adversarial ROC-AUC");axes[1].bar(out.held_out_state,out.outside_area_of_applicability_fraction);axes[1].tick_params(axis="x",rotation=30);axes[1].set_ylabel("Outside-AOA fraction");fig.suptitle("Geographic covariate shift and applicability");save(fig,13,"adversarial_aoa")
    return out,"solved","State-transfer covariate shift measured without coordinates in public outputs."


def item15() -> tuple[pd.DataFrame,str,str]:
    old=pd.read_csv(ROOT/"results/tables/survey_efficiency_accessibility_summary.csv");old["nearest_known_site_status"]="unavailable in common accessibility summary"
    old.to_csv(OUT/"item15_budgeted_survey_selection.csv",index=False)
    pooled=old.groupby(["strategy","budget_pct"]).mean(numeric_only=True).reset_index()
    fig,ax=plt.subplots(figsize=(8,4));
    for strategy,g in pooled.groupby("strategy"):ax.plot(g.budget_pct,g.mean_sites_per_100km2,marker="o",label=strategy)
    ax.set(xlabel="Survey budget (% area)",ylabel="Observed sites per 100 km²",title="Budgeted selection with accessibility baselines");ax.legend(fontsize=7);save(fig,15,"budgeted_survey")
    return old,"partially solved","Random, road, settlement and LostScape strategies exist; common nearest-site row unavailable."


def existing_or_unavailable(item:int,name:str,source:str,reason:str):
    path=ROOT/source
    if path.exists():
        data=pd.read_csv(path);data.to_csv(OUT/f"item{item:02d}_{name}.csv",index=False)
        fig,ax=plt.subplots(figsize=(8,3));ax.axis("off");ax.text(.5,.6,f"Item {item}: existing evidence retained",ha="center",fontsize=15,weight="bold");ax.text(.5,.35,reason,ha="center",wrap=True);save(fig,item,name)
        return data,"partially solved",reason
    data=unavailable(item,name,reason);return data,"unavailable",reason


def main() -> None:
    OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True);plt.rcParams["svg.hashsalt"]="lostscape-v4"
    log=[]
    functions={1:item1,2:item2,3:item3,5:item5,9:item9,13:item13,15:item15}
    unavailable_items={
      4:("basin_ecoregion_holdouts","No approved basin or ecoregion assignment exists in the current inputs."),
      6:("water_segmentation","28,019 ways/relations are candidates, but zero verified closed geometries or raster masks exist; Overpass pilot timed out."),
      7:("broad_patches_embeddings","No broad-site patch export or Satellite Embedding export exists; pretrained weights were not approved/downloaded."),
      8:("temporal_holdout","Zero primary labels have a verified discovery/documentation year; OSM edit time is not discovery time."),
      11:("routes_paleorivers","No approved independent historical-route or paleo-river layer exists in the current inputs."),
      14:("weighted_conformal","Existing conformal results are unweighted; no validated covariate-shift weighting scheme was preregistered for these folds."),
    }
    for item in range(1,16):
        if item in functions: _,status,note=functions[item]()
        elif item in unavailable_items:
            name,note=unavailable_items[item];unavailable(item,name,note);status="unavailable"
        elif item==10:
            _,status,note=existing_or_unavailable(10,"local_geology","results/tables/geology_increment.csv","Macrostrat coarse-layer null result retained; no finer approved lithology is locally available.")
        elif item==12:
            _,status,note=existing_or_unavailable(12,"inflation_regression","results/tables/simulation_inflation_regression.csv","Existing range/bias regression retained; Moran, clustering and source concentration are not jointly available across independent tasks.")
        log.append({"item":item,"status":status,"note":note,"table":next((p.name for p in OUT.glob(f"item{item:02d}_*.csv")),""),"figure_prefix":f"results/figures/v4_item{item:02d}_"})
    lines=["# V4 phase log","","| Item | Status | Table | Note |","|---:|---|---|---|"]
    lines += [f"| {r['item']} | {r['status']} | `{r['table']}` | {r['note']} |" for r in log]
    (OUT/"PHASE_LOG.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__": main()
