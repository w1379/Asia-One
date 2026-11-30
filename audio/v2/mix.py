"""Edition II, 24 fps picture / 48 kHz stereo sound. Requires NumPy and FFmpeg.

Read ../sources, author the four stems, quantize them separately and sum the
stored integers to make an exactly reproducible 24-bit printmaster. Run from
any working directory. The first sample falls on picture frame 1.
"""
from pathlib import Path
import hashlib
import json
import math
import re
import subprocess
import numpy as np


HERE=Path(__file__).resolve().parent
SOURCES=HERE.parent/'sources'
RATE=48000
DURATION=30
FRAMES=RATE*DURATION
VALID_BITS=24
LIMIT=1<<(VALID_BITS-1)
T=np.arange(FRAMES,dtype=np.float64)/RATE
PI2=2*math.pi
MUSIC='Scott_Buckley_Beyond_These_Walls.mp3'
WATER='Pontoon_Marina.wav'
PEOPLE='Pedestrian_Voices.wav'
TRAM='Tram_Passing_02.wav'
# The camera on the south bank sees the eastbound consist cross left to right.
# Set to -1 when using the alternate reverse angle.
RAIL_DIRECTION=1
MUSIC_IN=352.952667
CUTS=((0.,4.5,'E / Jovian shadow'),(4.5,11.,'B / waterfront'),
      (11.,15.5,'G / railway bridge'),(15.5,21.,'C / lift'),
      (21.,30.,'A / axial silver'))
STEMS=('music','waterfront','railway','lift_and_gallery')
TITLES=('Music | Beyond These Walls | Scott Buckley (CC BY 4.0) | edit',
        'Sound | Waterfront, pedestrians, water and electric ferry',
        'Sound | Eastbound train, expansion joint and covered arch',
        'Sound | Lift machinery, guide rail and axis-gallery ventilation')


def run(cmd,data=None):
    return subprocess.run(cmd,input=data,capture_output=True,check=True)


def gain(db):
    return np.power(10.,np.asarray(db)/20.)


def db_rms(a):
    return float(10*np.log10(np.mean(a*a,dtype=np.float64)+1e-30))


def level(a,db):
    return a*gain(db-db_rms(a))


def curve(keys,t=T):
    key,values=np.asarray(keys,dtype=float).T
    index=np.clip(np.searchsorted(key,t,'right')-1,0,len(key)-2)
    f=np.clip((t-key[index])/(key[index+1]-key[index]),0,1)
    return values[index]+(values[index+1]-values[index])*f*f*(3-2*f)


def window(start,attack,release,end,t=T):
    return curve(((start,0),(attack,1),(release,1),(end,0)),t)


def insert(full,clip,sec):
    i=round(sec*RATE)
    n=min(len(clip),len(full)-i)
    full[i:i+n]+=clip[:n]


def stereo(source,width):
    mid=(source[:,0]+source[:,1])/2
    side=(source[:,0]-source[:,1])/2*width
    return np.column_stack((mid+side,mid-side))


def panorama(mono,pan):
    a=(np.clip(pan,-1,1)+1)*np.pi/4
    return np.column_stack((np.cos(a)*mono,np.sin(a)*mono))


def place_field(src,panning,width):
    # Keep the environmental side channel stationary while the main field moves.
    mid=src.mean(axis=1);side=(src[:,0]-src[:,1])*.5*width
    out=panorama(mid,panning)*math.sqrt(2)
    out[:,0]+=side;out[:,1]-=side
    return out


def decode(name,start,length,filters='anull',source_length=None):
    # Output duration follows the filter; atempo input must include the longer
    # source interval. No source recording is pitch-shifted.
    cmd=['ffmpeg','-v','error','-ss',f'{start:.8f}','-t',f'{source_length or length:.8f}',
         '-i',str(SOURCES/name),'-af',filters,'-ar',str(RATE),'-ac','2','-f','f32le','-']
    data=run(cmd).stdout
    return np.frombuffer(data,dtype='<f4').reshape(-1,2)[:round(length*RATE)].astype(float)


def spectrum(signal,lo,hi):
    edge=min(round(RATE*.070),len(signal)-1)
    pad=np.pad(signal,((edge,edge),(0,0)) if signal.ndim==2 else (edge,edge),mode='reflect')
    fr=np.fft.rfftfreq(len(pad),1/RATE)
    response=np.ones(len(fr),dtype=float)
    if lo:response/=np.sqrt(1+(lo/np.maximum(fr,.001))**8)
    if hi:response/=np.sqrt(1+(fr/hi)**8)
    if pad.ndim==2:response=response[:,None]
    filt=np.fft.irfft(np.fft.rfft(pad,axis=0)*response,n=len(pad),axis=0)
    return filt[edge:-edge]


