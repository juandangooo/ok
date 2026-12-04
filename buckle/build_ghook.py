"""
G-hook + catch plate for 1 inch (25.4 mm) webbing - the no-flex alternative
to the side-release buckle. Nothing bends, nothing has to snap.

  ghook.stl   on the TOP strap. Ladder-lock end (strap threads, no sewing) and a
              J-hook. Printed ON ITS SIDE so the hook's profile lies in the print
              plane: the load runs along the layers, the strong direction.
  catch.stl   on the BOTTOM strap. Ladder-lock end plus a window with a raised
              catch bar. Printed UPSIDE DOWN so the raised bar sits on the bed
              (no bridging, no supports).

Hook it on: drop the hook into the window, slide its tip under the catch bar,
pull the strap tight. While the strap is under tension the hook bears on the bar;
when slack, the tucked tip stops it lifting off. To open: push the hook toward the
catch plate 3 mm and lift.

Coordinates (as used, lying on the bag): y along the strap (hook points +y),
z up from the bag, x across the strap.

Run:  python3 build_ghook.py
"""
import io
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = 48

WEB = 25.4                 # 1 inch webbing
SLOT_X = WEB / 2 + 0.5     # slot half-width (1 mm wider than the strap)
T = 4.0                    # plate thickness
HOOK_W = 33.0              # hook / G-hook width (x)
WIN_CLR = 0.6              # catch window clearance around the hook (x, each side)
SIDE = 3.0                 # catch plate frame sides
CATCH_Y0 = 7.0             # catch plate top end, in G-hook y coordinates (engaged)

# G-hook profile in (y, z): plate, 45-degree ramp, neck over the bar, drop, tip under the bar
HOOK_PROFILE = [(-16.5, 0.0), (0.0, 0.0), (4.0, 4.4), (11.8, 4.4), (11.8, 1.6), (9.3, 1.6),
                (9.3, 0.4), (14.8, 0.4), (14.8, 7.9), (3.5, 7.9), (-0.5, 4.0), (-16.5, 4.0)]
# ladder-lock along y (relative to the end that faces the other part, running away from it)
LADDER = dict(front=3.0, slot=3.5, bar=4.0, end=2.5)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def ladder_y(y_front, direction):
    """y ranges of slot 1, centre bar, slot 2 for a ladder-lock starting at y_front."""
    f, s, b = LADDER["front"], LADDER["slot"], LADDER["bar"]
    def span(a, c):
        p, q = y_front + direction * a, y_front + direction * c
        return min(p, q), max(p, q)
    return span(f, f + s), span(f + s, f + s + b), span(f + s + b, f + 2 * s + b)


def make_ghook():
    """Returned in USE orientation (lying on the bag)."""
    prof = CrossSection([HOOK_PROFILE])
    # extrude the (y, z) profile along x: CrossSection(a=y, b=z) extruded along c -> (y, z, x)
    solid = prof.extrude(HOOK_W).translate([0, 0, -HOOK_W / 2])
    # (y, z, x) -> (x, y, z)
    solid = solid.rotate([0, 0, 0]).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    s1, bar, s2 = ladder_y(0.0, -1)
    for sy in (s1, s2):
        solid = solid - box(-SLOT_X, SLOT_X, sy[0], sy[1], -1, T + 1)
    # grip ridges on the centre bar's top (part of the profile when printed on its side)
    for k in range(3):
        yc = bar[0] + (k + 0.5) * (bar[1] - bar[0]) / 3
        r = CrossSection([[(yc - 0.6, T - 0.05), (yc + 0.6, T - 0.05), (yc, T + 0.55)]]) \
            .extrude(2 * SLOT_X).translate([0, 0, -SLOT_X]) \
            .transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
        solid = solid + r
    return solid


