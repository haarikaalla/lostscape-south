"""V3 Phase 2: equal-evidence broad documented-site tabular modelling."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.eval.reality_check_benchmark import ROOT, buffered_train

OUT=ROOT/"results/tables_v3"; PRIVATE=ROOT/"data/private/v3"
STATES=("Andhra Pradesh","Karnataka","Kerala","Tamil Nadu")
SEEDS=(11,29,47,71,101); DRAW_SEEDS=range(20261212,20261312)
MODELS=("logistic_regression","random_forest","gradient_boosting","pu_bagging")


def fit_predict(name,x,y,tr,te,seed):
    if name=="logistic_regression": model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,class_weight="balanced",random_state=seed))
    elif name=="random_forest": model=RandomForestClassifier(n_estimators=24,min_samples_leaf=3,class_weight="balanced_subsample",n_jobs=4,random_state=seed)
    elif name=="gradient_boosting": model=HistGradientBoostingClassifier(max_iter=50,l2_regularization=1,random_state=seed)
    else:
        rng=np.random.default_rng(seed); pos=tr[y[tr]==1]; unl=tr[y[tr]==0]; ps=[]
        for bag in range(3):
            chosen=rng.choice(unl,min(len(unl),len(pos)),replace=False)
            m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,class_weight="balanced",random_state=seed+bag))
            m.fit(x[np.r_[pos,chosen]],y[np.r_[pos,chosen]]);ps.append(m.predict_proba(x[te])[:,1])
        return np.mean(ps,axis=0)
    model.fit(x[tr],y[tr]);return model.predict_proba(x[te])[:,1]


def prepare():
    grid=pd.read_csv(ROOT/"data/private/model_table.csv")
    grid["state"]=grid.feature_file.str.replace("features_5km_","",regex=False).str.replace(".csv","",regex=False).str.replace("_"," ").str.title()
    inv=pd.read_csv(PRIVATE/"master_inventory_precise_dedup_v3.csv")
    grid["broad_positive"]=0; assignments=[]
    for state in STATES:
        gi=grid.index[grid.state.eq(state)].to_numpy(); sites=inv[inv.state.eq(state)]
        lat0=np.radians(grid.loc[gi,"latitude"].mean())
        gxy=np.c_[grid.loc[gi,"longitude"]*111.32*np.cos(lat0),grid.loc[gi,"latitude"]*110.57]
        sxy=np.c_[sites.lon*111.32*np.cos(lat0),sites.lat*110.57]
        dist,near=cKDTree(gxy).query(sxy)
        valid=dist<=5
        cells=np.unique(gi[near[valid]]);grid.loc[cells,"broad_positive"]=1
        assignments.append({"state":state,"record_n":len(sites),"assigned_record_n":int(valid.sum()),"unique_positive_cell_n":len(cells),"collapsed_record_n":int(valid.sum()-len(cells))})
    pd.DataFrame(assignments).to_csv(OUT/"phase2_assignment_counts.csv",index=False)
    numeric=[c for c in grid.select_dtypes(include=np.number).columns if c not in {"label_positive","broad_positive","latitude","longitude","block_x","block_y"}]
    x=grid[numeric].replace([np.inf,-np.inf],np.nan).fillna(grid[numeric].median()).to_numpy(float)
    coords=grid[["latitude","longitude"]].to_numpy();lat0=np.radians(grid.latitude.mean());xy=np.c_[grid.longitude*111.32*np.cos(lat0),grid.latitude*110.57]
    grid["block100"]=(np.floor(xy[:,0]/100).astype(int).astype(str)+"_"+np.floor(xy[:,1]/100).astype(int).astype(str))
    return grid,x,coords


def sample_dataset(grid,seed,equal_n=None):
    rng=np.random.default_rng(seed); chosen=[]
    pos_xy={}
    for state in STATES:
        state_idx=grid.index[grid.state.eq(state)].to_numpy(); pos=state_idx[grid.loc[state_idx,"broad_positive"].to_numpy()==1]
        if equal_n is not None: pos=rng.choice(pos,equal_n,replace=False)
        lat0=np.radians(grid.loc[state_idx,"latitude"].mean()); allxy=np.c_[grid.loc[state_idx,"longitude"]*111.32*np.cos(lat0),grid.loc[state_idx,"latitude"]*110.57]
        pxy=np.c_[grid.loc[pos,"longitude"]*111.32*np.cos(lat0),grid.loc[pos,"latitude"]*110.57]
        far=state_idx[cKDTree(pxy).query(allxy)[0]>=10]
        neg=rng.choice(far,min(len(far),3*len(pos)),replace=False);chosen.extend(pos);chosen.extend(neg)
    return np.array(chosen,dtype=int)


def evaluate(grid,x,indices,draw,models=MODELS,model_seed=None):
    y=grid.loc[indices,"broad_positive"].to_numpy(int);states=grid.loc[indices,"state"].to_numpy();coords=grid.loc[indices,["latitude","longitude"]].to_numpy();blocks=grid.loc[indices,"block100"].to_numpy();rows=[]
    # Random and three deterministic state-stratified block folds.
    rng=np.random.default_rng(20261212+draw);local=np.arange(len(indices));tr,te=train_test_split(local,test_size=.25,stratify=y,random_state=20261212+draw)
    designs=[("random","random",0,tr,te)]
    unique=np.unique(blocks); rng.shuffle(unique); foldmap={b:i%3 for i,b in enumerate(unique)}
    for fold in range(3):
        te=local[np.array([foldmap[b]==fold for b in blocks])];tr=local[np.array([foldmap[b]!=fold for b in blocks])]
        kept=buffered_train(tr,te,coords,25) if len(te) else tr
        designs.append(("buffered_100km_25km",f"fold_{fold}",fold,kept,te))
    for state in STATES: designs.append(("leave_one_state_out",state,0,local[states!=state],local[states==state]))
    for design,held,fold,tr,te in designs:
        if len(te)==0 or y[te].sum()==0 or y[tr].sum()<2 or (y[tr]==0).sum()<2:continue
        for model in models:
            seed = SEEDS[draw % 5] if model_seed is None else model_seed
            p=fit_predict(model,x[indices],y,tr,te,seed)
            for i,score in zip(te,p):rows.append({"draw":draw,"design":design,"held_out":held,"fold":fold,"model":model,"row":int(indices[i]),"state":states[i],"block":blocks[i],"y":y[i],"p":score})
    return rows


def summarize(pred):
    pred = pred.copy()
    pred["report_unit"] = np.where(pred.design.eq("leave_one_state_out"), pred.held_out, "pooled")
    rows=[]
    for keys,g in pred.groupby(["draw","design","report_unit","model"]):
        folds=[average_precision_score(f.y,f.p) for _,f in g.groupby("fold") if f.y.nunique()==2]
        ap=average_precision_score(g.y,g.p);prev=g.y.mean();rows.append({"draw":keys[0],"design":keys[1],"held_out":keys[2],"model":keys[3],"pooled_pr_auc":ap,"mean_fold_pr_auc":np.mean(folds) if folds else np.nan,"prevalence":prev,"lift":ap/prev,"test_n":len(g),"test_positive_n":int(g.y.sum()),"reliable_n_ge_20":int(g.y.sum())>=20})
    pd.DataFrame(rows).to_csv(OUT/"phase2_model_runs.csv",index=False)


def main():
    grid,x,coords=prepare();full=sample_dataset(grid,20261212);rows=[]
    for seed_index, seed in enumerate(SEEDS):
        rows.extend(evaluate(grid,x,full,-(seed_index+1),model_seed=seed))
    counts=pd.read_csv(OUT/"phase2_assignment_counts.csv");equal_n=int(counts.unique_positive_cell_n.min())
    for draw,seed in enumerate(DRAW_SEEDS):
        idx=sample_dataset(grid,seed,equal_n);rows.extend(evaluate(grid,x,idx,draw,MODELS))
    pred=pd.DataFrame(rows);pred.to_csv(PRIVATE/"phase2_predictions.csv",index=False);summarize(pred)
    (OUT/"phase2_metadata.json").write_text(json.dumps({"equal_n":equal_n,"draw_n":100,"models":MODELS,"control_ratio":"1:3"},indent=2,default=list))

if __name__=="__main__":main()
