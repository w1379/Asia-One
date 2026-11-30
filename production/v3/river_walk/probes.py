"""Bake view-dependent twilight radiance and first-hit range from the master."""
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'production/v3'))
from photography import activate
from river_ward.common import basis, far, near, point
from river_ward.waterfront import bridge_z

OUT = ROOT / 'cache/v3/river_walk'
ASSETS = OUT / 'assets'


def main():
    scene = bpy.context.scene
    if not scene.get('North quay frontage') or scene.frame_current != 948:
        raise ValueError('Open the saved North Quay twilight survey.')
    ASSETS.mkdir(parents=True, exist_ok=True)
    activate(scene)
    frame = basis(0, 0, 0)
    to_local = frame.inverted()
    camera = bpy.data.cameras.new('Walk radiance capture')
    camera.type = 'PANO'
    camera.panorama_type = 'EQUIRECTANGULAR'
    camera.clip_end = 130
    camera.stereo.use_spherical_stereo = False
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    # Camera looks towards survey north, with east on the right in every probe.
    eye.matrix_world = frame @ Matrix.Rotation(math.pi / 2, 4, 'X')
    scene.camera = eye
    scene.render.use_multiview = scene.render.use_motion_blur = False
    scene.render.use_border = scene.render.use_compositing = False
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 4096, 2048
    scene.render.resolution_percentage = 100
    scene.cycles.samples, scene.cycles.adaptive_min_samples = 12, 4
    scene.cycles.adaptive_threshold = .095
    scene.view_layers[0].use_pass_z = True
    viewpoints = {
        'horizon': (0, 140, 6),
        'embankment': (-115, near(-115)-8, 1.97),
        'bridge': (32.1, 161, bridge_z(161)+1.8),
        'north': (105, far(105)+8, .32),
        'market': (-55, -115.4, 1.52),
        'junction': (48, -117, 1.53),
        'park': (-165.5, 31.8, 1.87951),
        'arcade': (30.15, 348, -.05166),
        'hall': (-25.1, -94.5, 1.68),
        'clock': (-60, 14, 1.75),
        'quay': (28, near(28)-8, 1.97),
        'avenue': (-85.5, -41.45, 1.66),
        'wharf': (-120, far(-120)+10, .4),
    }
    manifest = {}
    for name, xyz in viewpoints.items():
        eye.location = point(*xyz)
        x,y,z = (to_local @ eye.location) * 1000
        manifest[name] = [x,z,-y]
    (ASSETS/'probes.json').write_text(json.dumps(manifest), encoding='utf-8')
    selected = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else viewpoints
    beauty = os.environ.get('ASIA_WALK_BEAUTY') == '1'
    for name in selected:
        eye.location = point(*viewpoints[name])
        sky = name == 'horizon'
        camera.clip_start = .53 if sky else .00008
        photo, depth = ASSETS / (name+'.jpg'), OUT / (name+'.exr')
        if beauty:
            # Keep the co-located, full-range depth pass and improve only radiance.
            scene.render.resolution_x = 8192 if sky else 6144
            scene.render.resolution_y = scene.render.resolution_x//2
            scene.cycles.samples, scene.cycles.adaptive_min_samples = 20,6
            fmt = scene.render.image_settings
            fmt.media_type, fmt.file_format, fmt.quality = 'IMAGE','JPEG',95
            tmp = photo.with_suffix('.partial.jpg')
            scene.render.filepath = str(tmp)
            bpy.ops.render.render(write_still=True)
            tmp.replace(photo)
            print('HIGH RES',name,flush=True)
            continue
        if photo.exists() and (sky or depth.exists()):
            continue
        fmt = scene.render.image_settings
        fmt.media_type = 'IMAGE' if sky else 'MULTI_LAYER_IMAGE'
        fmt.file_format = 'JPEG' if sky else 'OPEN_EXR_MULTILAYER'
        if not sky:
            fmt.use_exr_interleave = True
            fmt.color_depth = '16'
            fmt.exr_codec = 'ZIP'
        scene.render.filepath = str(photo if sky else depth)
        bpy.ops.render.render(write_still=True)
        if not sky:
            fmt.media_type = 'IMAGE'
            fmt.file_format = 'JPEG'
            fmt.color_mode = 'RGB'
            fmt.quality = 93
            bpy.data.images['Render Result'].save_render(str(photo), scene=scene)
        print('CAPTURED', name, flush=True)


if __name__ == '__main__':
    main()
