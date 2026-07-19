from manim import *


class Timeline:

    def __init__(self, renderer):
        self.renderer = renderer
        self.scene = renderer.scene

    def intro(self):
        self.renderer.draw_curve()

    def particles(self):
        self.renderer.animate_particles()

    def hold(self, duration=2):
        self.scene.wait(duration)

    def outro(self):
        self.renderer.stop_camera()

    def play(self):
        self.renderer.setup_camera()
        self.renderer.start_camera()
        self.intro()
        self.particles()
        self.hold()
        self.outro()
