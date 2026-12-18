import {fs,run,load,save,assert,sha} from '../util.mjs'
import {gz} from './common.mjs'
fs.mkdirSync('out',{recursive:true})
for(const key of process.argv.slice(2)){
 assert(/^[a-zA-Z0-9]+$/.test(key))
 const stem='out/meridian_soc-'+key,src='results/'+key+'/soc.sv'
 save(stem+'.constr','set_driving_cell BUF_X1\nset_load 5.0\n')
 const lib='lab/Nangate45.lib'
 const script='read_verilog -sv '+src+'\nsynth -top meridian_soc -flatten -noabc\ndfflibmap -liberty '+lib+'\nabc -liberty '+lib+' -constr '+stem+'.constr\nclean\nstat -liberty '+lib+'\nwrite_json '+stem+'.tmp\n'
 save(stem+'.ys',script)
 run('.','yosys',['-q','-l',stem+'.log',stem+'.ys'])
 const mod=load(stem+'.tmp').modules.meridian_soc
 assert(mod);gz(stem+'.json',JSON.stringify({ports:mod.ports,cells:mod.cells}))
 fs.unlinkSync(stem+'.tmp')
 save(stem+'.sha',sha(src))
 console.log(key,'mapped',Object.keys(mod.cells).length)
}
