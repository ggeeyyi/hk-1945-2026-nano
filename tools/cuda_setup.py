"""Enable Cycles GPU rendering (CUDA) in headless Blender. Usage inside a Blender script:
    import sys; sys.path.insert(0, "<project directory>/tools"); import cuda_setup; cuda_setup.enable_cuda()
Saved preferences are not loaded with --factory-startup, so this must run in every script that renders."""
import bpy


def enable_cuda(scene=None):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    names = []
    for d in prefs.devices:
        d.use = d.type == "CUDA"
        if d.use:
            names.append(d.name)
    if not names:
        raise RuntimeError("no CUDA device found")
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    return names
