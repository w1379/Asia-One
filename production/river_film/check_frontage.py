"""Check the inherited south-bank blocks identified in the Study B closing frame.

Read-only CPU check. In the 768x432 camera study at frame 900 the marked area
runs from x=653 to the right edge and from y=213 to y=380, measured from the
upper left. Source survey coordinates and mesh indices are independent of the
annotated photograph. Use --frames 900:900 to repeat the baseline or omit
--frames for the complete 1..900 edit. Run after reopening the inspected .blend.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
BLOCKS='Luyin / apartments, public library and business quarter'
PARK='Luyin / contoured reservoir, quay and promenade'
REGIONS={
    'strip-window block':(BLOCKS,range(1920,1940)),
    'dark block':(BLOCKS,range(1940,1955)),
    'flanking meadow':(PARK,(1718,1720,1748,1749,1750,1751,1752)),
}


def trim(points, distances):
    result=[]
    for i,b in enumerate(points):
        a=points[i-1]
        da,db=distances[i-1],distances[i]
        if (da>=0)!=(db>=0):
            result.append(a+(b-a)*(da/(da-db)))
        if db>=0:
            result.append(b)
    return np.array(result)


def clipped(poly, projection):
    # Preserve world XYZ for accurate ray endpoints; the six signed clip
    # distances are linear functions of the homogeneous world positions.
    for dim,sign in ((0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1)):
        distances=poly @ (projection[3]+sign*projection[dim])
        if np.max(distances)<0:
            return []
        if np.min(distances)<0:
            poly=trim(poly,distances)
    return poly


def samples(poly):
    # Sample the clipped polygon (also when only a small corner enters frame)
    # at its centre and on three inset rings. Max gap depends on face size.
    centre=np.mean(poly,axis=0)
    yield centre[:3]
    for fraction in (.30,.65,.96):
        for index,p in enumerate(poly):
            q=poly[index-1]
            for step in (0,.25,.5,.75):
                boundary=p+(q-p)*step
                yield (centre+(boundary-centre)*fraction)[:3]


def screen(p, matrix):
    q=matrix @ np.array((*p,1))
    return [round(float(960*(1+q[0]/q[3])),2),round(float(540*(1-q[1]/q[3])),2)]


def cast(scene, graph, eye, sample, objname, indices, blockers):
    point=Vector(sample)
    # Adjacent sightlines through a clock tower or quay wall also intersect
    # that mesh. Reuse previously verified blockers' object-space ray trees.
    # Every test is still an intersection of this ray with actual polygons.
    for tree,inv in blockers.values():
        a,b=inv@eye,inv@point
        span=b-a
        length=span.length
        if length>0 and tree.ray_cast(a,span/length,length*.99990)[0] is not None:
            return False
    delta=point-eye
    heading=delta.normalized()
    start=eye
    for _ in range(24):
        length=(point-start).dot(heading)
        if length<=.00002:
            return True
        hit,loc,_,idx,obj,instance=scene.ray_cast(graph,start,heading,distance=length+.000025)
        if not hit:
            # An endpoint with no interposed geometry is visible.
            return True
        if obj.hide_render or not obj.visible_camera or all(c.hide_render for c in obj.users_collection):
            start=loc+.00003*heading
            continue
        if obj.name==objname and idx in indices:
            return True
        if (point-loc).length<.00003:
            return True
        if objname==BLOCKS and obj.name=='Luyin / shop windows, handrails, benches and residents' and (point-loc).length<.002:
            return True
        if (obj.type=='MESH' and obj.name not in (BLOCKS,PARK,'Luyin / shop windows, handrails, benches and residents')
                and not (obj.parent or obj.animation_data or obj.data.shape_keys or obj.constraints or obj.modifiers)
                and instance==obj.matrix_world and len(blockers)<32):
            signature=(obj.name,tuple(round(x,7) for row in instance for x in row))
            if signature not in blockers:
                blockers[signature]=(BVHTree.FromObject(obj,graph),instance.inverted())
        return False
    # Traversal exceeded the cap. Report a potential sightline.
    return True


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--frames',default='1:900')
    args.add_argument('--report',type=Path,default=ROOT/'proofs/river_film/frontage-audit.json')
    opts=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    low,high=map(int,opts.frames.split(':'))
    scene=bpy.context.scene
    source=Path(bpy.data.filepath)
    supported = 'River Run' in source.name or source.name == 'Asia One - Luyin City.blend'
    if not (1<=low<=high<=900 and supported):
        raise ValueError('Open a Luyin shooting scene and specify frame endpoints inside 1..900')
    source_stat=source.stat()
    with source.open('rb') as inp:
        sha=hashlib.file_digest(inp,'sha256').hexdigest()
    targets={}
    for name,(objname,ids) in REGIONS.items():
        mesh=scene.objects[objname]
        targets[name]=[]
        for idx in ids:
            face=mesh.data.polygons[idx]
            if objname==PARK and 'meadow' not in mesh.material_slots[face.material_index].name:
                raise ValueError(f'Ground face changed: {idx}')
            targets[name].append(np.array([(*(mesh.matrix_world@mesh.data.vertices[j].co),1)
                                           for j in face.vertices],dtype=float))
    frames=[]
    visible=Counter()
    num_rays=0
    blockers={}
    for f in range(low,high+1):
        scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        camera=scene.camera.evaluated_get(graph)
        eye=camera.matrix_world.translation.copy()
        projection=np.asarray(camera.calc_matrix_camera(graph,x=1920,y=1080)@camera.matrix_world.inverted())
        statuses={}
        for name,(objname,ids) in REGIONS.items():
            in_frame=0
            exposed=None
            for poly in targets[name]:
                patch=clipped(poly,projection)
                if len(patch)<3:
                    continue
                in_frame+=1
                if exposed:
                    continue
                for p in samples(patch):
                    num_rays+=1
                    if cast(scene,graph,eye,p,objname,ids,blockers):
                        exposed=screen(p,projection)
                        break
            if exposed:
                visible[name]+=1
            statuses[name]=dict(clipped_faces=in_frame,first_exposed_pixel=exposed)
        frames.append(dict(frame=f,camera=camera.name,regions=statuses))
        if f%75==0:
            print(f'FRONTAGE {f}/{high} rays={num_rays}, detected frames={dict(visible)}',flush=True)
    if source.stat().st_mtime_ns!=source_stat.st_mtime_ns:
        raise RuntimeError('The saved scene changed during inspection. Reopen the intended version.')
    result=dict(blend=source.name,sha256=sha,study_b_roi_768=[653,213,767,380],rays=num_rays,
                method='Six-plane clipping of all 35 measured block faces and seven adjacent grass faces, then CPU scene ray tests on the surviving surface. First hit on target, loose glazing within 2m of a block, or clear line to endpoint counts as visible. First exposure per region per frame is recorded.',
                limits='Discrete frames, no shutter subframes. The finite surface lattice can miss narrow gaps, and render-opacity/cutout shading is not simulated by Blender geometry rays. This checks only the two low blocks and adjacent grass identified in Study B. Inspect actual rendered film for other unfinished surfaces.',
                region_faces={name:dict(object=obj,faces=list(ids)) for name,(obj,ids) in REGIONS.items()},
                visible_frame_count=dict(visible),frames=frames)
    opts.report.parent.mkdir(parents=True,exist_ok=True)
    opts.report.write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8')
    print(f'FRONTAGE DONE {len(frames)} frames, {num_rays} rays, visible {dict(visible)}',flush=True)


if __name__=='__main__':
    main()
