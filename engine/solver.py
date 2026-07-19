import numpy as np


class RK4Solver:

    def __init__(self, dt=0.004):
        self.dt = dt

    def step(self, system, state):

        dt = self.dt

        k1 = system.derivatives(state)
        k2 = system.derivatives(state + 0.5 * dt * k1)
        k3 = system.derivatives(state + 0.5 * dt * k2)
        k4 = system.derivatives(state + dt * k3)

        return state + (dt / 6.0) * (
            k1 + 2 * k2 + 2 * k3 + k4
        )

    def solve(
        self,
        system,
        initial_state,
        steps=100000,
        burn=5000,
    ):

        state = np.array(
            initial_state,
            dtype=np.float64
        )

        points = np.empty(
            (steps, 3),
            dtype=np.float64
        )

        for i in range(steps):
            state = self.step(system, state)
            points[i] = state

        return points[burn:]