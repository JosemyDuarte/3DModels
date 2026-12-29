#!/usr/bin/env python3
"""Radiator shelf bracket: generates bracket.stl and preview.svg (no dependencies).

The part is one side profile (Y = wall -> room, Z = up) extruded WIDTH along X.
Print it lying on that profile: every face is either flat on the bed or vertical,
so it needs no supports.

Origin: Y=0 is the back face of the radiator, Z=0 is the top of the radiator.
Profile: a single shelf platform carried by two posts. Each post has a foot that
rests on the radiator top edge and a leg that drops past it to locate the part.
45° braces join feet, posts and platform; the space under the platform is open.
"""
import math

NAME = "bracket"  # output file stem; render.py reads NAME.stl

# ---- measurements (mm) -------------------------------------------------------
RAD_DEPTH = 80.0     # radiator back face -> front face (photo 4: ~23 -> ~103 mm)
WALL_GAP = 23.0      # wall -> radiator back face
SHELF_DEPTH = 100.0  # shelf front-to-back (photo 3)

# ---- design parameters (mm) --------------------------------------------------
WIDTH = 20.0         # bracket width along the radiator (= print height)
CLEAR = 1.0          # clearance each side of the radiator
T_LEG = 4.0          # rear leg thickness
T_FRONT = 5.0        # front leg + holder thickness (the holder takes the push)
T_PLAT = 5.0         # shelf platform thickness
AIR_GAP = 14.0       # radiator top -> underside of platform
FOOT = 7.0           # how far each foot reaches over the radiator top
FOOT_H = 3.0         # foot thickness
GUSSET = 5.0         # size of the brace where each post meets the platform
REAR_LEG = 15.0      # rear leg depth below radiator top (drops into the wall gap)
FRONT_LEG = 10.0     # front leg depth below radiator top
LIP = 20.0           # front holder height above the platform
WALL_CLEAR = 3.0     # platform stops this far from the wall

# ---- derived geometry -------------------------------------------------------
y_wall = -WALL_GAP
y_rear_in = -CLEAR
y_rear_out = y_rear_in - T_LEG
y_front_in = RAD_DEPTH + CLEAR
y_front_out = y_front_in + T_FRONT
y_plat_back = y_wall + WALL_CLEAR
LIP_T = T_FRONT                   # holder thickness (used by render.py)

z_plat_bot = AIR_GAP
z_plat_top = z_plat_bot + T_PLAT
z_lip_top = z_plat_top + LIP
z_brace = FOOT_H + (FOOT - CLEAR)  # where the 45° foot brace meets the post

# One closed outline, counter-clockwise. Walk: rear leg -> rear foot -> under the
# platform -> front foot -> front leg -> holder -> platform top -> rear overhang.
PROFILE = [
    (y_rear_out, -REAR_LEG),
    (y_rear_in, -REAR_LEG),
    (y_rear_in, 0),                              # inner face of rear leg
    (FOOT - CLEAR, 0),                           # rear foot sits on radiator
    (FOOT - CLEAR, FOOT_H),
    (y_rear_in, z_brace),                        # 45° brace back to the post
    (y_rear_in + GUSSET, z_plat_bot),            # gusset under the platform
    (y_front_in - GUSSET, z_plat_bot),
    (y_front_in, z_brace),
    (RAD_DEPTH - FOOT + CLEAR, FOOT_H),
    (RAD_DEPTH - FOOT + CLEAR, 0),               # front foot sits on radiator
    (y_front_in, 0),
    (y_front_in, -FRONT_LEG),
    (y_front_out, -FRONT_LEG),
    (y_front_out, z_lip_top),                    # outer face: leg, post and holder in one bar
    (y_front_in, z_lip_top),
    (y_front_in, z_plat_top),                    # holder inner face: the shelf rests against it
    (y_plat_back, z_plat_top),
    (y_plat_back, z_plat_bot),
    (y_rear_out, z_plat_bot),
]

shelf_room = y_front_in - y_wall  # wall -> holder inner face
assert shelf_room >= SHELF_DEPTH, f"shelf ({SHELF_DEPTH}) doesn't fit ({shelf_room:.1f})"
assert z_brace < z_plat_bot, "foot brace runs into the platform"


# ---- geometry helpers --------------------------------------------------------
def signed_area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def triangulate(poly):
    """Ear clipping for a simple counter-clockwise polygon -> index triples."""
    idx = list(range(len(poly)))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def is_ear(i0, i1, i2):
        a, b, c = poly[i0], poly[i1], poly[i2]
        if cross(a, b, c) <= 1e-9:
            return False  # reflex or degenerate corner
        for j in idx:
            p = poly[j]
            if j in (i0, i1, i2) or p in (a, b, c):
                continue  # bridge duplicates of a corner don't block the ear
            if cross(a, b, p) >= -1e-9 and cross(b, c, p) >= -1e-9 and cross(c, a, p) >= -1e-9:
                return False
        return True

    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if is_ear(i0, i1, i2):
                tris.append((i0, i1, i2))
                idx.pop(k)
                break
        else:
            raise ValueError("profile is not a simple polygon")
    tris.append(tuple(idx))
    return tris


