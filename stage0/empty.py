"""Single Cycles test. No meshes, lights, volumes, film assets or external textures."""
import bpy
import json
import math
import sys
import time
from pathlib import Path

base = Path(__file__).resolve().parent
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
sys.path.insert(0, str(base.parent / "tools"))
import cuda_setup

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
assert len(scene.objects) == 0 and bpy.app.background
scene.name = "Empty • environment check"
camera = bpy.data.objects.new("Test camera", bpy.data.cameras.new("Test camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.lens = 50
camera.data.dof.focus_distance = 1000
camera.rotation_euler = (math.radians(102), 0, math.radians(6.8))

# The sky gradient and solar disc make a black, clipped or flat output easy to detect.
world = scene.world = bpy.data.worlds.new("Test sky")
world.use_nodes = True
tree = world.node_tree
sky = tree.nodes.new("ShaderNodeTexSky")
sky.sky_type = 'NISHITA'
sky.sun_elevation = math.radians(4.8)
sky.sun_rotation = 0.0
sky.sun_disc = True
sky.dust_density = 1.6
sky.air_density = 1.05
sky.sun_intensity = 0.22
sky.location = (-380, 200)
bg = tree.nodes.get("Background")
tree.links.new(sky.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.32 if "--diagnostic" in sys.argv else 0.015

r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.fps = 60
r.fps_base = 1
r.use_motion_blur = True
r.motion_blur_shutter = 0.5
r.use_persistent_data = True
r.film_transparent = False
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.filepath = str(out / "empty.png")
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.view_layers[0].use_pass_z = True
r.use_compositing = True
r.compositor_device = 'GPU'
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
source = tree.nodes.new('CompositorNodeRLayers')
focus = tree.nodes.new('CompositorNodeDefocus')
focus.use_zbuffer = True
focus.use_preview = False
focus.scene = scene
focus.f_stop = 16
focus.blur_max = 1.0
glare = tree.nodes.new('CompositorNodeGlare')
glare.glare_type = 'FOG_GLOW'
glare.quality = 'HIGH'
glare.inputs['Threshold'].default_value = 2.5
glare.inputs['Strength'].default_value = 0.025
glare.inputs['Size'].default_value = 0.45
dest = tree.nodes.new('CompositorNodeComposite')
for i, node in enumerate((source, focus, glare, dest)):
    node.location = (300*i, 300)
tree.links.new(source.outputs["Image"], focus.inputs["Image"])
tree.links.new(source.outputs["Depth"], focus.inputs["Z"])
tree.links.new(focus.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], dest.inputs["Image"])

gpus = cuda_setup.enable_cuda(scene)
c = scene.cycles
c.seed = 1945
c.use_animated_seed = False
c.samples = 64
c.use_adaptive_sampling = False
c.use_denoising = True
c.denoiser = 'OPENIMAGEDENOISE'
c.denoising_use_gpu = True
scene.view_layers[0].cycles.use_denoising = True
enabled = [d.type for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use]
assert enabled == ['CUDA'] and len(gpus) == 1
assert [o.type for o in scene.objects] == ['CAMERA']
info = dict(version=bpy.app.version_string, background=bpy.app.background,
            sky_strength=bg.inputs["Strength"].default_value,
            device_ids=[d.id for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use],
            objects=[o.type for o in scene.objects], devices=gpus, enabled=enabled,
            engine=r.engine, compute=c.device, samples=c.samples,
            denoise=c.use_denoising, denoiser=c.denoiser, denoise_gpu=c.denoising_use_gpu,
            view=scene.view_settings.view_transform, look=scene.view_settings.look,
            exposure=scene.view_settings.exposure, compositor=r.compositor_device,
            nodes=[n.type for n in tree.nodes], depth=scene.view_layers[0].use_pass_z)
print("SETTINGS", json.dumps(info), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "empty.blend"), relative_remap=False, copy=True)
start = time.time()
result = bpy.ops.render.render(write_still=True)
end = time.time()
assert 'FINISHED' in result and (out / "empty.png").stat().st_size > 0
info.update(render_start=start, render_end=end, render_write_s=end-start)
r.image_settings.file_format = 'JPEG'
r.image_settings.quality = 92
bpy.data.images["Render Result"].save_render(str(out / "empty.jpg"), scene=scene)
(out / "render.json").write_text(json.dumps(info, indent=2) + "\n")
print("RENDER_AND_PNG_SECONDS", round(end-start, 4), flush=True)
