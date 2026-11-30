"""Reopen the saved city edit and test the cameras at all 900 exposure times."""
import hashlib
import json
from pathlib import Path
import sys
import wave

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'production/river_city_film'),str(ROOT/'production/river_film'),str(ROOT/'production/v3')]
from build import CUTS
from check_scene import resources
from river_ward.common import point


def main():
    source=Path(bpy.data.filepath)
    scene=bpy.context.scene
    failures=[]
    with source.open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    clips=sorted((m.frame,m.camera.name) for m in scene.timeline_markers if m.camera)
    report=dict(scene=source.name,sha256=sha,cuts=[n for n,cam in clips],failures=failures,shots=[])
    if report['cuts']!=[f for f,_,_,_ in CUTS] or (scene.frame_start,scene.frame_end,scene.render.fps)!=(1,900,30):
        failures.append('Incorrect picture cut points')
    if (scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)!=(1920,1080,100):
        failures.append('Native film gate mismatch')
    resources(report,failures)
    strips=[s for s in scene.sequence_editor.strips if s.type=='SOUND']
    expected_mix=(ROOT/'audio/river_city_film/mix.wav').resolve()
    if (len(strips)!=1 or strips[0].frame_final_start!=1 or strips[0].frame_final_end!=901
            or strips[0].mute or Path(bpy.path.abspath(strips[0].sound.filepath)).resolve()!=expected_mix):
        failures.append('The city soundtrack is not bound to the cut')
    with wave.open(str(ROOT/'audio/river_city_film/mix.wav'),'rb') as wav:
        if (wav.getframerate(),wav.getnchannels(),wav.getnframes())!=(48000,2,1440000):
            failures.append('Wrong city printmaster format')
    for (first,last,name,take),(_,cam_name) in zip(CUTS,clips):
        travel=0.
        previous=None
        landmark=[]
        for frame in range(first,last+1):
            scene.frame_set(frame)
            cam=scene.camera
            if cam.name!=cam_name:
                failures.append(f'Unexpected active camera at {frame}')
                break
            eye=cam.matrix_world.translation.copy()
            if previous is not None:
                travel+=(eye-previous).length*1000
            previous=eye
            if take in ('street','dial','skybridge'):
                positions=([(-92.7,-9.7,27.87),(-97.8,-14.8,27.87),(-87.6,-14.8,27.87),
                            (-92.7,-19.9,27.87)] if take!='skybridge' else [(74.25,-115.4,10.05)])
                target=min(positions,key=lambda v:(point(*v)-eye).length)
                centre=point(*target)
                ndc=world_to_camera_view(scene,cam,centre)
                ray=(centre-eye).normalized()
                hit,where,normal,idx,obj,mat=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),
                                                           eye,ray,distance=(centre-eye).length+.0015)
                landmark.append(dict(frame=frame,x=round(ndc.x,4),y=round(ndc.y,4),
                                inside=bool(ndc.z>0 and 0<ndc.x<1 and 0<ndc.y<1),
                                first_surface=obj.name if hit else None))
        if travel<.15:
            failures.append(f'Stationary camera in {name}')
        if landmark and not all(x['inside'] for x in landmark):
            failures.append(f'Landmark leaves the picture in {name}')
        report['shots'].append(dict(name=name,take=take,start=first,end=last,camera=cam_name,
                                    travel_m=round(travel,3),landmark=landmark))
    report['north_bank_camera']=next(s['camera'] for s in report['shots'] if s['take']=='north')
    if report['north_bank_camera']!='04  |  The merchant quay':
        failures.append('The retained North Bank shot has changed')
    out=ROOT/'proofs/river_city_film/scene-audit.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('CITY CHECK',sha,failures,flush=True)
    if failures:
        raise RuntimeError('; '.join(failures))


if __name__=='__main__':
    main()
