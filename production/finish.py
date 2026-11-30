"""Master the approved 3D negative into the stills, H.264 film and 10-bit master."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
BLENDER=os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or 'blender'
BLEND=ROOT/'scenes'/'Asia One.blend'
NEG=ROOT/'cache'/'negative_4k'
MASTER=ROOT/'masters'

def run_render(options,log):
    (ROOT/'proofs').mkdir(exist_ok=True,parents=True)
    with (ROOT/'proofs'/log).open('a',encoding='utf-8') as stream:
        subprocess.run([BLENDER,'-b',str(BLEND),'--python-exit-code','2','-P',
                        str(ROOT/'production'/'render.py'),'--',*map(str,options)],
                       cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,check=True)

def stills():
    for label,shot,frame,w,h,samples,dest in [
       ('01_The_Weightless_City','A',499,6144,2858,128,'masters'),
       ('02_Three_Suns_at_Dusk','B',183,4096,1906,96,'masters'),
       ('03_Along_the_Cloud_Axis','D',470,4096,1906,96,'masters'),
       ('04_The_High_Crossing','F',470,4096,1906,96,'masters'),
       ('05_Jovian_Shadow','E',64,4096,1906,96,'masters'),
       ('OneSheet_Negative','P',490,3200,4800,100,'cache')]:
        run_render(['--shot',shot,'--width',w,'--height',h,'--frames',frame,'--samples',samples,
                    '--still','--resume','--name',label,'--dest',dest],label+'.log')

def frames(start,stop):
    run_render(['--width',3840,'--samples',40,'--deep','--frames',f'{start}:{stop}',
                '--resume','--name','asia','--dest','cache/negative_4k'],f'negative_4k_{start}_{stop}.log')

def encode():
    (ROOT/'proofs').mkdir(exist_ok=True,parents=True)
    MASTER.mkdir(exist_ok=True,parents=True)
    for i in range(1,577):
        p=NEG/f'asia_{i:04d}.png'
        with p.open('rb') as stream:
            stream.seek(-12,2)
            if stream.read()[4:8]!=b'IEND':raise ValueError(f'Incomplete PNG: {p}')
    ff=shutil.which('ffmpeg') or 'ffmpeg'
    # AgX has already produced the display master. Preserve its graded code values
    # and use zscale for the RGB-to-YUV matrix, legal range and bit-depth conversion.
    vf_base=("ass=production/titles.ass,"
             "zscale=matrixin=gbr:transferin=709:primariesin=709:rangein=full:"
             "matrix=709:transfer=709:primaries=709:range=limited:dither=error_diffusion")
    source=[ff,'-y','-hide_banner','-loglevel','warning','-framerate','24','-start_number','1',
            '-i',str(NEG/'asia_%04d.png'),'-i',str(ROOT/'audio'/'master.wav'),'-map','0:v','-map','1:a',
            '-t','24','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-metadata','title=亚洲一号 / ASIA ONE','-metadata','artist=Asia One | Bunker Era 11',
            '-metadata','comment=Music: Beyond These Walls by Scott Buckley, CC BY 4.0. Edited excerpt. www.scottbuckley.com.au. Jupiter cloud map: NASA/JPL/Space Science Institute.']
    for fn,fmt,params in [
        ('Asia_One_Film.mp4','yuv420p',['-c:v','libx264','-preset','slow','-crf','15','-c:a','aac','-b:a','320k','-movflags','+faststart']),
        ('Asia_One_ProRes_422_HQ.mov','yuv422p10le',['-c:v','prores_ks','-profile:v','3','-vendor','apl0','-c:a','pcm_s24le'])]:
        with (ROOT/'proofs'/(fn+'.log')).open('w',encoding='utf-8') as log:
            temp=MASTER/('encoding_'+fn)
            subprocess.run([*source,'-vf','format=gbrp16le,'+vf_base+',format='+fmt,*params,str(temp)],
                           cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
            os.replace(temp,MASTER/fn)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('step',choices=['stills','frames','encode'])
    parser.add_argument('--start',type=int,default=1);parser.add_argument('--stop',type=int,default=576)
    options=parser.parse_args()
    if options.step=='stills':stills()
    elif options.step=='frames':frames(options.start,options.stop)
    else:encode()
