"""Planar EKF-SLAM with unlabelled reflector returns. Grid cells are 10 cm."""
from math import cos,sin,pi,hypot
from heapq import heappush,heappop
import numpy as np
import cv2
def rot(a):
    return np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
def wrap(a):return (a+pi)%(2*pi)-pi
def unit(a):
    d=hypot(*a)
    return a/max(.0001,d)
class Slam:
    def __init__(self,origin):
        self.x=np.array([*origin,0.],float)
        self.P=np.diag([.001**2,.001**2,.0001**2])
        self.corrections=0
    def predict(self,move,turn):
        d=rot(self.x[2]+turn/2)@move
        G=np.eye(len(self.x));G[:2,2]=(-d[1],d[0])
        self.x[:2]+=d;self.x[2]=wrap(self.x[2]+turn)
        self.P=G@self.P@G.T
        self.P[:3,:3]+=np.diag([.0025**2,.0025**2,.0009**2])
    def correct(self,z):
        # Cartesian return in scan coordinates. Associate only in separated layouts.
        R=rot(self.x[2]);u=R@z;hit=self.x[:2]+u
        M=self.x[3:].reshape(-1,2)
        Q=np.eye(2)*.021**2
        gap=np.linalg.norm(M-hit,axis=1)
        if not len(gap) or gap.min()>.40:
            G=np.zeros((2,len(self.x)))
            G[:,:2]=np.eye(2);G[:,2]=(-u[1],u[0])
            t=G@self.P
            self.P=np.block([[self.P,t.T],[t,t@G.T+Q]])
            self.x=np.r_[self.x,hit];return
        k=3+2*int(gap.argmin())
        H=np.zeros((2,len(self.x)))
        H[:,:2]=-R.T;H[:,k:k+2]=R.T
        pred=R.T@(self.x[k:k+2]-self.x[:2])
        H[:,2]=[pred[1],-pred[0]]
        U=self.P@H.T
        K=U@np.linalg.inv(H@U+Q)
        self.x+=K@(z-pred);self.x[2]=wrap(self.x[2])
        self.P-=K@U.T;self.P=.5*(self.P+self.P.T)
        self.corrections+=1
def cell(xy):
    return tuple(np.rint(np.array(xy)*10).astype(int))
class Map:
    def __init__(self):
        self.occ=np.zeros((81,101),np.uint8)
        self.rebuild()
    def observe(self,p,angle,scan):
        pts=np.rint(10*(p+(rot(angle)@scan.T).T)).astype(int)
        pts=pts[(pts[:,0]>=0)&(pts[:,0]<=100)&(pts[:,1]>=0)&(pts[:,1]<=80)]
        self.occ[pts[:,1],pts[:,0]]=1
        self.rebuild()
    def rebuild(self):
        # The operating envelope is a known geofence. Interior obstacles start unknown.
        field=1-self.occ;field[[0,-1],:]=0;field[:,[0,-1]]=0
        self.clear=cv2.distanceTransform(field,cv2.DIST_L2,5)/10
    def plan(self,start,goal):
        a,b=cell(start),cell(goal)
        heap=[(0,0,a)];seen={a:0};back={}
        while heap:
            _,g,p=heappop(heap)
            if seen.get(p)!=g:continue
            if p==b:
                result=[p]
                while p!=a:p=back[p];result.append(p)
                return np.array(result[::-1],float)/10
            x,y=p
            for dx,dy,d in MOVES:
                u,v=x+dx,y+dy
                if not (0<u<100 and 0<v<80):continue
                room=float(self.clear[v,u])
                if room<.54:continue
                cost=g+d*(1+.92*max(0,1.0-room))
                if cost>=seen.get((u,v),1e8):continue
                seen[u,v]=cost;back[u,v]=p
                heappush(heap,(cost+hypot(b[0]-u,b[1]-v),cost,(u,v)))
        return np.empty((0,2))
MOVES=[(i,j,hypot(i,j)) for i in (-1,0,1) for j in (-1,0,1) if i or j]
