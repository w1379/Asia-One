"""Encode the city edit from its individual exposures and approved stereo mix."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SCENE = ROOT/'scenes/Asia One - Luyin City.blend'
MIX = ROOT/'audio/river_city_film/mix.wav'
NEGATIVE = ROOT/'cache/river_city_film/negative'
MASTER = ROOT/'output/亚洲一号 · 绿荫两岸.mp4'


def encode(folder, out, indices, *, master=False):
    metadata = json.loads((folder/'exposure.json').read_text())
    with SCENE.open('rb') as stream:
        if metadata['scene_sha256'] != hashlib.file_digest(stream, 'sha256').hexdigest():
            raise ValueError('Exposures do not match the current city edit')
    native_rate = indices == list(range(1,901))
    if master and (not native_rate or (metadata['width'],metadata['height']) != (1920,1080)):
        raise ValueError('The master requires 900 native full-HD frames')
    if indices != sorted(set(indices)) or indices[0] != 1 or indices[-1] != 900:
        raise ValueError('Incomplete or unsorted edit')
    for i in indices:
        if not (folder/f'{i:04}.png').is_file():
            raise FileNotFoundError(folder/f'{i:04}.png')
    if native_rate:
        picture = ['-framerate','30','-start_number','1','-i',str(folder/'%04d.png')]
    else:
        listing = folder/'city-review.ffconcat'
        with listing.open('w',encoding='utf8') as f:
            f.write('ffconcat version 1.0\n')
            for i,j in zip(indices,indices[1:]+[901]):
                f.write(f"file '{i:04}.png'\noption framerate 30\nduration {(j-i)/30:.9f}\n")
            f.write("file '0900.png'\noption framerate 30\n")
        picture = ['-safe','0','-f','concat','-i',str(listing)]
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp = out.with_suffix('.partial.mp4')
    grade = ('fps=30,scale=in_range=pc:out_color_matrix=bt709:out_range=tv:'
             'flags=accurate_rnd+full_chroma_int,format=yuv444p,'
             'ass=production/river_city_film/titles.ass:fontsdir=media/fonts,'
             'scale=in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-xerror','-y',
                    '-thread_queue_size','64',*picture,'-i',str(MIX),
                    '-map','0:v:0','-map','1:a:0','-vf',grade,'-t','30',
                    '-c:v','libx264','-preset','slow' if master else 'fast','-crf','15' if master else '17',
                    '-color_primaries','bt709','-colorspace','bt709','-color_trc','iec61966-2-1','-color_range','tv',
                    '-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart',
                    '-metadata','title=亚洲一号 · 绿荫两岸 | Luyin',
                    '-metadata','comment=Music: Origami by Scott Buckley, CC BY 4.0, www.scottbuckley.com.au, edited to picture.',
                    str(tmp)],cwd=ROOT,check=True)
    v,a = json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                                             '-of','json',str(tmp)]))['streams']
    if (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames'])) != (
            metadata['width'],metadata['height'],'30/1',900):
        raise RuntimeError('Unexpected picture stream')
    if a['sample_rate']!='48000' or a['channels']!=2 or abs(float(a['duration'])-30)>.025:
        raise RuntimeError('Unexpected printmaster duration or channel layout')
    os.replace(tmp,out)
    print(out,flush=True)


if __name__ == '__main__':
    encode(NEGATIVE,MASTER,list(range(1,901)),master=True)
