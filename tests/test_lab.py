import unittest
import numpy as np
from lab import idlewise, regulatory, wearable
class TestIdleWise(unittest.TestCase):
    def test_policy(self):
        a=[1,2,90]
        r=idlewise.simulate(a,'fixed',horizon=100,startup=4,service=.1,ttl=10)
        self.assertEqual(r['starts'],2)
        self.assertAlmostEqual(r['decisions'][0]['latency_s'],4.1)
        self.assertAlmostEqual(r['decisions'][1]['latency_s'],3.2)
    def test_trace(self):
        self.assertEqual(idlewise.trace(),idlewise.trace())
        self.assertTrue(all(0<=x<3600 for x in idlewise.trace()))
    def test_cost(self):
        a=[5,8]; r=idlewise.simulate(a,'always',horizon=100,rate=.60)
        self.assertAlmostEqual(r['cost_usd'],100*.6/3600,places=7)
    def test_per_request(self):
        r=idlewise.simulate([1,2,15],'per_request',horizon=30,startup=4,service=1)
        self.assertEqual(r['starts'],2)
class TestRegulatory(unittest.TestCase):
    def test_as_of(self):
        vs=regulatory.make_versions()
        self.assertEqual(regulatory.resolve(vs,'DEMO-01','2023-03-31')['version'],1)
        self.assertEqual(regulatory.resolve(vs,'DEMO-01','2023-04-01')['version'],2)
        self.assertIsNone(regulatory.resolve(vs,'DEMO-01','2021-01-01'))
    def test_tamper(self):
        vs=regulatory.make_versions(); manifest=regulatory.seal(vs)
        v=vs[0]; self.assertTrue(regulatory.receipt(v,'2025-01-01','2025-01-01',manifest)['verified'])
        self.assertFalse(regulatory.receipt(v|{'text':'fake'},'2025-01-01','2025-01-01',manifest)['verified'])
class TestWearable(unittest.TestCase):
    def test_aggregation(self):
        raw,y,groups=wearable.dataset(n_people=5)
        self.assertEqual(wearable.aggregate(raw).shape,(60,6))
        self.assertTrue(np.array_equal(raw,wearable.dataset(n_people=5)[0]))
    def test_held_out(self):
        r=wearable.measure(); self.assertEqual(r['train_participants']+r['test_participants'],100)
        self.assertGreater(r['reduction_percent'],90)
if __name__=='__main__': unittest.main()
