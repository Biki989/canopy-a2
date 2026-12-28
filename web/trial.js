// This worker only receives a scenario identifier and numeric seed. No hardware I/O.
const cdn='https://cdn.jsdelivr.net/pyodide/v0.28.3/full/';
let ready;
async function prepare(){
  postMessage({stage:'Loading Python…'});
  importScripts(cdn+'pyodide.js');
  const py=await loadPyodide({indexURL:cdn});
  postMessage({stage:'Loading vision…'});
  const files=['../sim/scene.py','../sim/policy.py','../sim/policy.json','../sim/mission.py','../sim/mapping.py','../sim/dynamics.py','cnn.py','cnn.npz'];
  await Promise.all([py.loadPackage(['numpy','opencv-python']),...files.map(async file=>{
    const resp=await fetch(file);
    if(!resp.ok)throw Error('Missing flight asset '+file);
    const name=file.split('/').pop();
    py.FS.writeFile(name==='cnn.py'?'vision.py':name,new Uint8Array(await resp.arrayBuffer()));
  })]);
  py.runPython('import json, mission\nmodel = mission.Detector()');
  return py;
}
onmessage=async({data})=>{
  try{
    const py=await (ready??=prepare());
    postMessage({stage:'Simulating…'});
    py.globals.set('scenario',data.name);
    py.globals.set('seed',data.seed);
    const result=py.runPython('json.dumps(mission.run(scenario, seed, model, True), separators=(",", ":"))');
    postMessage({run:JSON.parse(result)});
  }catch(e){ready=null;postMessage({error:String(e)})}
};
