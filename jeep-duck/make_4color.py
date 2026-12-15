#!/usr/bin/env python3
"""Write the 4-color (single AMS) 3MFs from the color parts in out/parts,
without regenerating the model. generate.py also writes them."""
import os

import trimesh

from threemf import write_four_color_variants

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
COLORS = ["green", "darkgreen", "yellow", "orange", "black", "red", "white"]

meshes = {c: trimesh.load(os.path.join(OUT, "parts", f"{c}.stl")) for c in COLORS}
for p in write_four_color_variants(OUT, meshes):
    print("wrote", os.path.relpath(p, HERE))
