"""Render selected frames or resume a matching set of native Cycles exposures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'production/v3'))
from photography import activate


def frames(spec):
    for span in spec.split(','):
        ends = list(map(int, span.split(':')))
        if len(ends) > 3:
            raise ValueError(span)
        yield from range(ends[0], ends[min(1, len(ends)-1)] + 1, ends[2] if len(ends) == 3 else 1)


def valid_png(file, size):
    if not file.is_file() or file.stat().st_size < 100:
        return False
    with file.open('rb') as stream:
        header = stream.read(24)
        stream.seek(-12, 2)
        return (header[:8] == b'\x89PNG\r\n\x1a\n' and
                struct.unpack('>2I', header[16:24]) == size and
                stream.read() == b'\x00\x00\x00\x00IEND\xaeB`\x82')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames', default='1:900', help='one-based spans; start:end:step')
    parser.add_argument('--folder', default='cache/river_film/negative')
    parser.add_argument('--width', type=int, default=1920)
    parser.add_argument('--samples', type=int, default=64)
    options = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = bpy.context.scene
    cuts = {m.frame for m in scene.timeline_markers if m.camera}
    if scene.render.fps != 30 or scene.frame_end != 900 or len(cuts) < 2:
        raise ValueError('Expected the 30 fps River Run camera edit')
    indices = sorted(set(frames(options.frames)))
    if not indices or not 1 <= indices[0] <= indices[-1] <= 900:
        raise ValueError(options.frames)
    activate(scene)
    size = options.width, round(options.width * 9 / 16)
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.cycles.samples = options.samples
    scene.cycles.adaptive_min_samples = max(1, options.samples // 5)
    folder = ROOT / options.folder
    folder.mkdir(parents=True, exist_ok=True)
    with open(bpy.data.filepath, 'rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    settings = dict(scene_sha256=digest, width=size[0], height=size[1], samples=options.samples,
                    build=bpy.app.version_string, cuts=sorted(cuts))
    index = folder / 'exposure.json'
    if index.exists() and json.loads(index.read_text()) != settings:
        raise ValueError(f'Existing exposure settings differ; select a new folder: {folder}')
    if not index.exists():
        index.write_text(json.dumps(settings, indent=2))
    for frame in indices:
        target = folder / f'{frame:04}.png'
        if valid_png(target, size):
            continue
        start = time.monotonic()
        scene.frame_set(frame)
        scene.render.motion_blur_position = 'START' if frame in cuts else 'CENTER'
        temp = target.with_suffix('.partial.png')
        scene.render.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        if not valid_png(temp, size):
            raise RuntimeError(f'Incomplete exposure at frame {frame}')
        os.replace(temp, target)
        print(f'EXPOSED {frame:04}  {scene.camera.name}  {time.monotonic()-start:.2f}s', flush=True)


if __name__ == '__main__':
    main()
