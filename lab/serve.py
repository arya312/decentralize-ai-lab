"""Minimal CPU inference HTTP service, designed for bounded synthetic requests."""
from __future__ import annotations
import argparse, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import numpy as np
from lab.idlewise import load,predict

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value):
        body=json.dumps(value,separators=(',',':')).encode()
        self.send_response(status);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path=='/health': self.reply(200,{'ready':True})
        else:self.reply(404,{'error':'not found'})
    def do_POST(self):
        if self.path!='/predict':self.reply(404,{'error':'not found'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<=0 or size>16384:raise ValueError('payload size')
            payload=json.loads(self.rfile.read(size))
            data=np.asarray(payload['pixels'],dtype=np.float64)
            if data.shape != (64,) or not np.all(np.isfinite(data)) or np.any(data<0) or np.any(data>1):
                raise ValueError('expected 64 normalized finite pixels')
            t=time.perf_counter_ns();label=int(predict(self.server.model,data));ms=(time.perf_counter_ns()-t)/1e6
            self.reply(200,{'label':label,'compute_ms':ms})
        except (ValueError,KeyError,TypeError,OverflowError):self.reply(400,{'error':'invalid 64-pixel input'})
    def log_message(self,*args):pass

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,default=Path('results/digits_model.npz'))
    p.add_argument('--port',type=int,default=8001);p.add_argument('--host',default='127.0.0.1')
    a=p.parse_args()
    with ThreadingHTTPServer((a.host,a.port),Handler) as s:
        s.model=load(a.model)
        print(json.dumps({'port':s.server_port,'ready':True}),flush=True)
        s.serve_forever()
if __name__=='__main__':main()
