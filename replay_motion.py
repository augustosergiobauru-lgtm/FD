"""Visual interpolation only: never changes the simulation or its RNG."""
import math

def lerp(a,b,t):
    return [a[i]+(b[i]-a[i])*t for i in range(2)]

def bounded(p):
    return [max(0,min(105,p[0])),max(0,min(68,p[1]))]

def target(anchor,ball):
    # Keep tactical shape while shifting towards the ball.
    return bounded([anchor[0]+(ball[0]-52.5)*.22,
                    anchor[1]+(ball[1]-34)*.18])

def animate(frames, steps=12):
    if not isinstance(steps,int) or not 2<=steps<=120:
        raise ValueError('invalid frame count')
    previous={}
    ball=[52.5,34]
    score=[0,0]
    for frame in frames:
        end=bounded(frame['ball'])
        goals={e['player'] for e in frame['events'] if e['event']=='goal'}
        dest={k:target(v,end) for k,v in frame['players'].items()}
        for k in goals & dest.keys():
            dest[k]=[90 if end[0]>52.5 else 15,34]
        start={k:previous.get(k,v) for k,v in dest.items()}
        for n in range(1,steps+1):
            t=n/steps
            smooth=t*t*(3-2*t)
            yield dict(minute=frame['minute'],phase=t,
                players={k:lerp(start[k],v,smooth) for k,v in dest.items()},
                ball=lerp(ball,end,t),
                score=frame['score'][:] if n==steps else score[:],
                events=frame['events'] if n==steps else [])
        previous=dest
        ball=end
        score=frame['score'][:]

class Playback:
    def __init__(self,frames):
        self.frames=list(frames)
        self.cursor=0.
        self.speed=1
        self.paused=False
    def set_speed(self,speed):
        if speed not in (1,2,4,8): raise ValueError('invalid speed')
        self.speed=speed
    def tick(self,seconds):
        if not math.isfinite(seconds) or seconds<0: raise ValueError('invalid time')
        if not self.frames:return None
        if not self.paused:
            self.cursor=min(len(self.frames)-1,self.cursor+seconds*12*self.speed)
        return self.frames[int(self.cursor)]
