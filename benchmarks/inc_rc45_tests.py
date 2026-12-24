"""Guard, delta and optional measured-replay tests (standard library only)."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import unittest

from inc_rc45 import PARENTS, ROOT, parse, window, sha
from inc_rc45_patch import compare, merge, patch, relabel, terms
from inc_rc45_verify import guard


def row(r='1', cap='0.002', node='8', pin='Z'):
    return (f'*1 {cap}\n*CONN\n*I *2:{pin} O *D BUF_X1\n*CAP\n1 *1:{node} {cap}\n'
            f'*RES\n1 *2:{pin} *1:{node} {r} \n*END\n\n')


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.clean=dict(setup_ns=.54,hold_ns=.03,setup_tns_ns=0,hold_tns_ns=0,
                        electrical=dict(slew=0,capacitance=0,fanout=0),
                        annotation=dict(passed=True,partial=0,unresolved=0))

    def test_positive_is_preview_only(self):
        self.assertEqual(guard(self.clean),'preview_only')

    def test_boundary_and_violations(self):
        self.assertEqual(guard(dict(self.clean,hold_ns=.010)),'full_now_boundary')
        self.assertEqual(guard(dict(self.clean,setup_ns=-.001)),'full_now_violation')
        self.clean['electrical']['slew']=1
        self.assertEqual(guard(self.clean),'full_now_violation')

    def test_missing_invalid_or_partial(self):
        self.assertEqual(guard({}),'full_now_incomplete')
        self.assertEqual(guard(dict(self.clean,electrical={})),'full_now_incomplete')
        self.assertEqual(guard(dict(self.clean,hold_ns=float('nan'))),'full_now_incomplete')
        self.clean['annotation']['partial']=1
        self.assertEqual(guard(self.clean),'full_now_annotation')

    def test_geometry_fallback(self):
        old={'n':'n ( g1 Z ) + USE SIGNAL + ROUTED metal2 ( 0 0 ) ( * 400 ) ;'}
        with self.assertRaises(ValueError):
            window(old,{'m':old['n']},4)
        with self.assertRaises(ValueError):
            window(old,{'n':old['n'].replace('g1','g2')},4)
        with self.assertRaises(ValueError):
            window(old,old,4)
        with self.assertRaises(ValueError):
            window(old,old,0)

    def test_both_old_and_new_neighborhoods(self):
        old={'n':'n + USE SIGNAL + ROUTED metal2 ( 0 0 ) ( * 400 ) ;',
             'old':'old + USE SIGNAL + ROUTED metal1 ( 0 100 ) via1_4 ;',
             'new':'new + USE SIGNAL + ROUTED metal1 ( 40000 100 ) via1_4 ;',
             'far':'far + USE SIGNAL + ROUTED metal1 ( 90000 100 ) via1_4 ;'}
        nxt=dict(old,n='n + USE SIGNAL + ROUTED metal2 ( 40000 0 ) ( * 400 ) ;')
        changed,kept,_=window(old,nxt,4)
        self.assertEqual(changed,['n'])
        self.assertEqual(kept,{'n','old','new'})

    def test_delta_retains_distant_context(self):
        updated=patch(row(cap='0.005'),row(),row(cap='0.003',r='2'))
        self.assertEqual(terms(updated),terms(row(cap='0.006',r='2')))

    def test_junction_rename_in_distant_coupling_only(self):
        _,rename=relabel({'*1':(row(),row(node='10'))})
        self.assertEqual(rename('1 *1:8 *3:10 0.1\n2 *1:80 *3:10 0.2\n'),
                         '1 *1:10 *3:10 0.1\n2 *1:80 *3:10 0.2\n')
        with self.assertRaises(ValueError):
            relabel({'*1':(row(),row(pin='ZN'))})

    def test_negative_cap_fails(self):
        with self.assertRaises(ValueError):
            patch(row(cap='0.0001'),row(),row(cap='0.001'))


@unittest.skipUnless(os.environ.get('MERIDIAN_RC_RAW')=='1','needs local raw DEF/SPEF')
class ReplayTests(unittest.TestCase):
    def test_repeat_with_raw_files(self):
        for core,parent in PARENTS.items():
            with self.subTest(core=core):
                d=ROOT.parent/'inc_rc45'/core
                eco=ROOT.parent/'openeco45'/core
                dest=ROOT/'results/incremental45/rc'/core
                s=json.loads((dest/'result.json').read_text())
                before,after=[parse(eco/tag/'audit/input/design.def') for tag in (parent,'contact')]
                changed,kept,area=window(before[1],after[1],s['halo_um'])
                self.assertEqual((changed,len(kept),area),
                                 (s['edited'],s['extracted_nets'],s['window_um2']))
                with TemporaryDirectory(dir=d) as tmp:
                    preview=Path(tmp)/'repeat.spef'
                    merge(eco/parent/'audit/result/final.spef',d/'result/before.spef',
                          d/'result/after.spef',preview)
                    self.assertEqual(sha(preview),s['preview_sha256'])
                    diffs,_=compare(preview,eco/'contact/audit/result/final.spef')
                    self.assertEqual(diffs,json.loads((dest/'diffs.json').read_text()))


if __name__=='__main__':
    unittest.main()
