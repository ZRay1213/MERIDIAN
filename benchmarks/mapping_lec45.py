"""ABC CEC on the complete, state-cut pre-ABC and sized physical input designs."""
from pathlib import Path
import argparse,re,shutil,subprocess as sp
from compare45 import ROOT,CORES,js,sha,require,save
from lec45 import cut

def render(src):
    ports=src['ports'];state=src['names'];cs=src['cells']
    require(set(state)=={k for k,c in cs.items() if c['type'].startswith('DFF')},'changed flop identities')
    v=['module meridian_soc(input wire clk, input wire rstn, input wire load, input wire [6:0] index, '
       'input wire [31:0] word, output wire trap, output wire done, output wire [31:0] result);']
    require({k:len(p['bits']) for k,p in ports.items()}==dict(clk=1,rstn=1,load=1,index=7,word=32,trap=1,done=1,result=32),'ports')
    used=set()
    xs=0
    def net(x):
        nonlocal xs
        if type(x)==int:
            used.add(x)
            return 'bit_'+str(x)
        require(x in ('1','0','x'),'unsupported literal')
        xs+=int(x=='x')
        return "1'b"+('0' if x=='x' else x)
    for name,p in ports.items():
        for i,b in enumerate(p['bits']):
            a=name if len(p['bits'])==1 else f'{name}[{i}]'
            y,x=(a,net(b)) if p['direction']=='output' else (net(b),a)
            v.append(f'assign {y} = {x};')
    for key,c in cs.items():
        typ=c['type']
        if typ=='$scopeinfo':continue
        pins={k:net(x) for k,(x,) in c['connections'].items()}
        if key in state:
            label,original=state[key]
            require(original==typ,'state cell changed')
            v.append(f'{typ} {label} ('+', '.join('.'+k+'('+x+')' for k,x in pins.items())+');')
        else:
            expr={'$_AND_':'{A}&{B}','$_OR_':'{A}|{B}','$_NOT_':'~{A}','$_XOR_':'{A}^{B}',
                  '$_MUX_':'{S}?{B}:{A}'}[typ]
            v.append(('assign {Y} = '+expr+';').format(**pins))
    v.insert(1,'\n'.join(f'wire bit_{i};' for i in sorted(used)))
    return '\n'.join(v+['endmodule','']),xs

def run(root,d):
    pre=root/'native45/input/top.v'
    src=js(d/'source.json')
    require(sha(d/'generic.json')==src['generic'] and sha(root/'flow/results/Abin/soc.sv')==src['rtl']
            and sha(root/'native45/input/cells.lib')==src['library'] and
            sha(pre)==sha(root/'native45/preflight/final.v'),'invalid source')
    v,xs=render(js(d/'generic.json'))
    (d/'generic.v').write_bytes(v.encode())
    ref,keys,n=cut(d/'generic.v','soc')
    mapped,k2,n2=cut(pre,'soc')
    require(keys==k2 and n==n2,'cut mismatch')
    shutil.copyfile(root/'native45/input/cells.lib',d/'cells.lib')
    results={}
    for label,design in [('reference',ref),('mapped',mapped)]:
        (d/(label+'.v')).write_bytes(design.encode())
        script=f"""read_liberty -ignore_miss_func -ignore_miss_dir cells.lib
read_verilog -sv {label}.v
hierarchy -check -top soc
proc
flatten
opt
check -assert
select -assert-none t:$*dff* t:$*latch* t:$mem*
techmap
opt
aigmap
write_aiger -symbols {label}.aig
"""
        (d/(label+'.ys')).write_bytes(script.encode())
        with (d/(label+'.log')).open('wb') as f:
            sp.run(['yosys','-s',label+'.ys'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
        aig=d/(label+'.aig')
        header=aig.open('rb').readline().split()
        require(header[0]==b'aig' and list(map(int,header[2:5]))==[n+42,0,len(keys)+34],'AIG ports')
        results[label]=sha(aig)
    with (d/'cec.log').open('wb') as f:
        sp.run(['yosys-abc','-s','-c','cec -T 300 reference.aig mapped.aig'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
    log=(d/'cec.log').read_text(errors='replace')
    print(root,log[-470:],flush=True)
    require('Networks are equivalent' in log and 'NOT EQUIVALENT' not in log,'CEC did not prove equivalence')
    save(d/'result.json',dict(source=src,mapped=sha(pre),aig=results,flops=n,cut_inputs=n+42,
          compared_bits=len(keys)+34,proved=True,x_constants_tied_low=xs,
          scope='After Yosys synth -noabc and dfflibmap to pre-layout sized input. Equal cut states, two-state logic.'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=CORES)
    p.add_argument('--experiment',default='ibex_compare')
    p.add_argument('--work',type=Path,required=True)
    a=p.parse_args()
    run(ROOT/'results'/a.experiment/a.core,a.work.resolve())
