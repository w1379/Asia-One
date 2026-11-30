"""Replace the opening of the photographic review with a continuous, voice-free water bed."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from folio_review_sound import CITY, CREDIT, RATE, read_pcm, v


OUT = CITY/'folio_master'
REFERENCE = CITY/'folio_review/mix.wav'
FADE_START = 2.76
MATCH = 3.94


def water_bed(samples):
    # Measure only twelve broad, time-independent colour bands. No field
    # recording samples, phase, pitch contours or individual events are used.
    field = v.decode(v.WATER,45,6,'highpass=f=110,lowpass=f=2050')
    size = 4096
    blocks = np.lib.stride_tricks.sliding_window_view(field,size,axis=0)[::size//2]
    fft = np.fft.rfft(blocks*np.hanning(size),axis=-1)
    power = np.median(np.mean(abs(fft)**2,axis=1),axis=0)
    hz = np.fft.rfftfreq(size,1/RATE)
    boundaries = np.geomspace(95,2300,13)
    bands = np.array([np.mean(power[(hz>=a)&(hz<b)]) for a,b in zip(boundaries,boundaries[1:])])
    centres = np.sqrt(boundaries[:-1]*boundaries[1:])
    # Generate extra motion at both ends so the cut does not depend on FFT wrap.
    length = samples+2*RATE
    freq = np.fft.rfftfreq(length,1/RATE)
    resp = np.exp(np.interp(np.log(np.maximum(freq,1)),np.log(centres),.5*np.log(bands+1e-16)))
    resp /= np.sqrt(1+(128/np.maximum(freq,.001))**8)
    resp /= np.sqrt(1+(freq/1500)**10)
    rng = np.random.default_rng(617392)
    channels = []
    for _ in range(2):
        source = rng.normal(size=length)
        response = np.fft.irfft(np.fft.rfft(source)*resp,n=length)
        channels.append(v.level(response[RATE:RATE+samples],0))
    t = np.arange(samples)/RATE
    # The current undulates below the rate of syllables. The median spectral
    # colour stays fixed, with independent diffuse detail on the two sides.
    mid = channels[0]*(1+.07*np.sin(2*np.pi*(.25*t+.04))+.036*np.sin(2*np.pi*.43*t))
    side = channels[1]*(.42+.025*np.sin(2*np.pi*.31*t))
    stereo = v.level(np.column_stack((mid+side,mid-side)),-32.2)
    return stereo*v.curve([(0,0),(.20,1)],t)[:,None]


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    review=read_pcm(REFERENCE)
    first=round(FADE_START*RATE)
    end=round(MATCH*RATE)
    bed=water_bed(end)
    t=np.arange(first,end)/RATE
    progress=v.curve([(FADE_START,0),(MATCH,1)],t)[:,None]*np.pi/2
    bed[first:]=np.cos(progress)*bed[first:] + np.sin(progress)*review[first:end]/v.LIMIT
    pcm=review.copy()
    pcm[:end]=np.rint(bed*v.LIMIT).astype(np.int64)
    if np.abs(pcm).max()>=v.LIMIT:
        raise ValueError('24-bit overload')
    with TemporaryDirectory(dir=OUT) as temp:
        work=Path(temp)
        wav=work/'mix.wav'
        v.run(['ffmpeg','-v','error','-y','-f','s32le','-ar',str(RATE),'-ac','2','-i','-',
               '-metadata','title=亚洲一号 · 绿荫两岸','-metadata','comment='+CREDIT,'-c:a','pcm_s24le',str(wav)],
              (pcm.astype(np.int32)<<8).astype('<i4').tobytes())
        disk=read_pcm(wav)
        if not np.array_equal(disk,pcm) or not np.array_equal(disk[end:],review[end:]):
            raise ValueError('Decoded PCM or the rest of the mix changed')
        full=disk.astype(float)/v.LIMIT
        aac=work/'master.m4a'
        v.run(['ffmpeg','-v','error','-i',str(wav),'-c:a','aac','-b:a','320k',str(aac)])
        raw=v.run(['ffmpeg','-v','error','-i',str(aac),'-t','30','-f','f32le','-']).stdout
        decoded=np.frombuffer(raw,'<f4').reshape(-1,2)
        if len(decoded)!=len(disk):
            raise ValueError('AAC length mismatch')
        preview=work/'opening.m4a'
        v.run(['ffmpeg','-v','error','-i',str(aac),'-t','6','-map','0:a','-c:a','copy',
               '-movflags','+faststart',str(preview)])
        results={'frames':len(disk),'sample_rate':RATE,'channels':2,'pcm':v.scan(full),'aac_320k':v.scan(decoded),
                 'review_mix_sha256':hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
                 'mix_sha256':hashlib.sha256(wav.read_bytes()).hexdigest(),
                 'original_returns_seconds':FADE_START,'original_exact_from_seconds':MATCH,
                 'exact_stereo_frames':len(disk)-end,'exact_pcm_max_error_lsb':int(abs(disk[end:]-review[end:]).max())}
        for name,x in [('review',review/v.LIMIT),('master',full),('master_aac',decoded)]:
            opening=x[:first].astype(float)
            blocks=opening[round(.20*RATE):].reshape(-1,round(.01*RATE),2)
            levels=10*np.log10(np.mean(blocks**2,axis=(1,2))+1e-30)
            results[name+'_opening']={'peak_dBFS':round(float(20*np.log10(np.abs(opening).max())),2),
                'rms_dBFS':round(v.db_rms(opening),2),'loudest_10ms_dBFS':round(float(levels.max()),2),
                '10ms_p95_minus_p05_dB':round(float(np.percentile(levels,95)-np.percentile(levels,5)),2)}
        for sec in [FADE_START,MATCH]:
            i=round(sec*RATE)
            results[f'aac_boundary_{sec:g}s']=round(float(20*np.log10(abs(decoded[i]-decoded[i-1]).max())),2)
        (work/'measurements.json').write_text(json.dumps(results,indent=2),encoding='utf8')
        for deliverable in (preview,work/'measurements.json',wav):
            deliverable.replace(OUT/deliverable.name)
        print(json.dumps(results,indent=2),flush=True)


if __name__=='__main__':
    main()
