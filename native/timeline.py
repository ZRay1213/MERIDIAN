from stages import *
def trace(label,r):
    d=P('trace')/label;d.mkdir(exist_ok=True,parents=True)
    rtl=r/'flow/results/Abin'
    tb=(rtl/'tb.sv').read_text().replace('  $readmemh','  $readmemh')
    tb=tb.replace(' initial begin',""" reg prev_mul=0; integer tick;
 always @(posedge clk) begin
   if(!rstn)begin tick<=1;prev_mul<=0;end
   else begin
     tick<=tick+1;prev_mul<=dut.core.mul;
     if(dut.core.mul&&!prev_mul)$display("TRACE %0d %0d ISSUE %h %h",j,tick,dut.core.rs1,dut.core.rs2);
     if(dut.core.mul&&dut.core.done)$display("TRACE %0d %0d PRODUCT %h",j,tick,dut.core.result);
     if(dut.valid&&dut.ready)$display("TRACE %0d %0d BUS %h %h %h",j,tick,dut.addr,dut.wm,dut.data);
     if(done)$display("TRACE %0d %0d RETIRE %h",j,tick,result);
   end
 end
 initial begin""")
    put(d/'trace.sv',tb);shutil.copyfile(rtl/'images.hex',d/'images.hex')
    cmd(d,'build',['iverilog','-g2012','-s','tb','-o','trace.vvp',(rtl/'soc.sv').resolve(),(rtl/'observer.sv').resolve(),'trace.sv'])
    log=cmd(d,'trace',['vvp','trace.vvp'])
    data=[dict(id=int(i),cycle=int(c),event=e,values=v)for i,c,e,v in re.findall(r'TRACE (\d+) (\d+) (\w+) (.+)',log)]
    rows(d/'events.csv',data)
    return data
if __name__=='__main__':
    for k,root in [('orig','../unified-mixed'),('serial','integrated'),('cost','rebuild')]:
        data=trace(k,P(root));print(k,len(data),[(d['cycle'],d['event'])for d in data if d['id']==4 and d['event']!='BUS'])
