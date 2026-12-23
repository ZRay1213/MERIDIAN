"""Build a paired route report from verified runs. No rerouting, library changes or relaxed tests."""
import argparse
import re
import time

from compare45 import ROOT, DEFAULT, CORES, NAMES, compare, js, read, require, sha
from verify45 import verify

CANDIDATE=ROOT/'results/ibex_repair'
REPORT=ROOT/'docs/ibex-physical-feedback.md'

def crosscheck(before,after):
    for field in ('workload_sha256','memory'):
        require(before[field]==after[field],'unmatched '+field)
    for key,val in before['shared_route_inputs'].items():
        if key not in ('run.tcl','clock.sdc'):
            require(after['shared_route_inputs'][key]==val,'changed physical input '+key)
    for core in CORES:
        src=DEFAULT/core
        dst=CANDIDATE/core
        constraints=[]
        for root,measurement in [(src,before),(dst,after)]:
            path=root/'native45/input/clock.sdc'
            require(sha(path)==measurement['shared_route_inputs']['clock.sdc'],'SDC fingerprint mismatch')
            constraints.append(path.read_bytes().replace(b'\r\n',b'\n'))
        require(constraints[0]==constraints[1],'timing constraints differ')
        for field in ('cycles','architecture','by_operation','tasks','outputs'):
            require(before['runs'][core][field]==after['runs'][core][field],core+' changed '+field)
        for f in ('input.json','outputs.json','flow/results/Abin/images.hex','flow/results/Abin/commits.csv'):
            require(sha(src/f)==sha(dst/f),'different '+f)
        p=js(dst/'feedback.json')
        require(p==js(CANDIDATE/CORES[0]/'feedback.json'),'different feedback rules')
        for key,name in [('ck','checks'),('markers','antenna-markers'),('activity','activity-power')]:
            require(p['evidence'][core][key]==sha(src/'native45'/(name+'.json')),'changed feedback '+name)
        for test in ('read_write_read','bank_isolation'):
            proof=js(dst/'proof'/test/'result.json')
            require(proof['passed'] and proof['source_sha256']==sha(dst/'flow/results/Abin/soc.sv'),
                    core+' proof provenance '+test)
    return p

def result(core,entry,base):
    d=base/core/'native45'
    log=read(d/'result/run.log')
    phys=entry['physical']
    post=phys['post_route']
    g=phys.get('grt') or {}
    finished=post and all(k in post for k in ('workload','spef_coverage','marker_nets')) and (d/'archive.json').is_file()
    if not finished: post={}
    sta=post.get('sta',{})
    workload=post.get('workload',{})
    ant=post.get('antenna_scope',{})
    limits=workload.get('electrical',{})
    lvs=post.get('lvs',{})
    gate=post.get('gate',{})
    coverage=post.get('spef_coverage',{})
    buffers=re.findall(r'RSZ-0038\] Inserted (\d+) buffers in',log)
    swaps=d/'retry10/guard.json'
    return dict(core=core,cycles=entry['cycles'],stage=phys['stage'],complete=bool(finished),
        mapped=entry['pre_layout']['area'],buffers=sum(map(int,buffers)) if buffers else None,
        anchors=len(re.findall(r'(?m)^ANCHOR ',log)),swaps=len(js(swaps)['changes']) if swaps.exists() else 0,
        grt_area=g.get('area_um2'),grt_setup=g.get('setup_ns'),grt_hold=g.get('hold_ns'),
        grt_limits=phys['grt_limits'],drc=(post.get('drt_violations') or [None])[-1],
        setup=sta.get('setup_ns'),hold=sta.get('hold_ns'),setup_tns=sta.get('setup_tns_ns'),
        hold_tns=sta.get('hold_tns_ns'),cap=limits.get('max capacitance',{}).get('post'),
        slew=limits.get('max slew',{}).get('post'),newcap=limits.get('max capacitance',{}).get('new'),
        antenna=ant.get('independent_gds_antenna_markers'),other=ant.get('other_drc_markers'),
        spef=coverage.get('matched'),unmatched=coverage.get('missing'),lvs=lvs.get('passed'),
        opens=lvs.get('opens'),shorts=lvs.get('shorts'),grid=post.get('connected_supplies'),
        gate=gate.get('commits'),replay=gate.get('passed'),wire=post.get('metal_um'),vias=post.get('vias'),
        area=sta.get('area_um2'),saif=workload.get('mapped'),power=workload.get('total_mW'),
        energy=workload.get('energy_nJ'),passed=post.get('physical_pass'),
        failed=[k for k,v in post.get('checks',{}).items() if not v],markers=post.get('marker_nets'),
        worst=limits.get('max capacitance',{}).get('worst'),worst_slew=limits.get('max slew',{}).get('worst'))

