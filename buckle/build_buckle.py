"""
Side-release buckle (male + female) for backpack webbing, printed flat.

Both ends are ladder-lock adjusters (two slots + a ridged centre bar), so the
strap threads through with no sewing - like the original GOT BAG buckle.

Mechanism, standard side-release:
  * the male has a centre guide prong and two spring arms; each arm has a
    tooth with an entry ramp and a square catch face;
  * the female is a sleeve with a window in each side wall;
  * push together: the female's walls ride up the ramps and bend the arms in,
    the teeth reach the windows and spring out - click. Squeeze the two teeth
    through the windows to release.
  * the arms flex in the print plane (along the layers), the strong direction.

Sizes: 25 mm and 20 mm webbing.  Run:  python3 build_buckle.py
"""
import io
import json
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = 48

# ---------------------------------------------------------------- parameters
T_MALE = 4.0          # male thickness (z)
FLOOR = 1.6           # female bottom and top plates
CAV_Z = T_MALE + 0.4  # female cavity height (0.2 clearance top and bottom)
WALL = 2.0            # female side walls
SIDE_CLR = 0.25       # male arms <-> female inner wall
L = 28.0              # prong length
ARM_T = 2.0           # spring arm width (bending direction)
TOOTH = 1.8           # tooth height beyond the arm
CATCH_FROM_TIP = 7.0  # catch face distance from the arm tip
MOUTH_GAP = 0.3       # male head <-> female mouth when latched
WIN_CLR = 0.3         # window clearance around the tooth (y)
ADJ_T = 4.0           # adjuster (ladder-lock) thickness
SLOT_L = 3.5          # ladder-lock slot length (y)
BAR_L = 4.0           # ridged centre bar
FRONT_BAR = 3.0
END_BAR = 2.5
SLOT_EXTRA = 1.0      # slot width = webbing + 1.0
FRAME = 3.25          # frame sides beside the slots
PLA_SAFE = 0.015      # bending strain we allow (PETG tolerates ~2x)


def rect(x0, x1, y0, y1):
    return CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])


def ex(cs, z0, z1):
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def rounded(cs, r=1.0):
    return cs.offset(-r, circular_segments=SEG).offset(r, circular_segments=SEG)


class Size:
    def __init__(self, webbing):
        self.W = webbing
        self.Wo = webbing / 2 + SLOT_EXTRA / 2 + FRAME   # outer half-width
        self.Ci = self.Wo - WALL                            # female cavity half-width
        self.Ho = self.Ci - SIDE_CLR                        # male arm outer edge
        self.defl = TOOTH + SIDE_CLR                        # arm bend needed to pass the wall
        self.cw = min(6.0, self.Ho - ARM_T - self.defl - 1.2)   # centre prong half-width
        self.yc = L - CATCH_FROM_TIP                        # tooth catch face (y)
        self.cav_end = L + 0.8
        self.adj_len = FRONT_BAR + SLOT_L + BAR_L + SLOT_L + END_BAR


def adjuster_2d(s, y_front, direction):
    """Ladder-lock in 2D, starting at y_front and running in `direction` (-1/+1).
    Returns (outline, slots, centre-bar y-range)."""
    def span(a, b):
        y0, y1 = y_front + direction * a, y_front + direction * b
        return min(y0, y1), max(y0, y1)
    outline = rect(-s.Wo, s.Wo, *span(0, s.adj_len))
    sx = s.W / 2 + SLOT_EXTRA / 2
    s1 = rect(-sx, sx, *span(FRONT_BAR, FRONT_BAR + SLOT_L))
    s2 = rect(-sx, sx, *span(FRONT_BAR + SLOT_L + BAR_L, FRONT_BAR + 2 * SLOT_L + BAR_L))
    bar = span(FRONT_BAR + SLOT_L, FRONT_BAR + SLOT_L + BAR_L)
    return outline, s1 + s2, bar


def ridges(s, bar, z0):
    """Three grip ridges across the centre bar (45-degree flanks, print upward)."""
    sx = s.W / 2 + SLOT_EXTRA / 2
    out = None
    y0, y1 = bar
    for k in range(3):
        yc = y0 + (k + 0.5) * (y1 - y0) / 3
        prof = CrossSection([[(yc - 0.6, 0), (yc + 0.6, 0), (yc, 0.6)]])   # in (y, z)
        r = prof.extrude(2 * sx).rotate([90, 0, 90]).translate([-sx, 0, z0])
        out = r if out is None else out + r
    return out


