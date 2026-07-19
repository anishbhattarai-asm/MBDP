# Applies the neon LUT and queues a delivery render through the DaVinci Resolve
# scripting API. Run with Resolve open (Studio needed for external scripting):
#   "...DaVinci Resolve/fuscript.exe" davinci/grade.py -- --input renders/x_frames --name X
# If the API isn't reachable it prints the manual steps and exits.

import os
import sys


LUT_NAME = "attractor_neon.cube"


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]

    args = {
        "input": None,
        "output": os.path.abspath("renders/final"),
        "name": "AttractorH",
        "fps": 60,
        "width": 2160,
        "height": 2160,
    }
    i = 0
    while i < len(argv):
        key = argv[i].lstrip("-")
        if key in args and i + 1 < len(argv):
            val = argv[i + 1]
            args[key] = int(val) if key in ("fps", "width", "height") else val
            i += 2
        else:
            i += 1
    return args


def get_resolve():
    try:
        import DaVinciResolveScript as dvr
        return dvr.scriptapp("Resolve")
    except Exception:
        pass
    try:
        import fusionscript as dvr  # type: ignore
        return dvr.scriptapp("Resolve")
    except Exception:
        return None


def find_lut():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, LUT_NAME)


def main():
    args = parse_args()

    if not args["input"]:
        print("[grade] ERROR: --input <frames_or_clip> is required")
        sys.exit(1)

    resolve = get_resolve()
    if resolve is None:
        print(
            "[grade] DaVinci Resolve scripting API not reachable.\n"
            "        Open Resolve (Studio) and retry, or grade manually:\n"
            f"        Color page -> LUTs -> import {find_lut()}\n"
            "        then right-click the clip -> apply the 3D LUT."
        )
        sys.exit(0)

    pm = resolve.GetProjectManager()
    project = pm.GetCurrentProject() or pm.CreateProject(args["name"])
    if project is None:
        print("[grade] ERROR: could not open or create a project.")
        sys.exit(1)

    project.SetSetting("timelineResolutionWidth", str(args["width"]))
    project.SetSetting("timelineResolutionHeight", str(args["height"]))
    project.SetSetting("timelineFrameRate", str(args["fps"]))

    media_pool = project.GetMediaPool()
    media_storage = resolve.GetMediaStorage()

    src = os.path.abspath(args["input"])
    print(f"[grade] importing {src}")
    items = media_storage.AddItemListToMediaPool(src)
    if not items:
        items = media_pool.ImportMedia([src])
    if not items:
        print("[grade] ERROR: nothing imported - check the input path.")
        sys.exit(1)

    timeline = media_pool.CreateTimelineFromClips(f"{args['name']}_final", items)
    if timeline is None:
        print("[grade] ERROR: could not build timeline.")
        sys.exit(1)
    project.SetCurrentTimeline(timeline)

    lut = find_lut()
    applied = 0
    for item in timeline.GetItemListInTrack("video", 1) or []:
        try:
            if item.SetLUT(1, lut):
                applied += 1
        except Exception:
            pass
    print(f"[grade] applied LUT to {applied} clip(s): {lut}")

    os.makedirs(args["output"], exist_ok=True)
    project.SetRenderSettings({
        "TargetDir": os.path.abspath(args["output"]),
        "CustomName": f"{args['name']}_master",
        "FormatWidth": args["width"],
        "FormatHeight": args["height"],
    })
    resolve.OpenPage("deliver")
    project.AddRenderJob()
    print(
        f"[grade] render job queued -> {args['output']}\n"
        "[grade] press 'Render All' in Resolve's Deliver page to start."
    )


if __name__ == "__main__":
    main()
