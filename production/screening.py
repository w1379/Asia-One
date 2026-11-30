"""Add the approved reference print to Blender's Rendering workspace."""
from pathlib import Path
import os
import bpy

root=Path(__file__).resolve().parent.parent
main=root/'scenes'/'Asia One.blend'
if Path(bpy.data.filepath).resolve()!=main:
    raise ValueError('Open the locally rebuilt first edition before adding its reference print')
card=root/'media'/'Camera_reference.jpg'
im=bpy.data.images.load(str(card), check_existing=False)
im.name='Projection print   |   North transfer gallery, frame 499'
im.pack()
im.filepath='//../media/Camera_reference.jpg'
for a in bpy.data.screens['Rendering'].areas:
    if a.type=='IMAGE_EDITOR': a.spaces.active.image=im
for a in bpy.data.screens['Scripting'].areas:
    if a.type=='TEXT_EDITOR':a.spaces.active.text=bpy.data.texts.get('开始阅读  |  Scene notes')
s=bpy.context.scene
with bpy.context.temp_override(id=s):
    if bpy.ops.ed.lib_id_load_custom_preview.poll():
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(card))
bpy.context.preferences.filepaths.save_version=0
stage=root/'scenes'/'Review print staged.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(stage),compress=True,relative_remap=False,copy=True)
os.replace(stage,main)
