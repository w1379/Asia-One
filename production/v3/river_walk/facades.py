"""Render the original legacy facade shaders in their authored UV space at twilight."""
import json
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'production/v3'),str(Path(__file__).resolve().parent)]
from photography import activate
from geometry import AXES,OUT,read
from river_ward.common import basis

NAMES=['City / '+x for x in ('Brushed silver housing','Curtain-wall offices','Steel cassette housing',
    'Pearl ceramic apartments','Smoked glass civic tower','Warm aluminium terraces')]
NAMES+=['District / '+x for x in ('Aluminium loggias','Porcelain and champagne bronze',
                                    'Perforated zinc bays','Recessed oxidised steel')]
NAMES+=['South Bank print / '+x for x in ('evening-post','exchange','circular')]


def bake():
    original=bpy.context.scene
    frame=np.array(basis(0,0,0).inverted())
    batches={n:[] for n in NAMES}
    from river_ward.common import WARD
    objects=set(bpy.data.collections[WARD].all_objects)
    objects.update(o for o in original.objects if o.name.startswith('Luyin / '))
    for obj in sorted(objects,key=lambda o:o.name):
        if obj.type!='MESH' or obj.hide_render or not any(s.material and s.material.name in batches for s in obj.material_slots):
            continue
        mesh=obj.data
        if not mesh.uv_layers.active:
            continue
        mesh.calc_loop_triangles()
        pos=read(mesh.vertices,'co',3,'f')
        transform=frame@np.array(obj.matrix_world)
        pos=((pos@transform[:3,:3].T+transform[:3,3])@AXES.T)*1000
        tri=read(mesh.loop_triangles,'vertices',3,'i')
        loops=read(mesh.loop_triangles,'loops',3,'i')
        slots=read(mesh.loop_triangles,'material_index',1,'i')
        uv=read(mesh.uv_layers.active.uv,'vector',2,'f')
        centers=pos[tri].mean(axis=1)
        region=(abs(centers[:,0])<900)&(centers[:,2]>-990)&(centers[:,2]<800)
        for j,slot in enumerate(obj.material_slots):
            name=slot.material.name if slot.material else ''
            if name in batches:
                mask=region&(slots==j)
                if mask.any():
                    batches[name].append(np.column_stack((pos[tri[mask].ravel()],uv[loops[mask].ravel()])))
    scene=bpy.data.scenes.new('Walk material swatches')
    scene.render.engine='CYCLES'
    scene.frame_set(948)
    activate(scene)
    scene.cycles.samples=8
    scene.world=bpy.data.worlds.new('Cool diffuse environment')
    scene.world.use_nodes=True
    nodes=scene.world.node_tree.nodes
    bg=next((n for n in nodes if n.type=='BACKGROUND'),None) or nodes.new('ShaderNodeBackground')
    out=next((n for n in nodes if n.type=='OUTPUT_WORLD'),None) or nodes.new('ShaderNodeOutputWorld')
    scene.world.node_tree.links.new(bg.outputs[0],out.inputs['Surface'])
    bg.inputs[0].default_value=(.64,.7,.79,1)
    bg.inputs[1].default_value=.21
    scene.view_settings.view_transform=original.view_settings.view_transform
    scene.view_settings.look=original.view_settings.look
    scene.view_settings.exposure=original.view_settings.exposure
    mesh=bpy.data.meshes.new('Facade swatch')
    mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)])
    layer=mesh.uv_layers.new(name='Physical surface coordinates')
    ob=bpy.data.objects.new('Facade swatch',mesh)
    scene.collection.objects.link(ob)
    cam=bpy.data.cameras.new('UV camera')
    cam.type='ORTHO';cam.ortho_scale=2.
    eye=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(eye);eye.location.z=2
    scene.camera=eye
    scene.render.resolution_x=scene.render.resolution_y=1024
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=94
    manifest=[]
    with (OUT/'mapped.bin').open('wb') as binary:
        for i,name in enumerate(NAMES):
            if not batches[name]:
                continue
            period=np.ones(2)
            material=bpy.data.materials[name]
            if not name.startswith('South Bank print /'):
                surf=next(n for n in material.node_tree.nodes if n.type=='OUTPUT_MATERIAL').inputs[0].links[0].from_node
                if surf.type=='ADD_SHADER':
                    surf=surf.inputs[0].links[0].from_node
                if 'Inhabited rooms' in surf.node_tree.name:
                    period[:]=3
                else:
                    scale=surf.inputs[0].links[0].from_node
                    period=1/np.array(scale.inputs[1].default_value[:2])
                for corner,(u,v) in zip(layer.uv,[(0,0),(1,0),(1,1),(0,1)]):
                    corner.vector=(u*period[0],v*period[1])
                mesh.materials.clear();mesh.materials.append(material);mesh.update()
                filename=f'surface-{i}.jpg'
                scene.render.filepath=str(OUT/filename)
                bpy.ops.render.render(write_still=True,scene=scene.name)
            else:
                source=ROOT/'media/v3/river_ward'/(name.split(' / ')[1]+'.png')
                filename=f'surface-{i}.png'
                shutil.copyfile(source,OUT/filename)
            vertices=np.concatenate(batches[name]).astype('<f4')
            vertices[:,3:5]/=period.astype('f')
            manifest.append(dict(material=name,photo=filename,start=binary.tell(),vertices=len(vertices)))
            binary.write(vertices.tobytes())
    (OUT/'mapped.json').write_text(json.dumps(manifest))

if __name__=='__main__':
    bake()
