from manim import *
import engine.config as cfg


class GlowCurve(VGroup):

    def __init__(self, curve, **kwargs):
        super().__init__(**kwargs)

        for width, opacity in zip(
            reversed(cfg.GLOW_WIDTHS),
            reversed(cfg.GLOW_OPACITY),
        ):
            layer = curve.copy()
            layer.set_stroke(color=cfg.NEON, width=width, opacity=opacity)
            self.add(layer)

        core = curve.copy()
        core.set_stroke(color=WHITE, width=cfg.CORE_WIDTH, opacity=1)
        self.add(core)
