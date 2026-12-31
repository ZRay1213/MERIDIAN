"""Build v5 with an opt-in snapshot at the zero-conflict point. No source tree changes."""
from pathlib import Path
import argparse,os,subprocess
def build(solver,out):
    out.mkdir(parents=True,exist_ok=True)
    src=solver/'src'
    code=(src/'router.cpp').read_text(encoding='utf8')
    at='if(!expired()&&(setting("POLISH",1)||setting("PROTECT",0)))prepareWorkers();'
    if code.count(at)!=1:
        raise ValueError('v5 cleanup entry changed')
    code=code.replace(at,'''if(getenv("MERIDIAN_PAIR")){
                    ifstream hdr("terms");
                    ofstream fast("routes.fast");
                    if(!hdr || !fast) throw runtime_error("pair open");
                    write(fast,hdr);
                    if(!fast.flush() || !hdr) throw runtime_error("pair write");
                }
                '''+at)
    def splice(key,body):
        nonlocal code
        if code.count(key)!=1:
            raise ValueError('unsupported router source: '+key)
        code=code.replace(key,body)
    hook=Path(__file__).with_name('initial.hpp').read_text(encoding='utf8')
    splice('    void solve(){',hook+'\n    void solve(){\n        if(localECO && !getenv("MERIDIAN_PARENT"))throw runtime_error("local requires seed");\n        if(getenv("MERIDIAN_PARENT"))firstPassCache(true);')
    splice('if(iter<2)route(r);','''if(localECO && !iter && reuseFirst.at(i))continue;
                if(localECO)reuseFirst.at(i)=0;
                if(!iter && !reuseFirst.empty() && reuseFirst[i])stamp(r,1);
                else if(iter<2)route(r);''')
    splice('previous=todo;todo.clear();int problems=0;', '''if(!iter && getenv("MERIDIAN_RECORD"))firstPassCache(false);
            previous=todo;todo.clear();int problems=0;''')
    splice('    r.solve();','''    r.solve();
    if(getenv("MERIDIAN_PARENT") || getenv("MERIDIAN_PAIR"))r.verifyFinal();''')
    for h in ('batch.hpp','polish.hpp'):
        splice('#include "'+h+'"',(src/h).read_text(encoding='utf8'))
    splice('grid.propose(p,nets[p.id],quota,n>1);',
           'grid.propose(p,nets[p.id],quota,n>1 || getenv("MERIDIAN_RECORD"));')
    splice('stale++;propose(p,r,quota,false);',
           'stale++;p.reads.clear();propose(p,r,quota,getenv("MERIDIAN_RECORD")!=nullptr);')
    splice('trials++;\n            if(!p.complete)continue;', '''if(getenv("MERIDIAN_RECORD"))keepReads(p.id,p.reads);
            trials++;
            if(!p.complete)continue;''')
    splice('improveBatch(queue,quota,pass,false,base,slope,cost);',
           '''if(localECO){
            queue.erase(remove_if(queue.begin(),queue.end(),[&](int i){return reuseFirst.at(i);}),queue.end());
            cerr<<"Local polish queue="<<queue.size()<<endl;
            improveBatch(queue,quota,pass,false,base,slope,cost);
        }else if(getenv("MERIDIAN_PARENT"))replayPolish(queue,quota,base,cost);
        else improveBatch(queue,quota,pass,false,base,slope,cost);''')
    splice(at,'''if(getenv("MERIDIAN_RECORD"))firstPassCache(false,"routes.pre");
                if(!getenv("MERIDIAN_PARENT") && !expired() && (setting("POLISH",1)||setting("PROTECT",0)))prepareWorkers();''')
    splice('workers.clear();changed.clear();','''if(getenv("MERIDIAN_RECORD")){
                    firstPassCache(false,"routes.post");saveReads();
                }
                workers.clear();changed.clear();''')
    path=out/'snapshot.cpp'
    path.write_text(code,encoding='utf8')
    win=os.name=='nt'
    if win:
        (out/'bits').mkdir(exist_ok=True)
        headers='algorithm array atomic bitset cassert cctype cerrno cfloat chrono climits cmath condition_variable cstdint cstdio cstdlib cstring ctime deque exception filesystem fstream functional future iomanip iostream iterator limits list map memory mutex numeric optional queue random regex set sstream stack string string_view thread tuple type_traits unordered_map unordered_set utility variant vector'
        (out/'bits/stdc++.h').write_text('#define NOMINMAX\n'+''.join('#include <'+x+'>\n' for x in headers.split()))
    projector=out/('project.exe' if win else 'project')
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3',Path(__file__).with_name('project.cpp'),'-o',projector],check=True)
    exe=out/('router.exe' if win else 'router')
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-DNDEBUG','-march=native','-pthread','-I',out,'-I',src,path,'-o',exe]+(['-Wl,--stack,67108864'] if win else []),check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('solver',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    build(a.solver.resolve(),a.out.resolve())
