"""Synthetic telemetry, edge aggregation and non-clinical activity classification."""
from __future__ import annotations
import json, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupShuffleSplit

def dataset(seed=42,n_people=100,windows=12,samples=60):
    rng=np.random.default_rng(seed); raw=[]; labels=[]; groups=[]
    t=np.arange(samples)
    for person in range(n_people):
        base=rng.normal(70,7)
        for w in range(windows):
            label=int(rng.integers(0,2)) # synthetic exertion mode; unrelated to disease
            hr=base+label*rng.normal(11,4)+rng.normal(0,5,samples)+label*.10*t
            accel=np.abs(rng.normal(.22+label*.23,.18,samples))
            raw.append(np.column_stack((hr,accel)).round(3)); labels.append(label); groups.append(person)
    return np.asarray(raw),np.asarray(labels),np.asarray(groups)

def aggregate(windows):
    return np.column_stack([windows[:,:,0].mean(1),windows[:,:,0].std(1),np.ptp(windows[:,:,0],axis=1),
       windows[:,-15:,0].mean(1)-windows[:,:15,0].mean(1),windows[:,:,1].mean(1),windows[:,:,1].std(1)])

def payload_bytes(obj):
    return len(json.dumps(obj,separators=(',',':')).encode())

def measure():
    raw,y,groups=dataset()
    train,test=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(raw,y,groups))
    assert not set(groups[train])&set(groups[test])
    raw_x=raw.reshape(len(raw),-1); summary=aggregate(raw).round(3)
    results={}
    for name,features in [('raw',raw_x),('edge',summary)]:
        model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42))
        model.fit(features[train],y[train]); p=model.predict(features[test])
        sizes=[payload_bytes({"features":row.tolist()}) for row in features[test]]
        results[name]={"accuracy":float(np.mean(p==y[test])),"rows":len(test),"mean_payload_bytes":float(np.mean(sizes)),
        "total_payload_bytes":sum(sizes),"dimensions":features.shape[1],"confusion":[[int(np.sum((y[test]==a)&(p==b))) for b in range(2)] for a in range(2)]}
    return {"dataset":"Generated entirely in code; 100 fictional participants × 12 windows × 60 samples, HR and synthetic motion.",
     "scope":"Synthetic activity-mode classification, not health diagnosis, clinical performance, representative physiology, privacy guarantee, or deployed infrastructure.",
     "train_participants":len(set(groups[train])),"test_participants":len(set(groups[test])),
     "feature_names":["mean HR","SD HR","HR range","HR end-start","mean motion","SD motion"],
     "raw_sample":raw[test[0]].tolist(),"edge_sample":summary[test[0]].tolist(),
     "results":results,"reduction_percent":100*(1-results['edge']['total_payload_bytes']/results['raw']['total_payload_bytes'])}