def arm_2d(s, side, bend=0.0):
    """One spring arm with its tooth (side = +1 right / -1 left). bend > 0 rotates
    it toward the centre about its root by the angle that moves the catch face
    in by `bend` (a rigid-rotation stand-in for the bent arm)."""
    x_in, x_out = s.Ho - ARM_T, s.Ho
    arm = rect(x_in, x_out, -0.5, L - 0.6)
    tip = CrossSection([[(x_in, L - 0.6), (x_out, L - 0.6), (x_out - 0.6, L), (x_in, L)]])
    tooth = CrossSection([[(x_out - 0.3, s.yc), (x_out + TOOTH, s.yc), (x_out + TOOTH, s.yc + 2.5),
                           (x_out - 0.3, L - 0.5)]])
    a = arm + tip + tooth
    if bend:
        ang = np.degrees(np.arctan(bend / s.yc))
        a = a.translate([-x_in, 0]).rotate(ang).translate([x_in, 0])   # CCW = inward for the right arm
    if side < 0:
        a = a.mirror([1, 0])
    return a


def make_male(s, bend=0.0, with_ridges=True):
    outline, slots, bar = adjuster_2d(s, 0.0, -1)
    head = rounded(outline, 1.0) - slots
    prong = rounded(rect(-s.cw, s.cw, -0.5, L - 1.0), 0.8)
    body = ex(head + prong, 0, T_MALE) + ex(arm_2d(s, 1, bend) + arm_2d(s, -1, bend), 0, T_MALE)
    return body + ridges(s, bar, T_MALE - 0.05) if with_ridges else body


def make_female(s, with_ridges=True):
    y0 = MOUTH_GAP
    body_end = s.cav_end + WALL
    top = FLOOR + CAV_Z
    outer = rounded(rect(-s.Wo, s.Wo, y0, body_end), 1.0)
    cavity = rect(-s.Ci, s.Ci, y0 - 1, s.cav_end)
    win_y0, win_y1 = s.yc - WIN_CLR, L - 0.5 + WIN_CLR
    windows = rect(-s.Wo - 1, -s.Ci + 0.01, win_y0, win_y1) + rect(s.Ci - 0.01, s.Wo + 1, win_y0, win_y1)
    top_slot = rounded(rect(-5.0, 5.0, 3.0, s.cav_end - 2.5), 0.8)
    # one solid block, then cut: no stacked slabs with flush side faces
    block = ex(outer, 0, top + FLOOR)
    block = block - ex(cavity + windows, FLOOR, top) - ex(top_slot, top - 0.5, top + FLOOR + 1)
    # mouth lead-in: 45-degree chamfer on the inner edges at the entrance
    lead = Manifold.batch_hull([ex(rect(-s.Ci - 0.6, s.Ci + 0.6, y0 - 1, y0), FLOOR - 0.6, top + 0.6),
                                ex(rect(-s.Ci, s.Ci, y0 + 0.6, y0 + 0.61), FLOOR, top)])
    a_out, a_slots, bar = adjuster_2d(s, body_end - 0.01, +1)
    adj = ex(rounded(a_out, 1.0) - a_slots, 0, ADJ_T)
    body = (block + adj) - lead
    return body + ridges(s, bar, ADJ_T - 0.05) if with_ridges else body


# -------------------------------------------------------------------- checks
def to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)


def solid_ok(name, m):
    t = to_trimesh(m)
    assert t.is_watertight and t.is_winding_consistent and t.volume > 0, name
    assert len(m.decompose()) == 1, (name, len(m.decompose()))
    buf = io.BytesIO(); t.export(buf, file_type="stl"); buf.seek(0)
    r = trimesh.load(buf, file_type="stl")
    assert r.is_watertight and abs(r.volume - m.volume()) < 1e-2, f"{name}: breaks at float32"
    assert abs(t.bounds[0][2]) < 1e-9, name
    return t


def hits(a, b):
    return (a ^ b).volume() > 1e-3


def min_feature_loss(cs, r):
    a = cs.area()
    return 0.0 if a == 0 else 1 - cs.offset(-r, circular_segments=SEG).offset(r, circular_segments=SEG).area() / a


