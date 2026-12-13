"""Download MERIT D8 direction/upstream area for sampled tank references."""
from pathlib import Path
import io
import ee
import pandas as pd
import requests
import yaml

ROOT=Path(__file__).resolve().parents[2]

def main()->None:
    cfg=yaml.safe_load((ROOT/'config.yaml').read_text());ee.Initialize(project=cfg['gee']['project'])
    samples=pd.read_csv(ROOT/'data/private/tanks/tank_sample_manifest.csv');samples=samples[samples.label.eq(1)]
    features=[ee.Feature(ee.Geometry.Point([r.longitude,r.latitude]),{'sample_id':r.sample_id,'state':r.state}) for r in samples.itertuples()]
    image=ee.Image('MERIT/Hydro/v1_0_1').select(['dir','upa']).unmask(-9999)
    table=image.sampleRegions(collection=ee.FeatureCollection(features),scale=90,geometries=False,tileScale=8)
    url=table.getDownloadURL(filetype='CSV',filename='tank_flow_features')
    response=requests.get(url,timeout=300);response.raise_for_status()
    output=pd.read_csv(io.BytesIO(response.content));output.to_csv(ROOT/'data/private/tanks/tank_flow_features.csv',index=False)
    print(output.shape)

if __name__=='__main__':main()
