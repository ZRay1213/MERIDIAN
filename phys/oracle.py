"""Target side. Only lists of read results cross the interface."""
import json,sys,runpy
def execute(M,job):
    raw=bytes.fromhex(job['image'])
    m=M(raw)
    result=[]
    for k,mask,val in job['events']:
        if k==-1:m=M(bytes.fromhex(val))
        elif mask:m.write(k,val,mask)
        else:result.append(m.read(k))
    return result
if __name__=='__main__':
    M=runpy.run_path(sys.argv[1])['Memory']
    for line in sys.stdin:
        print(json.dumps([execute(M,q) for q in json.loads(line)]),flush=True)