def build(webbing):
    s = Size(webbing)
    log = []
    male, female = make_male(s), make_female(s)
    tm, tf = solid_ok("male", male), solid_ok("female", female)
    log.append(f"male {np.round(tm.extents, 1).tolist()} mm, female {np.round(tf.extents, 1).tolist()} mm, "
               f"both watertight, one body, flat on the bed, survive float32")

    # thin features in every layer of both parts
    # (the grip ridges on the adjuster bars are surface texture and are left out)
    for name, m, ztop in (("male", make_male(s, with_ridges=False), T_MALE),
                          ("female", make_female(s, with_ridges=False), FLOOR + CAV_Z + FLOOR)):
        for z in np.arange(0.1, ztop - 0.1, 0.2):
            cs = m.slice(z)
            assert min_feature_loss(cs, 0.4) < 0.02, (name, z)
    log.append("no feature thinner than 0.8 mm in any layer of the buckle bodies")

    seat = lambda m, dy=0.0, dz=FLOOR + 0.2: m.translate([0, dy, dz])
    # 1. latched: male seated (arms relaxed) does not collide
    assert not hits(seat(male), female), "latched buckle collides"
    # 2. snapping in: with arms bent in by tooth+clearance the male slides all the way home
    bent = make_male(s, bend=s.defl + 0.05)
    for dy in np.arange(-L - 3, 0.01, 0.25):
        assert not hits(seat(bent, dy), female), ("insertion blocked", dy)
    # 3. ...and they MUST bend: relaxed teeth hit the walls on the way in -> it clicks
    assert any(hits(seat(male, dy), female) for dy in np.arange(-6, -0.5, 0.25)), "teeth never engage"
    # 4. locked: pulling the latched male out is blocked within 0.5 mm
    play = next((d for d in np.arange(0.05, 3, 0.05) if hits(seat(male, -d), female)), None)
    assert play is not None and play <= 0.5, play
    # 5. release: squeezed, it slides straight out (same path as 2)
    # 6. bent arms clear the centre prong
    for side in (1, -1):
        a = ex(arm_2d(s, side, s.defl + 0.05), 0, T_MALE)
        p = ex(rect(-s.cw, s.cw, 0.5, L - 1.0), 0, T_MALE)
        assert not hits(a, p), "bent arm hits the centre prong"
    log.append(f"snap: bent arms slide home, relaxed teeth block the way in (it must click), "
               f"latched male pulls out at most {play:.2f} mm before the teeth catch; "
               f"squeezed it releases straight out")

    # arm strain (cantilever, load at the tooth)
    a_len = s.yc + 1.25
    strain = 3 * s.defl * ARM_T / (2 * a_len ** 2)
    assert strain < PLA_SAFE, strain
    log.append(f"spring arms: bending strain {strain*100:.2f} % per click "
               f"(PLA ok below ~1.5 %, PETG ~3 %)")

    # webbing fits: slots >= webbing + 1 mm, long enough for a doubled strap
    assert SLOT_L >= 3.0
    log.append(f"webbing slots {webbing + SLOT_EXTRA:.1f} x {SLOT_L} mm on both ends "
               f"(for {webbing} mm strap, up to ~1.5 mm thick, doubled)")

    # female bridges: longest unsupported span over the cavity
    span = s.Ci - 5.0
    assert span < 12
    log.append(f"female prints without supports: longest bridge {span:.1f} mm (cavity roof), "
               f"{(L - 0.5 + WIN_CLR) - (s.yc - WIN_CLR):.1f} mm (window tops)")

    out = os.path.join(HERE, f"{webbing}mm")
    os.makedirs(out, exist_ok=True)
    tm.export(os.path.join(out, f"buckle_{webbing}mm_male.stl"))
    tf.export(os.path.join(out, f"buckle_{webbing}mm_female.stl"))
    to_trimesh(seat(male) + female).export(os.path.join(out, f"preview_latched_{webbing}mm.stl"))
    return s, male, female, log


def main():
    report = {}
    for w in (25, 20):
        _, _, _, log = build(w)
        report[f"{w}mm"] = log
        print(f"--- {w} mm webbing")
        print("\n".join(log))
    with open(os.path.join(HERE, "report.json"), "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
