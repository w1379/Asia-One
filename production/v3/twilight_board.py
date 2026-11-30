"""A civil-twilight clock beside the public ferry information at Luyin landing.

Install on the locked 60 fps Edition III by calling apply(scene). The passenger
display, clock face, keyed luminous strips, enclosure and feet are real objects.
All type uses fonts already packed into the master. No camera or global lights
are changed. The local time printed on this civic timetable is an art decision.
"""
import math

import bpy
from mathutils import Matrix, Vector


COLLECTION = 'Luyin / public lighting timetable'


def _material(name, color, roughness=.50, metallic=.0, radiance=.0):
    mat=bpy.data.materials.new('Civil lighting / '+name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=roughness
    shader.inputs['Metallic'].default_value=metallic
    shader.inputs['Emission Color'].default_value=(*color,1)
    shader.inputs['Emission Strength'].default_value=radiance
    return mat


def _attach(obj, collection, reference):
    collection.objects.link(obj)
    obj.parent=reference.parent
    obj.matrix_parent_inverse=reference.matrix_parent_inverse
    obj.hide_render=reference.hide_render
    obj.hide_viewport=reference.hide_viewport
    if reference.animation_data and reference.animation_data.action:
        dst=obj.animation_data_create()
        dst.action=reference.animation_data.action
        dst.action_slot=reference.animation_data.action_slot


class ClockCase:
    def __init__(self,point):
        self.point=point
        self.vertices=[]
        self.faces=[]
        self.materials=[]
        self.indices=[]

    def rounded_plate(self,x,z,width,height,radius,back,front,material):
        """Radius is measured on the face. depth is positive towards the reader."""
        if material not in self.materials:self.materials.append(material)
        slot=self.materials.index(material)
        outline=[]
        corners=((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270))
        for sx,sz,degrees in corners:
            cx=x+sx*(width*.5-radius)
            cz=z+sz*(height*.5-radius)
            for j in range(5):
                a=math.radians(degrees+j*22.5)
                outline.append((cx+radius*math.cos(a),cz+radius*math.sin(a)))
        first=len(self.vertices)
        length=len(outline)
        for v in (back,front):
            self.vertices.extend(self.point(u,v,h) for u,h in outline)
        faces=[tuple(reversed(range(first,first+length))),
               tuple(range(first+length,first+length*2))]
        for j in range(length):
            k=(j+1)%length
            faces.append((first+j,first+k,first+length+k,first+length+j))
        self.faces.extend(faces)
        self.indices.extend([slot]*len(faces))

    def mesh(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.vertices,[],self.faces)
        for m in self.materials:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.indices)
        me.update()
        return me


