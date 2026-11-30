"""Apply the local gallery refit and expose a supersampled foreground plate."""
import json
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view

import gallery_cabin
import gallery_console
import gallery_deck
import gallery_hatches
import gallery_tracks


ROOT = Path(__file__).resolve().parents[2]


def foreground_matte(scene, folder, name, *, lettering_only=False):
    scene.view_layers[0].use_pass_object_index = True
    tree = scene.compositing_node_group
    layers = next(n for n in tree.nodes if n.type == 'R_LAYERS')
    output = tree.nodes.new('CompositorNodeOutputFile')
    output.directory = str(folder)
    output.file_name = name + '_matte'
    output.format.media_type = 'IMAGE'
    output.format.file_format = 'PNG'
    output.format.color_mode = 'BW'
    output.format.color_depth = '8'
    output.save_as_render = False
    channels = [('lettering', 30, .1)]
    if not lettering_only:
        channels.insert(0, ('foreground', 29.5, .6))
    for channel, index, tolerance in channels:
        compare = tree.nodes.new('ShaderNodeMath')
        compare.operation = 'COMPARE'
        compare.inputs[1].default_value = index
        compare.inputs[2].default_value = tolerance
        tree.links.new(layers.outputs['Object Index'], compare.inputs[0])
        output.file_output_items.new('FLOAT', channel)
        tree.links.new(compare.outputs[0], output.inputs[channel])


def configure(scene, folder, proof, pickup=False, model_only=False):
    faceplate = folder / 'gallery_wayfinder.png'
    if not faceplate.is_file():
        raise FileNotFoundError('Draw the screen first with production/v3/draw_gallery_wayfinder.py')
    existing = set(scene.objects)
    floor = gallery_deck.build(scene, ROOT / 'media/v3/gallery_deck_grain.png')
    gallery_hatches.build(scene)
    gallery_tracks.build(scene)
    gallery_console.build(scene, faceplate)
    gallery_cabin.build(scene)
    for obj in (set(scene.objects) - existing) | {floor}:
        obj.pass_index = 30 if obj.name == 'N01 / passenger wayfinder LCD' or obj.type == 'FONT' else 29

    scene.cycles.samples = 120 if proof else 320
    scene.cycles.adaptive_min_samples = 32 if proof else 64
    scene.cycles.adaptive_threshold = .022 if proof else .012
    scene.cycles.filter_width = 1.30
    scene.render.resolution_x, scene.render.resolution_y = 4096, 3072
    name = 'console' if pickup else ('proof' if proof else 'native')
    if not proof:
        # Keep an editable full-frame, full-quality camera scene. Render borders
        # and the holdout output below belong to the isolated print workflow.
        scene.render.filepath = '//../cache/v3/gallery_4x3_refined/full_frame.png'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(ROOT / 'scenes/Asia One - Axial Gallery Refined.blend'),
            copy=True, relative_remap=True, compress=True)
        if model_only:
            return

    # Exact pixel-aligned borders in the original 4096 x 3072 camera gate.
    left, top, right, bottom = (0, 1744, 1728, 2576) if proof else (0, 1712, 3328, 3072)
    if pickup:
        left, top, right, bottom = 1120, 1840, 1616, 2320
    if not proof:
        scene.render.resolution_x, scene.render.resolution_y = 6144, 4608
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = left/4096, right/4096
    scene.render.border_min_y, scene.render.border_max_y = 1-bottom/3072, 1-top/3072
    foreground_matte(scene, folder, name)
    scene.view_layers[0].update()
    display = scene.objects['N01 / passenger wayfinder LCD']
    outline = [world_to_camera_view(scene, scene.camera, display.matrix_world @ vert.co)
               for vert in display.data.vertices]
    (folder / (name + '_gate.json')).write_text(json.dumps({
        'frame': scene.frame_current, 'gate': [4096, 3072],
        'border': [left, top, right, bottom], 'render_scale': 1 if proof else 1.5,
        'display_outline': [[v.x*4096, (1-v.y)*3072] for v in outline],
    }), encoding='utf-8')
    scene.render.filepath = str(folder / (name + '.png'))
