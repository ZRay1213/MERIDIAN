from kdb import *
from devices import lib
import hashlib,subprocess as sp, time
from lvs import lvs
from gate import mul,soc,BASE
def keyval(expr,s,default=None):
    a=re.findall(expr,s)
    return a[-1] if a else default
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def logical(d):
    cd=(d/'final.cdl').read_text().replace('\n+',' ').replace('\\','')
    ver=(d/'final.v').read_text().replace('\\','')
    # CDL names an output net by the port, Verilog may name its driving wire.
    # Accept only a one-to-one internal wire -> declared output bit assignment.
    ids=r'[a-zA-Z_]\w*(?:\[\d+\])?'
    def nets(kind):
        result=set()
        for hi,lo,name in re.findall(r'(?m)^\s*'+kind+r'\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;',ver):
            if hi:
                result.update(f'{name}[{i}]' for i in range(min(int(lo),int(hi)),max(int(lo),int(hi))+1))
            else:result.add(name)
        return result
    assigns=re.findall(r'(?m)^\s*assign\s+([^;]+);',ver)
    aliases={};invalid=[];raw=set()
    if assigns:
        internal=nets('wire')
        outputs=nets('output')
        for expr in assigns:
            m=re.fullmatch(r'('+ids+r')\s*=\s*('+ids+r')',expr.strip().replace(' [','['))
            if not m:invalid.append(expr);continue
            port,wire=m.groups()
            if (port not in outputs or wire not in internal or wire in outputs or
                    wire in aliases or port in aliases.values()):
                invalid.append(expr);continue
            aliases[wire]=port
    library=lib()
    refs={}
    for row in cd.splitlines():
        if row.startswith('X'):
            k,*nets,n=row[1:].split()
            refs[k]=n,dict(zip(library[n][0],nets))
    got={};absent=[];mismatch=[]
    for n,k,body in re.findall(r'(?ms)^\s*(\w+)\s+(\S+)\s*\((.*?)\)\s*;',ver):
        if n.startswith('FILLCELL_')or n=='module':continue
        if k not in refs:absent.append(k);continue
        pins={p:v.strip().replace(' [','[')for p,v in re.findall(r'\.(\w+)\s*\(([^)]*)\)',body)}
        got[k]=n,pins
        cn,cnets=refs[k]
        if n!=cn or any(v and cnets.get(pin)!=v for pin,v in pins.items()):raw.add(k)
        if n!=cn or any(v and cnets.get(pin)!=aliases.get(v,v) for pin,v in pins.items()):mismatch.append([k,n,pins,cn,cnets])
        if any(pin not in pins and v not in ('VDD','VSS') and not v.startswith('_unconnected') and 'no_connect' not in v and 'NC' not in v for pin,v in cnets.items()):
            mismatch.append([k,n,pins,cn,cnets])
    absent+=sorted(set(refs)-set(got))
    out=dict(compared=len(got),cdl=len(refs),missing=len(absent),mismatches=len(mismatch),examples=[absent[:3],mismatch[:3]],passed=not absent and not mismatch and len(refs)>0)
    if assigns:
        out.update(raw_name_differences=len(raw),alias_map=aliases,invalid_assignments=invalid)
        out['passed']=out['passed'] and not invalid
    (d/'cdl_v.json').write_text(json.dumps(out,indent=2));print(str(out)[:420],flush=True)
    return out['passed']
def report(k):
    d=P(k)/'result';read=lambda n:(d/n).read_text()
    run=(read('parent.log').split('MERIDIAN FILL')[0] if (d/'parent.log').exists() else '')+read('run.log')
    tag=k.removesuffix('-eco')
    from miss import annotation_audit
    coverage=annotation_audit(d)
    assert 'MERIDIAN DONE' in run and 'OPTIONAL FAILED' not in run
    rc=read('final.spef');deftext=read('final.def')
    post=run.split('MERIDIAN STA')[-1]
    lvs_info=json.loads(read('lvs.json'))
    drc=json.loads(read('final.drc.json'))
    annot=[int(x)for x in re.findall(r'Found (\d+) ',read('annotation.rpt'))][:2]
    logg=read('gate.log' if tag in ('full','cost') else 'pairs.log') if tag!='ctrl' else ''
    area=float(keyval(r'Design area (\S+) um',post))
    scale=int(keyval('DISTANCE MICRONS (\\d+)',deftext))
    die=keyval(r'DIEAREA \( \d+ \d+ \) \( (\d+) (\d+) \)',deftext)
    ns={x:float(keyval('worst slack '+mode+r' (\S+)',post))for x,mode in [('setup_ns','max'),('hold_ns','min')]}
    ann=keyval(r'Extract (\d+) nets, (\d+) rsegs, (\d+) caps, (\d+) ccs',run)
    assert ann and all(int(a)>0 for a in ann[:3])
    res=dict(name=k,period_ns=float(keyval(r'-period (\S+)',(P(k)/'input/clock.sdc').read_text())),
       pre_um2=float(keyval(r'Total instances area:\s+(\S+)',run)),placed_um2=area,die_um=[int(v)/scale for v in die],
       instances=lvs_info['signal_instances'],metal_um=int(keyval(r'Total wire length = (\d+) um',run)),
       vias=int(keyval(r'Total number of vias = (\d+)',run)),drc_iters=list(map(int,re.findall(r'Number of violations = (\d+)',run))),
       drt_bytes=(d/'route.drc').stat().st_size,drc=drc['total'],antenna=int(keyval(r'Found (\d+) net violations\.',run)),
       power_grid=all('All shapes on net '+net+' are connected.'in run for net in ('VDD','VSS')),
       spef_nets=rc.count('\n*D_NET '),rcx=list(map(int,ann)),annotation=annot,coverage=coverage,**ns,
       tns_ns=[float(keyval('tns '+m+r' (\S+)',post))for m in ['max','min']],
       limit_violations=read('post.limits.rpt').count('VIOLATED'),
       vectorless_mW=1000*float(keyval(r'(?m)^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',read('power.rpt'))),
       lvs=lvs_info['passed'],terms=lvs_info['terminals'],mos=lvs_info['mos'],nets=lvs_info['probed_nets'],
       cdl_v=logical(d),gate_cases=logg.count('COMMIT ')if tag in ('full','cost') else (65536 if 'PASS all' in logg else 0))
    res['physical_pass']=bool(res['power_grid'] and res['drc_iters'][-1]==res['drt_bytes']==res['drc']==res['antenna']==res['limit_violations']==0 and coverage['passed']and res['spef_nets']>0 and min(ns.values())>=0 and res['tns_ns']==[0,0]and res['cdl_v'] and res['lvs'])
    (d/'metrics.json').write_text(json.dumps(res,indent=2));print(res,flush=True)
    return res
def check(k,stream=True):
    tag=k.removesuffix('-eco')
    d=P(k)/'result'
    if stream:
        with open(P(k)/'drc.log','w') as f:sp.check_call([sys.executable,str(BASE/'stream.py'),str(d),'final.def','--drc'],stdout=f,stderr=sp.STDOUT)
    lvs(d)
    if tag in ('parallel','serial','balanced'):mul(k,'final.v')
    if tag in ('full','cost'):soc(d,P('rebuild' if tag=='cost' else '../unified-mixed'))
    return report(k)
if __name__=='__main__':
    if sys.argv[-1]=='metrics':report(sys.argv[1])
    else:check(sys.argv[1])

