from diagnose import *
def bmc(root,rtl,monitor,blind=False):
    d=root/'bmc'/(rtl+'-'+monitor);d.mkdir(parents=True,exist_ok=True)
    sources=root/'flow/results'
    link=sources/rtl/'link.sv';a=sources/monitor/'observer.sv'
    src=a.read_text()
    assert 'P_READ:' in src
    src=src[:src.index(' always @(posedge clk)if(compare)')]+' always @* if(compare) begin\n   P_READ: assert(!error);\n end\nendmodule\n'
    put(d/'monitor.sv',src)
    shutil.copyfile(link,d/'link.sv');shutil.copyfile(BASE/'ip/properties.sv',d/'properties.sv')
    put(d/'build.ys','read_verilog -formal -sv link.sv monitor.sv properties.sv\nprep -top traffic -flatten\nasync2sync\ndffunmap\nwrite_smt2 -wires check.smt2\nchformal -assert -remove\nwrite_smt2 -wires cover.smt2\n')
    cmd(d,'build',['yosys','-q','build.ys'])
    args=['yosys-smtbmc','-s','bitwuzla','--presat','--noprogress','-t','21']
    log=cmd(d,'safety',args+['--dump-vcd','failure.vcd','check.smt2'],(0,1))
    cov=cmd(d,'reach',args+['-c','--dump-vcd','reach%.vcd','cover.smt2'])
    assert 'Status: PASSED' in cov and 'C_WARM' in cov and 'C_NEIGHBOUR' in cov
    good='Status: PASSED' in log
    if not blind:assert good==(rtl[0]==monitor[0])
    result={'rtl':rtl,'monitor':monitor,'depth':21,'status':'BOUNDED' if good else 'CEX','link':sha(link),'checks':sha(a),'word':'','x':'','mask':'','first':'','second':'','observed':'','expected':''}
    if good:assert 'Status: PASSED' in log,log[-850:]
    else:
        assert 'Status: FAILED' in log and re.findall(r'Assert failed in traffic: (\S+)',log)==['prop.P_READ'],log[-900:]
        def val(k):return int(re.search(r'Value for anyconst traffic\.'+k+r' .*?: (\d+)',log)[1])
        w,x,m=val('initial_word'),val('x'),val('mask')
        assert val('warm') and m<15
        q=dict(image=raw(w),events=[[45,0,0],[45,m,(x*5&255)*0x1010101],[45,0,0],[45,0,0]])
        if blind:
            dump(d/'witness.json',q)
            return q
        answers=[]
        for k in [rtl,monitor]:
            model=Target(BASE/'oracles'/(k[0]+'.py'))
            answers.append(model.ask([q])[0]);model.close()
        assert answers[0]!=answers[1]
        j=next(j for j in range(3) if answers[0][j]!=answers[1][j])
        result.update(word=f'{w:08X}',x=x,mask=f'{m:04b}',first=f'{answers[0][1]:08X}',second=f'{answers[0][2]:08X}',observed=f'{answers[0][j]:08X}',expected=f'{answers[1][j]:08X}')
        dump(d/'oracle.json',dict(query=q,answers=answers))
        # Replay the exact solver payload on the original RTL + simulation monitor.
        replay=d/'replay';replay.mkdir(exist_ok=True)
        lines=[f'{i} 16 {w if i==45 else 0:08x}' for i in range(128)]+[f'{i} {m0} {v:08x}' for i,m0,v in q['events']]
        put(replay/'stream.txt','\n'.join(lines)+'\n')
        cmd(replay,'build',['iverilog','-g2012','-s','stream','-o','cpu.vvp',link,a,BASE/'ip/actions.sv'])
        res=cmd(replay,'simulation',['vvp','cpu.vvp'])
        tx=[z.split() for z in res.splitlines()if z.startswith('R ')]
        assert len(tx)==3 and [int(z[3],16) for z in tx]==answers[0] and [int(z[4],16) for z in tx]==answers[1]
        assert int(tx[j][7])==1
    print(rtl,monitor,result['status'],flush=True)
    dump(d/'result.json',result)
    return result
def proofs(root):
    keys=js(root/'flow/keys.json')
    data=[]
    for x,y in [*[(k,k) for k in keys],*it.permutations(['Abin','Bbin','Cbin'],2)]:
        data.append(bmc(root,x,y))
        rows(root/'checks.csv',data)
    return data
if __name__=='__main__':proofs(P(sys.argv[1]).resolve())