def noise(n,lo,hi,rng):
    return level(spectrum(rng.normal(size=n),lo,hi),0.)


def er(source,diffusion,decay,predelay,color,paths,rng):
    """Stereo impulse response. Each early path has delay, amplitude and L/R skew."""
    n=int((decay+predelay)*RATE)
    tt=np.arange(n)/RATE
    output=np.zeros_like(source)
    m=1<<(len(source)+n-2).bit_length()
    for side in range(2):
        cloud=noise(n,120,color,rng)
        cloud*=np.exp(-6.91*np.maximum(0,tt-predelay)/decay)*np.clip((tt-predelay)/.019,0,1)
        cloud*=diffusion/(np.linalg.norm(cloud)+1e-13)
        for d,amp,skew in paths:
            dt=d+(.5-side)*skew
            cloud[round(dt*RATE)]+=amp
        feed=.82*source[:,side]+.18*source[:,1-side]
        output[:,side]=np.fft.irfft(np.fft.rfft(feed,m)*np.fft.rfft(cloud,m),m)[:len(feed)]
    return output


def music(rng):
    raw=decode(MUSIC,MUSIC_IN,30.02,'highpass=f=28,equalizer=f=183:t=q:w=1.15:g=-1.15')[:FRAMES]
    if len(raw)!=FRAMES:raise ValueError('Incomplete source score')
    broad=spectrum(raw,0,680)
    brightness=curve([(0,.22),(4.43,.42),(5.2,.43),(10.65,.48),(11.5,.39),(14.9,.36),
                      (15.66,.45),(18.84,.63),(20.49,.71),(21.00,.98),(21.48,1.0),
                      (25.55,1),(27.48,.77),(29.6,.58)])
    music=stereo(broad+(raw-broad)*brightness[:,None],curve([
        (0,.73),(3.9,.79),(10.8,.72),(16.0,.69),(20.2,.79),(21.15,.985),(24.1,.965),(25.75,.88),(26.35,.79),(27.20,.79),(28.1,.895),(30,.855)]))
    # The low synthesizer bed is mostly centred for theatre bass management.
    low=spectrum(music,0,135)
    music+=stereo(low,.34)-low
    fader=curve([(0,-69),(.32,-23),(1.25,-15.6),(3.47,-12.0),(4.48,-13.0),(5.3,-13.8),
                 (8.85,-14.0),(10.96,-15),(12.15,-16.8),(14.55,-15.6),(15.58,-13.4),
                 (17.32,-11),(18.92,-8.8),(20.45,-7.4),(20.82,-5.2),(21.0,-1.4),
                 (22.22,-1.2),(23.83,-1.7),(24.60,-2.5),(26.10,-3.6),(27.22,-7.8),
                 (28.17,-21),(28.80,-67),(30,-96)])
    music*=gain(fader)[:,None]
    onset_send=music*window(20.56,20.98,24.20,25.92)[:,None]
    end_send=music*window(24.43,25.22,27.89,28.33)[:,None]
    # The quiet final shot inherits the same note as the release. Reverberation
    # from an independent bus survives after the physical source edit at 28.8 s.
    music+=.46*er(onset_send,.28,1.61,.068,4010,[(.082,.13,.006),(.176,.10,-.012),(.264,.05,.021)],rng)
    music+=.86*er(end_send,.42,2.75,.094,3000,[(.137,.15,.014),(.25,.11,-.025),(.414,.073,.033)],rng)
    music*=curve([(0,0),(.07,1),(29.45,1),(30,0)])[:,None]
    return music


