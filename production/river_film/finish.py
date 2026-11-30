"""Grade the native 16-bit stills, expose the end title and mux the stereo master."""
import argparse
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
NEGATIVE = ROOT / 'cache/river_film/negative'
MASTER = ROOT / 'output/亚洲一号 · 绿荫行舟.mp4'


def finish():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--negative', type=Path, default=NEGATIVE)
    parser.add_argument('--output', type=Path, default=MASTER)
    options = parser.parse_args()
    folder = options.negative.resolve()
    meta = json.loads((folder / 'exposure.json').read_text())
    if (meta['width'], meta['height']) != (1920, 1080):
        raise ValueError('Expected the full-HD camera negative')
    for i in range(1, 901):
        if not (folder / f'{i:04}.png').is_file():
            raise FileNotFoundError(folder / f'{i:04}.png')
    out = options.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.partial.mp4')
    # PNGs are display-referred sRGB after AgX. Convert the RGB matrix and
    # signal range just once. Tag the transfer function that the pixels use.
    vf = ('scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,'
          'format=yuv444p,ass=production/river_film/titles.ass:fontsdir=media/fonts,'
          'scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv:flags=accurate_rnd,'
          'format=yuv420p')
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'warning', '-xerror', '-y',
        '-framerate', '30', '-start_number', '1', '-i', str(folder / '%04d.png'),
        '-i', 'audio/river_film/mix.wav', '-map', '0:v:0', '-map', '1:a:0',
        '-vf', vf, '-t', '30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
        '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_trc', 'iec61966-2-1',
        '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
        '-metadata', 'title=亚洲一号 · 绿荫行舟 | River Run',
        '-metadata', 'comment=Origami by Scott Buckley · CC BY 4.0 · www.scottbuckley.com.au · edited for this film.',
        '-movflags', '+faststart', str(tmp),
    ], cwd=ROOT, check=True)
    report = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', str(tmp)]))
    video, audio = report['streams']
    if (video['width'], video['height'], video['r_frame_rate'], int(video['nb_read_frames'])) != (1920,1080,'30/1',900):
        raise RuntimeError('Decoded film does not match the edit')
    if audio['channels'] != 2 or audio['sample_rate'] != '48000' or abs(float(audio['duration'])-30) > .025:
        raise RuntimeError('Unexpected audio configuration')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-xerror', '-i', str(tmp),
                    '-map', '0', '-f', 'null', '-'], check=True)
    os.replace(tmp, out)
    print(out)


if __name__ == '__main__':
    finish()
