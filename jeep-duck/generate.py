#!/usr/bin/env python3
"""
"Grinch Jeep Duck": a Jeep-ducking rubber duck dressed as the Grinch, with a
slouchy Santa hat, with a spare tire on its back and magnet
pockets underneath.

The model is built from signed distance fields (SDFs), meshed with marching
cubes, then the bottom is finished with exact boolean cuts (magnet pockets
and engraved text).

Grinch details kept front and center: shaggy fur, heavy-lidded scowl under
bushy brows, snout with a little dark nose, long skinny arms with steepled
fingers under the chin, and a slouchy Santa hat with fluffy trim.

Outputs (in ./out):
  grinch_jeep_duck_multicolor.3mf   one object, 7 colored parts (AMS / MMU)
  grinch_jeep_duck_single.stl       one solid, print in one color and paint
  parts/<color>.stl                  each color part on its own

Axes: +x is where the beak points, +y is the duck's left, +z is up.
Units: millimetres. Total height is about 66 mm.
"""
import os
import sys
import zipfile
from xml.sax.saxutils import escape

import numpy as np
import trimesh
import manifold3d as mf
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
H = float(os.environ.get("DUCK_RES", "0.28"))  # voxel size in mm

# ---------------------------------------------------------------- grid
xs = np.arange(-35.0, 33.0, H, dtype=np.float32)
ys = np.arange(-26.0, 33.0, H, dtype=np.float32)
zs = np.arange(-1.0, 70.0, H, dtype=np.float32)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
print(f"grid {X.shape}, {X.size/1e6:.1f} M voxels at {H} mm", flush=True)


# ---------------------------------------------------------------- SDF kit
def v(*a):
    return np.array(a, dtype=np.float32)


def unit(a):
    a = np.asarray(a, dtype=np.float32)
    return a / np.linalg.norm(a)


def frame(n, hint=(0, 0, 1)):
    """Orthonormal basis whose first axis is n."""
    n = unit(n)
    h = unit(hint)
    if abs(float(np.dot(n, h))) > 0.95:
        h = unit((1, 0, 0))
    t1 = unit(np.cross(h, n))
    t2 = np.cross(n, t1)
    return np.stack([n, t1, t2], axis=1)  # columns are the local axes


def rot_y(deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float32)


def rot_x(deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float32)


def rot_z(deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float32)


def local(c, R=None):
    dx, dy, dz = X - c[0], Y - c[1], Z - c[2]
    if R is None:
        return dx, dy, dz
    # R columns are local axes expressed in world space: local = R^T d
    return (R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz,
            R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz,
            R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz)


def sphere(c, r):
    dx, dy, dz = local(c)
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r


