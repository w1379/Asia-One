"""A measured handover from municipal daylight to evening duty on the three suns."""
import bpy

def smooth(x):
    x=min(1,max(0,x))
    return x*x*x*(x*(x*6-15)+10)

def transition(f,start,end):
    return smooth((f-start)/(end-start))

def sources(scene):
    for i in range(3):
        m=bpy.data.materials['Fusion photosphere '+str(i+1)]
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        exposure=next(n.inputs[1] for n in m.node_tree.nodes if n.label=='Photosphere luminance at dusk')
        lamp=next(l for l in bpy.data.lights if l.name.startswith(f'Fusion {i+1} | light'))
        yield i,m,p.inputs['Emission Color'],exposure,lamp

def apply(scene):
    assert scene.render.fps==60
    if scene.get('Municipal twilight programme'):return
    prior=scene.frame_current
    curves=list(sources(scene))
    # First read the intact negative at every chosen sample, before any key
    # insertion changes its interpolation. Original axial silver is retained.
    marks=sorted(set([1,270,271,1261,1800,*range(300,1261,8)]))
    orig={}
    for f in marks:
        scene.frame_set(f)
        orig[f]=[(tuple(rgb.default_value),k.default_value,light.energy) for _,_,rgb,k,light in curves]
    for f in marks:
        for (i,mat,rgb,level,light),(color,k,e) in zip(curves,orig[f]):
            begin=361+i*17;end=458+i*17
            u=transition(f,begin,end)
            # Hard cinematographic time is compressed compared with a real 24 h
            # illumination schedule. The sources stay physically on the axis.
            blend_back=transition(f,688,1045)
            early=(1.-u)
            tint=list(color)
            tint[1]+=(.16-.018*i)*early
            tint[2]+=(.075-.009*i)*early
            rgb.default_value=tint;rgb.keyframe_insert(data_path='default_value',frame=f)
            level.default_value=k*(1+.115*early-.035*u*(1.-blend_back));level.keyframe_insert(data_path='default_value',frame=f)
            light.energy=e*(1+.055*early-.072*u*(1.-blend_back));light.keyframe_insert(data_path='energy',frame=f)
    # Replace obsolete anchor keys inside the new duty interval: an untouched
    # old key at 648.5 could otherwise undo one frame of the scheduled dim.
    for i,mat,rgb,k,light in curves:
        for id_,paths in ((mat.node_tree,(rgb.path_from_id('default_value'),k.path_from_id('default_value'))),(light,('energy',))):
            ad=id_.animation_data
            for layer in ad.action.layers:
                for st in layer.strips:
                    for bag in st.channelbags:
                        for fc in bag.fcurves:
                            if fc.data_path not in paths:continue
                            for position in range(len(fc.keyframe_points)-1,-1,-1):
                                pt=fc.keyframe_points[position]
                                if 1<=pt.co.x<=1800 and not any(abs(pt.co.x-f)<.002 for f in marks):
                                    fc.keyframe_points.remove(pt,fast=True)
                            for pt in fc.keyframe_points:pt.interpolation='LINEAR'
                            fc.update()
    scene.frame_set(prior)
    scene['Municipal twilight programme']='Three photographed axial lamps / staggered 0.283 s dimmer, compressed 24-hour lighting day. Silver axial setpoint retained.'
