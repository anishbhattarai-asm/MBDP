# AttractorH

Cinematic renders of **strange attractors** — chaotic 3D trajectories drawn as
glowing neon curves with drifting particles, then finished for maximum quality
through a three-stage pipeline.

> **Math in Manim → bloom in Blender → grade in DaVinci Resolve.**

Each stage does what it is best at: Manim integrates the differential
equations and renders clean geometry, Blender adds a physically soft glow, and
DaVinci Resolve applies the final cinematic color.

---

## Pipeline

```
 ┌──────────────┐     ┌──────────────┐     ┌─────────────────┐
 │  STAGE 1     │     │  STAGE 2     │     │  STAGE 3        │
 │  Manim       │ ──▶ │  Blender     │ ──▶ │  DaVinci Resolve│
 │  math + base │     │  bloom/glare │     │  color grade    │
 │  2160²@60    │     │  compositing │     │  + delivery     │
 └──────────────┘     └──────────────┘     └─────────────────┘
   scenes/*.py          belnder/bloom.py      davinci/grade.*
```

1. **Stage 1 — Manim** (`engine/`, `scenes/`)
   Each attractor's ODE is integrated with a fixed-step **RK4** solver, the
   trajectory is normalized and scaled, then drawn as a white core wrapped in
   layered neon glow with hundreds of animated particles under a slowly
   orbiting camera. Output: a 2160×2160, 60 fps base clip.

2. **Stage 2 — Blender** (`belnder/bloom.py`)
   A head-less Blender compositor pass adds a real **fog-glow bloom**, subtle
   anamorphic streaks, a faint chromatic lens edge, and a vignette — the parts
   that are cheap and correct to do in a compositor rather than in Manim.
   Output: a 16-bit PNG sequence (lossless hand-off).

3. **Stage 3 — DaVinci Resolve** (`davinci/`)
   Final cinematic grade — teal shadows, warm highlights, filmic contrast —
   delivered three interchangeable ways (LUT, still, or full automation).

---

## Attractors

| Scene | System | Character |
|-------|--------|-----------|
| `halvorssen` | Halvorsen | three-fold symmetric spiral |
| `lorenz`     | Lorenz    | the classic butterfly |
| `aizawa`     | Aizawa    | spherical shell pierced by a spindle |
| `thomas`     | Thomas    | slow, cyclically-symmetric woven lattice |

Parameters and integration settings live at the top of each file in `scenes/`.

---

## Two render paths: GPU (fast) or CPU (Manim)

There are two ways to produce stage 1. **Prefer the GPU path** - it is far
faster and higher quality.

### GPU path (recommended) - Blender on the RTX

The math still comes from our Python engine; it is exported to a small `.npz`
and rendered natively in Blender on the GPU (EEVEE-Next, or Cycles/OptiX),
with the glow tube, particle swarm, orbiting camera and bloom all built in.
Blender 5.0 has no video encoder, so frames are rendered as a PNG sequence and
assembled to mp4 with the system `ffmpeg`.

```bash
# Full 4K master on the GPU (~15 min on a laptop RTX 4050):
python render.py halvorssen --gpu --res 2160 --fps 60

# Fast 1080p check (~6 min):
python render.py halvorssen --gpu --res 1080 --fps 30

# Maximum quality (path-traced, pegs the GPU):
python render.py halvorssen --gpu --res 2160 --engine CYCLES
```

Measured: ~0.4 s/frame at 1080p and ~1 s/frame at 2160p on EEVEE - roughly
**10-20x faster** than the CPU path. Output: `renders/<scene>_gpu.mp4`
(plus the PNG frames in `renders/<scene>_gpu_frames/` for a lossless grade).

> Note: Manim's own OpenGL renderer can *not* drive this project on the GPU -
> its experimental renderer is incompatible with our `ThreeDScene` camera and
> Cairo mobjects. Blender is the GPU engine.

### CPU path - Manim + Blender bloom

```bash
pip install -r requirements.txt

# Full pipeline for one attractor (stage 1 + 2), 2160p master:
python render.py halvorssen

# Fast preview (480p, stage 1 only):
python render.py lorenz --quality l --no-bloom
```

`render.py` runs Manim, finds the resulting clip, then drives the Blender bloom
pass automatically (it auto-detects `blender.exe`). It finishes by printing the
exact stage-3 command. This path rasterizes on the CPU and is slow at 4K; the
particle engine uses a precomputed position table so it stays tractable, but
the GPU path above is strongly preferred for anything high-resolution.

### Running a stage by hand

```bash
# Stage 1 — Manim base render
manim render -q k --fps 60 scenes/aizawa.py AizawaScene

# Stage 2 — Blender bloom
blender --background --python belnder/bloom.py -- \
    --input media/videos/aizawa/2160p60/AizawaScene.mp4 \
    --output renders/aizawa_bloom/frame_####.png --fps 60

# Stage 3 — DaVinci Resolve grade (automated; Resolve must be open)
python davinci/grade.py -- --input renders/aizawa_bloom \
    --output renders/final --name Aizawa
```

Manim quality flags: `l` 480p · `m` 720p · `h` 1080p · `p` 1440p · `k` 2160p.

---

## Stage 3 in detail

Three ways to apply the same look — pick whichever fits your workflow:

- **`davinci/attractor_neon.cube`** — a portable 33³ 3D LUT. In Resolve: Color
  page → *LUTs* → import → drop it on the clip. Works in Premiere/FCP/OBS too.
  Regenerate with `python davinci/make_lut.py`.
- **`davinci/grade.drx`** — an ASC-CDL grade still. Gallery → right-click →
  *Import*, then *Apply Grade*. (The `.drx` still format is version-specific;
  if your build declines it, use the LUT — it produces the same result.)
- **`davinci/grade.py`** — full automation via the Resolve scripting API:
  imports the frames, builds the timeline, applies the LUT, and queues a
  high-quality delivery render.

---

## Layout

```
AttractorH/
├── render.py              # pipeline orchestrator (all stages)
├── requirements.txt
├── engine/                # stage-1 engine
│   ├── attractors.py      #   ODE systems (Halvorsen, Lorenz, Aizawa, Thomas)
│   ├── solver.py          #   RK4 integrator
│   ├── path.py            #   normalize + scale the trajectory
│   ├── effects.py         #   layered neon glow curve
│   ├── particles.py       #   animated particle swarm (position-table lookup)
│   ├── camera.py          #   cinematic 3D camera controller
│   ├── renderer.py        #   assembles curve + particles + camera
│   ├── timeline.py        #   orchestrates the animation beats
│   ├── export.py          #   export geometry to .npz for the GPU renderer
│   └── config.py          #   resolution, colors, glow, sim constants
├── scenes/                # one Manim ThreeDScene per attractor (CPU path)
├── belnder/               # note: directory is spelled "belnder"
│   ├── gpu_render.py       #   GPU render: curve+particles+camera+bloom (EEVEE/Cycles)
│   └── bloom.py            #   CPU-path Blender bloom compositor
├── davinci/               # stage-3 grade: .cube LUT, .drx still, API script, make_lut.py
├── assets/                # fonts, HDRs, textures
├── media/                 # Manim output (base renders)
└── renders/               # bloom + final deliveries
```

## Requirements

- **Python 3.11+**, Manim 0.19–0.20, NumPy (stage 1)
- **Blender 4.2+ / 5.0** (stage 2) — optional; `render.py` skips it if absent
- **DaVinci Resolve** (stage 3) — Studio required for `grade.py` scripting;
  the LUT works in the free edition
