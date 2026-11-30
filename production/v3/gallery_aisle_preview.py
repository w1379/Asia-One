"""Low-sample, same-camera review of the boarding gallery at frame 1584.

Open the saved Axial Gallery Refined scene. Pass --before for a matched reference.
"""
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import photography


def main():
    scene = bpy.context.scene
    scene.frame_set(1584)
    if not scene.camera.name.startswith('A |') or 'N01 / passenger wayfinder LCD' not in scene.objects:
        raise ValueError('Open the saved Axial Gallery Refined camera scene')
    before = '--before' in sys.argv
    if not before:
        import gallery_aisle_terminal
        import gallery_platform_indicator
        import gallery_portal_refit
        gallery_aisle_terminal.build(scene)
        gallery_platform_indicator.build(scene)
        gallery_portal_refit.build(scene)
    photography.activate(scene)
    scene.camera.data.sensor_fit = 'HORIZONTAL'
    scene.render.resolution_x, scene.render.resolution_y = 3072, 2304
    scene.render.resolution_percentage = 100
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = 0, 1920/4096
    scene.render.border_min_y, scene.render.border_max_y = 1-2480/3072, 1-1280/3072
    scene.cycles.samples = 32
    scene.cycles.adaptive_min_samples = 8
    scene.cycles.adaptive_threshold = .06
    scene.render.image_settings.color_depth = '8'
    folder = ROOT / ('cache' if before else 'proofs') / 'v3/gallery_aisle_study'
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(folder / ('before.png' if before else 'Gallery_Aisle_Preview.png'))
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
