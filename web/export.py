"""Convert the trained CNN and compare all its outputs on 320 synthetic images."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'sim'))
import torch,numpy as np
from vision import Detector,data
from cnn import Detector as Browser
torch.set_num_threads(1)
net=Detector().model
state={k:v.numpy() for k,v in net.state_dict().items()}
params={}
for i in range(6):
    k='layers.'+str(3*i)+'.'
    w=state[k+'weight']
    if i<5:
        t='layers.'+str(3*i+1)+'.'
        scale=state[t+'weight']/np.sqrt(state[t+'running_var']+1e-5)
        w=w*scale[:,None,None,None]
        b=state[t+'bias']-scale*state[t+'running_mean']
    else:b=state[k+'bias']
    params['w'+str(i)]=w.reshape(len(w),-1).T.copy()
    params['b'+str(i)]=b
np.savez(base/'cnn.npz',**params)
x,_=data(320,801)
with torch.no_grad():ref=net(x.float()/255).sigmoid().numpy()
test=Browser()
pred=np.array([test.output(im) for im in x.permute(0,2,3,1).numpy()])
delta=np.max(abs(ref-pred))
print('Max difference across 320 frames',float(delta))
assert delta<.0001
