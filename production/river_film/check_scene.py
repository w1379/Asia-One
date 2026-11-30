"""Read-only inspection of a reopened River Run .blend. Runs on the CPU.

blender -b "scenes/Asia One - River Run.blend" --python-exit-code 1 -P production/river_film/check_scene.py
"""
import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import wave

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'production/river_film'),str(ROOT/'production/v3')]
from seakeeping import hull_pose, route, surface, wave_sample
from river_ward.common import HEIGHT, S0, X0
SHOT_STARTS = (1, 217, 367, 553, 697)
HULL = 'Tern / 01 / planing hull, chine and rubbing strake'
FOAM = 'Tern / 04 / diverging bow wave and twin jet wash'
RIG = 'Launch / running centre at waterline'
WAKE = 'Launch / wake waterline'
HISTORY = 'Tern / 05 / passage history in lake coordinates'
WATER = 'Luyin / continuous water datum'
CARS = ('Traffic / 19', 'Traffic / 20', 'Traffic / 21')


def resources(report, failures):
    totals = Counter()
    packed = []
    external = {}
    weak_paths = set()
    groups = ('images', 'sounds', 'fonts', 'volumes', 'libraries', 'movieclips', 'cache_files')
    for field in groups:
        for block in getattr(bpy.data,field):
            totals[field] += 1
            path = getattr(block,'filepath','')
            files = list(getattr(block,'packed_files',[]))
            payloads = [entry.packed_file for entry in files] or [getattr(block,'packed_file',None)]
            payloads = [p for p in payloads if p]
            if payloads:
                size = sum(p.size for p in payloads)
                packed.append((field,block.name,size))
                if not size:
                    failures.append(f'Empty packed {field}: {block.name}')
            elif path and path != '<builtin>':
                full = Path(bpy.path.abspath(path,library=block.library)).resolve()
                external[path] = (field,block.name,full)
            elif field == 'images' and block.source in ('FILE','TILED','MOVIE','SEQUENCE'):
                failures.append(f'Empty path for {block.name}')
            if field == 'volumes':
                block.grids.load()
                info = [g.name for g in block.grids]
                report.setdefault('vdb_grids',{})[block.name] = info
                if not info or block.grids.error_message:
                    failures.append(f'Unreadable VDB grids: {block.name}, {block.grids.error_message}')

    for field in ('meshes','curves','materials','images','collections','objects','node_groups'):
        for block in getattr(bpy.data,field):
            weak = block.library_weak_reference
            if weak:
                weak_paths.add(weak.filepath)
    # Blender's full external-path census also covers appended-ID references
    # and datablock types beyond the image/font/volume/sound inventory.
    for path in set(bpy.utils.blend_paths(absolute=False,packed=False)):
        if path not in external:
            full = Path(bpy.path.abspath(path)).resolve()
            external[path] = ('append source' if path in weak_paths else 'other Blender path','',full)
    records=[]
    for path,(field,name,full) in sorted(external.items()):
        exists=full.is_file()
        portable=path.startswith('//') and full.is_relative_to(ROOT)
        size=full.stat().st_size if exists else 0
        records.append(dict(kind=field,name=name,path=path,bytes=size,portable=portable,
                            project_path=full.relative_to(ROOT).as_posix() if full.is_relative_to(ROOT) else None,
                            weak_append_reference=field=='append source'))
        if not portable or not size:
            failures.append(f'Nonportable or missing {field}: {path} ({size} bytes)')
    report.update(resources=dict(counts=dict(totals),packed=packed,external=records))


def surface_offset(water, world):
    up = Vector((0,-world.y,-world.z)).normalized()
    inv=water.matrix_world.inverted()
    start=inv @ (world+.016*up)
    end=inv @ (world-.016*up)
    hit,location,_,_=water.ray_cast(start,(end-start).normalized(),distance=(end-start).length)
    if not hit:
        return None
    return (world - water.matrix_world @ location).dot(up)*1000


def lake_coords(world):
    return ((world.x-X0)*1000,4000*((math.atan2(world.z,world.y)-S0/4+math.pi)%(2*math.pi)-math.pi),
            4000-HEIGHT-1000*math.hypot(world.y,world.z))


def wake_sections(obj):
    times=obj.data.attributes['Time of closest passage'].data
    lateral=obj.data.attributes['Distance to track'].data
    return sorted((times[i].value,i) for i in range(len(times)) if abs(lateral[i].value)<.001)


