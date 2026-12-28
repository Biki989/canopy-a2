"""NumPy inference for browser workers. Uses the desktop network with folded batch norm."""
from pathlib import Path
import numpy as np
from scene import camera
def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-50,50)))
class Detector:
    def __init__(self):
        with np.load(Path(__file__).with_name('cnn.npz')) as a:
            self.layers=[(a[f'w{i}'],a[f'b{i}']) for i in range(6)]
    def output(self,im):
        x=im.astype(np.float32)/255
        for i,(w,b) in enumerate(self.layers):
            if i<5:
                s=2 if i<3 else 1
                views=np.lib.stride_tricks.sliding_window_view(np.pad(x,((1,1),(1,1),(0,0))), (3,3),axis=(0,1))[::s,::s]
                m,n=views.shape[:2]
                x=(views.reshape(m*n,-1)@w+b).reshape(m,n,-1)
                x*=sigmoid(x)
            else:x=x@w+b
        return sigmoid(x.transpose(2,0,1).reshape(2,4,8,12))
    def __call__(self,im):
        z=self.output(im);p=z[:,0]
        keep=(p>.55)&(p>=np.lib.stride_tricks.sliding_window_view(np.pad(p,((0,0),(1,1),(1,1))), (3,3),axis=(1,2)).max(axis=(-2,-1)))
        ans=[]
        for k,j,i in np.argwhere(keep).tolist():
            score,u,v,h=z[k,:,j,i].tolist()
            ans.append([k,round((u+i)*8,1),round((v+j)*8,1),round(h*64,1),round(score,3)])
        return sorted(ans,key=lambda b:-b[4])
