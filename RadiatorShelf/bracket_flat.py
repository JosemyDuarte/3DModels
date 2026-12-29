#!/usr/bin/env python3
"""Radiator bracket for the flat oak shelf: generates bracket_flat.stl and preview_flat.svg.

Same radiator and print method as bracket.py (profile extruded along X, printed
lying flat, no supports). The shelf is a 27 mm oak slab about 200 mm deep, so it
sticks out ~100 mm past the radiator front. The bracket carries it on an arm that
reaches out under the slab, held up by a 45° strut from the bottom of a long front
leg. Weight on the front of the shelf pushes that leg's tip into the radiator's
front face, which keeps the bracket from tipping forward.

Origin: Y=0 is the back face of the radiator, Z=0 is the top of the radiator.
"""
import math

from bracket import build_mesh, check_mesh, signed_area, write_stl

NAME = "bracket_flat"

# ---- measurements (mm) -------------------------------------------------------
RAD_DEPTH = 80.0     # radiator back face -> front face
WALL_GAP = 23.0      # wall -> radiator back face
SHELF_DEPTH = 200.0  # oak slab front-to-back (18-22 cm, live edge; 20 cm typical)
SHELF_T = 27.0       # slab thickness (label: "Esp. 27mm")
SHELF_LEN = 600.0    # slab length (label: "+/- 60 cm")
SHELF_KG = 2.5       # ~600 x 200 x 27 mm of oak

# ---- design parameters (mm) --------------------------------------------------
WIDTH = 20.0         # bracket width along the radiator (= print height)
CLEAR = 0.5          # rear clearance; tighter than the tray bracket so the shelf tilts less
T_LEG = 4.0          # rear leg thickness
T_FRONT = 5.0        # front leg thickness
T_PLAT = 6.0         # platform / arm thickness
T_STRUT = 5.0        # diagonal strut thickness
AIR_GAP = 18.0       # radiator top -> underside of platform (the slab covers the radiator)
FOOT = 7.0           # how far each foot reaches over the radiator top
FOOT_H = 3.0
GUSSET = 5.0
REAR_LEG = 15.0      # rear leg depth below radiator top
FRONT_LEG = 40.0     # front leg depth below radiator top; longer = less force at its tip
NUB_H = 4.0          # the leg tip touches the radiator face here, the rest of the leg clears it
ARM_TIP = 140.0      # arm reaches this far forward (Y); the slab overhangs the rest
KNEE = 5.0           # small gusset in the corner between front leg and arm
WALL_CLEAR = 3.0
SCREW_HOLE = 4.4     # square hole through the platform for one 3.5-4 mm wood screw into the slab
SCREW_Y = 40.0       # mid-radiator: open space below it, so a screwdriver reaches it

# ---- derived geometry -------------------------------------------------------
y_wall = -WALL_GAP
y_rear_in = -CLEAR
y_rear_out = y_rear_in - T_LEG
y_front_face = RAD_DEPTH            # nub touches the radiator here (zero clearance)
y_front_in = RAD_DEPTH + CLEAR      # rest of the leg clears the radiator
y_front_out = y_front_in + T_FRONT
y_plat_back = y_wall + WALL_CLEAR

z_plat_bot = AIR_GAP
z_plat_top = z_plat_bot + T_PLAT
z_brace = FOOT_H + (FOOT - CLEAR)

# strut: lower edge runs from the front leg's bottom-outer corner to the arm tip
P0 = (y_front_out, -FRONT_LEG)
P1 = (ARM_TIP, z_plat_bot)
d = (P1[0] - P0[0], P1[1] - P0[1])
L = math.hypot(*d)
n = (-d[1] / L, d[0] / L)            # unit normal pointing up/back (into the bracket)
strut_angle = math.degrees(math.atan2(d[1], d[0]))


def on_upper_edge_at_y(y):
    """Point on the strut's upper edge with the given Y."""
    q = (P0[0] + n[0] * T_STRUT, P0[1] + n[1] * T_STRUT)
    return (y, q[1] + (y - q[0]) * d[1] / d[0])


def on_upper_edge_at_z(z):
    q = (P0[0] + n[0] * T_STRUT, P0[1] + n[1] * T_STRUT)
    return (q[0] + (z - q[1]) * d[0] / d[1], z)


