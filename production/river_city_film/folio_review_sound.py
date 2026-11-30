"""Rebuild the 30-second photographic review soundtrack without altering the earlier mixes."""
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT/'audio/river_film'
CITY = ROOT/'audio/river_city_film'
OUT = CITY/'folio_review'
spec = importlib.util.spec_from_file_location('asia_audio',ROOT/'audio/v2/mix.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
RATE, T = v.RATE, v.T
TAIL = round(18.4*RATE)
CREDIT = "'Origami' by Scott Buckley, CC BY 4.0, www.scottbuckley.com.au. Edited to picture."


def read_pcm(file):
    data = v.run(['ffmpeg','-v','error','-i',str(file),'-ar',str(RATE),'-ac','2','-f','s32le','-']).stdout
    return np.frombuffer(data,dtype='<i4').reshape(-1,2).astype(np.int64)//256


def stage(track, signal, at, attack, release):
    length=len(signal)/RATE
    t=np.arange(len(signal))/RATE
    v.insert(track,signal*v.window(0,attack,length-release,length,t)[:,None],at)


def take(name, source, length, lo, hi, rms, pan, width):
    data=v.decode(name,source,length,f'highpass=f={lo},lowpass=f={hi}')
    return v.place_field(v.level(data,rms),pan,width)


def prepare():
    original=read_pcm(OLD/'mix.wav')
    score=read_pcm(OLD/'music.wav')/v.LIMIT
    # Keep the same arrangement and sync throughout. Ride the exposed musical
    # accent at the new park cut, then return to unity on the same phrase.
    score*=v.gain(v.curve([(0,0),(1.35,0),(1.93,-3.8),(2.45,-3.8),(3.36,0)]))[:,None]
    effects=np.zeros_like(score)

    # One real pass of ferry wash contains the close bow rush. No synthetic
    # pump or hull hit follows the camera to the park.
    length=1.69
    t=np.arange(round(length*RATE))/RATE
    rush=take('Ferry_Foredeck.wav',102.32,length,210,4700,-25.5,0,.77)
    pan=v.curve([(0,-.26),(.52,-.04),(1.26,.22),(length,.26)],t)
    rush=v.place_field(rush,pan,.83)
    rush*=v.gain(v.curve([(0,.8),(.56,0),(1.19,-5.8),(length,-15)],t))[:,None]
    stage(effects,rush,0,.025,.40)
    # A single continuous soft shore bed keeps the park and architecture
    # connected. Leave the first three seconds free of foreground voices.
    basin=take(v.WATER,115.63,18.4,105,1120,-35.9,-.10,.83)
    stage(effects,basin,0,.10,.58)
    # Real park-side murmur sits behind the last part of the wide view.
    park=take(v.PEOPLE,30.06,2.28,195,830,-42.,.22,.75)
    stage(effects,park,3.15,.71,.57)
    # The existing exterior bed contains three overlapping distant groups.
    native_market=read_pcm(CITY/'market.wav')[round(12.5*RATE):round(15.5*RATE)]/v.LIMIT
    v.insert(effects,native_market*.86,5.58)
    # Buildings and the wide bridge are heard from the bank.
    road=take(v.TRAM,4.52,6.02,72,770,-36.8,.06,.65)
    stage(effects,road,8.53,.71,.88)
    crossing=take(v.WATER,100.24,6.31,125,1700,-34.6,-.16,.86)
    stage(effects,crossing,12.09,.69,.78)
    # Only the direct boat sound travels back over the river in the outside
    # view. Its limited bandwidth leaves the waterfront in the foreground.
    start,end=14.25,18.40
    jet=read_pcm(OLD/'waterjet.wav')[round(start*RATE):round(end*RATE)]/v.LIMIT
    jet=v.spectrum(jet,92,920)
    t=np.arange(len(jet))/RATE
    approach=v.curve([(0,-16.5),(1.12,-10.2),(2.12,-8.4),(3.27,-13.2),(end-start,-19)],t)
    jet=v.place_field(jet,v.curve([(0,-.25),(1.7,-.02),(end-start,.27)],t),.45)
    stage(effects,jet*v.gain(approach)[:,None],start,.36,.45)

    mix=score+effects
    # Join the original printmaster ahead of the frame-553 cut; copy its
    # 24-bit integers verbatim from that cut through the final sample.
    begin=round(18.04*RATE)
    blend=v.curve([(18.04,0),(18.4,1)])[begin:TAIL,None]
    mix[begin:TAIL]=mix[begin:TAIL]*(1-blend)+(original[begin:TAIL]/v.LIMIT)*blend
    pcm=np.rint(mix*v.LIMIT).astype(np.int64)
    pcm[TAIL:]=original[TAIL:]
    if np.abs(pcm).max()>=v.LIMIT:
        raise ValueError('PCM overload')
    return pcm,original


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    pcm,old=prepare()
    with TemporaryDirectory(dir=OUT) as temp:
        pending=Path(temp)/'mix.wav'
        v.run(['ffmpeg','-v','error','-y','-f','s32le','-ar',str(RATE),'-ac','2','-i','-',
               '-metadata','title=亚洲一号 · 绿荫两岸','-metadata','comment='+CREDIT,
               '-c:a','pcm_s24le',str(pending)],(pcm.astype(np.int32)<<8).astype('<i4').tobytes())
        disk=read_pcm(pending)
        if len(disk)!=1440000 or not np.array_equal(disk,pcm) or not np.array_equal(disk[TAIL:],old[TAIL:]):
            raise ValueError('Decoded PCM or the original ending has changed')
        signal=disk.astype(float)/v.LIMIT
        mastering=v.scan(signal)
        preview=Path(temp)/'delivery.m4a'
        v.run(['ffmpeg','-v','error','-i',str(pending),'-c:a','aac','-b:a','320k',str(preview)])
        data=v.run(['ffmpeg','-v','error','-i',str(preview),'-t','30','-f','f32le','-']).stdout
        encoded=np.frombuffer(data,'<f4').reshape(-1,2)
        if len(encoded)!=len(disk):
            raise ValueError('AAC duration mismatch')
        cuts=(0,1.7,5.4,8.8,12.3,14.3,18.4,23.2,30)
        rms={f'{a:g}-{b:g}':round(v.db_rms(signal[round(a*RATE):round(b*RATE)]),3) for a,b in zip(cuts,cuts[1:])}
        result=dict(pcm=mastering,aac=v.scan(encoded),frames=len(disk),tail_exact_stereo_frames=len(disk)-TAIL,
                    cut_RMS_dBFS=rms,mix_sha256=hashlib.sha256(pending.read_bytes()).hexdigest())
        print(json.dumps(result,indent=2),flush=True)
        pending.replace(OUT/'mix.wav')


if __name__=='__main__':
    main()
