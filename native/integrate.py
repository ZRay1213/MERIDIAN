from assure import *
import stages,difflib
mode='balanced' if '--balanced' in sys.argv else 'serial'
s=P(mode+'.v').read_text()
def apply(h,arch):
    link,soc=design(h,arch)
    assert product_unit() in soc
    return link,soc.replace(product_unit(),s)
if __name__=='__main__':
    assert js(P('speed_decision.json'))['action']=='serialize_signed_mul'
    stages.design=apply
    r=P('integrated' if mode=='serial' else 'tuned')
    k='Abin' if (r/'outputs.json').exists() else prepare(r,BASE/'examples/mixed.json','A','mul8')
    a=P('../unified-mixed/flow/results/Abin');b=r/'flow/results/Abin'
    assert sha(a/'images.hex')==sha(b/'images.hex')
    put(r/'change.diff',''.join(difflib.unified_diff((a/'soc.sv').read_text().splitlines(True),(b/'soc.sv').read_text().splitlines(True),'orig',mode)))
    old=js(a/'batch.json');new=js(b/'batch.json')
    assert all((x['gold'],x['muls'],x['cycles']+8*(x['muls']-1))==(y['actual'],y['muls'],y['cycles']) for x,y in zip(old,new))
    print('LATENCY_MATCH',len(new),flush=True)
    print(mapping(r,k),flush=True)
    print(localproof(r,k),flush=True)
    tests(r,k)


