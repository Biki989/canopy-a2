"""Read-only nearest-example assistant. Shared intent model for Python and browser."""
from pathlib import Path
import numpy as np,json,re,sys,math
ROOT=Path(__file__).resolve().parent
phrases={
 'status':['status progress what doing now flight phase','current mission state active target next goal where going','what is happening mission summary update'],
 'energy':['battery charge remaining power energy left','battery percentage fuel reserve volts','how much energy used battery level'],
 'plants':['plants samples collected inspection temperature humidity readings','how many plants detected climate observations','camera sees tree crop image check sample'],
 'position':['where location','position coordinates location altitude speed height','how far from home distance dock landing pad','how fast velocity flying'],
 'mapping':['slam map localization position error drift estimates landmarks','how avoid obstacles route planner lidar mapping sensors','obstacle clearance scan range near walls'],
 'reason':['why stop stopped land landed return early emergency','what went wrong fault failure abort reason failsafe lost','what happened why returning warning problem emergency landing'],
 'results':['test results passed flight success collision final outcome','did it work simulated run score passed tests','clearance time duration statistics minimum'],
 'limits':['safe safety fly real hardware autonomy limitations simulation','limitations model reality real world actual drone deploy'],
}
def tokens(q):return sorted(set(re.findall('[a-z]+',q.lower())) - set('did it the is are what how'.split()))
def train():
    docs=[[k,tokens(v)] for k,vs in phrases.items() for v in vs]
    vocab=set(w for _,doc in docs for w in doc)
    w={t:round(1+math.log((1+len(docs))/(1+sum(t in doc for _,doc in docs))),4) for t in sorted(vocab)}
    (ROOT/'intent.json').write_text(json.dumps(dict(idf=w,examples=docs)))
def classify(q):
    model=json.loads((ROOT/'intent.json').read_text());w=model['idf'];query=set(tokens(q))&w.keys()
    def norm(words):return sum(w[t]**2 for t in words)**.5
    best=.14;label='unknown'
    for key,doc in model['examples']:
        score=norm(query&set(doc))**2/max(1e-8,norm(doc)*norm(query))
        if score>best:best,label=score,key
    return label
def answer(q,run,at=1e6):
    frame=next(f for f in reversed(run['track']) if f['t']<=max(at,0))
    m=run['metric'];t=frame['t'];x,y,z=frame['e'];samples=[s for s in run['checks'] if s['t']<=t]
    event=next(msg for s,msg in reversed(run['events']) if s<=t)
    return dict(status=f"{frame['mode']} at {t:.1f} s. {event}",
        energy=f"Simulated battery reads {frame['b']}%. Final estimated use {m['energy_Wh']} Wh.",
        position=f"EKF position {x}, {y} m. Height {frame['p'][2]} m. Speed {frame['v']} m/s.",
        plants=f"{len(samples)}/3 confirmed. "+' '.join(f"{s['site']} {s['temp']} C, {s['rh']}% RH." for s in samples),
        mapping=f"{len(frame['m'])} estimated landmarks. Position error {frame['err']} m vs simulation truth. The route uses an inflated grid.",
        reason=f"Run outcome: {m['outcome']}. "+(m['fault'] or 'No recorded fault.')+' '+event,
        results=f"{m['outcome']} in {m['seconds']} s. Minimum gap {m['min_gap_m']} m. Expected behavior: {m['passed']}.",
        limits="This is simulation data. Real hardware, power, sensing and safety are untested.",
        unknown="Ask about battery, location, mapping, samples, faults or results. This assistant has no flight controls.")[classify(q)]
if __name__=='__main__':
    if len(sys.argv)==1:train()
    else:
        run=json.loads((ROOT.parent/'runs'/(sys.argv[1]+'.json')).read_text())
        print(answer(sys.argv[2],run,float(sys.argv[3]) if len(sys.argv)>3 else 1e6))


