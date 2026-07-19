# Blender compositor bloom pass for the Manim (CPU) render path. Adds fog-glow
# bloom, a neon streak, a soft chromatic edge and a vignette, then writes a PNG
# sequence (or mp4). Run:
#   blender --background --python belnder/bloom.py -- --input clip.mp4 --output out/frame_####.png

import bpy
import sys
import os


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []

    args = {
        "input": None,
        "output": None,
        "fps": 60,
        "threshold": 0.55,
        "mix": 0.25,
        "size": 8,
        "vignette": 0.85,   # 1.0 = none, lower = darker corners
        "save": None,
    }

    i = 0
    while i < len(argv):
        key = argv[i].lstrip("-")
        if key in args and i + 1 < len(argv):
            val = argv[i + 1]
            if key in ("fps", "size"):
                args[key] = int(val)
            elif key in ("threshold", "mix", "vignette"):
                args[key] = float(val)
            else:
                args[key] = val
            i += 2
        else:
            i += 1

    return args


def configure_scene(scene, clip, fps, output):
    scene.render.resolution_x = clip.size[0] if clip else 2160
    scene.render.resolution_y = clip.size[1] if clip else 2160
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    duration = getattr(clip, "frame_duration", 1) if clip else 1
    scene.frame_start = 1
    scene.frame_end = max(1, duration)

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    _configure_output(scene, output)


def _configure_output(scene, output):
    if not output:
        return

    scene.render.filepath = os.path.abspath(output)
    ext = os.path.splitext(output)[1].lower()

    if ext in (".png", ""):
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_depth = "16"
        scene.render.image_settings.compression = 15
    elif ext == ".exr":
        scene.render.image_settings.file_format = "OPEN_EXR"
        scene.render.image_settings.color_depth = "16"
    elif ext == ".mp4":
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
        scene.render.ffmpeg.ffmpeg_preset = "BEST"
    else:
        scene.render.image_settings.file_format = "PNG"


def build_compositor(scene, clip, args):
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    x = 0

    def place(node):
        nonlocal x
        node.location = (x, 0)
        x += 260
        return node

    src = place(tree.nodes.new("CompositorNodeImage"))
    if clip is not None:
        src.image = clip
        src.frame_duration = getattr(clip, "frame_duration", 1)
        src.frame_start = 1
        src.use_auto_refresh = True

    last = src.outputs.get("Image", src.outputs[0])

    glare = place(tree.nodes.new("CompositorNodeGlare"))
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.size = args["size"]
    _set_glare_threshold(glare, args["threshold"])
    _set_glare_mix(glare, args["mix"])
    tree.links.new(last, glare.inputs["Image"])
    last = glare.outputs["Image"]

    streak = place(tree.nodes.new("CompositorNodeGlare"))
    streak.glare_type = "STREAKS"
    streak.quality = "HIGH"
    streak.streaks = 6
    streak.angle_offset = 0.2
    _set_glare_threshold(streak, 0.9)
    _set_glare_mix(streak, -0.35)
    tree.links.new(last, streak.inputs["Image"])
    last = streak.outputs["Image"]

    lens = place(tree.nodes.new("CompositorNodeLensdist"))
    _set_input(lens, "Dispersion", 0.010)
    _set_input(lens, "Distort", 0.0)
    tree.links.new(last, lens.inputs["Image"])
    last = lens.outputs["Image"]

    if args["vignette"] < 1.0:
        last = _add_vignette(tree, place, last, args["vignette"])

    comp = place(tree.nodes.new("CompositorNodeComposite"))
    viewer = place(tree.nodes.new("CompositorNodeViewer"))
    tree.links.new(last, comp.inputs["Image"])
    tree.links.new(last, viewer.inputs["Image"])


def _add_vignette(tree, place, image_socket, amount):
    ellipse = place(tree.nodes.new("CompositorNodeEllipseMask"))
    ellipse.width = 0.95
    ellipse.height = 0.95

    blur = place(tree.nodes.new("CompositorNodeBlur"))
    blur.filter_type = "GAUSS"
    blur.size_x = 300
    blur.size_y = 300
    blur.use_relative = False
    tree.links.new(ellipse.outputs["Mask"], blur.inputs["Image"])

    mult = place(tree.nodes.new("CompositorNodeMixRGB"))
    mult.blend_type = "MULTIPLY"
    _set_input(mult, 0, 1.0 - amount)
    tree.links.new(image_socket, mult.inputs[1])
    tree.links.new(blur.outputs["Image"], mult.inputs[2])

    return mult.outputs["Image"]


# Blender moves Glare settings between properties and sockets across releases,
# so set them defensively.
def _set_glare_threshold(node, value):
    if hasattr(node, "threshold"):
        node.threshold = value
        return
    _set_input(node, "Threshold", value)


def _set_glare_mix(node, value):
    if hasattr(node, "mix"):
        node.mix = value
        return
    _set_input(node, "Strength", abs(value))


def _set_input(node, key, value):
    try:
        sock = node.inputs[key]
    except (KeyError, IndexError, TypeError):
        return
    try:
        sock.default_value = value
    except (TypeError, ValueError):
        pass


def main():
    args = parse_args()

    if not args["input"]:
        print("[bloom] ERROR: --input <clip> is required")
        sys.exit(1)

    in_path = os.path.abspath(args["input"])
    if not os.path.exists(in_path):
        print(f"[bloom] ERROR: input not found: {in_path}")
        sys.exit(1)

    clip = bpy.data.images.load(in_path)
    if clip.source not in ("MOVIE", "SEQUENCE"):
        clip.source = "MOVIE"

    scene = bpy.context.scene
    configure_scene(scene, clip, args["fps"], args["output"])
    build_compositor(scene, clip, args)

    if args["save"]:
        save_path = os.path.abspath(args["save"])
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_path)
        print(f"[bloom] saved node graph -> {save_path}")

    if args["output"]:
        os.makedirs(
            os.path.dirname(os.path.abspath(args["output"])) or ".",
            exist_ok=True,
        )
        print(
            f"[bloom] rendering frames "
            f"{scene.frame_start}-{scene.frame_end} -> {args['output']}"
        )
        bpy.ops.render.render(animation=True)
        print("[bloom] done")


if __name__ == "__main__":
    main()
