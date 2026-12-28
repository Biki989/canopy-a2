const fs=require('fs'),path=require('path'),dir=fs.existsSync('work/node_modules/three')?'work/node_modules':'../work/node_modules';
const {buildSync}=require(path.resolve(dir,'esbuild'));
const lic=fs.readFileSync(dir+'/three/LICENSE','utf8');
function build(name,out){
 const js=buildSync({entryPoints:['design/'+name+'.js'],bundle:true,write:false,minify:true,nodePaths:[dir],legalComments:'none'}).outputFiles[0].text;
 let html=fs.readFileSync('design/'+name+'.html','utf8');
 if(name==='mission'){
 const runs={};for(let id of ['survey','detour','gust','reserve','lidar','camera'])runs[id]=JSON.parse(fs.readFileSync('runs/'+id+'.json','utf8'));
 html=html.replace('__DATA__',()=>JSON.stringify(runs)).replace('__INTENT__',()=>fs.readFileSync('sim/intent.json','utf8'));
 }
 html=html.replace('__MODEL__',()=>fs.readFileSync('model/Canopy-A2.glb','base64')).replace('__JS__',()=>('/* '+lic+' */\n'+js.replace(/<\/script/gi,'<\\/script')));
 fs.writeFileSync(out,html)
}
build('viewer','Explore.html');build('mission','Mission.html');
