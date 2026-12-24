"""Fast checks on loaded design artifacts and the independent validation gates."""
import tempfile
import unittest
from pathlib import Path
from agentic45 import netlist,source
from agentic_results45 import CORES,ROOT,check_connections,js,sha_gz

class Integration(unittest.TestCase):
    def test_bank_control(self):
        for core in CORES:
            baseline,banked=(source(core,i) for i in (1,4))
            self.assertEqual((baseline/'flow/results/Abin/images.hex').read_bytes(),
                             (banked/'flow/results/Abin/images.hex').read_bytes())
            self.assertNotIn('portbuf',netlist(banked,4))
            rtl=(banked/'flow/results/Abin/soc.sv').read_text()
            for i in range(4):self.assertIn(f'mem_bank{i}[0:31]',rtl)

    def test_detect_net_swap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            entries=[f'- x{i} ( PIN x{i} ) + USE SIGNAL' for i in range(76)]
            entries[0]='- x0 ( PIN x0 ) ( u1 A ) + USE SIGNAL'
            entries[1]='- x1 ( PIN x1 ) ( u1 Z ) + USE SIGNAL'
            (p/'final.def').write_text('\nNETS 76 ;\n'+' ;\n'.join(entries)+' ;\nEND NETS\n')
            v='BUF_X1 u1 (.A(x0), .Z(x1));'
            (p/'final.v').write_text(v)
            masters={'u1':'BUF_X1'}
            self.assertEqual(1,check_connections(p,masters))
            (p/'final.v').write_text(v.replace('.A(x0)', '.A(x1)'))
            with self.assertRaisesRegex(ValueError,'net mismatch'):check_connections(p,masters)

    def test_evidence(self):
        out=ROOT/'results/agentic45'
        records=js(out/'comparison.json')
        for core in CORES:
            rows=[r for r in records if r['core']==core]
            shared={(1,'pnr'),(4,'pnr'),(1,'eco'),(4,'eco'),(1,'leaneco'),(1,'OpenROAD')}
            special=(1,'trim') if core=='ibex' else (4,'cellfix')
            self.assertEqual(shared|{special},{(r['banks'],r['flow']) for r in rows})
            self.assertEqual(len({r['cycles'] for r in rows}),1)
            expected=js(source(core,1)/'flow/results/Abin/batch.json')
            for row in rows:
                if row['flow']=='OpenROAD':continue
                p=out/core/('bank'+str(row['banks']))/row['flow']
                self.assertEqual(row['def_sha'],sha_gz(p/'final.def.gz'))
                self.assertEqual(js(p/'cec/result.json')['mapped'],sha_gz(p/'final.v.gz'))
                self.assertIn('Networks are equivalent',(p/'cec/cec.log').read_text())
                self.assertEqual(js(p/'commits.json'),[dict(index=i,cycle=v['cycles'],value=v['gold'])for i,v in enumerate(expected)])
                self.assertTrue(row['route']['passed'])
                power=row.get('independent')
                self.assertIsNotNone(power)
                self.assertTrue(row.get('lvs'))
                self.assertIn('filled_drc',row)
                if power:
                    self.assertAlmostEqual(row['with_taps_um2'],power['area_um2'],delta=.51)
                    self.assertAlmostEqual(power['total_mW']*.005*row['cycles'],power['energy_nJ'],places=4)
                    self.assertTrue(power['rc']['passed'])
                    self.assertEqual(power['capacitance']+power['slew']+power['fanout'],
                                     (p/'audit/pinpoint.rpt').read_text().count('(VIOLATED)'))
                if 'filled_drc' in row:
                    self.assertEqual(js(p/'audit/final.drc.json'),row['filled_drc'])
                if 'lvs' in row:
                    self.assertEqual(js(p/'audit/lvs.json')['passed'],row['lvs'])
                selected={special,(4,'eco') if core=='ibex' else (1,'leaneco')}
                if (row['banks'],row['flow']) in selected:
                    self.assertEqual(row['filled_drc']['total'],0)
                    self.assertEqual(sum(power[k] for k in ('capacitance','slew','fanout')),0)
                    self.assertGreaterEqual(min(power['setup_ns'],power['hold_ns']),0)
                    self.assertEqual(power['setup_tns_ns'],0)
                    self.assertEqual(power['hold_tns_ns'],0)
                    archive=js(p/'audit/outputs.json')
                    for name,digest in archive.items():
                        self.assertEqual(sha_gz(p/'audit'/(name+'.gz')),digest)
                    self.assertEqual(archive['final.gds'],js(p/'audit/gds-audit.json')['gds'])
                    self.assertEqual(archive['final.spef'],power['spef_sha256'])
                    self.assertEqual(archive['post.saif'],js(p/'audit/inputs.json')['post.saif'])

if __name__=='__main__':unittest.main()