def ellipsoid(c, r, R=None):
    lx, ly, lz = local(c, R)
    k0 = np.sqrt((lx / r[0]) ** 2 + (ly / r[1]) ** 2 + (lz / r[2]) ** 2)
    k1 = np.sqrt((lx / r[0] ** 2) ** 2 + (ly / r[1] ** 2) ** 2 + (lz / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(a, b, r):
    a, b = v(*a), v(*b)
    ba = b - a
    dx, dy, dz = X - a[0], Y - a[1], Z - a[2]
    h = np.clip((dx * ba[0] + dy * ba[1] + dz * ba[2]) / float(ba @ ba), 0, 1)
    ex, ey, ez = dx - ba[0] * h, dy - ba[1] * h, dz - ba[2] * h
    return np.sqrt(ex * ex + ey * ey + ez * ez) - r


def torus(c, n, R, r):
    dx, dy, dz = local(c)
    n = unit(n)
    h = dx * n[0] + dy * n[1] + dz * n[2]
    rho = np.sqrt(np.maximum(dx * dx + dy * dy + dz * dz - h * h, 0))
    return np.sqrt((rho - R) ** 2 + h * h) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(*ds):
    out = ds[0]
    for d in ds[1:]:
        out = np.minimum(out, d)
    return out


def bezier(p0, p1, p2, t):
    p0, p1, p2 = v(*p0), v(*p1), v(*p2)
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


def tube(p0, p1, p2, r0, r1, n=28, k=0.8):
    """Tapered tube along a quadratic bezier (a chain of blended spheres)."""
    d = None
    for i in range(n + 1):
        t = i / n
        s = sphere(bezier(p0, p1, p2, t), r0 + (r1 - r0) * t)
        d = s if d is None else smin(d, s, k)
    return d


def on_sphere(c, r, d):
    d = unit(d)
    return v(*c) + d * r, d


# ---------------------------------------------------------------- the duck
HOOD_C, HOOD_R = v(7.0, 0.0, 39.5), 16.0
print("body ...", flush=True)

# body: main egg + broad base pad + chest + tail, blended
body = ellipsoid(v(0, 0, 15), v(23, 18.5, 15.5))
body = smin(body, ellipsoid(v(-1, 0, 5), v(21, 16.5, 7)), 4.0)
body = smin(body, ellipsoid(v(9, 0, 17), v(14, 14, 12)), 4.0)
tail = ellipsoid(v(-21.5, 0, 28.5), v(7.5, 6.0, 11.0), rot_y(-38))
body = smin(body, tail, 4.0)

# hood (the costume head) blended onto the body
hood = sphere(HOOD_C, HOOD_R)
green = smin(body, hood, 6.0)

# face opening: elliptic tunnel along +x
OPEN_ZC, OPEN_RY, OPEN_RZ = 35.4, 10.4, 10.0
ell = (np.sqrt((Y / OPEN_RY) ** 2 + ((Z - OPEN_ZC) / OPEN_RZ) ** 2) - 1.0) * min(OPEN_RY, OPEN_RZ)
opening = np.maximum(ell, 11.0 - X)
green = np.maximum(green, -opening)

# rolled hood rim that follows the hood sphere around the opening
xs_surf = HOOD_C[0] + np.sqrt(np.maximum(HOOD_R ** 2 - Y ** 2 - (Z - HOOD_C[2]) ** 2, 0.0))
rim = np.sqrt(ell ** 2 + (X - xs_surf + 0.6) ** 2) - 2.1
rim = np.maximum(rim, 12.0 - X)
green = smin(green, rim, 0.8)
del xs_surf

# fur tufts on top, on the side away from the hat
print("tufts ...", flush=True)
for d, bend, ln, r in [((0.10, -0.30, 0.95), (-3.5, -1.5, -1.0), 9.5, 1.7),
                       ((-0.05, -0.55, 0.83), (-2.5, -3.0, -1.5), 8.0, 1.5),
                       ((0.30, -0.12, 0.95), (-1.5, 2.0, -1.5), 7.0, 1.4),
                       ((-0.25, -0.30, 0.92), (-3.5, 0.0, -1.0), 7.5, 1.4)]:
    base, n = on_sphere(HOOD_C, HOOD_R - 0.8, d)
    mid = base + n * ln * 0.75
    tip = base + n * ln + v(*bend)
    green = smin(green, tube(base, mid, tip, r, 0.45, n=18, k=0.5), 1.0)

# ---- helpers that place features on the costume surface
def sample(field, pts):
    pts = np.atleast_2d(np.asarray(pts, np.float32))
    idx = [(pts[:, 0] - xs[0]) / H, (pts[:, 1] - ys[0]) / H, (pts[:, 2] - zs[0]) / H]
    return map_coordinates(field, idx, order=1, mode="nearest")


def project(field, p, center, offset):
    """Push p along the ray from center until it sits `offset` mm outside
    the surface of `field` (negative offset = sunk into it)."""
    p, center = v(*p), v(*center)
    d = unit(p - center)
    ts = np.arange(0, 45, 0.05, dtype=np.float32)
    vals = sample(field, center[None, :] + ts[:, None] * d[None, :])
    inside = np.where(vals < 0)[0]
    t = ts[inside.max()] if len(inside) else 0.0
    return center + d * (t + offset)


def tube_path(pts, r0, r1, n_per=10, k=0.6):
    """Tapered tube through a polyline of points."""
    pts = [v(*p) for p in pts]
    seg = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
    total = sum(seg)
    d, acc = None, 0.0
    for i in range(len(pts) - 1):
        for j in range(n_per + (i == len(pts) - 2)):
            t = j / n_per
            q = pts[i] + (pts[i + 1] - pts[i]) * t
            r = r0 + (r1 - r0) * (acc + seg[i] * t) / total
            sp = sphere(q, r)
            d = sp if d is None else smin(d, sp, k)
        acc += seg[i]
    return d


# ---- long skinny Grinch arms: down to the elbow, then up to the chin
print("arms ...", flush=True)
BODY_C = v(3, 0, 18)
base_green = green.copy()
for s_ in (1, -1):
    path = [(-1, 15.5, 27), (-3, 18, 17), (3, 18.5, 9.5), (14, 14, 12), (20, 9.5, 17.5)]
    path = [project(base_green, (x, s_ * y, z), BODY_C, 1.2) for x, y, z in path]
    green = smin(green, tube_path(path, 3.3, 2.6, n_per=8, k=0.8), 1.2)

# ---- shaggy fur: anisotropic ridged noise, strands hang downward
print("fur ...", flush=True)
rng = np.random.default_rng(1957)


def noise(sh, sv, seed_shift=0):
    nx = int((xs[-1] - xs[0]) / sh) + 6
    ny = int((ys[-1] - ys[0]) / sh) + 6
    nz = int((zs[-1] - zs[0]) / sv) + 6
    g = rng.standard_normal((nx, ny, nz)).astype(np.float32)
    out = np.empty(X.shape, np.float32)
    for i in range(X.shape[0]):  # slab by slab to keep memory sane
        out[i] = map_coordinates(
            g, [(X[i] - xs[0]) / sh + 2, (Y[i] - ys[0]) / sh + 2, (Z[i] - zs[0]) / sv + 2],
            order=3, mode="nearest")
    return out


strands = 1.0 - np.abs(noise(0.85, 5.5))          # sharp crests = long locks
clumps = noise(2.4, 7.0)                           # gentle shaggy clumps
FUR = 0.50 * np.clip(strands, 0, 1.2) + 0.12 * clumps
# keep the Grinch face crisp and the base edge clean
fc = HOOD_C + unit((0.64, 0.0, 0.73)) * HOOD_R
dface = np.sqrt(((X - fc[0]) / 1.0) ** 2 + ((Y - fc[1]) / 1.25) ** 2 + ((Z - fc[2]) / 0.9) ** 2)
FUR *= np.clip((dface - 7.5) / 4.0, 0.15, 1.0) * np.clip((Z - 1.0) / 4.0, 0.0, 1.0)
del dface
green = green - FUR
del strands, clumps, base_green

# ---- steepled fingers under the chin (the Grinch "scheming" pose)
print("hands ...", flush=True)
CHEST_C = v(4, 0, 22)
hands = None
for s_ in (1, -1):
    palm_c = project(green, (21, s_ * 7.0, 18.5), CHEST_C, 0.6)
    palm = ellipsoid(palm_c, v(2.0, 2.6, 3.0), rot_x(s_ * 25))
    hands = palm if hands is None else np.minimum(hands, palm)
    for i in range(4):
        st = project(green, (21, s_ * 6.0, 19.0 + 1.15 * i), CHEST_C, 0.9)
        kn = project(green, (21, s_ * 3.3, 21.0 + 1.55 * i), CHEST_C, 1.15 + 0.15 * i)
        tip = project(green, (21, s_ * 0.55, 22.4 + 1.75 * i), CHEST_C, 1.0 + 0.2 * i)
        f = tube_path([st, kn, tip], 1.05, 0.8, n_per=7, k=0.35)
        f = smin(f, sphere(kn, 1.05), 0.3)  # knobbly knuckle
        hands = smin(hands, f, 0.25)

# ---- face (yellow) and its details
print("face ...", flush=True)
FACE_C, FACE_R = v(8.0, 0.0, 35.0), 12.5
face = sphere(FACE_C, FACE_R)

beak = smin(ellipsoid(v(21.9, 0, 32.4), v(6.2, 6.4, 2.5), rot_y(-6)),
            ellipsoid(v(20.7, 0, 30.1), v(4.6, 4.8, 1.8), rot_y(4)), 1.0)

eyes = None
for s in (1, -1):
    p, n = on_sphere(FACE_C, FACE_R - 0.5, (0.86, s * 0.40, 0.21))
    e = ellipsoid(p, v(1.4, 2.2, 2.7), frame(n))
    eyes = e if eyes is None else np.minimum(eyes, e)

# ---- the Grinch face on the hood (lidded yellow eyes, bushy brows, snout)
print("grinch face ...", flush=True)
heyes = pupils = brows = lids = None
for s in (1, -1):
    p, n = on_sphere(HOOD_C, HOOD_R - 0.2, (0.60, s * 0.38, 0.70))
    F = frame(n)
    t1, t2 = F[:, 1], F[:, 2]
    he = ellipsoid(p, v(1.6, 4.6, 3.3), F @ rot_x(s * -14))
    heyes = he if heyes is None else np.minimum(heyes, he)
    # heavy, flat upper lid sagging toward the nose: the Grinch scowl
    lid_n = unit(t2 + s * 0.42 * t1)
    lx, ly, lz = local(p - t2 * 0.15)
    below = -(lx * lid_n[0] + ly * lid_n[1] + lz * lid_n[2])
    ld = np.maximum(ellipsoid(p + n * 0.3, v(2.0, 5.1, 3.8), F @ rot_x(s * -14)), below)
    lids = ld if lids is None else np.minimum(lids, ld)
    # pupils tucked right under the lid, glancing sideways
    pp = p + n * 1.15 - t1 * s * 1.1 - t2 * 0.55
    pu = sphere(pp, 1.3)
    pupils = pu if pupils is None else np.minimum(pupils, pu)

    # thick bushy brow, low at the nose, flaring up and out with furry flicks
    a_, _ = on_sphere(HOOD_C, HOOD_R + 0.3, (0.64, s * 0.09, 0.77))
    m_, _ = on_sphere(HOOD_C, HOOD_R + 2.0, (0.50, s * 0.36, 0.79))
    b_, _ = on_sphere(HOOD_C, HOOD_R + 0.6, (0.28, s * 0.64, 0.72))
    br = tube(a_, m_, b_, 2.3, 1.6, n=18, k=0.5)
    for j, (dz, dy) in enumerate([(2.2, 1.2), (1.4, 2.4), (2.6, -0.2)]):
        root = b_ * 0.55 + m_ * 0.45
        flick_tip = root + v(-0.6, s * dy, dz) + n * 0.4
        br = smin(br, tube(root, (root + flick_tip) / 2 + v(0, 0, 0.3), flick_tip, 1.0, 0.35, n=10, k=0.3), 0.4)
    brows = br if brows is None else np.minimum(brows, br)

# furrowed bump between the brows
furrow_p, furrow_n = on_sphere(HOOD_C, HOOD_R + 0.2, (0.62, 0.0, 0.78))
furrow = ellipsoid(furrow_p, v(1.0, 1.3, 2.2), frame(furrow_n))

# snout bump with a small dark nose on the end
np_, nn = on_sphere(HOOD_C, HOOD_R + 1.3, (0.80, 0.0, 0.58))
snout = ellipsoid(np_ - nn * 0.9, v(2.2, 3.6, 2.6), frame(nn))
nose = ellipsoid(np_ + nn * 0.85, v(1.2, 1.7, 1.15), frame(nn))
for sy in (1, -1):
    nose = np.maximum(nose, -sphere(np_ + nn * 1.9 + v(0, sy * 0.7, -0.45), 0.4))
darkgreen = brows

# ---- Santa hat, slouched back and to the duck's left
print("hat ...", flush=True)
HN = unit((-0.30, 0.42, 0.86))
hat_base = HOOD_C + HN * 11.6
brim_R = float(np.sqrt(HOOD_R ** 2 - 11.6 ** 2))
trim = torus(hat_base, HN, brim_R + 0.6, 3.0)
p0 = hat_base + HN * 1.2
p1 = hat_base + HN * 12.5 + v(-1, 1, 0)
p2 = hat_base + v(-6.0, 15.0, -2.5)
hat = tube(p0, p1, p2, brim_R - 0.3, 2.0, n=36, k=1.2)
pompom = sphere(p2 + unit(p2 - p1) * 2.0, 4.4)
fluff = noise(1.7, 1.7)
trim = trim - 0.32 * fluff
pompom = pompom - 0.38 * fluff
del fluff

# ---- Jeep spare tire on the back
print("spare tire ...", flush=True)
TC = v(-23.0, 0.0, 16.0)
u = X - TC[0]  # along the axle (backward is negative)
rho = np.sqrt(Y ** 2 + (Z - TC[2]) ** 2)
theta = np.arctan2(Z - TC[2], Y)


def rounded_rect(px, py, cx, cy, hx, hy, rr):
    qx = np.abs(px - cx) - (hx - rr)
    qy = np.abs(py - cy) - (hy - rr)
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
    return out + np.minimum(np.maximum(qx, qy), 0) - rr


tire = rounded_rect(rho, u, 8.1, -0.2, 2.6, 3.4, 1.6)
# chunky off-road tread lugs, staggered across the width
phase = np.where(u < -0.2, 0.0, np.pi)
lug = (np.sin(16 * theta + phase) - 0.25) * rho / 16.0
tread = np.maximum(9.9 - rho, -lug)
tread = np.maximum(tread, np.abs(u + 0.2) - 3.2)
tire = np.maximum(tire, -tread)

rimw = rounded_rect(rho, u, 2.9, -0.8, 3.1, 2.4, 0.8)
# five lug nuts and a center cap on the outward (back) face
for i in range(5):
    a = 2 * np.pi * i / 5 + np.pi / 2
    c = v(TC[0] - 3.1, np.cos(a) * 3.3, TC[2] + np.sin(a) * 3.3)
    rimw = np.maximum(rimw, -sphere(c, 0.75))
rimw = smin(rimw, sphere(v(TC[0] - 2.8, 0, TC[2]), 1.5), 0.4)
del u, rho, theta, phase, lug, tread

# ---------------------------------------------------------------- colors
COLORS = {
    "green":     ("Lime green",  "#8DC63F"),
    "darkgreen": ("Dark green",  "#2F5D1E"),
    "yellow":    ("Yellow",      "#FFC72C"),
    "orange":    ("Orange",      "#FF6A13"),
    "black":     ("Black",       "#151515"),
    "red":       ("Red",         "#C8102E"),
    "white":     ("White",       "#F4F4F4"),
}

# priority order: earlier parts win where shapes overlap
PARTS = [
    ("beak", beak, "orange"),
    ("eyes", eyes, "black"),
    ("pupils", pupils, "black"),
    ("nose", nose, "black"),
    ("lids", lids, "green"),
    ("hood_eyes", heyes, "yellow"),
    ("brows", darkgreen, "darkgreen"),
    ("hands", hands, "green"),
    ("pompom", pompom, "white"),
    ("wheel", rimw, "white"),
    ("tire", tire, "black"),
    ("hat_trim", trim, "white"),
    ("costume", np.minimum.reduce([green, snout, furrow]), "green"),
    ("hat", hat, "red"),
    ("face", face, "yellow"),
]

print("resolving overlaps ...", flush=True)
floor = -Z  # everything is cut flat at z = 0
taken = None
region = {}
for name, d, col in PARTS:
    d = np.maximum(d, floor)
    r = d if taken is None else np.maximum(d, -taken)
    region[col] = r if col not in region else np.minimum(region[col], r)
    taken = d if taken is None else np.minimum(taken, d)
solid = taken
del X, Y, Z, floor


# ---------------------------------------------------------------- meshing
def mesh_field(field):
    f = np.pad(field, 1, constant_values=1.0)
    f[f == 0] = 1e-5  # no vertices exactly on grid points (avoids slivers)
    verts, faces, _, _ = marching_cubes(f, level=0.0, spacing=(H, H, H))
    verts += np.array([xs[0], ys[0], zs[0]]) - H
    # keep marching-cubes connectivity as-is: merging by position can pinch
    # thin fur strands into non-manifold edges
    m = trimesh.Trimesh(verts, faces, process=False)
    m.remove_unreferenced_vertices()
    if m.volume < 0:
        m.invert()
    return m


def to_manifold(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))


def from_manifold(M):
    mm = M.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)


