import unittest
from lab.regulatory_edge import run as regulatory_run
from lab.wearable_repeat import run as wearable_run
class TestRepeatedEvidence(unittest.TestCase):
    def test_regulatory_cases(self):
        result=regulatory_run()
        self.assertEqual(result["total"],10)
        self.assertEqual(result["passed"],10)
    def test_repeated_stress(self):
        result=wearable_run()
        self.assertEqual(len(result["rows"]),45)
        self.assertEqual(len(result["summary"]),9)
        for r in result["summary"]:
            self.assertEqual(r["offered"],1500)
            self.assertLessEqual(r["accepted"],1500)
            self.assertIn(r["threshold"],[.5,.7,.9])
            self.assertGreaterEqual(r["edge_correct_per_offered"],0)
            self.assertLessEqual(r["edge_correct_per_offered"],r["coverage"])
        for dropout,shift in [(0,0),(.15,.15),(.35,.3)]:
            items=[r for r in result["summary"] if r["dropout"]==dropout and r["motion_offset"]==shift]
            self.assertEqual([r["coverage"] for r in items],sorted([r["coverage"] for r in items],reverse=True))
