"""Measure only the two matched MERIDIAN SoCs. Never fall back to an earlier layout."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT/'results/ibex_compare'
CORES = ('picorv32','ibex')
NAMES = ('PicoRV32','Ibex')
def require(ok,message):
    if not ok: raise ValueError(message)

def read(path):
    return path.read_text(encoding='utf-8',errors='replace') if path.exists() else ''

def js(path):
    return json.loads(path.read_bytes())

def save(path,record):
    tmp=path.with_suffix('.'+str(os.getpid())+'.tmp')
    tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    tmp.replace(path)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def last(s,pattern,cast=float):
    matches=re.findall(pattern,s,re.M)
    return cast(matches[-1]) if matches else None

def flow(r):
    return r/'native45/flow' if (r/'native45/flow/out/Abin.json').exists() else r/'flow'

def tie_netlist(r):
    v=read(flow(r)/'out/meridian_soc-Abin.sized.v')
    a=re.findall(r'^assign (\S+) = (\S+);',v,re.M)
    pins={a if not a.startswith('n[') else b:b if not a.startswith('n[') else a for a,b in a}
    ports={'clk','rstn','load','trap','done'}|{f'{k}[{i}]' for k,n in [('index',7),('word',32),('result',32)] for i in range(n)}
    require(len(a)==len(ports) and set(pins)==ports and len(set(pins.values()))==76
            and all(re.fullmatch(r'n\[\d+\]',sig) for sig in pins.values()),'constant, aliased or missing IO')
    if ".D(1'b0)" in v:
        require(v.count(".D(1'b0)")==1 and 'tie_lo' not in v,'unexpected tie pin')
        v=v.replace(".D(1'b0)",'.D(tie_lo)').replace('assign n[2] = clk;',
            'wire tie_lo;\nLOGIC0_X1 tie0 (.Z(tie_lo));\nassign n[2] = clk;')
    require("'" not in v,'unhandled literal on physical net')
    if (r/'feedback.json').exists() and js(r/'feedback.json')['isolate_inputs']:
        def isolate(m):
            idx,p=m.groups()
            cell='CLKBUF_X3' if p=='clk' else 'BUF_X4'
            return f'{cell} portbuf{idx} (.A({p}), .Z(n[{idx}]));'
        v,num=re.subn(r'^assign n\[(\d+)\] = (\S+);',isolate,v,flags=re.M)
        require(num==42,'missing primary input buffer')
    return v

def manifest(r):
    d=r/'native45'
    f=flow(r)
    rel=r/'flow/results/Abin'
    require(sha(rel/'soc.sv')==read(f/'out/meridian_soc-Abin.sha').strip(),'mapping RTL checksum')
    require(sha(rel/'batch.json')==sha(f/'results/Abin/batch.json'),'gate replay workload mismatch')
    require(tie_netlist(r)==read(d/'input/top.v'),'router received a different netlist')
    files=[r/'input.json',r/'spec.json',rel/'batch.json',rel/'images.hex',rel/'soc.sv',
           f/'out/Abin.json',f/'out/meridian_soc-Abin.sized.v',*sorted((d/'input').glob('*'))]
    if (r/'feedback.json').exists(): files.append(r/'feedback.json')
    hashes={p.relative_to(r).as_posix():sha(p) for p in files}
    lock=d/'manifest.json'
    if lock.exists(): require(hashes==js(lock),'inputs changed since route preparation')
    else: save(lock,hashes)
    return {k.split('/')[-1]:v for k,v in hashes.items() if k.startswith('native45/input/')}

def active_route(d):
    retry=d/'retry10'
    if not retry.exists(): return d
    m=js(retry/'resume.json')
    require(m['parent_manifest']==sha(d/'manifest.json') and m['parent_log']==sha(d/'result/run.log'),
            'resume provenance mismatch')
    require(m['inputs']['grt.odb']==sha(d/'result/grt.odb'),'wrong GRT database')
    if 'guard_sha256' in m:
        require(m['guard_sha256']==sha(retry/'guard.json'),'changed ECO evidence')
        for name,digest in js(retry/'guard.json')['inputs'].items():
            require(sha(d/'result'/name)==digest,'changed global-route evidence '+name)
    for key,value in m['inputs'].items():
        require(sha(retry/'input'/key)==value,'resume input changed')
        if key not in ('grt.odb','run.tcl'):
            require(sha(d/'input'/key)==value,'library or constraints changed')
    return retry

def replay(d,batch):
    log=read(d/'gate.log')
    if not log: return None
    got=re.findall(r'COMMIT (\d+) (\d+) (\S+)',log)
    expected=[(x['id'],x['cycles'],x['gold'] & 0xffffffff) for x in batch]
    try: ok=[(int(i),int(t),int(v,16)) for i,t,v in got]==expected
    except ValueError: ok=False
    return dict(commits=len(got),passed=ok and 'FATAL' not in log,cycles=sum(int(x[1]) for x in got))

def route_log(d):
    # A restored QEMU writes a new serial transcript. The exported guest log
    # already includes all iterations before the snapshot and is authoritative.
    exported=[x for x in d.glob('result*/run.log') if x.stat().st_size]
    require(len(exported)<=1,'ambiguous guest logs')
    if exported: return read(exported[0]),exported[0].relative_to(d).as_posix()
    live=sorted(d.glob('console-pos*.log'),key=lambda p:p.stat().st_mtime)
    first=read(d/'console.log')
    if not live: return first,'console.log'
    return first+'\n'+read(live[-1]),live[-1].name

def timing(s):
    data={k:last(s,pat+r' ([-+.\d]+)') for k,pat in [
        ('setup_ns','worst slack max'),('hold_ns','worst slack min'),
        ('setup_tns_ns','tns max'),('hold_tns_ns','tns min'),('area_um2','Design area')]}
    return data if all(x is not None for x in data.values()) else None

def progress(s):
    chunks=re.split(r'(?m)^MERIDIAN ([A-Z]+) \d+',s)
    phases=dict(zip(chunks[1::2],chunks[2::2]))
    drt=phases.get('DRT','')
    return dict(openroad=last(s,r'^OpenROAD (\S+)',str),stage=next(reversed(phases),None),
        die_um=last(s,r'Die BBox:.*\)\s*\(\s*([\d.]+)\s+([\d.]+)\s*\)',lambda a:list(map(float,a))),
        cts=timing(phases.get('CTS','')),grt=timing(phases.get('GRT','')),
        hold_endpoints_before_repair=last(s,r'Found (\d+) endpoints with hold violations',int),
        hold_buffers=last(s,r'Inserted (\d+) hold buffers',int),
        drt_violations=[int(n) for n in re.findall(r'Number of violations = (\d+)',drt)],
        drt_complete='Complete detail routing.' in drt,
        drt_last_line=drt.strip().splitlines()[-1] if drt.strip() else None,
        error=[x for x in s.splitlines() if '[ERROR ' in x or 'Error: ' in x or 'Killed process' in x][-2:])

def antenna_scope(parent,result):
    # Raw antenna counts alone are inconclusive when the LEFs do not carry
    # ratio limits and gate areas. The independent geometry deck must run.
    tech=read(parent/'input/tech.lef').upper()
    macro=read(parent/'input/macro.mod.lef').upper()
    counts=result['gds_drc']['errors']
    n=sum(v for k,v in counts.items() if k.endswith('_ANTENNA'))
    result['antenna_scope']=dict(tech_lef_antenna_keywords=tech.count('ANTENNA'),
        macro_lef_gate_area_entries=macro.count('ANTENNAGATEAREA'),
        independent_gds_antenna_markers=n,other_drc_markers=result['gds_drc']['total']-n)
    result['checks']['antenna']=n==0 and result['antenna_nets']==result['antenna_pins']==0
    result['physical_pass']=all(result['checks'].values())

def collect(r):
    d=r/'native45'
    p=manifest(r)
    src=r/'flow/results/Abin'
    batch=js(src/'batch.json')
    images=[int(x,16) for x in read(src/'images.hex').split()]
    require(images==[x for t in batch for x in t['words']], 'firmware images differ from replay')
    require(len(batch)==55 and all(t['id']==i and t['n']==t['muls']==len(t['a'])==len(t['b']) and
        sum(x*y for x,y in zip(t['a'],t['b']))==t['gold']==t['actual'] for i,t in enumerate(batch)),
        'workload or software oracle mismatch')
    rtl=re.findall(r'COMMIT (\d+) (\d+) (\S+)',read(src/'rtl.log'))
    require([(int(i),int(t),int(x,16)) for i,t,x in rtl]==[(i,x['cycles'],x['gold']&0xffffffff)
            for i,x in enumerate(batch)],'RTL commit evidence mismatch')
    by_op=collections.defaultdict(collections.Counter)
    for t in batch: by_op[t['op']].update(outputs=1,cycles=t['cycles'],muls=t['muls'],reads=t['reads'])
    m=js(flow(r)/'out/Abin.json')
    require(m['gateMatches']==len(batch) and m['cycles']==sum(x['cycles'] for x in batch),'mapped cycle mismatch')
    verify=d/'preflight'
    if (verify/'final.v').exists():
        require(sha(verify/'final.v')==p['top.v'],'wrong preflight netlist')
        require(sha(verify/'images.hex')==sha(src/'images.hex'),'wrong preflight firmware')
    formal=r/'proof/read_write_read/result.json'
    proof=js(formal) if formal.exists() else None
    if proof: require(proof['source_sha256']==sha(src/'soc.sv'),'stale fabric proof')
    check=d/'checks.json'
    current=active_route(d)
    parent=read(d/'console.log') or read(d/'result/run.log')
    physical=progress(parent)
    grt_limits=d/'result/grt.limits.rpt'
    if current!=d:
        old=physical['error']
        new,source=route_log(current)
        physical=progress(parent.split('MERIDIAN DRT')[0]+new)
        physical['log']=source
        physical.update(previous_attempt=old,resume_sha256=sha(current/'resume.json'))
        if 'MERIDIAN HANDOFF' in parent:
            physical.pop('previous_attempt')
            physical['grt_handoff']=True
            if 'MERIDIAN GRT' in new:
                limits=list(current.glob('result*/grt.limits.rpt'))
                require(len(limits)<=1,'ambiguous updated GRT report')
                grt_limits=limits[0] if limits else None
    physical['grt_limits']=read(grt_limits).count('VIOLATED') if grt_limits and grt_limits.is_file() else None
    physical['directory']=current.relative_to(r).as_posix()
    physical.update(top_sha256=p.pop('top.v'),preflight=replay(verify,batch),post_route=None)
    if check.exists():
        result=js(check)
        require(result['manifest_sha256']==sha(d/'manifest.json'),'stale physical evidence')
        require(result.get('resume_sha256')==physical.get('resume_sha256'),'wrong route attempt')
        evidence=d/result['directory']
        require(all(sha(evidence/k)==v for k,v in result['exported_sha256'].items()),'changed export')
        antenna_scope(d,result)
        if (d/'activity-power.json').is_file():
            activity=js(d/'activity-power.json')
            require(activity['netlist_sha256']==sha(evidence/'final.v') and
                    activity['spef_sha256']==sha(evidence/'final.spef') and activity['sta']==result['sta']
                    and activity['pin_saif_sha256']==sha(current/'pin_power/input/post.saif') and
                    activity['commits']==len(batch) and activity['cycles']==m['cycles'],'unmatched SAIF run')
            result['workload']=activity
        if (d/'antenna-markers.json').is_file():
            markers=js(d/'antenna-markers.json')
            require(markers['def_sha256']==sha(evidence/'final.def') and
                    markers['lyrdb_sha256']==sha(evidence/'final.lyrdb') and
                    markers['drc_total']==result['gds_drc']['total'],'marker report mismatch')
            result['marker_nets']=markers['markers_by_net']
        if (d/'spef-coverage.json').is_file():
            coverage=js(d/'spef-coverage.json')
            require(coverage['def_sha256']==sha(evidence/'final.def') and
                    coverage['spef_sha256']==sha(evidence/'final.spef') and
                    coverage['multi_pin']==result['def_routes']['multi_pin'] and
                    coverage['spef_nets']==result['spef_nets'],'SPEF comparison mismatch')
            result['spef_coverage']=coverage
            result['checks']['spef_names']=coverage['passed']
            result['physical_pass']=all(result['checks'].values())
        physical['post_route']=result
    spec=js(r/'spec.json')
    arch=dict(backend=spec['backend'],adapter_line=int(re.search(r'joint_link #\(\.LINE\((\d+)\)',read(src/'soc.sv'))[1]))
    return dict(core=r.name,architecture=arch,tasks=len({t['task'] for t in batch}),outputs=len(batch),
        rtl_matches=len(rtl),cycles=m['cycles'],by_operation=by_op,pre_layout=m,physical=physical,
        policy_proof=js(r/'proof/Abin/result.json'),fabric_bmc=proof),p

def compare(base):
    data={}
    common=None
    for name in CORES:
        r=base/name
        entry,files=collect(r)
        pair=(files,js(r/'input.json'),js(r/'outputs.json'),js(r/'spec.json')['memory'],
            [[t[k] for k in ('task','op','row','col','a','b','gold')] for t in js(r/'flow/results/Abin/batch.json')])
        if common is not None: require(common==pair,'unmatched workload, adapter inputs, shared model or PDK')
        common=pair
        data[name]=entry
    obj=dict(schema=2,workload_sha256=sha(base/'ibex/input.json'),memory=common[3],shared_route_inputs=common[0],
        withdrawn=['Ibex compatibility rewrite tied done and result to zero. Ignore its old PPA and placement.',
                   'The old 4-cycle SoC BMC has no live cycles. It provides no CPU safety proof.'],
        runs=data)
    if (base/'link-ablation.json').exists():
        ablation=js(base/'link-ablation.json')
        require(len(ablation)==4 and {(x['core'],x['line']) for x in ablation}==
                {(n,l) for n in CORES for l in (0,4)},'missing adapter combinations')
        for x in ablation:
            src=base/x['core']/'flow/results/Abin'
            require(x['passed'] and x['source']==sha(src/'soc.sv') and x['images']==sha(src/'images.hex')
                    and x['products_checked']==276 and x['commits']==55,'invalid adapter measurement')
        obj['adapter_ablation']=ablation
    save(base/'summary.json',obj)
    save(base/'ppa.json',{n:dict(pre_layout=e['pre_layout'],post_route=e['physical']['post_route']) for n,e in data.items()})
    save(base/'openroad-status.json',{n:e['physical'] for n,e in data.items()})
    markdown(base,data)
    for n,e in data.items():
        print(n,e['cycles'],e['physical']['stage'],e['physical']['preflight'],flush=True)
    return data

def markdown(base,data):
    lines=['# 两套整机的物理实现记录','',
           'Nangate45，5 ns，初始利用率 42%。空缺项表示没有该阶段的有效报告。时序裕量以 ns 计。','',
           '| 检查项目 | PicoRV32 | Ibex |','|---|---:|---:|']
    def show(x):
        if x is None: return '待测'
        if isinstance(x,bool): return '通过' if x else '未通过'
        if isinstance(x,float): return f'{x:.6f}'.rstrip('0').rstrip('.')
        if isinstance(x,list): return ' → '.join(map(str,x)) or '待测'
        return str(x)
    def row(name,*keys):
        vals=[]
        for core in CORES:
            value=data[core]['physical']
            for k in keys: value=(value or {}).get(k)
            vals.append(show(value))
        lines.append('| '+' | '.join([name,*vals])+' |')
    row('已进入阶段','stage')
    row('布线前门级回放','preflight','passed')
    for title,key in [('时钟树综合后','cts'),('全局布线后','grt')]:
        row(title+'建立裕量',key,'setup_ns')
        row(title+'保持裕量',key,'hold_ns')
        row(title+'面积 µm²',key,'area_um2')
    row('全局布线后电气约束违规','grt_limits')
    row('详细布线各轮违规数','drt_violations')
    for label,path in [
        ('详细布线检查','checks.detailed_route'),('未布线多端网络','def_routes.missing'),
        ('线长 µm','metal_um'),('过孔','vias'),('提取网络','rcx.nets'),
        ('电阻段','rcx.rsegs'),('电容','rcx.caps'),('耦合电容','rcx.coupling_caps'),
        ('SPEF 网络','spef_nets'),('逐名匹配的多端网络','spef_coverage.matched'),
        ('未解释的寄生缺失','annotation.unresolved'),
        ('部分标注','annotation.partial'),('回读后建立裕量','sta.setup_ns'),
        ('回读后保持裕量','sta.hold_ns'),('建立 TNS','sta.setup_tns_ns'),('保持 TNS','sta.hold_tns_ns'),
        ('电气约束违规','limit_violations'),('最大电容超限','workload.electrical.max capacitance.post'),
        ('转换时间超限','workload.electrical.max slew.post'),('OpenROAD 天线违规网络（LEF 缺少规则）','antenna_nets'),
        ('KLayout 天线标记','antenna_scope.independent_gds_antenna_markers'),
        ('KLayout 其余规则标记','antenna_scope.other_drc_markers'),
        ('电源连通','connected_supplies'),('GDS 规则违规','gds_drc.total'),
        ('LVS 断路','lvs.opens'),('LVS 短路','lvs.shorts'),('LVS 缺失端子','lvs.missing'),
        ('分层 LVS','lvs.passed'),('CDL 与布线后网表相符','cdl_vs_verilog.passed'),
        ('布线后门级回放','gate.passed'),('布线后单元面积 µm²','sta.area_um2'),
        ('无向量功耗估计 mW','vectorless_mW'),('活动标注引脚','workload.mapped'),
        ('工作负载功耗 mW','workload.total_mW'),('工作负载能耗 nJ','workload.energy_nJ'),
        ('全部物理检查','physical_pass')]:
        row(label,'post_route',*path.split('.'))
    lines.extend(['','全局布线使用估计寄生。回读时序使用详细布线后由 OpenRCX 提取的 SPEF。'
                  '工作负载功耗使用最终网表上全部 55 条输出产生的活动数据，以单独的 OpenROAD 进程重新加载数据库、SPEF 和 SAIF。',''])
    for n,title in zip(CORES,NAMES):
        p=data[n]['physical']
        current=p['directory']
        logfile=p.get('log','console.log')
        lines.extend(['## '+title,'',f'[OpenROAD 日志]({n}/{current}/{logfile}) · [输入指纹]({n}/native45/manifest.json)',''])
        if 'previous_attempt' in p:
            lines.extend([f'[初次失败]({n}/native45/result/run.log) · [恢复脚本]({n}/{current}/input/run.tcl) · [恢复指纹]({n}/{current}/resume.json)',''])
        if p['post_route']:
            lines.extend([f'[物理检查明细]({n}/native45/checks.json)',''])
            e=p['post_route']
            target=n+'/native45/'+e['directory']
            lines.extend([f'[建立时序]({target}/post.setup.rpt) · [保持时序]({target}/post.hold.rpt) · '
                          f'[电气约束]({target}/post.limits.rpt) · [规则检查]({target}/final.drc.json) · '
                          f'[分层 LVS]({target}/lvs.json) · [门级回放]({target}/gate.log)',''])
            if e.get('workload'):
                lines.extend([f'[活动功耗]({n}/native45/activity-power.json) · '
                              f'[独立回读]({n}/{current}/pin_power/result/run.log)',''])
            if 'marker_nets' in e:
                nets='，'.join(f'{k} 有 {v} 个标记' for k,v in e['marker_nets'].items())
                lines.extend([f'[天线标记定位]({n}/native45/antenna-markers.json)  {nets}',''])
            if 'spef_coverage' in e:
                lines.extend([f'[寄生参数覆盖]({n}/native45/spef-coverage.json)',''])
            if (base/n/'native45/archive.json').is_file():
                archive=ROOT/js(base/n/'native45/archive.json')['path']
                archive_url=Path(os.path.relpath(archive,base)).as_posix()
                lines.extend([f'[版图、SPEF 和网表归档]({archive_url}) · '
                              f'[逐文件校验值]({n}/native45/archive.json)',''])
        elif p['error']:
            lines.extend(['工具报错 '+p['error'][-1],''])
        elif p['drt_last_line']:
            lines.extend(['详细布线日志末行 '+p['drt_last_line'],''])
    (base/'physical.md').write_text('\n'.join(lines),encoding='utf-8')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=DEFAULT)
    compare(ap.parse_args().out.resolve())
