"""Check the CDL comparator, including a swapped pair of top-level output assignments."""
from pathlib import Path as P
from review import logical
import tempfile,json,sys,shutil,re
def test(key):
    d=P('round2')/key/'olresume/result'
    assert logical(d)
    base=json.loads((d/'cdl_v.json').read_bytes())
    text=(d/'final.v').read_text()
    assert text.count('assign result[0] =')==text.count('assign result[1] =')==1
    with tempfile.TemporaryDirectory(dir=d.parent)as folder:
        t=P(folder)
        shutil.copyfile(d/'final.cdl',t/'final.cdl')
        s=re.sub(r'assign result\[([01])\] =',lambda m:f'assign result[{1-int(m[1])}] =',text)
        (t/'final.v').write_bytes(s.encode())
        assert not logical(t)
        fault=json.loads((t/'cdl_v.json').read_bytes())
        assert fault['mismatches']>0 and not fault['invalid_assignments']
    rec=dict(aliases=len(base['alias_map']),compared=base['compared'],before=base['raw_name_differences'],after=base['mismatches'],control='swap result[0] and result[1]',detected=fault['mismatches'])
    (d/'alias_control.json').write_bytes(json.dumps(rec,indent=2).encode());print(rec)
if __name__=='__main__':test(sys.argv[1])
