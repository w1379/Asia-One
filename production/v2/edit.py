"""Five-shot, 30 second negative. Continuous world animation at native 24 fps."""
from pathlib import Path
import math
import bpy
from mathutils import Vector,Matrix


ROOT=Path(__file__).resolve().parents[2]


def site(x,s,h):
    theta=s*.25
    return Vector((x,(4-h)*math.cos(theta),(4-h)*math.sin(theta)))


def river_view(c,frame,eye,aim,lens):
    view=(aim-eye).normalized()
    up=Vector((0,-eye.y,-eye.z)).normalized()
    right=view.cross(up).normalized()
    c.matrix_world=Matrix((right,right.cross(view).normalized(),-view)).transposed().to_4x4()
    c.location=eye
    c.keyframe_insert(data_path='location',frame=frame)
    c.keyframe_insert(data_path='rotation_euler',frame=frame)
    c.data.lens=lens;c.data.keyframe_insert(data_path='lens',frame=frame)


def stretch(frame,mapping):
    for i,((a,u),(b,v)) in enumerate(zip(mapping,mapping[1:])):
        if frame<=b or i==len(mapping)-2:
            return u+(frame-a)/(b-a)*(v-u)


def recut():
    s=bpy.context.scene
    visual=[(1,1),(120,108),(121,109),(228,225),(248,260),(264,312),
            (320,403),(384,504),(576,720)]
    camera_maps={'A':[(385,505),(576,720)],'B':[(121,109),(264,264)],
                 'C':[(265,373),(384,504)],'E':[(1,1),(120,108)]}
    cam_ids={}
    for ob in bpy.data.objects:
        if ob.type=='CAMERA' and ob.name[0] in camera_maps:
            for block in (ob,ob.data):
                if block.animation_data and block.animation_data.action:
                    cam_ids[block.animation_data.action.name]=ob.name[0]
    trains=set()
    for obj in bpy.data.objects:
        if obj.animation_data and obj.animation_data.action:
            action=obj.animation_data.action
            if any('Rolling stocks' in c.name or 'carriages' in c.name.lower() for c in obj.users_collection):
                trains.add(action.name)
    # Preserve cutaway keys on every department's actual objects. Per-fcurve
    # retiming keeps visibility independent of rolling stock or boat animation.
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                if strip.type!='KEYFRAME':continue
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        groups=getattr(fc,'group',None);tag=groups.name if groups else ''
                        if (tag in ('Rolling contact','Surveyed running line') or act.name in trains) and fc.data_path!='hide_render':
                            mapping=[(1,-37),(576,538)]
                        elif act.name in cam_ids and fc.data_path in ('lens','location','rotation_euler'):
                            mapping=camera_maps[cam_ids[act.name]]
                        else:mapping=visual
                        keys=fc.keyframe_points
                        # Snapshot handles and ordinates first, because automatic
                        # handles are evaluated whenever key coordinates change.
                        points=[(k.co.copy(),k.handle_left.copy(),k.handle_right.copy()) for k in keys]
                        for k,(co,lh,rh) in zip(keys,points):
                            k.co.x=stretch(co.x,mapping)
                            k.handle_left.x=stretch(lh.x,mapping)
                            k.handle_right.x=stretch(rh.x,mapping)
                        fc.update()
    spin=next(o for o in bpy.data.objects if o.name.startswith('Habitat rotation'))
    drv=next(d for d in spin.animation_data.drivers if d.data_path=='rotation_euler')
    drv.driver.expression='(min(frame,108)-58)*0.0020631'
    for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
    cine=next(c for c in bpy.data.collections if c.name.startswith('07  |'))
    g=bpy.data.cameras.new('G | The Liangtan train')
    g.clip_start=.0008;g.clip_end=130;g.sensor_width=36
    cam=bpy.data.objects.new(g.name,g);cine.objects.link(cam)
    river_view(cam,265,site(7.55,13.888,.0385),site(7.677,14.056,.043),37.0)
    river_view(cam,372,site(7.575,13.902,.0350),site(7.717,14.067,.046),39.0)
    for at,key,chapter in ((1,'E','I  /  Shadow of Jupiter'),(109,'B','II  /  A city at dusk'),
                     (265,'G','III  /  The Liangtan train'),(373,'C','IV  /  Northern ascent'),
                     (505,'A','V  /  Zero gravity')):
        camera=next(o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith(key+' |'))
        s.timeline_markers.new(chapter,frame=at).camera=camera
    music=ROOT/'audio'/'v2'/'master.wav'
    sed=s.sequence_editor_create()
    for strip in list(sed.strips):
        if strip.type=='SOUND':sed.strips.remove(strip)
    new=sed.strips.new_sound('Theatrical mix / five movements',str(music),channel=1,frame_start=1)
    new.sound.pack();new.sound.filepath='//../audio/v2/master.wav'
    s.render.use_sequencer=False;s.frame_start=1;s.frame_end=720;s.render.fps=24
    s['Camera negative']='E 1-108 | B 109-264 | G 265-372 | C 373-504 | A 505-720. 24 fps / 30 seconds'
    s['Geography']='North X=0 / South X=45 km; inner radius 4 km; photospheres X=12.5,22.5,32.5 km'
    return cam
