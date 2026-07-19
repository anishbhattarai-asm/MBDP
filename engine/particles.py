from manim import *
import numpy as np
import engine.config as cfg


class ParticleEngine(VGroup):
    # Dots flowing along the curve. We index straight into the trajectory
    # points instead of calling curve.point_from_proportion every frame,
    # which is way too slow on a big curve.

    def __init__(self, curve, points=None, count=300, **kwargs):
        super().__init__(**kwargs)

        self.curve = curve
        self.progress = ValueTracker(0)

        if points is not None:
            self.samples = np.asarray(points, dtype=np.float64)
        else:
            n = 2000
            self.samples = np.array(
                [curve.point_from_proportion(i / (n - 1)) for i in range(n)],
                dtype=np.float64,
            )
        self._max_index = len(self.samples) - 1

        rng = np.random.default_rng(42)
        self.phase = rng.random(count)
        self.speed = rng.uniform(0.6, 1.4, count)

        self.dots = []
        for k in range(count):
            radius = rng.uniform(0.010, 0.018)
            color = interpolate_color(WHITE, cfg.NEON, rng.uniform(0.2, 1.0))
            dot = Sphere(radius=radius, resolution=(6, 6), color=color)
            dot.move_to(self._sample(self.phase[k]))
            self.dots.append(dot)
            self.add(dot)

        self.add_updater(self.update_particles)

    def _sample(self, alpha):
        idx = int(alpha * self._max_index)
        return self.samples[idx]

    def update_particles(self, mob, dt):
        t = self.progress.get_value()
        alphas = (self.phase + self.speed * t) % 1.0
        indices = (alphas * self._max_index).astype(np.int64)
        positions = self.samples[indices]
        for dot, pos in zip(self.dots, positions):
            dot.move_to(pos)

    def animate(self, scene, run_time=20):
        scene.play(
            self.progress.animate.set_value(1),
            run_time=run_time,
            rate_func=linear,
        )
