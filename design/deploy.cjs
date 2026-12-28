// Build lightweight web entry points. Offline HTML files use bundle.cjs instead.
const fs=require("node:fs"),path=require('node:path');
const dir=fs.existsSync("work/node_modules/three")?"work/node_modules":"../work/node_modules";
const {buildSync}=require(path.resolve(dir,'esbuild'));
const read=p=>fs.readFileSync(p,'utf8');
const loadAsset=async path=>{const result=await fetch(path);if(!result.ok)throw Error(path+' '+result.status);return result};
for(const [name,target] of [['mission','index'],['viewer','assembly']]){
 const js=buildSync({entryPoints:['design/'+name+'.js'],bundle:true,write:false,minify:true,nodePaths:[dir],legalComments:'none'}).outputFiles[0].text;
 const boot=`const get=${loadAsset.toString()};
 const [glb,runs,intent]=await Promise.all([get('model/Canopy-A2.glb').then(r=>r.arrayBuffer()),
 ${name==='mission'?`Promise.all(['survey','detour','gust','reserve','lidar','camera'].map(async n=>[n,await(await get('runs/'+n+'.json')).json()])).then(Object.fromEntries),
 get('sim/intent.json').then(r=>r.json())`:'null,null'}]);`;
 fs.writeFileSync('web/'+name+'.js','/* '+read(dir+'/three/LICENSE')+' */\n(async()=>{'+boot+'\n'+js+'\n})().catch(e=>{console.error(e);document.querySelector("#message,#status").textContent="Could not load the 3D files. Check your connection and reload."})');
 let html=read('design/'+name+'.html').split('<script>const glb=')[0];
 html=html.replace('Explore.html','assembly.html').replace('open Mission.html for the test flights','return to the flight lab');
 html=html.replace('</header>',name==='mission'?'<a class="source" href="https://github.com/Biki989/canopy-a2" aria-label="View project on GitHub">GitHub ↗</a></header>':'</header>');
 html=html.replace('</style>',`
  @media(max-width:1130px){.source,#lab{display:none}}
  @media(max-width:780px){header label{display:none}header{gap:9px}}
  @media(max-width:560px){#new{font-size:12px;padding:7px 8px}header{gap:7px}header a{font-size:12px}h1{font-size:18px}}
  @media(max-width:390px){header h1 i{display:none}}
 </style><link rel="icon" href="web/icon.svg"><meta name="description" content="Run a simulated autonomous drone survey, test sensor failures and explore the 3D Canopy A2 aircraft.">`);
 if(name==='viewer')html=html.replace('</h1></header>','</h1><a style="pointer-events:auto;text-decoration:none;color:#145e5a;font-weight:600" href="./">← Flight lab</a></header>');
 fs.writeFileSync(target+'.html',html+'<script src="web/'+name+'.js"></script></html>\n');
}

