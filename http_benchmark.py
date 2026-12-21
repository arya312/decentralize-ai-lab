"""Actual local process-start and loopback HTTP measurement. No remote requests."""
from __future__ import annotations
import json, os, pathlib, subprocess, sys, time, urllib.request, statistics
import numpy as np
from lab.idlewise import train
ROOT=pathlib.Path(__file__).resolve().parent
def summary(xs):
    return {'n':len(xs),'p50':float(np.percentile(xs,50)),'p95':float(np.percentile(xs,95)),'mean':statistics.mean(xs)}
def run():
    target=ROOT/'results';model=target/'digits_model.npz'; x,y=train(model)
    trials=[]; readies=[]; request_ms=[]; service_ms=[];correct=0;requests=0
    for trial in range(5):
        t=time.perf_counter_ns()
        process=subprocess.Popen([sys.executable,'-m','lab.serve','--model',str(model),'--port','0'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            # Readiness signal is printed only after socket bind and model load.
            import select
            if not select.select([process.stdout],[],[],20)[0]:raise TimeoutError('process failed to become ready')
            line=process.stdout.readline()
            if not line:raise RuntimeError(process.stderr.read()[:1000])
            port=json.loads(line)['port'];ready=(time.perf_counter_ns()-t)/1e6;readies.append(ready)
            endpoint=f'http://127.0.0.1:{port}'
            with urllib.request.urlopen(endpoint+'/health',timeout=5) as res: assert json.load(res)['ready']
            trial_rows=[]
            for i in range(100):
                j=(trial*100+i)%len(x)
                payload=json.dumps({'pixels':x[j].tolist()},separators=(',',':')).encode()
                req=urllib.request.Request(endpoint+'/predict',data=payload,headers={'Content-Type':'application/json'})
                start=time.perf_counter_ns()
                with urllib.request.urlopen(req,timeout=5) as res: result=json.load(res)
                elapsed=(time.perf_counter_ns()-start)/1e6
                requests+=1;correct+=int(result['label']==y[j]);request_ms.append(elapsed);service_ms.append(result['compute_ms'])
                trial_rows.append({'example_index':j,'predicted':result['label'],'expected':int(y[j]),'http_ms':elapsed,'compute_ms':result['compute_ms']})
            trials.append({'trial':trial,'ready_ms':ready,'requests':trial_rows})
        finally:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    output={'scope':'Actual CPU child-process launch to socket/model readiness; local loopback HTTP; no GPU, container, WAN, marketplace or cost measurements.',
      'trials':trials,'summary':{'process_ready_ms':summary(readies),'loopback_http_ms':summary(request_ms),'in_process_compute_ms':summary(service_ms),'requests':requests,'correct':correct,'repeated_examples':50,'status':'500/500 HTTP requests returned successfully'}}
    (target/'http_benchmark.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output['summary'],indent=2))
if __name__=='__main__':run()
