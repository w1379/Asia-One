"""Reloaded-scene checks for the second edition, including native timeline cuts."""
from pathlib import Path
import argparse
import json
import sys
import bpy


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--test-images',type=Path,help='Exercise native F12 visibility for exterior and interior')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    s=bpy.context.scene
    result={'version':bpy.app.version_string,'open_frame':s.frame_current,
            'open_camera':s.camera.name,'metres_per_unit':s.unit_settings.scale_length,
            'fps':s.render.fps,'end_frame':s.frame_end}
    assert (s.frame_current,s.camera.name[0],s.unit_settings.scale_length,s.render.fps,s.frame_end)==(634,'A',1000.,24,720)
    sources=sorted([o for o in bpy.data.objects if o.type=='MESH' and 'photosphere' in o.name],key=lambda o:o.location.x)
    result['suns_km']=[list(o.location) for o in sources]
    assert result['suns_km']==[[12.5,0,0],[22.5,0,0],[32.5,0,0]]
    result['camera_cuts']=[(m.frame,m.camera.name) for m in s.timeline_markers if m.camera]
    assert [(f,key[0]) for f,key in result['camera_cuts']]==[(1,'E'),(109,'B'),(265,'G'),(373,'C'),(505,'A')]
    result['cameras']=[o.name for o in bpy.data.objects if o.type=='CAMERA']
    result['mesh_faces']=sum(len(m.polygons) for m in bpy.data.meshes)
    result['materials']=len(bpy.data.materials)
    result['linked_libraries']=[l.filepath for l in bpy.data.libraries]
    result['missing_images']=[i.filepath for i in bpy.data.images if i.source=='FILE' and i.users and
                             not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not result['missing_images']
    live=[o for o in bpy.data.objects if o.type=='VOLUME' and o.users_collection]
    result['weather']=[]
    for o in live:
        vol=o.data;vol.grids.load()
        result['weather'].append({'name':o.name,'path':vol.filepath,
                'fields':[g.name for g in vol.grids],'error':vol.grids.error_message})
    assert any(x['path'].endswith('axial_cirrus.vdb') and set(x['fields'])=={'density','inscatter'} and not x['error'] for x in result['weather'])
    snd=next(t for t in s.sequence_editor.strips if t.type=='SOUND')
    result['mix']={'name':snd.name,'path':snd.sound.filepath,'packed_bytes':snd.sound.packed_file.size if snd.sound.packed_file else 0}
    assert Path(snd.sound.filepath).as_posix().endswith('audio/v2/master.wav') and result['mix']['packed_bytes']>0
    result['visibility']=[]
    shell=next(o for o in bpy.data.collections['E.1 | Asia One / radiation shielding & north port'].objects if o.type=='MESH')
    for f,k in ((1,'E'),(108,'E'),(109,'B'),(264,'B'),(265,'G'),(372,'G'),(373,'C'),(504,'C'),(505,'A'),(720,'A')):
        s.frame_set(f)
        result['visibility'].append((f,s.camera.name,sources[0].hide_render,shell.hide_render))
        assert s.camera.name.startswith(k+' |') and sources[0].hide_render==(k=='E') and shell.hide_render!=(k=='E')
    if a.test_images:
        a.test_images.mkdir(exist_ok=True,parents=True)
        s.render.resolution_x=920;s.render.resolution_y=428;s.render.resolution_percentage=100
        s.cycles.samples=10;s.cycles.adaptive_min_samples=3
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from negative import activate_gpu
        activate_gpu(s)
        s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
        images=[]
        for fr in (55,634):
            s.frame_set(fr)
            s.render.filepath=str((a.test_images/f'native_{fr:04d}.jpg').resolve())
            bpy.ops.render.render(write_still=True)
            images.append(s.render.filepath)
        result['native_test_images']=images
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('Native timeline and reloaded assets verified',flush=True)


if __name__=='__main__':main()
