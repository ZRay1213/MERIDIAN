"""Small negative controls for verification bookkeeping. Uses no EDA programs."""
import tempfile
import sys
import unittest
from pathlib import Path
from compare45 import ROOT, progress, replay, tie_netlist
from post45 import route_coverage
sys.path.insert(0,str(ROOT/'phys'))
from frontend import make_image

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d=Path(t.name)

    def test_post_is_not_estimated(self):
        s='MERIDIAN CTS 1\nworst slack max 1.1\ntns max 0\nworst slack min -0.2\ntns min -1.1\nDesign area 512 um^2\n'
        s+='MERIDIAN GRT 2\nworst slack max 0.8\ntns max 0\nworst slack min 0.1\ntns min 0\nDesign area 514 um^2\n'
        s+='MERIDIAN DRT 3\nNumber of violations = 10.\nNumber of violations = 0.\n'
        p=progress(s)
        self.assertEqual(p['cts']['hold_ns'],-0.2)
        self.assertEqual(p['grt']['hold_ns'],0.1)
        self.assertEqual(p['drt_violations'],[10,0])
        self.assertFalse(p['drt_complete'])

    def test_routing_coverage(self):
        def check(route):
            (self.d/'final.def').write_text('VERSION 5.8 ;\nNETS 2 ;\n- a ( g Z ) ( h A ) + USE SIGNAL '
                +route+' ;\n- dangling ( h QN ) + USE SIGNAL ;\nEND NETS\n')
            return route_coverage(self.d)
        self.assertTrue(check('+ ROUTED metal2 ( 5 9 ) ( * 10 )')['passed'])
        self.assertEqual(check('')['examples'],['a'])

    def test_commits(self):
        batch=[{'id':0,'cycles':12,'gold':-1}]
        self.assertIsNone(replay(self.d,batch))
        for log,expected in [('COMMIT 0 12 ffffffff',True),('COMMIT 0 11 ffffffff',False),
                ('COMMIT 0 12 xxxxxxxx',False),('COMMIT 0 12 ffffffff\nFATAL',False)]:
            (self.d/'gate.log').write_text(log)
            self.assertEqual(replay(self.d,batch)['passed'],expected)

    def test_port_loss(self):
        file=self.d/'flow/out/meridian_soc-Abin.sized.v'
        file.parent.mkdir(parents=True)
        ports=['clk','rstn','load']+[f'{k}[{i}]' for k,n in [('index',7),('word',32)] for i in range(n)]
        signals=[f'assign n[{i+2}] = {x};' for i,x in enumerate(ports)]
        outputs=['trap','done']+[f'result[{i}]' for i in range(32)]
        signals+=[f'assign {x} = n[{i+44}];' for i,x in enumerate(outputs)]
        text='\n'.join(signals)+"\nDFFS_X1 g0 (.D(1'b0));\n"
        file.write_text(text)
        self.assertIn('LOGIC0_X1 tie0',tie_netlist(self.d))
        for bad in ["1'b0",'n[44]']:
            file.write_text(text.replace('done = n[45]','done = '+bad))
            with self.assertRaises(ValueError): tie_netlist(self.d)

    def test_image_bounds(self):
        for arch,n in [('ibex',128),('mul8',192)]:
            self.assertEqual(len(make_image([1]*n,[-2]*n,arch)),128)
            with self.assertRaises(ValueError): make_image([1]*(n+1),[2]*(n+1),arch)

if __name__=='__main__': unittest.main()
