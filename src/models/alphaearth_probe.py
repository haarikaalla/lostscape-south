"""Linear and gradient-boosting probes on real AlphaEarth embeddings."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11,29,47,71,101]


def main() -> None:
    emb = pd.read_csv(ROOT/"data/private/alphaearth_2024_fine_samples.csv")
    manifest = pd.read_csv(ROOT/"data/private/fine_sample_manifest.csv")
    data = manifest.merge(emb, on="sample_id", validate="one_to_one")
    bands=[f"A{i:02d}" for i in range(64)];x=data[bands].to_numpy();y=data.label_positive.to_numpy();groups=data.spatial_block.to_numpy()
    rows=[]
    for seed in SEEDS:
        for fold,(train,test) in enumerate(GroupKFold(3).split(x,y,groups)):
            for name,model in {
                "alphaearth_linear_probe":make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,class_weight="balanced",random_state=seed)),
                "alphaearth_gradient_boosting":HistGradientBoostingClassifier(max_iter=150,l2_regularization=1,random_state=seed),
            }.items():
                model.fit(x[train],y[train]);p=model.predict_proba(x[test])[:,1]
                rows.append({"seed":seed,"fold":fold,"model":name,"test_n":len(test),"positive_n":int(y[test].sum()),"prevalence":float(y[test].mean()),"pr_auc":average_precision_score(y[test],p),"roc_auc":roc_auc_score(y[test],p) if len(np.unique(y[test]))==2 else np.nan})
    runs=pd.DataFrame(rows);runs.to_csv(ROOT/"results/tables_v4/alphaearth_probe_runs.csv",index=False)
    summary=runs.groupby("model").agg(pr_auc_mean=("pr_auc","mean"),pr_auc_sd=("pr_auc","std"),roc_auc_mean=("roc_auc","mean"),positive_n_min=("positive_n","min"),prevalence_mean=("prevalence","mean")).reset_index()
    rng=np.random.default_rng(20261213)
    cis=[]
    for name in summary.model:
        values=runs.loc[runs.model.eq(name),"pr_auc"].to_numpy()
        boot=np.array([rng.choice(values,len(values),replace=True).mean() for _ in range(5000)])
        cis.append(np.quantile(boot,[.025,.975]))
    summary[["pr_auc_ci_low","pr_auc_ci_high"]]=np.vstack(cis)
    summary["scope"]="narrow megalith benchmark; unbuffered 225-km groups; 2024 embeddings"
    summary.to_csv(ROOT/"results/tables_v4/alphaearth_probe_summary.csv",index=False)
    fig,ax=plt.subplots(figsize=(7.2,4.2))
    y=np.arange(len(summary))
    ax.errorbar(summary.pr_auc_mean,y,xerr=[summary.pr_auc_mean-summary.pr_auc_ci_low,summary.pr_auc_ci_high-summary.pr_auc_mean],fmt="o",capsize=4,color="#2563eb")
    ax.axvline(summary.prevalence_mean.mean(),color="#b91c1c",ls="--",label="Mean test prevalence")
    ax.set_yticks(y,summary.model.str.replace("alphaearth_","",regex=False).str.replace("_"," ").str.title())
    ax.set_xlabel("PR-AUC (95% fold-bootstrap CI)");ax.set_title("AlphaEarth embedding probes: narrow megalith benchmark")
    ax.legend(frameon=False);ax.grid(axis="x",alpha=.25);fig.tight_layout()
    for ext in ("png","pdf","svg"):
        fig.savefig(ROOT/f"results/figures/v4_alphaearth_probe.{ext}",dpi=300,bbox_inches="tight")
    plt.close(fig)
    print(summary.to_string(index=False))


if __name__=="__main__":main()
