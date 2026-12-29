"""Adapt mat-paperwhite10.stl to a Kindle Paperwhite 7th gen (DP75SDI).

The mat's screen window stays where it is (centred in the frame, and the PW7 uses
the same 6" 300ppi panel as the PW10). The four corner brackets that form the Kindle
pocket are moved, and the back lip is raised, so the PW7's screen lines up with the window.

Mat coords: x = width, y = height (y=0 is the Kindle's bottom / USB edge, next to the
frame's cable slot), z=0 is the front face, which faces the viewer.
"""
import argparse, numpy as np, trimesh, manifold3d as mf

# ---- measured from the original PW10 mat -------------------------------------------
MAT_X, MAT_Y = 136.0, 186.0
PLATE_Z = 1.5                 # front plate thickness
LIP_Z0 = 9.9                  # bottom of retaining lip (PW10 pocket depth 8.4)
PW10_POCKET = dict(x0=9.85, x1=126.15, y0=8.125, y1=175.425)   # 116.3 x 167.3
WINDOW_CY = 93.0              # window centre (y), screen centre is aligned to this
SCREEN_H = 122.6              # 1448 px @ 300 ppi

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--width', type=float, default=117.0)
    ap.add_argument('--height', type=float, default=169.0)
    ap.add_argument('--thickness', type=float, default=9.1)
    ap.add_argument('--top-bezel', type=float, default=19.2,
                    help='Kindle top edge -> top of active screen area (mm)')
    ap.add_argument('--bottom-bezel', type=float, default=27.7,
                    help='bottom of active screen area -> Kindle bottom edge (mm)')
    ap.add_argument('--test-out', help='also write a low-material test-fit piece here')
    ap.add_argument('--test-plate', type=float, default=0.6, help='test piece front plate thickness')
    ap.add_argument('--test-arm', type=float, default=12.0, help='bracket arm length kept from each pocket corner')
    ap.add_argument('--clear-xy', type=float, default=0.65, help='per side')
    ap.add_argument('--clear-z', type=float, default=0.22)
    a = ap.parse_args()

    bottom_bezel = a.bottom_bezel
    screen_h = a.height - a.top_bezel - bottom_bezel
    print(f'implied screen height {screen_h:.2f} (nominal {SCREEN_H})')
    k_cy = WINDOW_CY - (bottom_bezel - a.top_bezel) / 2      # Kindle centre y
    P = PW10_POCKET
    new = dict(x0=MAT_X/2 - a.width/2 - a.clear_xy, x1=MAT_X/2 + a.width/2 + a.clear_xy,
               y0=k_cy - a.height/2 - a.clear_xy, y1=k_cy + a.height/2 + a.clear_xy)
    dz = (a.thickness + a.clear_z) - (LIP_Z0 - PLATE_Z)
    print(f'bezels top {a.top_bezel:.2f} / bottom {bottom_bezel:.2f}; pocket '
          f'{new["x1"]-new["x0"]:.2f} x {new["y1"]-new["y0"]:.2f} x {LIP_Z0-PLATE_Z+dz:.2f}; '
          f'y {new["y0"]:.2f}..{new["y1"]:.2f}; lip raised {dz:+.2f}')

    src = trimesh.load(a.src)
    plate = trimesh.intersections.slice_mesh_plane(src, [0, 0, -1], [0, 0, PLATE_Z], cap=True)
    upper = trimesh.intersections.slice_mesh_plane(src, [0, 0, 1], [0, 0, PLATE_Z], cap=True)
    def to_mf(t): return mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    out = to_mf(plate)
    brackets = upper.split(only_watertight=False)
    assert len(brackets) == 4, len(brackets)
    for b in brackets:
        c = b.centroid; v = b.vertices.copy()
        v[:, 0] += (new['x0'] - P['x0']) if c[0] < MAT_X/2 else (new['x1'] - P['x1'])
        v[:, 1] += (new['y0'] - P['y0']) if c[1] < MAT_Y/2 else (new['y1'] - P['y1'])
        v[v[:, 2] > LIP_Z0 - 0.01, 2] += dz            # raise lip (only z levels: 1.5, 9.9, 13.2)
        bm = to_mf(trimesh.Trimesh(v, b.faces, process=False))
        out = out + (bm ^ mf.Manifold.cube([MAT_X, MAT_Y, 100]))   # keep inside the mat outline
    m = out.to_mesh()
    res = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)
    print('watertight', res.is_watertight, 'bounds', res.bounds.round(2).tolist(), 'vol', round(res.volume, 1))
    res.export(a.out)

    if a.test_out:
        # Thin plate only under the Kindle bezel (window hole already in it), keeping the
        # top of the plate so the pocket depth / lip height are unchanged; short bracket corners.
        cut = PLATE_Z - a.test_plate
        wall = 4.5
        x0, x1, y0, y1 = new['x0'] - wall, new['x1'] + wall, max(0, new['y0'] - wall), min(MAT_Y, new['y1'] + wall)
        def box(ax0, ay0, ax1, ay1, z0=cut, h=PLATE_Z - cut):
            return mf.Manifold.cube([ax1 - ax0, ay1 - ay0, h]).translate([ax0, ay0, z0])
        W, R = 6.0, 3.0   # outer strip width (inside pocket), ring width around window
        WX0, WX1, WY0, WY1 = 23.2, 112.8, 32.22, 153.77   # mat window
        keep = box(x0, y0, x1, y1) - box(new['x0'] + W, new['y0'] + W, new['x1'] - W, new['y1'] - W)
        keep = keep + (box(WX0 - R, WY0 - R, WX1 + R, WY1 + R) - box(WX0 + 2, WY0 + 2, WX1 - 2, WY1 - 2))  # mat already has the window hole
        cx, cy = MAT_X / 2, (WY0 + WY1) / 2   # bars joining strip and ring at the middle of each side
        keep = keep + box(cx - W/2, y0, cx + W/2, y1) + box(x0, cy - W/2, x1, cy + W/2)
        L = a.test_arm
        for cx, sx in ((new['x0'], 1), (new['x1'], -1)):
            for cy, sy in ((new['y0'], 1), (new['y1'], -1)):
                bx0, bx1 = sorted((cx - sx * (wall + 1), cx + sx * L))
                by0, by1 = sorted((cy - sy * (wall + 1), cy + sy * L))
                keep = keep + mf.Manifold.cube([bx1 - bx0, by1 - by0, 50]).translate([bx0, by0, PLATE_Z - 0.01])
        t = (out ^ keep).translate([0, 0, -cut]).to_mesh()
        tm = trimesh.Trimesh(t.vert_properties[:, :3], t.tri_verts); tm.merge_vertices(); tm.update_faces(tm.nondegenerate_faces(height=1e-4)); tm.remove_unreferenced_vertices()
        print('test piece: watertight', tm.is_watertight, 'bounds', tm.bounds.round(2).tolist(),
              f'vol {tm.volume/1000:.1f} cm3 (full mat {res.volume/1000:.1f} cm3)')
        tm.export(a.test_out)

if __name__ == '__main__':
    main()
