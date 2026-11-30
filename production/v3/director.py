"""Inhabited scale, radial geography and a sixty-frame-per-second camera negative."""
import math
import bpy
from mathutils import Vector, Matrix

# All authors work in the established 24 Hz timebase before scaling the negative.
CUTS_24=((1,'E','In the shadow of Jupiter'),(109,'B','Luyin landing'),
         (205,'J','West Court'),(265,'G','Liangtan crossing'),
         (373,'C','The north lift'),(505,'A','Weightless'))

def cam(code):
    return next(o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith(code+' |'))

def pose(ob,frame,eye,orientation,lens):
    ob.location=eye
    ob.rotation_euler=orientation.to_euler('XYZ',ob.rotation_euler)
    ob.keyframe_insert(data_path='location',frame=frame)
    ob.keyframe_insert(data_path='rotation_euler',frame=frame)
    ob.data.lens=lens
    ob.data.keyframe_insert(data_path='lens',frame=frame)

def animate_cloth():
    cloth=bpy.data.objects['West court / cotton drying over the rail']
    basis=cloth.shape_key_add(name='Still air / pinned fold')
    for k,name in enumerate(('Courtyard breeze / inward billow','Courtyard breeze / return')):
        key=cloth.shape_key_add(name=name)
        for a,v in zip(key.data,basis.data):
            x,y,z=v.co
            drop=max(0,min(1,(18.49-z)/.89))
            phase=(x-4.)*3.4+(1.7 if x>5 else .25)+drop*.82
            a.co.y+=drop**1.5*(.050*math.sin(phase+k*1.76)+.036*math.cos(drop*1.7+k))
            a.co.x+=drop**2*.013*math.sin(phase+k*2.1)
            a.co.z+=drop**2*.011*math.cos(phase+k*2.0)
        for fr in range(187,288,6):
            key.value=.49+.47*math.sin((fr-200)*.064+k*1.57)
            key.keyframe_insert(data_path='value',frame=fr)

def apply(scene):
    quay=cam('B')
    # The wider release gate crops the sky at the same horizontal focal length.
    # Preserve the full outline of the high, nearest sun at the end of the dolly.
    for layer in quay.data.animation_data.action.layers:
        for st in layer.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path=='lens':
                        for pt in fc.keyframe_points:
                            for handle in (pt.co,pt.handle_left,pt.handle_right):handle.y*=.922
                        fc.update()
    c=cam('J')
    eye=c.location.copy()
    orient=c.rotation_euler.to_quaternion()
    right=orient@Vector((1,0,0));up=orient@Vector((0,1,0))
    view=orient@Vector((0,0,-1))
    # An observer takes half a step across the roof. The clothesline moves
    # against the railway, and the train sound leads us to the next shot.
    for fr,x,y,z,yaw,tilt,fl in ((205,-.34,-.04,-.10,-.55,-2.,19.4),
                                 (265,.33,.03,.06,.55,.0,19.9)):
        rot=orient@Matrix.Rotation(math.radians(yaw),3,'Y').to_quaternion()@Matrix.Rotation(math.radians(tilt),3,'X').to_quaternion()
        pose(c,fr,eye+(right*x+up*y+view*z)*.001,rot,fl)
    c['Director']='A half-step across the communal drying terrace, lens settles on the crossing.'
    animate_cloth()
    rise=cam('C')
    rise.animation_data_clear();rise.data.animation_data_clear()
    for fr,z,y,yaw,pitch,roll in ((373,-2.65,-.24,.48,.41,-.047),
                                 (430,-1.50,-.143,.332,.255,-.034),
                                 (477,-.369,-.059,.203,.106,-.018),
                                 (505,-.028,-.023,.157,.038,-.009)):
        q=Vector((1,yaw,pitch)).to_track_quat('-Z','Y')@Matrix.Rotation(roll,3,'Z').to_quaternion()
        pose(rise,fr,Vector((.081,y,z)),q,24.)
    scene.frame_set(634)
    for marker in list(scene.timeline_markers):scene.timeline_markers.remove(marker)
    for fr,code,title in CUTS_24:
        scene.timeline_markers.new(code+'  /  '+title,frame=1+round((fr-1)*2.5)).camera=cam(code)
    # Scale the abscissae including Bezier handles. Actions shared by multiple
    # objects are processed once. This keeps shutter integration and drivers
    # evaluating in true 60 Hz Blender frames, including when rendered via F12.
    curves=0
    for a in bpy.data.actions:
        for layer in a.layers:
            for st in layer.strips:
                if st.type!='KEYFRAME':continue
                for bag in st.channelbags:
                    for fc in bag.fcurves:
                        pts=[(pt.co.x,pt.handle_left.x,pt.handle_right.x) for pt in fc.keyframe_points]
                        for pt,(x,l,r) in zip(fc.keyframe_points,pts):
                            pt.co.x=1+(x-1)*2.5
                            pt.handle_left.x=1+(l-1)*2.5
                            pt.handle_right.x=1+(r-1)*2.5
                        fc.update();curves+=1
    spin=next(o for o in bpy.data.objects if o.name.startswith('Habitat rotation'))
    next(d for d in spin.animation_data.drivers if d.data_path=='rotation_euler').driver.expression='(min(1+(frame-1)*0.4,108)-58)*0.0020631'
    scene.render.fps=60;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=1800
    scene['Film edit']='E 1–270 | B 271–510 | J 511–660 | G 661–930 | C 931–1260 | A 1261–1800. Native 60 fps, 30 s.'
    scene['Retimed animation channels']=curves
    scene.frame_set(1584)

