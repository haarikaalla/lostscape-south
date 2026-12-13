"""Render the public-safe DEM cascade proxy results."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]

def save(fig,name):
    for suffix in ('png','pdf','svg'):
        fig.savefig(ROOT/f'results/figures/{name}.{suffix}',dpi=300,bbox_inches='tight')

def main():
    data=pd.read_csv(ROOT/'results/tables/tank_cascade_robustness.csv')
    fig,axes=plt.subplots(1,2,figsize=(11,4.2))
    colors={'keystone':'#b2182b','storage_proxy':'#ef8a62','random':'#2166ac'}
    for state,group in data.groupby('state'):
        for strategy,part in group.groupby('strategy'):
            axes[0].plot(part.fraction_removed*100,part.affected_downstream_fraction,
                         color=colors[strategy],alpha=.35,marker='o')
    for strategy,part in data.groupby('strategy'):
        mean=part.groupby('fraction_removed').affected_downstream_fraction.mean()
        axes[1].plot(mean.index*100,mean.values,label=strategy.replace('_',' '),color=colors[strategy],marker='o')
    axes[0].set_title('State-specific removal responses');axes[1].set_title('Four-state mean')
    for ax in axes:
        ax.set_xlabel('Sampled references removed (%)');ax.set_ylabel('Removed or downstream-affected fraction');ax.grid(alpha=.2)
    axes[1].legend(frameon=False)
    fig.suptitle('DEM-derived cascade vulnerability proxy (unknown-age sampled water references)')
    save(fig,'tank_cascade_robustness');plt.close(fig)

if __name__=='__main__':main()
