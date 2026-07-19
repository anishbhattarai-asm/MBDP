# Renders an exported attractor (.npz from engine/export.py) in Blender on
# the GPU: emissive tube that draws on, particle swarm flowing along the
# curve, orbiting camera, fog-glow bloom. Run with:
#   blender --background --python belnder/gpu_render.py -- --data x.npz --output x.mp4

import bpy
import bmesh
import sys
import os
import numpy as np


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []

    a = {
        "data": None,
        "output": "renders/attractor_gpu.mp4",
        "res": 1080,
        "fps": 60,
        "intro": 8.0,
        "flow": 20.0,
        "hold": 2.0,
        "orbit": 360.0,
        "engine": "EEVEE",
        "samples": 64,
        "lens": 55.0,
        "curve_strength": 4.5,
        "part_strength": 8.0,
        "bloom": 0.22,
        "save": None,
    }
    i = 0
    while i < len(argv):
        key = argv[i].lstrip("-")
        if key in a and i + 1 < len(argv):
            v = argv[i + 1]
            if key in ("res", "fps", "samples"):
                a[key] = int(v)
            elif key in ("intro", "flow", "hold", "orbit", "lens",
                         "curve_strength", "part_strength", "bloom"):
                a[key] = float(v)
            else:
                a[key] = v
            i += 2
        else:
            i += 1
    return a


def pick_eevee_engine():
    items = [e.identifier for e in
             bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if cand in items:
            return cand
    return items[0]


def enable_gpu_cycles():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = None
    for ctype in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = ctype
            prefs.get_devices()
            if any(d.type == ctype for d in prefs.devices):
                chosen = ctype
                break
        except Exception:
            continue

    used = []
    for d in prefs.devices:
        d.use = (d.type != "CPU")
        if d.use:
            used.append(d.name)
    print(f"[gpu] Cycles compute = {chosen or 'NONE'}; devices: {used or 'CPU only'}")
    return chosen is not None


def configure_render(scene, args):
    eng = args["engine"].upper()

    if eng == "CYCLES":
        scene.render.engine = "CYCLES"
        if enable_gpu_cycles():
            scene.cycles.device = "GPU"
        scene.cycles.samples = args["samples"]
        scene.cycles.use_denoising = True
    else:
        scene.render.engine = pick_eevee_engine()
        try:
            scene.eevee.taa_render_samples = args["samples"]
        except Exception:
            pass
        for attr, val in (("use_bloom", True),):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, val)

    print(f"[gpu] render engine = {scene.render.engine}")

    scene.render.resolution_x = args["res"]
    scene.render.resolution_y = args["res"]
    scene.render.resolution_percentage = 100
    scene.render.fps = args["fps"]
    _VIDEO["fps"] = args["fps"]

    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass

    _configure_output(scene, args["output"])


# Blender 5.0 dropped the built-in video encoder, so we render a PNG
# sequence and stitch the mp4 with ffmpeg afterwards.
_VIDEO = {}


def _configure_output(scene, output):
    ext = os.path.splitext(output)[1].lower()
    im = scene.render.image_settings

    if ext == ".mp4":
        frames_dir = os.path.splitext(os.path.abspath(output))[0] + "_frames"
        os.makedirs(frames_dir, exist_ok=True)
        scene.render.filepath = os.path.join(frames_dir, "frame_")
        im.file_format = "PNG"
        im.color_depth = "8"
        _VIDEO.update(mp4=os.path.abspath(output), frames_dir=frames_dir)
    elif ext == ".exr":
        scene.render.filepath = os.path.abspath(output)
        im.file_format = "OPEN_EXR"
        im.color_depth = "16"
    else:
        scene.render.filepath = os.path.abspath(output)
        im.file_format = "PNG"
        im.color_depth = "16"


