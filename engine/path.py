import numpy as np
from manim import VMobject


class PathBuilder:

    def __init__(self, points, scale=3.5):
        self.points = np.array(points, dtype=np.float64)
        self.scale = scale
        self.normalize()

    def normalize(self):
        self.points -= self.points.mean(axis=0)
        radius = np.max(np.linalg.norm(self.points, axis=1))
        self.points /= radius
        self.points *= self.scale

    def build(self):
        curve = VMobject()
        curve.set_points_as_corners(self.points)
        return curve

    def get_points(self):
        return self.points
