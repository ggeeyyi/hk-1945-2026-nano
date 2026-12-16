"""Inspect the loaded, unmodified frame. Never set the frame or load image data.

From project root on the node:
blender -b film.blend -t 8 --python-exit-code 1 -P stage3/snapshot/check.py
"""
from collections import Counter
import json
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().with_name("check.json")
ROOT = OUT.parents[2]
report = {"blender": bpy.app.version_string, "checks": {}}


def check(label, passed):
    report["checks"][label] = bool(passed)


def near(a, b, tolerance=.0001):
    return isinstance(a, (int, float)) and abs(a - b) <= tolerance


def local_path(value, library=None):
    # Ignore other filesystems, including absolute paths embedded in a .blend.
    path = Path(os.path.normpath(bpy.path.abspath(value, library=library)))
    for base in (ROOT,):
        if path.is_relative_to(base):
            p = ROOT / path.relative_to(base)
            if p.resolve().is_relative_to(ROOT):
                return p
    return None


def resources():
    rows = []
    for collection in ("images", "fonts", "libraries", "movieclips", "sounds",
                       "volumes", "cache_files"):
        for item in getattr(bpy.data, collection, ()):
            path = item.filepath
            if collection == "images" and item.source in {"GENERATED", "VIEWER"}:
                continue
            if collection == "fonts" and path == "<builtin>":
                continue
            if getattr(item, "packed_file", None) or len(getattr(item, "packed_files", ())):
                state = "packed"
            elif not path:
                state = "missing"
            else:
                p = local_path(path, item.library)
                if p is None:
                    state = "outside_project"
                else:
                    state = "present" if p.is_file() and p.stat().st_size else "missing"
            rows.append(dict(type=collection, name=item.name, path=path, status=state))
    issues = [row for row in rows if row["status"] not in {"present", "packed"}]
    report["resources"] = dict(files=rows, missing_or_inaccessible=issues,
                               states=dict(Counter(row["status"] for row in rows)))
    check("external_resources", not issues)


def geometry(scene):
    objects = list(scene.objects)
    meshes = {ob.data.name_full: ob.data for ob in objects if ob.type == "MESH"}
    groups = {}
    for prefix in ("HK terrain", "HK water", "HK building footprints"):
        objs = [ob for ob in objects if ob.type == "MESH" and ob.name.startswith(prefix)
                and not ob.hide_render and ob.visible_camera]
        groups[prefix] = dict(objects=len(objs), polygons=sum(len(ob.data.polygons) for ob in objs))
        check(prefix, groups[prefix]["polygons"] > 0)
    city = [me for me in meshes.values() if me.name.startswith("HK building footprints")]
    attrs = ("parcel", "start", "end", "wallheight", "wallbase", "roofpart", "wallcoord")
    check("urban_mesh_attributes", city and all(k in me.attributes for me in city for k in attrs))
    report["geometry"] = dict(scene_objects=len(objects), file_objects=len(bpy.data.objects),
                              scene_types=dict(Counter(ob.type for ob in objects)),
                              file_meshes=len(bpy.data.meshes), scene_meshes=len(meshes),
                              unique_mesh_vertices=sum(len(m.vertices) for m in meshes.values()),
                              unique_mesh_polygons=sum(len(m.polygons) for m in meshes.values()),
                              file_materials=len(bpy.data.materials), render_groups=groups)
    check("sun_and_world", scene.world and scene.world.use_nodes and any(
        ob.type == "LIGHT" and ob.data.type == "SUN" and not ob.hide_render
        and ob.data.energy > 0 for ob in objects))


