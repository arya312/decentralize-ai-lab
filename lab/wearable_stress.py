"""Stress synthetic activity classifiers on held-out participant windows only.
No real records, medical data or clinical interpretation.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from lab.wearable import dataset,aggregate
def run():
    windows,y,groups=dataset()
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(windows,y,groups))
    raw=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42)).fit(windows[tr].reshape(len(tr),-1),y[tr])
    edge=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42)).fit(aggregate(windows[tr]).round(3),y[tr])
    rng=np.random.default_rng(73)
    out=[]
    for dropout,shift in [(0,0),(.15,0),(.35,0),(.15,.15),(.35,.30)]:
        data=windows[te].copy()
        # Stress all held-out motion channels with a nonnegative sensor offset.
        data[:,:,1]+=shift
        removed=rng.random(data.shape[:2])<dropout
        observed=1-removed.mean(1); kept=observed>=.70
        data[removed]=np.nan
        # Same imputation for both feature pipelines, computed from observed data only.
        if kept.any():
            kept_data=data[kept]; mean=np.nanmean(kept_data,axis=1,keepdims=True)
            recovered=np.where(np.isnan(kept_data),mean,kept_data)
            yr=y[te][kept]
            raw_correct=float(np.mean(raw.predict(recovered.reshape(len(yr),-1))==yr))
            edge_correct=float(np.mean(edge.predict(aggregate(recovered).round(3))==yr))
        else:raw_correct=edge_correct=None
        out.append({'dropout_probability':dropout,'motion_offset':shift,'coverage_threshold':.70,
                    'accepted':int(kept.sum()),'abstained':int((~kept).sum()),
                    'raw_accuracy_on_accepted':raw_correct,'edge_accuracy_on_accepted':edge_correct})
    return {'scope':'Synthetic held-out activity modes, mean imputation, abstain when fewer than 70% of samples remain; not a clinical test. Stress scenarios chosen to demonstrate failure modes.', 'scenarios':out}
if __name__=='__main__':
    import json,pathlib
    r=run();pathlib.Path('results/wearable_stress.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
