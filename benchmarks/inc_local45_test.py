"""Micro-controls for the ECO screen. Run as python benchmarks/inc_local45_test.py."""
import unittest
from inc_local45 import RULES, connectivity, db, spacing, windows


@unittest.skipIf(db is None,'requires the KLayout Python module')
class Local45Tests(unittest.TestCase):
    def test_minimum_spacing(self):
        for layer,nm in RULES.items():
            for delta in (-1,0,1):
                with self.subTest(layer=layer,delta=delta):
                    offset=2000+nm*10+delta
                    region=db.Region(db.Box(0,0,2000,2000))
                    region.insert(db.Box(offset,0,offset+2000,2000))
                    self.assertEqual(bool(spacing({layer:region})),delta<0)

    def test_short_checks_net_names(self):
        p,q=db.Point(200,200),db.Point(4000,200)
        a,b=db.Point(200,2100),db.Point(4000,2100)
        wires=db.Region(db.Box(0,0,4200,400))
        wires.insert(db.Box(0,1900,4200,2300))
        samples=[('a',11,p,11,q),('b',11,a,11,b)]
        self.assertEqual(connectivity({11:wires},samples),([],[]))
        wires.insert(db.Box(1900,0,2300,2300))
        self.assertEqual(connectivity({11:wires},samples),([['a','b']],[]))
        self.assertEqual(connectivity({11:wires},[samples[0],('a',11,a,11,b)]),([],[]))

    def test_missing_cut_detected(self):
        p=db.Point(200,200)
        edges=[('a',11,p,13,p)]
        def via():
            return db.Region(db.Box(0,0,400,400))
        self.assertEqual(connectivity({11:via(),12:via(),13:via()},edges),([],[]))
        self.assertEqual(len(connectivity({11:via(),12:db.Region(),13:via()},edges)[1]),1)

    def test_only_changes_in_the_current_layout(self):
        row=' - n + ROUTED metal1 ( 100 100 ) via1_4'
        with self.assertRaises(ValueError):
            windows({'n':row},{'n':row})
        changed=row.replace('via1_4','via1_7')
        areas,samples,names=windows({'n':row},{'n':changed})
        self.assertEqual((sorted(areas),len(samples),names),([11,12,13],1,['n']))


if __name__=='__main__':
    unittest.main()
