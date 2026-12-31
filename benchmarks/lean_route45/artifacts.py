"""Offline link between an externally pinned Ibex release and a replayed candidate."""
import hashlib,json,zipfile

def link(path,bundle,digest):
    def check(value,reason):
        if not value:raise ValueError(reason)
    def h(x):return hashlib.sha256(x).hexdigest()
    def local(name):return json.loads((path/name).read_bytes())
    record=local('lean-route.json')
    proof=record['selection']
    check(h((path/'candidates.json').read_bytes())==proof['manifest'],'unbound candidates')
    with bundle.open('rb') as stream:
        check(hashlib.file_digest(stream,'sha256').hexdigest()==digest,'untrusted release')
        with zipfile.ZipFile(stream) as z:
            def doc(name):return json.loads(z.read(name))
            names=z.namelist()
            manifest=doc('files.json')
            check(len(names)==len(set(names)) and set(names)==set(manifest)|{'files.json'},'bundle list')
            for name,value in manifest.items():
                with z.open(name) as f:
                    check(hashlib.file_digest(f,'sha256').hexdigest()==value,'changed artifact '+name)
            q=doc('qualification.json')
            sta=q['sta']
            inputs=doc('inputs.json')
            g=doc('physical/gds-audit.json')
            cec=doc('cec.json')
            lvs=doc('physical/lvs.json')
            check(cec['proved'] and cec['mapped']==record['netlist']==manifest['final.v']==inputs['netlist']
                  and cec['source']==local('frontend.json')['gold'],'CEC binding')
            check(q['def_sha']==manifest['routed.def']==inputs['design.def']==record['def_sha'],'wrong layout')
            # The agentic_local45 writer concatenates prefix and routes byte for byte.
            routed=z.read('routed.def')
            marker=b'\nNETS '
            check(routed.count(marker)==1,'signal section')
            index=routed.index(b'\n',routed.index(marker)+1)+1
            check(h(routed[:index])==local('candidates.json')['inputs']['prefix'] and
                  h(routed[index:])==proof['routes'],'route bytes')
            check(g['def_sha']==sta['def_after_fill']==manifest['filled.def'] and
                  sta['spef_sha256']==manifest['final.spef'] and g['cdl']==manifest['physical/final.cdl']
                  and inputs['macro.mod.lef']==g['lef'],'RC and library inputs')
            check(g['gds']==q['gds']==manifest['final.gds']==g['drc_gds'] and
                  g['drc']==q['drc']==doc('physical/final.drc.json') and g['drc']['total']==0,'DRC')
            check(q['passed'] and q['lvs'] and lvs['passed'] and
                  g['lvs_exit']==lvs['opens']==lvs['shorts']==q['opens']==q['shorts']==0,'LVS')
            check(min(sta['setup_ns'],sta['hold_ns'])>=0 and sta['rc']['passed'] and
                  sta['capacitance']==sta['fanout']==sta['slew']==0,'timing')
            print('BUNDLE_OK',record['def_sha'],q['gds'])
