"""Derive bit-exact linear FIR DAGs from coefficient digits, arrival preferences, and sharing."""
from collections import defaultdict
from hashlib import sha256
import json
import random
import fir

def _binary(c):
    return [(-1 if c<0 else 1,j) for j in range(abs(c).bit_length()) if abs(c)>>j&1]

def _pair(a,b):
    # An atom is (node, shift, sign). Factor out both common scale and global sign.
    if (a[1],a[0],a[2])>(b[1],b[0],b[2]):a,b=b,a
    u,m,s=a;v,n,t=b
    return (u,v,n-m,s*t),m,s

def _range(form):
    return [sum(min(-128*x,127*x) for x in form),sum(max(-128*x,127*x) for x in form)]

def generate(q,genes):
    length,coeff=fir._params(q)
    if len(genes)!=4 or any(type(v)!=int or not 0<=v<=255 for v in genes):
        raise ValueError("expected four integers in [0,255]")
    mix,share,arrival,seed=genes
    k=len(coeff)
    rng=random.Random(seed)
    nodes=[]
    terms=[]
    recodes=[]
    for i,c in enumerate(coeff):
        form=tuple(int(i==j) for j in range(k))
        nodes.append(dict(id=i,form=form,width=8,depth=0,arrival=arrival/24 if i==0 else 0,
                          source="pixel" if i==0 else f"d{i}",fresh=(i==0)))
        # The threshold is fixed per tap to make changes in mix monotone.
        signed=((i*137+73)%255)<mix
        digits=list(fir._digits(c)) if signed else _binary(c)
        recodes.append(digits)
        terms.extend((i,j,s) for s,j in digits)
    original=len(terms)
    width=max(8,1+(128*sum(1<<shift for _,shift,_ in terms)).bit_length())
    extracted=[]
    def make(key,role):
        u,v,j,sign=key
        a,b=nodes[u],nodes[v]
        form=tuple(x+sign*(y<<j) for x,y in zip(a['form'],b['form']))
        w=fir._width(form)
        assert w<=width
        idx=len(nodes)
        depth=1+max(a['depth'],b['depth'])
        time=max(a['arrival'],b['arrival'])+1+(w-8)/32
        nodes.append(dict(id=idx,form=form,op=key,width=w,depth=depth,arrival=time,
                          role=role,range=_range(form),fresh=bool(form[0])))
        return idx
    # Greedy extraction, including opposite-sign or shifted copies of a common pair.
    limit=(share*max(0,(original-1)//2)+254)//255
    while len(extracted)<limit:
        groups=defaultdict(list)
        for i,a in enumerate(terms):
            for j in range(i+1,len(terms)):
                key,offset,s=_pair(a,terms[j])
                groups[key].append((i,j,offset,s))
        choices=[]
        for key,events in groups.items():
            if len(events)<2:continue
            taken=set();hits=[]
            for i,j,off,s in events:
                if i in taken or j in taken:continue
                hits.append((i,j,off,s))
                taken.update((i,j))
            if len(hits)<2:continue
            u,v,j,sign=key
            late=max(nodes[u]['arrival'],nodes[v]['arrival'])
            cost=8*(len(hits)-1) - j*(1+seed/255) - .25*late + rng.random()*.8
            choices.append((cost,key,hits,taken))
        if not choices:break
        _,key,hits,taken=max(choices,key=lambda x:x[0])
        nid=make(key,'reuse')
        terms=[e for i,e in enumerate(terms) if i not in taken]
        terms.extend((nid,off,s) for _,_,off,s in hits)
        extracted.append(dict(node=nid,count=len(hits),scales=[s*(1<<off) for _,_,off,s in hits]))
    # Arrival-aware Huffman-style reduction, with a tunable shift-distance penalty.
    while len(terms)>1:
        useful=lambda t:nodes[t[0]]['arrival']
        jitter=(seed%64)/64
        ia=min(range(len(terms)),key=lambda i:useful(terms[i])+jitter*rng.random())
        a=terms.pop(ia)
        def partner(i):
            b=terms[i];u,v=a[0],b[0]
            gap=abs(a[1]-b[1])
            local=(abs(u-v) if u<k and v<k else k)/max(1,k)
            mode=seed//64
            penalty=(.04*gap,.2*local,.42*gap,.6*(u!=v)+.2*gap)[mode]
            return useful(b)+penalty+jitter*rng.random()
        ib=min(range(len(terms)),key=partner)
        b=terms.pop(ib)
        key,off,sign=_pair(a,b)
        nid=make(key,'reduce')
        terms.append((nid,off,sign))
    root=terms[0] if terms else None
    if root:
        u,shift,sign=root
        assert tuple(sign*(x<<shift) for x in nodes[u]['form'])==coeff
    else:assert not any(coeff)
    # Each internal node has an exact signed range. All operators receive wide pins.
    pw=max(1,(length-1).bit_length())
    out=['module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,',
         '               output reg out_valid,output reg signed [31:0] result);',
         f'  reg [{pw-1}:0] pos;']
    step=[]
    keep_count=0
    for node in nodes:
        i=node['id']
        if i<k:
            if i:
                out.append(f'  reg signed [7:0] d{i};')
                step.append(f"      d{i} <= "+('pixel' if i==1 else f'd{i-1}')+';')
            src=node['source']
        else:
            a,b,j,sign=node['op']
            src=f'n{i}'
            keep=node['role']=='reuse' or (seed//64==1 and node['depth']%2==0) or (seed//64==2 and node['depth']%2==1) or (seed//64==3) or (arrival>128 and nodes[a]['fresh']!=nodes[b]['fresh'])
            node['keep']=bool(keep)
            keep_count+=int(keep)
            out.append('  '+('(* keep *) ' if keep else '')+f"wire signed [{node['width']-1}:0] {src};")
            y=f'(w{b} <<< {j})' if j else f'w{b}'
            out.append(f"  assign {src} = w{a} {'+' if sign==1 else '-'} {y};")
        out.append(f'  wire signed [{width-1}:0] w{i} = {src};')
    final='2\'sd0' if not root else ("-" if root[2]<0 else "")+f'(w{u} <<< {shift})'
    out.extend([f'  wire signed [{fir._width(coeff)-1}:0] y = {final};',
        '  always @(posedge clk) begin',
        '    if (rst) begin pos<=0; out_valid<=0; end',
        '    else begin',
        f"      out_valid<=in_valid && (pos >= {pw}'d{k-1});",
        '      if (in_valid) begin',
        f"        if (pos=={pw}'d{length-1}) pos<=0;",
        "        else pos<=pos+1'b1;",
        '      end','    end','    if (in_valid) begin',*step,'      result<=y;',
        '    end','  end','endmodule',''])
    rtl='\n'.join(out)
    cert=dict(genes=list(genes),op='fir',taps=k,length=length,coefficients=list(coeff),digits=recodes,
              nodes=nodes,root=root,work_width=width,output_width=fir._width(coeff),original_terms=original,
              add_sub_count=len(nodes)-k,kept_nodes=keep_count,shared=extracted,
              saved_nodes=sum(t['count']-1 for t in extracted),depth=nodes[root[0]]['depth'] if root else 0,
              rtl_sha256=sha256(rtl.encode()).hexdigest())
    assert cert['add_sub_count']==max(0,original-1)-cert['saved_nodes']
    return rtl,cert
