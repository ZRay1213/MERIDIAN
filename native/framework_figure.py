from pathlib import Path

W,H=1800,1120
out=Path("../../../outputs")
repo=Path("../../MERIDIAN/docs")
out.mkdir(parents=True,exist_ok=True)
repo.mkdir(parents=True,exist_ok=True)
C={
"ink":"#16324A","muted":"#5D7180","rule":"#C7D4DA","bg":"#FBFCFA",
"agentFill":"#F1ECF8","agentStroke":"#7251A2",
"artifactFill":"#EAF2F8","artifactStroke":"#3A72A5",
"verifyFill":"#EAF4EE","verifyStroke":"#4F8B68",
"contractFill":"#FFF5DA","contractStroke":"#B97820",
"feedbackFill":"#FFF0E6","feedbackStroke":"#C86D34",
"blue":"#3A72A5","teal":"#007E83","purple":"#7251A2",
"green":"#4F8B68","orange":"#C86D34","red":"#B64F46","white":"#FFFFFF"
}
def esc(s):
    return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
svg=[]
def add(s): svg.append(s)
def rect(x,y,w,h,fill,stroke,r=14,sw=1.5,cls=""):
    add(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def txt(x,y,s,size=18,fill=C["ink"],weight=400,anchor="start",cls=""):
    add(f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>')
def line(x1,y1,x2,y2,stroke=C["rule"],sw=2,dash=""):
    extra=f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{extra} stroke-linecap="round"/>')
def arrow(x1,y1,x2,y2,stroke=C["blue"],sw=2.5,dash=""):
    extra=f' stroke-dasharray="{dash}"' if dash else ""
    mid=stroke.replace("#","")
    add(f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{stroke}" stroke-width="{sw}"{extra} marker-end="url(#arrow-{mid})"/>')
def curve(d,stroke=C["orange"],sw=3,dash="10 8"):
    mid=stroke.replace("#","")
    add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-dasharray="{dash}" marker-end="url(#arrow-{mid})"/>')
def pill(x,y,label,fill,stroke,w):
    rect(x,y,w,25,fill,stroke,12,1)
    txt(x+w/2,y+18,label,12,stroke,700,"middle")
def card(x,y,w,h,title,subtitle,kind,lines_):
    if kind=="agent": fill,stroke=C["agentFill"],C["agentStroke"]
    elif kind=="contract": fill,stroke=C["contractFill"],C["contractStroke"]
    elif kind=="verify": fill,stroke=C["verifyFill"],C["verifyStroke"]
    elif kind=="feedback": fill,stroke=C["feedbackFill"],C["feedbackStroke"]
    else: fill,stroke=C["artifactFill"],C["artifactStroke"]
    rect(x,y,w,h,fill,stroke,14,1.8)
    tag={"agent":"AGENT","contract":"CONTRACT","verify":"CHECK","feedback":"FEEDBACK","artifact":"ARTIFACT"}[kind]
    tw={"agent":65,"contract":91,"verify":67,"feedback":87,"artifact":75}[kind]
    pill(x+16,y+13,tag,fill,stroke,tw)
    txt(x+16,y+61,title,22,C["ink"],700)
    if subtitle: txt(x+16,y+86,subtitle,14,C["muted"])
    for i,v in enumerate(lines_): txt(x+16,y+104+i*17,v,14,C["ink"])

add(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#17324D" flood-opacity=".10"/></filter>
<marker id="arrow-3A72A5" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{C["blue"]}"/></marker>
<marker id="arrow-C86D34" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{C["orange"]}"/></marker>
<marker id="arrow-007E83" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{C["teal"]}"/></marker>
<marker id="arrow-4F8B68" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{C["green"]}"/></marker>
<style>text{{font-family:Arial,'Microsoft YaHei','Noto Sans CJK SC',sans-serif}}.smallcaps{{letter-spacing:2.2px}}</style>
</defs>''')
rect(0,0,W,H,C["bg"],C["bg"],0,0)
txt(58,52,"MERIDIAN",18,C["teal"],700,cls="smallcaps")
txt(58,88,"Active Spec Discovery → Verified Compute–Memory RTL",37,C["ink"],700)
txt(60,122,"从 workload、软件模型和不完整契约出发，用语义、反例和物理证据驱动硬件收敛",18,C["muted"])
txt(1740,52,"SYSTEM OVERVIEW",14,C["muted"],700,"end","smallcaps")
txt(1740,88,"Nature / top-conference figure",15,C["muted"],400,"end")
line(58,144,1742,144,C["rule"],1.5)
cols=[(58,262,"OBSERVE",C["purple"]),(352,302,"DISCOVER",C["contractStroke"]),(686,330,"GENERATE",C["blue"]),(1048,330,"VERIFY",C["green"]),(1410,332,"IMPLEMENT",C["teal"])]
for x,w,label,color in cols:
    txt(x,171,label,13,color,700,cls="smallcaps"); line(x,185,x+w,185,color,2)

card(58,205,262,124,"Workload Agent","discover observations","agent",["programs · traces · corner cases"])
card(58,350,262,124,"Software Model","semantic anchor","artifact",["golden values · cycles · memory"])
card(58,495,262,124,"Partial Spec","initial hypothesis S₀","contract",["interfaces · states · timing"])
card(58,640,262,124,"Technology Context","implementation boundary","artifact",["Liberty · LEF · RC · PPA targets"])
card(352,205,302,125,"Spec Discovery Agent","infer missing behavior","agent",["state lifecycle · protocol · latency"])
card(352,356,302,214,"Semantic Contract Sₜ","one contract for all downstream tools","contract",["state + transition relation","observation + memory ordering","handshake + latency","safety + liveness","resource + physical constraints"])
card(352,596,302,168,"Hypothesis Manager","keep alternatives and provenance","agent",["candidate Spec versions","trace-to-clause links","confidence and unresolved clauses"])
card(686,205,330,124,"Compute Agent","generate stateful compute","agent",["datapath · control · pipeline"])
card(686,350,330,124,"Memory Agent","generate stateful storage","agent",["RAM · FIFO · arbitration · backpressure"])
card(686,495,330,124,"Joint Interface Scheduler","co-schedule compute and memory","agent",["read/write timing · stalls · recovery"])
card(686,640,330,124,"RTL + Assertion Bundle","coupled implementation","artifact",["Compute RTL · Memory RTL","SVA / invariants / latency checks"])
card(1048,205,330,124,"Simulation Agent","compare observable traces","agent",["software model ↔ RTL trace"])
card(1048,350,330,124,"Formal Agent","prove and falsify properties","agent",["SAT / SMT / BMC / induction"])
card(1048,495,330,124,"Counterexample Triage","locate the semantic owner","feedback",["Spec gap · RTL bug · assertion bug"])
card(1048,640,330,124,"Proof + Trace Evidence","auditable functional result","verify",["proof obligations · traces · cex witnesses"])
card(1410,205,332,124,"Synthesis + OpenROAD","map and route the design","agent",["floorplan · CTS · GRT · DRT"])
card(1410,350,332,124,"OpenRCX + OpenSTA","measure extracted behavior","verify",["SPEF · setup/hold · max cap/slew"])
card(1410,495,332,124,"KLayout DRC + LVS","independent physical evidence","verify",["antenna · geometry · opens/shorts"])
card(1410,640,332,124,"PPA + Provenance Ledger","select and archive candidates","artifact",["area · wirelength · power · energy","hashes · logs · reproducibility"])

for a in [(320,267,352,267,C["purple"]),(320,412,352,267,C["blue"]),(320,557,352,267,C["contractStroke"]),(320,702,352,267,C["teal"]),(503,330,503,356,C["contractStroke"]),(654,405,686,267,C["contractStroke"]),(654,440,686,412,C["contractStroke"]),(654,535,686,557,C["contractStroke"]),(851,474,851,640,C["blue"]),(1016,702,1048,267,C["blue"]),(1016,702,1048,412,C["purple"]),(1016,702,1410,267,C["teal"]),(1213,329,1213,350,C["green"]),(1213,474,1213,495,C["orange"]),(1213,619,1213,640,C["green"]),(1378,267,1410,267,C["blue"]),(1576,329,1576,350,C["teal"]),(1576,474,1576,495,C["teal"]),(1576,619,1576,640,C["green"])]:
    arrow(*a)
txt(326,244,"observe",12,C["muted"],600)

txt(1225,343,"check",12,C["green"],600); txt(1225,489,"classify",12,C["orange"],600)
curve("M 1048 557 C 930 557, 900 810, 622 810 C 520 810, 520 770, 520 764",C["orange"])
txt(665,786,"counterexample → refine Spec / RTL / assertion",14,C["orange"],700)
curve("M 1410 702 C 1320 835, 1135 858, 852 858 C 690 858, 610 820, 610 764",C["teal"])
txt(1030,786,"physical evidence → microarchitecture / constraint repair",14,C["teal"],700)
rect(58,800,1684,88,C["feedbackFill"],C["feedbackStroke"],16,1.8)
txt(78,831,"FAILURE CLASSIFICATION & REPAIR",14,C["feedbackStroke"],700,cls="smallcaps")
txt(78,861,"每个失败结果都回到拥有该语义的 Agent，而不是只在末端掩盖错误",16,C["ink"],500)
chips=[("Spec gap",520,C["contractStroke"]),("RTL mismatch",700,C["blue"]),("Assertion issue",895,C["purple"]),("Memory / Compute coupling",1110,C["orange"]),("Physical constraint",1435,C["teal"])]
for s,x,c in chips:
    ww=len(s)*10+30; rect(x,830,ww,31,C["white"],c,15,1.5); txt(x+ww/2,851,s,13,c,700,"middle")
txt(58,931,"OUTPUT SEQUENCE",13,C["muted"],700,cls="smallcaps")
seq=[("W · M · S₀",C["purple"],120),("traces",C["blue"],95),("Sₜ",C["contractStroke"],80),("RTL + Aₜ",C["blue"],118),("proof / cex",C["green"],115),("netlist + GDS",C["teal"],132),("SPEF / DRC / LVS",C["green"],155),("PPA + selected design",C["orange"],190)]
sx=58
for i,(s,c,sw) in enumerate(seq):
    rect(sx,952,sw,42,C["white"],c,21,1.8); txt(sx+sw/2,978,s,15,c,700,"middle")
    if i<len(seq)-1: arrow(sx+sw+8,973,sx+sw+38,973,C["rule"],2.2)
    sx+=sw+46
txt(58,1038,"SEMANTIC INVARIANT",13,C["muted"],700,cls="smallcaps")
txt(270,1038,"Trace₍software₎(W)  ≈  Trace₍RTL₎(W)  ≈  Trace₍netlist₎(W)",21,C["ink"],700)
txt(1040,1038,"∧  Spec ⊢ Assertions  ∧  Physical evidence is reproducible",17,C["muted"],500)
line(58,1070,1742,1070,C["rule"],1.5)
txt(58,1097,"MERIDIAN  /  WORKLOAD-DRIVEN ACTIVE HARDWARE DESIGN",12,C["teal"],700,cls="smallcaps")
txt(1742,1097,"Semantic contract is the shared object",12,C["muted"],500,"end")
add("</svg>")
svg_text="\n".join(svg)
(out/"Meridian-framework-overview.svg").write_text(svg_text,encoding="utf-8")
(repo/"Meridian-framework-overview.svg").write_text(svg_text,encoding="utf-8")



