"""Fixed CPU TCN versus matched-cohort tree baselines on fresh historical days."""
import argparse
from datetime import date
import json
from statistics import median
from .history import download
from .ingestion import read_archive
from .movement import build_examples
from .multiday import purge_days,evaluate
from .uncertainty import calibrate,assess

DAYS=("2026-10-19","2026-10-20","2026-10-21","2026-10-22")

def run(groups):
    import numpy as np
    import torch
    from torch import nn
    from torch.nn import functional as F
    from lightgbm import LGBMRegressor
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    train,val,cal,test=purge_days(groups)
    x=lambda rows:np.asarray([r.sequence for r in rows],dtype=np.float32)
    y=lambda rows:np.asarray([r.target for r in rows],dtype=np.float32)
    xtrain=x(train)
    mean=xtrain.mean(axis=(0,1))
    std=np.maximum(xtrain.std(axis=(0,1)),1e-6)
    target_scale=max(float(y(train).std()),1.0)
    def tensor(rows):
        return torch.from_numpy((x(rows)-mean)/std).transpose(1,2).contiguous()
    def targets(rows):
        return torch.from_numpy(y(rows)/target_scale)
    class CausalTCN(nn.Module):
        def __init__(self):
            super().__init__()
            self.first=nn.Conv1d(6,24,3)
            self.second=nn.Conv1d(24,24,3,dilation=2)
            self.out=nn.Linear(24,1)
        def forward(self,z):
            h=F.relu(self.first(F.pad(z,(2,0))))
            h=F.relu(self.second(F.pad(h,(4,0)))+h)
            return self.out(h[:,:,-1]).squeeze(1)
    model=CausalTCN()
    optimizer=torch.optim.Adam(model.parameters(),lr=.003)
    xt,yt=tensor(train),targets(train)
    xv,yv=tensor(val),targets(val)
    best=None
    best_score=float("inf")
    selected_epoch=0
    generator=torch.Generator().manual_seed(42)
    for epoch in range(1,13):
        model.train()
        for index in torch.randperm(len(xt),generator=generator).split(256):
            optimizer.zero_grad()
            loss=F.smooth_l1_loss(model(xt[index]),yt[index])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            score=float(torch.mean(torch.abs(torch.clamp(model(xv),min=0)-yv)))
        if score<best_score:
            best_score=score
            selected_epoch=epoch
            best={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best)
    model.eval()
    def tcn(rows):
        with torch.no_grad():
            return torch.clamp(model(tensor(rows))*target_scale,min=0).numpy().tolist()
    def matrix(rows,sequence):
        return x(rows).reshape(len(rows),-1) if sequence else np.asarray([r.features for r in rows])
    trees={}
    for name,seq in (("lightgbm_latest",False),("lightgbm_sequence",True)):
        tree=LGBMRegressor(n_estimators=100,num_leaves=15,random_state=42,n_jobs=2,
                           verbosity=-1,deterministic=True,force_col_wise=True)
        tree.fit(matrix(train,seq),y(train))
        trees[name]=(tree,seq)
    def pred(name,rows):
        if name=="tcn":
            return tcn(rows)
        if name=="train_median":
            return [float(median(y(train)))]*len(rows)
        if name=="constant_speed":
            return [r.persistence for r in rows]
        tree,seq=trees[name]
        return [max(0,float(v)) for v in tree.predict(matrix(rows,seq))]
    names=("train_median","constant_speed","lightgbm_latest","lightgbm_sequence","tcn")
    def metrics(rows):
        return {n:evaluate(y(rows).tolist(),pred(n,rows)) for n in names}
    validation=metrics(val)
    winner=min(names,key=lambda n:validation[n]["mae_m"])
    radius=calibrate(y(cal).tolist(),pred(winner,cal))
    return {"mode":"REPLAY","task":"GPS displacement, NOT stop ETA",
            "sequence_transitions":4,"split_sizes":dict(zip(("train","validation","calibration","test"),map(len,(train,val,cal,test)))),
            "tcn_parameters":sum(p.numel() for p in model.parameters()),
            "tcn_epoch_selected_on_validation":selected_epoch,"validation":validation,
            "selected_on_validation":winner,"test":metrics(test),
            "selected_uncertainty":assess(y(test).tolist(),pred(winner,test),radius),
            "limitations":["one route; first-N sample","retrospective eligibility","same sequence-eligible cohort",
                           "no graph model, stop ETA, or production promotion"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default="data/tcn")
    p.add_argument("--limit",type=int,default=10000)
    a=p.parse_args()
    if not 0<a.limit<=100000:
        p.error("invalid limit")
    groups=[]; manifests=[]
    for day in DAYS:
        path,m=download(date.fromisoformat(day),a.directory)
        audit={}
        groups.append(build_examples(read_archive(path,"M15",a.limit,clock_audit=audit),include_sequence=True))
        manifests.append({k:m[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","license","source_url")})
        manifests[-1]["clock_quality"]=audit
    report=run(groups)
    report["archives"]=manifests
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
