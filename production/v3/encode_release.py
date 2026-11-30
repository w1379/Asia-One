"""Conform the display-referred 16-bit film negative and verify both streams."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import time
import uuid
import wave
from worker_process import OwnedProcess


BASE = 'Asia_One_Edition_III_Ultrawide_60p'
COMMENT = ('Music: Beyond These Walls by Scott Buckley (edited and synchronized), '
           'https://www.scottbuckley.com.au/library/beyond-these-walls/ ; '
           'https://creativecommons.org/licenses/by/4.0/ . '
           'Adapted city buildings: Project PLATEAU, MLIT, Japan (CC BY 4.0). '
           'Jupiter map: NASA/JPL/Space Science Institute. Full credits accompany the film.')


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def save_json(path, value):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')
    for attempt in range(7):
        try:os.replace(temp,path);return
        except PermissionError:
            if attempt==6:raise
            time.sleep(.02*2**attempt)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def validate_audio(audio, count, fps):
    with wave.open(str(audio),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes()) != (48000,2,3,count*48000//fps):
            raise ValueError(f'Expected matching 48 kHz stereo 24-bit PCM in {audio}')


def picture_filter(pix, count, fps, closing_fade=True):
    # Preserve the approved display-referred RGB values during the matrix,
    # range and sampling conversion. Open directly on the first exposure.
    end=min(round(.40*fps),max(1,count//3))
    graph=['setsar=1','format=gbrp16le','ass=production/v3/titles_en.ass:fontsdir=media/fonts','format=gbrp16le',
           'zscale=matrixin=gbr:transferin=709:primariesin=709:rangein=full:matrix=709:transfer=709:primaries=709:range=limited:dither=error_diffusion',
           f'format={pix}']
    if closing_fade:graph.append(f'fade=out:start_frame={count-1-end}:nb_frames={end}')
    return ','.join([*graph,f'format={pix}'])


def hevc_audio_settings(cuts,fps):
    cut_times=','.join(f'{i/fps:.8f}' for i,_ in cuts)
    return ['-c:v','libx265','-preset','slow','-crf','16','-profile:v','main10','-tag:v','hvc1','-x265-params','aq-mode=3:open-gop=0:log-level=warning','-force_key_frames',cut_times,'-forced-idr','1','-c:a','aac','-b:a','320k']


def verify(path, width, height, count, fps, prores, log, closing_fade=True):
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    v,a=streams['streams']
    video=(v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'],v['codec_name'],v['pix_fmt'],v['color_space'],v['color_transfer'],v['color_primaries'])
    expected=(width,height,str(count),f'{fps}/1','prores' if prores else 'hevc','yuv422p10le' if prores else 'yuv420p10le','bt709','bt709','bt709')
    if video!=expected or v.get('profile')!=('HQ' if prores else 'Main 10'):
        raise RuntimeError(f'Unexpected video stream: {video}, {v.get("profile")}')
    if (a['codec_name'],a['channels'],a['sample_rate']) != ('pcm_s24le' if prores else 'aac',2,'48000'):
        raise RuntimeError(f'Unexpected audio stream: {a}')
    # QuickTime's ProRes nclc atom stores primaries/transfer/matrix but no
    # full-range flag. Check the black endpoint of the closing fade.
    if v.get('color_range','unknown') not in (('tv','unknown') if prores else ('tv',)):
        raise RuntimeError('Unexpected video range tag')
    if closing_fade:
        from array import array
        # Seek half a frame before the final presentation timestamp to avoid rounding past it.
        seek = f'{(count - 1.5) / fps:.9f}'
        black=subprocess.check_output(['ffmpeg','-loglevel','error','-ss',seek,'-i',str(path),'-map','0:v:0','-vf','crop=16:16','-frames:v','1','-pix_fmt',v['pix_fmt'],'-f','rawvideo','-'])
        values=array('H');values.frombytes(black)
        if not values or max(abs(x-64) for x in values[:256])>4 or max(abs(x-512) for x in values[256:])>4:
            raise RuntimeError('Decoded closing black does not match limited-range 10-bit YCbCr 64/512/512')
    if any(abs(float(s['start_time']))>.00001 or abs(float(s['duration'])-count/fps)>.00002 for s in (a,v)):
        raise RuntimeError('Audio and video durations differ from the locked cut')
    result=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-xerror','-progress','pipe:1','-i',str(path),'-map','0:v:0','-map','0:a:0','-f','null','-'],stdout=subprocess.PIPE,stderr=log,check=True,text=True)
    last_frame=[x for x in result.stdout.splitlines() if x.startswith('frame=')][-1]
    if int(last_frame.split('=')[1])!=count or 'progress=end' not in result.stdout:
        raise RuntimeError(f'Full decode ended at {last_frame}')
    return streams


def encode(root, frames, release, state, width, height, count, fps, cuts, sequence_hash, prores, event):
    release.mkdir(exist_ok=True,parents=True)
    audio=root/'audio/v3/master.wav'
    titles=root/'production/v3/titles_en.ass'
    validate_audio(audio,count,fps)
    for executable in ('ffmpeg','ffprobe'):
        if shutil.which(executable) is None:raise RuntimeError(f'{executable} must be on PATH')
    fonts=sorted((root/'media/fonts').glob('*.*'))
    identity=fingerprint([sequence_hash,digest(audio),digest(titles),[(f.name,digest(f)) for f in fonts],digest(__file__),width,height,count,fps,cuts])
    wav_out=release/(BASE+'_PCM24.wav')
    if not wav_out.exists() or digest(wav_out)!=digest(audio):
        wav_temp=wav_out.with_suffix('.partial.wav')
        shutil.copyfile(audio,wav_temp)
        if digest(wav_temp)!=digest(audio):raise IOError('PCM copy checksum')
        os.replace(wav_temp,wav_out)
    duration=count/fps
    for editing in ([False,True] if prores else [False]):
        suffix='_ProRes_422_HQ.mov' if editing else '_HEVC.mp4'
        dest=release/(BASE+suffix)
        receipt=state/(dest.stem+'.json')
        old=read_json(receipt)
        if old.get('identity')==identity and dest.exists() and old.get('sha256')==digest(dest):
            event('already_verified',file=str(dest));continue
        # A minute of UHD ProRes HQ/60 is several GB. Scale a conservative 3 Gb/s envelope.
        min_bytes=(3_000_000_000 if editing else 180_000_000)*duration/8+256*1024**2
        if shutil.disk_usage(release).free<min_bytes:
            if editing:event('editing_master_deferred',reason='free disk below temporary encoding allowance');continue
            raise OSError('Insufficient free disk for HEVC and its verified temporary output')
        temp=dest.with_name(dest.stem+'.'+uuid.uuid4().hex[:10]+'.partial'+dest.suffix)
        if editing:
            pix='yuv422p10le';codec=['-c:v','prores_ks','-profile:v','3','-vendor','apl0','-c:a','pcm_s24le']
        else:
            pix='yuv420p10le';codec=hevc_audio_settings(cuts,fps)
        transfer=picture_filter(pix,count,fps)
        cmd=['ffmpeg','-hide_banner','-nostdin','-y','-loglevel','warning','-progress','pipe:1','-framerate',str(fps),'-start_number','0','-i',str(frames/'%05d.png'),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-filter_threads','5','-vf',transfer,*codec,'-pix_fmt',pix,'-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-ar','48000','-ac','2','-t',f'{duration:.9f}','-fps_mode','passthrough','-metadata','title=Asia One | Bunker Era, Year 11','-metadata','comment='+COMMENT,'-movflags','+faststart+write_colr',str(temp)]
        logfile=state/'logs'/(dest.stem+'.log')
        with logfile.open('ab') as log:
            event('encoding',file=str(dest),frame=0,total=count)
            with OwnedProcess(cmd,root,log,capture=True) as proc:
                for line in proc.stdout:
                    if line.startswith('frame='):event('encoding',file=str(dest),frame=int(line.partition('=')[2]),total=count)
                if proc.wait():raise RuntimeError(f'Encoding failed; see {logfile}')
            event('decode_check',file=str(dest))
            data=verify(temp,width,height,count,fps,editing,log)
        sha=digest(temp)
        if dest.exists():
            archive=state/'superseded';archive.mkdir(exist_ok=True)
            shutil.copyfile(dest,archive/(dest.stem+'.'+digest(dest)[:12]+dest.suffix))
        os.replace(temp,dest)
        save_json(receipt,{'identity':identity,'file':str(dest),'sha256':sha,'source_sequence_sha256':sequence_hash,'full_decode_frames':count,'streams':data['streams']})
        event('verified',file=str(dest),sha256=sha)
