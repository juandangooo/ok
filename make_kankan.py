"""Build an 8-bit "KAN KAN" black cat as a Bambu Studio multi-colour 3MF.

Same construction as the 8-bit Snoopy file: a solid pixel-art body that is
printed face-down, with a 0.6 mm coloured face split into one part per colour.
"""
import json, sys, zipfile, uuid, io
from PIL import Image, ImageDraw

OUT = sys.argv[1]
SNOOPY_SETTINGS = sys.argv[2]   # Snoopy's project_settings.config, reused for printer/print profile
PREVIEW = sys.argv[3]

PX = 2.2        # mm per pixel
DEPTH = 25.0    # total thickness of the figure (mm)
FACE = 0.6      # coloured face thickness (mm), like the Snoopy file

# . empty | B body | Y eye | P pupil | N nose | W necklace | G leg shading | K plate | C text
# The black outline (O) is computed automatically around the cat silhouette.
ART = """
.BB......................BB.
.BBB....................BBB.
.BBBB..................BBBB.
.BBBBB................BBBBB.
.BBBBBB..............BBBBBB.
.BBBBBBB............BBBBBBB.
.BBBBBBBB..........BBBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBBBBBB.
..BBBBBBBBBBBBBBBBBBBBBBBB..
..BBBBBBBBBBBBBBBBBBBBBBBB..
..BBBBBBBBBBBBBBBBBBBBBBBB..
.BBBBBBBBBBBBBBBBBBBBBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBBBBBB.
BBBBBBBBBBBBBBBBBBBBBBBBBBBB
BBBBBBYYPYYBBBBBBBBYYPYYBBBB
BBBBBBYYPYYBBBBBBBBYYPYYBBBB
BBBBBBYYPYYYBBBBBBYYYPYYBBBB
BBBBBBBYPYYBBBBBBBBYYPYBBBBB
BBBBBBBYYYBBBBBBBBBBYYYBBBBB
.BBBBBBBBBBBNNNNBBBBBBBBBBB.
.BBBBBBBBBBBBNNBBBBBBBBBBBB.
..BBBBBBBBBBBBBBBBBBBBBBBB..
....BBBBBBBBBBBBBBBBBBBB....
......BBBBBBBBBBBBBBBB......
.......BBBBBBBB.............
.......BWBBBWBB.......BBBBB.
.......BBWBWBBB......BBBBBBB
.......BBBWBBBBB.....BB..BBB
.......BBBBBBBBB.........BBB
.......BBBBBBBBBB........BBB
.......BBBBBBBBBBB.......BBB
.......BBBBBBBBBBBB......BBB
.......BBBBBBBBBBBBB.....BBB
.......BGBPGBBBBBBBB....BBBB
.......BGBPGBBBBBBBB....BBBB
.......BGBPGBBBBGBBB...BBBB.
.......BGBPGBBBGBBBB..BBBBB.
.......BGBPGBBGBBBBBBBBBBB..
......BBGBPGBBGBBBBBBBBBBB..
......BGGBPGGBGBBBBBBBBBB...
......BBBBBBBBBBBBBBBBBB....
"""
FONT = {'K': ["#.#", "#.#", "##.", "#.#", "#.#"],
        'A': [".#.", "#.#", "###", "#.#", "#.#"],
        'N': ["#..#", "##.#", "#.##", "#..#", "#..#"],
        ' ': ['', '', '', '', '']}
def plate(text, width):
    rows = []
    for i in range(5):
        line = '.'.join(FONT[ch][i] for ch in text)
        rows.append(line)
    pad = width - len(rows[0])
    left = pad // 2
    body = ['K' * left + r.replace('#', 'C').replace('.', 'K') + 'K' * (pad - left) for r in rows]
    return ['K' * width] + body + ['K' * width]
art_rows = ART.strip("\n").split("\n")
art_rows += plate("KAN KAN", len(art_rows[0]))
grid = [list(r) for r in art_rows]
H, W = len(grid), len(grid[0])
assert all(len(r) == W for r in grid), [len(r) for r in grid]

# Outline: cat pixels (not plate) that touch empty space or the image edge.
cat = {'B', 'Y', 'P', 'N', 'W', 'G'}
def at(r, c):
    return grid[r][c] if 0 <= r < H and 0 <= c < W else '.'
for r in range(H):
    for c in range(W):
        if grid[r][c] == 'B' and any(at(r + dr, c + dc) == '.' for dr, dc in ((1,0),(-1,0),(0,1),(0,-1))):
            grid[r][c] = 'O'

# Parts: (name, cell letters, filament slot). Slot 1 black, 2 lime, 3 grey, 4 white.
FILAMENTS = ['#000000', '#D9E85A', '#5A5560', '#FFFFFF']
PARTS = [
    ('body',     None,              1),   # full silhouette, behind the face layer
    ('black',    {'B','O','P','K'}, 1),   # body face, outline, pupils, plate
    ('eyes',     {'Y'},             2),
    ('grey',     {'N','G'},         3),
    ('white',    {'W','C'},         4),
]
solid = {(r, c) for r in range(H) for c in range(W) if grid[r][c] != '.'}

