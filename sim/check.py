"""Regression checks without a camera, flight controller or network."""
import json,math
from collections import Counter
import numpy as np
from mapping import Map,Slam
from mission import ROOT,SCENARIOS,Detector,run
from assistant import classify,answer
from policy import load
def read(name):return json.loads((ROOT/'runs'/name).read_text())
rows=read('results.json')+read('holdout/results.json')
assert len(rows)==len(set((r['case'],r['seed']) for r in rows))==168
for r in rows:
    expected={'camera':'Early return','reserve':'Early return','lidar':'Local landing'}.get(r['case'],'Completed')
    assert r['passed'] and r['outcome']==expected and r['min_gap_m']>.07
    assert r['vertical_contact_mps']<.65 and r['max_z_m']<1.8
    if expected!='Local landing':assert r['home_error_m']<.25
    if expected=='Completed':assert r['samples']==3
for case in SCENARIOS:
    log=read(case+'.json')
    assert log['metric'] in rows and log['track'][-1]['mode']=='Disarmed'
    assert all(b['t']>a['t'] for a,b in zip(log['track'],log['track'][1:]))
    assert len(log['checks'])==log['metric']['samples']
assert 'No vision' in answer('why did it return?',read('camera.json'))
for phrase,expected in [('battery','energy'),('how high is the altitude','position'),('map error','mapping'),('plant samples','plants'),('results','results'),('status','status'),('zzzz','unknown')]:
    assert classify(phrase)==expected,(phrase,classify(phrase))
slam=Slam([1,1]);slam.correct(np.array([1,2.]))
slam.predict(np.array([.1,0]),0);slam.correct(np.array([.9,2.]))
assert len(slam.x)==5 and np.allclose(slam.x,[1.1,1,0,2,3])
assert np.min(np.linalg.eigvalsh(slam.P))>-1e-9
grid=Map();grid.observe(np.array([1,1]),0,np.array([[1,0.]]))
route=grid.plan((1,1),(3,1))
assert len(route)>0 and np.min(np.linalg.norm(route-[2,1],axis=1))>=.53
assert load()(2,2)>load()(.1,.5)
assert Detector()(np.zeros((64,96,3),dtype=np.uint8))==[]
print('Regression checks passed.',dict(Counter(r['outcome'] for r in rows)))