def physics(scene,boat,wake,foam,water,history,sections,wings,frame):
    """Read the actual transformed boat, animated water mesh and fixed wake corridor."""
    t=(frame-1)/30
    graph=bpy.context.evaluated_depsgraph_get()
    lake=water.evaluated_get(graph)
    hull=boat.matrix_world
    p=hull.translation
    calm=wake.matrix_world.translation
    up=Vector((0,-calm.y,-calm.z)).normalized()
    orientation=hull.to_quaternion()
    forward=orientation @ Vector((1,0,0))
    port=orientation @ Vector((0,1,0))
    vertical=orientation @ Vector((0,0,1))
    heave=(p-calm).dot(up)*1000
    pitch=math.asin(max(-1,min(1,forward.dot(up))))
    roll=math.atan2(port.dot(up),vertical.dot(up))
    z,theta,bank=hull_pose(t)
    x,y=route(t)
    sx,sy,sz=lake_coords(calm)
    datum_to_water=surface_offset(lake,calm)
    if datum_to_water is None:
        raise RuntimeError(f'No evaluated reservoir under the boat at {frame}')
    keel=surface_offset(lake,hull @ Vector((0,0,-.00063)))
    freeboards=[surface_offset(lake,hull @ Vector((0,side*.0022,.00116))) for side in (-1,1)]
    if keel is None or None in freeboards:
        raise RuntimeError(f'Unmeasurable keel or gunwale at {frame}')
    shape=foam.data.shape_keys.key_blocks
    spray=max(abs(shape[side+' | entry pressure'].value-wave_sample(t,d)[1]) for side,d in [('Port',1),('Starboard',-1)])
    passage=history.evaluated_get(graph)
    drape=0.
    shift=0.
    crest_heights=[]
    for lag in (.9,2.2):
        emitted,index=min(sections,key=lambda row:abs(row[0]-(t-lag)))
        actual=passage.matrix_world @ passage.data.vertices[index].co
        ax,ay,_=lake_coords(actual)
        px,py=route(emitted)
        shift=max(shift,math.hypot(ax-px,ay-py))
        clearance=surface_offset(lake,actual)
        if clearance is None:
            raise RuntimeError(f'World wake outside lake at frame {frame}')
        drape=max(drape,abs(clearance-.018))
        for side in (-1,1):
            crest=side*(1.42+1.88*(lag+.44))
            _,offset=min(wings,key=lambda pair:abs(pair[0]-crest))
            vertex=passage.data.vertices[index+offset]
            gap=surface_offset(lake,passage.matrix_world @ vertex.co)
            if gap is None:
                raise RuntimeError(f'Wake branch outside lake at frame {frame}')
            crest_heights.append(gap)
    return {
        'heave_m':heave,'pitch_degrees':math.degrees(pitch),'roll_degrees':math.degrees(roll),
        'clear_keel_depth_m':-keel,'lowest_gunwale_m':min(freeboards),'wave_height_m':-datum_to_water,
        'route_xy_error_m':math.hypot(sx-x,sy-y),'still_datum_error_m':abs(sz+4.5),
        'heave_error_m':abs(heave-z),'attitude_error_degrees':math.degrees(max(abs(pitch-theta),abs(roll-bank))),
        'wave_field_error_m':abs(datum_to_water+surface(t,x,y)),
        'wake_centreline_error_from_18mm_m':drape,'wake_track_error_m':shift,'spray_response_error':spray,
        'minimum_wake_crest_height_m':min(crest_heights),'maximum_wake_crest_height_m':max(crest_heights),
    }


def passage_field(history, sections, failures):
    mesh=history.data
    for name,side in [('Port impact',1),('Starboard impact',-1)]:
        pressure=mesh.attributes.get(name)
        if pressure is None or max(abs(pressure.data[index].value-wave_sample(t,side)[1])
                                   for t,index in sections)>.001:
            failures.append('World wake lacks the authored passage-time pressure field: '+name)
    graph=history.active_material.node_tree
    used={node.attribute_name for node in graph.nodes if node.type=='ATTRIBUTE'}
    required={'Time of closest passage','Distance to track','Port impact','Starboard impact'}
    if (not required.issubset(used) or not graph.animation_data or
            not any('frame' in f.driver.expression and f.driver.is_valid for f in graph.animation_data.drivers)):
        failures.append('World wake material does not evaluate passage time, age and lateral impact')


