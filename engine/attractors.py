import numpy as np


class Halvorssen:

    def __init__(self, alpha=1.4):
        self.alpha = alpha

    def derivatives(self, state):

        x, y, z = state
        a = self.alpha

        dx = -a*x - 4*y - 4*z - y*y
        dy = -a*y - 4*z - 4*x - z*z
        dz = -a*z - 4*x - 4*y - x*x

        return np.array([dx, dy, dz], dtype=np.float64)


class Lorenz:

    def __init__(self, sigma=10.0, rho=28.0, beta=8.0/3.0):
        self.sigma = sigma
        self.rho = rho
        self.beta = beta

    def derivatives(self, state):

        x, y, z = state

        dx = self.sigma * (y - x)
        dy = x * (self.rho - z) - y
        dz = x * y - self.beta * z

        return np.array([dx, dy, dz], dtype=np.float64)


class Aizawa:

    def __init__(
        self,
        a=0.95,
        b=0.7,
        c=0.6,
        d=3.5,
        e=0.25,
        f=0.1,
    ):
        self.a = a
        self.b = b
        self.c = c
        self.d = d
        self.e = e
        self.f = f

    def derivatives(self, state):

        x, y, z = state

        dx = (z - self.b) * x - self.d * y
        dy = self.d * x + (z - self.b) * y
        dz = (
            self.c
            + self.a * z
            - (z ** 3) / 3.0
            - (x * x + y * y) * (1 + self.e * z)
            + self.f * z * (x ** 3)
        )

        return np.array([dx, dy, dz], dtype=np.float64)


class Thomas:

    def __init__(self, b=0.208186):
        self.b = b

    def derivatives(self, state):

        x, y, z = state
        b = self.b

        dx = np.sin(y) - b * x
        dy = np.sin(z) - b * y
        dz = np.sin(x) - b * z

        return np.array([dx, dy, dz], dtype=np.float64)
