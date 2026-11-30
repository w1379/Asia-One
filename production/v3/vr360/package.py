"""Assemble the native stereo negatives into headset-ready full top/bottom JPEGs."""
import argparse
import os
from pathlib import Path
import struct
import time

from PIL import Image, ImageChops, ImageCms, ImageStat, JpegImagePlugin

import layout


# A 16K full top/bottom JPEG is a 268-megapixel square. All source shapes are
# explicitly verified below before decoding and all inputs are local negatives.
Image.MAX_IMAGE_PIXELS = 16384 ** 2
ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
STEREO_XMP = b'''<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:GPano="http://ns.google.com/photos/1.0/panorama/"
 xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/"
 GPano:ProjectionType="equirectangular" GSpherical:Spherical="true"
 GSpherical:Stitched="true" GSpherical:ProjectionType="equirectangular"
 GSpherical:StereoMode="top-bottom"/>
</rdf:RDF></x:xmpmeta>'''


def stereo_xmp(shot):
    if shot in ('quay03', layout.QUAY03_NO_MIST):
        # This is the same unrotated equirectangular raster as the approved
        # preview, which opens 79 degrees left of its centre on the north bank.
        return STEREO_XMP.replace(b'GPano:ProjectionType=', b'GPano:PoseHeadingDegrees="0" '
                                  b'GPano:InitialViewHeadingDegrees="281" GPano:ProjectionType=')
    return STEREO_XMP


def destinations(shot, width):
    sizes = (width, 8192) if width > 8192 and not shot.endswith('_no_mist') else (width,)
    for size in sizes:
        name = f'{size // 1024}K'
        folder = ('头显试看片' if size < 8192 else
                  '8K 兼容版' if size == 8192 else f'{name} 原版')
        if size < 8192 and shot in layout.DISTRICT_SHOTS:
            folder += '/精修街区'
        yield size, layout.DELIVERY / folder / f'{layout.TITLES[shot]}_{name}_360_TB.jpg'


