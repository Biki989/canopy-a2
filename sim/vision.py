"""Small RGB object detector and a procedural pinhole-camera test environment."""
import math, time, json, argparse
from pathlib import Path
import cv2
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
ROOT=Path(__file__).resolve().parent
from scene import scene, camera, W, H
class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        layers=[]
        for p,q,s in [(3,12,2),(12,20,2),(20,32,2),(32,48,1),(48,32,1)]:
            layers.extend([nn.Conv2d(p,q,3,s,1,bias=False),nn.BatchNorm2d(q),nn.SiLU()])
        self.layers=nn.Sequential(*layers,nn.Conv2d(32,8,1))
    def forward(self,x):
        return self.layers(x).reshape(-1,2,4,8,12)
def data(n,seed):
    rng=np.random.default_rng(seed)
    xs=[];ys=np.zeros((n,2,4,8,12),np.float32)
    for i in range(n):
        obs=[]
        for _ in range(int(rng.choice([0,1,2,3],p=[.09,.29,.43,.19]))):
            c=int(rng.integers(2));h=int(rng.integers(13,47 if c==0 else 62))
            x=int(rng.integers(8,89));y=int(rng.integers(18,47))
            if any(abs(o[1]-x)<max(h,o[3])*.56 for o in obs):continue
            obs.append((c,x,y,h))
            ys[i,c,:,y//8,x//8]=[1,(x%8)/8,(y%8)/8,h/64]
        xs.append(scene(rng,obs))
    return torch.tensor(np.asarray(xs)).permute(0,3,1,2).contiguous(),torch.tensor(ys)
def decode(z):
    p=z[:,0]
    keep=(p>=F.max_pool2d(p,3,1,1)) & (p>.55)
    ans=[]
    for k,j,i in keep.nonzero().tolist():
        s,u,v,h=z[k,:,j,i].tolist()
        ans.append([k,round((u+i)*8,1),round((v+j)*8,1),round(64*h,1),round(s,3)])
    return sorted(ans,key=lambda b:-b[4])
class Detector:
    def __init__(self):
        torch.set_num_threads(1)
        self.model=torch.jit.load(str(ROOT/'detector.pt'),map_location='cpu').eval()
    @torch.inference_mode()
    def __call__(self,im):
        return decode(self.model(torch.from_numpy(im).permute(2,0,1)[None].float()/255).sigmoid()[0])
def train():
    torch.manual_seed(71);torch.set_num_threads(3)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    x,y=data(2200,712);x=x.to(device);y=y.to(device)
    net=Tiny().to(device);opt=torch.optim.AdamW(net.parameters(),lr=.003)
    for epoch in range(15):
        net.train()
        for idx in torch.randperm(len(y),device=device).split(64):
            z=net(x[idx].float()/255);tar=y[idx];m=tar[:,:,0];logit=z[:,:,0]
            prob=logit.sigmoid()
            conf=F.binary_cross_entropy_with_logits(logit,m,reduction='none')*(m-prob).square()
            loc=((z[:,:,1:].sigmoid()-tar[:,:,1:])**2*m[:,:,None]).sum()
            loss=(conf.sum()+4*loc)/(m.sum()+1)
            opt.zero_grad();loss.backward();opt.step()
        if epoch==10:opt.param_groups[0]['lr']=.00065
        if epoch%3==2:print(epoch+1,float(loss),device,flush=True)
    net.cpu().eval();torch.jit.script(net).save(str(ROOT/'detector.pt'))
def test():
    det=Detector()
    x,y=data(320,801);tp=fp=fn=0;ms=[]
    for frame,truth in zip(x,y):
        im=frame.permute(1,2,0).contiguous().numpy()
        t=time.perf_counter();boxes=det(im);ms.append((time.perf_counter()-t)*1000)
        targets=[]
        for c,j,i in truth[:,0].nonzero().tolist():
            _,u,v,h=truth[c,:,j,i].tolist()
            targets.append([c,8*(i+u),8*(j+v),64*h])
        for c,u,v,h,score in boxes:
            hit=next((o for o in targets if o[0]==c and math.hypot(u-o[1],v-o[2])<=7 and .55<h/o[3]<1.6),None)
            if hit:tp+=1;targets.remove(hit)
            else:fp+=1
        fn+=len(targets)
    result=dict(images=len(x),tp=tp,fp=fp,fn=fn,precision=round(tp/(tp+fp or 1),4),recall=round(tp/(tp+fn),4),median_ms=round(float(np.median(ms[5:])),3),p95_ms=round(float(np.percentile(ms[5:],95)),3))
    print(result);(ROOT/'detector.json').write_text(json.dumps(result,indent=2))
def live(n):
    cap=cv2.VideoCapture(n);det=Detector()
    if not cap.isOpened():raise RuntimeError('Select a working camera device.')
    try:
        while True:
            ok,bgr=cap.read()
            if not ok:break
            rgb=cv2.cvtColor(cv2.resize(bgr,(W,H)),cv2.COLOR_BGR2RGB)
            out=cv2.resize(bgr,(768,512))
            for k,u,v,h,p in det(rgb):
                w=(.8 if k==0 else .25)*h
                a,b=int((u-w/2)*8),int((v-h/2)*8)
                cv2.rectangle(out,(a,b),(int((u+w/2)*8),int((v+h/2)*8)),(40,224,208),2)
                cv2.putText(out,('plant' if k==0 else 'post')+f' {p:.2f}',(a,max(b,20)),0,.6,(40,224,208))
            cv2.imshow('Synthetic model bench preview - Q exits',out)
            if cv2.waitKey(1)&255==ord('q'):break
    finally:cap.release();cv2.destroyAllWindows()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--train',action='store_true');p.add_argument('--camera',type=int);a=p.parse_args()
    if a.camera is not None:live(a.camera)
    else:
        if a.train:train()
        test()


