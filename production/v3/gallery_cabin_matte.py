"""Project the union of old and refitted cabin hardware behind the gallery glass.

From the project root, load the preserved Edition III scene into a separate process:
blender -b "scenes/Asia One - Edition III.blend" --python-exit-code 2 -P production/v3/gallery_cabin_matte.py
An optional output path can be supplied after --. The scene is never saved.
"""
import math
from pathlib import Path
import struct
import sys
import zlib

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gallery_cabin

DEFAULT = HERE.parents[1] / "cache/v3/gallery_4x3_refined/cabin_footprint.png"
WIDTH, HEIGHT = 4096, 3072


def projected_triangles(obj, camera_matrix, indices=None):
    mesh = obj.data
    xyz = np.empty(3*len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    points = np.ones((len(mesh.vertices), 4), dtype=np.float32)
    points[:, :3] = xyz.reshape((-1,3))
    clip = points @ np.asarray(camera_matrix @ obj.matrix_world).T
    pixels = clip[:, :2] / clip[:, 3:4]
    pixels *= (WIDTH/2, -HEIGHT/2)
    pixels += (WIDTH/2, HEIGHT/2)
    mesh.calc_loop_triangles()
    triangulation = np.empty(len(mesh.loop_triangles)*3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangulation)
    faces = triangulation.reshape((-1,3))
    if indices is not None:
        permitted = np.zeros(len(points), dtype=bool)
        permitted[indices] = True
        faces = faces[permitted[faces].all(axis=1)]
    return pixels[faces]


def source_footprint(scene, matrix):
    geometry = [projected_triangles(scene.objects[gallery_cabin.DONOR], matrix)]
    for name in (gallery_cabin.SHARED, gallery_cabin.CLAMPS):
        obj = scene.objects[name]
        bm, selection = gallery_cabin.original_fitting_groups(obj)
        try:
            geometry.append(projected_triangles(obj, matrix, [v.index for v in selection]))
        finally:
            bm.free()
    return geometry


def fill_scanlines(triangles):
    """Rasterise triangle spans on CPU; transparent foreground glass never hides a seat."""
    image = np.zeros((HEIGHT,WIDTH), dtype=np.uint8)
    low = triangles[:,:,1].min(axis=1)
    high = triangles[:,:,1].max(axis=1)
    for row in range(max(0, math.floor(low.min())), min(HEIGHT, math.ceil(high.max()))):
        y = row+.5
        t = triangles[(low <= y) & (high > y)]
        if not len(t):
            continue
        left, right = np.full(len(t), np.inf), np.full(len(t), -np.inf)
        for a, b in ((0,1),(1,2),(2,0)):
            ya,yb = t[:,a,1],t[:,b,1]
            hits = ((ya <= y) & (yb > y)) | ((yb <= y) & (ya > y))
            xa,xb = t[hits,a,0],t[hits,b,0]
            x = xa+(xb-xa)*(y-ya[hits])/(yb[hits]-ya[hits])
            left[hits] = np.minimum(left[hits],x)
            right[hits] = np.maximum(right[hits],x)
        valid = (left < WIDTH) & (right >= 0) & (left <= right)
        start = np.floor(np.clip(left[valid], 0, WIDTH)).astype(np.int32)
        end = np.ceil(np.clip(right[valid], -1, WIDTH-1)).astype(np.int32)+1
        # The coverage of overlapping triangles is their union.
        spans = np.bincount(start, minlength=WIDTH+1) - np.bincount(end, minlength=WIDTH+1)
        image[row] = np.where(spans.cumsum()[:WIDTH]>0, 255, 0)
    return image


def write_gray_png(path, raster):
    def chunk(kind, data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    scanlines = np.zeros((HEIGHT,WIDTH+1),dtype=np.uint8)
    scanlines[:,1:] = raster
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n")
        file.write(chunk(b"IHDR",struct.pack(">IIBBBBB",WIDTH,HEIGHT,8,0,0,0,0)))
        file.write(chunk(b"IDAT",zlib.compress(scanlines.tobytes(),6)))
        file.write(chunk(b"IEND",b""))


def build(scene, output):
    if gallery_cabin.NAME in scene.objects:
        raise ValueError("Open the preserved, unmodified Edition III scene for the cabin footprint.")
    scene.frame_set(1584)
    scene.camera.data.sensor_fit = "HORIZONTAL"
    deps = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera
    matrix = camera.calc_matrix_camera(deps, x=WIDTH, y=HEIGHT) @ camera.matrix_world.normalized().inverted()
    old = source_footprint(scene, matrix)
    existing = set(scene.objects)
    gallery_cabin.build(scene)
    bpy.context.view_layer.update()
    new = [projected_triangles(obj,matrix) for obj in set(scene.objects)-existing]
    image = fill_scanlines(np.concatenate(old+new))
    write_gray_png(Path(output),image)
    ys,xs = np.where(image)
    print("Cabin footprint",output, "bounds (x0,y0,x1,y1)", (xs.min(),ys.min(),xs.max()+1,ys.max()+1))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    build(bpy.context.scene, Path(args[0]) if args else DEFAULT)