def read_core(path, core, bounds):
    x0, y0, x1, y1 = bounds
    expected = x1 - x0, y1 - y0
    if not path.is_file():
        raise FileNotFoundError(f'Missing native tile {path}')
    try:
        with path.open('rb') as stream:
            header = stream.read(26)
            if (header[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' or
                    struct.unpack('>II', header[16:24]) != expected or
                    header[24:26] != b'\x10\x02'):
                raise ValueError(f'Expected {expected} RGB16 PNG')
            stream.seek(-12, os.SEEK_END)
            if stream.read() != bytes.fromhex('0000000049454e44ae426082'):
                raise ValueError('Missing PNG end chunk')
        with Image.open(path) as source:
            source.verify()
        with Image.open(path) as source:
            # Pillow decodes display-referred RGB16 PNGs to the upper 8 bits.
            return source.crop((core[0]-x0, core[1]-y0, core[2]-x0, core[3]-y0))
    except (OSError, SyntaxError, ValueError, struct.error) as error:
        quarantine = path.with_suffix(f'.{time.time_ns()}.corrupt')
        path.rename(quarantine)
        raise RuntimeError(f'Damaged tile moved to {quarantine}. Rerender {path}.') from error


def eye_raster(shot, width, eye):
    raster = Image.new('RGB', (width, width // 2))
    for key, core, bounds in layout.tiles(width):
        path = layout.eye_directory(shot, width, eye) / (key + '.png')
        with read_core(path, core, bounds) as piece:
            raster.paste(piece, core[:2])
    return raster


def samples(image, width, top=0):
    """Keep native-resolution details from 64 distributed patches for eye-order QA."""
    height = width // 2
    patch = min(48, height // 8)
    atlas = Image.new('RGB', (patch*8, patch*8))
    for row in range(8):
        for column in range(8):
            x = (2*column+1)*width//16 - patch//2
            y = top + (2*row+1)*height//16 - patch//2
            with image.crop((x, y, x+patch, y+patch)) as detail:
                atlas.paste(detail, (column*patch, row*patch))
    return atlas


def error_level(a, b):
    with ImageChops.difference(a, b) as diff:
        return sum(ImageStat.Stat(diff).mean) / 3


def check_registration(shot, width, eye, raster):
    """Compare the entire tile mosaic to a full-gate scout of this specific eye."""
    thumbnail = (256, 128)
    if shot in layout.QUAY_SHOTS:
        # The independently approved mono proof also catches mistakenly
        # rendering both scouts and both print eyes from another camera.
        path = layout.ROOT / 'proofs/v3/river_ward/panoramas' / (shot[-2:] + '.jpg')
        with Image.open(path) as approved:
            if approved.size != (3072, 1536) or approved.mode != 'RGB':
                raise ValueError(f'Unexpected approved panorama {path}')
            with approved.resize(thumbnail, Image.Resampling.BOX) as target:
                with raster.resize(thumbnail, Image.Resampling.BOX) as actual:
                    difference = error_level(actual, target)
        print(f'VR_QUAY_PREVIEW {shot} {eye} MAE={difference:.3f}/255', flush=True)
        if difference > 12:
            raise ValueError(f'View disagrees with approved panorama {path}: MAE {difference:.3f}/255')
    if width < 8192:
        return
    scout_widths = (6144, 2048) if shot in layout.DISTRICT_SHOTS else (2048,)
    for scout_width in scout_widths:
        key, core, bounds = next(layout.tiles(scout_width))
        scout = layout.eye_directory(shot, scout_width, eye) / (key + '.png')
        if scout.is_file():
            break
    else:
        if shot.removesuffix('_no_mist') in layout.QUAY_SHOTS:
            raise FileNotFoundError(f'Missing full-gate stereo reference {scout}')
        return
    with read_core(scout, core, bounds) as reference:
        with reference.resize(thumbnail, Image.Resampling.BOX) as target:
            with raster.resize(target.size, Image.Resampling.BOX) as actual:
                difference = error_level(actual, target)
    print(f'VR_REGISTRATION {shot} {eye} MAE={difference:.3f}/255', flush=True)
    if difference > 12:
        raise ValueError(f'Tile registration disagrees with scout {scout}: MAE {difference:.3f}/255')


def verify_jpeg(path, size, reference, expected_xmp=None):
    with path.open('rb') as stream:
        stream.seek(-2, os.SEEK_END)
        if stream.read() != b'\xff\xd9':
            raise ValueError(f'Incomplete JPEG: {path}')
    with Image.open(path) as image:
        if (image.format != 'JPEG' or image.size != (size, size) or image.mode != 'RGB'
                or not image.info.get('icc_profile') == ICC
                or JpegImagePlugin.get_sampling(image) != 0
                or image.info.get('progressive')):
            raise ValueError(f'Unexpected JPEG encoding: {path}')
        if expected_xmp is not None and image.info.get('xmp') != expected_xmp:
            raise ValueError(f'Missing or incorrect panorama metadata: {path}')
        image.load()
        top, bottom = samples(image, size), samples(image, size, size//2)
    left, right = reference
    for decoded, original, other in ((top, left, right), (bottom, right, left)):
        matching, reversed_eyes = error_level(decoded, original), error_level(decoded, other)
        if matching >= reversed_eyes or matching > 6:
            raise ValueError(f'Eye-order or encoding check failed: {matching=} {reversed_eyes=} {path}')


def package(shot, width):
    if not 1024 <= width <= 16384 or width % 1024:
        raise ValueError('Use an eye width in 1024-pixel increments up to 16384')
    products = dict(destinations(shot, width))
    frames = {size: Image.new('RGB', (size, size)) for size in products}
    references = {size: [] for size in products}
    for index, eye in enumerate(layout.EYES):
        with eye_raster(shot, width, eye) as native:
            check_registration(shot, width, eye, native)
            for size, canvas in frames.items():
                raster = native if size == width else native.resize((size, size//2), Image.Resampling.LANCZOS)
                canvas.paste(raster, (0, index*size//2))
                references[size].append(samples(raster, size))
                if raster is not native:
                    raster.close()
    staged = {}
    try:
        for size, path in products.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(f'.{os.getpid()}.partial.jpg')
            staged[size] = temp
            canvas = frames.pop(size)
            # Baseline encoding avoids the extra full-size progressive coefficient buffer.
            view = shot.removesuffix('_no_mist')
            spatial = {'xmp': stereo_xmp(shot)} if view == 'gallery_aisle' or view in layout.QUAY_SHOTS else {}
            canvas.save(temp, format='JPEG', quality=95, subsampling=0, progressive=False,
                        optimize=False, icc_profile=ICC, **spatial)
            canvas.close()
            verify_jpeg(temp, size, references[size], spatial.get('xmp'))
        for size, temp in staged.items():
            os.replace(temp, products[size])
            print(f'VR_JPEG {size} x {size} {products[size].stat().st_size} bytes {products[size]}', flush=True)
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)
        for canvas in frames.values():
            canvas.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot', choices=layout.TITLES)
    parser.add_argument('width', type=int, help='Per-eye equirectangular panorama width')
    args = parser.parse_args()
    package(args.shot, args.width)
