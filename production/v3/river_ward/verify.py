"""Reopen the saved South Bank and test street, shore and upper-level routes."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'production/v3'))
from river_ward.common import HEIGHT, S0, WARD, X0, basis, far, near, point
from river_ward.cameras import VIEWS
from river_ward import approach
from river_ward.waterfront import bridge_z, lower_z


def audit():
    scene=bpy.context.scene
    is_twilight=scene.get('South Bank study')=='Civil twilight'
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    errors=[]
    metrics={}
    def cast(x,y,z,travel,limit):
        dr=(basis(x,y,z).to_3x3()@Vector(travel)).normalized()
        origin=point(x,y,z)
        ok,p,normal,index,obj,transform=scene.ray_cast(dg,origin,dr,distance=limit*.001)
        return ((p-origin).length*1000,obj.name) if ok else (None,None)
    def support(x,y,z,tol=.07,footprint=False):
        dist,name=cast(x,y,z+.33,(0,0,-1),.63)
        if footprint and (dist is None or dist>.33+tol):
            # A shoe or wheel bridges a 6mm timber expansion joint. Check both
            # neighbouring planks; retain point checks on continuous pavements.
            hits=[cast(x+dx,y,z+.33,(0,0,-1),.63) for dx in (-.045,.045)]
            if all(gap is not None and abs(gap-.33)<tol for gap,_ in hits):
                dist,name=min(hits)
        if dist is None or abs(dist-.33)>tol:
            errors.append(['grade',round(x,2),round(y,2),round(z,2),dist,name])
        return None if dist is None else .33-dist
    root=bpy.data.collections[WARD]
    objects=list(root.all_objects)
    meshes={o.data for o in objects if o.type=='MESH'}
    metrics['object_count']=len(objects)
    metrics['unique_meshes']=len(meshes)
    metrics['unique_polygons']=sum(len(m.polygons) for m in meshes)
    metrics['departments']={c.name:len(c.all_objects) for c in root.children}
    if is_twilight:
        from river_ward.architecture import TOWERS
        from river_ward.dusk import SURVEY_FRAME
        from river_ward.water_surface import WATER_OBJECT, BED_OBJECT, DEPTH
        interiors = [scene.objects[name+' / evening perimeter rooms'] for name in TOWERS]
        metrics['tower_suites'] = sum(o['Suites'] for o in interiors)
        metrics['lit_tower_suites'] = sum(o['Lit suites'] for o in interiors)
        water = scene.objects[WATER_OBJECT].data
        bed = scene.objects[BED_OBJECT].data
        depth = [v.value for v in bed.attributes[DEPTH].data]
        metrics['reservoir'] = {'surface_quads':len(water.polygons),'bed_quads':len(bed.polygons),
                                'depth_m':[round(min(depth),2),round(max(depth),2)]}
        if not 0 < metrics['lit_tower_suites'] < metrics['tower_suites']:
            errors.append(['tower occupancy'])
        if len(water.polygons)!=len(bed.polygons) or min(depth)<=0:
            errors.append(['water and bed survey'])
        if scene.frame_current!=SURVEY_FRAME or any(scene.objects[name].visible_glossy
                for name in ('Reservoir daylight','Clerestory skylight')):
            errors.append(['twilight lighting'])
    people=[o for o in objects if o.type=='MESH' and o.data.name.startswith('Exchange residents / ')]
    positions=[]
    for o in people:
        w=o.matrix_world.translation.copy()
        xyz=((w.x-X0)*1000,4000*((math.atan2(w.z,w.y)-S0/4+math.pi)%(2*math.pi)-math.pi),
             4000-HEIGHT-math.hypot(w.y,w.z)*1000)
        positions.append((o.name,xyz,'/ sit ' in o.data.name,o.matrix_world.to_scale().z*1000))
        # In this unsaved verification process isolate the supporting geometry
        # so a ray cannot hit the person's clothes instead of the ground/seat.
        for coll in list(o.users_collection):
            coll.objects.unlink(o)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    metrics['pedestrians']=len(people)
    for n,(x,y,z),seated,scale in positions:
        d,surface=cast(x,y,z+1.27,(0,0,-1),2.5)
        expected=1.27-(.48*scale if seated else 0)
        if d is None or abs(d-expected)>.075:
            errors.append(['person support',n,d,expected,surface])
    metrics['nearest_person_by_camera_m']={}
    metrics['view_support_m']={}
    views=VIEWS.copy()
    if is_twilight:
        from river_ward.cameras import TWILIGHT_08
        views['08 Bridge and business district']=TWILIGHT_08
    for k,(eye,target,lens) in views.items():
        o=bpy.data.objects['South Bank / '+k]
        if (point(*eye)-o.matrix_world.translation).length>1e-6:
            errors.append(['camera position',k])
        optical_axis=o.matrix_world.to_quaternion() @ Vector((0,0,-1))
        aim=(point(*target)-point(*eye)).normalized()
        if (optical_axis-aim).length>.0001 or abs(o.data.lens-lens)>.001:
            errors.append(['camera direction or focal length',k])
        nearest=min(math.dist(eye,(x,y,z+.9)) for _,(x,y,z),_,_ in positions)
        metrics['nearest_person_by_camera_m'][k]=round(nearest,3)
        if nearest<7:
            errors.append(['near person',k,nearest])
        if k[:2]=='06' or (k[:2]=='08' and not is_twilight):
            continue
        d,name=cast(*eye,(0,0,-1),2.35)
        metrics['view_support_m'][k]=[d,name]
        if d is None or not 1.48<d<1.83:
            errors.append(['eye level',k,d,name])
        for a in range(0,360,30):
            obstruction,n=cast(*eye,(math.cos(math.radians(a)),math.sin(math.radians(a)),0),.4)
            if obstruction is not None:
                errors.append(['eye clearance',k,n,obstruction])
    paths={
        'market walking lane':[(x,-113.0,-.13) for x in range(-147,145,3)
                                if all(abs(x-c)>h+10 for c,h in ((-72,3.5),(40,6)))],
        'bridge cycle and traffic lanes':[(x,y,bridge_z(y)) for x in (34.86,38.61,41.21,45.12)
                                        for y in range(13,round(far(40)+36),4)],
        'bridge western footway':[(32.1,y,bridge_z(y)+.14) for y in range(14,round(far(40)-6),3)],
        'upper promenade':[(x,near(x)-9.1,.32) for x in range(-151,151,4) if abs(x-40)>12],
        'lower promenade under bridge':[(x,near(x)+5.0,lower_z(x)) for x in range(-116,136,3)],
        'west park access': [(-72,y,.17+.15*max(0,min(1,(y-16.75)/(near(-72)-32.75))))
                             for y in range(17,int(near(-72)-15),2)],
        'covered market cross-aisle':[(-24.6,y,.016) for y in range(-106,-64,2)],
        'loading ramp': [(-51.4,-59.3-d,-.14+.14*max(0,min(1,(d-2.53)/3.2))) for d in (0,1,2,3,4,5,6,7,8)],
    }
    if bpy.data.objects.get('Market Street / clinic research link') or any('research link' in o.name.lower() for o in objects):
        paths['research link']=[(74.588+(74-74.588)*j/16,-126+21.15*j/16,8.705) for j in range(17)]
    paths['north-bank street to the old grid']=[approach.location(y,offset,approach.grade(y)+h)
        for y in range(math.ceil(approach.START)+3,math.floor(approach.END),5)
        for offset,h in ((-1.0,0),(1.0,0),(approach.widths(y)[0]+.79,approach.lift(y)+.015))]
    for n,path in paths.items():
        deviations=[support(x,y,z,.10 if n in ('upper promenade','loading ramp') else .075,
                            n=='lower promenade under bridge') for x,y,z in path]
        metrics[n]={'samples':len(path),'largest_measured_grade_error_m':max((abs(v) for v in deviations if v is not None),default=None)}
    if scene.get('South Bank panorama environment'):
        from river_ward.north_bank_buildings import PLOTS
        from river_ward.panoramas import STREETS
        metrics['north_bank_buildings']=[p.name for p in PLOTS if p.name in scene.objects]
        if len(metrics['north_bank_buildings'])!=len(PLOTS):
            errors.append(['missing north bank building'])
        metrics['river_tree_count']=sum(o.name.startswith('River planting / ') and
                                      'Survey root m' in o for o in objects)
        if not metrics['river_tree_count'] or metrics['river_tree_count']!=scene['Panorama river trees']:
            errors.append(['missing river planting'])
        for number,(_,eye,_) in STREETS.items():
            d,name=cast(*eye,(0,0,-1),2.4)
            metrics['view_support_m'][number]=[d,name]
            if d is None or not 1.48<d<1.83:
                errors.append(['street panorama eye height',number,d])
            for angle in range(0,360,15):
                rad=math.radians(angle)
                obstruction,name=cast(*eye,(math.cos(rad),math.sin(rad),0),1.5)
                if obstruction is not None:
                    errors.append(['street panorama obstruction',number,angle,name])
    for coll in ('City districts / street and rooftop studies','ASIA ONE  /  CIVIL HABITAT'):
        if not bpy.data.collections.get(coll):
            errors.append(['inherited scene missing',coll])
    expected_camera='South Bank / '+('09 Bridge profile' if is_twilight else '01 Market Street')
    if scene.camera.name!=expected_camera:
        errors.append(['opening camera',scene.camera.name])
    missing=bpy.utils.blend_paths(absolute=True,packed=False,local=True)
    missed=[p for p in missing if p and not Path(p).exists() and not Path(p).parent.exists()]
    # Nonpacked image, font and grid datablocks should all resolve from the saved file.
    for data in (*bpy.data.images,*bpy.data.fonts,*bpy.data.volumes):
        if data.filepath and data.filepath!='<builtin>' and not getattr(data,'packed_file',None) and not Path(bpy.path.abspath(data.filepath)).is_file():
            missed.append(data.filepath)
    if missed:
        errors.append(['unresolved external media',missed])
    metrics['issues']=errors
    out=ROOT/'cache/v3/river_ward'
    if scene.get('North quay frontage'):
        from river_ward.north_front_check import report
        frontage=report(scene)
        metrics['frontage']=frontage
        for key,value in frontage['09_to_south'].items():
            if frontage['03_to_north'][key]<value:
                errors.append(['north first row versus south',key,frontage['03_to_north'][key],value])
        out=out/'north_front'
    elif scene.get('South Bank panorama environment'):
        out=out/'panorama_environment'
    elif is_twilight:
        out=out/'revision_dusk'
    out.mkdir(parents=True,exist_ok=True)
    (out/'model-audit.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False),encoding='utf-8')
    print('SOUTH BANK AUDIT',json.dumps(metrics,ensure_ascii=False),flush=True)
    if errors:
        raise RuntimeError(f'{len(errors)} checks require review')


if __name__=='__main__':
    audit()
