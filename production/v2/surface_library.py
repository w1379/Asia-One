"""Metric projection of CC0 photographic material scans onto the built sets."""
from pathlib import Path
import bpy


ROOT=Path(__file__).resolve().parents[2]


def build():
    sets={}
    def load_scan(slug):
        if slug not in sets:
            images=[]
            for channel in ('diff','rough','disp'):
                path=ROOT/'media'/'surfaces'/f'{slug}_{channel}_2k.jpg'
                im=bpy.data.images.load(str(path),check_existing=True)
                im.colorspace_settings.name='sRGB' if channel=='diff' else 'Non-Color'
                im.pack();im.filepath='//../media/surfaces/'+path.name;images.append(im)
            sets[slug]=images
        return sets[slug]
    def apply(mat,slug,width,amount,rough,depth):
        nt=mat.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        socket=bs.inputs['Base Color']
        source=socket.links[0].from_socket if socket.links else None
        base=tuple(socket.default_value)
        section=nt.nodes.new('NodeFrame');section.label='Photographed finish / '+slug
        def node(typ,x,y):
            n=nt.nodes.new(typ);n.parent=section;n.location=(x,y);return n
        world=node('ShaderNodeNewGeometry',0,0)
        scale=node('ShaderNodeVectorMath',180,0);scale.operation='SCALE'
        scale.inputs['Scale'].default_value=1000/width
        nt.links.new(world.outputs['Position'],scale.inputs[0])
        maps=[]
        for j,im in enumerate(load_scan(slug)):
            t=node('ShaderNodeTexImage',410,210-j*285);t.image=im
            t.projection='BOX';t.projection_blend=.20
            nt.links.new(scale.outputs[0],t.inputs[0]);maps.append(t.outputs[0])
        def remap(out,x,y,low,high,target0,target1):
            n=node('ShaderNodeMapRange',x,y)
            for k,v in (('From Min',low),('From Max',high),('To Min',target0),('To Max',target1)):
                n.inputs[k].default_value=v
            nt.links.new(out,n.inputs[0]);return n.outputs[0]
        gain=remap(maps[0],680,325,.015,.23 if slug!='granite_tile' else .09,.48,1.48)
        mixed=node('ShaderNodeMixRGB',920,310);mixed.blend_type='MULTIPLY'
        mixed.inputs[0].default_value=amount
        if source:nt.links.new(source,mixed.inputs[1])
        else:mixed.inputs[1].default_value=base
        nt.links.new(gain,mixed.inputs[2]);nt.links.new(mixed.outputs[0],socket)
        shine=remap(maps[1],680,-20,.14,.85,*rough)
        nt.links.new(shine,bs.inputs['Roughness'])
        bump=node('ShaderNodeBump',685,-285)
        bump.inputs['Distance'].default_value=depth/1000000
        bump.inputs['Strength'].default_value=.70
        previous=bs.inputs['Normal'].links
        if previous:nt.links.new(previous[0].from_socket,bump.inputs['Normal'])
        nt.links.new(maps[2],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
        mat['Photographic finish']='https://polyhaven.com/a/'+slug
    for mat in list(bpy.data.materials):
        name=mat.name
        if 'wet-cut promenade granite' in name or name.endswith('dressed basalt'):
            apply(mat,'granite_tile',2.3,.75,(.33,.68),.32)
        elif name.startswith('LIFT · Deck ceramic'):
            apply(mat,'concrete_floor_02',2.0,.44,(.36,.65),.13)
        elif name in ('LIFT · Titanium gunmetal','LIFT · Weathered aluminium','LIFT · Patinated alloy') or (
                    name.startswith('V2 North /') and any(k in name.lower() for k in ('casting','titanium','steel'))) or (
                    name.startswith('LUYIN 02 /') and name.endswith(('oxidized gunmetal','bronze public hardware'))):
            apply(mat,'metal_plate_02',1.95,.22,(.24,.48),.077)
        elif name in ('LUYIN 02 / baked river brick','LUYIN 02 / ochre fired tactile pavers'):
            apply(mat,'concrete_floor_02',1.65,.55,(.45,.79),.31)
    print('Packed photographic surfaces:',sorted(sets),flush=True)
