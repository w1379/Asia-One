"""Photograph the final scene and produce the poster and the standalone panorama."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import shutil
from PIL import Image


ROOT=Path(__file__).resolve().parents[2]
MASTER=ROOT/'masters/v2'
BLENDER=os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or 'blender'
SCENE=ROOT/'scenes/Asia One - Edition II.blend'
WORK='cache/v2/print_negatives'
PLATES={
    'A':('01_The_Weightless_City',634,6144,2858,96,'masters/v2'),
    'B':('02_Three_Suns_at_Dusk',175,4096,1906,88,'masters/v2'),
    'G':('03_Liangtan_Crossing',320,4096,1906,88,'masters/v2'),
    'D':('04_Along_the_Cloud_Axis',600,4096,1906,92,'masters/v2'),
    'E':('05_Jovian_Shadow',55,4096,1906,80,'masters/v2'),
    'P':('OneSheet',634,3200,4800,96,WORK),
    'J':('07_The_Inhabited_Wall',321,5600,3500,100,'masters/v2'),
    'H':('Spherical_negative',634,8192,4096,70,WORK),
}


def render(key):
    name,frame,w,h,samples,folder=PLATES[key]
    log=ROOT/'proofs/v2'/('print_'+key+'.log')
    log.parent.mkdir(parents=True,exist_ok=True);MASTER.mkdir(parents=True,exist_ok=True)
    with log.open('a',encoding='utf8') as f:
        subprocess.run([BLENDER,'-b',str(SCENE),'--python-exit-code','2','-P',
                    'production/v2/negative.py','--','still','--shots',key,'--frame',str(frame),
                    '--width',str(w),'--height',str(h),'--samples',str(samples),'--folder',folder,'--name',name],
                    check=True,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    negative=ROOT/folder/(name+'.png')
    with Image.open(negative) as image:
        assert image.size==(w,h);image.verify()
    if key=='P':
        subprocess.run([sys.executable,'production/v2/onesheet.py',str(negative),str(MASTER/'06_Asia_One_Poster.png'),
                        '--font-dir','media/fonts'],check=True,cwd=ROOT)
    if key=='H':
        jpg=MASTER/'08_The_Floating_Observatory.jpg'
        with Image.open(negative) as im:
            im.convert('RGB').save(jpg,quality=96,subsampling=0,optimize=True)
        subprocess.run([sys.executable,'production/v2/panorama.py',str(jpg),str(jpg.with_suffix('.html'))],
                        cwd=ROOT,check=True)
    print('PRINTED',key,negative,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--shots',default='ABGDEPJH')
    for k in ap.parse_args().shots:render(k)
