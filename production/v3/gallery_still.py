"""Render the final axial-gallery shot with a native 4:3 camera gate."""
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import photography

root = HERE.parents[1]
preview = '--preview' in sys.argv
refined = '--refined' in sys.argv
model_only = '--model-only' in sys.argv
if model_only and (not refined or preview or '--console-pickup' in sys.argv):
    raise ValueError('Use --refined --model-only to build the full editable model')
if refined and Path(bpy.data.filepath).resolve() != root / 'scenes/Asia One - Edition III.blend':
    raise ValueError('Open the generated Edition III scene for the gallery refit')
if model_only and (root / 'scenes/Asia One - Axial Gallery Refined.blend').exists():
    raise FileExistsError('The refined model already exists; use a fresh build directory')
scene = bpy.context.scene
photography.setup(scene)
if not model_only:
    photography.activate(scene)
scene.frame_set(1584)
if not scene.camera.name.startswith('A |'):
    raise RuntimeError(f'Expected the axial gallery, found {scene.camera.name}')
for collection in scene.collection.children:
    if not collection.name.startswith('07  |'):
        collection.hide_render = collection.get('shot_family') == 'EXTERIOR'

# Keep the film camera's horizontal field of view and open the gate vertically.
scene.camera.data.sensor_fit = 'HORIZONTAL'
scene.render.resolution_x, scene.render.resolution_y = (1024, 768) if preview else (4096, 3072)
scene.cycles.samples = 20 if preview else 160
scene.cycles.adaptive_min_samples = 8 if preview else 40
scene.cycles.adaptive_threshold = .05 if preview else .019
scene.render.motion_blur_shutter = .46
folder = root / ('cache/v3/gallery_4x3_refined' if refined else 'cache/v3/gallery_4x3')
folder.mkdir(parents=True, exist_ok=True)
if refined:
    from gallery_refined_render import configure
    configure(scene, folder, proof=preview, pickup='--console-pickup' in sys.argv, model_only=model_only)
else:
    scene.render.filepath = str(folder / ('preview.png' if preview else 'native.png'))
if not model_only:
    bpy.ops.render.render(write_still=True)
