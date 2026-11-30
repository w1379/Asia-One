from pathlib import Path
import bpy,json,math,re
from mathutils import Vector
s=bpy.context.scene;proot=Path(bpy.data.filepath).parent.parent
def camera(code):return next(o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith(code+' |'))
missing=[]
for block in list(bpy.data.images)+list(bpy.data.volumes)+list(bpy.data.sounds)+list(bpy.data.fonts):
    f=getattr(block,'filepath','')
    if not f or f=='<builtin>' or getattr(block,'packed_file',None) or getattr(block,'packed_files',None):continue
    if not Path(bpy.path.abspath(f)).is_file():missing.append((block.name,f))
poses=[]
for i in (1,268,269,270,271,510,511,659,660,661,930,931,1259,1260,1261,1535,1800):
    s.frame_set(i);pos=s.camera.matrix_world.translation
    poses.append(dict(frame=i,camera=s.camera.name,position_km=list(pos),radial_distance_km=math.hypot(pos.y,pos.z)))
shaders=[g.name for g in bpy.data.node_groups if g.name.startswith('Inhabited rooms')]
report=dict(blend=Path(bpy.data.filepath).name,blender=bpy.app.version_string,dimensions=[s.render.resolution_x,s.render.resolution_y],fps=s.render.fps,
     pixel_aspect=[s.render.pixel_aspect_x,s.render.pixel_aspect_y],motion_blur=s.render.use_motion_blur,number_of_frames=s.frame_end-s.frame_start+1,
     distance_maps=s.get('Area-integrated facade and lamp maps'),missing=missing,
     transition_frames=poses,timeline_markers=[(m.frame,m.camera.name) for m in sorted(s.timeline_markers,key=lambda k:k.frame)],
     audio=[(st.name,st.frame_duration,st.sound.filepath.replace(chr(92),'/'), bool(st.sound.packed_file)) for st in s.sequence_editor.strips if st.type=='SOUND'],
     english_public_type=[ob.data.body for ob in bpy.data.objects if ob.type=='FONT'],images=len(bpy.data.images),materials=len(bpy.data.materials),_shader_groups=shaders)
assert not missing and report['dimensions']==[3440,1440] and report['fps']==60 and report['number_of_frames']==1800
assert report['audio'][0][1:]==(1800,'//../audio/v3/master.wav',True)
(proot/'proofs/v3').mkdir(parents=True,exist_ok=True)
(proot/'proofs/v3/locked_scene.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('NEGATIVE VERIFIED',len(poses),report['distance_maps'],report['materials'],flush=True)
