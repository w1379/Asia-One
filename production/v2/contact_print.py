"""Install the approved master photograph into the editable scene's Rendering workspace."""
import os
from pathlib import Path
import sys
import bpy


ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'production/v2'))
from projection import attach_print

main=ROOT/'scenes/Asia One - Edition II.blend'
if Path(bpy.data.filepath).resolve()!=main.resolve():raise ValueError('Open the Edition II scene to add its contact print')
assert (ROOT/'media/Camera_reference_II.jpg').is_file()
attach_print()
bpy.context.preferences.filepaths.save_version=0
staging=main.with_name('Edition II - Gallery projection.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(staging),compress=True,relative_remap=False,copy=True)
os.replace(staging,main)
