"""Journal figures for buffer and robustness analyses."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
def save(fig,name):
    for suffix in ('png','pdf','svg'): fig.savefig(ROOT/f'results/figures/{name}.{suffix}',dpi=300,bbox_inches='tight')
def main():
    runs=pd.read_csv(ROOT/'results/tables/paper_buffer_sweep_runs.csv')
    summary=runs.groupby('buffer_km').pr_auc.agg(['mean','std','count']).reset_index();summary['se']=summary['std']/(summary['count']**.5)
    fig,ax=plt.subplots(figsize=(7,4.2));ax.errorbar(summary.buffer_km,summary['mean'],yerr=1.96*summary.se,marker='o',capsize=3)
    ax.axvspan(87.5,100,color='#d9d9d9',alpha=.5,label='lower measured feature-range bound')
    ax.set(xlabel='Train–test exclusion buffer (km)',ylabel='Logistic PR-AUC',title='Performance across buffer distances');ax.legend(frameon=False)
    save(fig,'buffer_distance_sweep');plt.close(fig)
    paired=pd.read_csv(ROOT/'results/tables/paper_paired_seed_tests.csv');part=paired[paired.comparison.eq('buffer_removal')]
    fig,ax=plt.subplots(figsize=(7,4.2));ax.errorbar(part.mean_difference,part.model.str.replace('_',' '),
        xerr=[part.mean_difference-part.paired_seed_bootstrap_ci_low,part.paired_seed_bootstrap_ci_high-part.mean_difference],fmt='o',capsize=3)
    ax.axvline(0,color='black',ls='--');ax.set(xlabel='PR-AUC gain when 25-km buffer is removed',title='Buffer-removal gains with paired-seed intervals')
    save(fig,'buffer_removal_gain');plt.close(fig)
if __name__=='__main__': main()
