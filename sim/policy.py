"""Q-learning speed governor trained in a separate one-dimensional approach task."""
import math,random,json
from pathlib import Path
import numpy as np
FILE=Path(__file__).with_name('policy.json')
ACTIONS=[.22,.48,.76,1.08]
def state(d,c):
    return sum(d>i for i in (.25,.5,.95,1.6)),sum(c>i for i in (.65,.90,1.25))
def train():
    r=random.Random(44)
    q=np.zeros((5,4,4));visits=np.zeros_like(q)
    for episode in range(9000):
        d=r.uniform(.12,5.5);c=r.uniform(.48,1.6)
        for step in range(130):
            i,j=state(d,c)
            a=r.randrange(4) if r.random()<.20 else int(q[i,j].argmax())
            v=ACTIONS[a]
            # Reward progress, penalize approaching too fast for available room.
            target=min(math.sqrt(1.3*max(.015,d-.04)),.22+max(c-.5,0)*1.2,1.08)
            d-=v*.20
            gain=.7*v-.14*v**2-6*max(0,v-target)**2
            if d<.07:gain+=.6-4*max(.0,v-.29)**2
            c=max(.48,min(1.6,c+r.uniform(-.10,.10)))
            y=gain+(.0 if d<.07 else .75*max(q[state(d,c)]))
            visits[i,j,a]+=1
            q[i,j,a]+=max(.012,1/(1+.035*visits[i,j,a]))*(y-q[i,j,a])
            if d<.07:break
    FILE.write_text(json.dumps(dict(training_episodes=9000,actions=ACTIONS,q=q.round(4).tolist(),policy=q.argmax(-1).tolist()),indent=1))
    print('Learned speed by distance and available room');print(np.array(ACTIONS)[q.argmax(-1)])
def load():
    data=json.loads(FILE.read_text())
    def choose(d,c):
        i,j=state(d,c);return data['actions'][data['policy'][i][j]]
    return choose
if __name__=='__main__':train()