def camera(scene):
    ob = scene.camera
    check("active_scene_camera", ob and ob.type == "CAMERA" and ob.name in scene.objects)
    if not report["checks"]["active_scene_camera"]:
        return
    cam = ob.data
    eye = list(ob.matrix_world.translation)
    forward = (ob.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    bearing = math.degrees(math.atan2(forward.x, forward.y)) % 360
    pitch = math.degrees(math.atan2(forward.z, math.hypot(forward.x, forward.y)))
    report["camera"] = dict(name=ob.name, eye=eye, bearing=bearing, pitch=pitch,
                            type=cam.type, lens=cam.lens, sensor_fit=cam.sensor_fit,
                            sensor_width=cam.sensor_width, clip=[cam.clip_start, cam.clip_end],
                            focus_distance=cam.dof.focus_distance)
    check("peak_location", math.dist(eye, (-1830.420, -1521.283, 417.5)) < .01)
    check("peak_view", near(bearing, 58.2, .001) and near(pitch, -12.1, .001)
          and cam.type == "PERSP" and near(cam.lens, 25.8)
          and cam.sensor_fit == "HORIZONTAL" and near(cam.sensor_width, 36))


def compositor(scene):
    tree = scene.node_tree
    nodes = list(tree.nodes) if tree else []
    links = [[link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name]
             for link in tree.links] if tree else []
    report["compositor"] = dict(nodes={n.name: n.bl_idname for n in nodes}, links=links)
    check("gpu_compositor", scene.use_nodes and scene.render.use_compositing
          and scene.render.compositor_device == "GPU" and scene.view_layers[0].use_pass_z)

    def upstream(node, index, kind, output=None):
        if node and index < len(node.inputs):
            for link in node.inputs[index].links:
                if (link.is_valid and not link.is_muted and not link.from_node.mute
                        and link.from_node.bl_idname == "CompositorNode" + kind
                        and (output is None or link.from_socket.name == output)):
                    return link.from_node

    output = next((n for n in nodes if n.bl_idname == "CompositorNodeComposite"
                   and not n.mute and getattr(n, "is_active_output", True)), None)
    overlay = upstream(output, 0, "AlphaOver")
    glare = upstream(overlay, 1, "Glare")
    focus = upstream(glare, 0, "Defocus")
    render = upstream(focus, 0, "RLayers", "Image")
    depth = upstream(focus, 1, "RLayers", "Depth")
    check("render_depth_defocus_glow_output", render and render == depth and focus.use_zbuffer
          and glare.glare_type == "FOG_GLOW")
    exposure = upstream(overlay, 2, "Exposure")
    title = upstream(exposure, 0, "Image")
    image = title.image if title else None
    ev = exposure.inputs[1].default_value if exposure else None
    report["compositor"].update(title_path=image.filepath if image else None, title_exposure=ev)
    check("year_title", image and Path(image.filepath).name == "peak-2026.png" and near(ev, 1.65))


def settings(scene):
    r, c, v = scene.render, scene.cycles, scene.view_settings
    expected = {
        "render": (r, dict(engine="CYCLES", resolution_x=3840, resolution_y=2160,
                           resolution_percentage=100, fps=60, fps_base=1.0, use_motion_blur=True,
                           motion_blur_shutter=.5, use_persistent_data=True, compositor_device="GPU")),
        "output": (r.image_settings, dict(file_format="PNG", color_mode="RGB", color_depth="8")),
        "cycles": (c, dict(device="GPU", samples=192, seed=1945, use_animated_seed=False,
                           use_adaptive_sampling=True, adaptive_threshold=.012, adaptive_min_samples=12,
                           use_denoising=True, denoiser="OPENIMAGEDENOISE", denoising_use_gpu=True,
                           max_bounces=4, diffuse_bounces=2, glossy_bounces=3, volume_bounces=1)),
        "color": (v, dict(view_transform="AgX", look="AgX - Medium High Contrast",
                          exposure=0., gamma=1.)),
    }
    for group, (obj, fields) in expected.items():
        report[group] = {key: getattr(obj, key, None) for key in fields}
        for name, reference in fields.items():
            value = report[group][name]
            check(group + "." + name, near(value, reference, .000001)
                  if isinstance(reference, float) else value == reference)
    check("view_layer_denoising", scene.view_layers[0].cycles.use_denoising)


def inspect():
    sc = bpy.context.scene
    file = local_path(bpy.data.filepath) if bpy.data.filepath else None
    report["file"] = dict(path=bpy.data.filepath, bytes=file.stat().st_size if file else None)
    check("project_snapshot", file == ROOT / "film.blend")
    report["scene"] = dict(name=sc.name, frame=sc.frame_current, subframe=sc.frame_subframe,
                           release=sc.get("release"), snapshot_frame=sc.get("snapshot_frame"),
                           entry=sc.get("entry"), frame_count=sc.get("frame_count"),
                           frame_range=[sc.frame_start, sc.frame_end], year=sc.get("year"),
                           azimuth=sc.get("solar_azimuth"), altitude=sc.get("solar_altitude"))
    check("frame_4861", sc.frame_current == 4861 and sc.frame_subframe == 0)
    check("package_metadata", sc.get("snapshot_frame") == 4861 and sc.get("frame_count") == 8160
          and sc.get("entry") == "render_frames.py" and sc.get("release")
          and "START HERE" in bpy.data.texts)
    check("peak_2026", "peak" in sc.name.lower() and near(sc.get("year"), 2026))
    check("sun_at_81_seconds", near(sc.get("solar_azimuth"), 259.3520696)
          and near(sc.get("solar_altitude"), 16.691633))
    resources()
    geometry(sc)
    camera(sc)
    compositor(sc)
    settings(sc)


try:
    inspect()
except Exception as exc:
    report["inspection_error"] = repr(exc)
    check("inspection_completed", False)
    raise
finally:
    report["failed"] = [name for name, ok in report["checks"].items() if not ok]
    report["passed"] = not report["failed"]
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SNAPSHOT", OUT, "failed", report["failed"], flush=True)
if not report["passed"]:
    raise RuntimeError("Snapshot check failed. See " + str(OUT))
