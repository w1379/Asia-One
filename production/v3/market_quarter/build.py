"""Build the dedicated editable set from the original Edition III movie scene."""
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'production/v3'), str(ROOT / 'production/v3/vr360')]
from market_quarter import crossing_fronts, crossing_street, facades, garden, roofs, square, stalls, traffic
from market_quarter.common import collection
import views


def main():
    if Path(bpy.data.filepath).name != 'Asia One - Edition III.blend':
        raise ValueError('Rebuild from Asia One - Edition III.blend')
    scene = bpy.context.scene
    scene.frame_set(360)
    root = collection()
    departments = (
        ('Market / public space and planted court', (square, garden, stalls)),
        ('Market / shops and tower facades', (facades,)),
        ('Market / rooftop services', (roofs,)),
        ('Junction / postal hall and workshops', (crossing_fronts,)),
        ('Junction / roads, signals and footways', (crossing_street,)),
        ('Both districts / shared vehicles', (traffic,)),
    )
    for name, sources in departments:
        section = bpy.data.collections.new(name)
        root.children.link(section)
        for source in sources:
            source.build()
            if source is crossing_street:
                garden.avenue_trees()
        for obj in list(root.objects):
            section.objects.link(obj)
            root.objects.unlink(obj)
    scene['Market quarter model'] = 'Market court and civic crossing'
    cameras = bpy.data.collections.new('City districts / inspection cameras')
    root.children.link(cameras)
    for key in reversed(views.QUARTER):
        camera = views.setup(scene, key)
        camera.name = 'Market scout / ' + key
        camera.data.lens = 22
        camera.data.dof.use_dof = False
        cameras.objects.link(camera)
        scene.collection.objects.unlink(camera)
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces.active.region_3d.view_perspective = 'CAMERA'
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.use_multiview = False
    scene.render.filepath = '//../cache/v3/market_quarter/interactive/'
    for font in bpy.data.fonts:
        if font.filepath and not font.filepath.startswith('//'):
            source = Path(bpy.path.abspath(font.filepath))
            if source.is_relative_to(ROOT/'media') and source.is_file():
                font.filepath = '//../' + source.relative_to(ROOT).as_posix()
    bpy.context.preferences.filepaths.save_version = 0
    dest = ROOT / 'scenes/Asia One - City Districts.blend'
    # Both paths are in scenes/ so all the inherited relative paths keep the same base.
    partial = dest.with_name('Asia One - City Districts.partial.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(partial), compress=True, relative_remap=False)
    os.replace(partial, dest)
    print('MARKET SET', len(root.all_objects), dest, flush=True)


if __name__ == '__main__':
    main()
