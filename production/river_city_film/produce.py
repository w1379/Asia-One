"""Render the city-led cut in passes, then encode its 1080p release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from finish import ROOT, SCENE, MASTER, NEGATIVE, encode

sys.path.append(str(ROOT/'production/river_film'))
from run import job_lock

CACHE = ROOT/'cache/river_city_film'
PROOFS = ROOT/'proofs/river_city_film'
BLENDER = os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or 'blender'
ALL = list(range(1,901))


def expose(label,folder,indices,width,samples):
    args = [BLENDER,'-b',str(SCENE),'--python-exit-code','1','-P',
            str(ROOT/'production/river_film/render.py'),'--','--folder',str(folder),
            '--width',str(width),'--samples',str(samples),'--frames',','.join(map(str,indices))]
    log = CACHE/f'{label}.log'
    for attempt in range(3):
        with log.open('ab',buffering=0) as f:
            f.write(f'\n{time.ctime()} {label} attempt {attempt+1}\n'.encode())
            result = subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        if result.returncode==0:
            return
        if attempt<2:
            time.sleep(12)
    raise RuntimeError(f'Render failed; see {log}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('edit','motion','samples','negative','all'),default='all')
    opts = parser.parse_args()
    with SCENE.open('rb') as src:
        digest = hashlib.file_digest(src,'sha256').hexdigest()
    audit = json.loads((PROOFS/'scene-audit.json').read_text(encoding='utf8'))
    if audit['failures'] or audit['sha256']!=digest:
        raise ValueError('Recheck the saved city scene before rendering')
    cuts = audit['cuts']
    folder = PROOFS/('motion-'+digest[:12])
    CACHE.mkdir(parents=True,exist_ok=True)
    with job_lock(CACHE/'render.lock'):
        if opts.stage in ('edit','all'):
            opening=list(range(1,97))
            expose('opening',folder,opening,704,10)
            clip=PROOFS/'绿荫两岸 - 从快艇到钟楼.mp4'
            pending=clip.with_suffix('.partial.mp4')
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-framerate','30',
                            '-start_number','1','-i',str(folder/'%04d.png'),'-i',str(ROOT/'audio/river_city_film/mix.wav'),
                            '-t','3.2','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
                            '-c:a','aac','-b:a','256k','-movflags','+faststart',str(pending)],
                           cwd=ROOT,check=True)
            os.replace(pending,clip)
            indices = sorted(set(opening) | set(range(1,901,3)) | set(cuts) | {i-1 for i in cuts if i>1} | {900})
            expose('review',folder,indices,704,10)
            encode(folder,PROOFS/'绿荫两岸 - 30秒剪辑审片.mp4',indices)
        if opts.stage in ('motion','all'):
            expose('full-motion',folder,ALL,704,10)
            encode(folder,PROOFS/'绿荫两岸 - 全帧有声预览.mp4',ALL)
        if opts.stage in ('samples','negative','all'):
            frontage = json.loads((PROOFS/'frontage-audit.json').read_text(encoding='utf8'))
            if frontage['sha256']!=digest or len(frontage['frames'])!=900 or frontage['visible_frame_count']:
                raise ValueError('Check the marked street and waterfront surfaces before final photography')
        if opts.stage in ('samples','all'):
            samples = sorted({frame for first,last in zip(cuts,cuts[1:]+[901])
                              for frame in range((first+last)//2-2,(first+last)//2+3)})
            expose('samples',NEGATIVE,samples,1920,96)
        if opts.stage in ('negative','all'):
            expose('negative',NEGATIVE,ALL,1920,96)
            encode(NEGATIVE,MASTER,ALL,master=True)


if __name__ == '__main__':
    main()
