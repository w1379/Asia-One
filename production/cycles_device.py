"""Select a stock Cycles device for the current Blender process."""
import os

import bpy


def activate(scene):
    requested = os.environ.get("ASIA_CYCLES_DEVICE", "AUTO").upper()
    backends = ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI")
    if requested not in ("AUTO", "CPU", *backends):
        raise ValueError(f"Unknown ASIA_CYCLES_DEVICE: {requested}")

    scene.cycles.device = "CPU"
    scene.cycles.denoising_use_gpu = False
    if requested == "CPU":
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in backends if requested == "AUTO" else (requested,):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except (TypeError, ValueError, RuntimeError):
            continue
        if any(device.type == backend for device in prefs.devices):
            for device in prefs.devices:
                device.use = device.type == backend
            scene.cycles.device = "GPU"
            scene.cycles.denoising_use_gpu = True
            print("Cycles", backend, [d.name for d in prefs.devices if d.use], flush=True)
            return
    if requested != "AUTO":
        raise RuntimeError(f"Requested Cycles backend unavailable: {requested}")
    print("No compatible Cycles GPU detected; rendering on CPU.", flush=True)
