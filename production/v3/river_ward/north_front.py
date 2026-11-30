"""Rebuild the urban frontage from the retained two-bank panorama survey."""
import math
import os
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'production/v3'))
from river_ward import north_front_courts as courts
from river_ward import north_front_east as east
from river_ward import north_front_west as west
from river_ward.common import far, section, survey_matrix
from river_ward.north_bank_buildings import lane_y
from river_ward.panorama_trees import existing_grove, vertices


SOURCE=ROOT/'scenes/Asia One - Luyin South Bank - Panorama.blend'
DEST=ROOT/'scenes/Asia One - Luyin North Quay.blend'


def reclaim_land():
    # Only retire the former garden approach and the plants on the footprint
    # of the new street. The source file retains the complete earlier layout.
    retired=('Reservoir life / graded path to the museum forecourt',
             'Reservoir life / museum walk footlight','Reservoir life / museum footlight',
             'Reservoir life / to the pump hall','Reservoir life / fern banks and waterside perennial drifts')
    for ob in list(bpy.context.scene.objects):
        if ob.name.startswith(retired):
            bpy.data.objects.remove(ob,do_unlink=True)
    stand=[(o,x,y) for o,x,y,_,_ in existing_grove()]
    for o in bpy.context.scene.objects:
        if 'Survey root m' in o:
            x,y,_=o['Survey root m']
            stand.append((o,x,y))
    for ob,x,y in stand:
        in_street=-325<x<353 and far(x)+10 < y < max(lane_y(x)+10,far(x)+58)
        if in_street or courts.contains(x,y,4):
            bpy.data.objects.remove(ob,do_unlink=True)


def plant_tree_pits(public):
    coll=section('北岸行道树 / Embankment street trees')
    meshes=[next(m for m in bpy.data.meshes if m.name.startswith('River arboretum / '+species+' '))
            for species in ('plane','zelkova')]
    sizes={}
    for mesh in meshes:
        coords=vertices(mesh)
        sizes[mesh]=(float(abs(coords[:,:2]).max()),float(coords[:,2].max()))
    rng=Random(4514)
    for i,(x,y,z) in enumerate(public.tree_pits()):
        mesh=meshes[i%2]
        tree=bpy.data.objects.new('River planting / north arcade avenue',mesh)
        coll.objects.link(tree)
        height=rng.uniform(7.7,10.0)
        span,native_height=sizes[mesh]
        scale=height/native_height
        front=west.front_y(x) if x<10 else east.front_at(x)
        # Narrower crowns by the library loggia keep the branches clear of
        # the display windows. All roots sit in actual, open tree pits.
        reach=min(rng.uniform(2.2,3.2),max(1.55,front-y-1.0))
        horizontal=reach/span
        tree.matrix_world=survey_matrix(x,y,z-.035,rng.random()*math.tau) @ Matrix.Diagonal(
            (horizontal,horizontal*.97,scale,1.))
        tree['Survey root m']=(x,y,z)
    sc=bpy.context.scene
    sc['Panorama river trees']=sum(o.name.startswith('River planting / ') and 'Survey root m' in o for o in sc.objects)


def main():
    from river_ward import north_front_public as public
    from river_ward import north_front_waterline as waterline
    from river_ward import north_front_lighting as lighting
    scene=bpy.context.scene
    if Path(bpy.data.filepath).resolve()!=SOURCE or not scene.get('South Bank panorama environment'):
        raise ValueError(f'Open the retained two-bank survey: {SOURCE}')
    reclaim_land()
    for stage in (west,east,courts,public,waterline,lighting):
        print('NORTH FRONT',stage.__name__,flush=True)
        stage.build()
        bpy.context.view_layer.update()
    plant_tree_pits(public)
    scene['North quay frontage']='Commercial embankment'
    bpy.context.view_layer.update()
    pending=DEST.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(pending),compress=True,relative_remap=False)
    os.replace(pending,DEST)
    print('SAVED NORTH FRONT',DEST,flush=True)


if __name__=='__main__':
    main()
