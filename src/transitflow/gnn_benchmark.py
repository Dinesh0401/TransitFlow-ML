"""Fresh-day graph convolution pilot with matched identity-graph ablation."""
import argparse
from datetime import date
import json
from statistics import median
from .history import download,catalog
from .research_dates import select_days
from .ingestion import read_archive
from .movement import build_examples
from .multiday import purge_days,evaluate
from .spatial_graph import build_graph,node_id,CELL_DEGREES
from .uncertainty import calibrate,assess

START=date(2026,10,27)
END=date(2026,11,15)

def run(groups):
    import numpy as np
    import torch
    from torch import nn
    from torch.nn import functional as F
    from lightgbm import LGBMRegressor
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    train,val,cal,test=purge_days(groups)
    ids,edges=build_graph(train)
    size=len(ids)+1
    adj=torch.eye(size)
    for a,b,count in edges:
        adj[a,b]=adj[b,a]=float(count)
    degree=adj.sum(dim=1).rsqrt()
    adj=degree[:,None]*adj*degree[None,:]
    identity=torch.eye(size)
    def x(rows):
        return np.asarray([r.sequence for r in rows],dtype=np.float32).reshape(len(rows),24)
    def y(rows):
        return np.asarray([r.target for r in rows],dtype=np.float32)
    train_x=x(train)
    mean=train_x.mean(axis=0)
    std=np.maximum(train_x.std(axis=0),1e-6)
    scale=max(float(y(train).std()),1.0)
    def tensors(rows):
        return (torch.from_numpy((x(rows)-mean)/std),
                torch.tensor([node_id(r,ids) for r in rows],dtype=torch.long),
                torch.from_numpy(y(rows)/scale))
    class GraphModel(nn.Module):
        def __init__(self,matrix):
            super().__init__()
            self.register_buffer("adj",matrix)
            self.embedding=nn.Embedding(size,16,padding_idx=0)
            self.conv=nn.Linear(16,16,bias=False)
            self.head=nn.Sequential(nn.Linear(40,32),nn.ReLU(),nn.Linear(32,1))
        def forward(self,features,nodes):
            # One weighted message-passing layer over training-only adjacency.
            z=F.relu(self.conv(self.adj@self.embedding.weight))
            return self.head(torch.cat((features,z[nodes]),dim=1)).squeeze(1)
    def fit(matrix):
        torch.manual_seed(42)
        model=GraphModel(matrix)
        opt=torch.optim.Adam(model.parameters(),lr=.003)
        xt,nt,yt=tensors(train)
        xv,nv,yv=tensors(val)
        generator=torch.Generator().manual_seed(42)
        best_score=float("inf")
        best=None
        epoch_selected=0
        for epoch in range(1,13):
            model.train()
            for ix in torch.randperm(len(xt),generator=generator).split(256):
                opt.zero_grad()
                loss=F.smooth_l1_loss(model(xt[ix],nt[ix]),yt[ix])
                loss.backward()
                opt.step()
            model.eval()
            with torch.no_grad():
                score=float(torch.mean(torch.abs(torch.clamp(model(xv,nv),min=0)-yv)))
            if score<best_score:
                best_score=score
                best={k:v.detach().clone() for k,v in model.state_dict().items()}
                epoch_selected=epoch
        model.load_state_dict(best)
        model.eval()
        return model,epoch_selected
    gnn,gnn_epoch=fit(adj)
    ablation,ablation_epoch=fit(identity)
    tree=LGBMRegressor(n_estimators=100,num_leaves=15,random_state=42,n_jobs=2,
                       verbosity=-1,deterministic=True,force_col_wise=True).fit(x(train),y(train))
    center=float(median(y(train)))
    def pred(name,rows):
        if name=="median":
            return [center]*len(rows)
        if name=="lightgbm_sequence":
            return [max(0,float(v)) for v in tree.predict(x(rows))]
        features,nodes,_=tensors(rows)
        model=gnn if name=="gnn" else ablation
        with torch.no_grad():
            return torch.clamp(model(features,nodes)*scale,min=0).numpy().tolist()
    names=("median","lightgbm_sequence","identity_graph","gnn")
    def metrics(rows):
        return {name:evaluate(y(rows).tolist(),pred(name,rows)) for name in names}
    validation=metrics(val)
    selected=min(names,key=lambda name:validation[name]["mae_m"])
    radius=calibrate(y(cal).tolist(),pred(selected,cal))
    return {"mode":"REPLAY","task":"GPS displacement, NOT stop ETA",
            "graph":{"training_cells":len(ids),"undirected_edges":len(edges),
                "cell_degrees":CELL_DEGREES,"test_unknown_nodes":sum(node_id(r,ids)==0 for r in test)},
            "split_sizes":dict(zip(("train","validation","calibration","test"),map(len,(train,val,cal,test)))),
            "selected_epochs":{"gnn":gnn_epoch,"identity_graph":ablation_epoch},
            "validation":validation,"selected_on_validation":selected,"test":metrics(test),
            "selected_uncertainty":assess(y(test).tolist(),pred(selected,test),radius),
            "limitations":["observed coarse GPS transition graph, not GTFS or road topology",
                           "training-only graph; repeated overlapping sequences weight edges",
                           "one route and retrospective eligibility; no fault test or promotion"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default="data/gnn")
    p.add_argument("--limit",type=int,default=10000)
    a=p.parse_args()
    if not 0<a.limit<=100000:
        p.error("invalid limit")
    groups=[];manifests=[]
    days=select_days(catalog(),START,END)
    print('Catalog-selected reserved dates: '+','.join(days),file=__import__('sys').stderr)
    for day in days:
        path,m=download(date.fromisoformat(day),a.directory)
        clock={}
        groups.append(build_examples(read_archive(path,"M15",a.limit,clock_audit=clock),include_sequence=True))
        manifests.append({**{k:m[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","license","source_url")},"clock_quality":clock})
    report=run(groups)
    report["archives"]=manifests
    report["date_selection"]="earliest four catalog-listed partitions in fixed Oct 27–Nov 15 reservation"
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