def _crosses(p, q, a, b):
    """Proper intersection of segments pq and ab (shared endpoints don't count)."""
    if {p, q} & {a, b}:
        return False
    d = lambda o, u, v: (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])
    return d(p, q, a) * d(p, q, b) < 0 and d(a, b, p) * d(a, b, q) < 0


def bridge(outer, hole):
    """Join a clockwise hole into a counter-clockwise outline with a zero-width cut."""
    loops = [outer, hole]
    edges = [(l[i], l[(i + 1) % len(l)]) for l in loops for i in range(len(l))]
    best = min(((math.dist(o, h), i, j) for i, o in enumerate(outer) for j, h in enumerate(hole)
                if not any(_crosses(o, h, a, b) for a, b in edges)))
    _, i, j = best
    return outer[:i + 1] + hole[j:] + hole[:j + 1] + outer[i:]


def _on_segment(p, a, b):
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    inside = min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    return abs(cross) < 1e-9 and inside and p not in (a, b)


def _with_points(loop, pts):
    """Insert points that lie on the loop's edges, so walls and caps share vertices."""
    out = []
    for i, a in enumerate(loop):
        b = loop[(i + 1) % len(loop)]
        out.append(a)
        out += sorted((p for p in pts if _on_segment(p, a, b)), key=lambda p: math.dist(a, p))
    return out


def _quad(tris, pts, normal):
    """Two triangles for a planar quad, wound so they face along `normal`."""
    a, b, c, d = pts
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(n[k] * normal[k] for k in range(3)) < 0:
        a, b, c, d = d, c, b, a
    tris += [(a, b, c), (a, c, d)]


