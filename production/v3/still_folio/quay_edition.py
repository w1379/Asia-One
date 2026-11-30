"""Expose one conventional 2K photograph from the saved North Quay twilight set."""
import argparse
from math import cos, radians, sin, tan
import os
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from photography import activate
from quay_shots import PRINT_SHOTS, SHOTS
from river_ward.panoramas import location


# Azimuths are measured in the approved panorama's local, level coordinate system.
# Each lens is specified as a horizontal angle of view, including the vertical plate.
RIVER_VIEWS = {
    'bank_front': ('03', -82, 4, 47),
    'luting_arch': ('09', 0, 7, 82),
    'skybridge': ('10', 0, 17, 51),
    'quay_arcade': ('09', 98, 6, 83),
}
STREET_CAMERAS = {
    'park_entry': 'South Bank / 08 Bridge and business district',
    'trading_floor': 'South Bank / 07 Trading floor',
    'market_evening': 'South Bank / 01 Market Street',
}
EXPOSURES = {**SHOTS, **PRINT_SHOTS}


def camera_for(scene, shot):
    if shot in STREET_CAMERAS:
        return scene.objects[STREET_CAMERAS[shot]]
    number, yaw, pitch, fov = RIVER_VIEWS[shot]
    _, eye, sight = location(scene, number)
    up = Vector((0, -eye.y, -eye.z)).normalized()
    right = sight.cross(up).normalized()
    forward = up.cross(right).normalized()
    yaw, pitch = radians(yaw), radians(pitch)
    horizon = forward * cos(yaw) + right * sin(yaw)
    direction = horizon * cos(pitch) + up * sin(pitch)
    right = direction.cross(up).normalized()
    lens = bpy.data.cameras.new('South Bank photograph / ' + shot)
    lens.clip_start, lens.clip_end = .00008, 130
    lens.sensor_fit = 'HORIZONTAL'
    lens.sensor_width = 36
    lens.lens = lens.sensor_width / (2 * tan(radians(fov) / 2))
    camera = bpy.data.objects.new(lens.name, lens)
    scene.collection.objects.link(camera)
    camera.matrix_world = Matrix((right, right.cross(direction), -direction)).transposed().to_4x4()
    camera.location = eye
    return camera


def expose(shot, output, proof):
    scene = bpy.context.scene
    if (scene.get('North quay frontage') != 'Commercial embankment'
            or scene.get('South Bank study') != 'Civil twilight' or scene.frame_current != 948):
        raise ValueError('Open the saved North Quay scene at its civil twilight frame 948')
    if output.suffix.lower() != '.png':
        raise ValueError('This plate requires a PNG output path')
    _, _, width, height = EXPOSURES[shot]
    if proof:
        width, height = round(width / 3), round(height / 3)
    activate(scene)
    scene.camera = camera_for(scene, shot)
    scene.render.use_multiview = False
    scene.render.use_border = False
    scene.render.use_motion_blur = False
    scene.render.use_persistent_data = False
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.image_settings.compression = 25
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.samples = 20 if proof else 192
    scene.cycles.adaptive_min_samples = 4 if proof else 40
    scene.cycles.adaptive_threshold = .08 if proof else .018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu = False
    scene.cycles.denoising_quality = 'HIGH'
    scene.cycles.denoising_prefilter = 'ACCURATE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    bpy.context.view_layer.update()

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_suffix(f'.{os.getpid()}.partial.png')
    scene.render.filepath = str(staging)
    print('FOLIO_EXPOSURE', shot, width, height, scene.camera.name, scene.camera.data.lens,
          scene.cycles.samples, scene.view_settings.view_transform, flush=True)
    bpy.ops.render.render(write_still=True)
    with staging.open('rb') as stream:
        header = stream.read(26)
        stream.seek(-12, os.SEEK_END)
        if (header[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
                or header[16:26] != struct.pack('>IIBB', width, height, 16, 2)
                or stream.read() != bytes.fromhex('0000000049454e44ae426082')):
            raise ValueError(f'Incomplete RGB16 exposure at {staging}')
    os.replace(staging, output)
    print('FOLIO_SAVED', shot, output, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot', choices=EXPOSURES)
    parser.add_argument('output', type=Path)
    parser.add_argument('--proof', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    expose(args.shot, args.output, args.proof)
