"""Read the preserved first edition, apply V2 departments, save a new negative."""
from pathlib import Path
import argparse
import sys
import importlib
import bpy


ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'production'/'v2'),str(ROOT/'production')]
parser=argparse.ArgumentParser()
parser.add_argument('--parts',default='pressure_wall,cinematography,urban_form,surveyed_blocks,elevations,inhabited_rooms,waterfront,transfer,port,transit,greenbelt,quay_gardens,street_life,bridge_bank,residence,surface_library,promendade_finish,roofscape,neighborhood_portrait,airlight,optics,projection')
parser.add_argument('--edit',action='store_true')
parser.add_argument('--save',default='Asia One - Edition II.blend')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
assert Path(args.save).name==args.save and args.save!='Asia One.blend'
scene=bpy.context.scene
bpy.context.preferences.view.language='en_US'
original=set(bpy.data.objects)
parts=args.parts.split(',')
for index,name in enumerate(parts):
    print('Edition II /',name,flush=True)
    department=importlib.import_module(name)
    if name=='cinematography' and 'optics' in parts[index+1:]:
        # The complete edit ends with optics selecting cirrus. Load that exact
        # volume now instead of importing the superseded historical work volume.
        department.build(volume_file='axial_cirrus.vdb')
    else:
        department.build()
for ob in set(bpy.data.objects)-original:
    if ob.type in ('CAMERA','EMPTY') or ob.get('cutaway_family')=='EXTERIOR' or any(c.get('shot_family')=='EXTERIOR' for c in ob.users_collection):
        continue
    # Give new components the same physical cutaway convention as the original.
    # Preserve artist-authored activity, and let a collection instance inherit its emitter's gate.
    action=ob.animation_data.action if ob.animation_data else None
    if ob.hide_render or (action and any(fc.data_path=='hide_render' for layer in action.layers
        for st in layer.strips if st.type=='KEYFRAME' for bag in st.channelbags for fc in bag.fcurves)):
        continue
    for f,hidden in ((1,True),(120,True),(121,False),(576,False)):
        ob.hide_render=hidden
        ob.keyframe_insert(data_path='hide_render',frame=f,group='Interior cutaway')
if args.edit:
    from edit import recut
    recut()
scene.frame_set(634 if args.edit else 499)
scene.camera=next(o for o in bpy.data.objects if o.name.startswith('A |'))
scene['Art direction']='Edition II / inhabited districts, built waterfront and atmospheric shear'
scene.render.filepath='//../proofs/v2/frame_'
bpy.context.preferences.filepaths.save_version=0
destination=ROOT/'scenes'/args.save
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True,relative_remap=False)
print('SAVED',destination,flush=True)
