# Generates the neon grade as a 33^3 .cube LUT that Resolve / Premiere / ffmpeg
# can import. Filmic contrast, teal shadows, faint warm highlights, a little
# saturation kept off the near-blacks. Run: python davinci/make_lut.py

import os
import numpy as np


SIZE = 33
OUT = os.path.join(os.path.dirname(__file__), "attractor_neon.cube")


def s_curve(x, strength=0.55):
    x = np.clip(x, 0.0, 1.0)
    smooth = x * x * (3 - 2 * x)
    return (1 - strength) * x + strength * smooth


def grade(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b

    r, g, b = s_curve(r), s_curve(g), s_curve(b)

    shadow = np.clip(1.0 - luma * 1.4, 0.0, 1.0)
    high = np.clip((luma - 0.6) / 0.4, 0.0, 1.0)

    r = r + high * 0.04 - shadow * 0.010
    g = g + shadow * 0.012 + high * 0.010
    b = b + shadow * 0.030 - high * 0.020

    out = np.stack([r, g, b], axis=-1)
    out_luma = (0.2126 * out[..., 0]
                + 0.7152 * out[..., 1]
                + 0.0722 * out[..., 2])[..., None]
    sat = 1.0 + 0.22 * np.clip(luma[..., None] * 1.5, 0.0, 1.0)
    out = out_luma + (out - out_luma) * sat

    return np.clip(out, 0.0, 1.0)


def main():
    # .cube ordering: red varies fastest
    axis = np.linspace(0.0, 1.0, SIZE)
    grid = np.zeros((SIZE ** 3, 3), dtype=np.float64)
    idx = 0
    for bi in range(SIZE):
        for gi in range(SIZE):
            for ri in range(SIZE):
                grid[idx] = (axis[ri], axis[gi], axis[bi])
                idx += 1

    out = grade(grid)

    with open(OUT, "w", encoding="ascii") as f:
        f.write("# AttractorH neon grade\n")
        f.write('TITLE "AttractorH Neon"\n')
        f.write(f"LUT_3D_SIZE {SIZE}\n")
        f.write("DOMAIN_MIN 0.0 0.0 0.0\n")
        f.write("DOMAIN_MAX 1.0 1.0 1.0\n")
        for row in out:
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")

    print(f"wrote {OUT}  ({SIZE**3} entries)")


if __name__ == "__main__":
    main()
