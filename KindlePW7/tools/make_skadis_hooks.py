"""IKEA Skadis hooks for frame-paperwhite7.stl.

Each hook has a T-stud that locks into one of the frame's keyholes, and a hook that
drops into a Skadis slot. Skadis columns are 20 mm apart, so studs and hooks don't line up:

  landscape: keyholes 196 mm apart, columns 200 mm (same row), hook 2 mm outboard.
             Left and right are mirror images.
  portrait:  keyholes 146 mm apart, columns 140 mm, hook 3 mm inboard. Those columns are
             staggered by 20 mm in height, hence a short left and a tall right part.

Coords as seen by someone facing the wall: x = right, y = up, z = towards the viewer.
x=0 is the frame's left edge, z=0 the frame's back face, y=0 the stud neck's top.
Needs: pip install numpy trimesh manifold3d
"""
import argparse, os
import numpy as np, trimesh
from manifold3d import Manifold, CrossSection

# ---- measured from frame-paperwhite7.stl --------------------------------------------
FRAME_W, FRAME_H = 156.0, 206.0
KEY_X = 5.0                     # keyhole centre from the nearest frame edge
# entry hole 7.6 dia, slot 4.0 wide, lip 2.0 thick, cavity 4.5 deep behind it
# ---- Skadis (community measurements) ------------------------------------------------
COL_P = FRAME_W / 2 - 70        # portrait: left column, the right one is 140 mm away
COL_L = FRAME_H / 2 - 100       # landscape: left column, the right one is 200 mm away
ROW_STAGGER = 20.0
BOARD_T = 5.0                   # slots are 5 x 15 with round ends
# ---- hook ---------------------------------------------------------------------------
PLATE_T = 3.0                   # gap between frame and board
NECK_W, NECK_H, NECK_L = 3.5, 5.5, 2.3
HEAD_W, HEAD_T = 6.6, 2.6       # octagon across flats
HOOK_W = 4.5                    # width of the slot profile the hook is cut from
STEM_H, DROP, TAB_T = 7.0, 7.0, 3.0
BOARD_CLEAR = 0.35
X0, X1 = KEY_X - HEAD_W / 2, KEY_X + HEAD_W / 2  # head, plate and hook stay within these;
# the side the hook is offset to is flush and goes on the print bed
STEM_Y = -NECK_H / 2 - STEM_H / 2   # left stem bottom: stem directly behind the stud

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def stadium(cx, y0, y1, w, z0, z1):
    r = w / 2
    c = CrossSection.circle(r, 96)
    s = CrossSection.batch_hull([c.translate([cx, y0 + r]), c.translate([cx, y1 - r])])
    return Manifold.extrude(s, z1 - z0).translate([0, 0, z0])

def yz_prism(pts, x0, x1):
    """Extrude a polygon given as (y, z) points along x."""
    m = Manifold.extrude(CrossSection([pts]), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))

def stud():
    neck = stadium(KEY_X, -NECK_H, 0, NECK_W, -0.5, NECK_L + 0.5)
    r = HEAD_W / 2 / np.cos(np.pi / 8)
    a = np.pi / 8 + np.arange(8) * np.pi / 4
    octo = CrossSection([np.c_[r * np.cos(a), r * np.sin(a)]])
    return neck + Manifold.extrude(octo, HEAD_T).translate([KEY_X, -NECK_H / 2, NECK_L])

def hook(y, col):
    """Skadis hook whose stem rests on the slot bottom at height y."""
    f, b = -PLATE_T, -PLATE_T - BOARD_T - BOARD_CLEAR
    stem = stadium(col, y, y + STEM_H, HOOK_W, b - TAB_T, f + 0.5)
    tab = stadium(col, y - DROP, y + STEM_H, HOOK_W, b - TAB_T, b)
    lead = yz_prism([(y - DROP - 1, b + 1), (y - DROP - 1, b - 1), (y - DROP + 2, b + 1)][::-1], 0, 20)
    return (stem + (tab - lead)) ^ box(X0, X1, -99, 99, -99, 99)

def plate(y0, y1):
    c = 1.0
    p = [(y0 + c, -PLATE_T), (y1 - c, -PLATE_T), (y1, -PLATE_T + c), (y1, 0), (y0, 0), (y0, -PLATE_T + c)]
    return yz_prism(p, X0, X1)

def mirrored(m, width):
    return m.mirror([1, 0, 0]).translate([width, 0, 0])

def make_portrait():
    y = STEM_Y + ROW_STAGGER
    left = plate(STEM_Y - 20, STEM_Y + STEM_H + 2) + stud() + hook(STEM_Y, COL_P)
    right = plate(STEM_Y - 5, y + STEM_H + 2) + stud() + hook(y, COL_P)
    return left, mirrored(right, FRAME_W)

def make_landscape():
    # plate ends above the cable slot, which starts 22 mm below the stud neck's top
    left = plate(-20.5, STEM_Y + STEM_H + 2) + stud() + hook(STEM_Y, COL_L)
    return left, mirrored(left, FRAME_H)

def make_foot():
    """Spacer for a bottom keyhole; keeps the frame parallel to the board."""
    neck = stadium(KEY_X, -NECK_H, 0, 3.9, -0.5, NECK_L + 0.5)     # snug in the 4 mm slot
    return plate(-12, 6.5) + stud() + neck

def to_bed(m, down):
    """Lay the part on its left (-1) or right (+1) side; no supports needed."""
    m = m.rotate([0, 90 * down, 0])
    b = m.bounding_box()
    return m.translate([-b[0], -b[1], -b[2]])

def to_trimesh(m):
    g = m.to_mesh()
    return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    a = ap.parse_args()
    F = to_bed(make_foot(), 1)
    parts = {'foot': F}
    # bed side: the one the hook is offset to (portrait inboard, landscape outboard)
    for name, (l, r), down in (('portrait', make_portrait(), 1), ('landscape', make_landscape(), -1)):
        l, r = to_bed(l, down), to_bed(r, -down)
        parts[f'{name}-left'], parts[f'{name}-right'] = l, r
        parts[f'{name}-all'] = (l + r.translate([25, 0, 0]) + F.translate([50, 0, 0])
                                + F.translate([50, 28, 0]))
    for n, m in parts.items():
        t = to_trimesh(m)
        assert t.is_watertight
        t.export(os.path.join(a.out_dir, f'skadis-{n}.stl'))
        print(n, 'size', t.extents.round(2), f'vol {t.volume/1000:.2f} cm3', 'bodies', len(t.split()))

if __name__ == '__main__':
    main()
