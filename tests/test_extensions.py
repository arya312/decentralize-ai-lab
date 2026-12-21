import unittest,tempfile,hashlib,threading,json,urllib.request,urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
import numpy as np
from lab.anchor import prepare,verify
from lab.serve import Handler
from lab.wearable_stress import run
class TestExtensions(unittest.TestCase):
    def test_anchor(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);prepare(path);digest=hashlib.sha256((path/'manifest.json').read_bytes()).hexdigest()
            self.assertEqual(verify(path,digest),24)
            rows=json.loads((path/'records.json').read_text());rows[0]['text']='altered';(path/'records.json').write_text(json.dumps(rows))
            with self.assertRaises(ValueError):verify(path,digest)
    def test_http_validation(self):
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as s:
            s.model=(np.zeros((2,64)),np.array([0,1]),np.array([0,1]))
            th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
            try:
                endpoint=f'http://127.0.0.1:{s.server_port}/predict'
                def request(p):return urllib.request.urlopen(urllib.request.Request(endpoint,data=json.dumps(p).encode(),headers={'Content-Type':'application/json'}),timeout=5)
                with request({'pixels':[0]*64}) as r:self.assertEqual(json.load(r)['label'],1)
                with self.assertRaises(urllib.error.HTTPError) as ctx:request({'pixels':[0]})
                self.assertEqual(ctx.exception.code,400)
            finally:s.shutdown();th.join()
    def test_stress(self):
        r=run();self.assertTrue(all(x['accepted']+x['abstained']==300 for x in r['scenarios']))
        self.assertGreater(r['scenarios'][-1]['abstained'],0)
if __name__=='__main__':unittest.main()
