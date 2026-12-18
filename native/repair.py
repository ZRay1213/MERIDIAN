"""Run from native/, with ../phys on PYTHONPATH."""
from assure import *
import stages,formal,types,difflib
from launch import setup,run
def patch(link,soc):
    assert soc.count('.LINE(4)')==1 and soc.count('.REGS_INIT_ZERO(1)')==1
    return link,soc.replace('.LINE(4)','.LINE(0)').replace('.REGS_INIT_ZERO(1)','.REGS_INIT_ZERO(1),.ENABLE_REGS_DUALPORT(0)')
def choose(src,budget,out):
    log=src.read_text()
    area=float(re.search(r'Total instances area:\s+(\S+)',log)[1])
    action='bypass_cache_single_port_rf' if area>budget else 'keep'
    evidence=dict(source=str(src),constraint='max_initial_stdcell_um2',value=area,budget=budget,decision=action)
    dump(out/'decision.json',evidence);print(evidence,flush=True);return action
def systest(r):
    formal.BASE=(r/'harness').resolve()
    props=(BASE/'ip/properties.sv').read_text().replace('.LINE(4)','.LINE(0)').replace('rlast=(beat==3)','rlast=(beat==0)')
    put(formal.BASE/'ip/properties.sv',props)
    assert 'rlast=(beat==0)' in props
    print(localproof(r,'Abin'),flush=True)
    tests(r,'Abin')
if __name__=='__main__':
    r=P('rebuild')
    if sys.argv[1]=='formal':systest(r);sys.exit()
    if sys.argv[1]=='rtl':
        if choose(P('full/console.log'),58000,r)=='keep':sys.exit()
        stages.design=lambda h,a:patch(*design(h,a))
        k=prepare(r,BASE/'examples/mixed.json','A','mul8')
        a=P('../unified-mixed/flow/results/Abin');b=r/'flow/results/Abin'
        assert sha(a/'images.hex')==sha(b/'images.hex') and js(r/'spec.json')['memory']==js(P('../unified-mixed/spec.json'))['memory']
        put(r/'change.diff',''.join(difflib.unified_diff((a/'soc.sv').read_text().splitlines(True),(b/'soc.sv').read_text().splitlines(True),'orig','candidate')))
        row=mapping(r,k);print(row,flush=True)
        assert row['area']<=js(r/'decision.json')['budget']
    if sys.argv[1] in ('rtl','route'):
        assert js(r/'flow/out/Abin.json')['gateMatches']==32
        setup('cost',r/'flow/out/meridian_soc-Abin.sized.v')
        run('cost')