def waterfront(rng):
    field=np.zeros((FRAMES,2))
    dur=7.29
    clip=decode(WATER,40.64,dur,'highpass=f=73,lowpass=f=7000')
    t=np.arange(len(clip))/RATE
    water=place_field(level(clip,-29.0),curve([(0,.12),(2.4,.07),(5.63,-.13),(dur,-.16)],t),.83)
    insert(field,water*window(0,.45,6.25,dur,t)[:,None],4.34)
    crowd=decode(PEOPLE,1.29,6.84,'highpass=f=270,lowpass=f=3900,equalizer=f=1700:t=q:w=1.3:g=-1.3')
    t=np.arange(len(crowd))/RATE
    # The original stereo pedestrian group already crosses this image naturally.
    crowd=stereo(level(crowd,-29.1),.77)*window(0,.60,5.93,6.84,t)[:,None]
    insert(field,crowd,4.47)
    ferry=np.zeros_like(field)
    n=round(5.86*RATE);t=np.arange(n)/RATE
    rps=curve([(0,12.1),(1.41,14.1),(3.22,13.4),(5.86,11.55)],t)
    ph=PI2*np.cumsum(rps)/RATE
    # Electric shaft, four blades, water turbulence and a small asymmetry per
    # revolution. The source stays across the basin; the field lap is much closer.
    hum=.66*np.cos(4*ph)+.30*np.sin(8*ph+.16*np.sin(ph))+.16*np.sin(16*ph+1.12)
    spray=noise(n,215,1650,rng)*(.68+.22*np.sin(ph*4+.4)+.1*np.sin(ph))
    prop=level(hum,-36.3)+level(spray,-36.1)
    pan=curve([(0,-.51),(2.4,-.19),(4.50,.20),(5.86,.34)],t)
    insert(ferry,panorama(prop,pan)*window(0,.91,4.06,5.86,t)[:,None],5.11)
    field+=ferry
    field+=.51*er(field,.21,.87,.048,2500,[(.052,.13,.006),(.089,.09,-.011),(.157,.051,.024)],rng)
    # On G the listener is above the water. This is a separate, quieter take
    # with high frequencies occluded by the deck.
    distant=decode(WATER,64.3,5.25,'highpass=f=105,lowpass=f=1630')
    t=np.arange(len(distant))/RATE
    insert(field,stereo(level(distant,-36.0),.59)*window(0,.68,4.63,5.25,t)[:,None],10.73)
    return field


def impulse(duration,f0,modes,attack,grit,rng):
    tt=np.arange(round(duration*RATE))/RATE
    sig=np.zeros(len(tt))
    for multiple,level_,t60 in modes:
        sig+=level_*np.sin(PI2*f0*multiple*tt)*np.exp(-6.91*tt/t60)
    if grit:
        sig+=noise(len(tt),500,3500,rng)*grit*np.exp(-tt/.014)
    return sig*(1-np.exp(-tt/attack))


def railway(rng):
    line=np.zeros((FRAMES,2))
    duration=5.20
    original=decode(TRAM,1.74,duration,'atempo=1.51,highpass=f=64,lowpass=f=5270,equalizer=f=230:t=q:w=1.1:g=-1.4',
                    source_length=8.09)
    if RAIL_DIRECTION<0:original=original[:,::-1]
    tt=np.arange(len(original))/RATE
    traverse=curve([(0,-.56),(.88,-.50),(2.37,-.14),(3.69,.22),(5.20,.52)],tt)*RAIL_DIRECTION
    wagon=place_field(level(original,-23.45),traverse,.66)
    insert(line,wagon*window(0,.42,4.46,duration,tt)[:,None],10.83)
    bridge=np.zeros_like(line)
    modes=((1.,1.,.171),(2.37,.41,.124),(4.13,.20,.114),(7.11,.105,.061))
    # Real geometry has 20.43 m car spacing and four axle positions per car.
    # The sound edit covers four complete sets passing the same expansion joint.
    for car in range(4):
        for axle,offset in enumerate((0.,2.06,13.46,15.52)):
            dist=car*20.43+offset
            when=11.31+dist/19.1
            bend=curve([(0,-.42),(2.25,-.15),(4.28,.38)],np.asarray([when-11.22]))[0]*RAIL_DIRECTION
            ring=impulse(.27,126.+(axle%2)*4+car*1.3,modes,.0030,.07,rng)
            weight=(-29.3,-31.2,-28.9,-30.4)[axle]+(1.5 if car in (1,2) else -.5)
            insert(bridge,panorama(ring*gain(weight),bend),when)
            # A broad deck resonance rings beneath the wheels, at the physical
            # location of the bridge bearing, rather than moving with the train.
            under=impulse(.34,67.1,((1,.7,.30),(1.69,.35,.18),(3.28,.15,.105)),.007,0,rng)
            insert(bridge,panorama(under*gain(weight-6),-.09*RAIL_DIRECTION),when+.024)
    n=round(2.14*RATE);t=np.arange(n)/RATE
    railgrain=(noise(n,573,865,rng)*.66+noise(n,1210,1760,rng)*.29+noise(n,2630,3170,rng)*.05)
    railgrain*=.78+.11*np.sin(t*11)+.09*np.cos(t*18.6)
    flange=panorama(level(railgrain,-35.4),RAIL_DIRECTION*curve([(0,-.06),(2.14,.31)],t))
    insert(bridge,flange*window(0,.71,1.35,2.14,t)[:,None],13.28)
    direct=line+bridge
    iron=er(direct,.26,.90,.024,3700,[(.020,.16,.006),(.049,.113,-.010),(.084,.078,.013),(.135,.055,-.021)],rng)
    return direct+.66*iron


