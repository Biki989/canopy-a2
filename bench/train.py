"""Reproducible synthetic integration test, not a field validation."""
from canopy import features,mask,size,np,Image,here,json,predict
yy,xx=np.mgrid[:size[1],:size[0]]
def pair(rng,changed):
    angle=rng.uniform(-.55,.55)
    cx,cy=rng.uniform(55,72),rng.uniform(38,49)
    rx,ry=rng.uniform(28,44),rng.uniform(11,23)
    def leaf(x,y,w,h,t):
        u=(xx-x)*np.cos(t)+(yy-y)*np.sin(t)
        v=-(xx-x)*np.sin(t)+(yy-y)*np.cos(t)
        region=(u/w)**2+(v/h)**2<1
        colors=np.where(region[...,None],[57,134,73],[170,158,142])
        return (colors*rng.uniform(.72,1.23)).astype(np.uint8)
    a=leaf(cx,cy,rx,ry,angle)
    same_noise=rng.normal(0,1.2,2)
    drop=rng.uniform(3,17) if changed else 0
    b=leaf(cx+same_noise[0],cy+same_noise[1]+drop,rx,
           ry*(rng.uniform(.65,1.02) if changed else 1),angle+rng.normal(0,.05))
    return a,b
def dataset(n,seed):
    rng=np.random.default_rng(seed)
    y=rng.integers(0,2,n)
    x=np.stack([features(*map(mask,pair(rng,t))) for t in y])
    return x,y
def train():
    x,y=dataset(600,23)
    mean=x.mean(axis=0);std=x.std(axis=0);z=(x-mean)/std
    w=np.zeros(z.shape[1]);bias=0.
    for i in range(850):
        err=1/(1+np.exp(-np.clip(z@w+bias,-40,40)))-y
        w-=.22*(z.T@err/len(y)+.003*w);bias-=.22*err.mean()
    model=dict(mean=mean.tolist(),std=std.tolist(),weights=w.tolist(),bias=float(bias),
               features=['mask disagreement','absolute green fraction difference','normalised centroid shift'],
               provenance='synthetic single-ellipse pairs v1, 600 samples, seed 23')
    (here/'model.json').write_text(json.dumps(model,indent=2))
    x,y=dataset(200,74)
    pred=predict(x,model)>=.5
    print('Synthetic held-out pairs',len(y),'correct',int((pred==y).sum()),'FP',int((pred>y).sum()),'FN',int((pred<y).sum()))
    for name,img in zip(('baseline','revisit'),pair(np.random.default_rng(16),True)):
        Image.fromarray(img).save(here/(name+'.png'))
if __name__=='__main__':train()
