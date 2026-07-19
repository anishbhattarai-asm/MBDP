import os

from manim import *

import engine.config as cfg
from engine.attractors import Halvorssen
from engine.solver import RK4Solver
from engine.renderer import Renderer
from engine.timeline import Timeline


config.background_color = cfg.BACKGROUND
config.pixel_width = cfg.WIDTH
config.pixel_height = cfg.HEIGHT
config.frame_rate = cfg.FPS


class HalvorssenScene(ThreeDScene):

    DT = 0.004
    STEPS = 25000
    BURN = 2000
    SCALE = 3.6
    PARTICLES = int(os.environ.get("ATTRACTORH_PARTICLES", "300"))
    INITIAL = [1.0, 0.0, 0.0]

    def construct(self):
        system = Halvorssen(alpha=1.4)
        solver = RK4Solver(dt=self.DT)
        points = solver.solve(
            system,
            initial_state=self.INITIAL,
            steps=self.STEPS,
            burn=self.BURN,
        )

        renderer = Renderer(self)
        renderer.build_curve(points, scale=self.SCALE)
        renderer.build_particles(count=self.PARTICLES)
        Timeline(renderer).play()
