"""Render the complete River Run edit, with resumable rushes and a verified mux."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / 'cache/river_film'
SCENE = ROOT / 'scenes/Asia One - River Run.blend'
DEFAULT_BLENDER = 'blender'


@contextmanager
def job_lock(path):
    # The OS releases the byte lock even if the host loses power.
    with path.open('a+b') as handle:
        handle.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.name == 'nt':
            import ctypes
            # The render can run into the evening. Keep the workstation awake
            # for this process only; the display can still turn off normally.
            kernel = ctypes.windll.kernel32
            kernel.SetThreadExecutionState(0x80000001)
        try:
            yield
        finally:
            if os.name == 'nt':
                kernel.SetThreadExecutionState(0x80000000)


def expose(blender, label, extra):
    log = CACHE / f'{label}.log'
    args = [blender, '-b', SCENE, '--python-exit-code', '1', '-P', HERE / 'render.py', '--', *extra]
    for attempt in range(1,4):
        with log.open('ab', buffering=0) as stream:
            stream.write(f'\n{datetime.now().isoformat()}  attempt {attempt}\n'.encode())
            rc = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT, cwd=ROOT).returncode
        if rc == 0:
            return
        if attempt < 3:
            time.sleep(12)
    raise RuntimeError(f'Blender exited {rc}; {log}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', default=os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or DEFAULT_BLENDER)
    parser.add_argument('--stage', choices=('rushes', 'samples', 'negative', 'all'), default='all')
    parser.add_argument('--review-folder', default='proofs/river_film/wake-release')
    opt = parser.parse_args()
    if not SCENE.is_file():
        raise FileNotFoundError(SCENE)
    CACHE.mkdir(parents=True, exist_ok=True)
    with job_lock(CACHE / 'river-render.lock'):
        if opt.stage in ('rushes','all'):
            # Exact frames at each cut and samples every tenth of a second.
            # Keep the frame immediately before each cut as well.
            # A concat list gives each source exposure its own true display time.
            folder = ROOT / opt.review_folder
            review_settings = ['--folder', opt.review_folder, '--width', '768', '--samples', '10']
            expose(opt.blender, 'opening-rushes', [*review_settings, '--frames','1:135'])
            opening_clip = folder / 'River Run - crossing wake 30p.mp4'
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-framerate','30',
                            '-start_number','1','-i',str(folder/'%04d.png'),'-i','audio/river_film/mix.wav',
                            '-t','4.5','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
                            '-c:a','aac','-b:a','256k','-movflags','+faststart',str(opening_clip)],
                           cwd=ROOT,check=True)
            indices = sorted(set(range(1,136)) | set(range(136,901,3)) | set(range(401,489))
                             | {216,217,366,367,552,553,696,697,900})
            expose(opt.blender, 'rushes', [*review_settings, '--frames', ','.join(map(str,indices))])
            listing = folder / 'edit.ffconcat'
            with listing.open('w', encoding='utf8') as f:
                f.write('ffconcat version 1.0\n')
                for frame, end in zip(indices, indices[1:]+[901]):
                    f.write(f"file '{frame:04}.png'\noption framerate 30\nduration {(end-frame)/30:.9f}\n")
                f.write("file '0900.png'\noption framerate 30\n")
            review = folder / 'River Run - camera and sound.mp4'
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-safe','0','-f','concat',
                            '-i',str(listing),'-i','audio/river_film/mix.wav','-vf','fps=30,format=yuv420p',
                            '-t','30','-c:v','libx264','-crf','17','-c:a','aac','-b:a','256k',
                            '-movflags','+faststart',str(review)],cwd=ROOT,check=True)
        if opt.stage in ('samples','all'):
            expose(opt.blender, 'samples', ['--frames','72:76,300:304,491:495,632:636,819:823'])
        if opt.stage in ('negative','all'):
            expose(opt.blender, 'negative', [])
            subprocess.run([sys.executable, HERE / 'finish.py'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()

