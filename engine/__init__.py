from engine.attractors import (
    Halvorssen,
    Lorenz,
    Aizawa,
    Thomas,
)
from engine.solver import RK4Solver
from engine.path import PathBuilder
from engine.effects import GlowCurve
from engine.particles import ParticleEngine
from engine.camera import CinematicCamera
from engine.renderer import Renderer
from engine.timeline import Timeline

__all__ = [
    "Halvorssen",
    "Lorenz",
    "Aizawa",
    "Thomas",
    "RK4Solver",
    "PathBuilder",
    "GlowCurve",
    "ParticleEngine",
    "CinematicCamera",
    "Renderer",
    "Timeline",
]

__version__ = "1.0.0"
