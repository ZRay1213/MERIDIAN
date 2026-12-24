"""Regression tests for the physical-feedback adapter (no simulator required)."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from eco_tree45 import tree, graph, check_tree
from feedback_cost45 import clocks
from openroad_local45 import Board, pieces

class Topology(unittest.TestCase):
    def test_overlap_and_spur(self):
        lines=['metal1 ( 190 420 ) via1_4','metal2 ( 190 420 ) ( 1710 * )',
               'metal2 ( 950 420 ) ( 190 * )','metal2 ( 950 420 ) ( * 980 )',
               'metal1 ( 950 980 ) via1_4']
        clean=tree(lines)
        self.assertEqual(len(clean),4)
        self.assertNotIn('1710',' '.join(clean))
        self.assertEqual(tree(clean),clean)
        check_tree(clean,2)
    def test_branch_inside_segment(self):
        lines=['metal1 ( 190 420 ) via1_4','metal2 ( 190 420 ) ( * 1540 )',
               'metal1 ( 190 1540 ) via1_4','metal2 ( 190 980 ) via2_5',
               'metal3 ( 190 980 ) ( 950 * )','metal2 ( 950 980 ) via2_5',
               'metal1 ( 950 980 ) via1_4']
        self.assertEqual(len(graph(lines)),8)
        check_tree(tree(lines),3)
        with self.assertRaisesRegex(ValueError,'detached tree'):
            check_tree([s for s in lines if 'metal3' not in s],3)
    def test_via_spacing(self):
        b=Board()
        b.put('other',pieces('metal3 ( 160910 560420 ) via3_2'))
        self.assertFalse(b.stack('signal',161310,560420,'via2_5'))
        self.assertTrue(b.stack('signal',161330,560420,'via2_5'))
    def test_missing_data(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'log'
            p.write_text('MERIDIAN LOAD 1\nMERIDIAN RCX 4\n')
            self.assertEqual(clocks(p),{})
            p.write_text(p.read_text()+'MERIDIAN STA 20\nMERIDIAN DONE 41\n')
            self.assertEqual(clocks(p),dict(load_s=3,rcx_s=16,sta_through_done_s=21,guest_total_s=40))
            p.write_text(p.read_text().replace('STA 20','STA 3'))
            with self.assertRaisesRegex(ValueError,'guest clock order'):clocks(p)

if __name__=='__main__':
    unittest.main()
