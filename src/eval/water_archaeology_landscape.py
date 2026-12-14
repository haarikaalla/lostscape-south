"""Public-safe water/archaeology association and sensor-disagreement analyses."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/tables_v4"
FIG = ROOT / "results/figures"
SEED = 20261213
STATES = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]


def state_name(feature_file: pd.Series) -> pd.Series:
    return (feature_file.str.removeprefix("features_5km_").str.removesuffix(".csv")
            .str.replace("_", " ").str.title())


def nearest_water_association() -> pd.DataFrame:
    grid=pd.read_csv(ROOT/"data/private/model_table.csv")
    grid["state"]=state_name(grid.feature_file)
    water=pd.read_csv(ROOT/"data/private/tanks/osm_tank_references_state_assigned_private.csv")
    inventory=pd.read_csv(ROOT/"data/private/v3/master_inventory_precise_dedup_v3.csv")
    grid["broad_documented_site_positive"]=0
    for state in STATES:
        grid_index=grid.index[grid.state.eq(state)].to_numpy();sites=inventory[inventory.state.eq(state)]
        latitude0=np.deg2rad(grid.loc[grid_index,"latitude"].mean())
        grid_xy=np.c_[grid.loc[grid_index,"longitude"]*111.32*np.cos(latitude0),grid.loc[grid_index,"latitude"]*110.57]
        site_xy=np.c_[sites.lon*111.32*np.cos(latitude0),sites.lat*110.57]
        distance,nearest=cKDTree(grid_xy).query(site_xy)
        cells=np.unique(grid_index[nearest[distance<=5]])
        grid.loc[cells,"broad_documented_site_positive"]=1
    grid["elevation_bin"]=grid.groupby("state").elevation_m.transform(
        lambda values: pd.qcut(values,5,labels=False,duplicates="drop"))
    rows=[];rng=np.random.default_rng(SEED)
    scopes={"narrow_megalith":"label_positive","broad_documented_site":"broad_documented_site_positive"}
    for scope,label_column in scopes.items():
        for state in STATES:
            subset=grid[grid.state.eq(state)].copy();points=water[water.state.eq(state)]
            if points.empty: continue
            # Equirectangular kilometres are adequate for within-state nearest-neighbour matching.
            latitude0=np.deg2rad(subset.latitude.mean())
            tree=cKDTree(np.c_[points.lon*111.32*np.cos(latitude0),points.lat*110.57])
            subset["nearest_osm_water_km"]=tree.query(np.c_[subset.longitude*111.32*np.cos(latitude0),subset.latitude*110.57])[0]
            positives=subset[subset[label_column].eq(1)]
            controls=subset[subset[label_column].eq(0)]
            available=set(controls.index);pairs=[]
            for _,positive in positives.sample(frac=1,random_state=SEED).iterrows():
                candidates=controls.loc[list(available)]
                candidates=candidates[(candidates.worldcover.eq(positive.worldcover)) & (candidates.elevation_bin.eq(positive.elevation_bin))]
                if candidates.empty: continue
                # Match built context as an accessibility/development proxy.
                chosen=(candidates.built_probability-positive.built_probability).abs().idxmin()
                available.remove(chosen);pairs.append(positive.nearest_osm_water_km-controls.loc[chosen,"nearest_osm_water_km"])
            differences=np.asarray(pairs);observed=float(np.median(differences))
            bootstrap=np.array([np.median(rng.choice(differences,len(differences),replace=True)) for _ in range(5000)])
            ci=np.quantile(bootstrap,[.025,.975])
            null=np.array([np.median(differences*rng.choice([-1,1],len(differences))) for _ in range(10000)])
            p=float((np.sum(null<=observed)+1)/(len(null)+1)) if observed<0 else float((np.sum(null>=observed)+1)/(len(null)+1))
            rows.append(dict(class_scope=scope,state=state,positive_cells=len(positives),median_matched_pairs=len(pairs),
                median_distance_difference_km=observed,ci_low=ci[0],ci_high=ci[1],
                probability_no_closer=p,reliable_n20=bool(len(positives)>=20),
                interpretation="negative means documented-site cells are closer to OSM water than matched controls"))
    result=pd.DataFrame(rows);result.to_csv(OUT/"archaeology_osm_water_association.csv",index=False);return result


def disagreement() -> tuple[pd.DataFrame,pd.DataFrame]:
    data=pd.read_csv(ROOT/"data/private/tanks/tank_features_30m.csv")
    layers={"JRC occurrence":"jrc_occurrence","S2 water frequency":"s2_water_frequency","Post MNDWI":"post_mndwi","SAR water proxy":"vv_med"}
    transformed=pd.DataFrame(index=data.index)
    for name,column in layers.items():
        values=data[column].replace(-9999,np.nan)
        if name=="SAR water proxy": values=-values
        transformed[name]=values.groupby(data.state).rank(pct=True)
    data["cross_sensor_disagreement_sd"]=transformed.std(axis=1)
    summary=data.groupby(["state","label"],as_index=False).agg(
        sample_n=("sample_id","count"),disagreement_mean=("cross_sensor_disagreement_sd","mean"),
        disagreement_median=("cross_sensor_disagreement_sd","median"))
    summary["label_type"]=summary.label.map({0:"sampled control",1:"OSM/documentary water reference"})
    summary.to_csv(OUT/"water_cross_sensor_disagreement.csv",index=False)
    correlations=[]
    for state in STATES:
        subset=transformed.loc[data.state.eq(state)]
        for left in transformed.columns:
            for right in transformed.columns:
                value=spearmanr(subset[left],subset[right],nan_policy="omit").statistic
                correlations.append(dict(state=state,layer_a=left,layer_b=right,spearman_r=value,sample_n=len(subset)))
    correlation=pd.DataFrame(correlations);correlation.to_csv(OUT/"water_cross_sensor_correlations.csv",index=False)
    return summary,correlation


def main()->None:
    OUT.mkdir(parents=True,exist_ok=True);association=nearest_water_association();summary,correlation=disagreement()
    fig,axes=plt.subplots(1,2,figsize=(11,4.6))
    plot_association=association[association.class_scope.eq("broad_documented_site")].reset_index(drop=True)
    colors=np.where(plot_association.reliable_n20,"#0f766e","#9ca3af")
    for index,row in plot_association.iterrows():
        axes[0].errorbar(index,row.median_distance_difference_km,
            yerr=[[row.median_distance_difference_km-row.ci_low],[row.ci_high-row.median_distance_difference_km]],
            fmt="none",ecolor=colors[index],capsize=4)
    axes[0].scatter(range(len(plot_association)),plot_association.median_distance_difference_km,c=colors);axes[0].axhline(0,color="black",lw=1)
    axes[0].set_xticks(range(len(plot_association)),plot_association.state,rotation=25,ha="right");axes[0].set_ylabel("Matched median distance difference (km)");axes[0].set_title("Broad documented-site cells vs matched controls\n(distance to mapped OSM water)")
    pivot=summary.pivot(index="state",columns="label_type",values="disagreement_mean")
    pivot.plot.bar(ax=axes[1],color=["#60a5fa","#f59e0b"]);axes[1].set_ylabel("Mean cross-sensor rank disagreement (SD)");axes[1].set_title("JRC · Sentinel-2 · MNDWI · SAR disagreement");axes[1].tick_params(axis="x",rotation=25);axes[1].legend(frameon=False,fontsize=8)
    fig.suptitle("Water context is measurable, but source agreement and archaeological meaning differ",weight="bold");fig.tight_layout()
    for ext in ("png","pdf","svg"):fig.savefig(FIG/f"v4_water_archaeology_landscape.{ext}",dpi=300,bbox_inches="tight")
    plt.close(fig);print(association.to_string(index=False));print(summary.to_string(index=False))


if __name__=="__main__":main()
