"""Check the re-opened city set at all six standing positions, including both eyes."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'production/v3'), str(ROOT/'production/v3/vr360')]
from market_quarter.common import NAME
import views


def intersections(objects, origin, direction, reach):
    hits=[]
    for ob, inv in objects:
        vec=inv.to_3x3() @ direction
        ok, point, _, _=ob.ray_cast(inv @ origin, vec.normalized(), distance=reach*vec.length)
        if ok:
            distance=(ob.matrix_world @ point-origin).length
            hits.append((distance, ob.name))
    return sorted(hits)


def main():
    scene=bpy.context.scene
    assert scene.get('Market quarter model') and scene.camera.name=='Market scout / market_detail'
    root=bpy.data.collections[NAME]
    meshes=[o for o in root.all_objects if o.type=='MESH']
    geoms={o.data for o in meshes}
    for mesh in geoms:
        if not mesh.polygons or mesh.validate(verbose=True,clean_customdata=False):
            raise ValueError('Invalid mesh: '+mesh.name)
    # New assets are mesh geometry in the saved scene. Include the few original
    # transport and city plates that can form a ground surface at these eyes.
    base=[o for o in scene.objects if o.type=='MESH' and
          o.name.startswith(('Interchange cores /','Streets / curb lines','Road and walking network  /  06'))]
    surfaces=[(o,o.matrix_world.inverted()) for o in meshes+base]
    for key in views.QUARTER:
        camera=bpy.data.objects['Market scout / '+key]
        matrix=camera.matrix_world
        heading=matrix.to_quaternion()
        expected,_,_=views.scout_view(scene,key)
        assert (matrix.translation-expected).length<.000002
        for side in (-1,1):
            eye=matrix.translation+heading @ Vector((.000032*side,0,0))
            down=heading @ Vector((0,-1,0))
            below=intersections(surfaces,eye,down,.003)
            if not below or not 1.35<=below[0][0]*1000<=1.9:
                raise ValueError(f'{key}: eye level {below[:2]}')
            for j in range(12):
                angle=math.tau*j/12
                ray=heading @ Vector((math.sin(angle),0,-math.cos(angle)))
                blocked=intersections(surfaces,eye,ray,.00032)
                if blocked:
                    raise ValueError(f'{key}: eye obstructed at {blocked[0]}')
            print('EYE',key,side,round(1000*below[0][0],3),below[0][1],flush=True)
    print('SET',len(meshes),'mesh objects',len(geoms),'unique meshes',
          sum(len(m.polygons) for m in geoms),'unique polygons',flush=True)


if __name__=='__main__':
    main()
