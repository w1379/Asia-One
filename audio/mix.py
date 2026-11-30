"""Rebuild the three unity-sum stems and stereo printmaster. Needs NumPy and ffmpeg."""
from pathlib import Path
import json
import math
import re
import subprocess
import numpy as np


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "sources"
RATE = 48000
LEN = RATE * 24
T = np.arange(LEN, dtype=np.float64) / RATE
random = np.random.default_rng(110045)


def gain(db):
    return 10 ** (np.asarray(db) / 20)


def envelope(pairs, times=T):
    """Smooth Hermite envelope through the given time/value keys."""
    tx, val = np.array(pairs).T
    ix = np.clip(np.searchsorted(tx, times) - 1, 0, len(tx) - 2)
    u = np.clip((times - tx[ix]) / (tx[ix+1] - tx[ix]), 0, 1)
    return val[ix] + (val[ix+1] - val[ix]) * (u*u*(3-2*u))


def phrase(start, attack, stop, release):
    return envelope([(start, 0), (start+attack, 1), (stop, 1), (stop+release, 0)])


def decode(file, start, duration, filters=None):
    args = ["ffmpeg","-v","error","-ss",str(start),"-i",str(SOURCE/file),"-t",str(duration)]
    if filters:
        args += ["-af", filters]
    args += ["-ar",str(RATE),"-ac","2","-f","f32le","-"]
    return np.frombuffer(subprocess.check_output(args), dtype="<f4").reshape(-1,2).astype(float)


def spectrum(signal, lo=0, hi=0):
    """Zero-phase broad shelves on a reflection-padded signal; accepts mono or stereo."""
    pad=min(int(RATE*.09),len(signal)-1)
    p=np.pad(signal, ((pad,pad),(0,0)) if signal.ndim==2 else (pad,pad),mode="reflect")
    n=len(p)
    f=np.maximum(np.fft.rfftfreq(n,1/RATE),.0001)
    response=np.ones_like(f)
    if lo:
        response /= np.sqrt(1+(lo/f)**6)
    if hi:
        response /= np.sqrt(1+(f/hi)**6)
    if p.ndim==2:
        response=response[:,None]
    a=np.fft.irfft(np.fft.rfft(p,axis=0)*response,n=n,axis=0)
    return a[pad:-pad]


def rms_normalise(a,db):
    return a*(gain(db)/(np.mean(a*a)**.5+1e-12))


def stereo_noise(lo,hi,db):
    m=rms_normalise(spectrum(random.normal(size=LEN),lo,hi),db)
    s=rms_normalise(spectrum(random.normal(size=LEN),lo,hi),db)
    return np.column_stack([m*.81+s*.50,m*.81-s*.50])


def position(mono, pan):
    angle=(np.clip(pan,-1,1)+1)*np.pi/4
    return np.column_stack([mono*np.cos(angle),mono*np.sin(angle)])


def width(signal,w):
    c=signal.mean(axis=1)
    s=(signal[:,0]-signal[:,1])*.5*w
    return np.column_stack([c+s,c-s])


def place(signal,offset):
    out=np.zeros((LEN,2))
    start=int(round(offset*RATE))
    count=min(len(signal),LEN-start)
    out[start:start+count]=signal[:count]
    return out


def reflections(dry, duration, decay, predelay, highcut, early):
    """Distinct stereo echo paths followed by two decorrelated diffuse energy fields."""
    count=int(RATE*duration)
    rt=np.arange(count)/RATE
    wet=np.zeros_like(dry)
    for channel in range(2):
        cloud=spectrum(random.standard_normal(count),110,highcut*(.97+.055*channel))
        cloud*=np.exp(-6.9*np.maximum(rt-predelay,0)/decay)
        cloud*=np.clip((rt-predelay)/.032,0,1)
        cloud*=.35/np.sqrt(np.sum(cloud*cloud))
        for delay,level in early:
            cloud[min(count-1,int(RATE*(delay+channel*.0037)))]+=level
        feed=dry[:,channel]*.82 + dry[:,1-channel]*.18
        n=1 << math.ceil(math.log2(len(feed)+count-1))
        wet[:,channel]=np.fft.irfft(np.fft.rfft(feed,n)*np.fft.rfft(cloud,n),n=n)[:LEN]
    return wet


