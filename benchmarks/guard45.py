"""Select equivalent drive cells from the global-route estimate before detailed routing."""
from collections import Counter,defaultdict
import re
import sys
from compare45 import ROOT,read,require,sha
sys.path.insert(0,str(ROOT/'native'))
from cap_feedback import cells,library

def reports(path):
    text=read(path)
    rows=re.findall(r'(?m)^\s*(\S+)\s+([\d.]+)\s+([\d.]+)\s+(-?[\d.]+)\s+\((MET|VIOLATED)\)',text)
    require(len(rows)==text.count('(MET)')+text.count('(VIOLATED)') and rows,'incomplete load report')
    return {pin:(float(lim),float(val)) for pin,lim,val,_,_ in rows if '/' in pin}

def input_caps(path):
    ans={}
    for block in read(path).split('\n  cell (')[1:]:
        name=block.split(')')[0]
        for piece in re.split(r'\n\s*pin \(',block)[1:]:
            pin=piece.split(')')[0]
            cap=re.search(r'\bcapacitance\s*:\s*([\d.]+)',piece)
            if cap: ans[name,pin]=float(cap[1])
    return ans

def select(d):
    src=d/'result'
    initial=reports(src/'loads.rpt')
    slew=reports(src/'transitions.rpt')
    require(len(initial)>20000 and len(slew)>20000,'need full GRT pin reports')
    mapped,_=cells(src/'grt.v')
    path=d/'input/cells.lib'
    lib=library(path)
    inputs=input_caps(path)
    changes={}
    reserves={}
    # Propagate positive input-capacitance increments to the drivers, using
    # actual connected pins. Sequential and fixed IO instances stay unchanged.
    for it in range(10):
        delta=defaultdict(float)
        for name,(old,new) in changes.items():
            for pin,net in mapped[name][1]:
                if (old,pin) in inputs:
                    delta[net]+=max(0,inputs[new,pin]-inputs[old,pin])
        updated=0
        for key,(limit,actual) in initial.items():
            name,pin=key.split('/')
            if name not in mapped or name.startswith('portbuf'): continue
            old,pins=mapped[name]
            cell=re.fullmatch(r'([A-Z0-9]+_X)(\d+)',old)
            if not cell or old.startswith(('DFF','SDFF','DLH','DLL')): continue
            net=dict(pins).get(pin)
            if not net: continue
            util=(actual+delta[net])/limit
            tlimit,t=slew.get(key,(1,0))
            burden=max(util,t/tlimit)
            if burden<0.48: continue
            width=int(cell[2])
            options=[s for s in [2,3,4,8,16,32] if s>width and cell[1]+str(s) in lib]
            if not options:
                if burden>0.70: reserves[key]=[old,round(burden,4)]
                continue
            strength=next((s for s in options if s>=width*burden/0.43),options[-1])
            new=cell[1]+str(strength)
            require(lib[old]==lib[new] and lib[old][pin][0]=='output' and lib[old][pin][1],
                    'unverified replacement '+old+' '+new)
            if name not in changes or strength>int(changes[name][1].split('_X')[1]):
                changes[name]=[old,new]
                updated+=1
        if not updated: break
    return dict(loads=len(initial),slew=len(slew),changes=changes,
                inputs={n:sha(src/n) for n in ('grt.v','loads.rpt','transitions.rpt')},
                by_type=Counter(a+'->'+b for a,b in changes.values()),
                no_stronger_cell=reserves,passes=it+1)

def reroute(plan):
    if not plan['changes']: return ''
    text="""start STRENGTH
set db [ord::get_db]
set block [ord::get_db_block]
proc strengthen {name old new} {
 global db block
 set i [$block findInst $name]
 if {[[$i getMaster] getName] ne $old} {error "unexpected cell $name"}
 if {![$i swapMaster [$db findMaster $new]]} {error "failed swap $name"}
 if {[get_property [get_cells $name] ref_name] ne $new} {error "STA mismatch $name"}
 puts "SWAP $name $old $new"
}
"""
    for name,(old,new) in sorted(plan['changes'].items()):
        require(re.fullmatch(r'[a-zA-Z0-9_]+',name),'unexpected instance name')
        text+=f'strengthen {name} {old} {new}\n'
    return text+"""detailed_placement
check_placement
set_global_routing_layer_adjustment metal2-metal3 0.3
set_global_routing_layer_adjustment metal4-metal10 0.15
start GRT
global_route -congestion_iterations 30 -allow_congestion -congestion_report_file congestion.rpt
estimate_parasitics -global_routing
sta grt
write_db guarded.odb
"""
