"""Small U-Net water-boundary pilot with leave-one-state-out evaluation."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data/private/tanks/water_segmentation_patches_64px.npz"
TABLE = ROOT / "results/tables_v4/water_segmentation_loso.csv"
SEEDS = (11,)


class Patches(Dataset):
    def __init__(self, x: np.ndarray, y: np.ndarray, augment: bool = False):
        self.x=torch.from_numpy(x).float(); self.y=torch.from_numpy(y[:,None]).float(); self.augment=augment
    def __len__(self): return len(self.x)
    def __getitem__(self,index):
        x,y=self.x[index],self.y[index]
        if self.augment:
            if torch.rand(())<.5: x,y=torch.flip(x,(-1,)),torch.flip(y,(-1,))
            if torch.rand(())<.5: x,y=torch.flip(x,(-2,)),torch.flip(y,(-2,))
        return x,y


def block(i:int,o:int)->nn.Sequential:
    return nn.Sequential(nn.Conv2d(i,o,3,padding=1),nn.BatchNorm2d(o),nn.ReLU(),nn.Conv2d(o,o,3,padding=1),nn.ReLU())


class SmallUNet(nn.Module):
    def __init__(self):
        super().__init__();self.e1=block(4,8);self.e2=block(8,16);self.b=block(16,32);self.pool=nn.MaxPool2d(2)
        self.u2=nn.ConvTranspose2d(32,16,2,2);self.d2=block(32,16);self.u1=nn.ConvTranspose2d(16,8,2,2);self.d1=block(16,8);self.out=nn.Conv2d(8,1,1)
    def forward(self,x):
        e1=self.e1(x);e2=self.e2(self.pool(e1));b=self.b(self.pool(e2));d2=self.d2(torch.cat([self.u2(b),e2],1));return self.out(self.d1(torch.cat([self.u1(d2),e1],1)))


def image_scores(truth:np.ndarray,pred:np.ndarray)->np.ndarray:
    values=[]
    for y,p in zip(truth,pred):
        tp=(y&p).sum();fp=((~y)&p).sum();fn=(y&(~p)).sum()
        values.append((tp/(tp+fp+fn+1e-9),2*tp/(2*tp+fp+fn+1e-9),tp/(tp+fp+1e-9),tp/(tp+fn+1e-9)))
    return np.asarray(values)


def scores(truth:np.ndarray,pred:np.ndarray)->tuple[float,float,float,float]:
    return tuple(float(v) for v in image_scores(truth,pred).mean(axis=0))


def iou_interval(truth:np.ndarray,pred:np.ndarray,seed:int)->tuple[float,float]:
    values=image_scores(truth,pred)[:,0];rng=np.random.default_rng(seed)
    boot=np.array([rng.choice(values,len(values),replace=True).mean() for _ in range(2000)])
    return tuple(np.quantile(boot,[.025,.975]))


def predict(model:nn.Module,x:np.ndarray)->np.ndarray:
    model.eval();out=[]
    with torch.no_grad():
        for batch,_ in DataLoader(Patches(x,np.zeros((len(x),64,64))),batch_size=32): out.append(torch.sigmoid(model(batch)).numpy()[:,0])
    return np.concatenate(out)


def main()->None:
    torch.set_num_threads(4)
    archive=np.load(PRIVATE,allow_pickle=True);x=archive['x'];y=archive['y'].astype(bool);states=archive['state'].astype(str)
    # Fixed physically meaningful reflectance scaling, not test-fitted normalization.
    x=np.clip(x,0,.5)/.2
    names=sorted(set(states));rows=[];prediction_example=None
    for seed in SEEDS:
        random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
        for fold,test_state in enumerate(names):
            others=[state for state in names if state!=test_state];val_state=others[fold%len(others)]
            train=np.isin(states,[state for state in others if state!=val_state]);val=states==val_state;test=states==test_state
            model=SmallUNet();optim=torch.optim.AdamW(model.parameters(),lr=1e-3,weight_decay=1e-4)
            positive=y[train].sum();negative=y[train].size-positive
            loss_fn=nn.BCEWithLogitsLoss(pos_weight=torch.tensor(min(10,negative/max(1,positive))))
            best=float('inf');best_state=None;wait=0;epochs=0
            for epoch in range(15):
                model.train()
                for xb,yb in DataLoader(Patches(x[train],y[train].astype('float32'),True),batch_size=32,shuffle=True):
                    optim.zero_grad();loss=loss_fn(model(xb),yb);loss.backward();optim.step()
                val_prob=predict(model,x[val]);val_loss=float(nn.functional.binary_cross_entropy(torch.from_numpy(val_prob),torch.from_numpy(y[val].astype('float32'))))
                epochs=epoch+1
                if val_loss<best-1e-4: best=val_loss;best_state={k:v.detach().clone() for k,v in model.state_dict().items()};wait=0
                else: wait+=1
                if wait>=3: break
            model.load_state_dict(best_state);prob=predict(model,x[test]);metric=scores(y[test],prob>=.5)
            ci=iou_interval(y[test],prob>=.5,seed+fold)
            rows.append(dict(seed=seed,test_state=test_state,model='small_unet',test_n=int(test.sum()),epochs=epochs,iou=metric[0],iou_ci_low=ci[0],iou_ci_high=ci[1],f1=metric[1],precision=metric[2],recall=metric[3],reliable_n20=bool(test.sum()>=20)))
            # NDWI threshold is selected on validation only.
            val_ndwi=(x[val,1]-x[val,3])/(x[val,1]+x[val,3]+1e-6);test_ndwi=(x[test,1]-x[test,3])/(x[test,1]+x[test,3]+1e-6)
            thresholds=np.linspace(-.25,.5,31);chosen=max(thresholds,key=lambda t:scores(y[val],val_ndwi>=t)[0]);metric=scores(y[test],test_ndwi>=chosen)
            ci=iou_interval(y[test],test_ndwi>=chosen,seed+fold)
            rows.append(dict(seed=seed,test_state=test_state,model='ndwi_validation_threshold',test_n=int(test.sum()),epochs=0,iou=metric[0],iou_ci_low=ci[0],iou_ci_high=ci[1],f1=metric[1],precision=metric[2],recall=metric[3],reliable_n20=bool(test.sum()>=20)))
            if prediction_example is None: prediction_example=(x[test][0],y[test][0],prob[0])
    table=pd.DataFrame(rows);TABLE.parent.mkdir(parents=True,exist_ok=True);table.to_csv(TABLE,index=False)
    summary=table.groupby(['test_state','model'],as_index=False).agg(test_n=('test_n','max'),iou_mean=('iou','mean'),iou_ci_low=('iou_ci_low','mean'),iou_ci_high=('iou_ci_high','mean'),f1_mean=('f1','mean'),precision_mean=('precision','mean'),recall_mean=('recall','mean'),reliable_n20=('reliable_n20','all'))
    summary.to_csv(ROOT/'results/tables_v4/water_segmentation_loso_summary.csv',index=False)
    fig,axes=plt.subplots(1,2,figsize=(10,4.2));pivot=summary.pivot(index='test_state',columns='model',values='iou_mean');pivot.plot.bar(ax=axes[0],color=['#94a3b8','#2563eb']);axes[0].set_ylabel('Mean image IoU');axes[0].set_title('Leave-one-state-out water segmentation');axes[0].tick_params(axis='x',rotation=25);axes[0].legend(frameon=False,fontsize=8)
    image,truth,probability=prediction_example;rgb=np.moveaxis(image[[2,1,0]],0,-1);rgb=np.clip(rgb/np.quantile(rgb,.98),0,1);axes[1].imshow(rgb);axes[1].contour(truth,levels=[.5],colors='cyan',linewidths=1);axes[1].contour(probability,levels=[.5],colors='yellow',linewidths=1);axes[1].set_title('Example: OSM mask (cyan), U-Net (yellow)');axes[1].axis('off');fig.tight_layout()
    for ext in ('png','pdf','svg'):fig.savefig(ROOT/f'results/figures/v4_water_segmentation.{ext}',dpi=300,bbox_inches='tight')
    plt.close(fig);print(summary.to_string(index=False))


if __name__=='__main__':main()