def read_field(file,start,program,duration,level,low,high,w):
    take=decode(file,start,duration,f"highpass=f={low},lowpass=f={high}")
    take=width(rms_normalise(take,level),w)
    return place(take,program)


def score():
    raw=decode("Scott_Buckley_Beyond_These_Walls.mp3",360.80,24.001,
               "highpass=f=29,equalizer=f=190:t=q:w=1.1:g=-1.2")[:LEN]
    dark=spectrum(raw,0,430)
    air=envelope([(0,.17),(3.4,.31),(6,.39),(10.25,.40),(14.6,.70),(16.5,1),(24,1)])
    music=dark+(raw-dark)*air[:,None]
    panorama=envelope([(0,.75),(11,.76),(15,.88),(17.15,1.075),(24,1.075)])
    music=width(music,panorama)
    fader=envelope([(0,-62),(.45,-27),(2.3,-15),(4.65,-13.7),(5.7,-14.4),
                   (9.5,-14.3),(11.7,-11.2),(13.8,-8.7),(15.45,-6.3),
                   (16.65,-2.6),(18.25,-2.0),(20.4,-2.6),(21.85,-3.8),
                   (22.45,-7.9),(23.55,-32),(24,-80)])
    music*=gain(fader)[:,None]
    tail_send=music*phrase(19.2,.85,22.4,.55)[:,None]
    music+=reflections(tail_send,3.4,2.9,.062,3300,[(.10,.11),(.184,.085),(.27,.045)])*.73
    music*=envelope([(0,0),(.07,1),(23.43,1),(24,0)])[:,None]
    return music


def waterfront():
    pond=read_field("Pontoon_Marina.wav",42.10,4.86,7.08,-30.0,95,6400,1.02)
    pond*=phrase(4.86,.56,10.32,1.43)[:,None]
    crowd=read_field("Pedestrian_Voices.wav",.67,5.0,6.9,-31.5,300,3530,.83)
    crowd*=phrase(5,.60,10.31,1.53)[:,None]
    tram=read_field("Tram_Passing_02.wav",1.71,5.81,6.25,-29.3,72,3790,.84)
    tram*=phrase(5.81,.80,10.64,1.14)[:,None]
    local=pond+crowd+tram
    echos=reflections(local,1.35,1.12,.042,2050,[(.064,.12),(.099,.10),(.173,.069)])
    plaza=local+echos*.41
    # At the axis the near urban sounds have fallen away. The gallery itself still contains air.
    bed=stereo_noise(40,102,-37.5)+stereo_noise(180,1350,-41.5)
    drift=.90+.09*np.sin(T*.89)+.07*np.cos(T*.42)
    bed*=phrase(10.62,1.45,22.2,1.78)[:,None]*drift[:,None]
    return plaza+bed


def joint(t0,pan,level,pitch):
    t=np.maximum(0,T-t0)
    short=(T>=t0)*(1-np.exp(-t/.0024))
    modes=np.zeros(LEN)
    for fq,decay,amp in [(1,.086,1),(1.83,.074,.33),(3.15,.054,.20),
                         (5.57,.044,.08),(8.81,.027,.035)]:
        modes+=amp*np.sin(2*np.pi*fq*pitch*t)*np.exp(-t/decay)
    noise=spectrum(random.normal(size=LEN),550,2550)
    chip=(modes+noise*.56*np.exp(-t/.025))*short*gain(level)
    return position(chip,pan)