def encode_video():
    import glob
    import shutil
    import subprocess

    if "mp4" not in _VIDEO:
        return
    ffmpeg = shutil.which("ffmpeg")
    frames = sorted(glob.glob(os.path.join(_VIDEO["frames_dir"], "frame_*.png")))
    if not frames:
        print("[gpu] WARNING: no frames found to encode")
        return
    if not ffmpeg:
        print(f"[gpu] frames in {_VIDEO['frames_dir']} (ffmpeg not on PATH)")
        return

    fps = str(_VIDEO.get("fps", 60))
    pattern = os.path.join(_VIDEO["frames_dir"], "frame_%04d.png")
    start = os.path.basename(frames[0]).split("_")[1].split(".")[0]
    cmd = [
        ffmpeg, "-y", "-framerate", fps, "-start_number", str(int(start)),
        "-i", pattern, "-c:v", "libx264", "-crf", "16",
        "-pix_fmt", "yuv420p", "-preset", "slow", _VIDEO["mp4"],
    ]
    print(f"[gpu] encoding {len(frames)} frames -> {_VIDEO['mp4']}")
    subprocess.run(cmd, check=True)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def black_world(scene):
    world = bpy.data.worlds.new("void")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0, 0, 0, 1)
        bg.inputs[1].default_value = 0.0
    scene.world = world


