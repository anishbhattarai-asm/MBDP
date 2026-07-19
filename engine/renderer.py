from manim import *

from engine.path import PathBuilder
from engine.effects import GlowCurve
from engine.particles import ParticleEngine
from engine.camera import CinematicCamera
import engine.config as cfg


class Renderer:

    def __init__(self, scene):
        self.scene = scene
        self.path = None
        self.curve = None
        self.glow = None
        self.particles = None
        self.camera = CinematicCamera(
            phi=cfg.PHI,
            theta=cfg.THETA,
            zoom=cfg.ZOOM,
            rate=cfg.CAMERA_RATE,
        )

    def build_curve(self, points, scale=None):
        self.path = PathBuilder(points, scale=cfg.SCALE if scale is None else scale)
        self.curve = self.path.build()
        self.glow = GlowCurve(self.curve)
        return self.curve

    def build_particles(self, count=None):
        self.particles = ParticleEngine(
            self.curve,
            points=self.path.get_points(),
            count=cfg.NUM_PARTICLES if count is None else count,
        )
        return self.particles

    def setup_camera(self):
        self.camera.setup(self.scene)

    def start_camera(self):
        self.camera.begin(self.scene)

    def stop_camera(self):
        self.camera.stop(self.scene)

    def draw_curve(self):
        self.scene.play(
            LaggedStart(
                *[Create(layer) for layer in self.glow],
                lag_ratio=0.08,
            ),
            run_time=8,
        )

    def animate_particles(self):
        self.scene.add(self.particles)
        self.particles.animate(self.scene, run_time=20)

    def render(self, points):
        self.build_curve(points)
        self.build_particles()
        self.setup_camera()
        self.start_camera()
        self.draw_curve()
        self.animate_particles()
        self.scene.wait(2)
        self.stop_camera()
