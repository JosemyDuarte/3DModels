#!/usr/bin/env python3
"""Desk shelf C-clamp legs: writes stl/leg_left.stl and stl/leg_right.stl (no dependencies).

Two legs face each other; each board end slides into a C slot and registers
against a back stop on the straight (sawn) back edge.

Axes: X = along the board, Y = front-to-back (Y=0 is the back edge),
Z = up from the desk. Left and right are as seen from your chair; seen from
there, X runs right to left, so the right leg sits at X=0. Each leg is one side profile (X-Z) extruded along Y.
Print it lying on that profile: no supports.
"""
import math
import os

# ---- measurements (mm): fill these in -------------------------------------
BOARD_T_LEFT = 27.0     # calipers, at the left end where the clamp grips
BOARD_T_RIGHT = 27.0    # calipers, at the right end
BOARD_LEN = 600.0       # along the straight back edge
BOARD_DEPTH_MIN = 185.0 # narrowest end, back edge to front live edge
CLEAR_UNDER = 40.0      # desk to board underside; shelf top ~ keyboard's back edge height

# ---- fit and strength --------------------------------------------------------
SLOT_PLAY = 0.8   # added to thickness; rough-sawn oak needs more than 0.2
JAW_REACH = 35.0  # how far the clamp grips onto the board
POST = 12.0       # outer post thickness (end-grain side)
TOP_JAW = 7.0     # top lip thickness
FRAME = 10.0      # walls around the cable window
BACK_STOP = 5.0   # 0 disables the back stop
CORNER_R = 3.0
WINDOW_R = 6.0
CHAMFER = 2.0     # slot mouth
LEG_DEPTH = 150.0 # keep below BOARD_DEPTH_MIN
ARC_SEG = 12      # segments per quarter circle

W = POST + JAW_REACH


def arc(cx, cz, r, a0, a1):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / ARC_SEG)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / ARC_SEG))) for i in range(ARC_SEG + 1)]


def profile(t, slotted):
    """Outer loop CCW (x right, z up), hole loop CW, with the hole bridged to the
    outer left edge so the cap is one simple polygon. Both variants share every
    vertex except the slot, so the back stop joins the main body without seams."""
    s, H, r = t + SLOT_PLAY, CLEAR_UNDER, CORNER_R
    top = H + s + TOP_JAW
    right = [(W, H - CHAMFER)]
    if slotted:
        right += [(W - CHAMFER, H), (POST, H), (POST, H + s), (W - CHAMFER, H + s)]
    right += [(W, H + s + CHAMFER)]
    # cable window, CW, starting at the bridge point on its left edge
    x0, x1, z0, z1, wr = POST, W - FRAME, FRAME, H - FRAME, WINDOW_R
    hole = ([(x0, z0 + wr)] + arc(x0 + wr, z1 - wr, wr, 180, 90)[0:]
            + arc(x1 - wr, z1 - wr, wr, 90, 0) + arc(x1 - wr, z0 + wr, wr, 0, -90)
            + arc(x0 + wr, z0 + wr, wr, -90, -180))
    zb = z0 + wr
    outer = (arc(r, r, r, 180, 270) + arc(W - r, r, r, 270, 360) + right
             + arc(W - r, top - r, r, 0, 90) + arc(r, top - r, r, 90, 180))
    loop = outer + [(0.0, zb)] + hole  # bridge in: (0,zb) -> (x0,zb) ... around ... -> (x0,zb)
    loop += [(0.0, zb)]                # bridge out, then back to outer[0]
    return dedupe(loop)


def dedupe(pts):
    out = []
    for p in pts:
        p = (round(p[0], 6), round(p[1], 6))
        if not out or out[-1] != p:
            out.append(p)
    if out[0] == out[-1]:
        out.pop()
    return out


def earclip(pts):
    """Triangulate a simple CCW polygon (bridged holes allowed). Returns index triples."""
    idx = list(range(len(pts)))
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    tris = []
    while len(idx) > 3:
        for k in range(len(idx)):
            ia, ib, ic = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[ia], pts[ib], pts[ic]
            if cr(a, b, c) <= 1e-9:
                continue
            blocked = False
            for j in idx:
                p = pts[j]
                if p in (a, b, c):
                    continue
                if cr(a, b, p) >= -1e-9 and cr(b, c, p) >= -1e-9 and cr(c, a, p) >= -1e-9:
                    blocked = True
                    break
            if not blocked:
                tris.append((ia, ib, ic))
                idx.pop(k)
                break
        else:
            raise RuntimeError("earclip stuck")
    tris.append(tuple(idx))
    return tris


