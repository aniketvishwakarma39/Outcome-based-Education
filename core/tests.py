import unittest
from io import BytesIO
from pathlib import Path
from . import engine,exports
FILE=Path(__file__).parent.parent/'sample'/'OBE_Master_Marks_10_Students.xlsx'
Q=dict(zip(engine.MAPPABLE,[1,2,3,1, 1,1,1,2,2,2,3,3,3,4, 1,2,3,4,5]))
M={'1-1':3,'1-2':2,'2-1':2,'2-3':3,'3-2':3,'3-3':2,'4-3':2,'4-4':3,'5-4':3,'5-5':2}
class EngineTests(unittest.TestCase):
    def setUp(self): self.s=engine.parse(FILE); self.r=engine.calculate(self.s,Q,M,5,5)
    def test_import_and_totals(self):
        self.assertEqual(len(self.s),10)
        self.assertEqual(engine.totals(self.s[0]['marks']),(26,58,84))
    def test_expected_results(self):
        f=engine.f2
        self.assertEqual(list(self.r['max'].values()),[23,18,18,11,20])
        self.assertEqual([f(x) for x in self.r['avg'].values()],['2.60','2.50','2.80','2.80','2.90'])
        self.assertEqual([f(x) for x in self.r['po'].values()],['2.56','2.72','2.67','2.85','2.90'])
        self.assertEqual((f(self.r['overall']),f(self.r['mapping'])),('2.74','2.47'))
    def test_thresholds(self):
        self.assertEqual([engine.level(x) for x in (70,69.9,60,50,49.9)],[3,2,2,1,None])
    def test_ec_cc_excluded_and_recalculates(self):
        for s in self.s: s['marks']['EC']=s['marks']['CC']=0
        self.assertEqual(engine.calculate(self.s,Q,M,5,5)['overall'],self.r['overall'])
        self.assertNotEqual(engine.calculate(self.s,{**Q,'ES_Q15':1},M,5,5)['max'],self.r['max'])
    def test_missing_mapping(self):
        with self.assertRaises(ValueError): engine.calculate(self.s,{},M,5,5)
    def test_exports(self):
        for fn,sig in ((exports.xlsx,b'PK'),(exports.pdf,b'%PDF')):
            b=BytesIO(); fn(b,'T',self.r['sections']); self.assertTrue(b.getvalue().startswith(sig))