# ---------------------------------------------------------------- bottom
MAGNET_D, MAGNET_H = 10.3, 3.2   # pocket for a 10 x 3 mm neodymium disc
BOTTOM_LINES = ["DUCK", "DUCK", "JEEP"]  # read top to bottom, beak up
TEXT_DEPTH, TEXT_H = 0.6, 2.8
MAG_X = -7.6
TEXT_X = (9.0, 4.5, 0.0)  # line centres along x, first line nearest the beak


def bottom_cutter():
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties

    fp = FontProperties(family="DejaVu Sans", weight="bold")
    cut = mf.Manifold.cylinder(MAGNET_H + 0.01, MAGNET_D / 2, MAGNET_D / 2, 96).translate((MAG_X, 0, -0.01))
    # Lines run across the belly (along y). Flip the duck over with the beak
    # pointing away from you and it reads DUCK / DUCK / JEEP. Seen from
    # below the world is mirrored, so text (u, v) maps to world (v, u).
    for line, xc in zip(BOTTOM_LINES, TEXT_X):
        tp = TextPath((0, 0), line, size=TEXT_H * 1.38, prop=fp)
        polys = [np.asarray(p, np.float64)[:, ::-1] for p in tp.to_polygons() if len(p) >= 3]
        cs = mf.CrossSection.even_odd(polys)
        b = cs.bounds()
        cs = cs.translate((xc - (b[0] + b[2]) / 2, -(b[1] + b[3]) / 2))
        cut = cut + mf.Manifold.extrude(cs, TEXT_DEPTH + 0.01).translate((0, 0, -0.01))
    return cut


