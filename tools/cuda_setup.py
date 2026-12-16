import bpy

def enable_cuda(scene):
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='CUDA'
    p.refresh_devices()
    for d in p.devices:d.use=d.type=='CUDA'
    scene.render.engine='CYCLES'
    scene.cycles.device='GPU'
    return [d.name for d in p.devices if d.use]
