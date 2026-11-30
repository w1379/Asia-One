"""Encountered water and the sprung response of the 16 m planing launch.

Four buoyant stations measure the passing surface. A damped response in
heave, pitch and roll is integrated at 120 Hz with a warm-up before frame 1.
World coordinates are the South Bank survey metres; +local Y is port.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import atan2, cos, exp, floor, hypot, pi, radians, sin, tau


def route(t):
    return 206 - 10.5*t, 128 + .78*t + 2.2*sin(t*.20)


@dataclass(frozen=True)
class WaveTrain:
    t: float
    nx: float
    ny: float
    wavelength: float
    speed: float
    amplitude: float
    length: float
    width: float
    phase: float

    @property
    def centre(self):
        return route(self.t)


WAVE_TRAINS = (
    WaveTrain(3.2,.62,-.78460,16.0,4.95,.215,14.,48.,-.68),
    WaveTrain(14.8,.44,-.8980,19.0,5.38,.195,16.,56.,.4),
    WaveTrain(24.9,.70,.71414,13.4,4.57,.095,12.,44.,-.35),
)

# nx, ny, propagation speed, wavelength, amplitude, phase (all in SI units).
WIND_RIPPLES = (
    (.84,.5426,4.4,12.4,.028,.61),
    (-.17,.9854,3.8,9.35,.018,1.84),
)


def train_sample(train,t,x,y):
    cx,cy = train.centre
    dx,dy = x-cx,y-cy
    u = dx*train.nx+dy*train.ny-train.speed*(t-train.t)
    v = -dx*train.ny+dy*train.nx
    envelope = exp(-.5*((u/train.length)**2+(v/train.width)**2))
    return train.amplitude*envelope*cos(tau*u/train.wavelength+train.phase),envelope


def surface(t,x,y):
    # The inherited capillary sheet supplies the shorter visible wavelets.
    # Two centimetric cross-winds keep the quieter reaches nearly settled.
    wind = sum(amp*cos(tau*(nx*x+ny*y-speed*t)/wavelength+phase)
               for nx,ny,speed,wavelength,amp,phase in WIND_RIPPLES)
    return wind + sum(train_sample(train,t,x,y)[0] for train in WAVE_TRAINS)


def station(t,longitudinal,port):
    x,y=route(t)
    dx,dy=-10.5,.78+.44*cos(.20*t)
    length=hypot(dx,dy)
    return (x+(dx*longitudinal-dy*port)/length,
            y+(dy*longitudinal+dx*port)/length)


def buoyancy(t):
    fore_l,fore_r,aft_l,aft_r = [surface(t,*station(t,u,v)) for u,v in
                                 ((4.0,1.6),(4.0,-1.6),(-3.6,1.6),(-3.6,-1.6))]
    centre=surface(t,*route(t))
    mean=.33*centre+.1675*(fore_l+fore_r+aft_l+aft_r)
    fore_aft=(fore_l+fore_r-aft_l-aft_r)*.5
    transverse=(fore_l+aft_l-fore_r-aft_r)*.5
    return (mean,.77*atan2(fore_aft,7.6),.64*atan2(transverse,3.2))


HZ=120
START=-6.
END=32.


@lru_cache(maxsize=1)
def history():
    dt=1/HZ
    position=list(buoyancy(START))
    velocity=[0.,0.,0.]
    rows=[]
    # Heave and pitch are stiff on the running plane. Roll settles more
    # slowly after the oblique crest passes under the opposite chine.
    axes=((tau*1.20,.69),(tau*.96,.66),(tau*.79,.63))
    for i in range(round((END-START)*HZ)+1):
        rows.append(tuple(position+velocity))
        target=buoyancy(START+(i+1)*dt)
        for j,(omega,damping) in enumerate(axes):
            acceleration=omega*omega*(target[j]-position[j])-2*damping*omega*velocity[j]
            velocity[j]+=acceleration*dt
            position[j]+=velocity[j]*dt
    return rows


def sample(t):
    rows=history()
    f=max(0,min(len(rows)-1,(t-START)*HZ))
    i=floor(f)
    a,b=rows[i],rows[min(i+1,len(rows)-1)]
    return tuple(v+(w-v)*(f-i) for v,w in zip(a,b))


def hull_pose(t):
    """Return heave in metres and bow-up pitch and port-up roll in radians."""
    heave,pitch,roll,*_=sample(t)
    return heave,pitch+radians(.58),roll


def wave_sample(t,side):
    """Return encountered water height (m) and fractional spray-rail impact."""
    # This is the forward chine, not the stemhead in front of the water.
    u,v=3.25,1.7*side
    x,y=station(t,u,v)
    water=surface(t,x,y)
    dt=1/HZ
    before=surface(t-dt,*station(t-dt,u,v))
    after=surface(t+dt,*station(t+dt,u,v))
    water_rate=(after-before)/(2*dt)
    heave,pitch,roll,dh,dp,dr=sample(t)
    closing=water_rate-(dh+u*dp+v*dr)
    immersion=water-(heave+u*pitch+v*roll)
    # Load arrives as a rising wave overtakes the unsettled side; a falling
    # surface cannot generate a fresh outward fan. The lee chine stays quieter.
    exposure=max((train_sample(tr,t,x,y)[1]*(tr.amplitude/.215)*(1 if tr.ny*side>0 else .58)
                  for tr in WAVE_TRAINS),default=0)
    onset=max(0,min(1,(immersion+.075)/.18))
    impact=max(0,min(1,(closing-.035)/.48))*(.5+.5*onset)*(.37+.63*exposure)
    return water,impact
