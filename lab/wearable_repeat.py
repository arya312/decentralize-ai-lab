"""Repeated, explicitly synthetic held-out perturbations; no health data or clinical use."""
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from lab.wearable import dataset,aggregate

SCENARIOS=[(0.,0.),(.15,.15),(.35,.30)]
SEEDS=[73,74,75,76,77]
THRESHOLDS=[.50,.70,.90]

def run():
    windows,y,groups=dataset()
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(windows,y,groups))
    assert not set(groups[tr])&set(groups[te])
    raw=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42)).fit(windows[tr].reshape(len(tr),-1),y[tr])
    edge=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42)).fit(aggregate(windows[tr]).round(3),y[tr])
    rows=[]
    for dropout,shift in SCENARIOS:
        for seed in SEEDS:
            rng=np.random.default_rng(seed);data=windows[te].copy();data[:,:,1]+=shift
            mask=rng.random(data.shape[:2])<dropout
            data[mask]=np.nan
            coverage=1-mask.mean(1)
            for threshold in THRESHOLDS:
                keep=coverage>=threshold;n=int(keep.sum())
                rc=ec=0
                if n:
                    sample=data[keep]; mean=np.nanmean(sample,axis=1,keepdims=True)
                    resolved=np.where(np.isnan(sample),mean,sample)
                    rc=int(np.sum(raw.predict(resolved.reshape(n,-1))==y[te][keep]))
                    ec=int(np.sum(edge.predict(aggregate(resolved).round(3))==y[te][keep]))
                rows.append({"dropout":dropout,"motion_offset":shift,"seed":seed,"threshold":threshold,
                             "offered":len(te),"accepted":n,"raw_correct":rc,"edge_correct":ec})
    summary=[]
    for dropout,shift in SCENARIOS:
        for threshold in THRESHOLDS:
            group=[r for r in rows if (r["dropout"],r["motion_offset"],r["threshold"])==(dropout,shift,threshold)]
            offered=sum(r["offered"] for r in group);accepted=sum(r["accepted"] for r in group)
            summary.append({"dropout":dropout,"motion_offset":shift,"threshold":threshold,"offered":offered,"accepted":accepted,
                            "coverage":accepted/offered,
                            "raw_accuracy_accepted":sum(r["raw_correct"] for r in group)/accepted if accepted else None,
                            "edge_accuracy_accepted":sum(r["edge_correct"] for r in group)/accepted if accepted else None,
                            "edge_correct_per_offered":sum(r["edge_correct"] for r in group)/offered})
    return {"scope":"Synthetic held-out activity windows; repeated masks on same 300 windows, not 1500 independent people or windows. Threshold sensitivity is descriptive, not tuning or clinical validation.",
            "seed_list":SEEDS,"thresholds":THRESHOLDS,"rows":rows,"summary":summary}

if __name__=="__main__":
    result=run();Path("results/wearable-repeat.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["summary"],indent=2))
