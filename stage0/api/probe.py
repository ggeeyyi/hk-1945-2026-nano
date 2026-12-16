"""Read Blender RNA and operator registrations without importing vendor scripts.

./gpu run -g 'blender -b --factory-startup -t 8 --python-exit-code 1 -P stage0/api/probe.py > stage0/api/probe.log 2>&1'
"""
import bpy


def fields(owner, path, names):
    for name in names.split():
        print(f"{path}.{name} = {'present' if hasattr(owner, name) else 'absent'}")


def enum_items(owner, name):
    prop = owner.bl_rna.properties.get(name)
    if prop is not None:
        names = [item.identifier for item in prop.enum_items]
        print(f"{owner.bl_rna.identifier}.{name} RNA enum_items = {names}")


scene = bpy.context.scene
render = scene.render
print("Blender", bpy.app.version_string, "background =", bpy.app.background)
print("[render_batch.py]")
fields(render.image_settings, "scene.render.image_settings",
       "media_type file_format color_mode color_depth exr_codec")
fields(render, "scene.render",
       "engine resolution_x resolution_y resolution_percentage film_transparent filepath use_file_extension frame_path")
fields(render.ffmpeg, "scene.render.ffmpeg", "format codec constant_rate_factor")
fields(scene.view_settings, "scene.view_settings", "view_transform look")
fields(scene.cycles, "scene.cycles",
       "device samples adaptive_threshold use_denoising use_adaptive_sampling denoiser denoising_use_gpu")
fields(scene.eevee, "scene.eevee", "taa_render_samples use_raytracing")
print("scene.render.engine factory value =", render.engine)
enum_items(render.image_settings, "file_format")
enum_items(render.ffmpeg, "codec")
print("[splat.py]")
pc = bpy.types.PointCloud.bl_rna
print("bpy.types.PointCloud properties =", list(pc.properties.keys()))
print("bpy.types.PointCloud functions =", list(pc.functions.keys()))
print("PointCloud.type present (splat.py native) =", "type" in pc.properties)
print("PointCloud.resize present =", "resize" in pc.functions)
enum_items(bpy.types.PointCloud, "type")
enum_items(bpy.types.Attribute, "data_type")
for op in ("ply_import", "spz_import"):
    # bpy.ops can return a proxy even when the corresponding operator is absent.
    try:
        rna = getattr(bpy.ops.wm, op).get_rna_type()
    except (KeyError, RuntimeError, AttributeError) as error:
        print(f"bpy.ops.wm.{op} absent ({error})")
    else:
        print(f"bpy.ops.wm.{op} registered = {rna.identifier}")
print("[compositor]")
fields(scene, "scene", "compositing_node_group compositor_effects node_tree use_nodes")
print("scene.use_nodes factory value =", scene.use_nodes)
print("scene.node_tree factory value =", scene.node_tree)
fields(render, "scene.render", "compositor_device")
enum_items(render, "compositor_device")
