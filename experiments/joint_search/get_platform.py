from pathlib import Path
import subprocess,hashlib,sys,json,concurrent.futures
here=Path(__file__).resolve().parent
base=Path(sys.argv[1]);base.mkdir(exist_ok=True,parents=True)
items=json.loads((here/'assets.lock.json').read_text())
alias={'Nangate45.lib':'cells.lib','NangateOpenCellLibrary.tech.lef':'tech.lef','make_tracks.tcl':'tracks.tcl','setRC.tcl':'rc.tcl'}
def fetch(key):
 r=items[key]
 path=base/alias.get(Path(key).name,Path(key).name)
 if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']:return
 local=Path(sys.argv[2])/key if len(sys.argv)>2 else None
 if local and local.is_file():data=local.read_bytes()
 else:
  data=subprocess.check_output(['curl','-fsSL','--max-time','55','--retry','2',r['url']])
 assert hashlib.sha256(data).hexdigest()==r['sha256'],key
 path.write_bytes(data);print(path.name,len(data),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as pool:
 list(pool.map(fetch,list(items)[:15]))
