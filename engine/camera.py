from manim import *


class CinematicCamera:

    def __init__(
        self,
        phi=70 * DEGREES,
        theta=35 * DEGREES,
        zoom=1.3,
        rate=0.04,
    ):
        self.phi = phi
        self.theta = theta
        self.zoom = zoom
        self.rate = rate

    def setup(self, scene):
        scene.set_camera_orientation(
            phi=self.phi,
            theta=self.theta,
            zoom=self.zoom,
        )

    def begin(self, scene):
        scene.begin_ambient_camera_rotation(rate=self.rate)

    def stop(self, scene):
        scene.stop_ambient_camera_rotation()