def _tri(out, a, b, c, want):
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    out.append((a, b, c) if sum(n[k] * want[k] for k in range(3)) >= 0 else (a, c, b))


def walls(out, loop, y0, y1, skip=()):
    P = lambda p, y: (p[0], y, p[1])
    for i, p in enumerate(loop):
        q = loop[(i + 1) % len(loop)]
        if (p, q) in skip or p == q:
            continue
        want = (q[1] - p[1], 0, -(q[0] - p[0]))  # right of travel = outward for a CCW loop
        _tri(out, P(p, y0), P(q, y0), P(q, y1), want)
        _tri(out, P(p, y0), P(q, y1), P(p, y1), want)


def cap(out, loop, y, normal_y):
    for i, j, k in earclip(loop):
        a, b, c = (loop[n] for n in (i, j, k))
        _tri(out, (a[0], y, a[1]), (b[0], y, b[1]), (c[0], y, c[1]), (0, normal_y, 0))


def bridge_edges(loop):
    """The two bridge edges run both ways and cancel; no walls on them."""
    e = {(loop[i], loop[(i + 1) % len(loop)]) for i in range(len(loop))}
    return {x for x in e if (x[1], x[0]) in e}


def leg(t):
    tris = []
    main = profile(t, slotted=True)
    walls(tris, main, BACK_STOP, LEG_DEPTH, bridge_edges(main))
    cap(tris, main, LEG_DEPTH, 1)
    if BACK_STOP > 0:
        full = profile(t, slotted=False)
        walls(tris, full, 0, BACK_STOP, bridge_edges(full))
        cap(tris, full, 0, -1)
        s, H = t + SLOT_PLAY, CLEAR_UNDER
        stop_face = [(W, H - CHAMFER), (W, H + s + CHAMFER), (W - CHAMFER, H + s),
                     (POST, H + s), (POST, H), (W - CHAMFER, H)]
        cap(tris, stop_face, BACK_STOP, 1)  # exposed stop face inside the slot
    else:
        cap(tris, main, 0, -1)
    return tris


def mirror_x(tris):
    return [tuple((-p[0], p[1], p[2]) for p in (a, c, b)) for a, b, c in tris]


def write_stl(path, tris, name="desk_shelf_leg"):
    with open(path, "w") as f:
        f.write(f"solid {name}\n")
        for a, b, c in tris:
            u = [b[k] - a[k] for k in range(3)]
            v = [c[k] - a[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            L = math.sqrt(sum(x * x for x in n)) or 1
            f.write(f"  facet normal {n[0]/L:.6f} {n[1]/L:.6f} {n[2]/L:.6f}\n    outer loop\n")
            for p in (a, b, c):
                f.write(f"      vertex {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            f.write("    endloop\n  endfacet\n")
        f.write(f"endsolid {name}\n")


def check_mesh(tris):
    """Watertight (every edge used once each way) and outward (positive volume)."""
    from collections import Counter
    edges = Counter((t[k], t[(k + 1) % 3]) for t in tris for k in range(3))
    closed = all(c == 1 and edges.get((e[1], e[0])) == 1 for e, c in edges.items())
    vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
              + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in tris) / 6
    return closed, vol


def legs():
    """(left, right) as seen from the chair. The right leg's slot opens toward +X."""
    return mirror_x(leg(BOARD_T_LEFT)), leg(BOARD_T_RIGHT)


if __name__ == "__main__":
    assert LEG_DEPTH < BOARD_DEPTH_MIN, "leg deeper than the board"
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs("stl", exist_ok=True)
    for name, tris in zip(("leg_left", "leg_right"), legs()):
        closed, vol = check_mesh(tris)
        assert closed and vol > 0, f"{name}: watertight={closed} volume={vol}"
        write_stl(f"stl/{name}.stl", tris, name)
        print(f"{name}: {len(tris)} triangles, watertight, {vol/1000:.1f} cm3 "
              f"(~{vol/1000*1.27:.0f} g PETG if solid)")
    print(f"leg {W:.0f} x {LEG_DEPTH:.0f} mm footprint, "
          f"{CLEAR_UNDER + BOARD_T_LEFT + SLOT_PLAY + TOP_JAW:.1f} mm tall; "
          f"shelf top {CLEAR_UNDER + BOARD_T_LEFT:.0f} mm above the desk")
