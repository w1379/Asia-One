"""Assemble the local, offline desktop walkthrough from verified baked assets."""
import json
from pathlib import Path
import shutil

SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[2]
CACHE=ROOT/'cache/v3/river_walk'
DEST=ROOT/'release/亚洲一号 - 成片与图片/绿荫两岸 · 桌面漫步'


def package():
    assets=CACHE/'assets'
    probes=json.loads((assets/'probes.json').read_text())
    names=['city.json','city.bin','mid.bin','mid.json','far.bin','far.json',
           'light.bin','light.json','ground.bin','ground.json','ground-light.bin','probes.json','mapped.bin','mapped.json','groups.json']
    names.extend(record['photo'] for record in json.loads((assets/'mapped.json').read_text()))
    for key in probes:
        names.append(key+'.jpg')
        if key!='horizon':
            names.append(key+'-range.png')
    files={assets/name:DEST/'assets'/name for name in names}
    files.update({SRC/name:DEST/name for name in ['walk.js','shading.js','index.html','serve.py','开始漫步.cmd']})
    three=CACHE/'tools/node_modules/three'
    files.update({three/'build'/name:DEST/'vendor'/name for name in ['three.core.js','three.module.js']})
    files[three/'LICENSE']=DEST/'vendor/LICENSE-three.txt'
    files[ROOT/'media/surfaces/granite_tile_diff_2k.jpg']=DEST/'stone.jpg'
    files[ROOT/'LICENSE']=DEST/'LICENSE'
    files[ROOT/'THIRD_PARTY.md']=DEST/'THIRD_PARTY.md'
    for notice in (ROOT/'LICENSES').glob('*'):
        if notice.is_file():
            files[notice]=DEST/'LICENSES'/notice.name
    for src,dest in files.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        pending=dest.with_name(dest.name+'.partial')
        shutil.copyfile(src,pending)
        pending.replace(dest)
    print(DEST, sum(p.stat().st_size for p in files.values()), 'bytes',flush=True)

if __name__=='__main__':
    package()
