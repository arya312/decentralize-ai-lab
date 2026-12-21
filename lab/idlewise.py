"""Local CPU measurements and explicitly hypothetical GPU scheduling replay."""
from __future__ import annotations
import math, time, random
from pathlib import Path
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

def percentile(xs, q):
    return float(np.percentile(xs, q))

def train(path: Path):
    data = load_digits()
    x = data.data / 16.0
    xtr, xte, ytr, yte = train_test_split(x, data.target, test_size=.25, random_state=42, stratify=data.target)
    model = LogisticRegression(max_iter=500, random_state=42).fit(xtr, ytr)
    np.savez_compressed(path, weights=model.coef_, bias=model.intercept_, classes=model.classes_)
    return xte, yte

def load(path):
    with np.load(path, allow_pickle=False) as f:
        return f['weights'], f['bias'], f['classes']

def predict(model, x):
    weights, bias, classes = model
    return classes[np.argmax(x @ weights.T + bias, axis=-1)]

def measure(path, x, y):
    model = load(path)
    pred = predict(model, x)
    warm, cold = [], []
    for sample in x:
        t = time.perf_counter_ns()
        predict(model, sample)
        warm.append((time.perf_counter_ns() - t) / 1e6)
    for sample in x[:100]:
        t = time.perf_counter_ns()
        predict(load(path), sample)
        cold.append((time.perf_counter_ns() - t) / 1e6)
    return {"dataset":"scikit-learn load_digits (UCI optical recognition, 8×8 grayscale)", "train_rows":1347,"test_rows":len(x),
            "accuracy":float(np.mean(pred==y)), "artifact_bytes":path.stat().st_size,
            "warm_ms":{"n":len(warm),"p50":percentile(warm,50),"p95":percentile(warm,95)},
            "reload_ms":{"n":len(cold),"p50":percentile(cold,50),"p95":percentile(cold,95)},
            "raw_warm_ms":warm,"raw_reload_ms":cold,
            "scope":"Measured local CPU; reload includes local archive read/deserialization but not process, container, or GPU startup."}

def trace(seed=42, horizon=3600):
    """Synthetic piecewise Poisson arrivals; 60s bursts every 5 minutes, otherwise sparse."""
    rng = random.Random(seed)
    arrivals=[]
    for start in range(0,horizon,300):
        for lo,hi,rate in [(start,min(start+60,horizon),1.8),(start+60,min(start+300,horizon),.015)]:
            t=lo
            while True:
                t+=rng.expovariate(rate)
                if t>=hi: break
                arrivals.append(round(t,6))
    return sorted(arrivals)

def simulate(arrivals, policy, horizon=3600., startup=4., service=.12, rate=.60, ttl=30., slo=1., billing_quantum=1.):
    """Single worker FIFO. Leases billed from startup to shutdown incl. idle.
    No knowledge of future arrivals; adaptive TTL uses recent observed interarrival gaps.
    Rate, startup, service are assumptions, not observed cloud measurements.
    """
    if policy not in {"always","fixed","adaptive","per_request"}: raise ValueError(policy)
    if min(horizon, service, billing_quantum)<=0 or min(startup,rate,ttl,slo)<0: raise ValueError("invalid config")
    if any(a<0 or a>=horizon for a in arrivals) or list(arrivals)!=sorted(arrivals): raise ValueError("invalid arrivals")
    end=0.; lease_start=None; expires=-1.; previous=None; ema=None
    latencies=[]; starts=0; leases=[]; decisions=[]
    if policy=="always":
        lease_start=0.; expires=math.inf; end=startup; starts=1
    for a in arrivals:
        if lease_start is not None and a>=expires:
            leases.append((lease_start,expires)); lease_start=None
        if previous is not None:
            gap=a-previous
            ema=gap if ema is None else .75*ema+.25*gap
        previous=a
        cold=lease_start is None
        if cold:
            lease_start=a; end=a+startup; starts+=1
        end=max(a,end)+service
        if policy=="always": keep=math.inf
        elif policy=="fixed": keep=ttl
        elif policy=="per_request": keep=0.
        else: keep=max(8., min(75., 3.*(ema if ema is not None else 10.)))
        expires=end+keep
        latency=end-a
        latencies.append(latency)
        decisions.append({"at_s":round(a,4),"cold":cold,"latency_s":round(latency,4),"ttl_s":None if math.isinf(keep) else round(keep,4)})
    if lease_start is not None:
        leases.append((lease_start,max(end,min(expires,horizon))))
    active=sum(b-a for a,b in leases)
    billed=sum(math.ceil(max(0,b-a)/billing_quantum)*billing_quantum for a,b in leases)
    return {"policy":policy,"requests":len(arrivals),"starts":starts,"active_s":round(active,6),
            "billed_s":round(billed,6),"cost_usd":round(billed/3600*rate,8),
            "p50_s":percentile(latencies,50) if latencies else 0.,
            "p95_s":percentile(latencies,95) if latencies else 0.,
            "slo_miss_percent":100*sum(l>slo for l in latencies)/len(latencies) if latencies else 0.,
            "decisions":decisions,"leases":leases}
