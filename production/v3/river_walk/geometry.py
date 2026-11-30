"""Build static metre-space render cells from the evaluated North Quay meshes."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'production/v3'))
from river_ward.common import WARD, basis

OUT = ROOT / 'cache/v3/river_walk/assets'
CELL = 55
# Blender survey (east, north, up) to right-handed WebGL (east, up, south).
AXES = np.array(((1,0,0), (0,0,1), (0,-1,0)))


def read(items, key, width, dtype):
    values = np.empty(len(items)*width, dtype)
    items.foreach_get(key, values)
    return values.reshape(-1,width) if width > 1 else values


def surface(m):
    if m is None:
        return dict(name='Default', color=[.25]*3, glow=0, kind='solid')
    nodes = list(m.node_tree.nodes) if m.node_tree else []
    bs = next((n for n in nodes if n.type=='BSDF_PRINCIPLED'), None)
    em = next((n for n in nodes if n.type=='EMISSION'), None)
    name = m.name.lower()
    color = list(m.diffuse_color[:3])
    glow = 0
    if bs:
        if not bs.inputs['Base Color'].is_linked:
            color = list(bs.inputs['Base Color'].default_value[:3])
        glow = bs.inputs['Emission Strength'].default_value
        if glow > .1:
            color = list(bs.inputs['Emission Color'].default_value[:3])
    elif em:
        color = list(em.inputs['Color'].default_value[:3])
        glow = em.inputs['Strength'].default_value
    kind = 'solid'
    if 'luyin water, light wind' in name:
        kind = 'water'
    elif any(n.type in ('BSDF_TRANSPARENT','BSDF_GLASS') for n in nodes) and 'leaf' not in name:
        kind = 'glass'
    elif any(n.type=='TEX_BRICK' for n in nodes) or 'paver' in name or 'granite sett' in name:
        kind = 'paving'
    elif any(n.type=='TEX_IMAGE' and n.image and 'concrete_floor' in n.image.name for n in nodes):
        kind = 'masonry'
    if 'tree_small_02_' in name:
        color = [.13,.20,.073] if 'leaves' in name else [.14,.105,.064]
        kind = 'solid'
    return dict(name=m.name, color=color, glow=glow, kind=kind)


def reduce_tree(v, t, ids, foliage):
    """Keep woody silhouettes and replace dense blade clusters at their actual positions."""
    wood = ~foliage
    # Slender twigs may vanish at this scale, while the trunks and boughs survive.
    q, remap = np.unique(np.rint(v/.075).astype('i'), axis=0, return_inverse=True)
    remap = remap.ravel()
    wt = remap[t[wood]]
    keep = (wt[:,0]!=wt[:,1]) & (wt[:,1]!=wt[:,2]) & (wt[:,0]!=wt[:,2])
    wv, wt, wm = q*.075, wt[keep], ids[wood][keep]
    if not foliage.any():
        return wv,wt,wm
    centers = v[t[foliage]].mean(axis=1)
    size = max(.13, np.ptp(v,axis=0).max()/50)
    _, pick = np.unique(np.floor(centers/size).astype('i'), axis=0, return_index=True)
    centers = centers[pick]
    rng = np.random.default_rng(6301)
    angle = rng.uniform(0, np.pi*2, len(pick))
    u = np.column_stack((np.cos(angle),np.sin(angle),rng.uniform(-.65,.8,len(pick))))*size*.88
    d = np.column_stack((-np.sin(angle),np.cos(angle),rng.uniform(-.8,.65,len(pick))))*size*.80
    lv = np.stack((centers-u,centers+d,centers+u,centers-d),axis=1).reshape(-1,3)
    base = len(wv) + 4*np.arange(len(pick))[:,None]
    lt = (base+np.array([0,1,2,0,2,3])).reshape(-1,3)
    return np.vstack((wv,lv)), np.vstack((wt,lt)), np.r_[wm,np.repeat(ids[foliage][pick],2)]


def lamps():
    frame=np.array(basis(0,0,0).inverted())
    lights=[]
    for ob in bpy.data.collections[WARD].all_objects:
        if ob.type!='LIGHT' or ob.hide_render or ob.data.energy<=0:
            continue
        transform=frame@np.array(ob.matrix_world)
        pos=AXES@transform[:3,3]*1000
        direction=-AXES@transform[:3,2]
        direction/=np.linalg.norm(direction)
        if ob.data.energy>.1:
            continue
        lights.append(dict(p=pos.tolist(),d=direction.tolist(),power=ob.data.energy*1e6,
                           color=list(ob.data.color),omni=ob.data.type=='POINT'))
    (OUT.parent/'lights.json').write_text(json.dumps(lights))


def build():
    if not bpy.context.scene.get('North quay frontage'):
        raise ValueError('Expected North Quay master')
    OUT.mkdir(parents=True, exist_ok=True)
    lamps()
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    transform = np.array(basis(0,0,0).inverted())
    root = bpy.data.collections[WARD]
    objects = set(root.all_objects)
    objects.update(o for o in scene.objects if o.name.startswith('Luyin / '))
    bins = defaultdict(list)
    material_ids = {}
    materials = []
    cached = {}
    for ob in sorted(objects, key=lambda o:o.name):
        if ob.type not in ('MESH','FONT','CURVE') or ob.hide_render:
            continue
        ev = ob.evaluated_get(dg)
        k = (ob.type, ob.data.as_pointer()) if not ob.modifiers else ('object', ob.name)
        overrides=tuple((i,s.material.name if s.material else '') for i,s in enumerate(ob.material_slots) if s.link=='OBJECT')
        if overrides:
            k=(k,overrides)
        # Linked residents, trees and vehicles reuse the evaluated local geometry.
        if k not in cached:
            mesh = ev.to_mesh()
            mesh.calc_loop_triangles()
            v = read(mesh.vertices,'co',3,'f')
            t = read(mesh.loop_triangles,'vertices',3,'i')
            slots = [s.material for s in ev.material_slots] or list(mesh.materials) or [None]
            lookup = []
            for mat in slots:
                name = mat.name if mat else 'Default'
                if name not in material_ids:
                    material_ids[name] = len(materials)
                    materials.append(surface(mat))
                lookup.append(material_ids[name])
            ids = np.array(lookup,'u2')[read(mesh.loop_triangles,'material_index',1,'i')]
            if ob.data.name.startswith(('River arboretum /','Square / serviceberry','Park tree /','BezierCurve.003')):
                leaves = np.array([any(x in m['name'].lower() for x in
                    ('leaf','leaves','foliage','sun and shade')) for m in materials])
                v,t,ids = reduce_tree(v,t,ids,leaves[ids])
            ev.to_mesh_clear()
            cached[k] = v,t,ids
        v,t,ids = cached[k]
        if not len(t):
            continue
        mat = transform @ np.asarray(ev.matrix_world)
        world = ((v @ mat[:3,:3].T+mat[:3,3]) @ AXES.T)*1000
        tris = world[t].astype('f')
        center = tris.mean(axis=1)
        mask = (abs(center[:,0])<900) & (center[:,2]>-990) & (center[:,2]<800)
        tris,center,mi = tris[mask],center[mask],ids[mask]
        if not len(mi):
            continue
        cell = np.floor(center[:,[0,2]]/CELL).astype('i')
        keys = cell[:,0]*100+cell[:,1]
        order = np.argsort(keys,kind='stable')
        for sl in np.split(order, np.flatnonzero(np.diff(keys[order]))+1):
            coord = tuple(cell[sl[0]].tolist())
            bins[coord].append((tris[sl], mi[sl]))
    manifest = []
    total = 0
    with (OUT/'city.bin.tmp').open('wb') as out:
        for coord, parts in sorted(bins.items()):
            pos = np.concatenate([p[0] for p in parts]).reshape(-1,3)
            ids = np.concatenate([p[1] for p in parts])
            low, high = pos.min(axis=0),pos.max(axis=0)
            span = np.maximum(high-low,.00001)
            packed = np.empty((len(pos),4),dtype='<u2')
            packed[:,:3] = np.rint((pos-low)/span*65535).clip(0,65535)
            packed[:,3] = np.repeat(ids,3)
            vertices, indices = np.unique(packed.view('<u8').ravel(), return_inverse=True)
            indices = indices.astype('<u4')
            offset = out.tell()
            out.write(vertices.tobytes())
            out.write(indices.tobytes())
            manifest.append(dict(cell=coord, min=low.tolist(), span=span.tolist(),
                offset=offset, vertices=len(vertices), indices=len(indices)))
            total += len(indices)//3
    (OUT/'city.bin.tmp').replace(OUT/'city.bin')
    (OUT/'city.json').write_text(json.dumps(dict(cells=manifest, materials=materials,
        triangles=total),ensure_ascii=False,separators=(',',':')), encoding='utf-8')
    print('WALK MESH', total, 'triangles', len(bins), 'cells', flush=True)

if __name__=='__main__':
    if '--lights' in sys.argv:
        lamps()
    else:
        build()