def lift(rng):
    car=np.zeros((FRAMES,2));strikes=np.zeros_like(car)
    n=round(6.16*RATE);t=np.arange(n)/RATE
    drive=curve([(0,43.1),(.58,48.6),(1.50,55.7),(3.18,76.1),(4.21,69.0),(5.12,52.9),(6.16,47.4)],t)
    ph=PI2*np.cumsum(drive)/RATE
    traction=.77*np.sin(ph)+.32*np.sin(2*ph+.28)+.16*np.sin(3*ph+.15*np.sin(.8*t))
    traction+=.063*np.sin(6*ph+.28*np.sin(ph*2))
    wheels=noise(n,110,1460,rng)*(.79+.10*np.sin(t*9.4)+.058*np.cos(t*17.5))
    sound=level(traction,-25.85)+level(wheels,-34.2)
    insert(car,panorama(sound,-.13)*window(0,.67,4.42,6.16,t)[:,None],15.32)
    for i,t0 in enumerate((15.87,16.72,17.48,18.12,18.70,19.24,19.80,20.40)):
        pan=(-.25 if i%2 else .25)
        overrun=.37 if i==7 else .27
        m=impulse(overrun,122+(i*17)%39,((1,.92,.14),(1.85,.42,.115),(3.18,.22,.086),(5.24,.076,.07)),.0034,.11,rng)
        insert(strikes,panorama(m*gain(-28.7+(1.5 if i in (2,4,6) else 0)),pan),t0)
        insert(strikes,panorama(m*.45*gain(-28.7),pan*.8),t0+.057)
    # Pneumatic damper closes over the last guide contact; there is no station
    # chime. The chamber expands only on the remaining mechanical tails.
    n=round(1.27*RATE);t=np.arange(n)/RATE
    valve=level(noise(n,430,3130,rng),-33.4)*window(0,.25,.45,1.27,t)
    insert(strikes,panorama(valve,-.24),20.05)
    seat=impulse(.54,78.0,((1,1,.33),(1.81,.26,.24),(3.6,.115,.19)),.005,.10,rng)
    insert(strikes,panorama(seat*gain(-25.9),.09),20.85)
    car+=strikes
    car+=.49*er(car,.22,.642,.019,2580,[(.022,.157,.005),(.043,.097,-.007),(.079,.071,.011)],rng)
    car+=.67*er(strikes*window(18.76,19.69,21.52,22.06)[:,None],.30,2.62,.137,2180,
                [(.159,.117,.020),(.277,.105,-.031),(.473,.071,.038)],rng)
    n=round(14.61*RATE);t=np.arange(n)/RATE
    mid=level(noise(n,45,128,rng),-43.2)+level(noise(n,260,1190,rng),-47.3)
    side=level(noise(n,230,788,rng),-47.8)
    air=np.column_stack((mid+side,mid-side))*(.93+.06*np.cos(t*.63))[:,None]
    # Near the last silver sun the diffuse gallery air occupies the decaying
    # score, without introducing a new foreground event.
    env=curve([(0,0),(1.24,.80),(4.65,.71),(6,.82),(8.8,.77),(11.4,.70),(13.18,.52),(14.61,0)],t)
    insert(car,air*env[:,None],15.39)
    return car


def scan(a):
    cmd=['ffmpeg','-hide_banner','-f','f32le','-ar',str(RATE),'-ac','2','-i','-',
         '-af','loudnorm=I=-18:TP=-1.5:LRA=12:print_format=json','-f','null','-']
    output=run(cmd,a.astype('<f4').tobytes()).stderr.decode(errors='replace')
    report=json.loads(re.findall(r'\{[^{}]+\}',output)[-1])
    return {k:float(report[v]) for k,v in (('LUFS-I','input_i'),('dBTP','input_tp'),('LRA_LU','input_lra'))}


def write(name,ints,title):
    i32=(ints.astype(np.int32)<<8).astype('<i4')
    note='Asia One / Edition II / 24 fps / programme start 00:00:00:00'
    if name in ('music','master'):note+=' / Beyond These Walls by Scott Buckley, CC BY 4.0, www.scottbuckley.com.au / edited'
    cmd=['ffmpeg','-v','error','-y','-f','s32le','-ar',str(RATE),'-ac','2','-i','-',
         '-map_metadata','-1','-metadata','title='+title,'-metadata','comment='+note,'-c:a','pcm_s24le',str(HERE/(name+'.wav'))]
    run(cmd,i32.tobytes())


