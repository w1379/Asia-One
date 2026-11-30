"""Set up one still from the open, freshly loaded Edition III scene."""
import argparse
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bridge
import exterior
import interior
import photography
import sun_equipment
import urban

SHOTS = ('breakwater', 'ferry_sunset', 'evening_tea', 'piling', 'works', 'crosswind')


def setup(scene, shot):
    """Apply camera, lighting, frame, props and negative settings to a fresh scene."""
    if shot not in SHOTS:
        raise ValueError(shot)
    photography.setup(scene)
    scene.render.use_motion_blur = False
    scene.cycles.samples = 144
    scene.cycles.adaptive_min_samples = 36
    scene.cycles.adaptive_threshold = .021
    if shot == 'breakwater':
        camera = exterior.breakwater(scene)
        scene.render.resolution_x, scene.render.resolution_y = exterior.FULL
        scene.cycles.adaptive_min_samples = 32
        scene.cycles.adaptive_threshold = .022
    elif shot == 'piling':
        camera = bridge.piling(scene)
        scene.render.resolution_x, scene.render.resolution_y = 3072, 3840
    elif shot in urban.VIEWS:
        camera = urban.apply_camera(scene, shot)
        scene.render.resolution_x, scene.render.resolution_y = 3840, 2880
    else:
        camera = interior.pose(scene, shot)
        if shot == 'works':
            sun_equipment.apply(scene)
    bpy.context.view_layer.update()
    return camera


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot', choices=SHOTS)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='Set up the camera and report its settings')
    mode.add_argument('--output', type=Path, help='Destination for the 16-bit RGB PNG')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene = bpy.context.scene
    camera = setup(scene, args.shot)
    print(f'{args.shot} | {camera.name} | frame {scene.frame_current} | '
          f'{scene.render.resolution_x} x {scene.render.resolution_y} | '
          f'{camera.data.lens:g} mm | {scene.cycles.samples} samples | '
          f'{scene.render.image_settings.color_depth}-bit RGB', flush=True)
    if args.output:
        path = args.output.resolve()
        if path.suffix.lower() != '.png':
            parser.error('--output must end in .png')
        path.parent.mkdir(parents=True, exist_ok=True)
        photography.activate(scene)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
