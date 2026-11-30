"""Compare the first building rows at the two original riverside eye positions."""
import math
from statistics import median

from mathutils import Vector

from river_ward import north_front_east as east
from river_ward import north_front_west as west
from river_ward.cameras import VIEWS
from river_ward.common import basis, point


def angular_profile(eye, models, across):
    origin=point(*eye)
    axes=basis(*eye).to_3x3()
    transforms=[]
    for ob in models:
        inv=ob.matrix_world.inverted()
        transforms.append((ob,inv@origin,inv.to_3x3()))
    heights=[]
    for angle in range(-85,86):
        az=math.radians(angle)
        bearing=Vector((math.sin(az),across*math.cos(az),0))
        elevations=[]
        for band in range(-6,85):
            el=math.radians(band*.2)
            ray=axes@(bearing*math.cos(el)+Vector((0,0,math.sin(el))))
            for ob,start,rotation in transforms:
                local=rotation@ray
                if ob.ray_cast(start,local.normalized(),distance=local.length*.80)[0]:
                    elevations.append(band*.2)
                    break
        if len(elevations)>3:
            heights.append(max(elevations)-min(elevations))
    return {'azimuth_samples_with_building_deg':len(heights),
            'median_first_row_height_deg':round(median(heights),2) if heights else 0}


def report(scene):
    # Only the built envelope of the first row is measured. Trees, the bridge
    # and more distant towers are intentionally outside this architectural test.
    west_objects=[scene.objects[w.street] for w in west.WINGS]
    north=west_objects+[scene.objects['图书馆门廊 / Library gate']]
    north += [scene.objects[p.name] for p in east.BUILDING_PLOTS]
    south=[scene.objects[name+' / street building'] for name in (
        'Tidal Studios','Harbour Clock House','Tide Exchange','River Reading Rooms','Lock Offices','Tide Gauge Hall')]
    return {
        'adjoining_building_wings':len(west.WINGS)+len(east.BUILDING_PLOTS),
        'waterfront_blocks':len(west.BLOCK_RANGES)+len(east.BLOCKS),
        'first_row_building_span_along_x_m':round(sum(w.b-w.a for w in west.WINGS)+
                                                  sum(p.right-p.left for p in east.BUILDING_PLOTS),2),
        '03_to_north':angular_profile(VIEWS['03 Embankment'][0],north,1),
        '09_to_south':angular_profile(VIEWS['09 Bridge profile'][0],south,-1),
    }
