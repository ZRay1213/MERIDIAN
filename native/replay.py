from vm import *
import re
def audit(k):
    base=P(k);paths=base/'result'
    dst=base/'fresh';d=dst/'input'
    d.mkdir(parents=True,exist_ok=True)
    for f in ['final.odb','final.spef','post.saif']:
        if (paths/f).exists():shutil.copy2(paths/f,d/f)
    for f in ['cells.lib','clock.sdc']:shutil.copy2(base/'input'/f,d/f)
    shutil.copy2('audit.tcl',d/'run.tcl')
    run(dst)
    f=dst/'result';log=(f/'run.log').read_text()
    assert 'REPLAY_OK' in log
    metrics=json.loads((paths/'metrics.json').read_text())
    times={tag:float(re.search('worst slack '+m+r' (\S+)',log)[1])for m,tag in [('max','setup_ns'),('min','hold_ns')]}
    times['delta_ps']={k:round(1000*(v-metrics[k]),4) for k,v in times.items()}
    times['annotation']=[int(x)for x in re.findall(r'Found (\d+) ',(f/'annotation.rpt').read_text())][:2]
    if (f/'workload.rpt').exists():
        a=json.loads((paths/'activity.json').read_text())
        times['workload_mW']=float(re.search(r'(?m)^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',(f/'workload.rpt').read_text())[1])*1000
        times['workload_nJ']=times['workload_mW']*5*a['cycles']/1000
        times['activity']=(f/'activity.rpt').read_text()[:350]
    (f/'metrics.json').write_text(json.dumps(times,indent=2))
    print(times)
if __name__=='__main__':audit(sys.argv[1])