def roof_clearance(boat, steel):
    # A box slightly wider and higher than the satellite aerial and roof.
    # Sample both roof edges against the evaluated deck and cross-girders.
    clear=[]
    for x in (-3.7,-1.0,1.5,3.7):
        for y in (-1.45,0,1.45):
            eye=boat.matrix_world @ Vector((.001*x,.001*y,.00322))
            up=Vector((0,-eye.y,-eye.z)).normalized()
            for ob,inv in steel:
                begin=inv@eye
                direction=inv.to_3x3() @ (up*.012)
                ok,hit,_,_=ob.ray_cast(begin,direction.normalized(),distance=direction.length)
                if ok:
                    clear.append((ob.matrix_world@hit-eye).dot(up)*1000)
    return min(clear) if clear else None


def motion(scene, report, failures):
    markers = sorted((m.frame,m.camera.name if m.camera else None) for m in scene.timeline_markers)
    report['camera_markers']=markers
    if tuple(x for x,_ in markers)!=SHOT_STARTS or len(set(n for _,n in markers))!=5:
        failures.append('Expected the five published shots and their complete cut list')
    if any(n is None for _,n in markers):
        failures.append('Camera marker without a bound camera')
        return
    required = (RIG,WAKE,FOAM,HULL,WATER,*CARS)
    missing=[n for n in required if n not in scene.objects]
    failures.extend('Missing '+n for n in missing)
    if missing:
        return
    boat, wake, foam, hull, water, *vehicles = [scene.objects[n] for n in required]
    history=scene.objects.get(HISTORY)
    old_study=history is None and 'Study' in Path(bpy.data.filepath).stem
    if not old_study and (history is None or history.parent or not history.modifiers or not water.modifiers):
        failures.append('Missing independent, surface-following passage wake or deforming water')
        return
    sections=[] if old_study else wake_sections(history)
    if not old_study and (not sections or sections[0][0]>-2.3 or sections[-1][0]<30):
        failures.append('Passage history does not cover pre-roll and the complete route')
        return
    wings=[]
    if not old_study:
        passage_field(history,sections,failures)
        ages=history.data.attributes['Time of closest passage'].data
        across=history.data.attributes['Distance to track'].data
        stamp,centre=sections[0]
        wings=[(across[i].value,i-centre) for i in range(len(ages)) if abs(ages[i].value-stamp)<.0001]
    steel=[(o,o.matrix_world.inverted()) for o in scene.objects if o.name.startswith('鹭汀桥 / ') and o.type=='MESH']
    bridge_clear=[]
    if not (foam.parent==wake and hull.parent and hull.parent.parent==boat):
        failures.append('Mesh parenting does not isolate the hull from the wake datum')
    graph=foam.active_material.node_tree
    drivers=list(graph.animation_data.drivers) if graph.animation_data else []
    if not any('frame' in f.driver.expression and f.driver.is_valid for f in drivers):
        failures.append('Foam density has no live time driver')
    for obj in (boat,wake,*vehicles,*[scene.objects[name] for _,name in markers]):
        if not (obj.animation_data and obj.animation_data.action):
            failures.append(f'No motion action on {obj.name}')
    # Retain sampled records at the cuts and each second, evaluating every
    # release frame against the actual animated meshes before reducing bounds.
    frames=set(range(1,901,30))
    for first,last in zip(SHOT_STARTS,(*SHOT_STARTS[1:],901)):
        frames.update((first,(first+last-1)//2,last-1))
    samples=[]
    cams=defaultdict(list)
    car_positions=defaultdict(list)
    walkers=[o for o in scene.objects if o.type=='MESH' and o.data.name.startswith('Quayside gait / ')]
    foot_traffic=defaultdict(list)
    stride=defaultdict(list)
    positions=[]
    bearings=[]
    readings=[]
    for frame in (sorted(frames) if old_study else range(1,901)):
        scene.frame_set(frame)
        active=scene.camera
        intended=next(n for f,n in reversed(markers) if f<=frame)
        if active.name!=intended:
            failures.append(f'Frame {frame} bound to {active.name}, expected {intended}')
        cams[active.name].append(active.matrix_world.translation.copy())
        p=boat.matrix_world.translation.copy()
        w=wake.matrix_world.translation.copy()
        horizon=Vector((0,-w.y,-w.z)).normalized()
        foam_axis=(wake.matrix_world.to_quaternion() @ Vector((0,0,1))).normalized()
        tilt=math.degrees(foam_axis.angle(horizon))
        if old_study:
            offset,foam_offset=surface_offset(water,p),surface_offset(water,w)
            if offset is None or abs(offset)>.08 or foam_offset is None or abs(foam_offset)>.035 or tilt>.08:
                failures.append(f'Study datum outside tolerance at {frame}')
            samples.append(dict(frame=frame,camera=active.name,boat_m=offset,wake_m=foam_offset))
        else:
            measured=physics(scene,boat,wake,foam,water,history,sections,wings,frame)
            measured['wake_axis_error_degrees']=tilt
            readings.append(measured)
            if 420 <= frame <= 530:
                clearance=roof_clearance(boat,steel)
                if clearance is not None:
                    bridge_clear.append((clearance,frame))
            if frame in frames:
                samples.append(dict(frame=frame,camera=active.name,**measured))
        positions.append(p)
        bearings.append(boat.matrix_world.to_quaternion() @ Vector((1,0,0)))
        for car in vehicles:
            car_positions[car.name].append(car.matrix_world.translation.copy())
        if 553<=frame<=696:
            for person in walkers:
                foot_traffic[person.name].append(person.matrix_world.translation.copy())
                stride[person.name].append(person.data.shape_keys.key_blocks['Contralateral stride'].value)
    length=lambda sequence:sum((b-a).length for a,b in zip(sequence,sequence[1:]))*1000
    travelled=length(positions)
    min_forward=min(b.dot((q-p).normalized()) for b,p,q in zip(bearings,positions,positions[1:]))
    if not 290<travelled<340 or min_forward<.995:
        failures.append(f'Boat route or forward alignment incorrect: {travelled} m, dot {min_forward}')
    cam_travel={n:length(seq) for n,seq in cams.items()}
    car_travel={n:length(seq) for n,seq in car_positions.items()}
    walking={n:dict(travel_m=length(steps),gait_range=max(stride[n])-min(stride[n]))
             for n,steps in foot_traffic.items()}
    if 'Study' not in Path(bpy.data.filepath).stem and (len(walkers)!=5 or any(
            v['travel_m']<4 or v['gait_range']<.6 for v in walking.values())):
        failures.append('Walking cast did not cross the merchant quay with articulated movement')
    if any(v<2 for v in cam_travel.values()) or any(v<100 for v in car_travel.values()):
        failures.append('Stationary or unexpectedly short camera/traffic action')
    report.update(samples=samples,boat_route_m=travelled,minimum_bow_alignment=min_forward,
                  camera_travel_m=cam_travel,traffic_travel_m=car_travel,quay_walkers=walking)
    if readings:
        summary={k:[min(v[k] for v in readings),max(v[k] for v in readings)] for k in readings[0]}
        # Subdivision interpolates a continuous crest across finite triangles
        # on the kilometre-scale reservoir. The shape keys use two-frame keys.
        limits={'route_xy_error_m':.007,'still_datum_error_m':.003,'heave_error_m':.008,
                'attitude_error_degrees':.08,'wave_field_error_m':.015,
                'wake_track_error_m':.007,'wake_centreline_error_from_18mm_m':.012,
                'spray_response_error':.12,'wake_axis_error_degrees':.08}
        for key,limit in limits.items():
            if summary[key][1]>limit:
                worst=max(range(len(readings)),key=lambda i:readings[i][key])
                failures.append(f'{key} exceeds {limit} at frame {worst+1}: {readings[worst][key]:.5f}')
        if summary['clear_keel_depth_m'][0]<.22 or summary['lowest_gunwale_m'][0]<.5:
            failures.append('Hull loses running immersion or the free surface overtops its freeboard')
        if not bridge_clear or min(bridge_clear)[0]<1.0:
            failures.append('Bridge clearance above the moving cabin cannot be established')
        report['seakeeping']={'frames':len(readings),'bounds':summary,'tolerances':limits,
                              'minimum_roof_clearance_m_and_frame':min(bridge_clear) if bridge_clear else None}


def audio(scene,study,report,failures):
    strips=list(scene.sequence_editor.strips) if scene.sequence_editor else []
    records=[]
    for strip in strips:
        if strip.type!='SOUND':
            failures.append('Unexpected sequence track: '+strip.name)
            continue
        path=Path(bpy.path.abspath(strip.sound.filepath))
        with wave.open(str(path),'rb') as inp:
            channels,rate,frames=inp.getnchannels(),inp.getframerate(),inp.getnframes()
        records.append(dict(file=strip.sound.filepath,channel=strip.channel,mute=strip.mute,
                            gain=strip.volume,start=strip.frame_final_start,end_exclusive=strip.frame_final_end,
                            channels=channels,rate=rate,samples=frames))
        if (strip.frame_final_start,strip.frame_final_end,strip.mute,strip.volume,channels,rate,frames)!=(1,901,False,1,2,48000,1440000):
            failures.append('Printmaster duration, track placement or stereo format incorrect')
    if len(records)!=int(not study):
        failures.append('Expected one stereo printmaster in the final file, and silent camera studies')
    report['audio_tracks']=records


def rebuild_files(report, source, failures):
    """List repository-relative sources used to rebuild, including audio and ASS typography."""
    here=ROOT/'production/river_film'
    base=ROOT/'production/v3'
    sources={p for p in here.iterdir() if p.suffix.lower() in ('.py','.md','.ass')}
    todo=[p for p in sources if p.suffix=='.py']
    while todo:
        path=todo.pop()
        tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            if isinstance(node,ast.ImportFrom):
                names=[node.module] if node.module else []
                names.extend(f'{node.module}.{n.name}' for n in node.names if node.module)
            elif isinstance(node,ast.Import):
                names=[n.name for n in node.names]
            else:
                continue
            for name in names:
                for prefix in (here,base,ROOT/'production'):
                    candidate=prefix.joinpath(*name.split('.')).with_suffix('.py')
                    if candidate.is_file() and candidate not in sources:
                        sources.add(candidate)
                        todo.append(candidate)
    files={'production_source':sources|{ROOT/'audio/v2/mix.py'},
           'editable_scene':{source},
           'city_build_input':{ROOT/'scenes/Asia One - Luyin North Quay.blend'},
           'title_fonts':{ROOT/'media/fonts/NotoSerifSC-VF.ttf',ROOT/'media/fonts/NotoSansJP-Regular.ttf'}}
    for entry in report['resources']['external']:
        if entry['project_path']:
            group='append_provenance' if entry['weak_append_reference'] else 'scene_runtime'
            files.setdefault(group,set()).add(ROOT/entry['project_path'])
    sound_manifest=ROOT/'audio/river_film/measurements.json'
    if sound_manifest.is_file():
        sound_files=json.loads(sound_manifest.read_text(encoding='utf8'))['source_sha256']
        files['production_audio']={ROOT/'audio/sources'/name for name in sound_files}
        files['audio_measurements']={sound_manifest}
        for name,expected in sound_files.items():
            audio_file=ROOT/'audio/sources'/name
            if audio_file.is_file():
                with audio_file.open('rb') as stream:
                    if hashlib.file_digest(stream,'sha256').hexdigest()!=expected:
                        failures.append(f'Changed production recording: {name}')
    elif not 'Study' in source.stem:
        failures.append('Missing sound source manifest')
    paths={}
    for group,items in files.items():
        paths[group]=sorted(path.relative_to(ROOT).as_posix() for path in items)
        failures.extend(f'Missing rebuild source: {p}' for p in items if not p.is_file())
    report['rebuild_files']=paths


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source=Path(bpy.data.filepath)
    if not source.is_file() or not source.name.startswith('Asia One - River Run'):
        raise ValueError('Open the saved River Run master or its camera study')
    study='Study' in source.stem
    scene=bpy.context.scene
    render=scene.render
    with source.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    fmt=dict(engine=render.engine,dimensions=[render.resolution_x,render.resolution_y,render.resolution_percentage],
             pixels=[render.pixel_aspect_x,render.pixel_aspect_y],fps=render.fps/render.fps_base,
             first=scene.frame_start,last=scene.frame_end,format=render.image_settings.file_format,
             depth=render.image_settings.color_depth,colour_mode=render.image_settings.color_mode,
             compositor=render.use_compositing,sequence_image_render=render.use_sequencer,
             blur=render.use_motion_blur,shutter=render.motion_blur_shutter,view=scene.view_settings.view_transform,
             multiview=render.use_multiview,crop=render.use_border)
    failures=[]
    if not (fmt['dimensions']==[1920,1080,100] and fmt['pixels']==[1,1] and fmt['fps']==30
            and (fmt['first'],fmt['last'])==(1,900) and fmt['engine']=='CYCLES' and fmt['format']=='PNG'
            and fmt['depth']=='16' and fmt['colour_mode']=='RGB' and fmt['compositor'] and fmt['blur']
            and not (fmt['multiview'] or fmt['crop'] or fmt['sequence_image_render'])):
        failures.append('Native exposure settings differ from the 1080p30 release')
    report=dict(scene=source.name,sha256=digest,blender=bpy.app.version_string,render=fmt,failures=failures)
    resources(report,failures)
    motion(scene,report,failures)
    audio(scene,study,report,failures)
    rebuild_files(report,source,failures)
    dest=args.report or ROOT/'proofs/river_film'/('camera-study-audit.json' if study else 'scene-audit.json')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('SCENE AUDIT',dest,flush=True)
    if failures:
        raise RuntimeError('\n'.join(failures))
    print('Verified reopened scene, all five shots, native exposures, assets and stereo timeline',flush=True)


if __name__=='__main__':
    main()
