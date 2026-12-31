"""No PDK, solver binary or layout directory needed."""
import itertools, random, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lean_route45 import geometry,engine
from lean_route45.cut import solve,verify
from compare45 import sha,save

class CutTest(unittest.TestCase):
    def test_exact(self):
        rng=random.Random(21)
        for n in range(9):
            for _ in range(15):
                d=[rng.randrange(-8,9) for i in range(n)]
                e=[(i,j) for i in range(n) for j in range(n) if i!=j and rng.randrange(5)==0]
                got=verify(d,e,solve(d,e))
                exact=min(sum(a*b for a,b in zip(d,x)) for x in itertools.product([0,1],repeat=n)
                          if all(x[i]<=x[j] for i,j in e))
                self.assertEqual(got,exact)
                from lean_route45.compact import contracted
                cert,stats=contracted(d,e)
                self.assertEqual(verify(d,e,cert),exact)
                self.assertEqual(stats['objective'],exact)
    def test_long_chain(self):
        from lean_route45.compact import contracted
        d=[-7]+[0]*4096+[9]
        e=[(i,i+1) for i in range(len(d)-1)]
        self.assertEqual(verify(d,e,contracted(d,e)[0]),0)
        with self.assertRaises(ValueError):solve(d,[(-1,0)])

    def test_seed_scope(self):
        from lean_route45.seed import changes
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/'old',Path(root)/'new'
            rows=['2000']+['x']*20+['0','1','net 0 1','1 100 200 0','timing']
            a.write_text(chr(10).join(rows))
            b.write_text(a.read_text().replace('100','110'))
            self.assertEqual(changes(a,b),[['net',0,100,200,110,200]])
            for old,new in [('net','changed'),('timing','other'),('1 100','2 100'),('2000','1999')]:
                b.write_text(a.read_text().replace(old,new))
                with self.assertRaises(ValueError):changes(a,b)

    def test_reject(self):
        d,e=[-3,7],[(0,1)]
        cert=solve(d,e)
        for bad in [dict(cert,x=[1,0]),dict(cert,x=[1,1]),dict(cert,flow=[]),
                    dict(cert,flow=[-1,0,0]),dict(cert,flow=[1,0,0])]:
            with self.assertRaises(ValueError):verify(d,e,bad)
    def test_extent(self):
        a=(2,0,10,0,100)
        b=(2,140,20,140,200)
        self.assertFalse(geometry.intersect(a,b))
        self.assertTrue(geometry.intersect(geometry.box(a),geometry.box(b)))
        self.assertTrue(set(geometry.tiles(geometry.box(a))).isdisjoint(geometry.tiles(geometry.box((3,*b[1:])))))
    def test_conflict_direction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            files=[p/'fast',p/'full']
            for f,x,y in zip(files,(0,900),(1000,2000)):
                s=''.join(f' - {n} ( PIN {n} ) + USE SIGNAL\n  + ROUTED metal2 ( {u} 0 ) ( {u} 280 ) ;\n'
                          for n,u in [('a',x),('b',y)])
                f.write_bytes((s+'END NETS\nEND DESIGN\n').encode())
            self.assertEqual(geometry.extract(files)['edges'],[(0,1)])
            files[0].write_bytes(files[0].read_bytes().replace(b'PIN a',b'PIN c'))
            with self.assertRaises(ValueError):geometry.extract(files)
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            out=p/'new'
            out.mkdir()
            for n in engine.FILES:(p/n).write_text('{}')
            m=p/'candidates.json'
            save(m,dict(inputs={'placement':'a'},files={n:sha(p/n) for n in engine.FILES}))
            digest=sha(m)
            with self.assertRaises(ValueError):engine.restore(p,'0'*64,out,{'placement':'a'})
            with self.assertRaises(ValueError):engine.restore(p,digest,out,{'placement':'b'})
            (p/'routes.fast').write_text('damage')
            with self.assertRaises(ValueError):engine.restore(p,digest,out,{'placement':'a'})

if __name__=='__main__':unittest.main()
