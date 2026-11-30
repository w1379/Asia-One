"""Add the final axial lighting department to the identified pre-fusion Edition III."""
import argparse,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'production/v3'))
import solar_works,twilight_board,sunset_control
s=bpy.context.scene
p=argparse.ArgumentParser();p.add_argument('--name',default='Edition III - Solar lighting workprint.blend')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
dest=ROOT/'scenes'/args.name
if dest.is_file():raise FileExistsError(dest)
if not (s.render.fps==60 and s.frame_end==1800 and not s.get('Municipal twilight programme')):raise ValueError('Load pre-fusion Edition III')
solar_works.apply(s);twilight_board.apply(s);sunset_control.apply(s)
s.frame_set(1584)
s['Art direction']='Edition III / Civil twilight, the inhabited wall and the axial gallery'
notes=next(t for t in bpy.data.texts if 'Scene notes' in t.name)
notes.write('\nLighting operations. The three fusion sources follow a programmed day. Each photosphere carries matching service features. Light levels descend in a staggered handover. A public display at Luyin Pier shows the civil twilight schedule. The service hardware and public information are design interpretations for this film.\n')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
print('SAVED',dest,flush=True)
