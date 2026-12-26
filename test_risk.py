import unittest,csv,io,json
from fastapi.testclient import TestClient
from risk import Facility,Supplier,Allocation,RiskModel,model
from app import app
class Rules(unittest.TestCase):
    def setUp(self):
        self.r=RiskModel([Facility('A','R',.1),Facility('B','R',.2),Facility('C','R',.1)],[Supplier('X','A','B'),Supplier('Y','A','C')],[Allocation('P','X',40),Allocation('P','Y',60)])
    def test_union(self):self.assertEqual(self.r.stress(['A','B'])['exposure'],100)
    def test_empty(self):self.assertEqual(self.r.stress([])['exposure'],0)
    def test_overlap(self):self.assertEqual(self.r.stress(['B','B'])['exposure'],40)
    def test_secondary(self):self.assertEqual(self.r.stress(['C'])['exposure'],60)
    def test_unknown(self):
        with self.assertRaises(ValueError):self.r.stress(['D'])
    def test_hhi(self):s=self.r.summary();self.assertAlmostEqual(s['supplier_hhi'],.52);self.assertEqual(s['primary_hhi'],1)
    def test_zero_prob(self):
        s=self.r.simulate(200,5,0);self.assertEqual(s['graph']['p99'],0);self.assertEqual(s['independent']['mean'],0)
    def test_expectation(self):
        s=self.r.simulate(200,10);self.assertEqual(s['theoretical_mean'],round(40*.28+60*.19))
    def test_reproducible(self):self.assertEqual(self.r.simulate(500,11),self.r.simulate(500,11))
    def test_category_conservation(self):
        d=model().stress(['F01','F03']);self.assertEqual(sum(c['exposure'] for c in d['categories']),d['exposure'])
        self.assertEqual(sum(v['spend'] for v in d['vendors']),d['exposure'])
    def test_fixture_benchmark(self):
        m=model();actual={'summary':m.summary(),'simulation':m.simulate()}
        with open('benchmark_results.json') as f:self.assertEqual(actual,json.load(f))
        self.assertGreater(actual['simulation']['graph']['p95'],actual['simulation']['independent']['p95'])
    def test_validation(self):
        with self.assertRaises(ValueError):RiskModel([Facility('A','R',.1)],[Supplier('X','A','B')],[Allocation('P','X',40)])
class API(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def tearDown(self):self.c.close()
    def test_assets(self):
        for p in ['/','/ui.js','/style.css']:self.assertEqual(self.c.get(p).status_code,200)
    def test_stress(self):
        d=self.c.post('/api/stress',json={'facilities':['F02']}).json();self.assertGreater(d['exposure'],0)
        self.assertEqual(self.c.post('/api/stress',json={'facilities':['BAD']}).status_code,422)
    def test_csv(self):
        q={'facilities':['F02','F12']};a=self.c.post('/api/stress',json=q).json()
        r=self.c.post('/api/stress.csv',json=q);self.assertEqual(r.status_code,200)
        self.assertEqual(sum(int(x['spend']) for x in csv.DictReader(io.StringIO(r.text))),a['exposure'])
    def test_simulate_bounds(self):
        self.assertEqual(self.c.get('/api/simulate?draws=1').status_code,422)
        self.assertEqual(self.c.get('/api/simulate?multiplier=4').status_code,422)
        self.assertEqual(self.c.get('/api/simulate?draws=100&multiplier=0').json()['graph']['p95'],0)
    def test_supplier(self):
        r=self.c.get('/api/suppliers/S01').json()
        self.assertEqual(sum(a['spend'] for a in r['allocations']),r['spend'])
        self.assertEqual(self.c.get('/api/suppliers/NO').status_code,404)
if __name__=='__main__':unittest.main()
