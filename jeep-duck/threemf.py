"""3MF writing for the Grinch Jeep Duck, shared by generate.py and
make_4color.py."""
import os
import zipfile
from xml.sax.saxutils import escape

import trimesh

def write_3mf(path, meshes, colors, title="Grinch Jeep Duck"):
    """One object made of colored parts. Colors use the 3MF materials
    extension (m:colorgroup) and are set on every triangle (pid/p1), which is
    what Bambu Studio and OrcaSlicer read from a 3MF made outside Bambu
    Studio: on import they offer to map each color to a filament."""
    cols = list(meshes)
    mats = "".join(f'<m:color color="{colors[c][1]}FF"/>' for c in cols)
    objs = []
    for i, c in enumerate(cols):
        m = meshes[c]
        f = m.faces
        # 3MF forbids triangles that repeat a vertex (slivers from merging)
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{d}" pid="1" p1="{i}"/>' for a, b, d in f)
        objs.append(
            f'<object id="{i + 2}" name="{escape(colors[c][0])}" type="model" pid="1" pindex="{i}">'
            f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
    comps = "".join(f'<component objectid="{i + 2}"/>' for i in range(len(cols)))
    asm_id = len(cols) + 2
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
        f'<metadata name="Title">{escape(title)}</metadata>'
        '<resources>'
        f'<m:colorgroup id="1">{mats}</m:colorgroup>'
        + "".join(objs) +
        f'<object id="{asm_id}" name="Grinch Jeep Duck" type="model"><components>{comps}</components></object>'
        '</resources>'
        f'<build><item objectid="{asm_id}" transform="1 0 0 0 1 0 0 0 1 100 100 0"/></build>'
        '</model>')
    ctypes = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>')
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


# Single-AMS (4 slot) versions. Each of the 7 design colors goes to the
# nearest of the 4 filaments; parts that share a filament are merged.
FOUR_COLOR_VARIANTS = {
    # keeps the white Santa trim and pom-pom; the duck face and Grinch eyes
    # turn white and the beak goes red
    "4color_green_red_white_black": {
        "palette": {"green": ("Lime green", "#8DC63F"), "red": ("Red", "#C8102E"),
                    "white": ("White", "#F4F4F4"), "black": ("Black", "#151515")},
        "map": {"green": "green", "darkgreen": "black", "yellow": "white", "orange": "red",
                "black": "black", "red": "red", "white": "white"},
    },
    # keeps the yellow duck face; the hat trim, pom-pom and wheel rim turn
    # yellow (gold) and the beak goes red
    "4color_green_red_yellow_black": {
        "palette": {"green": ("Lime green", "#8DC63F"), "red": ("Red", "#C8102E"),
                    "yellow": ("Yellow", "#FFC72C"), "black": ("Black", "#151515")},
        "map": {"green": "green", "darkgreen": "black", "yellow": "yellow", "orange": "red",
                "black": "black", "red": "red", "white": "yellow"},
    },
}


def merge_to_palette(meshes, mapping, palette):
    out = {}
    for target in palette:
        bits = [meshes[c] for c in meshes if mapping[c] == target]
        if bits:
            out[target] = trimesh.util.concatenate(bits)
    return out


def write_four_color_variants(out_dir, meshes, colors=None):
    paths = []
    for name, spec in FOUR_COLOR_VARIANTS.items():
        merged = merge_to_palette(meshes, spec["map"], spec["palette"])
        path = os.path.join(out_dir, f"grinch_jeep_duck_{name}.3mf")
        write_3mf(path, merged, spec["palette"], title=f"Grinch Jeep Duck ({name.replace('_', ' ')})")
        paths.append(path)
    return paths
