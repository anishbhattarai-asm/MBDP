import argparse
import os

import numpy as np

from engine.attractors import Halvorssen, Lorenz, Aizawa, Thomas
from engine.solver import RK4Solver
from engine.path import PathBuilder


NEON = np.array([0x39, 0xFF, 0xEE], dtype=np.float64) / 255.0
WHITE = np.array([1.0, 1.0, 1.0])

# 'axis' is the symmetry axis; we rotate it to vertical so the turntable
# camera spins each attractor around its own symmetry.
PRESETS = {
    "halvorssen": dict(system=lambda: Halvorssen(1.4), dt=0.004,
                       steps=25000, burn=2000, scale=3.6,
                       initial=[1.0, 0.0, 0.0], particles=300,
                       axis=[1.0, 1.0, 1.0]),
    "lorenz":     dict(system=lambda: Lorenz(), dt=0.005,
                       steps=16000, burn=1000, scale=3.6,
                       initial=[0.1, 0.0, 0.0], particles=260,
                       axis=[0.0, 0.0, 1.0]),
    "aizawa":     dict(system=lambda: Aizawa(), dt=0.010,
                       steps=18000, burn=1000, scale=3.4,
                       initial=[0.1, 0.0, 0.0], particles=260,
                       axis=[0.0, 0.0, 1.0]),
    "thomas":     dict(system=lambda: Thomas(), dt=0.030,
                       steps=18000, burn=1000, scale=3.4,
                       initial=[0.1, 0.0, 0.1], particles=260,
                       axis=[1.0, 1.0, 1.0]),
}


def _align_axis_to_z(points, axis):
    axis = np.asarray(axis, dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(axis, z)
    s = np.linalg.norm(v)
    c = float(np.dot(axis, z))
    if s < 1e-9:
        return points
    vx = np.array([[0, -v[2], v[1]],
                   [v[2], 0, -v[0]],
                   [-v[1], v[0], 0]])
    R = np.eye(3) + vx + vx @ vx * ((1 - c) / (s * s))
    return points @ R.T


def build_geometry(name, particles=None):
    if name not in PRESETS:
        raise ValueError(f"unknown attractor '{name}'; choose from {list(PRESETS)}")

    p = PRESETS[name]
    count = p["particles"] if particles is None else int(particles)

    points = RK4Solver(dt=p["dt"]).solve(
        p["system"](),
        initial_state=p["initial"],
        steps=p["steps"],
        burn=p["burn"],
    )

    points = PathBuilder(points, scale=p["scale"]).get_points()

    axis = p.get("axis")
    if axis is not None:
        points = _align_axis_to_z(points, axis)

    rng = np.random.default_rng(42)
    phase = rng.random(count)
    speed = rng.uniform(0.3, 0.7, count)
    radius = rng.uniform(0.020, 0.038, count)
    mix = rng.uniform(0.2, 1.0, count)[:, None]
    color = WHITE + mix * (NEON - WHITE)

    return {
        "points": points.astype(np.float32),
        "phase": phase.astype(np.float32),
        "speed": speed.astype(np.float32),
        "radius": radius.astype(np.float32),
        "color": color.astype(np.float32),
        "scale": np.float32(p["scale"]),
        "count": np.int32(count),
    }


def export(name, out_path, particles=None):
    geo = build_geometry(name, particles=particles)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    np.savez_compressed(out_path, **geo)
    print(
        f"[export] {name}: {geo['points'].shape[0]} curve points, "
        f"{int(geo['count'])} particles -> {out_path}"
    )
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Export attractor geometry for Blender")
    ap.add_argument("attractor", choices=sorted(PRESETS))
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("-p", "--particles", type=int, default=None)
    args = ap.parse_args()

    out = args.output or os.path.join("renders", f"{args.attractor}.npz")
    export(args.attractor, out, particles=args.particles)


if __name__ == "__main__":
    main()
