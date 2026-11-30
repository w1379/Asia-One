"""Prepare the approved aisle scene, or expose the complete supersampled still."""
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import gallery_aisle_terminal
import gallery_platform_indicator
import gallery_portal_refit
import gallery_refined_render
import photography

SOURCE = ROOT / 'scenes/Asia One - Axial Gallery Refined.blend'
MASTER = ROOT / 'scenes/Asia One - Axial Gallery Aisle.blend'
OUTPUT = ROOT / 'cache/v3/gallery_aisle_master'
GATE = (4096, 3072)


def prepare(scene):
    if Path(bpy.data.filepath).resolve() != SOURCE or MASTER.exists():
        raise ValueError(f'Prepare from {SOURCE.name} to a new {MASTER.name}')
    scene.frame_set(1584)
    if not scene.camera.name.startswith('A |'):
        raise ValueError('Expected the axial gallery camera at frame 1584')
    gallery_aisle_terminal.build(scene)
    gallery_platform_indicator.build(scene)
    gallery_portal_refit.build(scene)
    scene.objects['Gallery still / docking confirmation'].pass_index = 30
    scene.camera.data.sensor_fit = 'HORIZONTAL'
    scene.render.resolution_x, scene.render.resolution_y = GATE
    scene.render.resolution_percentage = 100
    scene.render.use_border = scene.render.use_crop_to_border = False
    scene.render.image_settings.color_depth = '16'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.motion_blur_shutter = .46
    scene.cycles.samples = 320
    scene.cycles.adaptive_min_samples = 64
    scene.cycles.adaptive_threshold = .012
    scene.cycles.filter_width = 1.30
    scene.render.filepath = '//../cache/v3/gallery_aisle_master/full_frame.png'
    scene['Gallery aisle edition'] = 'N01 / 34 degree aisle terminal, dock indicator and formed portals'
    # Keep the editable scene free of print-only outputs. Rename only after
    # Blender completes the compressed file with its media paths remapped.
    partial = MASTER.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(partial), copy=True, relative_remap=True, compress=True)
    partial.rename(MASTER)
    print('AISLE_SCENE_READY', MASTER, flush=True)


def render(scene):
    if Path(bpy.data.filepath).resolve() != MASTER or not scene.get('Gallery aisle edition'):
        raise ValueError(f'Open the approved full scene {MASTER.name}')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    photography.activate(scene)
    scene.frame_set(1584)
    scene.render.resolution_x, scene.render.resolution_y = 6144, 4608
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 2048
    gallery_refined_render.foreground_matte(scene, OUTPUT, 'native', lettering_only=True)
    bpy.context.view_layer.update()
    display = scene.objects['N01 / passenger wayfinder LCD']
    outline = [world_to_camera_view(scene, scene.camera, display.matrix_world @ vert.co)
               for vert in display.data.vertices]
    (OUTPUT / 'native_gate.json').write_text(json.dumps({
        'frame': 1584, 'gate': GATE, 'border': [0, 0, *GATE], 'render_scale': 1.5,
        'display_outline': [[p.x*GATE[0], (1-p.y)*GATE[1]] for p in outline],
    }), encoding='utf-8')
    partial = OUTPUT / 'native.partial.png'
    scene.render.filepath = str(partial)
    bpy.ops.render.render(write_still=True)
    partial.replace(OUTPUT / 'native.png')


if __name__ == '__main__':
    mode, = sys.argv[sys.argv.index('--') + 1:]
    {'prepare': prepare, 'build': prepare, 'render': render}[mode](bpy.context.scene)