def apply(scene):
    existing=bpy.data.collections.get(COLLECTION)
    if existing:return existing
    if scene.render.fps!=60:raise ValueError('Requires the native 60 fps Edition III.')
    reference=bpy.data.objects['Lettering / Luyin Ferry']
    group=bpy.data.collections.new(COLLECTION)
    reference.users_collection[0].children.link(group)

    # Keep the same waterfront datum and bearing as Pier 02. The schedule sits
    # at a lower reading height, inland of the rail with room below for a chair.
    facing=Vector((-.915,-.403)).normalized()
    right=Vector((-facing.y,facing.x))
    mx=15.8
    my=-35+12*math.sin((4.826+mx/1000-4.6)*4.2)-4.7
    xy=Vector((mx,my))-1.95*right+1.67*facing
    a=xy.y/4000
    origin=Vector((xy.x,4000*math.sin(a),4000*(1-math.cos(a))))
    axial=Vector((1,0,0))
    tangent=Vector((0,math.cos(a),math.sin(a)))
    up=Vector((0,-math.sin(a),math.cos(a)))
    along=right.x*axial+right.y*tangent
    normal=facing.x*axial+facing.y*tangent
    orient=Matrix((along,up,normal)).transposed().to_euler()
    def pos(x,v,z):return origin+along*x+normal*v+up*z

    grey=_material('brushed aluminium casting',(.28,.31,.302),.44,.61)
    bronze=_material('patinated bronze trim',(.32,.245,.145),.46,.56)
    seals=_material('weather gasket',(.031,.038,.037),.71)
    green=_material('fired deep green enamel',(.037,.072,.066),.54,.17,.095)
    porcelain=_material('warm ceramic fascia',(.56,.581,.487),.56,.11,.48)
    ink=_material('forest-black printed ink',(.017,.032,.028),.70,.0,.017)
    ivory=_material('opal lettering',(.762,.818,.702),.44,.03,.76)
    clock=_material('amber clock phosphor',(.804,.641,.365),.44,.04,1.06)
    glass=_material('unlit dial glass',(.068,.108,.101),.38,.19,.13)
    ticks=_material('printed scale divisions',(.346,.378,.31),.59,.08,.17)
    sage=_material('green-grey dial phosphor',(.402,.673,.523),.46,.03,.92)
    hardware=ClockCase(pos)
    plate=hardware.rounded_plate
    for x in (-.88,.88):
        plate(x,5.18,.32,.041,.013,-.236,.223,grey)
        plate(x,5.69,.130,1.06,.016,-.113,.015,grey)
        plate(x,5.34,.146,.061,.011,-.126,.031,bronze)
    plate(0,6.77,2.49,1.29,.061,-.170,.029,grey)
    plate(0,6.77,2.436,1.242,.046,.029,.050,bronze)
    plate(0,6.77,2.411,1.219,.043,.050,.058,seals)
    plate(0,6.77,2.388,1.196,.034,.058,.068,green)
    plate(0,7.160,2.343,.371,.016,.068,.079,porcelain)
    for x in (-1.122,1.122):
        for z in (6.230,7.298):
            plate(x,z,.037,.037,.018,.072,.084,grey)
    for x in (-.737,0,.737):
        plate(x,6.326,.574,.074,.013,.069,.077,seals)
        plate(x,6.326,.554,.054,.008,.077,.080,glass)
        for k in range(5):
            plate(x-.267+k*.1335,6.261,.011,.028,.002,.069,.076,ticks)
    unit=bpy.data.objects.new('Ferry lighting / service enclosure and three indicators',
                              hardware.mesh('Pier 02 / outdoor lighting timetable case'))
    _attach(unit,group,reference)

    # Use the exact printed ink bounding box to set sizes, so these heights
    # correspond to real cap heights on the panel across Blender font versions.
    def legend(body,x,z,height,max_width,bold,material,centered=False,depth=.085):
        data=bpy.data.curves.new('Civil lighting / '+body,'FONT')
        data.body=body
        data.font=bpy.data.fonts['Noto Sans JP '+('Bold' if bold else 'Regular')]
        data.resolution_u=8
        obj=bpy.data.objects.new('Ferry clock / '+body,data)
        _attach(obj,group,reference)
        obj.rotation_euler=orient
        data.materials.append(material)
        bpy.context.view_layer.update()
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me=ev.to_mesh()
        try:
            xs=[v.co.x for v in me.vertices];ys=[v.co.y for v in me.vertices]
        finally:ev.to_mesh_clear()
        scale=min(height/(max(ys)-min(ys)),max_width/(max(xs)-min(xs)))
        data.size=scale
        xa=(min(xs)+max(xs))*.5 if centered else min(xs)
        obj.location=pos(x-xa*scale,depth,z-(min(ys)+max(ys))*.5*scale)
        obj['Actual ink height (mm)']=round(1000*scale*(max(ys)-min(ys)),1)
        return obj

    legend('FUSION LIGHTING',0,7.158,.211,2.08,True,ink,centered=True,depth=.0819)
    legend('Civil twilight',-1.067,6.798,.169,1.38,False,ivory)
    legend('18:40',.694,6.798,.166,.65,True,clock,centered=True)
    for j,x in enumerate((-.737,0,.737)):
        legend('Sun %02d'%(j+1),x,6.506,.136,.623,True,ivory,centered=True)
        # The shutter opens at t=6.0 s, followed by units 02/03 at 0.28 s
        # intervals. These front-panel bars represent the municipal dimming cue.
        # The slide is a shape key; it shares no transform action with visibility.
        left=x-.275
        hi=(.84,.80,.82)[j];lo=(.59,.59,.58)[j]
        meter=ClockCase(pos)
        meter.rounded_plate(left+.55*hi*.5,6.326,.55*hi,.051,.006,.080,.084,sage)
        ob=bpy.data.objects.new('Lighting / axial sun %02d dimmer'%(j+1),meter.mesh('Dimmer '+str(j+1)))
        _attach(ob,group,reference)
        base=ob.shape_key_add(name='Daylight');key=ob.shape_key_add(name='Twilight')
        start=pos(left,.080,6.326)
        for v,v0 in zip(key.data,base.data):
            distance=(v0.co-start).dot(along)
            v.co=v0.co-along*(distance*(1-lo/hi))
        for frame,value in ((1,0.),(361+round(j*.28*60),0.),(457+round(j*.28*60),1.),(1800,1.)):
            key.value=value;key.keyframe_insert(data_path='value',frame=frame)
    group['Location']='Passenger-side bench rail, Luyin landing / Pier 02'
    group['Programme']='Civil twilight 18:40 local; 01, 02 and 03 enter their dimming cue at 0.28-second intervals.'
    return group
