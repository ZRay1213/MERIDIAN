from vm import *
import csv,re
from gate import simulate
def power(k):
    d=P(k)/'result'
    pairs=[tuple(int(s,16)&255 for s in x['values'].split())for x in csv.DictReader(open('trace/orig/events.csv')) if x['event']=='ISSUE']
    assert len(pairs)==482
    dst=P(k)/'pinpower';inp=dst/'input';inp.mkdir(exist_ok=True,parents=True)
    (d/'stim.hex').write_text(''.join(f'{x:02x}{y:02x}\n'for x,y in pairs))
    bench=chr(96)+'timescale 1ps/1ps\n'+(d/'pairs.sv').read_text().replace('always #1','always #310').replace('initial begin','''reg [15:0] words[0:481];
initial begin
  $readmemh("stim.hex",words);
  $dumpfile("pins.vcd");$dumpvars(2,dut);''').replace('65536','482').replace('x=i[15:8];y=i[7:0];','x=words[i][15:8];y=words[i][7:0];')
    assert 'PASS all' in simulate(d,'final.v',bench,'stim')
    for f in ['final.odb','final.spef','pins.vcd']:shutil.copyfile(d/f,inp/f)
    for f in ['cells.lib','clock.sdc']:shutil.copyfile(P(k)/'input'/f,inp/f)
    (inp/'run.tcl').write_text(P('audit.tcl').read_text().split('if {[file exists')[0]+'''
read_vcd -scope tb/dut /work/pins.vcd
report_activity_annotation -report_unannotated > activity.rpt
report_power -digits 6 > workload.rpt
puts "MEASURE_OK"
''')
    run(dst)
    f=dst/'result'
    val=float(re.search(r'(?m)^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',(f/'workload.rpt').read_text())[1])
    duration=int(re.findall(r'(?m)^#(\d+)',(d/'pins.vcd').read_text())[-1])
    print((f/'activity.rpt').read_text()[:180],val,duration)
    met=dict(products=len(pairs),duration_ps=duration,mW=val*1000,per_product_pJ=val*duration/len(pairs))
    (f/'power.json').write_text(json.dumps(met,indent=2))
if __name__=='__main__':
    for k in sys.argv[1:]:power(k)

