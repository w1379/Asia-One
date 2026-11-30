"""Render the seven-shot city edit to native 1080p30, RGB16 Cycles negatives."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import zlib
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'production/v3')]
from release import inspect_png
from folio_review import camera_pose

DEFAULT_CACHE = ROOT/'cache/river_city_film/folio-native'
CUTS = {1:'opening', 52:'park', 163:'market', 265:'towers',
        370:'crossing', 553:'north', 697:'closing'}
SOURCES = {'opening':'Asia One - Luyin City.blend', 'river':'Asia One - River Run.blend'}
PARTS = (('opening','opening',1,51), ('city','river',52,552), ('ending','river',553,900))
SAMPLES = 96
SIZE = (1920, 1080)


def write_json(path, data):
    tmp = path.with_suffix('.partial.json')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, path)


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def native_png(path):
    if not path.is_file() or path.stat().st_size < 100:
        return False
    try:
        inspect_png(path,*SIZE)
    except (ValueError,zlib.error):
        return False
    return True


def expose(part, cache, first, last):
    import bpy
    sys.path.insert(0, str(ROOT/'production/v3'))
    from photography import activate
    from river_ward.cameras import place
    scene = bpy.context.scene
    source = 'opening' if part == 'opening' else 'river'
    if Path(bpy.data.filepath).name != SOURCES[source]:
        raise ValueError('Unexpected scene for this part of the approved edit')
    if scene.render.fps != 30 or scene.render.fps_base != 1 or scene.frame_end != 900:
        raise ValueError('Source timeline differs from the approved edit')
    activate(scene)
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.cycles.samples = SAMPLES
    scene.cycles.adaptive_min_samples = SAMPLES // 5
    scene.cycles.adaptive_threshold = .025
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode, settings.color_depth = 'PNG', 'RGB', '16'
    settings.compression = 22
    _, _, lower, upper = next(p for p in PARTS if p[0] == part)
    if not lower <= first <= last <= upper:
        raise ValueError('Frame range outside its source edit')
    if part == 'city':
        for marker in scene.timeline_markers:
            marker.camera = None
        camera = bpy.data.objects.new('Folio master dolly', bpy.data.cameras.new('Folio master lens'))
        scene.collection.objects.link(camera)
        camera.data.sensor_fit, camera.data.sensor_width = 'HORIZONTAL', 36
        camera.data.clip_start, camera.data.clip_end = .00008, 120
    for frame in range(first, last+1):
        dest = cache/'native'/f'{frame:04}.png'
        if native_png(dest):
            continue
        started = time.monotonic()
        shot = CUTS[max(cut for cut in CUTS if cut <= frame)]
        scene.frame_set(frame)
        if part == 'city':
            scene.camera = camera
            # The crossing follows the same frame-based survey before and after
            # 14.3 s. The boat keeps its original world speed and position.
            place(camera, camera_pose(shot, frame))
        scene.render.motion_blur_position = 'START' if frame in CUTS else 'CENTER'
        tmp = dest.with_suffix('.partial.png')
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        if not native_png(tmp):
            raise RuntimeError(f'Invalid native negative at frame {frame}')
        os.replace(tmp, dest)
        elapsed = round(time.monotonic()-started, 2)
        write_json(cache/'last-exposure.json', dict(frame=frame, shot=shot, seconds=elapsed,
                   updated=now(), blender_pid=os.getpid(), camera=scene.camera.name))
        print(f'EXPOSED {frame:04} {shot} {elapsed} s', flush=True)


def run_stage(cache, label, args):
    for attempt in range(1, 4):
        with (cache/f'{label}.log').open('ab', buffering=0) as log:
            log.write(f'\n{now()} attempt {attempt}\n'.encode())
            worker = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            write_json(cache/'status.json', dict(stage=label, attempt=attempt, updated=now(),
                       controller_pid=os.getpid(), worker_pid=worker.pid, output=str(cache/'native')))
            if worker.wait() == 0:
                return
        if attempt < 3:
            time.sleep(12)
    raise RuntimeError(f'Stage {label} failed. See {cache/label}.log')


def run():
    sys.path.insert(0, str(ROOT/'production/river_film'))
    from run import job_lock
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=DEFAULT_CACHE)
    parser.add_argument('--blender',default=os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or 'blender')
    parser.add_argument('--start',type=int,default=1,help='First requested timeline frame, inclusive')
    parser.add_argument('--stop',type=int,default=900,help='Last requested timeline frame, inclusive')
    args=parser.parse_args()
    if not 1 <= args.start <= args.stop <= 900:
        parser.error('Require 1 <= start <= stop <= 900')
    cache=args.cache.resolve()
    native=cache/'native'
    native.mkdir(parents=True,exist_ok=True)
    with job_lock(cache/'render.lock'):
        try:
            # Rebuilt .blend bytes can differ across saves. Bind each new cache
            # to the actual input bytes before accepting a single exposure.
            recipe=dict(cuts=CUTS,size=SIZE,frames=900,fps=30,samples=SAMPLES,
                        scene_sha256={key:digest(ROOT/'scenes'/name) for key,name in SOURCES.items()})
            files=[Path(__file__), HERE/'folio_review.py', HERE/'folio_review_views.py',
                   ROOT/'production/v3/still_folio/quay_edition.py', ROOT/'production/v3/river_ward/cameras.py',
                   ROOT/'production/v3/river_ward/common.py', ROOT/'production/v3/photography.py',
                   ROOT/'production/v3/still_folio/quay_shots.py', ROOT/'production/v3/river_ward/panoramas.py',
                   ROOT/'production/cycles_device.py', ROOT/'media/axial_cirrus.vdb']
            recipe['inputs']={p.relative_to(ROOT).as_posix():digest(p) for p in files}
            recipe['cycles_device_request']=os.environ.get('ASIA_CYCLES_DEVICE','AUTO').upper()
            recipe['blender']=subprocess.check_output([args.blender,'--version'],text=True,encoding='utf8').splitlines()[0]
            receipt=cache/'native-recipe.json'
            if receipt.is_file():
                if json.loads(receipt.read_text(encoding='utf8'))!=json.loads(json.dumps(recipe)):
                    raise RuntimeError('Native inputs changed. Select a fresh --cache directory.')
            elif any(native.iterdir()):
                raise RuntimeError('Pre-existing negatives have no recipe. Select a fresh --cache directory.')
            write_json(receipt,recipe)
            for part,source,lower,upper in PARTS:
                first,last=max(lower,args.start),min(upper,args.stop)
                if all(native_png(native/f'{f:04}.png') for f in range(first,last+1)):
                    continue
                run_stage(cache,part,[args.blender,'-b','--factory-startup',ROOT/'scenes'/SOURCES[source],
                          '--python-exit-code','1','-P',Path(__file__),'--','expose',part,
                          str(cache),str(first),str(last)])
                if not all(native_png(native/f'{f:04}.png') for f in range(first,last+1)):
                    raise RuntimeError(f'Incomplete native frames {first}..{last} in {part}')
            write_json(cache/'status.json',dict(stage='requested_frames_complete',first=args.start,last=args.stop,
                       updated=now(),output=str(native)))
            print(f'Native exposures {args.start}..{args.stop}: {native}',flush=True)
        except BaseException:
            write_json(cache/'status.json',dict(stage='failed',updated=now(),detail=traceback.format_exc()))
            raise


if __name__=='__main__':
    if '--' in sys.argv:
        action,part,cache,first,last=sys.argv[sys.argv.index('--')+1:]
        if action!='expose':
            raise ValueError(action)
        expose(part,Path(cache),int(first),int(last))
    else:
        run()
