"""Paper-only robustness analyses: paired seeds, buffer sweep and control ratios."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold

from src.eval.reality_check_benchmark import ROOT, SEEDS, buffered_train, tabular_predictions, terrain_features
from src.models.cnn_experiment import _patch_statistics


def paired_seed_tests(predictions: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    pairs=[('random_point','spatial_block_25km_buffer','split_inflation'),
           ('spatial_block_no_buffer','spatial_block_25km_buffer','buffer_removal')]
    for model in sorted(predictions.model.unique()):
        for first,second,label in pairs:
            values=[]
            for seed in SEEDS:
                a=predictions[(predictions.model.eq(model))&(predictions.design.eq(first))&(predictions.seed.eq(seed))]
                b=predictions[(predictions.model.eq(model))&(predictions.design.eq(second))&(predictions.seed.eq(seed))]
                if len(a) and len(b): values.append(average_precision_score(a.y,a.p)-average_precision_score(b.y,b.p))
            rng=np.random.default_rng(20261112); boot=[]
            for _ in range(10000): boot.append(np.mean(rng.choice(values,len(values),replace=True)))
            try: statistic,p=wilcoxon(values,alternative='greater')
            except ValueError: statistic,p=np.nan,np.nan
            rows.append({'comparison':label,'model':model,'paired_seed_n':len(values),'mean_difference':np.mean(values),
                         'paired_seed_bootstrap_ci_low':np.quantile(boot,.025),'paired_seed_bootstrap_ci_high':np.quantile(boot,.975),
                         'wilcoxon_statistic':statistic,'wilcoxon_one_sided_p':p})
    return pd.DataFrame(rows)


def load_data():
    archive=np.load(ROOT/'data/private/patches_10m_64x64.npz');patches=archive['patches'];labels=archive['labels'].astype(int)
    ids=archive['sample_ids'].astype(str);blocks=archive['spatial_blocks'].astype(str)
    manifest=pd.read_csv(ROOT/'data/private/fine_sample_manifest.csv').set_index('sample_id').loc[ids]
    coords=manifest[['latitude','longitude']].to_numpy();x=np.concatenate([_patch_statistics(patches),terrain_features(ids)],axis=1)
    return x,labels,ids,blocks,coords


def buffer_sweep(x,y,ids,blocks,coords):
    rows=[];index=np.arange(len(y));splitter=GroupKFold(n_splits=3)
    for seed in SEEDS:
        for fold,(train,test) in enumerate(splitter.split(index,y,blocks)):
            for distance in (0,5,10,25,50,100):
                kept=train if distance==0 else buffered_train(train,test,coords,float(distance))
                if y[kept].sum()<2 or (y[kept]==0).sum()<2: continue
                p=tabular_predictions('logistic_regression',x,y,kept,test,seed)
                rows.append({'seed':seed,'fold':fold,'buffer_km':distance,'train_n':len(kept),'test_n':len(test),
                             'test_positive_n':int(y[test].sum()),'prevalence':y[test].mean(),'pr_auc':average_precision_score(y[test],p)})
    return pd.DataFrame(rows)


def control_ratios(x,y,ids,blocks,coords):
    rows=[];positive=np.flatnonzero(y==1);negative=np.flatnonzero(y==0);rng=np.random.default_rng(20261112)
    for ratio in (1,3):
        for seed in SEEDS:
            chosen=rng.choice(negative,min(len(negative),len(positive)*ratio),replace=False)
            subset=np.concatenate([positive,chosen]);subset_blocks=blocks[subset]
            for fold,(tr,te) in enumerate(GroupKFold(n_splits=3).split(subset,y[subset],subset_blocks)):
                train,test=subset[tr],subset[te];train=buffered_train(train,test,coords,25)
                if y[train].sum()<2 or (y[train]==0).sum()<2: continue
                p=tabular_predictions('logistic_regression',x,y,train,test,seed)
                rows.append({'control_ratio':f'1:{ratio}','seed':seed,'fold':fold,'train_n':len(train),'test_n':len(test),
                             'test_positive_n':int(y[test].sum()),'prevalence':y[test].mean(),'pr_auc':average_precision_score(y[test],p),
                             'lift':average_precision_score(y[test],p)/y[test].mean()})
    return pd.DataFrame(rows)


def main():
    predictions=pd.read_csv(ROOT/'data/private/reality_check_predictions_private.csv')
    paired_seed_tests(predictions).to_csv(ROOT/'results/tables/paper_paired_seed_tests.csv',index=False)
    x,y,ids,blocks,coords=load_data()
    sweep=buffer_sweep(x,y,ids,blocks,coords);sweep.to_csv(ROOT/'results/tables/paper_buffer_sweep_runs.csv',index=False)
    sweep.groupby('buffer_km').agg(pr_auc_mean=('pr_auc','mean'),pr_auc_sd=('pr_auc','std'),train_n_mean=('train_n','mean'),test_positive_n=('test_positive_n','sum')).reset_index().to_csv(ROOT/'results/tables/paper_buffer_sweep_summary.csv',index=False)
    ratios=control_ratios(x,y,ids,blocks,coords);ratios.to_csv(ROOT/'results/tables/paper_control_ratio_runs.csv',index=False)
    ratios.groupby('control_ratio').agg(pr_auc_mean=('pr_auc','mean'),pr_auc_sd=('pr_auc','std'),prevalence_mean=('prevalence','mean'),lift_mean=('lift','mean'),test_positive_n=('test_positive_n','sum')).reset_index().to_csv(ROOT/'results/tables/paper_control_ratio_summary.csv',index=False)

if __name__=='__main__': main()
