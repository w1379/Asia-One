"""Fusion-light colour and axial condensation for the five-shot cut."""
from pathlib import Path
import bpy


ROOT=Path(__file__).resolve().parents[2]


def build():
    scene=bpy.context.scene
    cut=scene.frame_end==720
    anchor=(1,260,504,720) if cut else (1,248,384,576)
    cloud=next(o for o in bpy.data.objects if o.name.startswith('Condensate column'))
    cloud.data.filepath='//../media/axial_cirrus.vdb'
    if not (ROOT/'media'/'axial_cirrus.vdb').exists():
        raise FileNotFoundError('Generate media/axial_cirrus.vdb before assembly')
    cloud.data.name='Axial cirrus / sheltered eye and wind-sheared edge'
    graph=cloud.data.materials[0].node_tree
    factor=next(n.inputs[1] for n in graph.nodes if n.type=='MATH' and n.operation=='MULTIPLY')
    for frame,value in zip(anchor,(.43,.43,1.06,1.06)):
        factor.default_value=value
        factor.keyframe_insert(data_path='default_value',frame=frame)
    # Stagger the evening exposure of the three suns. Their cores should stay
    # legible in the long column even once the nearby condensate is silver.
    for i in range(3):
        surface=bpy.data.materials['Fusion photosphere '+str(i+1)]
        tree=surface.node_tree
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        mult=tree.nodes.new('ShaderNodeMath')
        mult.operation='MULTIPLY';mult.label='Photosphere luminance at dusk'
        old=bs.inputs['Emission Strength'].links[0].from_socket
        tree.links.new(old,mult.inputs[0]);tree.links.new(mult.outputs[0],bs.inputs['Emission Strength'])
        late=(2.2,1.96,1.84)[i]
        for frame,value in zip(anchor,((2.45,2.22,2.1)[i],(2.45,2.22,2.1)[i],late,late)):
            mult.inputs[1].default_value=value
            mult.inputs[1].keyframe_insert(data_path='default_value',frame=frame)
        lamp=next(l for l in bpy.data.lights if l.name.startswith('Fusion '+str(i+1)+' | light'))
        dusk=((1.,.496,.253),(1.,.58,.351),(1.,.663,.45))[i]
        night=(.68,.80,.95)
        early=(541.,481.,509.)[i]; late=(23.,18.,23.)[i]
        for f,c,p in zip(anchor,(dusk,dusk,night,night),(early,early,late,late)):
            lamp.color=c;lamp.keyframe_insert(data_path='color',frame=f)
            lamp.energy=p;lamp.keyframe_insert(data_path='energy',frame=f)
