import concurrent.futures as cf,subprocess as sp,os
from pathlib import Path as P
from datetime import datetime
import argparse
p=argparse.ArgumentParser(description="Build the Agentic-EDA v5 binaries for Meridian (use an empty output folder).")
p.add_argument('--solver',type=P,default=P(__file__).resolve().parents[2]/'Agentic-EDA/solver/v5')
p.add_argument('--work',type=P,required=True)
args=p.parse_args()
bin=args.work.resolve()/'bin'
source=args.solver.resolve()
windows=os.name=='nt'
suffix='.exe' if windows else ''
(bin/'bits').mkdir(parents=True,exist_ok=True)
if windows:(bin/'bits/stdc++.h').write_text('#define NOMINMAX\n'+''.join('#include <'+s+'>\n' for s in 'algorithm array atomic bitset cassert cctype cerrno cfloat chrono climits cmath condition_variable cstdint cstdio cstdlib cstring ctime deque exception filesystem fstream functional future iomanip iostream iterator limits list map memory mutex numeric optional queue random regex set sstream stack string string_view thread tuple type_traits unordered_map unordered_set utility variant vector'.split()))
def compile(item):
 name,path=item
 print('begin',datetime.now(),name,flush=True)
 with (bin/(name+'.log')).open('wb') as log:
  rc=sp.run([os.environ.get('CXX','g++'),'-std=c++17','-O3' if name!='screen' else '-O2','-DNDEBUG','-march=native','-pthread','-I',bin,source/path,'-o',bin/(name+suffix)]+(['-Wl,--stack,67108864'] if windows else []),stderr=sp.STDOUT,stdout=log).returncode
 print('end',datetime.now(),name,rc,(bin/(name+'.log')).read_text(errors='replace')[-620:],flush=True)
 if rc:raise RuntimeError(name)
with cf.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile,[('place','src/place.cpp'),('router','src/router.cpp'),('screen','tools/time.cpp'),('extractor','tools/extract.cpp')]))
