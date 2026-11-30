"""Check the selected river course, bridge passage and southern road sight lines.

Run with Blender against the assembled River Run scene. Results are written to
the local proof directory alongside the camera studies.
"""
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'production/v3')]
from cinematography import CUTS, route, time_at
from river_ward.common import far, near, point
from river_ward.panorama_quay import datum
from river_ward.water_surface import WATER_OBJECT
from river_ward.waterfront import bridge_z


def main():
    scene = bpy.context.scene
    water = scene.objects[WATER_OBJECT]
    report = {}
    route_samples = []
    for frame in range(1,901):
        x,y = route(time_at(frame))
        if 30 <= x <= 50:
            scene.frame_set(frame)
            water_z=datum(water.evaluated_get(bpy.context.evaluated_depsgraph_get()),x,y)
            route_samples.append((frame, bridge_z(y)-1.35-water_z,
                                  min(y-near(40)-40,far(40)-39-y)))
        if not near(x)+8 < y < far(x)-8:
            raise ValueError(f'Launch outside the navigation channel at frame {frame}')
    report['bridge'] = {'boat_centre_below_deck_frames':[route_samples[0][0],route_samples[-1][0]],
                        'minimum_water_to_low_steel_m':round(min(r[1] for r in route_samples),2),
                        'minimum_centre_to_pier_axis_m':round(min(r[2] for r in route_samples),2)}

    # Check the four ends of the southern street grid beyond the last refined
    # cross street at y=-190. An occlusion is counted only for a hit on actual
    # authored building geometry. Uncovered samples require visual inspection.
    architecture = [(o,o.matrix_world.inverted()) for o in scene.objects if o.type=='MESH' and
                    (o.name.endswith((' / street building',' / tower')) or o.name.startswith('鹭汀桥 / '))]
    portals = [(x,y,z) for x in (-158,-72,40,152) for y in (-202,-240) for z in (.5,3)]
    uncovered = []
    secondary = {}
    in_frame = 0
    screened = 0
    for first,last,title,_ in CUTS:
        frames = sorted({first,last,*range(first,last+1,12)})
        for frame in frames:
            scene.frame_set(frame)
            camera = scene.camera
            for x,y,z in portals:
                aim = point(x,y,z)
                uv = world_to_camera_view(scene,camera,aim)
                if uv.z <= 0 or not (0<uv.x<1 and 0<uv.y<1):
                    continue
                in_frame += 1
                eye = camera.matrix_world.translation
                blocked = False
                for building,inv in architecture:
                    origin = inv @ eye
                    line = inv @ aim-origin
                    if building.ray_cast(origin,line.normalized(),distance=line.length)[0]:
                        blocked = True
                        break
                if blocked:
                    screened += 1
                else:
                    ray = aim - eye
                    yes,_,_,_,ob,_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),eye,
                                                    ray.normalized(),distance=ray.length)
                    if yes and not ob.hide_render:
                        secondary[ob.name] = secondary.get(ob.name,0)+1
                    else:
                        uncovered.append(dict(frame=frame,portal=[x,y,z],image_uv=[round(uv.x,4),round(uv.y,4)]))
    report['southern_exits'] = {'sampled_centres_and_tops_m':portals,'in_frame':in_frame,
                                'obscured_by_solid_buildings_or_bridge':screened,'other_occlusion':secondary,
                                'uncovered_road_samples':uncovered}
    hull = next(o for o in scene.objects if '01 / planing hull' in o.name)
    corners = [Vector(co) for co in hull.bound_box]
    margin_names = ('left','right','bottom','top')
    report['minimum_hull_margin_per_shot'] = {}
    for shot,(first,last,title,_) in enumerate(CUTS,1):
        if shot == 4:
            continue  # Pedestrian cutaway leaves the boat off screen.
        margins = []
        for f in range(first,last+1):
            scene.frame_set(f)
            projected = [world_to_camera_view(scene,scene.camera,hull.matrix_world@co) for co in corners]
            margins.append((min(p.x for p in projected),min(1-p.x for p in projected),
                            min(p.y for p in projected),min(1-p.y for p in projected)))
        report['minimum_hull_margin_per_shot'][title] = dict(zip(margin_names,
                                                  [round(min(values),4) for values in zip(*margins)]))
    out = ROOT / 'proofs/river_film/sightlines.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('ROUTE',report['bridge'], 'ROAD SAMPLES',in_frame,screened,len(uncovered),flush=True)


if __name__=='__main__':
    main()
