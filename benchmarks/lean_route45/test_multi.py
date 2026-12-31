"""Extra tests for the placement optimizer and speculative join."""
from pathlib import Path
import sys, unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lean_route45.placement import span,certificate

class TestPlacement(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(cell=i,dx=380,gain=g) for i,g in [('a',4),('b',3),('c',2)]]
        self.moves=[dict(row,nets=[row['cell']+p for p in ('A','Z')]) for row in self.rows]
        self.plan=dict(offers=self.rows,options=3,gain=7,upper_bound=7,moves=self.moves[:2])

    def test_price(self):
        self.assertEqual(certificate(self.plan),'3 2 3 7\n4 1\n3 1\n2 0\n')
        self.assertEqual(span([(1,10,1,0),(1,14,9,0),(1,22,4,0)]),20)

    def test_legal_but_loose(self):
        self.assertIsNone(certificate(dict(self.plan,moves=self.moves[1:],gain=5)))

    def test_reject_bad_price(self):
        for key in ('upper_bound','gain','options'):
            with self.assertRaises(ValueError):certificate(dict(self.plan,**{key:0}))

    def test_reject_conflicts(self):
        a,b=self.plan['moves']
        for other in [a,dict(b,nets=a['nets']),dict(b,dx=999)]:
            with self.assertRaises(ValueError):certificate(dict(self.plan,moves=[a,other]))

    def test_join_mismatch(self):
        from lean_route45 import run
        ref={k:k for k in ['rtl','mapping','gold','cycles','commits','memory','histories_sha','histories']}
        for field in ref:
            with patch.object(run,'bind'),patch.object(run,'js',side_effect=[ref,dict(ref,**{field:'modified'})]):
                with self.assertRaises(ValueError):run.match_fronts(Path('a'),Path('b'),Path('c'))

if __name__=='__main__':unittest.main()