def fmt(value):
    if value is None: return '待核验'
    if isinstance(value,bool): return '通过' if value else '未通过'
    if isinstance(value,int): return f'{value:,}'
    if isinstance(value,float): return f'{value:,.6f}'.rstrip('0').rstrip('.')
    return str(value)

def delta(x,y):
    return f'{(y/x-1)*100:+.2f}%'

def build():
    compare(CANDIDATE)
    before=js(DEFAULT/'summary.json')
    after=js(CANDIDATE/'summary.json')
    policy=crosscheck(before,after)
    metrics=[]
    for core in CORES:
        for source,base in [(before,DEFAULT),(after,CANDIDATE)]:
            x=result(core,source['runs'][core],base)
            if x['complete']:
                verify(core,source,base)
            metrics.append(x)
    pairs=[metrics[:2],metrics[2:]]
    lines=['# Meridian 的物理反馈实验','']
    for name,(a,b) in zip(NAMES,pairs):
        if not b['complete']:
            lines.append(f"**{name} 尚未完成复核。** OpenROAD 已到 {b['stage']} 阶段。下表只列已取得的阶段结果。")
        else:
            state='通过本轮全部检查' if b['passed'] else '仍有未通过项'
            lines.append(f"**{name} {state}。** KLayout 天线标记 {a['antenna']} → {b['antenna']}，"
                         f"电容超限 {a['cap']} → {b['cap']}，转换时间超限 {a['slew']} → {b['slew']}。"
                         f"单元面积变化 {delta(a['area'],b['area'])}，活动功耗变化 {delta(a['power'],b['power'])}，"
                         f"执行能耗变化 {delta(a['energy'],b['energy'])}。")
            if b['failed']: lines.append('未通过的检查为 '+'、'.join(b['failed'])+'。')
            if b['markers']: lines.append('天线标记定位到 '+'、'.join(f'{k}（{v} 个）' for k,v in b['markers'].items())+'。')
            for k,title,unit in [('worst','最大电容','fF'),('worst_slew','转换时间','ns')]:
                w=b[k]
                if w: lines.append(f"{title}最差引脚为 {w['pin']}，记录 {w['actual']} {unit}，上限 {w['limit']} {unit}。")
        lines.append('')
    lines.extend(['## 固定条件与反馈动作','',
        '两套单核系统共享 MachSuite 算术投影的 8 项任务、55 个输出、276 次有符号乘法和相同存储语义。'
        '每颗核修复前后的程序镜像、提交记录和输出逐字节一致。PicoRV32 使用 PCPI 的 8 位乘法器和四字缓存行，'
        'Ibex 使用自身乘法器，适配器关闭缓存。比较的是两套系统配置。','',
        f"两颗核共同采用从原始报告选择的 {policy['banks']} 个逻辑分区，每区 {policy['depth']} 个 32 位字，合计 512 B。"
        '地址高位选区，低位索引行，保留原有按字节更新语义。每套系统在全部 42 个输入附近固定隔离缓冲，'
        f"布线前修复使用 {policy['wire_um']} µm 的目标线长、电容余量 {policy['cap_margin_pct']}% 和转换时间余量 {policy['slew_margin_pct']}%。"
        '这些是优化参数。提取后时序和电气检查继续使用原始库和 5 ns 时钟约束。','',
        '首轮全局布线后，Ibex 的 g13872/ZN 同时超限。估计电容 46.273186 fF，库上限 25.558500 fF，'
        '估计转换时间 0.219252 ns，库上限 0.198535 ns。反馈程序核对单元输出逻辑，将 OAI211_X1 换为 OAI211_X4。'
        '下表的反馈版全局布线指标来自驱动增强后的重新布线。','',
        '## 测量表','','| 指标 | PicoRV32 原版 | PicoRV32 反馈版 | Ibex 原版 | Ibex 反馈版 |',
        '|---|---:|---:|---:|---:|'])
    labels=[
        ('cycles','执行周期'),('mapped','布局前映射面积 µm²'),('anchors','就近固定的输入缓冲器'),
        ('buffers','设计修复时插入的缓冲器'),('swaps','全局布线后选择的驱动替换'),
        ('grt_area','全局布线后的单元面积 µm²'),('grt_setup','全局布线估计建立裕量 ns'),
        ('grt_hold','全局布线估计保持裕量 ns'),('grt_limits','全局布线电气超限项'),
        ('drc','详细布线器终轮违规'),('wire','总线长 µm'),('vias','过孔数'),
        ('spef','按名匹配 SPEF 的多端网络'),('unmatched','未匹配多端网络'),
        ('setup','提取后建立裕量 ns'),('hold','提取后保持裕量 ns'),('setup_tns','建立 TNS ns'),('hold_tns','保持 TNS ns'),
        ('cap','提取后电容超限引脚'),('newcap','其中全局布线未报的引脚'),('slew','提取后转换时间超限引脚'),
        ('antenna','KLayout 天线标记'),('other','KLayout 其他规则标记'),('grid','电源连通'),
        ('lvs','分层 LVS'),('opens','断路'),('shorts','短路'),('gate','最终门级提交数'),('replay','最终门级回放'),
        ('area','最终单元面积 µm²'),('saif','SAIF 活动标注引脚'),('power','执行功耗估计 mW'),
        ('energy','执行能耗估计 nJ'),('passed','完整物理验收')]
    for key,label in labels:
        lines.append('| '+label+' | '+' | '.join(fmt(x[key]) for x in metrics)+' |')
    lines.extend(['','## 如何解释结果','',
        '原版 PicoRV32 的 277 个电容超限引脚中，223 个未被全局布线估计检出。Ibex 的对应数字为 316 和 210。'
        '两套原版的详细布线器都曾报告零违规，独立 GDS 检查仍发现天线标记。Nangate45 的当前 LEF 缺少天线比值和门面积定义，'
        '此处采用 KLayout 的 GDS 规则检查结果。','',
        '分区方案按最大负载比和 25% 储备启发式选择。一次实验同时改变了 RAM、输入缓冲、时钟树和驱动策略，'
        '无法单独归因于分区。映射面积记录在插入输入隔离缓冲之前，最终面积指标准单元面积，不代表裸片面积。','',
        '寄生参数由 OpenRCX 从详细布线提取。功耗使用最终网表的引脚级 SAIF 和提取后的 SPEF，'
        '执行能耗按功耗乘以时钟周期和执行周期数计算，排除每轮加载镜像的 128 拍。'
        'LVS 核对 GDS 分层连通、单元和 CDL，并交叉检查最终 Verilog。结果仅覆盖本实验的库、工艺规则和时序条件，'
        '不能推导其他工艺角、全芯片逻辑等价或量产签核。','',
        '## 证据','',
        '[原版结果](../results/ibex_compare/physical.md) · [反馈版结果](../results/ibex_repair/physical.md) · '
        '[反馈策略](../benchmarks/feedback45.py) · [驱动选择](../benchmarks/guard45.py)',''])
    for core,name in zip(CORES,NAMES):
        path='../results/ibex_repair/'+core
        lines.append(f'[{name} 的 RAM 差异]({path}/ram.diff) · [反馈输入]({path}/feedback.json) · '
                     f'[跨分区形式验证]({path}/proof/bank_isolation/result.json) · [驱动替换记录]({path}/native45/retry10/guard.json)')
        lines.append('')
    REPORT.write_bytes(('\n'.join(lines)+'\n').encode())
    return all(b['complete'] for _,b in pairs)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--watch',action='store_true',help='After initial report, wait for finish45 archives and refresh')
    args=p.parse_args()
    done=build()
    if args.watch and not done:
        deadline=time.monotonic()+24*3600
        seen=set()
        while not done and time.monotonic()<deadline:
            time.sleep(120)
            ready={n for n in CORES if (CANDIDATE/n/'native45/archive.json').exists()}
            if ready-seen:
                done=build()
                seen=ready
        require(done,'archives incomplete after 24h')
