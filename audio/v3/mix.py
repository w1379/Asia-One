"""Recut the theatrical stems around the changed shuttle and West Court."""
from pathlib import Path
import importlib.util
import json
import subprocess
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('prior_mix',ROOT/'audio/v2/mix.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
R=v.RATE
def stems():
    tracks={name:v.stored(name).astype(np.float64)/v.LIMIT for name in v.STEMS}
    t=v.T;rng=np.random.default_rng(109405)
    # The camera's passing cabin transmits a pressure-floor vibration. Bass has
    # a short attack; the station itself is inaudible in the exterior vacuum.
    n=round(4.08*R);st=np.arange(n)/R
    pitch=v.curve([(0,87),(.43,85),(.82,66),(1.55,49),(4.08,38)],st)
    ph=2*np.pi*np.cumsum(pitch)/R
    sound=.56*np.sin(ph)+.11*np.sin(2*ph+.15)+.047*np.sin(ph*3+.2)
    sound+=v.noise(n,85,380,rng)*.16
    envelope=v.curve([(0,0),(.18,.12),(.43,1),(.77,.88),(1.36,.27),(2.50,.072),(4.08,0)],st)
    cue=np.zeros_like(tracks['music'])
    cue[:n]=v.panorama(v.level(sound,-29.2)*envelope,v.curve([(0,.64),(.49,.50),(1.10,.38),(4.08,.06)],st))
    # The hydrophone-like lap and the close crowd recede across the 8.5 s cut.
    old=tracks['waterfront'];distant=v.spectrum(old,55,1300)
    cross=v.curve([(0,0),(8.40,0),(8.72,1),(10.7,1),(11.75,0),(30,0)])
    tracks['waterfront']=old*(1-cross[:,None])+v.stereo(distant,.49)*(.27*cross[:,None])
    n=round(3.32*R);st=np.arange(n)/R
    breath=v.noise(n,170,860,rng)*.55+v.noise(n,65,220,rng)*.45
    roof=v.place_field(np.column_stack((breath,np.roll(breath,35))),-.36,.43)
    v.insert(cue,v.level(roof,-44)*v.window(0,.39,2.53,3.32,st)[:,None],8.31)
    # Two grains of canvas settling on the line, below the balcony rail.
    for at,pan,amp in ((8.81,-.57,-40.7),(9.57,-.51,-42.8)):
        n=round(.32*R);tt=np.arange(n)/R
        cotton=v.noise(n,900,2550,rng)*(.45+.14*np.cos(53*tt)+.055*np.sin(191*tt))
        v.insert(cue,v.panorama(v.level(cotton,amp)*v.window(0,.065,.10,.32,tt),pan),at)
    # Pre-lap the train under the terrace before the perspective drops beside the steel arch.
    distant_train=v.decode(v.TRAM,1.74,2.42,'highpass=f=65,lowpass=f=870')
    tt=np.arange(len(distant_train))/R
    v.insert(cue,v.place_field(v.level(distant_train,-36.3),.30,.42)*v.window(0,.66,1.82,2.42,tt)[:,None],9.22)
    tracks['shuttle_and_terrace']=cue
    return tracks
def save(name,samples):
    comments='Asia One / Edition III / 60 fps / 00:00:00:00'
    if name in ('music','master'):comments+=' / Beyond These Walls by Scott Buckley, edited, CC BY 4.0'
    v.run(['ffmpeg','-v','error','-y','-f','s32le','-ar','48000','-ac','2','-i','-','-c:a','pcm_s24le',
           '-metadata','title=Asia One / '+name,'-metadata','comment='+comments,str(HERE/(name+'.wav'))],
          (samples.astype(np.int32)<<8).astype('<i4').tobytes())
if __name__=='__main__':
    tracks=stems();total=np.zeros((v.FRAMES,2),np.int64)
    for name,arr in tracks.items():
        q=np.rint(v.LIMIT*arr).astype(np.int64);save(name,q);total+=q
    assert np.max(np.abs(total))<v.LIMIT
    save('master',total)
    v.HERE=HERE
    residual=np.abs(v.stored('master').astype(np.int64)-sum(v.stored(n).astype(np.int64) for n in tracks)).max()
    assert residual==0
    stats=v.scan(total.astype(float)/v.LIMIT);stats.update(stereo_sample_frames=len(total),fps=60,picture_frames=1800,stem_error_lsb=int(residual))
    (HERE/'measurements.json').write_text(json.dumps(stats,indent=2),encoding='utf8');print(stats)