def make_catch():
    """Returned in USE orientation. Catch bar raised to z = 2..4 so the hook tip fits under it."""
    wx = HOOK_W / 2 + WIN_CLR           # window half-width
    ox = wx + SIDE                      # outer half-width
    y0 = CATCH_Y0
    bar_y1, win_y1 = y0 + 4.5, y0 + 12.5
    length = 12.5 + LADDER["front"] + 2 * LADDER["slot"] + LADDER["bar"] + LADDER["end"]
    body = box(-ox, ox, y0, y0 + length, 0, T)
    body = body - box(-wx, wx, y0 - 1, bar_y1, -1, 2.0)              # raise the catch bar to z = 2..4
    body = body - box(-wx, wx, bar_y1, win_y1, -1, T + 1)            # window
    s1, _, s2 = ladder_y(win_y1, +1)
    for sy in (s1, s2):
        body = body - box(-SLOT_X, SLOT_X, sy[0], sy[1], -1, T + 1)
    return body


def to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)


def check(name, m):
    t = to_trimesh(m)
    assert t.is_watertight and t.is_winding_consistent and t.volume > 0, name
    assert len(m.decompose()) == 1, name
    buf = io.BytesIO(); t.export(buf, file_type="stl"); buf.seek(0)
    assert trimesh.load(buf, file_type="stl").is_watertight, f"{name}: float32"
    assert abs(t.bounds[0][2]) < 1e-9, name
    return t


def hits(a, b):
    return (a ^ b).volume() > 1e-3


def lay_on_bed(m):
    b = m.bounding_box()
    return m.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


def main():
    hook, catch = make_ghook(), make_catch()
    log = []
    # engaged (as used): no collision
    assert not hits(hook, catch), "engaged parts collide"
    # strap pulls the hook back (-y): the drop bears on the catch bar within 0.5 mm
    pull = next((d for d in np.arange(0.05, 3, 0.05) if hits(hook.translate([0, -d, 0]), catch)), None)
    assert pull is not None and pull <= 0.5, pull
    # slack: lifting the hook straight up is blocked by the tucked tip within 0.5 mm
    lift = next((d for d in np.arange(0.05, 3, 0.05) if hits(hook.translate([0, 0, d]), catch)), None)
    assert lift is not None and lift <= 0.5, lift
    # opening path exists: push 3 mm toward the catch plate, then lift clear - no collision
    for d in np.arange(0.05, 3.01, 0.05):
        assert not hits(hook.translate([0, d, 0]), catch), ("push", d)
    for d in np.arange(0.05, 12, 0.1):
        assert not hits(hook.translate([0, 3.0, d]), catch), ("lift", d)
    log.append(f"hooked on: tension seats it within {pull:.2f} mm, slack it can't lift off "
               f"(blocked within {lift:.2f} mm), opens by pushing 3 mm then lifting")

    # strength: hook drop as a short cantilever, 150 N strap pull (a hard yank)
    F, lever = 150.0, 3.0
    sec = HOOK_W * 3.0 ** 2 / 6
    stress = F * lever / sec
    log.append(f"hook at a 150 N yank: ~{stress:.0f} MPa bending in the drop, along the layers "
               f"(PLA ~50 MPa, PETG ~45 MPa) -> about {50/stress:.0f}x margin")

    # print orientations: hook on its side (profile on the bed), catch upside down
    hook_print = lay_on_bed(hook.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]))
    catch_print = lay_on_bed(catch.mirror([0, 0, 1]))
    th, tc = check("ghook", hook_print), check("catch", catch_print)
    # catch printed upside down: every layer sits on the one below (no overhangs)
    prev = None
    for z in np.arange(0.1, tc.bounds[1][2], 0.2):
        cs = catch_print.slice(z)
        if prev is not None:
            assert (cs - prev.offset(0.05)).area() < 1e-3, ("overhang in catch", z)
        prev = cs
    log.append(f"ghook printed on its side {np.round(th.extents, 1).tolist()} mm, "
               f"catch upside down {np.round(tc.extents, 1).tolist()} mm: no supports, no overhangs on the catch")
    th.export(os.path.join(HERE, "1inch_ghook.stl"))
    tc.export(os.path.join(HERE, "1inch_catch.stl"))
    to_trimesh(hook).export(os.path.join(HERE, "preview", "ghook_engaged_hook.stl"))
    to_trimesh(catch).export(os.path.join(HERE, "preview", "ghook_engaged_catch.stl"))
    print("\n".join(log))


if __name__ == "__main__":
    main()