def build_mesh(poly=PROFILE, width=WIDTH, holes=(), slots=()):
    """Extrude a counter-clockwise outline with clockwise holes along X.

    slots: (y0, y1, z0, z1, x0, x1) boxes cut straight through a horizontal part of
    the profile (z0 and z1 must lie on its bottom and top edges), e.g. a screw hole.
    """
    assert signed_area(poly) > 0, "profile must be counter-clockwise"
    assert all(signed_area(h) < 0 for h in holes), "holes must be clockwise"
    corners = [(y, z) for y0, y1, z0, z1, _, _ in slots for y in (y0, y1) for z in (z0, z1)]
    poly = _with_points(poly, corners)
    for y0, y1, z0, z1, _, _ in slots:
        for c in ((y0, z0), (y1, z0), (y0, z1), (y1, z1)):
            assert c in poly, f"slot corner {c} is not on the profile outline"
    cap = poly
    for h in holes:
        cap = bridge(cap, h)
    tris = []
    for a, b, c in triangulate(cap):
        A, B, C = cap[a], cap[b], cap[c]
        tris.append(((width, *A), (width, *B), (width, *C)))  # +X cap
        tris.append(((0.0, *A), (0.0, *C), (0.0, *B)))        # -X cap

    xs = sorted({0.0, width, *(x for s in slots for x in s[4:])})

    def cut_away(a, b, xa, xb):
        """True if this piece of outer wall is where a slot breaks through."""
        return any(a[1] == b[1] in (z0, z1) and y0 <= min(a[0], b[0]) and max(a[0], b[0]) <= y1
                   and x0 <= xa and xb <= x1 for y0, y1, z0, z1, x0, x1 in slots)

    for loop in (poly, *holes):
        for i in range(len(loop)):
            (ya, za), (yb, zb) = a, b = loop[i], loop[(i + 1) % len(loop)]
            for xa, xb in zip(xs, xs[1:]):
                if not cut_away(a, b, xa, xb):
                    tris.append(((xa, ya, za), (xa, yb, zb), (xb, yb, zb)))
                    tris.append(((xa, ya, za), (xb, yb, zb), (xb, ya, za)))
    for y0, y1, z0, z1, x0, x1 in slots:
        _quad(tris, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, 1, 0))
        _quad(tris, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, -1, 0))
        _quad(tris, [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (1, 0, 0))
        _quad(tris, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (-1, 0, 0))
    return tris


def write_stl(path, tris):
    with open(path, "w") as f:
        f.write("solid radiator_shelf_bracket\n")
        for a, b, c in tris:
            u = [b[k] - a[k] for k in range(3)]
            v = [c[k] - a[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            L = math.sqrt(sum(x * x for x in n)) or 1
            f.write(f"  facet normal {n[0]/L:.6f} {n[1]/L:.6f} {n[2]/L:.6f}\n    outer loop\n")
            for p in (a, b, c):
                f.write(f"      vertex {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            f.write("    endloop\n  endfacet\n")
        f.write("endsolid radiator_shelf_bracket\n")


def check_mesh(tris):
    """Watertight (every edge used once each way) and outward (positive volume)."""
    from collections import Counter
    edges = Counter((t[k], t[(k + 1) % 3]) for t in tris for k in range(3))
    closed = all(c == 1 and edges.get((e[1], e[0])) == 1 for e, c in edges.items())
    vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
              + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in tris) / 6
    return closed, vol


# ---- rough strength check ----------------------------------------------------
def stress_report(load_n=25.0, push_n=15.0):
    """Beam estimates (MPa). load_n: shelf weight per bracket. push_n: sideways push at holder top."""
    S_plat = WIDTH * T_PLAT ** 2 / 6
    span = (y_front_in - GUSSET) - (y_rear_in + GUSSET)
    plat = (load_n * span / 4) / S_plat          # worst case: whole load at mid-span
    S_hold = WIDTH * T_FRONT ** 2 / 6
    hold = (push_n * LIP) / S_hold
    return span, plat, hold


def write_svg(path):
    S = 4
    ymin, ymax = y_wall - 15, y_front_out + 25
    zmin, zmax = -REAR_LEG - 30, z_lip_top + 30
    W, H = (ymax - ymin) * S, (zmax - zmin) * S
    P = lambda y, z: ((y - ymin) * S, (zmax - z) * S)

    def rect(y0, y1, z0, z1, style):
        x, yy = P(y0, z1)
        return f'<rect x="{x:.1f}" y="{yy:.1f}" width="{(y1-y0)*S:.1f}" height="{(z1-z0)*S:.1f}" {style}/>'

    def text(y, z, s, anchor="middle", size=11):
        x, yy = P(y, z)
        return f'<text x="{x:.1f}" y="{yy:.1f}" font-size="{size}" text-anchor="{anchor}" font-family="sans-serif">{s}</text>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
           '<rect width="100%" height="100%" fill="white"/>',
           rect(ymin, y_wall, zmin, zmax, 'fill="#ddd"'), text(y_wall - 7, zmax - 10, "wall"),
           rect(0, RAD_DEPTH, zmin, 0, 'fill="#f3f0e6" stroke="#999"'),
           text(RAD_DEPTH / 2, -REAR_LEG - 15, f"radiator {RAD_DEPTH:.0f} mm deep")]
    sty = 'fill="#e8c9a0" fill-opacity="0.7" stroke="#a07040" stroke-dasharray="4 3"'
    y1 = y_front_in
    y0 = y1 - SHELF_DEPTH
    out += [rect(y0, y1, z_plat_top, z_plat_top + 10, sty),
            rect(y0, y0 + 12, z_plat_top + 10, z_plat_top + 44, sty),
            rect(y1 - 12, y1, z_plat_top + 10, z_plat_top + 33, sty),
            text((y0 + y1) / 2, z_plat_top + 20, f"shelf {SHELF_DEPTH:.0f} mm (sides 44 / 33)"),
            text(y_front_out + 10, z_lip_top + 4, "room side", size=10)]
    pts = " ".join(f"{P(y, z)[0]:.1f},{P(y, z)[1]:.1f}" for y, z in PROFILE)
    out.append(f'<polygon points="{pts}" fill="#3b82f6" stroke="#1e40af" stroke-width="1"/>')
    out.append(text(RAD_DEPTH / 2, z_plat_bot - 6, f"{AIR_GAP:.0f} mm open air gap", size=10))
    out.append(text(ymin + 3, zmin + 5, f"side view, bracket {WIDTH:.0f} mm wide (into page)", anchor="start", size=10))
    out.append("</svg>")
    open(path, "w").write("\n".join(out))


if __name__ == "__main__":
    tris = build_mesh()
    write_stl("bracket.stl", tris)
    write_svg("preview.svg")
    closed, vol = check_mesh(tris)
    ys = [p[0] for p in PROFILE]
    zs = [p[1] for p in PROFILE]
    span, plat, hold = stress_report()
    print(f"triangles: {len(tris)}, watertight: {closed}")
    print(f"profile area: {signed_area(PROFILE):.0f} mm2, volume: {vol/1000:.2f} cm3 "
          f"(~{vol/1000*1.27:.0f} g PETG if printed solid)")
    print(f"bounding box: {max(ys)-min(ys):.1f} x {max(zs)-min(zs):.1f} x {WIDTH:.1f} mm")
    print(f"shelf bottom above radiator: {z_plat_top:.1f} mm, room for shelf: {shelf_room:.1f} mm")
    print(f"platform span {span:.0f} mm: {plat:.1f} MPa at 25 N mid-span; holder base: {hold:.1f} MPa at 15 N push")
