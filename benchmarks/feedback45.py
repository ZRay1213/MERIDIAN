"""Choose a new RAM implementation and physical guardbands from measured violations."""
import argparse
import math
import re
import difflib
from pathlib import Path
from compare45 import ROOT,DEFAULT,CORES,read,sha,js,save,require
from run_ibex_compare import run_one

DEST=ROOT/'results/ibex_repair'

def plan(src=DEFAULT):
    evidence={}
    for name in CORES:
        d=src/name/'native45'
        checks=js(d/'checks.json')
        a=js(d/'activity-power.json')
        m=js(d/'antenna-markers.json')
        require(a['spef_sha256']==checks['exported_sha256']['final.spef'] and
                m['def_sha256']==checks['exported_sha256']['final.def'],'different baseline layouts')
        e=a['electrical']
        cap=e['max capacitance']
        worst=cap['worst']
        evidence[name]=dict(max_load_ratio=worst['actual']/worst['limit'] if worst else 0,
            cap=cap['post'],slew=e['max slew']['post'],new_cap=cap['new'],
            input_antenna=sum(' PIN ' in x.get('endpoints','') for x in m['markers']),
            ck=sha(d/'checks.json'),markers=sha(d/'antenna-markers.json'),activity=sha(d/'activity-power.json'))
    return choose(evidence)

def choose(evidence):
    # Both systems get the same treatment. Keep a 25% reserve and choose
    # the smallest power-of-two partition satisfying the linear load proxy.
    peak=max(x['max_load_ratio'] for x in evidence.values())
    n=1
    while peak/n>0.75 and n<8: n*=2
    bad=any(x['cap'] or x['slew'] for x in evidence.values())
    return dict(evidence=evidence,banks=n,depth=128//n,
        isolate_inputs=any(x['input_antenna'] for x in evidence.values()),
        wire_um=65 if bad else None,cap_margin_pct=50 if bad else 0,slew_margin_pct=32 if bad else 0)

def banked(s,n):
    if n==1: return s
    require(n in (2,4,8),'invalid partition')
    b=int(math.log2(n));w=7-b
    decl='reg [DATA_WIDTH-1:0] mem[0:127];'
    start='        if (rst && load) mem[index]'
    end='        end'
    rd='s_axi_rdata_reg <= mem[read_addr_valid[6:0]];'
    require(all(s.count(k)==1 for k in (decl,start,rd)),'RAM template changed')
    i=s.index(start); j=s.index(end,i)+len(end)
    require(s[i:j].count('mem[')==2,'unexpected write logic')
    arrays=[]; writes=[];reads=[]
    for k in range(n):
        name=f'mem_bank{k}'
        arrays.append(f'reg [DATA_WIDTH-1:0] {name}[0:{128//n-1}];')
        mask='[WORD_SIZE*i +: WORD_SIZE]'
        writes.append(f"""        if (rst && load && index[6:{w}]=={b}'d{k})
            {name}[index[{w-1}:0]]{mask} <= word{mask};
        else if (!rst && mem_wr_en && s_axi_wstrb[i] && write_addr_valid[6:{w}]=={b}'d{k})
            {name}[write_addr_valid[{w-1}:0]]{mask} <= s_axi_wdata{mask};""")
        reads.append(f"            {b}'d{k}: s_axi_rdata_reg <= {name}[read_addr_valid[{w-1}:0]];")
    text=s[:i]+'\n'.join(writes)+s[j:]
    return text.replace(decl,'\n'.join(arrays)).replace(rd,
        f'case (read_addr_valid[6:{w}])\n'+'\n'.join(reads)+'\n        endcase')

def generate(out,name):
    p=plan()
    before=DEFAULT/name
    r=out/name
    def transform(s):
        require(s==read(before/'flow/results/Abin/soc.sv'),'generated baseline changed')
        v=banked(s,p['banks'])
        save(r/'feedback.json',p)
        (r/'ram.diff').write_text(''.join(difflib.unified_diff(s.splitlines(True),v.splitlines(True),'baseline','candidate')))
        return v
    record=run_one(name,'mul8' if name=='picorv32' else 'ibex','logic',out,transform)
    for f in ('input.json','outputs.json','flow/results/Abin/images.hex','flow/results/Abin/commits.csv'):
        require(sha(before/f)==sha(r/f),'control mismatch '+f)
    require(js(before/'spec.json')['memory']==js(r/'spec.json')['memory'],'learned memory changed')
    save(r/'control.json',dict(equal=['workload','images','commits','outputs','memory'],banks=p['banks'],
                              cycles=record['mapping']['cycles']))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core',choices=CORES)
    parser.add_argument('--out',type=Path,default=DEST)
    args=parser.parse_args()
    generate(args.out.resolve(),args.core)