def mesh_for(cells, z0, z1):
    """Closed voxel-extrusion mesh. Printed face-down, so the face is at z=0.
    X is mirrored so the face reads correctly once the print is turned over."""
    verts, idx, tris = [], {}, []
    def v(x, y, z):
        k = (x, y, z)
        if k not in idx:
            idx[k] = len(verts); verts.append(k)
        return idx[k]
    def X(c): return round((W - c) * PX - W * PX / 2, 4)   # mirrored
    def Y(r): return round((H - r) * PX - H * PX / 2, 4)   # top of art = +Y
    def quad(a, b, c_, d):  # counter-clockwise seen from outside
        tris.append((a, b, c_)); tris.append((a, c_, d))
    def pinch(gr, gc):
        occ = [(gr - 1, gc - 1) in cells, (gr - 1, gc) in cells, (gr, gc - 1) in cells, (gr, gc) in cells]
        return occ in ([True, False, False, True], [False, True, True, False])
    for (r, c) in cells:
        x0, x1 = X(c + 1), X(c)      # x0 < x1
        y0, y1 = Y(r + 1), Y(r)      # y0 < y1
        def P(x, y, z):
            # Corner shared only diagonally with another cell: give each cell its own
            # vertex so the mesh stays 2-manifold (no 4-face edges).
            gc = c if x == x1 else c + 1
            gr = r if y == y1 else r + 1
            key = (x, y, z, (r, c)) if pinch(gr, gc) else (x, y, z)
            if key not in idx:
                idx[key] = len(verts); verts.append((x, y, z))
            return idx[key]
        quad(P(x0,y0,z1), P(x1,y0,z1), P(x1,y1,z1), P(x0,y1,z1))          # top (+z)
        quad(P(x0,y0,z0), P(x0,y1,z0), P(x1,y1,z0), P(x1,y0,z0))          # bottom (-z)
        if (r, c - 1) not in cells:   # +x side (mirrored)
            quad(P(x1,y0,z0), P(x1,y1,z0), P(x1,y1,z1), P(x1,y0,z1))
        if (r, c + 1) not in cells:   # -x side
            quad(P(x0,y0,z0), P(x0,y0,z1), P(x0,y1,z1), P(x0,y1,z0))
        if (r - 1, c) not in cells:   # +y side
            quad(P(x0,y1,z0), P(x0,y1,z1), P(x1,y1,z1), P(x1,y1,z0))
        if (r + 1, c) not in cells:   # -y side
            quad(P(x0,y0,z0), P(x1,y0,z0), P(x1,y0,z1), P(x0,y0,z1))
    return verts, tris

def mesh_xml(oid, verts, tris):
    out = [f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n']
    out += [f'     <vertex x="{x}" y="{y}" z="{z}"/>\n' for x, y, z in verts]
    out.append('    </vertices>\n    <triangles>\n')
    out += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris]
    out.append('    </triangles>\n   </mesh>\n  </object>\n')
    return ''.join(out)

objects, part_cfg = [], []
for i, (name, letters, slot) in enumerate(PARTS, start=1):
    if letters is None:
        cells, z0, z1 = solid, FACE, DEPTH
    else:
        cells, z0, z1 = {(r, c) for (r, c) in solid if grid[r][c] in letters}, 0.0, FACE
    verts, tris = mesh_for(cells, z0, z1)
    objects.append(mesh_xml(i, verts, tris))
    part_cfg.append((i, name, slot, len(tris)))
    print(f'{name:6s} cells={len(cells):4d} tris={len(tris)}')

NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
obj_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
             ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
             + ''.join(objects) + ' </resources>\n <build/>\n</model>\n')

