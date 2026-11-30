"""Build the South Bank into an independent, editable full-station file."""
import importlib
import os
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'production/v3'))
from river_ward import cameras
from river_ward.common import HEIGHT, S0, X0, section


def remove_superseded():
    # Retain the original reservoir bed and both quays. Excise individual old solids
    # from district-wide joined batches; removing the objects would affect 2.75 km.
    for o in bpy.context.scene.objects:
        if not o.name.startswith(('Luyin / apartments, public library','Luyin / riparian planting',
                                  'Luyin / shop windows, handrails','After dusk  /  shopfronts',
                                  'After dusk  /  glazed roof lanterns')):
            continue
        me=o.data
        co=np.empty(len(me.vertices)*3,dtype='f')
        me.vertices.foreach_get('co',co)
        T=np.asarray(o.matrix_world)
        v=co.reshape(-1,3) @ T[:3,:3].T+T[:3,3]
        x=(v[:,0]-X0)*1000
        y=4000*((np.arctan2(v[:,2],v[:,1])-S0/4+np.pi)%(2*np.pi)-np.pi)
        shore=60+12*(np.sin((X0+x/1000-4.6)*4.2)-np.sin((X0-4.6)*4.2))
        mask=(x>=-163)&(x<=159)&(y>=-196)&(y<=shore+2)
        if o.name.startswith(('Luyin / shop windows','After dusk')):
            # The old frontage lights were batched apart from their host buildings.
            # Include the complete frontage of the two boundary lots we removed.
            mask |= (x>=-186)&(x<=194)&(y>=-196)&(y<-65)
        if 'riparian planting' in o.name:
            distal=shore+23+np.clip((6.57-X0-x/1000)/.58,0,1)*(340+75*np.sin((X0+x/1000-4.3)*2.8))
            mask |= (x>12)&(x<68)&(y>distal-2)&(y<distal+58)
        if not mask.any():
            continue
        bm=bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        kill={bm.verts[int(i)] for i in np.flatnonzero(mask)}
        # Preserve the full shape of anything outside the rebuilt site, and avoid
        # sliced balconies, branches or strips of glass on neighbouring parcels.
        stack=list(kill)
        while stack:
            vtx=stack.pop()
            for edge in vtx.link_edges:
                w=edge.other_vert(vtx)
                if w not in kill:
                    kill.add(w)
                    stack.append(w)
        print('REPLACED',len(kill),o.name,flush=True)
        bmesh.ops.delete(bm,geom=list(kill),context='VERTS')
        bm.to_mesh(me)
        bm.free()
        me.update()


def main():
    if Path(bpy.data.filepath).name != 'Asia One - City Districts.blend':
        raise ValueError('Open the previous two-district master first')
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    names=['streets','transit','architecture','life','waterfront','approach']
    parts=args[1:] if args else names
    dest=ROOT/args[0] if args else ROOT/'scenes/Asia One - Luyin South Bank.blend'
    remove_superseded()
    scene=bpy.context.scene
    for name,title in zip(names,['道路与广场 / Street works','公共交通 / Mobility',
                                 '城市建筑 / City blocks','交易市场 / Exchange hall',
                                 '两岸与桥梁 / Reservoir and bridge','北岸联络路 / North approach']):
        if name in parts:
            section(title)
            importlib.import_module('river_ward.'+name).build()
            print('BUILT',name,flush=True)
    from river_ward import surfaces
    surfaces.build()
    cameras.configure(scene)
    cameras.lighting()
    scene['South Bank survey']='6.170 km / Luyin reservoir, south narrows'
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                s=a.spaces.active
                s.region_3d.view_perspective='CAMERA'
                s.region_3d.view_location=scene.camera.matrix_world @ Vector((0,0,-.042))
                s.region_3d.view_rotation=scene.camera.matrix_world.to_quaternion()
                s.region_3d.view_distance=.042
                s.clip_start=.00005
                s.clip_end=150
                s.overlay.show_overlays=False
                s.shading.type='SOLID'
                s.shading.color_type='MATERIAL'
                s.shading.light='STUDIO'
                s.shading.show_cavity=True
                s.shading.cavity_type='WORLD'
                s.shading.cavity_ridge_factor=.65
                s.shading.cavity_valley_factor=.75
    for font in bpy.data.fonts:
        if font.filepath and not font.filepath.startswith('//'):
            path=Path(bpy.path.abspath(font.filepath))
            if path.is_relative_to(ROOT/'media') and path.is_file():
                font.filepath='//../'+path.relative_to(ROOT).as_posix()
    bpy.context.preferences.filepaths.save_version=0
    # Keep partial builds alongside the master so inherited relative links work.
    assert dest.parent==ROOT/'scenes'
    temp=dest.with_name(dest.stem+'.partial.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(temp),compress=True,relative_remap=False)
    os.replace(temp,dest)
    print('SOUTH BANK',dest,flush=True)


if __name__=='__main__':
    main()
