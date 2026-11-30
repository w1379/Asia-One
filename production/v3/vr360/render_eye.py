"""Blender worker. One ODS eye per fresh process; lossless, resumable negative."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import time
import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import layout
import ods
import photography
import views


def complete(path, size):
    if not path.is_file() or path.stat().st_size < 100:
        return False
    with path.open('rb') as stream:
        header = stream.read(26)
        stream.seek(-12, 2)
        return (header.startswith(b'\x89PNG\r\n\x1a\n') and
                struct.unpack('>II',header[16:24]) == size and
                header[24:26] == bytes((16,2)) and
                stream.read() == bytes.fromhex('0000000049454e44ae426082'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('shot', choices=layout.TITLES)
    parser.add_argument('eye', choices=layout.EYES)
    parser.add_argument('width', type=int)
    parser.add_argument('--only', help='Expose a specific tile for a full-resolution timing test')
    parser.add_argument('--cpu-denoise', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    width, height = args.width, args.width//2
    scene = bpy.context.scene
    view = layout.NO_MIST_VIEWS.get(args.shot, args.shot)
    camera = views.setup(scene, view)
    photography.activate(scene)
    ods.configure(scene, camera, args.eye)
    scene.render.use_motion_blur = False
    if view in layout.QUAY_SHOTS:
        # Keep the metered twilight lights and the pointwise mist on each
        # eye. Flat-screen fog glow would spread differently at crop edges.
        glare = scene.compositing_node_group.nodes['Glare']
        glare.mute = True
        if args.shot in layout.NO_MIST_VIEWS:
            tree = scene.compositing_node_group
            # Feed the original image past the distance-colour mix, leaving
            # the scene lighting, atmosphere and muted glare exactly as shot.
            tree.links.new(tree.nodes['Render Layers'].outputs['Image'], glare.inputs['Image'])
            print('VR_MIST bypassed; glare muted', flush=True)
        scene.render.use_compositing = True
    else:
        scene.render.use_compositing = False
    scene.render.film_transparent = False
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.use_border = width >= 8192
    scene.render.use_crop_to_border = scene.render.use_border
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.image_settings.compression = 16
    scene.cycles.samples = 160 if width >= 8192 else 32
    scene.cycles.adaptive_min_samples = 40 if width >= 8192 else 8
    scene.cycles.adaptive_threshold = .019 if width >= 8192 else .05
    if args.shot in views.QUARTER and 4096 <= width < 8192:
        scene.cycles.samples = 72
        scene.cycles.adaptive_min_samples = 20
        scene.cycles.adaptive_threshold = .029
    scene.cycles.denoising_use_gpu = scene.cycles.device == 'GPU' and not args.cpu_denoise
    folder = layout.eye_directory(args.shot, width, args.eye)
    folder.mkdir(parents=True,exist_ok=True)
    print('VR_SETUP', args.shot, args.eye, width, scene.frame_current,
          tuple(camera.matrix_world.translation), scene.view_settings.view_transform,
          camera.data.stereo.interocular_distance, flush=True)
    # Expose the forward-facing city first so its native-scale detail and cost
    # can be inspected while the rest of the same eye is running.
    ordered = sorted(layout.tiles(width), key=lambda tile: tile[0] not in ('r1c1','r1c2'))
    for key, _, bounds in ordered:
        if args.only and args.only != key:
            continue
        dest = folder / (key+'.png')
        x0,y0,x1,y1 = bounds
        expected = x1-x0, y1-y0
        if complete(dest, expected):
            continue
        if scene.render.use_border:
            scene.render.border_min_x, scene.render.border_max_x = x0/width, x1/width
            scene.render.border_min_y, scene.render.border_max_y = 1-y1/height, 1-y0/height
        temp = dest.with_suffix('.partial.png')
        scene.render.filepath = str(temp)
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        if not complete(temp,expected):
            raise RuntimeError(f'Expected a single {expected} RGB16 view at {temp}')
        os.replace(temp,dest)
        info = {'seconds':round(time.monotonic()-start,2), 'size':expected, 'bytes':dest.stat().st_size}
        dest.with_suffix('.json').write_text(json.dumps(info),encoding='utf-8')
        print('VR_TILE', args.shot, args.eye, key, info, flush=True)


if __name__ == '__main__':
    main()