def stored(name):
    path=HERE/(name+'.wav')
    probe=json.loads(run(['ffprobe','-v','error','-show_entries',
                          'stream=codec_name,channels,sample_rate,bits_per_raw_sample,duration_ts,time_base','-of','json',str(path)]).stdout)['streams'][0]
    expected={'codec_name':'pcm_s24le','sample_rate':'48000','channels':2,'time_base':'1/48000','duration_ts':1440000,'bits_per_raw_sample':'24'}
    if probe!=expected:raise ValueError('File format mismatch: '+str(probe))
    buf=run(['ffmpeg','-v','error','-i',str(path),'-ar',str(RATE),'-ac','2','-f','s32le','-']).stdout
    return (np.frombuffer(buf,dtype='<i4')>>8).reshape(-1,2)


def audit():
    master=stored('master');parts=[stored(name) for name in STEMS]
    residual=int(np.max(np.abs(sum(a.astype(np.int64) for a in parts)-master)))
    if residual:raise ValueError('Stem reconstruction error '+str(residual))
    a=master.astype(float)/LIMIT
    report=scan(a);report.update({'sample_rate':RATE,'stereo_sample_frames':len(a),'duration_seconds':len(a)/RATE,
          'picture_frames_24fps':len(a)//2000,'stem_sum_max_error_lsb':residual,
          'first_sample_l_r':master[0,:].tolist(),'last_sample_l_r':master[-1,:].tolist()})
    def phase(x):
        return {'correlation':round(float(np.corrcoef(x.T)[0,1]),4),
                'mono_fold_RMS_change_dB':round(db_rms(x.mean(axis=1))-db_rms(x),3)}
    report.update(phase(a))
    sections=[]
    for start,end,name in CUTS:
        sl=slice(round(start*RATE),round(end*RATE))
        region=a[sl];stat=scan(region)
        sections.append({'shot':name,'start_seconds':start,'end_seconds':end,
                         'first_sample_zero_based':sl.start,'first_picture_1_based':sl.start//2000+1,
                         'LUFS_I_section':stat['LUFS-I'],'peak_dBTP':stat['dBTP'],**phase(region),
                         'stem_RMS_dBFS':{k:round(db_rms(v[sl].astype(float)/LIMIT),1) for k,v in zip(STEMS,parts)}})
    report['shots']=sections
    half=[a[i:i+RATE//2] for i in range(0,len(a),RATE//2)]
    active=[phase(v) for v in half if db_rms(v)>-65]
    report['min_active_half_second_correlation']=min(v['correlation'] for v in active)
    report['worst_active_half_second_mono_change_dB']=min(v['mono_fold_RMS_change_dB'] for v in active)
    report['RMS_dBFS_last_second']=round(db_rms(a[-RATE:]),2)
    report['RMS_dBFS_last_50ms']=round(db_rms(a[-RATE//20:]),2)
    report['source_sha256']={n:hashlib.sha256((SOURCES/n).read_bytes()).hexdigest() for n in (MUSIC,PEOPLE,TRAM,WATER)}
    report['files_sha256']={n+'.wav':hashlib.sha256((HERE/(n+'.wav')).read_bytes()).hexdigest() for n in ('master',*STEMS)}
    (HERE/'measurements.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return report


def main():
    tracks=[fn(np.random.default_rng(seed)) for fn,seed in zip((music,waterfront,railway,lift),(352953,110045,193021,210500))]
    premix=scan(sum(tracks))
    trim=min(-18.2-premix['LUFS-I'],-1.5-premix['dBTP'])
    total=np.zeros((FRAMES,2),np.int64)
    for name,title,input_ in zip(STEMS,TITLES,tracks):
        out=np.rint(input_*gain(trim)*LIMIT).astype(np.int64)
        if np.abs(out).max()>=LIMIT:raise ValueError('Stem exceeds 24-bit ceiling: '+name)
        total+=out;write(name,out,title)
    if np.abs(total).max()>=LIMIT:raise ValueError('Printmaster exceeds ceiling')
    write('master',total,'Asia One / Edition II / stereo printmaster')
    metrics=audit()
    print('Programme',metrics['LUFS-I'],'LUFS;',metrics['dBTP'],'dBTP;',metrics['LRA_LU'],'LU; common trim',round(trim,2))
    for shot in metrics['shots']:print(shot['shot'],shot['LUFS_I_section'],shot['stem_RMS_dBFS'])


if __name__=='__main__':main()
