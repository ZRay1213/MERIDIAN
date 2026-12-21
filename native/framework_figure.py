from pathlib import Path
W,H=1800,1080
out=Path("../../../outputs")
repo=Path("../../MERIDIAN/docs")
out.mkdir(parents=True,exist_ok=True)
repo.mkdir(parents=True,exist_ok=True)
N="#16324A"; M="#5D7180"; R="#D5DEE2"; BG="#FAFBF9"
OR="#C9792B"; ORL="#FFF3DF"; TEAL="#007E83"; TEALL="#E5F3F1"
BLUE="#3C73A5"; BLUEL="#EAF2F8"; GR="#4E8B69"; GRL="#E9F3EC"
PUR="#7454A5"; PURL="#F1ECF8"; MAG="#B54D72"; MAGL="#F9EAF0"
def esc(x):
    return str(x).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
s=[]
def add(x):s.append(x)
def rect(x,y,w,h,fill,stroke="none",r=18,sw=1):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1,y1,x2,y2,c=R,sw=2,dash=""):
    d=f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}"{d} stroke-linecap="round"/>')
def txt(x,y,v,size=18,c=N,weight=400,anchor="start",cls=""):
    add(f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{c}" text-anchor="{anchor}">{esc(v)}</text>')
def arr(x1,y1,x2,y2,c=N,sw=3):
    add(f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{c}" stroke-width="{sw}" marker-end="url(#a-{c[1:]})"/>')
def curve(d,c=M,sw=3,dash="10 8"):
    add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash}" marker-end="url(#a-{c[1:]})"/>')
def label(x,y,v,c):
    tw=len(v)*8.5+26
    rect(x,y,tw,28,"#FFFFFF",c,14,1.4);txt(x+tw/2,y+19,v,12,c,700,"middle")
def section(x,y,w,h,title,subtitle,fill,accent):
    rect(x,y,w,h,fill,"none",22,0)
    rect(x,y,w,5,accent,"none",2,0)
    txt(x+24,y+35,title,24,N,700)
    txt(x+24,y+62,subtitle,14,M,400)
def smallcard(x,y,w,h,title,body,accent,fill="#FFFFFF"):
    rect(x,y,w,h,fill,accent,14,1.4)
    rect(x,y,w,5,accent,"none",3,0)
    txt(x+16,y+31,title,18,N,700)
    txt(x+16,y+57,body,13,M,400)
def capsule(x,y,w,title,body,accent):
    rect(x,y,w,60,"#FFFFFF",R,30,1.2)
    rect(x+14,y+14,30,30,accent,"none",15,0)
    txt(x+29,y+35,"·",20,"#FFFFFF",700,"middle")
    txt(x+58,y+24,title,16,N,700)
    txt(x+58,y+45,body,12,M,400)
add(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<filter id="s" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#16324A" flood-opacity=".09"/></filter>
<marker id="a-16324A" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{N}"/></marker>
<marker id="a-007E83" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{TEAL}"/></marker>
<marker id="a-C9792B" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{OR}"/></marker>
<marker id="a-B54D72" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{MAG}"/></marker>
<style>text{{font-family:Arial,'Microsoft YaHei','Noto Sans CJK SC',sans-serif}}.caps{{letter-spacing:2px}}</style>
</defs>''')
rect(0,0,W,H,BG,"none",0,0)
txt(60,46,"MERIDIAN",17,TEAL,700,cls="caps")
txt(60,88,"从工作负载到可验证的 Compute–Memory 硬件",38,N,700)
txt(62,119,"Active specification discovery connects semantic inference, register-transfer-level generation, formal reasoning and physical feedback",16,M,400)
txt(1740,46,"SYSTEM OVERVIEW",13,M,700,"end","caps")
line(60,145,1740,145,R,1.5)

# Main narrative
txt(60,182,"OBSERVE",12,PUR,700,cls="caps")
txt(390,182,"INFER",12,OR,700,cls="caps")
txt(795,182,"GENERATE",12,BLUE,700,cls="caps")
txt(1200,182,"CHECK",12,GR,700,cls="caps")
txt(1545,182,"SELECT",12,TEAL,700,cls="caps")
for x,c in [(60,PUR),(390,OR),(795,BLUE),(1200,GR),(1545,TEAL)]:
    line(x,197,x+250,197,c,2)

# Observe
section(60,218,270,350,"Inputs","evidence before hardware generation",PURL,PUR)
capsule(82,286,226,"Workload agent","programs · traces",PUR)
capsule(82,360,226,"Software model","golden behavior",BLUE)
capsule(82,434,226,"Incomplete specification","interfaces · states",OR)
txt(82,520,"the observation boundary",12,M,400)

# Infer
section(390,218,350,350,"Active specification discovery","one agent owns the missing semantics",ORL,OR)
label(414,286,"SPEC AGENT",OR)
txt(414,342,"semantic contract",28,N,700)
txt(414,375,"state · transition · observation",16,N,500)
txt(414,405,"memory ordering · handshake · latency",16,N,500)
txt(414,435,"safety · liveness · resource limits",16,N,500)
line(414,473,710,473,OR,1.5)
txt(414,507,"candidate contracts are versioned",14,M,400)
txt(414,531,"and tied to traces and counterexamples",14,M,400)

# Generate
section(795,218,350,350,"Joint hardware generation","compute and memory share one contract",BLUEL,BLUE)
smallcard(819,292,145,112,"Compute agent","datapath · control",PUR,PURL)
smallcard(976,292,145,112,"Memory agent","RAM · FIFO · backpressure",TEAL,TEALL)
rect(846,425,248,42,"#FFFFFF",BLUE,21,1.5)
txt(970,451,"shared interface",15,BLUE,700,"middle")
smallcard(819,493,302,58,"Assertion agent","safety · latency · invariants",OR,ORL)

# Check
section(1200,218,350,350,"Evidence and reasoning","each output has an owner",GRL,GR)
smallcard(1224,288,302,74,"Simulation agent","behavioral checks · software trace ↔ hardware",BLUE,BLUEL)
smallcard(1224,378,302,74,"Formal agent","proof checks · obligations ↔ counterexamples",PUR,PURL)
smallcard(1224,468,302,74,"Physical design agent","layout · extraction · timing · geometry",TEAL,TEALL)

# Select
section(1600,218,140,350,"Output","auditable design",TEALL,TEAL)
txt(1620,300,"verified",15,TEAL,700)
txt(1620,328,"candidate",15,N,700)
line(1620,355,1720,355,TEAL,1.4)
txt(1620,395,"proof",13,M,400)
txt(1620,420,"trace",13,M,400)
txt(1620,445,"physical evidence",13,M,400)
txt(1620,470,"area / power",13,M,400)

# Main arrows
arr(330,393,390,393,PUR,3.3)
arr(740,393,795,393,OR,3.3)
arr(1145,393,1200,393,BLUE,3.3)
arr(1550,393,1600,393,GR,3.3)

# Inside arrows
arr(740,393,819,347,OR,2.3)
arr(740,393,976,347,OR,2.3)
arr(890,404,890,425,BLUE,2.2)
arr(1048,404,1048,425,TEAL,2.2)
arr(970,467,970,493,BLUE,2.2)
arr(1145,393,1224,325,BLUE,2.3)
arr(1145,393,1224,415,PUR,2.3)
arr(1145,393,1224,505,TEAL,2.3)

# Feedback loop, one clean return path
rect(60,640,1680,110,MAGL,"none",22,0)
txt(84,675,"FEEDBACK",12,MAG,700,cls="caps")
txt(84,711,"Evidence chooses the repair owner",24,N,700)
txt(84,735,"specification · generated hardware · assertions · physical constraints",14,M,400)
curve("M 1510 640 C 1510 600, 1080 600, 730 600 C 610 600, 550 590, 550 568",MAG,3.4)
label(980,598,"counterexample or physical failure",MAG)
# repair owner tags
label(1170,683,"specification",OR)
label(1320,683,"hardware",BLUE)
label(1450,683,"assertions",PUR)
label(1590,683,"physical constraints",TEAL)

# Output sequence
txt(60,807,"OUTPUT SEQUENCE",12,M,700,cls="caps")
seq=[("workload",PUR,136),("observations",BLUE,140),("semantic contract",OR,170),("generated hardware",TEAL,172),("assertions",OR,130),("proof / counterexample",GR,190),("physical evidence",TEAL,170),("selected design",MAG,160)]
x=60
for i,(v,c,w) in enumerate(seq):
    rect(x,835,w,48,"#FFFFFF",c,24,1.7)
    txt(x+w/2,865,v,15,c,700,"middle")
    if i<len(seq)-1: arr(x+w+10,859,x+w+34,859,R,2.2)
    x+=w+44

# Interpretation band
rect(60,930,1680,78,"#F3F6F5","none",18,0)
txt(86,961,"SHARED SEMANTICS",12,TEAL,700,cls="caps")
txt(290,968,"software behavior  ≈  hardware behavior  ≈  post-route behavior",21,N,700)
txt(1110,968,"with reproducible evidence",18,M,400)
line(60,1036,1740,1036,R,1.5)
txt(60,1064,"MERIDIAN  /  WORKLOAD-DRIVEN ACTIVE HARDWARE DESIGN",12,TEAL,700,cls="caps")
txt(1740,1064,"the semantic contract is the shared object",12,M,500,"end")
add("</svg>")
svg_text="\n".join(s)
(out/"Meridian-framework-overview.svg").write_text(svg_text,encoding="utf-8")
(repo/"Meridian-framework-overview.svg").write_text(svg_text,encoding="utf-8")


