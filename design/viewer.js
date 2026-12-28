import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const el=id=>document.getElementById(id);
const info=[
 ['Chassis & guards','A 218 × 158 mm motor pattern with four partial guards. The nominal 5-inch blade radius leaves about 5 mm to the inner lip. The discs remain open above and below.',[0,0,0]],
 ['Propulsion','Four brushless outrunners with opposite-handed propeller pairs. Blade geometry is illustrative. Use qualified, matched commercial propellers.',[0,.057,0]],
 ['Battery','A 4S, 2.2 Ah pack is the energy target. The illustrated 39 × 84 × 29 mm pack is a space reservation. Check actual dimensions and current limits before choosing it.',[0,-.103,0]],
 ['Flight electronics','Pixhawk 6C Mini, ESC and receiver. The Link board leaves companion data paths open for bench review. There is no live vehicle driver.',[.095,.135,-.08]],
 ['Vision computer','A Pi 4B is the proposed host for the CNN, mapping and local assistant. Processor performance, harness packaging and thermal margins are untested.',[-.115,.137,.025]],
 ['Camera & climate','A fixed forward camera sits above the vented sensor pod. Use a repeatable landing mark and let the air settle before comparing frames.',[.015,.02,.126]],
 ['Upper shell','Raised shell with a mounting platform for the 360° scanner. Indicator lights and latch details are illustrative.',[0,.172,0]],
 ['Link A2 PCB','34 × 20 mm passive interface. Two open links separate the Pi and flight controller data lines. Signal ground remains common.',[.17,.131,.072]],
 ['Flow & range','A downward optical flow and distance sensor is proposed for the CAN bus. Check its field of view, ground clearance and mounting before fabrication.',[.102,-.105,.008]],
 ['360° lidar','The RPLIDAR C1 scans horizontally above the shell. A simulated 144-ray scan feeds mapping and obstacle avoidance. Low and overhead obstacles remain blind spots.',[0,.244,0]]
];
const intro=[el('title').textContent,el('description').textContent];
const data=glb instanceof ArrayBuffer ? new Uint8Array(glb) : Uint8Array.from(atob(glb),c=>c.charCodeAt(0));
el('save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'model/gltf-binary'}));a.download='Canopy-A2.glb';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),15000)};
function fail(){el('status').textContent='3D preview unavailable. Save the GLB to open in a 3D viewer.'}
async function start(){
const canvas=document.querySelector('canvas'),renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
const scene=new T.Scene(),cam=new T.PerspectiveCamera(32,1,.001,10),ctrl=new OrbitControls(cam,canvas);
ctrl.enablePan=false;ctrl.minDistance=.045;ctrl.maxDistance=4;
const pm=new T.PMREMGenerator(renderer),room=new RoomEnvironment();scene.environment=pm.fromScene(room,.04).texture;scene.environmentIntensity=.71;room.dispose();pm.dispose();
const light=new T.DirectionalLight(0xfff3de,2.25);light.position.set(-1.4,2,.7);scene.add(light);
const fill=new T.DirectionalLight(0xd5f1ff,1.6);fill.position.set(1,1,-1);scene.add(fill);
const file=await new GLTFLoader().parseAsync(data.buffer,'');const model=file.scene;scene.add(model);
const groups=model.children.slice().sort((a,b)=>a.name.localeCompare(b.name));
if(groups.length!==10)throw Error('assembly count');
let frame=0;
function draw(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;renderer.render(scene,cam)})}
ctrl.addEventListener('change',draw);
let selected=-1,mode='full';
const toggled=(e,v)=>e.setAttribute('aria-pressed',String(v));
function show(newMode,index=-1){
 selected=index;mode=newMode;
 groups.forEach((g,i)=>{g.visible=index<0||i===index;g.position.fromArray(mode==='explode'?info[i][2]:[0,0,0]);toggled(el('part'+i),i===index)});
 for(let id of ['full','explode','top'])toggled(el(id),mode===id);
 const note=index>=0?info[index]:mode==='explode'?['Ten assemblies','The camera moves forward, battery drops below the frame and the electronics lift free. Select a part for a closer inspection.']:mode==='top'?['367 × 305 mm','Approximate guard footprint. Opposite motor centres are 269 mm apart. The propeller sweep and electronics need physical fit checks.']:intro;
 el('title').textContent=note[0];el('description').textContent=note[1];
 const bounds=new T.Box3();groups.filter(o=>o.visible).forEach(o=>bounds.expandByObject(o,true));
 const center=bounds.getCenter(new T.Vector3());const size=bounds.getSize(new T.Vector3());
 const dir=(mode==='top'?new T.Vector3(0,1,.0001):new T.Vector3(.5,.62,1)).normalize();
 const span=Math.max(size.x,size.z,size.y);
 const dist=Math.max(span*(index>=0?1.84:1.62),.001)*Math.max(1,1.34/cam.aspect);
 ctrl.target.copy(center);ctrl.minDistance=span*.35;ctrl.maxDistance=span*12;
 cam.position.copy(center).addScaledVector(dir,dist*(mode==='explode'?1.25:mode==='top'?1.17:1.12));
 ctrl.update();draw();
}
info.forEach(([name],i)=>{let btn=document.createElement('button');btn.id='part'+i;btn.innerHTML='<span>0'+(i+1)+'</span>'+name;btn.onclick=()=>selected===i?show('full'):show('part',i);el('parts').append(btn)});
for(let id of ['full','explode','top','reset'])el(id).onclick=()=>show(id==='reset'?'full':id);
function resize(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!h||!w)return;renderer.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();show(mode,selected)}
new ResizeObserver(resize).observe(canvas);resize();el('status').hidden=true;
}
start().catch(e=>{console.error(e);fail()});