def main():
    os.makedirs(os.path.join(OUT, "parts"), exist_ok=True)
    cutter = bottom_cutter()

    print("meshing single-color solid ...", flush=True)
    single = from_manifold(to_manifold(mesh_field(solid)) - cutter)
    single = max(single.split(only_watertight=False), key=lambda b: abs(b.volume))  # drop specks
    single.export(os.path.join(OUT, "grinch_jeep_duck_single.stl"))
    print(f"  single: {len(single.faces)} tris, watertight={single.is_watertight}, "
          f"bounds={np.round(single.bounds, 1).tolist()}", flush=True)

    meshes = {}
    for col in COLORS:
        print(f"meshing {col} ...", flush=True)
        m = mesh_field(region[col])
        if col == "green":
            m = from_manifold(to_manifold(m) - cutter)
        # drop marching-cubes specks smaller than 0.5 mm^3
        bits = [b for b in m.split(only_watertight=False) if abs(b.volume) > 1.0]
        m = trimesh.util.concatenate(bits)
        meshes[col] = m
        m.export(os.path.join(OUT, "parts", f"{col}.stl"))
        print(f"  {col}: {len(m.faces)} tris, {len(bits)} piece(s), vol={m.volume:.0f} mm^3", flush=True)

    write_3mf(os.path.join(OUT, "grinch_jeep_duck_multicolor.3mf"), meshes)

    print("done", flush=True)


def write_3mf(path, meshes):
    """One object made of colored parts. Colors use the 3MF materials
    extension (m:colorgroup) and are set on every triangle (pid/p1), which is
    what Bambu Studio and OrcaSlicer read from a 3MF made outside Bambu
    Studio: on import they offer to map each color to a filament."""
    cols = list(meshes)
    mats = "".join(f'<m:color color="{COLORS[c][1]}FF"/>' for c in cols)
    objs = []
    for i, c in enumerate(cols):
        m = meshes[c]
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{d}" pid="1" p1="{i}"/>' for a, b, d in m.faces)
        objs.append(
            f'<object id="{i + 2}" name="{escape(COLORS[c][0])}" type="model" pid="1" pindex="{i}">'
            f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
    comps = "".join(f'<component objectid="{i + 2}"/>' for i in range(len(cols)))
    asm_id = len(cols) + 2
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
        '<metadata name="Title">Grinch Jeep Duck</metadata>'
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


if __name__ == "__main__":
    main()
