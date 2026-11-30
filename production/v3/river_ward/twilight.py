"""Make an editable twilight study from the saved South Bank survey."""
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'production/v3'))
from river_ward import cameras
from river_ward.dusk import apply_dusk
from river_ward.evening_facades import apply_evening_facades
from river_ward.evening_quay import apply_evening_quay
from river_ward.evening_crowns import apply_evening_crowns
from river_ward.water_surface import apply_water_surface


def main():
    source = ROOT / 'scenes/Asia One - Luyin South Bank.blend'
    if Path(bpy.data.filepath).resolve() != source:
        raise ValueError(f'Open the original South Bank survey: {source}')
    scene = bpy.context.scene
    apply_water_surface()
    apply_dusk()
    apply_evening_facades()
    apply_evening_quay()
    apply_evening_crowns()
    bridge_district = bpy.data.objects['South Bank / 08 Bridge and business district']
    cameras.place(bridge_district, cameras.TWILIGHT_08)
    scene.camera = bpy.data.objects['South Bank / 09 Bridge profile']
    scene['South Bank study'] = 'Civil twilight'
    scene.cycles.samples = 144
    scene.cycles.adaptive_min_samples = 32
    scene.cycles.adaptive_threshold = .014
    scene.render.filepath = '//../proofs/v3/river_ward/twilight/'
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active.region_3d
                view.view_perspective = 'CAMERA'
                view.view_location = scene.camera.matrix_world @ Vector((0, 0, -.08))
                view.view_rotation = scene.camera.matrix_world.to_quaternion()
                view.view_distance = .08
    dest = source.with_stem(source.stem + ' - Twilight')
    pending = dest.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(pending), compress=True, relative_remap=False)
    os.replace(pending, dest)
    print('SOUTH BANK TWILIGHT', dest, flush=True)


if __name__ == '__main__':
    main()