PROFILE = [
    (y_rear_out, -REAR_LEG),
    (y_rear_in, -REAR_LEG),
    (y_rear_in, 0),
    (FOOT - CLEAR, 0),                         # rear foot on radiator top
    (FOOT - CLEAR, FOOT_H),
    (y_rear_in, z_brace),
    (y_rear_in + GUSSET, z_plat_bot),
    (y_front_in - GUSSET, z_plat_bot),
    (y_front_in, z_brace),
    (RAD_DEPTH - FOOT + CLEAR, FOOT_H),
    (RAD_DEPTH - FOOT + CLEAR, 0),             # front foot on radiator top
    (y_front_in, 0),
    (y_front_in, -FRONT_LEG + NUB_H),          # front leg inner face, clear of the radiator
    (y_front_face, -FRONT_LEG + NUB_H),        # nub
    (y_front_face, -FRONT_LEG),
    P0,                                        # bottom of front leg
    P1,                                        # strut lower edge up to the arm tip
    (ARM_TIP, z_plat_top),
    (y_plat_back, z_plat_top),                 # shelf rests on this whole top edge
    (y_plat_back, z_plat_bot),
    (y_rear_out, z_plat_bot),
]

# open triangle between front leg, arm and strut (clockwise)
HOLE = [
    on_upper_edge_at_y(y_front_out),
    (y_front_out, z_plat_bot - KNEE),
    (y_front_out + KNEE, z_plat_bot),
    on_upper_edge_at_z(z_plat_bot),
][::-1]
HOLES = [HOLE] if signed_area(HOLE) < 0 else [HOLE[::-1]]

# screw hole straight through the platform (Z), centred across the bracket width
SLOTS = [(SCREW_Y - SCREW_HOLE / 2, SCREW_Y + SCREW_HOLE / 2, z_plat_bot, z_plat_top,
          WIDTH / 2 - SCREW_HOLE / 2, WIDTH / 2 + SCREW_HOLE / 2)]

assert z_brace < z_plat_bot
assert y_rear_in + GUSSET < SCREW_Y - SCREW_HOLE / 2 and SCREW_Y + SCREW_HOLE / 2 < y_front_in - GUSSET
assert HOLE[-1][1] > -FRONT_LEG + T_STRUT, "strut too thick for this leg length"
assert ARM_TIP < y_wall + SHELF_DEPTH - 20, "arm would stick out past the shelf"


# ---- rough strength / stability check ---------------------------------------
def stability_report(brackets=2, item_kg=2.0):
    g = 9.81
    shelf_n = SHELF_KG * g
    y_cg = y_wall + SHELF_DEPTH / 2                       # slab centre (back edge on the wall)
    y_edge = y_wall + SHELF_DEPTH - 10                    # an item near the front edge
    # 1) slab tipping off the arm tips (slab not screwed down)
    tip_kg = shelf_n * (ARM_TIP - y_cg) / (y_edge - ARM_TIP) / g
    # 2) force at the front-leg nub, per bracket, items at the front edge
    m = (item_kg * g * (y_edge - y_front_in) + shelf_n * (y_cg - y_front_in)) / brackets
    nub_n = max(0.0, m) / (FRONT_LEG - NUB_H / 2)
    # 3) strut compression if each bracket carries its share of shelf + items at the arm tip
    p = (shelf_n + item_kg * g) / brackets
    strut_mpa = p / math.sin(math.radians(strut_angle)) / (T_STRUT * WIDTH)
    # 4) arm bending: the arm spans knee -> strut tip; same load at mid-span
    arm_mpa = p * (ARM_TIP - y_front_out - KNEE) / 4 / (WIDTH * T_PLAT ** 2 / 6)
    return tip_kg, nub_n, strut_mpa, arm_mpa


