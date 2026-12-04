"""Previews + Bambu Studio projects for the buckle (run after build_buckle.py)."""
import os
import sys

import numpy as np
import trimesh
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ornament"))
import render as R          # noqa: E402  z-buffer renderer
import build_3mf as P       # noqa: E402  Bambu per-part 3MF writer

BLUE = np.array([0.36, 0.45, 0.62])
GREY = np.array([0.55, 0.6, 0.7])


def main():
    pv = os.path.join(HERE, "preview")
    os.makedirs(pv, exist_ok=True)
    for w in (25, 20):
        d = os.path.join(HERE, f"{w}mm")
        m = trimesh.load(os.path.join(d, f"buckle_{w}mm_male.stl"))
        f = trimesh.load(os.path.join(d, f"buckle_{w}mm_female.stl"))
        lat = trimesh.load(os.path.join(d, f"preview_latched_{w}mm.stl"))
        if w == 25:
            m2 = m.copy(); m2.apply_translation([0, -12, 0])
            f2 = f.copy(); f2.apply_translation([45, 0, 0])
            R.render([(m2, BLUE), (f2, GREY)], os.path.join(pv, "parts_as_printed.png"), 55, -70,
                     size=800, title="As printed, flat on the bed: male (left), female (right)")
            R.render([(lat, BLUE)], os.path.join(pv, "latched.png"), 35, -60, size=800,
                     title="Latched: teeth show in the side windows - squeeze them to release")
            R.render([(m, BLUE)], os.path.join(pv, "male_top.png"), 89.9, -90, size=600,
                     title="Male: centre prong + two spring arms with teeth")
        # Bambu project: both halves, one filament
        P.write_3mf(os.path.join(HERE, f"buckle_{w}mm.3mf"), [
            (f"buckle {w}mm male", [("male", os.path.join(d, f"buckle_{w}mm_male.stl"), "red")], 100, 128),
            (f"buckle {w}mm female", [("female", os.path.join(d, f"buckle_{w}mm_female.stl"), "red")], 156, 128),
        ], f"Side-release buckle {w} mm")


if __name__ == "__main__":
    main()
