"""Reuse the station's packed survey scans on surfaces that meet the camera."""
import bpy
from river_ward.common import ROOT


def finish(m,family,width,amount,rough,relief):
    tree=m.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    group=tree.nodes.new('NodeFrame')
    group.label='South Bank / photographed wear at metre scale'
    def node(kind):
        n=tree.nodes.new(kind)
        n.parent=group
        return n
    vector=node('ShaderNodeVectorMath')
    vector.operation='SCALE'
    vector.inputs['Scale'].default_value=1/width
    tree.links.new(node('ShaderNodeTexCoord').outputs['Object'],vector.inputs[0])
    maps=[]
    for suffix in ('diff','rough','disp'):
        filename=f'{family}_{suffix}_2k.jpg'
        img=next((im for im in bpy.data.images if im.name==filename),None)
        if not img:
            img=bpy.data.images.load(str(ROOT/'media/surfaces'/filename),check_existing=True)
            if suffix!='diff':
                img.colorspace_settings.name='Non-Color'
            img.pack()
            img.filepath='//../media/surfaces/'+filename
        t=node('ShaderNodeTexImage')
        t.image=img
        t.projection='BOX'
        t.projection_blend=.19
        tree.links.new(vector.outputs[0],t.inputs[0])
        maps.append(t.outputs[0])
    def remap(socket,low,high,target0,target1):
        n=node('ShaderNodeMapRange')
        for k,v in [('From Min',low),('From Max',high),('To Min',target0),('To Max',target1)]:
            n.inputs[k].default_value=v
        tree.links.new(socket,n.inputs[0])
        return n.outputs[0]
    base=bs.inputs['Base Color']
    mix=node('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=amount
    if base.is_linked:
        tree.links.new(base.links[0].from_socket,mix.inputs[1])
    else:
        mix.inputs[1].default_value=base.default_value
    shade=remap(maps[0],.017,.19 if family!='granite_tile' else .087,.46,1.42)
    tree.links.new(shade,mix.inputs[2])
    tree.links.new(mix.outputs[0],base)
    tree.links.new(remap(maps[1],.15,.85,*rough),bs.inputs['Roughness'])
    b=node('ShaderNodeBump')
    b.inputs['Distance'].default_value=relief*.000001
    b.inputs['Strength'].default_value=.53
    if bs.inputs['Normal'].is_linked:
        tree.links.new(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
    tree.links.new(maps[2],b.inputs['Height'])
    tree.links.new(b.outputs[0],bs.inputs['Normal'])


def build():
    for m in bpy.data.materials:
        if not m.name.startswith('South Bank / '):
            continue
        n=m.name.lower()
        if any(w in n for w in ('flamed silver-grey','bush-hammered granite','pale cut granite','worn limestone')):
            finish(m,'granite_tile',2.4,.61,(.46,.77),.41)
        elif any(w in n for w in ('mastic carriageway','worn ivory road','hydraulic concrete','fired setts',
                                  'kiln slate','market / plaster','market / stone','river concrete','aggregate mortar')):
            finish(m,'concrete_floor_02',3.65,.61,(.55,.85),.54)
        elif any(w in n for w in ('rw architecture / bone','rw architecture / chalk','rw architecture / sand',
                                  'rw architecture / clay','rw architecture / rose','market / cinder')):
            finish(m,'concrete_floor_02',3.0,.30,(.48,.76),.26)
