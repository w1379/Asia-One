"""Second photography pass. Programmable twilight and city-reflected fill."""
from math import cos,sin
from pathlib import Path
import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parents[2]


def mix_key(socket,values):
    for frame,value in values:
        socket.default_value=value
        socket.keyframe_insert(data_path='default_value',frame=frame)


def area(coll,name,location,aim,diameter,dusk,night,colour):
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.shape='DISK';lamp.size=diameter;lamp.color=colour
    for f,power in ((1,dusk),(248,dusk),(384,night),(576,night)):
        lamp.energy=power*(.065 if 'South' in name else .072)
        lamp.keyframe_insert(data_path='energy',frame=f)
    ob=bpy.data.objects.new(name,lamp);coll.objects.link(ob)
    ob.location=location
    ob.rotation_euler=(Vector(aim)-Vector(location)).to_track_quat('-Z','Y').to_euler()
    ob.visible_volume_scatter=False
    lamp.specular_factor=.09
    return ob


def build(volume_file='axial_weather_v2.vdb'):
    scene=bpy.context.scene
    optics=bpy.data.collections.new('09  |  Twilight / district bounce')
    scene.collection.children.link(optics)
    # A broad cool second exposure from the city's shadow side, strongest at
    # the water and the northern suburbs. It separates dark glass from metal
    # without erasing the grazing shadow cast by the fusion suns.
    for radius,angles in ((2.55,[(3.6,-.7,275,28),(4.4,1.8,360,38),(8.4,-2.71,420,28),
                                 (10.6,.28,270,29),(16.3,1.83,260,27),(18.1,-.76,220,20)]),):
        for i,(x,theta,early,late) in enumerate(angles):
            home=(x-1.8,radius*cos(theta+.78),radius*sin(theta+.78))
            target=(x+1.3,3.95*cos(theta),3.95*sin(theta))
            area(optics,'Civic uplight / reflected vault %02d'%i,home,target,3.0,
                 early,late,(.51,.68,.92))
    area(optics,'Waterworks / blue hour return',(4.43,-.63,-3.55),
         (5.64,.36,-3.96),.89,14.0,1.5,(.54,.72,.94))
    area(optics,'Western sky garden / overcast bounce',(5.14,.48,-3.04),
         (5.30,.52,-3.98),.74,8.4,.9,(.64,.76,.88))
    area(optics,'South bays / rake across steel',(43.80,3.06,2.01),
         (44.75,.24,.57),1.7,160,61,(.73,.82,.86))
    area(optics,'South quays / maintenance deck return',(43.84,-2.88,-.83),
         (44.78,-.85,-.30),.85,68,29,(1.0,.57,.34))
    # At sunset the floor and roof lines retain silver-blue neutrals while the
    # direct light gradually yields to occupied windows and honey-coloured streets.
    for lamp in bpy.data.lights:
        if lamp.name.startswith('Fusion ') and '| light' in lamp.name:
            for f,color in ((1,(1.,.59,.35)),(248,(1.,.59,.35)),
                            (384,(.68,.80,.95)),(576,(.68,.80,.95))):
                lamp.color=color;lamp.keyframe_insert(data_path='color',frame=f)
    group=next(g for g in bpy.data.node_groups if 'Municipal lighting' in g.name)
    group.nodes['Night exposure'].outputs[0].default_value=1.19
    # Read the bulkheads and buildings through dusk air from an observer in the
    # northern pressure volume. The far end shares the colour of the shadow sky.
    comp=scene.compositing_node_group
    mix=next(node for node in comp.nodes if node.bl_idname=='ShaderNodeMix')
    fog_colour=next(sock for sock in mix.inputs if sock.enabled and sock.name=='B')
    mix_key(fog_colour,[(1,(.079,.102,.136,1)),(248,(.079,.102,.136,1)),
                        (384,(.040,.070,.114,1)),(576,(.040,.070,.114,1))])
    fog_gain=next(n for n in comp.nodes if n.bl_idname=='ShaderNodeMath' and n.operation=='MULTIPLY')
    mix_key(fog_gain.inputs[1],[(1,0.),(120,0.),(121,.52),(248,.52),(384,.61),(576,.61)])
    # A fixed room tends to stay at roughly the same colour temperature across
    # adjacent floors. A large, coherent multiplier gives districts independent
    # occupancy, replacing identical rows of bright squares on every elevation.
    faces=['Brushed silver housing','Curtain-wall offices','Steel cassette housing',
           'Pearl ceramic apartments','Smoked glass civic tower','Warm aluminium terraces']
    for j,name in enumerate(faces):
        mat=bpy.data.materials['City / '+name]
        nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
        power=p.inputs['Emission Strength'].links[0].from_socket
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.8+j*.22
        noise.inputs['Detail'].default_value=2.4
        nt.links.new(geo.outputs['Position'],noise.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.label='Occupied blocks / evening schedule'
        for el,pos,val in zip(ramp.color_ramp.elements,(.29,.78),(.14,1.0)):
            el.position=pos; el.color=(val,val,val,1)
        nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
        emission=nt.nodes.new('ShaderNodeMath');emission.operation='MULTIPLY'
        nt.links.new(power,emission.inputs[0]);nt.links.new(ramp.outputs[0],emission.inputs[1])
        nt.links.new(emission.outputs[0],p.inputs['Emission Strength'])
    humid=next(o for o in bpy.data.objects if o.name.startswith('Weightless condensate'))
    mat=humid.data.materials[0]
    path=ROOT/'media'/volume_file
    if not path.is_file():
        raise FileNotFoundError(f'{path}: partial historical lighting studies require their original volume. The full public edit uses generated axial_cirrus.vdb.')
    bpy.ops.object.volume_import(filepath=str(path))
    temp=bpy.context.object; volume=temp.data
    humid.data=volume;volume.materials.clear();volume.materials.append(mat)
    bpy.data.objects.remove(temp,do_unlink=True)
    volume.filepath='//../media/'+volume_file
    volume.name='Axial weather / 10-metre condensation cells'
    humid.name='Condensate column / turbulent mixing along the zero-g axis'
    nodes=mat.node_tree.nodes
    p=next(n for n in nodes if n.type=='PRINCIPLED_VOLUME')
    mix_key(p.inputs['Density'],[(1,.45),(248,.45),(384,1.06),(576,1.06)])
    p.inputs['Color'].default_value=(.63,.70,.79,1)
    p.inputs['Anisotropy'].default_value=.22
    scatter=next(n for n in nodes if n.type=='MATH' and n.operation=='MULTIPLY')
    mix_key(scatter.inputs[1],[(1,.63),(248,.63),(384,1.24),(576,1.24)])
    mix_key(p.inputs['Emission Color'],[(1,(1.,.73,.53,1)),(248,(1.,.73,.53,1)),
                                        (384,(.76,.83,.94,1)),(576,(.76,.83,.94,1))])
    for f,x in ((1,-.008),(576,.012)):
        humid.location.x=x;humid.keyframe_insert(data_path='location',frame=f)
    # Render unlit interstellar portions with the original exterior-specific
    # lighting. Timeline activation is attached by the assembly to new objects.
    return optics
