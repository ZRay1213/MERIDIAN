"""Offline checks. Only requires Python. Physical reruns use run_lab.sh."""
import unittest
from report import *
from rule import extract_rule, compile_rule
from freeze_inputs import freeze

class Study(unittest.TestCase):
    def test_holdout(self):
        freeze()
        seen={tuple(x) for shapes in read(BASE/'history_shapes.json').values() for x in shapes}
        self.assertEqual(len(seen),95)
        for key in cases():
            q=read(BASE/'heldout'/(key+'.json'))
            shape=matmul.shape(q) if q['op']=='matmul' else (len(q['a']),len(q['b']))
            self.assertNotIn(shape,seen)
            if len(shape)==3:self.assertNotIn(shape[::-1],seen)
    def test_decisions(self):
        for case in cases():
            q=read(BASE/'heldout'/(case+'.json'))
            ledger=read(BASE/'evidence'/(case+'.json'))
            base=ledger['rows']['baseline']['metrics']
            expected=replay(q,ledger)
            # Test energy is excluded from search and selection.
            for r in ledger['rows'].values():r['metrics']['test_energy']=1e10
            self.assertEqual(expected,replay(q,ledger))
            self.assertEqual(len(ledger['rows']),len(old_names(q))+22)
    def test_reuse(self):
        e=BASE/'evidence'
        sample=read(e/'transfer.json')
        rule=extract_rule(read(e/'selected/f2.json')['certificate'])
        self.assertEqual(rule,{'kind':'linear_pair','factor':-2,'weight':12})
        rtl,proof=compile_rule(sample['task'],rule)
        self.assertEqual(rtl,(e/'transferred.sv').read_text())
        self.assertEqual(proof,sample['formula'])
        self.assertEqual(sha(e/'transferred.sv'),sample['rows']['transferred']['metrics']['rtl_sha'])
        for left in range(-128,128):
            for right in range(-128,128):
                self.assertEqual(13*left-25*right, 12*(left-2*right)+left-right)
        for bad in [dict(rule,factor=3),dict(rule,weight='12'),dict(rule,extra=True)]:
            with self.assertRaises(ValueError):compile_rule(sample['task'],bad)
    def test_contest(self):
        agg=read(BASE/'evidence/aggregate.json')
        self.assertEqual(agg['counts']['total'],212)
        self.assertEqual(agg['counts']['guided'],32)
if __name__=='__main__':unittest.main()
