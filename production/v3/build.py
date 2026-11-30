"""Apply Edition III departments to the untouched Edition II source and save separately."""
import sys
import argparse
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'production/v3'),str(ROOT/'production/v2'),str(ROOT/'production')]
import director,emulsion,photography
p=argparse.ArgumentParser()
p.add_argument('--lab',action='store_true');p.add_argument('--name',default='Asia One - Edition III.blend')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
scene=bpy.context.scene
assert Path(bpy.data.filepath).name=='Asia One - Edition II.blend' and args.name.endswith('.blend') and ' III' in args.name
dest=ROOT/'scenes'/args.name
if dest.exists():raise FileExistsError(dest)
if not args.lab:
    import approach,art_direction,industrial_quay
    approach.apply(scene);art_direction.apply(scene);industrial_quay.apply(scene)
director.apply(scene);emulsion.apply(scene);photography.setup(scene)
for material in bpy.data.materials:
    if material.name.startswith('Film /'):material.use_fake_user=True
audio=ROOT/'audio/v3/master.wav'
if not args.lab or audio.is_file():
    if not audio.is_file():raise FileNotFoundError(audio)
    se=scene.sequence_editor_create()
    for strip in list(se.strips):
        if strip.type=='SOUND':se.strips.remove(strip)
    track=se.strips.new_sound('Asia One / six-shot printmaster',str(audio),channel=1,frame_start=1)
    track.sound.pack();track.sound.filepath='//../audio/v3/master.wav'
    if track.frame_duration!=1800:raise ValueError(track.frame_duration)
scene.frame_set(1584);scene.camera=director.cam('A')
scene['Art direction']='Edition III / the courier, a lived-in terrace and the axis'
scene['Camera negative']=scene['Film edit']
notes=next(t for t in bpy.data.texts if 'Scene notes' in t.name)
notes.clear()
notes.write('''ASIA ONE  /  THIRD EDITION

3440 × 1440  /  60 fps  /  30 s
E 1–270    Jovian shadow and approach
B 271–510  Luyin Landing
J 511–660  Liangtan West Court
G 661–930  Eastbound train
C 931–1260 North transfer lift
A 1261–1800  The axial gallery

The camera negative contains six camera markers on a native 60 Hz timeline. One unit equals one kilometre. The northern pressure face is X=0. The southern face is X=45. The three fusion photospheres are at X=12.5, 22.5 and 32.5. The world has an inner radius of 4 km. Camera J belongs to the residents of West Court. Its folded cotton moves in the air over the inhabited wall. Camera C climbs to within 40 metres of the axis.

The stereo printmaster is embedded in the sequence editor. Keep the scenes, media and audio folders together when moving the .blend. Use F12 to render a frame. The release pipeline adds the English titles and program credits during mastering.''')
ref=ROOT/'media/v3/Screen_Reference.jpg'
if ref.is_file():
    image=bpy.data.images.load(str(ref),check_existing=True)
    image.name='Edition III / The axial gallery';image.pack();image.filepath='//../media/v3/Screen_Reference.jpg'
    screen=bpy.data.screens.get('Rendering')
    if screen:
        for area in screen.areas:
            if area.type=='IMAGE_EDITOR':area.spaces.active.image=image
    with bpy.context.temp_override(id=scene):
        if bpy.ops.ed.lib_id_load_custom_preview.poll():bpy.ops.ed.lib_id_load_custom_preview(filepath=str(ref))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
print('SAVED NEGATIVE',dest,flush=True)
