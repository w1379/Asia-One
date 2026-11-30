"""Build the inhabited banks for the existing twilight panorama cameras."""
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'production/v3'))


def main():
    from river_ward.north_bank_buildings import apply_north_bank_buildings
    from river_ward.panorama_quay import apply_panorama_quay
    from river_ward.panorama_trees import apply_panorama_trees
    from river_ward.west_wharf import apply_west_wharf, occupies_ground

    source = ROOT / 'scenes/Asia One - Luyin South Bank - Twilight.blend'
    scene = bpy.context.scene
    if Path(bpy.data.filepath).resolve() != source or scene.get('South Bank study') != 'Civil twilight':
        raise ValueError(f'Open the saved twilight survey: {source}')

    for stage in (apply_west_wharf, apply_north_bank_buildings, apply_panorama_quay):
        print('PANORAMA ENVIRONMENT', stage.__name__, flush=True)
        stage()
        bpy.context.view_layer.update()
    apply_panorama_trees(occupied=occupies_ground)
    bpy.context.view_layer.update()

    scene['South Bank panorama environment'] = 'Inhabited riverbanks'
    dest = source.with_name('Asia One - Luyin South Bank - Panorama.blend')
    pending = dest.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(pending), compress=True, relative_remap=False)
    os.replace(pending, dest)
    print('SAVED PANORAMA ENVIRONMENT', dest, flush=True)


if __name__ == '__main__':
    main()
