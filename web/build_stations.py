"""Run with Blender in background mode: blender -b --python-exit-code 1 -P web/build_stations.py"""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCENES = ROOT / "scenes"
FILM = SCENES / "Asia One - Edition III.blend"
AISLE = SCENES / "Asia One - Axial Gallery Aisle.blend"
QUAY = SCENES / "Asia One - Luyin North Quay.blend"
sys.path.insert(0, str(ROOT / "production/v3/vr360"))
import views


STATIONS = {
    "axis": ("gallery_aisle", "轴心联廊", AISLE),
    "tea": ("tea", "西院晚茶", FILM),
    "ferry": ("ferry", "绿荫渡口", FILM),
    "bridge": ("bridge", "两潭桥下", FILM),
    "promenade": ("quay03", "滨水步道", QUAY),
    "luting-bridge": ("quay09", "北岸侧望鹭汀桥", QUAY),
    "bridgeport": ("quay10", "桥港路口", QUAY),
    "market-street": ("quay11", "市集里", QUAY),
}
LOCAL_FRONT = Vector((0, 0, -1))


def read_camera(shot, scene_path):
    # views.setup changes the timeline bindings, so start from the same clean
    # source for each shot, just as render_eye.py did.
    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    scene = bpy.context.scene
    if scene_path == QUAY:
        from river_ward.panoramas import location
        _, _, editorial_front = location(scene, shot[-2:])
    else:
        scene.frame_set(views.FRAMES["gallery" if shot == "gallery_aisle" else shot])
        source = scene.camera
    pano = views.setup(scene, shot)

    if shot == "tea":
        _, eye, target, _ = views.urban.VIEWS["evening_tea"]
        editorial_front = target - eye
    elif scene_path != QUAY:
        if shot == "bridge":
            source = bpy.data.objects["Liangtan portrait / piling"]
        editorial_front = source.matrix_world.to_quaternion() @ LOCAL_FRONT

    rotation = pano.matrix_world.to_quaternion()
    initial = {**bearing(rotation, editorial_front), "hfov": 85 if scene_path == QUAY else 90}
    if shot == "quay03":
        # The selected opening looks across the water from the promenade.
        initial.update(yaw=-79, pitch=0)
    return pano.matrix_world.translation.copy(), rotation, initial


def bearing(rotation, direction):
    # Camera axes: +X right, +Y up, -Z forward. Both the native panorama
    # and Pannellum put the horizon straight ahead at yaw = pitch = 0.
    local = rotation.inverted() @ direction
    yaw = math.degrees(math.atan2(local.x, -local.z))
    pitch = math.degrees(math.atan2(local.y, math.hypot(local.x, local.z)))
    return {"yaw": round(yaw, 4), "pitch": round(pitch, 4)}


def main():
    cameras = {slug: read_camera(shot, scene_path) for slug, (shot, _, scene_path) in STATIONS.items()}
    result = {}
    for slug, (position, rotation, initial) in cameras.items():
        hotspots = []
        for target, (destination, _, _) in cameras.items():
            if target == slug:
                continue
            displacement = destination - position
            hotspots.append({
                "target": target,
                **bearing(rotation, displacement),
                "distanceKm": round(displacement.length, 4),
            })

        result[slug] = {
            "label": STATIONS[slug][1],
            "initial": initial,
            "positionKm": [round(value, 7) for value in position],
            "hotspots": hotspots,
        }

    path = HERE / "dist/asia-one/assets/stations.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
