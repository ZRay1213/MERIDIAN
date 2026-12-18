"""Run the supplied mixed workload on Linux from a clean kit directory.
Use one independent build directory per run. Gate failures remain visible."""
from stages import *
from assure import tests,localproof
from launch import setup,run
from post import after
from qualify import fix,decision
from review import report
from timing import read,build
def call(*a,ok=(0,)):
    z=sp.run([sys.executable,*a])
    if z.returncode not in ok:raise RuntimeError(str(a)+' failed')
def baseline():
    r=P('../unified-mixed')
    if r.exists():raise RuntimeError('Use clean build folder')
    k=prepare(r,BASE/'examples/mixed.json','A','mul8')
    mapping(r,k);localproof(r,k);tests(r,k)
    setup('full',r/'flow/out/meridian_soc-Abin.sized.v')
    run('full')
    after('full',False)
    return fix('full')
def budget():
    call('repair.py','rtl');call('repair.py','formal')
    after('cost',False)
    return fix('cost')
def speed():
    build('parallel');after('parallel',False)
    state=fix('parallel')
    if state['flags']!=['SETUP']:return state
    call('timing.py')
    after('serial',False);state=fix('serial')
    if not state['pass_all']:return state
    call('integrate.py')
    if read('serial')['setup_ns']<.03:
        # A constant literal may need explicit tie cells. Preserve original failure.
        rc=sp.run([sys.executable,'margin.py'])
        if rc.returncode:
            f=P('balanced/result/run.log')
            if not f.exists() or 'DRT-0305' not in f.read_text():raise RuntimeError('margin experiment')
            shutil.copyfile(f,'balanced/before-hilomap.log');call('margin.py')
        state=decision('balanced')
        if state['pass_all']:call('integrate.py','--balanced')
    return state
if __name__=='__main__':
    names=sys.argv[1:] or ['baseline','budget','speed']
    r={}
    for n in names:
        r[n]={'baseline':baseline,'budget':budget,'speed':speed}[n]()
        dump(P('run-state.json'),r)
    if set(names)=={'baseline','budget','speed'}:call('timeline.py')
    if not all(v['pass_all']for v in r.values()):sys.exit(2)