def effects():
    # Two partials of a distant public transit signal in the waterfront shot.
    s=np.zeros((LEN,2))
    for on,freq,a in ((7.59,783.99,-32.0),(7.95,1046.50,-34.0)):
        dt=np.maximum(0,T-on)
        env=(T>on)*(1-np.exp(-dt/.010))*np.exp(-dt/.42)
        bell=(np.sin(2*np.pi*freq*dt)+.23*np.sin(2*np.pi*freq*2.007*dt)*np.exp(-dt/.21))*env*gain(a)
        s+=position(bell,-.44)
    # Traction inverter heard through the car body, rising subtly as the camera gains height.
    frequency=envelope([(0,48),(10.47,48),(11.58,54),(12.7,65),(14.03,91),
                        (15.06,85),(15.85,57),(17,48),(24,48)])
    phase=2*np.pi*np.cumsum(frequency)/RATE
    motor=(np.sin(phase)*.67+np.sin(phase*2+.34*np.sin(.81*T))*.28+
           np.sin(phase*3+.13*np.sin(T))*.15+np.sin(phase*5+.5)*.067)
    motor+=.075*np.sin(phase*9+.36*np.sin(phase*2))
    motor*=phrase(10.47,1.35,15.18,1.73)*gain(-22.2)
    transit=s+position(motor,envelope([(0,-.22),(11.5,-.22),(14,.18),(16,.015),(24,0)]))
    carriage=stereo_noise(115,1480,-33.2)
    carriage*=phrase(10.87,1.16,14.86,1.28)[:,None]
    for on,pan,level,pitch in [(11.55,.27,-24.6,123),(12.61,-.29,-20.7,116),
                               (13.44,.25,-23.5,138),(14.13,-.24,-21.6,126),
                               (14.72,.26,-24.9,146),(15.19,-.17,-24.0,122),
                               (15.66,.09,-25.8,103)]:
        carriage+=joint(on,pan,level,pitch)
        carriage+=joint(on+.046,pan*.86,level-8.5,pitch*1.66)
    # Two air-pressure transients and a rounded magnetic release at the end of the lift ride.
    air=stereo_noise(560,4320,-32.4)
    air*=phrase(15.18,.39,15.72,1.09)[:,None]
    release=joint(15.91,-.12,-21.4,85)+joint(16.045,.22,-26.2,281)
    close=transit+carriage+air+release
    short=reflections(close,1.3,.96,.020,2800,[(.026,.19),(.056,.123),(.112,.078)])
    chamber=reflections((carriage+air+release)*phrase(14,.7,16.8,.65)[:,None],
                        3.9,3.40,.13,2280,[(.183,.16),(.31,.12),(.525,.07)])
    return close+short*.60+chamber*.70


def scan(audio):
    out=subprocess.run(["ffmpeg","-hide_banner","-f","f32le","-ar",str(RATE),"-ac","2","-i","-",
                        "-af","loudnorm=I=-18:TP=-1.5:LRA=12:print_format=json","-f","null","-"],
                       input=audio.astype("<f4").tobytes(),capture_output=True,check=True)
    data=re.findall(r"\{[^{}]*\}",out.stderr.decode("utf8",errors="ignore"))[-1]
    result=json.loads(data)
    return float(result["input_i"]),float(result["input_tp"]),float(result["input_lra"])


def write(name,data,title,comment="Asia One | Axial Gallery | 24 fps"):
    args=["ffmpeg","-v","error","-y","-f","f32le","-ar",str(RATE),"-ac","2","-i","-",
          "-map_metadata","-1","-metadata","title="+title,"-metadata","comment="+comment,
          "-c:a","pcm_s24le",str(HERE/(name+".wav"))]
    subprocess.run(args,input=data.astype("<f4").tobytes(),check=True)


if __name__=="__main__":
    tracks=[score(),waterfront(),effects()]
    mix=sum(tracks)
    integrated,peak,_=scan(mix)
    trim=min(-18.1-integrated,-1.5-peak)
    titles=("Music edit | Beyond These Walls, Scott Buckley","Ambience | Waterfront & gallery air",
            "Effects | Tram-stop cue, traction gear & gate")
    for name,a,title in zip(("music","ambience","effects"),tracks,titles):
        write(name,a*gain(trim),title)
    mix*=gain(trim)
    write("master",mix,"Asia One | Axial Gallery | Stereo printmaster",
          "Music: Beyond These Walls, Scott Buckley. CC BY 4.0. www.scottbuckley.com.au. Edited excerpt.")
    print("Master LUFS, dBTP, LRA",scan(mix),"common gain",round(trim,3))
    for start,end in [(0,5),(5,11),(11,16),(16,22),(22,24)]:
        sel=slice(start*RATE,end*RATE)
        segment=mix[sel]
        levels=[round(10*np.log10(np.mean((a[sel]*gain(trim))**2)+1e-15),2) for a in tracks]
        print(f"{start:02d}–{end:02d}s | LUFS {scan(segment)[0]} | "
              f"RMS dBFS per stem {levels} | stereo correlation {np.corrcoef(segment.T)[0,1]:.2f}")
