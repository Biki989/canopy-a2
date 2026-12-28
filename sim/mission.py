"""Autonomy integration test. Virtual sensors only. There is no vehicle transport."""
import argparse,base64,math,json,time
from pathlib import Path
import numpy as np
import cv2
from dynamics import Body,Sensors,RADIUS
from mapping import Map,Slam,unit,wrap,rot
from vision import Detector,camera
from policy import load
ROOT=Path(__file__).resolve().parent.parent
HOME=(1.15,1.15)
PLANTS=[(8.35,1.6,.34),(8.4,6.45,.34),(1.55,6.55,.34)]
GOALS=[(7.05,1.6,0),(7.1,6.45,0),(2.85,6.55,math.pi),(*HOME,0)]
SCENARIOS=['survey','detour','gust','reserve','lidar','camera']
def val(a):return np.round(a,3).tolist()
def clearance(pos,obs):
    x,y=pos
    return min(x,10-x,y,8-y,*[math.hypot(x-u,y-v)-r for u,v,r in obs])-RADIUS
def run(case,seed,det,record=False):
    rng=np.random.default_rng(seed)
    eye_rng=np.random.default_rng(seed+148)
    posts=[(4.4,1.43,.38),(7.02,4.04,.43),(4.83,6.34,.36),(1.97,3.94,.33),(4.8,3.95,.43)]
    posts=[(x+rng.uniform(-.16,.16),y+rng.uniform(-.15,.15),r) for x,y,r in posts]
    body=Body(HOME,rng);sensors=Sensors(rng,HOME);slam=Slam(HOME);grid=Map();governor=load()
    history=[];events=[];checks=[];photos=[];detected=[];errors=[];clock=0
    trim=np.zeros(2);state='Climb';job=0;route=np.empty((0,2));last_plan=-20;replans=0;fault='';confirm=[];hold_at=0
    energy=100;min_gap=9;zref=0;yaw=0.;v=np.zeros(2);aborted=False
    added=-1;outcome='Timeout';max_z=0;landing_rate=None;vision_count=0;speed=0.
    def log(msg):events.append([round(clock,1),msg])
    log('Mission accepted. Ascending to 1.05 m.')
    for tick in range(1101):
        clock=tick/10
        if case=='detour' and tick==31:
            posts.append((3.25,1.13,.44));added=clock;last_plan=-20
            log('Test injection · aisle barrier deployed.')
        lidar_ok=not(case=='lidar' and tick>=61)
        blind=case=='camera' and tick>=38
        if case=='reserve' and tick==143:
            fault='Reserve';log('Test injection · battery gauge forced to 22%.')
        energy=max(0,(22 if fault=='Reserve' else 100)-body.energy/32.56*100)
        obstacles=posts+PLANTS
        move,turn,height,climb=sensors.flow(body)
        slam.predict(move,turn)
        if lidar_ok:
            scan,features=sensors.lidar(body,obstacles)
            for pt in features:slam.correct(pt)
            grid.observe(slam.x[:2],slam.x[2],scan)
        else:scan=np.empty((0,2))
        est=slam.x[:2].copy();psi=slam.x[2]
        v=.24*v+.76*(rot(psi-turn/2)@move)*10
        errors.append(np.linalg.norm(body.pos[:2]-est))
        if tick%2==0:
            frame=camera(eye_rng,body.pos,body.euler[2],PLANTS,posts,blind)
            detected=det(frame);vision_count+=1
            if record and tick%4==0:
                enc=cv2.imencode('.jpg',frame[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,77])[1]
                photos.append([clock,base64.b64encode(enc).decode(),detected])
        if not lidar_ok and not aborted:
            state='Brake';aborted=True;fault='Lidar lost';hold_at=clock;route=np.empty((0,2))
            log('Lidar lost. Braking over the current floor position.')
        if energy<25 and job<3 and not aborted:
            state='Return';fault='Reserve';job=3;last_plan=-20;log('Reserve threshold crossed. Returning early.')
        goal=np.array(GOALS[job][:2]);d=np.linalg.norm(goal-est)
        vref=np.zeros(2);speed=0
        if state=='Climb':
            zref=min(1.05,zref+.047)
            if height>.94 and clock>2:
                state='Survey';log('Mapping active. Heading for plant A.')
        elif state in ('Survey','Return'):
            if tick-last_plan>=5 or len(route)==0:
                route=grid.plan(est,goal);last_plan=tick;replans+=1
            if not len(route):
                state='Brake';fault='Route blocked';aborted=True;hold_at=clock;log('No feasible corridor. Holding for a local landing.')
            else:
                # Pursue an inflated-map path, then regulate the terminal pose.
                nearest=np.linalg.norm(route-est,axis=1).argmin()
                target=route[min(nearest+5,len(route)-1)]
                if d<.58:target=goal
                direction=unit(target-est)
                room=np.min(np.linalg.norm(scan,axis=1),initial=4.4)
                speed=min(governor(d,room),1.1*d,1.03)
                vref=direction*speed
                # Independent braking envelope against live ranges.
                local=rot(-psi)@direction
                if len(scan):
                    along=scan@local
                    lateral=abs(scan[:,0]*local[1]-scan[:,1]*local[0])
                    forward=min(along[(along>0)&(lateral<.355)],default=5.)
                    vref*=min(1,max(0,(forward-.37)/.61))
                yaw=math.atan2(direction[1],direction[0]) if d>1.15 else GOALS[job][2]
                if d<.092 and np.linalg.norm(v)<.22:
                    hold_at=clock;route=np.empty((0,2))
                    if job<3:
                        state='Inspect';confirm=[];log('Holding for visual confirmation at '+('ABC'[job])+'.')
                    else:state='Land';log('Home reached. Descending.')
        elif state=='Inspect':
            vref=1.1*(goal-est);yaw=GOALS[job][2]+.097*math.sin(3*max(0,clock-hold_at-1.3))
            if tick%2==0:
                ok=[o for o in detected if o[0]==0 and abs(o[1]-48)<11 and o[3]>21]
                confirm=(confirm+[bool(ok and abs(wrap(yaw-psi))<.16)])[-8:]
                if sum(confirm)>=4 and confirm[-1] and clock-hold_at>=1:
                    letter='ABC'[job]
                    checks.append(dict(site=letter,t=clock,confidence=ok[0][4],temp=round(21+job*.7+rng.normal(0,.18),1),rh=round(64-3*job+rng.normal(0,1),1)))
                    log('Plant '+letter+' confirmed. Logged simulated climate sample.')
                    job+=1;state='Survey' if job<3 else 'Return';last_plan=-20
                    if job==3:log('Inspection complete. Returning to dock.')
                elif clock-hold_at>4:
                    state='Return';job=3;fault='No vision';last_plan=-20
                    log('Visual confirmation timed out. No sample saved. Returning.')
        elif state=='Brake':
            if clock-hold_at>1.2:state='Land';log('Local landing over a simulated clear floor.')
        elif state=='Land':
            if not aborted:vref=np.clip(1.1*(goal-est),-.18,.18)
            zref=max(-.085,zref-.031)
        # Disturbance rejection uses measured relative velocity only.
        trim=np.clip(.982*trim+.15*(vref-v),-1.3,1.3)
        axy=(vref-v)*2.55+trim
        if len(scan) and state in ('Survey','Return','Brake'):
            nearest=scan[np.argmin(np.linalg.norm(scan,axis=1))]
            distance=np.linalg.norm(nearest)
            if distance<.72:
                axy-=rot(psi)@unit(nearest)*min(1.05,3.2*(.72-distance))
        axy*=min(1,2.5/(np.linalg.norm(axy)+1e-6))
        if record and tick%2==0:
            history.append(dict(t=clock,p=val(body.pos),r=val(body.euler),e=val(slam.x[:3]),m=val(slam.x[3:].reshape(-1,2)),mode=state,
                v=round(float(np.linalg.norm(body.vel)),2),b=round(energy,2),s=round(float(speed),2),n=job,plan=val(route[::4]),
                hits=val((rot(psi)@scan[::3].T).T+est),err=round(float(errors[-1]),3),scan=lidar_ok,wind=case=='gust' and 5<=clock<8))
        wind=np.array([.06*math.sin(clock/2),.025,0.])
        if case=='gust' and 5<=clock<8:wind[1]+=1.15
        if case=='gust' and tick==50:log('Test injection · crosswind for three seconds.')
        for _ in range(10):
            body.tick(axy,yaw,zref,height,climb,wind)
            min_gap=min(min_gap,clearance(body.pos[:2],obstacles))
            max_z=max(max_z,body.pos[2])
        if min_gap<=0 or max_z>1.8:
            outcome='Collision' if min_gap<=0 else 'Altitude violation';log(outcome);break
        if state=='Land' and body.pos[2]<=0:
            landing_rate=round(float(body.touchdown),3)
            outcome='Local landing' if aborted else ('Early return' if fault else 'Completed')
            log(outcome+' · virtual motors off.')
            body.motors[:]=0
            if record:
                history.append(dict(history[-1],t=round(clock+.1,2),p=val(body.pos),r=[0.,0.,float(body.euler[2])],v=0.,mode='Disarmed'))
            break
    end_error=float(np.linalg.norm(body.pos[:2]-HOME))
    expected={'lidar':'Local landing','reserve':'Early return','camera':'Early return'}.get(case,'Completed')
    passed=bool(outcome==expected and min_gap>.07 and landing_rate is not None and landing_rate<.65 and (aborted or end_error<.25) and
         (len(checks)==3 if expected=='Completed' else (fault=={'lidar':'Lidar lost','reserve':'Reserve','camera':'No vision'}[case] and len(checks)<3)))
    metric=dict(case=case,seed=seed,passed=passed,outcome=outcome,fault=fault,seconds=round(clock+.1,1),samples=len(checks),min_gap_m=round(float(min_gap),3),
        home_error_m=round(end_error,3),slam_rmse_m=round(float(np.mean(np.square(errors))**.5),3),vertical_contact_mps=landing_rate,energy_Wh=round(body.energy,3),max_z_m=round(float(max_z),3),replans=replans,updates=slam.corrections,frames=vision_count)
    return dict(metric=metric,plants=PLANTS,posts=posts,added=added,home=HOME,goals=GOALS,checks=checks,events=events,track=history,photos=photos)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--repeat',type=int,default=1);p.add_argument('--case',choices=SCENARIOS);p.add_argument('--output',default='runs');p.add_argument('--record',action='store_true');a=p.parse_args()
    det=Detector();results=[];folder=ROOT/a.output;folder.mkdir(parents=True,exist_ok=True)
    for s in range(a.seed,a.seed+a.repeat):
        for name in ([a.case] if a.case else SCENARIOS):
            record=a.record and s==a.seed
            report=run(name,s,det,record);m=report['metric'];results.append(m)
            print(s,name,m['outcome'],m['seconds'],m['samples'],'gap',m['min_gap_m'],'home',m['home_error_m'],'rmse',m['slam_rmse_m'],'contact',m['vertical_contact_mps'],m['passed'],flush=True)
            if record:(folder/(name+'.json')).write_text(json.dumps(report,separators=(',',':')))
    (folder/'results.json').write_text(json.dumps(results,indent=1))
    print('PASS',sum(m['passed'] for m in results),'/',len(results))