ASM = len(PARTS) + 1
comps = ''.join(f'    <component p:path="/3D/Objects/object_1.model" objectid="{i}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                for i, *_ in part_cfg)
main_model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" {NS}>
 <metadata name="Application">BambuStudio-02.03.01.51</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">8-bit Kan Kan</metadata>
 <metadata name="Description">8-bit black cat "KAN KAN". Prints face-down without supports; 4 colours (black, lime, grey, white).</metadata>
 <resources>
  <object id="{ASM}" p:UUID="{uuid.uuid4()}" type="model">
   <components>
{comps}   </components>
  </object>
 </resources>
 <build p:UUID="{uuid.uuid4()}">
  <item objectid="{ASM}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>
 </build>
</model>
'''

parts_xml = ''.join(f'''    <part id="{i}" subtype="normal_part">
      <metadata key="name" value="{name}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <metadata key="extruder" value="{slot}"/>
      <mesh_stat face_count="{n}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
''' for i, name, slot, n in part_cfg)
model_settings = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{ASM}">
    <metadata key="name" value="Kan Kan 8-bit"/>
    <metadata key="extruder" value="1"/>
{parts_xml}  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="Kan Kan 8-Bit"/>
    <metadata key="locked" value="false"/>
    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>
    <model_instance>
      <metadata key="object_id" value="{ASM}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="300"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="{ASM}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 128 128 0" offset="0 0 0" />
  </assemble>
</config>
'''

# Reuse Snoopy's printer/process profile, widened from 3 to 4 filaments.
s = json.load(open(SNOOPY_SETTINGS))
NF = len(FILAMENTS)
for k, v in list(s.items()):
    if isinstance(v, list) and len(v) == 3:
        s[k] = v + [v[0]] * (NF - 3)
s['filament_colour'] = FILAMENTS
s['filament_multi_colour'] = FILAMENTS
s['flush_volumes_vector'] = ['140'] * (2 * NF)
s['flush_volumes_matrix'] = ['0' if a == b else '400' for a in range(NF) for b in range(NF)]
for k in ('different_settings_to_system', 'inherits_group'):
    v = s[k]; s[k] = v[:-1] + [v[1]] * (NF - 3) + v[-1:]
s['filament_map'] = ['1'] * NF
s['filament_self_index'] = [str(i + 1) for i in range(NF)]
s['first_layer_print_sequence'] = ['0']
project_settings = json.dumps(s, indent=4)

# Preview image of the pixel art (the face as seen on the finished print).
RGB = {'B': '#1F1A22', 'O': '#000000', 'P': '#000000', 'K': '#000000', 'Y': FILAMENTS[1],
       'N': FILAMENTS[2], 'G': FILAMENTS[2], 'W': FILAMENTS[3], 'C': '#F4EEDC'}
S = 20
img = Image.new('RGB', ((W + 4) * S, (H + 4) * S), 'white')
d = ImageDraw.Draw(img)
for r in range(H):
    for c in range(W):
        if grid[r][c] != '.':
            d.rectangle([(c + 2) * S, (r + 2) * S, (c + 3) * S - 1, (r + 3) * S - 1], fill=RGB[grid[r][c]])
img.save(PREVIEW)
thumb = io.BytesIO(); img.resize((256, int(256 * img.height / img.width))).save(thumb, 'PNG')

files = {
    '[Content_Types].xml': '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/x.gcode"/>
</Types>''',
    '_rels/.rels': '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
 <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>
</Relationships>''',
    '3D/_rels/3dmodel.model.rels': '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>''',
    '3D/3dmodel.model': main_model,
    '3D/Objects/object_1.model': obj_model,
    'Metadata/model_settings.config': model_settings,
    'Metadata/project_settings.config': project_settings,
}
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        z.writestr(name, data)
    z.writestr('Metadata/plate_1.png', thumb.getvalue())
print('size mm:', round(W * PX, 1), 'x', round(H * PX, 1), 'x', DEPTH)

# Single-piece STL (e.g. for Tinkercad, which imports STL/OBJ but not 3MF).
# Whole figure as one solid, face-down, 0..DEPTH mm.
import struct
STL_OUT = OUT.rsplit('.', 1)[0] + '.stl'
verts, tris = mesh_for(solid, 0.0, DEPTH)
with open(STL_OUT, 'wb') as f:
    f.write(b'8-bit Kan Kan'.ljust(80, b' '))
    f.write(struct.pack('<I', len(tris)))
    for a, b, c in tris:
        A, B, C = verts[a], verts[b], verts[c]
        u = [B[i] - A[i] for i in range(3)]; w = [C[i] - A[i] for i in range(3)]
        n = [u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]]
        l = sum(x*x for x in n) ** 0.5 or 1
        f.write(struct.pack('<12fH', *[x / l for x in n], *A, *B, *C, 0))
print('wrote', STL_OUT, len(tris), 'triangles')

# Coloured OBJ + MTL (Blender: File > Import > Wavefront (.obj) keeps the colours).
OBJ_OUT = OUT.rsplit('.', 1)[0] + '.obj'
MTL_NAME = OBJ_OUT.rsplit('/', 1)[-1].rsplit('.', 1)[0] + '.mtl'
MAT = {1: ('black', FILAMENTS[0]), 2: ('lime', FILAMENTS[1]), 3: ('grey', FILAMENTS[2]), 4: ('white', FILAMENTS[3])}
with open(OUT.rsplit('.', 1)[0] + '.mtl', 'w') as m:
    for name, hexc in MAT.values():
        r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
        m.write(f'newmtl {name}\nKd {r:.4f} {g:.4f} {b:.4f}\nKa 0 0 0\nKs 0.1 0.1 0.1\nd 1\nillum 2\n\n')
with open(OBJ_OUT, 'w') as o:
    o.write(f'# 8-bit Kan Kan\nmtllib {MTL_NAME}\n')
    base = 1
    for name, letters, slot in PARTS:
        cells = solid if letters is None else {(r, c) for (r, c) in solid if grid[r][c] in letters}
        z0, z1 = (FACE, DEPTH) if letters is None else (0.0, FACE)
        verts, tris = mesh_for(cells, z0, z1)
        o.write(f'o {name}\nusemtl {MAT[slot][0]}\n')
        o.writelines(f'v {x} {y} {z}\n' for x, y, z in verts)
        o.writelines(f'f {a + base} {b + base} {c + base}\n' for a, b, c in tris)
        base += len(verts)
print('wrote', OBJ_OUT)
