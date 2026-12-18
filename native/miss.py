from pathlib import Path as P
import re,json,collections
def annotation_audit(d):
    text=(d/'annotation.rpt').read_text().replace('\\','')
    count,partial=[int(v)for v in re.findall(r'Found (\d+) ',text)][:2]
    pins=[s.strip()for s in text.splitlines() if s.strip() and not s.startswith('Found ')]
    ver=(d/'final.v').read_text().replace('\\','')
    terms={};freq=collections.Counter()
    for kind,inst,body in re.findall(r'(?ms)^\s*(\w+)\s+(\S+)\s*\((.*?)\)\s*;',ver):
        if kind=='module':continue
        pmap={p:v.strip() for p,v in re.findall(r'\.(\w+)\s*\(([^)]*)\)',body)}
        terms[inst]=(kind,pmap)
        freq.update(pmap.values())
    top=set(re.findall(r'\b(?:input|output)\s+(?:\[[^]]+\]\s*)?(\w+)\s*;',ver))
    result=collections.Counter()
    miss=[]
    for pin in pins:
        inst,sep,p=pin.rpartition('/')
        if inst in terms:
            kind,ports=terms[inst];net=ports.get(p,'')
            if kind.startswith(('INV_','BUF_','CLKBUF_','DFF')) and p in ('Q','QN','Z','ZN') and not net:
                result['absent_output']+=1;continue
            if net and freq[net]==1 and net.split('[')[0] not in top:
                result['no_receiver']+=1;continue
        miss.append(pin)
    result.update(dict(raw=count,partial=partial,unresolved=len(miss)))
    obj=dict(**result,passed=(len(pins)==count and not miss and not partial),sample=miss[:6])
    (d/'annotation.json').write_text(json.dumps(obj,indent=2))
    return obj