def write_svg(path):
    S = 3
    ymin, ymax = y_wall - 15, y_wall + SHELF_DEPTH + 15
    zmin, zmax = -FRONT_LEG - 35, z_plat_top + SHELF_T + 25
    W, H = (ymax - ymin) * S, (zmax - zmin) * S
    P = lambda y, z: ((y - ymin) * S, (zmax - z) * S)

    def rect(y0, y1, z0, z1, style):
        x, yy = P(y0, z1)
        return f'<rect x="{x:.1f}" y="{yy:.1f}" width="{(y1-y0)*S:.1f}" height="{(z1-z0)*S:.1f}" {style}/>'

    def text(y, z, s, anchor="middle", size=11):
        x, yy = P(y, z)
        return f'<text x="{x:.1f}" y="{yy:.1f}" font-size="{size}" text-anchor="{anchor}" font-family="sans-serif">{s}</text>'

    def poly(pts, style):
        return f'<polygon points="{" ".join(f"{P(*p)[0]:.1f},{P(*p)[1]:.1f}" for p in pts)}" {style}/>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
           '<rect width="100%" height="100%" fill="white"/>',
           rect(ymin, y_wall, zmin, zmax, 'fill="#ddd"'), text(y_wall - 7, zmax - 10, "wall"),
           rect(0, RAD_DEPTH, zmin, 0, 'fill="#f3f0e6" stroke="#999"'),
           text(RAD_DEPTH / 2, -FRONT_LEG - 15, f"radiator {RAD_DEPTH:.0f} mm deep"),
           rect(y_wall, y_wall + SHELF_DEPTH, z_plat_top, z_plat_top + SHELF_T,
                'fill="#e8c9a0" fill-opacity="0.7" stroke="#a07040" stroke-dasharray="4 3"'),
           text(y_wall + SHELF_DEPTH / 2, z_plat_top + SHELF_T / 2 + 4,
                f"oak shelf {SHELF_DEPTH:.0f} x {SHELF_T:.0f} mm"),
           poly(PROFILE, 'fill="#3b82f6" stroke="#1e40af" stroke-width="1"'),
           poly(HOLES[0], 'fill="white" stroke="#1e40af" stroke-width="1"'),
           rect(SCREW_Y - SCREW_HOLE / 2, SCREW_Y + SCREW_HOLE / 2, z_plat_bot, z_plat_top, 'fill="white" stroke="#1e40af"'),
           rect(SCREW_Y - 1.75, SCREW_Y + 1.75, z_plat_bot - 2, z_plat_top + 10, 'fill="#777"'),
           rect(SCREW_Y - 4, SCREW_Y + 4, z_plat_bot - 3, z_plat_bot - 1, 'fill="#777"'),
           text(SCREW_Y, z_plat_bot - 7, "screw into slab", size=10),
           text(ymax - 5, zmin + 5, "room side", anchor="end", size=10),
           text(ymin + 3, zmin + 5, f"side view, bracket {WIDTH:.0f} mm wide (into page)",
                anchor="start", size=10),
           "</svg>"]
    open(path, "w").write("\n".join(out))


if __name__ == "__main__":
    tris = build_mesh(PROFILE, WIDTH, HOLES, SLOTS)
    write_stl(f"{NAME}.stl", tris)
    write_svg("preview_flat.svg")
    closed, vol = check_mesh(tris)
    area = signed_area(PROFILE) + sum(signed_area(h) for h in HOLES)
    expected = area * WIDTH - sum((s[1] - s[0]) * (s[3] - s[2]) * (s[5] - s[4]) for s in SLOTS)
    ys = [p[0] for p in PROFILE]
    zs = [p[1] for p in PROFILE]
    tip_kg, nub_n, strut_mpa, arm_mpa = stability_report()
    print(f"triangles: {len(tris)}, watertight: {closed}")
    print(f"profile area: {area:.0f} mm2, volume: {vol/1000:.2f} cm3 "
          f"(~{vol/1000*1.27:.0f} g PETG if printed solid; expected {expected/1000:.2f})")
    print(f"bounding box: {max(ys)-min(ys):.1f} x {max(zs)-min(zs):.1f} x {WIDTH:.1f} mm, strut {strut_angle:.0f}°")
    print(f"shelf bottom above radiator: {z_plat_top:.1f} mm; arm reaches {ARM_TIP - y_wall:.0f} mm from the wall")
    print(f"without the screw, the slab lifts off the arms with > {tip_kg:.1f} kg at its front edge")
    print(f"2 brackets, 2 kg at the front edge: {nub_n:.0f} N at each leg tip; "
          f"strut {strut_mpa:.1f} MPa; arm {arm_mpa:.1f} MPa")
