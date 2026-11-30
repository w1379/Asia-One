"""Build the Pannellum cube pyramid from the Quest delivery's upper (left) eye.

Run from any folder with `uv run path/to/build_tiles.py`, optionally with
one or more scene slugs. Requires about 2 GB of RAM while decoding a source.
"""
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26,<3", "opencv-python-headless>=4.10,<6", "Pillow>=10,<14"]
# ///
import argparse
from math import ceil, log2
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

WEB = Path(__file__).resolve().parent
sys.path.insert(0, str(WEB.parent / "production/v3/vr360"))
from layout import DELIVERY, TITLES

VIEWS = {"axis": "gallery_aisle", "tea": "tea", "ferry": "ferry", "bridge": "bridge",
         "promenade": "quay03", "luting-bridge": "quay09", "bridgeport": "quay10",
         "market-street": "quay11"}
OUTPUT = WEB / "dist" / "asia-one" / "assets" / "panos"
TILE_DIRECTORIES = {"axis": "axis-aisle-v2"}
# Editorial yaw and pitch in each levelled panorama, matching the tour's entry views.
POSTER_VIEWS = {"axis": (0, -1.5339), "promenade": (-79, 0), "luting-bridge": (0, 15.15),
                "bridgeport": (0, 14.9841), "market-street": (0, 5.1494)}
DIRECTIONS = {"f": (0, 0), "r": (90, 0), "b": (180, 0), "l": (-90, 0),
              "u": (0, 90), "d": (0, -90)}
EYE_WIDTH = 16384
# At the face centre, this gives the same pixels/radian as a 16K equator.
CUBE = 5216
TILE = 512
LEVELS = ceil(log2(CUBE / TILE)) + 1
PAD = 4


def save_jpeg(image, path, quality):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    image.save(temp, "JPEG", quality=quality, subsampling=0)
    temp.replace(path)


def prepare_eye(source, destination):
    # Only these known, locally rendered square stereo images are accepted.
    Image.MAX_IMAGE_PIXELS = EYE_WIDTH * EYE_WIDTH
    with Image.open(source) as pair:
        if pair.size != (EYE_WIDTH, EYE_WIDTH) or pair.format != "JPEG" or pair.mode != "RGB":
            raise ValueError(f"Unexpected stereo print: {source}")
        eye = pair.crop((0, 0, EYE_WIDTH, EYE_WIDTH // 2))
    with eye:
        save_jpeg(eye.resize((2048, 1024), Image.Resampling.LANCZOS),
                  destination / "preview.jpg", 85)
        pixels = np.asarray(eye)
    # Lanczos taps beyond the poles follow the opposite meridian. Horizontal
    # wrapping at the rear seam is handled by cv2.remap.
    top = np.roll(pixels[:PAD][::-1], EYE_WIDTH // 2, axis=1)
    bottom = np.roll(pixels[-PAD:][::-1], EYE_WIDTH // 2, axis=1)
    return np.concatenate((top, pixels, bottom), axis=0)


def render_face(eye, yaw_deg, pitch_deg, size=CUBE):
    yaw, pitch = np.deg2rad(np.array((yaw_deg, pitch_deg), dtype=np.float32))
    width = eye.shape[1]
    height = eye.shape[0] - 2 * PAD
    x = ((np.arange(size, dtype=np.float32) + 0.5) * (2 / size) - 1)[None, :]
    canvas = np.empty((size, size, 3), dtype=np.uint8)
    # Limit remap coordinates to a strip, including on machines with small GPUs.
    for start in range(0, size, 128):
        end = min(start + 128, size)
        y = (1 - (np.arange(start, end, dtype=np.float32) + 0.5) * (2 / size))[:, None]
        vertical = np.sin(pitch) + y * np.cos(pitch)
        forward = np.cos(pitch) - y * np.sin(pitch)
        world_x = forward * np.sin(yaw) + x * np.cos(yaw)
        world_z = forward * np.cos(yaw) - x * np.sin(yaw)
        source_x = (np.arctan2(world_x, world_z) / (2 * np.pi) + 0.5) * width - 0.5
        source_y = (0.5 - np.arctan2(vertical, np.hypot(world_x, world_z)) / np.pi) * height - 0.5 + PAD
        cv2.remap(eye, source_x, source_y, cv2.INTER_LANCZOS4,
                  dst=canvas[start:end], borderMode=cv2.BORDER_WRAP)
    return Image.fromarray(canvas)


def build_face(eye, direction, destination):
    with render_face(eye, *DIRECTIONS[direction]) as face:
        save_jpeg(face.resize((1024, 1024), Image.Resampling.LANCZOS),
                  destination / "fallback" / f"{direction}.jpg", 87)
        for level in range(LEVELS, 0, -1):
            size = CUBE // 2 ** (LEVELS - level)
            image = face if size == CUBE else face.resize((size, size), Image.Resampling.LANCZOS)
            folder = destination / str(level)
            for top in range(0, size, TILE):
                for left in range(0, size, TILE):
                    patch = image.crop((left, top, min(size, left + TILE), min(size, top + TILE)))
                    save_jpeg(patch, folder / f"{direction}{top // TILE}_{left // TILE}.jpg", 91)


def make_poster(eye, scene, destination):
    # Supersample the perspective view before reducing it to the card's 16:9 frame.
    size = 2880
    height = size * 9 // 16
    top = (size - height) // 2
    with render_face(eye, *POSTER_VIEWS.get(scene, (0, 0)), size=size) as face:
        poster = face.crop((0, top, size, top + height)).resize((960, 540), Image.Resampling.LANCZOS)
        save_jpeg(poster, destination / "poster.jpg", 88)
        if scene == "axis":
            thumb = OUTPUT.parent / "axis-aisle-preview.webp"
            stage = thumb.with_suffix(".tmp")
            poster.resize((480, 270), Image.Resampling.LANCZOS).save(stage, "WEBP", quality=88, method=6)
            stage.replace(thumb)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenes", nargs="*", help=", ".join(VIEWS) + " (default: all)")
    scenes = parser.parse_args().scenes or list(VIEWS)
    if any(scene not in VIEWS for scene in scenes):
        parser.error("unknown scene")
    cv2.setNumThreads(4)
    for scene in scenes:
        source = DELIVERY / "16K 原版" / f"{TITLES[VIEWS[scene]]}_16K_360_TB.jpg"
        target = OUTPUT / TILE_DIRECTORIES.get(scene, scene)
        eye = prepare_eye(source, target)
        make_poster(eye, scene, target)
        for direction in DIRECTIONS:
            build_face(eye, direction, target)
            print(f"{scene}/{direction} ready", flush=True)
        del eye


if __name__ == "__main__":
    main()
