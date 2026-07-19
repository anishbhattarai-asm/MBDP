import argparse
import os
import shutil
import subprocess
import sys


ROOT = os.path.dirname(os.path.abspath(__file__))

SCENES = {
    "halvorssen": ("scenes/halvorssen.py", "HalvorssenScene"),
    "lorenz":     ("scenes/lorenz.py", "LorenzScene"),
    "aizawa":     ("scenes/aizawa.py", "AizawaScene"),
    "thomas":     ("scenes/thomas.py", "ThomasScene"),
}

BLENDER_CANDIDATES = [
    shutil.which("blender"),
    r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
]


def find_blender():
    for c in BLENDER_CANDIDATES:
        if c and os.path.exists(c):
            return c
    return None


def run(cmd, **kw):
    print("\n$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    return subprocess.run(cmd, check=True, **kw)


def stage_gpu(scene_key, res, fps, engine, particles):
    blender = find_blender()
    if blender is None:
        print("[render] Blender not found - cannot run the GPU renderer.")
        return None

    npz = os.path.join(ROOT, "renders", f"{scene_key}.npz")
    export_cmd = [sys.executable, "-m", "engine.export", scene_key, "-o", npz]
    if particles:
        export_cmd += ["-p", str(particles)]
    run(export_cmd, cwd=ROOT)

    out_mp4 = os.path.join(ROOT, "renders", f"{scene_key}_gpu.mp4")
    run([
        blender, "--background",
        "--python", os.path.join(ROOT, "belnder", "gpu_render.py"),
        "--",
        "--data", npz,
        "--output", out_mp4,
        "--res", str(res),
        "--fps", str(fps),
        "--engine", engine,
    ])
    return out_mp4


def stage_manim(scene_key, quality):
    script, cls = SCENES[scene_key]
    run(
        [
            sys.executable, "-m", "manim",
            "render",
            "-q", quality,
            "--fps", "60",
            os.path.join(ROOT, script),
            cls,
        ],
        cwd=ROOT,
    )

    # find the mp4 manim just wrote
    base = os.path.join(ROOT, "media", "videos", scene_key)
    newest = None
    for dirpath, _, files in os.walk(base):
        for f in files:
            if f.endswith(".mp4") and cls in f:
                p = os.path.join(dirpath, f)
                if newest is None or os.path.getmtime(p) > os.path.getmtime(newest):
                    newest = p
    return newest


def stage_bloom(scene_key, clip):
    blender = find_blender()
    if blender is None:
        print("[render] Blender not found - skipping bloom.")
        return None

    out_dir = os.path.join(ROOT, "renders", f"{scene_key}_bloom")
    os.makedirs(out_dir, exist_ok=True)
    out_pattern = os.path.join(out_dir, "frame_####.png")

    run([
        blender, "--background",
        "--python", os.path.join(ROOT, "belnder", "bloom.py"),
        "--",
        "--input", clip,
        "--output", out_pattern,
        "--fps", "60",
    ])
    return out_dir


def main():
    ap = argparse.ArgumentParser(description="AttractorH render pipeline")
    ap.add_argument("scene", choices=sorted(SCENES), help="attractor to render")
    ap.add_argument("-q", "--quality", default="k",
                    help="manim quality: l/m/h/p/k (k = 2160p)")
    ap.add_argument("--no-bloom", action="store_true",
                    help="stop after the Manim base render")
    ap.add_argument("--gpu", action="store_true",
                    help="render on the GPU via Blender instead of Manim")
    ap.add_argument("--res", type=int, default=2160,
                    help="GPU render resolution (square)")
    ap.add_argument("--fps", type=int, default=60, help="GPU render fps")
    ap.add_argument("--engine", default="EEVEE", choices=["EEVEE", "CYCLES"],
                    help="Blender engine for --gpu")
    ap.add_argument("--particles", type=int, default=None,
                    help="override particle count")
    args = ap.parse_args()

    print(f"=== AttractorH :: {args.scene} ===")

    if args.gpu:
        out = stage_gpu(args.scene, args.res, args.fps, args.engine, args.particles)
        if out:
            print(f"[render] GPU render complete -> {out}")
            print(
                f"[render] grade with: python davinci/grade.py -- --input {out} "
                f"--output renders/final --name {args.scene}"
            )
        return

    clip = stage_manim(args.scene, args.quality)
    if not clip:
        print("[render] ERROR: could not locate the Manim output clip.")
        sys.exit(1)
    print(f"[render] stage 1 complete -> {clip}")

    if args.no_bloom:
        print("[render] --no-bloom set; stopping after stage 1.")
        return

    bloom_dir = stage_bloom(args.scene, clip)
    if bloom_dir:
        print(f"[render] stage 2 complete -> {bloom_dir}")


if __name__ == "__main__":
    main()
