"""Rigid body plant for virtual testing only. SI units, ENU, body X forward."""
import numpy as np
from math import sin,cos,tan,sqrt
from mapping import wrap,rot
MASS=.86; G=9.81; RADIUS=.218
# Each column is the wrench from one motor. Illustrative thrust and torque coefficients.
MIX=np.array([[1,1,1,1],[.109,-.109,-.109,.109],[-.079,-.079,.079,.079],[.014,-.014,.014,-.014]])
IMIX=np.linalg.inv(MIX)
INERTIA=np.array([.0074,.0062,.0108])
class Body:
    def __init__(self,home,rng):
        self.pos=np.array([*home,0.]);self.vel=np.zeros(3);self.euler=np.zeros(3);self.rates=np.zeros(3)
        self.motors=np.zeros(4);self.energy=0.;self.peak=0.;self.touchdown=0.
        self.factor=rng.uniform(.98,1.02,4);self.mass=MASS*rng.uniform(.96,1.04)
    def tick(self,axy,yaw,zref,height,climb,wind,dt=.01):
        roll,pitch,psi=self.euler;P,Q,R=self.rates
        ax,ay=rot(-psi)@axy
        err=np.array([-ay/G-roll,ax/G-pitch,wrap(yaw-psi)])
        # Rate feedback abstracts a fast inner IMU loop. No global pose fed to navigation.
        alpha=np.clip(err*[175,175,22]-self.rates*[20,20,8],[-25,-25,-6],[25,25,6])
        torque=INERTIA*alpha
        az=max(-2.4,min(2.7,6*(zref-height)-4.4*climb))
        F=MASS*(G+az)/max(.8,cos(roll)*cos(pitch))
        cmd=np.clip(IMIX@np.array([F,*torque]),0,5.6)
        self.motors+=(cmd*self.factor-self.motors)*(1-np.exp(-dt/.037))
        T,t1,t2,t3=MIX@self.motors
        self.energy+=(16+9.6*sum(self.motors**1.5))*dt/3600
        self.peak=max(self.peak,float(max(self.motors)))
        ix,iy,iz=INERTIA
        self.rates+=dt*np.array([t1+(iy-iz)*Q*R,t2+(iz-ix)*P*R,t3+(ix-iy)*P*Q])/INERTIA
        cr,sr,cp,sp=cos(roll),sin(roll),cos(pitch),sin(pitch)
        self.euler+=dt*np.array([P+(Q*sr+R*cr)*tan(pitch),Q*cr-R*sr,(Q*sr+R*cr)/cp])
        self.euler[2]=wrap(self.euler[2])
        n=np.array([cos(psi)*sp*cr+sin(psi)*sr,sin(psi)*sp*cr-cos(psi)*sr,cr*cp])
        self.vel+=dt*(n*T/self.mass-[0.,0.,G]-.38*self.vel+wind)
        self.pos+=dt*self.vel
        if self.pos[2]<=0:
            self.touchdown=max(self.touchdown,-self.vel[2])
            self.pos[2]=0;self.vel[:]=0
class Sensors:
    def __init__(self,rng,origin):
        self.rng=rng;self.last=np.array(origin);self.heading=0.
        self.angles=np.arange(144)*(2*np.pi/144)
        self.reflectors=np.array([[.12,.8],[.12,4.4],[.12,7.5],[3.9,7.87],[7,7.87],[9.86,7.55],[9.86,3.95],[9.86,.45],[6.3,.12],[3.25,.12]])
    def flow(self,body):
        r=self.rng
        d=wrap(body.euler[2]-self.heading)
        delta=rot(-self.heading-d/2)@(body.pos[:2]-self.last)
        self.last=body.pos[:2].copy();self.heading=body.euler[2]
        return delta*1.002+r.normal(0,.0023,2),d+r.normal(.00013,.00078),body.pos[2]+r.normal(0,.004),body.vel[2]+r.normal(0,.012)
    def lidar(self,body,obstacles):
        p=body.pos[:2];a=body.euler[2]
        xy=np.array([np.cos(self.angles+a),np.sin(self.angles+a)]).T
        bounds=np.where(xy>0,[10.,8.],[0.,0.])
        length=((bounds-p)/np.where(abs(xy)<1e-9,1e-9,xy)).min(1)
        oc=np.array(obstacles);vec=oc[:,:2]-p
        b=xy@vec.T
        disc=b*b-(vec*vec).sum(1)+oc[:,2]**2
        near=np.where((b>0)&(disc>=0),b-np.sqrt(np.maximum(disc,0)),100)
        length=np.minimum(length,near.min(1))
        hits=[]
        for v in self.reflectors-p:
            if np.linalg.norm(v)>5.2:continue
            s=np.clip(vec@v/(v@v),0,1)
            if np.any(np.linalg.norm(vec-s[:,None]*v,axis=1)<oc[:,2]):continue
            hits.append(rot(-a)@v+self.rng.normal(0,.020,2))
        mask=(length>.05)&(length<4.4)
        noisy=length+self.rng.normal(0,.012,len(length))
        scan=(rot(-a)@xy[mask].T).T*noisy[mask,None]
        return scan,hits

