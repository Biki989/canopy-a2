import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const $=id=>document.getElementById(id),canvas=$('world'),scene=new T.Scene(),cam=new T.PerspectiveCamera(42,1,.01,70);
const vec=(x,y,z)=>new T.Vector3(x,y,z),white=0xf3f3df,navy=0x233f46,teal=0x08796f,orange=0xf77336;
let greenery=[],active,t=0,playing=false,rate=1,view='follow',last=0,old=-1,runId=0,frame,rotors=[],renderer,drone,shade,route,trail,arena,extra,actual,worldTime=0,angle=.64,zoom=1;
const mats=new Map();
function mat(c){if(!mats.has(c))mats.set(c,new T.MeshStandardMaterial({color:c,roughness:.64}));return mats.get(c)}
function mesh(geo,c,x,y,z,g=arena){let o=new T.Mesh(geo,mat(c));g.add(o);o.position.set(x,y,z);return o}
const box=(w,d,h,c,x,y,z,g)=>mesh(new T.BoxGeometry(w,d,h),c,x,y,z,g);
const cyl=(r,h,c,x,y,z,g)=>mesh(new T.CylinderGeometry(r,r,h,32),c,x,y,z,g);
function shadow(x,z,r,g){const o=mesh(new T.CircleGeometry(r,36),0xacc0b9,x,.009,z,g);o.rotation.x=-Math.PI/2;return o}
function label(text,x,y,z,s,g){
 const c=document.createElement('canvas');c.width=256;c.height=96;
 const ctx=c.getContext('2d');ctx.fillStyle='#0d3238';ctx.beginPath();ctx.roundRect(6,5,244,86,22);ctx.fill();ctx.font='bold 54px monospace';ctx.fillStyle='#effdf7';ctx.textAlign='center';ctx.fillText(text,128,68);
 let tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;
 const spr=new T.Sprite(new T.SpriteMaterial({map:tx,transparent:true,depthWrite:false}));spr.scale.set(s,s*.375,1);spr.position.set(x,y,z);g.add(spr)
}
function combine(group){
 group.updateWorldMatrix(true,true);
 const sets=new Map(),remove=[];
 group.traverse(o=>{
  if(!o.isMesh||o.isSprite||o.material.transparent)return;
  const g=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();for(let attr of Object.keys(g.attributes))if(!['position','normal'].includes(attr))g.deleteAttribute(attr);
  g.applyMatrix4(new T.Matrix4().copy(group.matrixWorld).invert().multiply(o.matrixWorld));
  let key=o.material.uuid;if(!sets.has(key))sets.set(key,[o.material,[]]);sets.get(key)[1].push(g);remove.push(o)
 });
 for(let m of remove)m.removeFromParent();
 for(let [material,gs] of sets.values()){const geo=mergeGeometries(gs);group.add(new T.Mesh(geo,material));gs.forEach(g=>g.dispose())}
}
function buildBay(){
 arena=new T.Group();scene.add(arena);box(10.18,.19,8.18,0xaec3be,5,-.104,-4);
 box(10,.03,8,0xd5dfd7,5,-.015,-4);
 for(let i=0;i<=10;i++)box(.012,.004,8,0xaec6c2,i,.001,-4);
 for(let i=0;i<=8;i++)box(10,.004,.012,0xaec6c2,5,.001,-i);
 for(let i=0;i<10;i++)for(let j=0;j<=8;j+=8)box(.52,.005,.047,white,i+.5,.004,j?-.135:-7.865);
 for(let j of [0,-8])box(10.2,.12,.094,navy,5,.025,j);
 for(let i of [0,10])box(.094,.12,8,navy,i,.025,-4);
 // Open front and right walls keep the logged flight visible.
 for(let i=0;i<=10;i++){
  box(.058,2.54,.07,0x49656a,i,1.27,-8.03);
  if(i<10)box(.97,2.42,.025,0xc2d9d6,i+.5,1.24,-8.1)
 }
 for(let i=0;i<=8;i++){
  box(.07,2.54,.058,0x49656a,-.04,1.27,-i);
  if(i<8)box(.025,2.42,.97,0xc2d9d6,-.1,1.24,-i-.5)
 }
 for(let y of [.1,1.46,2.53]){
  box(10.2,.055,.09,0x486665,5,y,-8.016);box(.09,.055,8.14,0x486665,-.025,y,-4)
 }
 const x=1.15,z=-1.15;
 cyl(.69,.016,navy,x,.012,z);cyl(.594,.012,white,x,.023,z);cyl(.555,.014,teal,x,.034,z);
 for(let off of [-.15,.15])box(.068,.008,.48,white,x+off,.045,z);box(.32,.008,.073,white,x,.045,z);
 for(let a=0;a<8;a++){
  let u=a*Math.PI/4;box(.086,.02,.05,orange,x+.64*Math.cos(u),.028,z+.64*Math.sin(u)).rotation.y=-u
 }
 active.plants.forEach(([x,y,r],i)=>{
   const plant=new T.Group();scene.add(plant);greenery.push(plant);
   shadow(x,-y,.44,plant);cyl(.26,.11,navy,x,.06,-y,plant);cyl(.13,.62,0x547575,x,.35,-y,plant);
   cyl(.33,.055,navy,x,.65,-y,plant);
   mesh(new T.CylinderGeometry(.313,.21,.36,24),0xc06a43,x,.84,-y,plant);cyl(.335,.073,0xe38757,x,1.01,-y,plant);
   cyl(.299,.022,0x413c2f,x,1.052,-y,plant);
   for(let j=0;j<27;j++){
    const a=j*2.399,d=.19*(1-j/37);
    const leaf=mesh(new T.SphereGeometry(1,12,7),[0x387858,0x5e9c53,0x85ae50,0x326846][j%4],x+Math.cos(a)*d,1.12+j*.011,-y+Math.sin(a)*d,plant);
    leaf.scale.set(.17,.042,.079);leaf.rotation.order='YXZ';leaf.rotation.y=-a;leaf.rotation.z=.26+(j/27)*.72
   }
   label('P / '+'ABC'[i],x,1.8,-y,.56,plant);
   combine(plant);translucent(plant,x,y,.40,1.55);
 });
 combine(arena);
 shade=shadow(0,0,.235,scene);shade.material=new T.MeshBasicMaterial({color:0x163c41,opacity:.25,transparent:true,depthWrite:false});
 function path(c){const l=new T.Line(new T.BufferGeometry(),new T.LineBasicMaterial({color:c,depthTest:true}));l.frustumCulled=false;scene.add(l);return l}
 route=path(0xf85d22);trail=path(0x009481);
}
function translucent(group,x,y,r,h){
 group.userData={x,y,r,h};
 group.traverse(o=>{if(o.isMesh){o.material=o.material.clone();o.material.transparent=true}})
}
function reveal(group,x,y){
 const obj=group.userData;
 const dx=cam.position.x-x,dy=-cam.position.z-y;
 const f=Math.min(1,Math.max(0,((obj.x-x)*dx+(obj.y-y)*dy)/(dx*dx+dy*dy)));
 const crossed=view==='follow' && f>.03 && (Math.hypot(obj.x-x-f*dx,obj.y-y-f*dy)<obj.r+.23) && drone.position.y+(cam.position.y-drone.position.y)*f<obj.h+.17;
 group.children.forEach(o=>{if(o.isSprite)o.visible=view!=='follow';else if(o.isMesh){o.material.opacity=crossed?.10:1;o.material.depthWrite=!crossed}})
}
function setPosts(){
 if(actual){scene.remove(actual);actual.traverse(o=>{o.geometry?.dispose();o.material?.dispose()})}
 actual=new T.Group();scene.add(actual);extra=null;
 active.posts.forEach(([x,y,r],i)=>{
   let g=new T.Group();actual.add(g);if(active.added>0&&i===active.posts.length-1)extra=g;
   shadow(x,-y,r+.09,g);cyl(r,.12,navy,x,.06,-y,g);cyl(r*.94,1.79,0xe68936,x,.988,-y,g);
   for(let h of [.57,1.37])cyl(r*.948,.13,white,x,h,-y,g);
   cyl(r*.96,.051,navy,x,1.89,-y,g);cyl(r*.79,.02,0xf1ac57,x,1.921,-y,g);translucent(g,x,y,r,1.95)
 })
}
function pick(name){
 runId++;active=runs[name];lab.textContent='SIMULATION   /   SEED '+active.metric.seed;t=0;old=-1;playing=false;angle=.64;zoom=1;
 setPosts();$('seek').max=active.metric.seconds;$('answer').textContent='Ask about this run, its sensor readings or the final result. I can only read the simulation log.';
 $('sites').innerHTML='';
 for(let code of 'ABC'){
  let s=active.checks.find(q=>q.site===code),btn=document.createElement('button');btn.textContent=code;btn.disabled=!s;
  btn.onclick=()=>{playing=false;t=s.t;update();$('answer').textContent=code+' confirmed at '+t+' s. Simulated readings of '+s.temp+' °C and '+s.rh+'% RH.'};$('sites').append(btn)
 }
 update()
}
function map(){
 const ctx=$('map').getContext('2d');ctx.clearRect(0,0,430,380);
 const X=x=>15+40*x,Y=y=>361-40*y;
 ctx.strokeStyle='#6da6a65e';ctx.lineWidth=1;ctx.strokeRect(15,41,400,320);
 ctx.fillStyle='#bbdfd9';ctx.font='bold 20px monospace';ctx.fillText('EKF MAP   /   '+frame.m.length+' LANDMARKS',16,27);
 ctx.fillStyle='#72adac';
 for(let f of active.track){if(f.t>t)break;for(let [x,y] of f.hits)ctx.fillRect(X(x)-1,Y(y)-1,3,3)}
 ctx.fillStyle='#7ffade';for(let [x,y] of frame.m)ctx.fillRect(X(x)-4,Y(y)-4,8,8)
 const [x,y,a]=frame.e;
 ctx.strokeStyle='#95f4dd57';ctx.beginPath();for(let p of frame.hits){ctx.moveTo(X(x),Y(y));ctx.lineTo(X(p[0]),Y(p[1]))}ctx.stroke();
 ctx.lineWidth=3.5;ctx.strokeStyle='#ffa567';ctx.beginPath();ctx.moveTo(X(x),Y(y));for(let p of frame.plan)ctx.lineTo(X(p[0]),Y(p[1]));ctx.stroke();
 ctx.beginPath();ctx.strokeStyle='#fff';for(let f of active.track){if(f.t>t)break;ctx.lineTo(X(f.e[0]),Y(f.e[1]))}ctx.stroke();
 ctx.save();ctx.translate(X(x),Y(y));ctx.rotate(-a);ctx.fillStyle='#ff8354';ctx.beginPath();ctx.moveTo(13,0);ctx.lineTo(-9,9);ctx.lineTo(-6,0);ctx.lineTo(-9,-9);ctx.fill();ctx.restore()
}
let lastPicture=null;
function picture(){
 let p=active.photos.findLast(o=>o[0]<=t);if(p===lastPicture)return;lastPicture=p;
 const img=new Image();img.onload=()=>{
 if(lastPicture!==p)return;
 const g=$('camera').getContext('2d');g.imageSmoothingEnabled=false;g.drawImage(img,0,0,576,384);
 g.lineWidth=4;g.font='bold 19px monospace';
 for(let [c,x,y,h,score] of p[2]){
   let w=h*(c?.25:.8),u=(x-w/2)*6,v=(y-h/2)*6;
   g.strokeStyle=c?'#ffb752':'#70ffb4';g.strokeRect(u,v,w*6,6*h);
   let text=(c?'POST ':'PLANT ')+Math.round(score*100)+'%',px=Math.min(Math.max(0,u),452),py=Math.max(23,v);
   g.fillStyle='#0a2931';g.fillRect(px,py-23,123,24);g.fillStyle='white';g.fillText(text,px+5,py-4)
 }
 $('det').textContent='Synthetic RGB · '+(p[2].length?p[2].length+' detected':'no detection')+' · '+p[0].toFixed(1)+' s';
 };img.src='data:image/jpeg;base64,'+p[1]
}
function stats(){
 $('mode').textContent=frame.mode;$('health').textContent=frame.scan?'Lidar active':'Lidar lost';
 $('status').textContent=frame.mode==='Disarmed'?active.metric.outcome:'5 Hz';
 const evt=active.events.findLast(o=>o[0]<=t+.001);$('eventtime').textContent='Flight log   /   '+evt[0].toFixed(1)+' s';$('event').textContent=evt[1];
 const cs=active.checks.filter(s=>s.t<=t);$('count').textContent=cs.length+' / 3';
 [...$('sites').children].forEach((b,i)=>{b.classList.toggle('ok',i<cs.length);b.textContent='ABC'[i]+(i<cs.length?' ✓':'')});
 $('stats').innerHTML=[['Altitude',frame.p[2].toFixed(2),'m'],['Speed',frame.v.toFixed(2),'m/s'],['Battery',frame.b.toFixed(1),'%'],['SLAM error',Math.round(1000*frame.err),'mm']].map(([s,n,u])=>'<div><small>'+s+'</small><b>'+n+'<span>'+u+'</span></b></div>').join('');
 map();picture();const prev=active.track.filter(f=>f.t<=t);
 function drawPath(l,pts){l.visible=pts.length>1;if(l.visible){l.geometry.dispose();l.geometry=new T.BufferGeometry().setFromPoints(pts)}}
 drawPath(trail,prev.map(f=>vec(f.p[0],.062,-f.p[1])));drawPath(route,frame.plan.map(([x,y])=>vec(x,.066,-y)))
}
function update(){
 t=Math.max(0,Math.min(t,active.metric.seconds));
 const ix=active.track.findLastIndex(f=>f.t<=t+.00001);frame=active.track[Math.max(ix,0)];
 const next=active.track[ix+1]||frame,m=Math.max(0,Math.min(1,(t-frame.t)/(next.t-frame.t||1)));
 if(old!==ix){stats();old=ix}
 const [x,y,h]=frame.p.map((v,i)=>v+(next.p[i]-v)*m),[a,b,c]=frame.r.map((v,i)=>v+Math.atan2(Math.sin(next.r[i]-v),Math.cos(next.r[i]-v))*m);
 drone.position.set(x,h+.049,-y);drone.rotation.set(-b,c+Math.PI/2,a,'YXZ');
 rotors.forEach(([g,d])=>g.rotation.y=d*38*Math.min(t,active.metric.seconds-.14));
 shade.position.set(x,.056,-y);shade.scale.setScalar(1+.35*h);shade.material.opacity=.3-.13*h;
 if(extra)extra.visible=t>=active.added;
 const aspect=Math.max(.38,cam.aspect),d=zoom*Math.max(1,1.02/aspect);
 if(view==='follow'){
   cam.position.set(x+1.81*d*Math.cos(angle),h+.8*d+.32,-y+1.81*d*Math.sin(angle));
   cam.lookAt(x,h+.04,-y)
 }else if(view==='top'){cam.position.set(5,Math.max(12.8,15.3/aspect)*zoom,-3.997);cam.lookAt(5,0,-4)}
 else{let w=zoom*Math.max(1,1.39/aspect);cam.position.set(5+8.8*w*Math.cos(angle+1.13),11.9*w,-4+8.8*w*Math.sin(angle+1.13));cam.lookAt(5,.45,-4)}
 for(let g of [...greenery,...actual.children])reveal(g,x,y);
 $('seek').value=t;$('time').textContent=t.toFixed(1)+' / '+active.metric.seconds.toFixed(1)+' s';
 $('play').textContent=playing?'Ⅱ Pause':t>=active.metric.seconds?'↺ Replay':'▶ Play';
 renderer.render(scene,cam)
}
function answer(q){
 const words=[...new Set(q.toLowerCase().match(/[a-z]+/g)||[])].filter(w=>w in intent.idf),sq=w=>intent.idf[w]**2,norm=xs=>Math.sqrt(xs.reduce((z,w)=>z+sq(w),0));
 let key='',score=.14;for(let [k,ex] of intent.examples){const s=norm(words.filter(w=>ex.includes(w)))**2/(norm(ex)*norm(words)||1);if(s>score){score=s;key=k}}
 const m=active.metric,checks=active.checks.filter(s=>s.t<=t),[x,y]=frame.e;
 $('answer').textContent=({
 status:frame.mode+' at '+t.toFixed(1)+' s. '+$('event').textContent,
 reason:m.fault?('Run outcome · '+m.outcome+'. '+({'No vision':'The camera did not confirm a plant in time.','Reserve':'The simulated charge crossed the 25% reserve threshold.','Lidar lost':'Loss of range data triggered a local landing on a clear floor.'}[m.fault]||m.fault)):'The simulated drone returns after confirming all three plants. No fault was recorded.',
 energy:'Simulated charge is '+frame.b+'%. Estimated total use for this flight is '+m.energy_Wh+' Wh. Hardware power is unverified.',
 position:'Estimated position ('+x+', '+y+') m. Height '+frame.p[2]+' m. Speed '+frame.v+' m/s.',
 plants:checks.length+' / 3 confirmed. '+checks.map(s=>s.site+' · '+s.temp+' °C, '+s.rh+'% RH').join('   ')+(checks.length?' · simulated readings':' No climate sample yet.'),
 mapping:frame.m.length+' mapped reflectors. Current position error '+Math.round(frame.err*1000)+' mm against virtual truth. Orange shows the planned path.',
 results:m.outcome+' in '+m.seconds+' s. Minimum clearance '+m.min_gap_m+' m. '+(m.passed?'Expected behaviour verified.':'Review required.'),
 limits:'This is a simulated mission. Only virtual flight was tested. The real airframe and electronics remain unverified.'
 })[key]||'I can report position, battery, plants, SLAM, faults and results. I cannot fly the aircraft.'
}
async function start(){
 renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});renderer.setPixelRatio(Math.min(1.5,devicePixelRatio));
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.03;
 const pm=new T.PMREMGenerator(renderer),room=new RoomEnvironment();scene.environment=pm.fromScene(room,.04).texture;scene.environmentIntensity=.65;room.dispose();pm.dispose();
 let sun=new T.DirectionalLight(0xfff3d9,2.34);sun.position.set(-3,6,4);scene.add(sun);
 scene.add(new T.HemisphereLight(0xf3ffff,0xb0b5b1,.75));
 const model=(await new GLTFLoader().parseAsync(glb instanceof ArrayBuffer ? glb : Uint8Array.from(atob(glb),c=>c.charCodeAt(0)).buffer,'')).scene;
 drone=new T.Group();scene.add(drone);drone.add(model);model.updateMatrixWorld(true);
 const propGroups=new Map(),pieces=[];
 model.traverse(o=>{if(o.name.startsWith('Prop_')&&o.name.includes('127'))pieces.push(o)});
 for(let o of pieces){
  const pos=o.getWorldPosition(new T.Vector3()),key=[Math.sign(pos.x),Math.sign(pos.z)].join('/');
  if(!propGroups.has(key)){const g=new T.Group();g.position.copy(pos);drone.add(g);rotors.push([g,Math.sign(pos.x*pos.z)]);propGroups.set(key,g)}
  propGroups.get(key).attach(o)
 }
 combine(model);for(let [g] of rotors)combine(g);
 active=runs.survey;buildBay();$('message').hidden=true;
 function resize(){const w=canvas.clientWidth,h=canvas.clientHeight;renderer.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();if(frame)update()}
 resize();pick('survey');new ResizeObserver(resize).observe(canvas);
 $('scenario').onchange=e=>pick(e.target.value);
 $('speed').onchange=e=>rate=parseFloat(e.target.value);
 $('play').disabled=false;$('play').onclick=()=>{playing=!playing;if(t>=active.metric.seconds)t=0;last=performance.now();update()};
 $('seek').oninput=e=>{t=+e.target.value;playing=false;update()};
 for(let id of ['follow','overview','top'])$(id).onclick=()=>{view=id;zoom=1;angle=.64;for(let k of ['follow','overview','top'])$(k).setAttribute('aria-pressed',k===view);update()};
 $('form').onsubmit=e=>{e.preventDefault();answer($('q').value)};document.querySelectorAll('.quick button').forEach(b=>b.onclick=()=>answer(b.textContent));
 canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
 canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){angle+=e.movementX*.009;update()}};
 canvas.onwheel=e=>{e.preventDefault();zoom=Math.max(.42,Math.min(2.3,zoom*Math.exp(e.deltaY*.001)));update()};
 const hosted=glb instanceof ArrayBuffer;
 let worker;
 function browserTrial(name,seed,btn){
    return new Promise((resolve,reject)=>{
      worker??=new Worker('web/trial.js');
      const reset=error=>{clearTimeout(timer);worker.terminate();worker=null;reject(error)};
      const timer=setTimeout(()=>reset(new Error('Trial timeout')),120000);
      worker.onerror=e=>reset(e);
      worker.onmessage=({data})=>{
        if(data.stage){btn.textContent=data.stage;return}
        if(data.error){reset(new Error(data.error));return}
        clearTimeout(timer);resolve(data.run)
      };
      worker.postMessage({name,seed});
    });
 }
 if(hosted || (location.hostname==='127.0.0.1' && location.protocol==='http:')){
  $('new').hidden=false;
  $('new').onclick=async()=>{
    const btn=$('new');playing=false;
    const name=$('scenario').value,seed=Math.floor(Math.random()*999999);
    btn.disabled=true;$('scenario').disabled=true;$('play').disabled=true;btn.textContent='Simulating…';
    try{
      if(hosted) {
        $('answer').textContent='Running this trial in your browser. The first run downloads Python and vision libraries. The flight will play when ready.';
        runs[name]=await browserTrial(name,seed,btn);
      }else{
      const res=await fetch('/trial',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case:name,seed})});
      if(!res.ok)throw new Error('Trial unavailable');
      runs[name]=await res.json();
      }
      pick(name);playing=true;last=performance.now();
    }catch(e){console.error(e);$('answer').textContent=hosted?'The browser simulation could not start. Check your internet connection, then try again. All six recordings still work.':'The local simulation did not respond. Start lab.py to run a fresh trial.'}
    finally{btn.disabled=false;$('scenario').disabled=false;$('play').disabled=false;btn.textContent='New trial'}
  }
 }
 function animate(now){if(playing){t=Math.min(active.metric.seconds,t+Math.max(0,Math.min(.22,(now-last)/1000))*rate);if(t>=active.metric.seconds)playing=false;update()}last=now;requestAnimationFrame(animate)}
 requestAnimationFrame(animate)
}
start().catch(e=>{console.error(e);$('message').textContent='Unable to draw the scene. Please use a WebGL 2 browser.'})