def emission_material(name, color, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def object_color_emission_material(name, strength):
    # emission that reads each object's own color, so one material tints
    # every particle differently
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(oi.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_curve(scene, points, intro_frames, strength):
    cu = bpy.data.curves.new("attractor", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    flat = np.column_stack([points, np.ones(len(points))]).astype(np.float32).ravel()
    sp.points.foreach_set("co", flat)

    cu.bevel_depth = 0.012
    cu.bevel_resolution = 2
    cu.use_fill_caps = True

    obj = bpy.data.objects.new("attractor", cu)
    scene.collection.objects.link(obj)
    obj.data.materials.append(
        emission_material("curve_glow", (0.10, 1.0, 0.90), strength)
    )

    # grow the tube from nothing to full over the intro
    cu.bevel_factor_start = 0.0
    cu.bevel_factor_end = 0.0
    cu.keyframe_insert("bevel_factor_end", frame=1)
    cu.bevel_factor_end = 1.0
    cu.keyframe_insert("bevel_factor_end", frame=max(2, intro_frames))
    _linearize(cu.animation_data)
    return obj


def _unit_icosphere_mesh():
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=2, diameter=1.0)
    mesh = bpy.data.meshes.new("particle")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return mesh


def build_particles(scene, geo, strength, intro_frames):
    points = geo["points"]
    phase = geo["phase"]
    speed = geo["speed"]
    radius = geo["radius"]
    color = geo["color"]
    n = len(points)

    mesh = _unit_icosphere_mesh()
    mat = object_color_emission_material("particle_glow", strength)
    mesh.materials.append(mat)

    coll = bpy.data.collections.new("particles")
    scene.collection.children.link(coll)

    objs = []
    for k in range(len(phase)):
        o = bpy.data.objects.new(f"p{k}", mesh)   # share one mesh + material
        r = float(radius[k])
        o.scale = (r, r, r)
        o.color = (float(color[k][0]), float(color[k][1]), float(color[k][2]), 1.0)
        idx = int(phase[k] * (n - 1))
        o.location = points[idx]
        coll.objects.link(o)
        objs.append(o)

    return objs


def build_camera(scene, args, total_frames):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = args["lens"]
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    pivot = bpy.data.objects.new("pivot", None)
    scene.collection.objects.link(pivot)
    cam.parent = pivot
    cam.location = (0.0, -8.5, 7.0)   # behind and above, tilted down

    con = cam.constraints.new("TRACK_TO")
    con.target = pivot

    pivot.rotation_euler = (0.0, 0.0, 0.0)
    pivot.keyframe_insert("rotation_euler", index=2, frame=1)
    pivot.rotation_euler = (0.0, 0.0, np.radians(args["orbit"]))
    pivot.keyframe_insert("rotation_euler", index=2, frame=total_frames)
    _linearize(pivot.animation_data)
    return cam


def _iter_fcurves(action):
    # works on both the legacy Action API and the 4.4+/5.0 slotted one
    if hasattr(action, "fcurves"):
        try:
            fcurves = list(action.fcurves)
            if fcurves:
                return fcurves
        except Exception:
            pass
    fcurves = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cbag in getattr(strip, "channelbags", []):
                fcurves.extend(getattr(cbag, "fcurves", []))
    return fcurves


def _linearize(anim_data):
    if not anim_data or not anim_data.action:
        return
    for fc in _iter_fcurves(anim_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


_STATE = {}


def _flow_handler(scene):
    st = _STATE
    if not st:
        return
    f = scene.frame_current
    pts = st["points"]
    n = st["n"]
    intro_end = st["intro_end"]
    flow_len = st["flow_len"]

    u = 0.0 if f <= intro_end else min(1.0, (f - intro_end) / max(1, flow_len))

    alphas = (st["phase"] + st["speed"] * u) % 1.0
    idx = (alphas * (n - 1)).astype(np.int64)
    pos = pts[idx]

    hide = f < intro_end
    for o, p in zip(st["objs"], pos):
        o.location = (float(p[0]), float(p[1]), float(p[2]))
        if o.hide_render != hide:
            o.hide_render = hide
            o.hide_viewport = hide


def register_flow(objs, geo, intro_frames, flow_frames):
    _STATE.clear()
    _STATE.update(
        objs=objs,
        points=geo["points"],
        n=len(geo["points"]),
        phase=geo["phase"],
        speed=geo["speed"],
        intro_end=intro_frames,
        flow_len=flow_frames,
    )
    handlers = bpy.app.handlers.frame_change_pre
    handlers[:] = [h for h in handlers if h.__name__ != "_flow_handler"]
    handlers.append(_flow_handler)


def _set_glare(glare, mix):
    # 5.0 exposes glare settings as input sockets, older Blender as properties
    def sock(name, val):
        if name in glare.inputs:
            try:
                glare.inputs[name].default_value = val
                return True
            except Exception:
                return False
        return False

    if not sock("Type", "Fog Glow"):
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
    if hasattr(glare, "quality"):
        try:
            glare.quality = "HIGH"
        except Exception:
            pass

    sock("Size", 7) or (setattr(glare, "size", 7) if hasattr(glare, "size") else None)
    sock("Threshold", 0.75) or (
        setattr(glare, "threshold", 0.75) if hasattr(glare, "threshold") else None)
    if not sock("Strength", max(0.0, mix)):
        if hasattr(glare, "mix"):
            glare.mix = mix


def build_bloom(scene, mix):
    # 5.0 compositor is a node group (Render Layers -> Glare -> Group Output);
    # older Blender used scene.node_tree with a Composite node
    if hasattr(scene, "compositing_node_group"):
        ng = bpy.data.node_groups.new("AttractorComp", "CompositorNodeTree")
        scene.compositing_node_group = ng
        ng.interface.new_socket("Image", in_out="OUTPUT",
                                socket_type="NodeSocketColor")
        gout = ng.nodes.new("NodeGroupOutput")
        rl = ng.nodes.new("CompositorNodeRLayers")
        glare = ng.nodes.new("CompositorNodeGlare")
        _set_glare(glare, mix)
        ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
        ng.links.new(glare.outputs["Image"], gout.inputs["Image"])
    else:
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        rl = tree.nodes.new("CompositorNodeRLayers")
        glare = tree.nodes.new("CompositorNodeGlare")
        _set_glare(glare, mix)
        comp = tree.nodes.new("CompositorNodeComposite")
        tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
        tree.links.new(glare.outputs["Image"], comp.inputs["Image"])


def main():
    args = parse_args()
    if not args["data"] or not os.path.exists(os.path.abspath(args["data"])):
        print(f"[gpu] ERROR: --data npz not found: {args['data']}")
        sys.exit(1)

    raw = np.load(os.path.abspath(args["data"]))
    geo = {k: raw[k] for k in raw.files}

    fps = args["fps"]
    intro_f = int(args["intro"] * fps)
    flow_f = int(args["flow"] * fps)
    hold_f = int(args["hold"] * fps)
    total = intro_f + flow_f + hold_f

    scene = bpy.context.scene
    clear_scene()
    black_world(scene)

    scene.frame_start = 1
    scene.frame_end = total

    build_curve(scene, geo["points"], intro_f, args["curve_strength"])
    objs = build_particles(scene, geo, args["part_strength"], intro_f)
    build_camera(scene, args, total)
    register_flow(objs, geo, intro_f, flow_f)
    build_bloom(scene, args["bloom"])

    configure_render(scene, args)

    if args["save"]:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args["save"]))
        print(f"[gpu] saved .blend -> {args['save']}")

    os.makedirs(os.path.dirname(os.path.abspath(args["output"])) or ".", exist_ok=True)
    print(
        f"[gpu] rendering {total} frames "
        f"(intro {intro_f} / flow {flow_f} / hold {hold_f}) "
        f"at {args['res']}p{fps} -> {args['output']}"
    )
    bpy.ops.render.render(animation=True)
    encode_video()
    print("[gpu] done")


if __name__ == "__main__":
    main()
