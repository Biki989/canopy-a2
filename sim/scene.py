import math, cv2
import numpy as np
W,H=96,64
def scene(rng,objects):
    # x,y are image centres, size is full height for a planter or visible pole.
    # Occlusion, shade and the background are randomised in the training set.
    im=np.empty((H,W,3),np.uint8)
    im[:32]=rng.integers(145,220,3);im[32:]=rng.integers(75,150,3)
    shift=int(rng.integers(-9,10))
    for x in range(shift,110,21):cv2.line(im,(x,0),(x,33),(109,125,134),2)
    for x in range(-96,193,35):cv2.line(im,(48,29),(x+shift,63),(115,122,120))
    for y in (34,41,52):im[y:y+1]=(147,151,147)
    for c,x,y,h in sorted(objects,key=lambda p:p[3]):
        x,y,h=map(round,(x,y,h))
        if c==0:
            tone=int(rng.integers(70,142))
            cv2.rectangle(im,(x-h//4,y+h//8),(x+h//4,y+h//2),(156,87,57),-1)
            cv2.rectangle(im,(x-h//3,y+h//10),(x+h//3,y+h//5),(203,122,87),-1)
            for j in range(7):
                a=j*math.pi/3.5
                u=round(x+h*.215*math.cos(a));v=round(y-h*.16+h*.156*math.sin(a))
                cv2.ellipse(im,(u,v),(max(2,int(.196*h)),max(1,int(.135*h))),a*57,0,360,(33+j*6,tone+j*9,43+j*3),-1)
        else:
            r=max(2,round(.125*h))
            cv2.rectangle(im,(x-r,y-h//2),(x+r,y+h//2),(242,138,28),-1)
            for j in [-1,1]:
                t=y+j*h//5
                cv2.rectangle(im,(x-r,t-1),(x+r,t+1),(253,241,196),-1)
    return np.clip(im.astype(np.float32)*rng.uniform(.74,1.12)+rng.normal(0,3,im.shape),0,255).astype(np.uint8)
def camera(rng,pos,yaw,plants,posts,blind=False):
    obj=[]
    if blind:return np.zeros((H,W,3),np.uint8)
    for c,items in enumerate([plants,posts]):
        for x,y,*_ in items:
            dx=x-pos[0];dy=y-pos[1]
            d=math.cos(yaw)*dx+math.sin(yaw)*dy
            if d<.5 or d>4.6:continue
            u=48-59*(-math.sin(yaw)*dx+math.cos(yaw)*dy)/d
            v=32-59*(1.06-pos[2])/d
            h=min(62,59*(.78 if c==0 else 1.9)/d)
            if -12<u<108 and -10<v<74:obj.append((c,u,v,h))
    return scene(rng,obj)

