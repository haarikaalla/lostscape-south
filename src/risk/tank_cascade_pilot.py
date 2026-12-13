"""DEM-only cascade vulnerability pilot on sampled, unknown-age tank references."""
from __future__ import annotations
from pathlib import Path
import hashlib
import networkx as nx
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
EARTH_KM=6371.0088
DIRECTION={1:90,2:135,4:180,8:225,16:270,32:315,64:0,128:45}

def distance_bearing(lat1,lon1,lat2,lon2):
    p1,p2=np.radians(lat1),np.radians(lat2);dl=np.radians(lon2-lon1)
    a=np.sin((p2-p1)/2)**2+np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    distance=2*EARTH_KM*np.arcsin(np.sqrt(a))
    bearing=(np.degrees(np.arctan2(np.sin(dl)*np.cos(p2),np.cos(p1)*np.sin(p2)-np.sin(p1)*np.cos(p2)*np.cos(dl)))+360)%360
    return distance,bearing

def removal_metrics(graph:nx.DiGraph, removed:list[str], storage:dict[str,float])->dict[str,float]:
    affected=set(removed)
    for node in removed: affected.update(nx.descendants(graph,node))
    copy=graph.copy();copy.remove_nodes_from(removed)
    largest=max((len(c) for c in nx.weakly_connected_components(copy)),default=0)
    total_storage=sum(storage.values()) or 1.0
    return {'components':nx.number_weakly_connected_components(copy) if len(copy) else 0,
            'largest_component_fraction':largest/max(len(graph),1),
            'affected_downstream_fraction':len(affected)/max(len(graph),1),
            'affected_storage_proxy_fraction':sum(storage.get(x,0) for x in affected)/total_storage}

def main()->None:
    manifest=pd.read_csv(ROOT/'data/private/tanks/tank_sample_manifest.csv')
    features=pd.read_csv(ROOT/'data/private/tanks/tank_features_30m.csv')
    flow=pd.read_csv(ROOT/'data/private/tanks/tank_flow_features.csv')
    data=manifest[manifest.label.eq(1)].merge(features[['sample_id','elevation','depression_90m','jrc_occurrence']],on='sample_id').merge(flow[['sample_id','dir','upa']],on='sample_id')
    graphs={};node_rows=[];edge_rows=[]
    for state,group in data.groupby('state'):
        group=group.reset_index(drop=True);graph=nx.DiGraph();graph.add_nodes_from(group.sample_id)
        for i,row in group.iterrows():
            expected=DIRECTION.get(int(row.dir));
            if expected is None:continue
            candidates=[]
            for j,target in group.iterrows():
                if i==j or target.elevation>row.elevation or target.upa<row.upa:continue
                distance,bearing=distance_bearing(row.latitude,row.longitude,target.latitude,target.longitude)
                difference=abs((bearing-expected+180)%360-180)
                if distance<=30 and difference<=45:candidates.append((distance,target.sample_id))
            if candidates:
                distance,target=min(candidates);graph.add_edge(row.sample_id,target,distance_km=distance)
                edge_rows.append({'state':state,'from_id':row.sample_id,'to_id':target,'distance_km':distance})
        graphs[state]=graph
        downstream=dict(nx.all_pairs_shortest_path_length(graph))
        centrality=nx.betweenness_centrality(graph)
        for _,row in group.iterrows():
            reach=len(downstream.get(row.sample_id,{}))-1
            proxy=max(row.jrc_occurrence,0)/100*max(row.depression_90m,0)
            node_rows.append({'state':state,'sample_id':row.sample_id,'downstream_tanks':reach,'betweenness':centrality.get(row.sample_id,0),
                              'storage_proxy':proxy,'elevation_m':row.elevation,'upa_km2':row.upa})
    nodes=pd.DataFrame(node_rows);rng=np.random.default_rng(20261112);curves=[]
    for state,graph in graphs.items():
        state_nodes=nodes[nodes.state.eq(state)].copy();n=len(state_nodes)
        storage=dict(zip(state_nodes.sample_id,state_nodes.storage_proxy))
        baseline=removal_metrics(graph,[],storage)['components']
        for fraction in (.01,.05,.10,.20):
            k=max(1,int(np.ceil(n*fraction)))
            orders={'keystone':state_nodes.sort_values(['downstream_tanks','betweenness'],ascending=False).sample_id.head(k).tolist(),
                    'storage_proxy':state_nodes.sort_values('storage_proxy',ascending=False).sample_id.head(k).tolist()}
            for strategy,removed in orders.items():
                curves.append({'state':state,'fraction_removed':fraction,'strategy':strategy,
                               **removal_metrics(graph,removed,storage),'baseline_components':baseline,'runs':1})
            random_metrics=[removal_metrics(graph,rng.choice(state_nodes.sample_id,k,replace=False).tolist(),storage) for _ in range(100)]
            row={'state':state,'fraction_removed':fraction,'strategy':'random','baseline_components':baseline,'runs':100}
            for key in random_metrics[0]:
                values=np.array([m[key] for m in random_metrics]);row[key]=values.mean();row[f'{key}_sd']=values.std(ddof=1)
            curves.append(row)
    # Public node output is generalized and does not expose OSM/native tank coordinates.
    public=[]
    for row in nodes.itertuples(index=False):
        public.append({'state':row.state,'tank_id':hashlib.sha256(row.sample_id.encode()).hexdigest()[:12],
                       'downstream_tanks':row.downstream_tanks,'betweenness':row.betweenness,'storage_proxy':row.storage_proxy,
                       'evidence_level':1,'age_status':'unknown age'})
    pd.DataFrame(public).to_csv(ROOT/'results/tables/tank_cascade_nodes_generalized.csv',index=False)
    pd.DataFrame(curves).to_csv(ROOT/'results/tables/tank_cascade_robustness.csv',index=False)
    pd.DataFrame(edge_rows).to_csv(ROOT/'data/private/tanks/tank_cascade_edges_private.csv',index=False)
    pd.DataFrame([{'assumption':'D8 direction is sampled at tank centroid; downstream link is nearest lower/higher-UPA tank within 30 km and ±45 degrees','limitation':'not traced channel routing'},
                  {'assumption':'storage proxy = JRC occurrence × local DEM depression','limitation':'not physical storage volume'},
                  {'assumption':'sampled OSM references only','limitation':'not a complete cascade inventory; age unknown'}]).to_csv(ROOT/'results/tables/tank_cascade_assumptions.csv',index=False)
    print(nodes.groupby('state').size());print(pd.DataFrame(curves).head())

if __name__=='__main__':main()
