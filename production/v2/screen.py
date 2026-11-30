"""Encode and verify the 30-second subtitled screening copy from the Cycles images."""
from pathlib import Path
import json
import os
import subprocess


ROOT=Path(__file__).resolve().parents[2]
IMAGES=ROOT/'cache/v2/review30'
OUTPUT=ROOT/'review/Asia_One_Edition_II_1080p30.mp4'


def run():
    for i in range(900):
        with (IMAGES/('%04d.jpg'%i)).open('rb') as f:
            f.seek(-2,2)
            if f.read()!=bytes((255,217)):raise ValueError(f'Incomplete frame {i}')
    tmp=OUTPUT.with_name(OUTPUT.stem+'_encoding.mp4')
    vf=('scale=1920:892:flags=lanczos,setsar=1,format=gbrp16le,ass=production/v2/titles.ass:fontsdir=media/fonts,format=gbrp16le,'
        'zscale=matrixin=gbr:transferin=709:primariesin=709:rangein=full:'
        'matrix=709:transfer=709:primaries=709:range=limited:dither=error_diffusion,'
        'format=yuv420p,fade=t=in:st=0:d=0.25,fade=t=out:st=29.56:d=0.44,pad=1920:1080:0:94:color=black')
    cmd=['ffmpeg','-nostdin','-y','-loglevel','warning','-framerate','30','-start_number','0',
         '-i',str(IMAGES/'%04d.jpg'),'-i',str(ROOT/'audio/v2/master.wav'),'-map','0:v:0',
         '-map','1:a:0','-vf',vf,'-filter_threads','5','-c:v','libx264','-preset','slow',
         '-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-ar','48000',
         '-ac','2','-t','30','-movflags','+faststart','-color_range','tv',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-metadata','title=亚洲一号 / ASIA ONE — 掩体纪元11年',
         '-metadata','comment=Beyond These Walls by Scott Buckley, edited, CC BY 4.0, www.scottbuckley.com.au. Adapted 3D buildings: Project PLATEAU, MLIT, Shinjuku, Tokyo, CC BY 4.0, www.mlit.go.jp/plateau/. Jupiter map: NASA/JPL/Space Science Institute. Full credits accompany the film.',str(tmp)]
    subprocess.run(cmd,cwd=ROOT,check=True)
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                             '-show_format','-of','json',str(tmp)]))
    v,a=data['streams']
    assert (v['width'],v['height'],v['avg_frame_rate'],v['nb_frames'])==(1920,1080,'30/1','900')
    assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2)
    assert abs(float(a['duration'])-30)<.001 and abs(float(v['duration'])-30)<.001
    # Decode the full video and both stereo channels before committing the file.
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-i',str(tmp),
                    '-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
    os.replace(tmp,OUTPUT)
    report=ROOT/'proofs/v2/review30_streams.json'
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(OUTPUT)


if __name__=='__main__':run()
