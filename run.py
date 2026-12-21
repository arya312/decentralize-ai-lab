"""One command, three reproducible evidence packs. Run from repository root."""
import json, platform, sys, os
from pathlib import Path
import numpy, sklearn
from lab import idlewise, regulatory, wearable
ROOT=Path(__file__).resolve().parent
def main():
    target=ROOT/'results'; target.mkdir(exist_ok=True)
    path=target/'digits_model.npz'; x,y=idlewise.train(path); measurement=idlewise.measure(path,x,y)
    arrivals=idlewise.trace()
    config={"horizon":3600,"startup":4,"service":.12,"rate":.60,"ttl":30,"slo":1,"billing_quantum":1}
    policies=[idlewise.simulate(arrivals,p,**config) for p in ['always','per_request','fixed','adaptive']]
    sensitivity=[]
    for seed in [7,42,73]:
        for cold in [1,4,15]:
            for p in ['always','fixed','adaptive']:
                result=idlewise.simulate(idlewise.trace(seed),p,**(config|{"startup":cold}))
                sensitivity.append({"seed":seed,"startup_s":cold,**{k:v for k,v in result.items() if k not in ('decisions','leases')}})
    report={"environment":{"python":sys.version.split()[0],"numpy":numpy.__version__,"sklearn":sklearn.__version__,"machine":platform.machine(),"os":platform.system(),"cpu_count":os.cpu_count(),"mode":"local CPU, no GPU"},
     "idlewise":{"measurement":measurement,"assumptions":config,"trace":arrivals,"policies":policies,"sensitivity":sensitivity},
     "regulatory":regulatory.measure(),"wearable":wearable.measure()}
    (target/'benchmark.json').write_text(json.dumps(report,indent=2))
    (ROOT/'demo'/'data.js').write_text("window.BENCHMARK="+json.dumps(report,separators=(',',':'))+";\n")
    summary={"local_cpu":{k:v for k,v in measurement.items() if not k.startswith("raw_")},"simulated_policies":[{k:v for k,v in p.items() if k not in ('decisions','leases')} for p in policies],
     "regulatory":{k:report["regulatory"][k] for k in ("as_of_correct","latest_correct","total","tamper_detected","tamper_trials")},
     "wearable":report["wearable"]["results"],"payload_reduction_percent":report["wearable"]["reduction_percent"]}
    print(json.dumps(summary,indent=2)); (target/'summary.json').write_text(json.dumps(summary,indent=2)+"\n")
if __name__=='__main__': main()
