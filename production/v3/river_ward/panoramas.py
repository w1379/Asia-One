"""Quick monoscopic, level 360-degree location studies from the South Bank twilight file."""
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'production/v3'))
from photography import activate
from river_ward.common import point

OUT = Path(os.environ.get('ASIA_PANORAMA_DIR', ROOT / 'proofs/v3/river_ward/panoramas'))
SURVEY = {'03':'滨水步道', '08':'南岸公园入口', '09':'北岸侧望鹭汀桥'}
STREETS = {
    '10': ('桥港路口 · 双塔连廊', (48,-117,1.53), (148,-115,28.3)),
    '11': ('市集里 · 交易大厅街口', (-55,-115.4,1.52), (35,-71.4,10.3)),
}


def location(scene, number):
    if number in STREETS:
        title, eye, target = STREETS[number]
        return title, point(*eye), (point(*target)-point(*eye)).normalized()
    prefix = f'South Bank / {number} '
    source = next(o for o in scene.objects if o.type=='CAMERA' and o.name.startswith(prefix))
    return SURVEY[number], source.matrix_world.translation.copy(), source.matrix_world.to_quaternion() @ Vector((0,0,-1))


def main():
    scene = bpy.context.scene
    if scene.get('South Bank study') != 'Civil twilight':
        raise ValueError('Open the saved South Bank twilight study.')
    views = list(SURVEY) + list(STREETS)
    selected = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else views
    if set(selected)-set(views):
        raise ValueError(f'Choose from {views}')
    OUT.mkdir(exist_ok=True, parents=True)
    activate(scene)
    camera = bpy.data.cameras.new('Local panorama / survey')
    camera.type = 'PANO'
    camera.panorama_type = 'EQUIRECTANGULAR'
    camera.clip_start, camera.clip_end = .00008, 130
    camera.longitude_min, camera.longitude_max = -math.pi, math.pi
    camera.latitude_min, camera.latitude_max = -math.pi/2, math.pi/2
    camera.stereo.use_spherical_stereo = False
    obj = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.use_multiview = False
    scene.render.use_border = False
    scene.render.use_motion_blur = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 3072, 1536
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.quality = 90
    scene.cycles.samples, scene.cycles.adaptive_min_samples = 12, 4
    scene.cycles.adaptive_threshold = .10
    if os.environ.get('ASIA_PANORAMA_SCOUT') == '1':
        scene.render.resolution_percentage = 50
        scene.cycles.samples, scene.cycles.adaptive_min_samples = 6, 2
    manifest = []
    for number in views:
        title, pos, direction = location(scene, number)
        # Keep the pole on the local plumb line throughout a turn. The viewer
        # restores the pitch of the survey as its initial direction of gaze.
        up = Vector((0,-pos.y,-pos.z)).normalized()
        right = direction.cross(up).normalized()
        forward = up.cross(right).normalized()
        pitch = math.degrees(math.asin(max(-1,min(1,direction.dot(up)))))
        manifest.append(dict(id=number,name=title,yaw=0,pitch=round(pitch,2),hfov=85))
        if number not in selected:
            continue
        obj.matrix_world = Matrix((right,up,-forward)).transposed().to_4x4()
        obj.location = pos
        tmp = OUT / f'{number}.partial.jpg'
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, OUT / f'{number}.jpg')
        print('LOCAL PANORAMA', number, title, flush=True)
    tmp = OUT / 'manifest.tmp'
    first = '09' if scene.get('South Bank panorama environment') else '10'
    review={'default':first,'views':manifest}
    if scene.get('North quay frontage'):
        review.update(default='03',reviewYaw=-79)
    tmp.write_text(json.dumps(review,
                              indent=2,ensure_ascii=False),encoding='utf-8')
    os.replace(tmp, OUT / 'manifest.json')


if __name__ == '__main__':
    main()
