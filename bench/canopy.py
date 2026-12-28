"""Offline demo. Array inputs use RGB order. No flight interface."""
from pathlib import Path
import argparse, json, math
import numpy as np
from PIL import Image, ImageOps
here=Path(__file__).resolve().parent
size=(128,96)
def mask(rgb):
    r,g,b=np.asarray(rgb,dtype=np.int16).transpose(2,0,1)
    return (2*g-r-b>=35) & (g>=48)
def features(a,b):
    if min(a.mean(),b.mean())<.02 or max(a.mean(),b.mean())>.90:
        raise ValueError('Insufficient foreground or background. Check lighting and crop.')
    ca=np.array(np.nonzero(a)).mean(axis=1)
    cb=np.array(np.nonzero(b)).mean(axis=1)
    return np.array([np.count_nonzero(a^b)/np.count_nonzero(a|b),
                     abs(float(a.mean()-b.mean())),
                     np.linalg.norm(ca-cb)/math.hypot(*a.shape)])
def load_image(p):
    with Image.open(p) as f:
        return mask(ImageOps.exif_transpose(f).convert('RGB').resize(size,Image.Resampling.BOX))
def predict(x,model):
    z=((x-model['mean'])/model['std'])@model['weights']+model['bias']
    return 1/(1+np.exp(-np.clip(z,-40,40)))
def compare(reference,current):
    a,b=load_image(reference),load_image(current)
    x=features(a,b)
    score=float(predict(x,json.loads((here/'model.json').read_text())))
    return {'green_fraction':[round(float(a.mean()),4),round(float(b.mean()),4)],
            'mask_disagreement':round(float(x[0]),4),'change_score':round(score,4),
            'flag':'review' if score>=.5 else 'below threshold',
            'scope':'Synthetic training only. Check framing and light before interpreting change.'}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference',type=Path)
    parser.add_argument('current',type=Path)
    a=parser.parse_args()
    print(json.dumps(compare(a.reference,a.current),indent=2))
