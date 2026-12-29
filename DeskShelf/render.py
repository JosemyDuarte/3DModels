#!/usr/bin/env python3
"""Render preview PNGs of the legs in place (desk, board, keyboard) into previews/.

The legs are read from the STL files desk_shelf_leg.py wrote, so the views show
the real print files. Pure Python: a small z-buffer rasterizer writing PNGs.
"""
import math
import os
import struct
import zlib

import desk_shelf_leg as L

C_LEG = (59, 72, 96)
C_BOARD = (214, 178, 128)
C_KEYS = (48, 48, 54)
C_DESK = (228, 228, 228)


def box(x0, x1, y0, y1, z0, z1):
    v = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
    faces = [(v(0, 0, 0), v(0, 0, 1), v(0, 1, 1), v(0, 1, 0)), (v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1)),
             (v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1)), (v(0, 1, 0), v(0, 1, 1), v(1, 1, 1), v(1, 1, 0)),
             (v(0, 0, 0), v(0, 1, 0), v(1, 1, 0), v(1, 0, 0)), (v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1))]
    return [t for a, b, c, d in faces for t in ((a, b, c), (a, c, d))]


def read_stl(path):
    tris, cur = [], []
    for line in open(path):
        p = line.split()
        if p and p[0] == "vertex":
            cur.append(tuple(float(x) for x in p[1:4]))
            if len(cur) == 3:
                tris.append(tuple(cur))
                cur = []
    return tris


def move(tris, dx=0, dy=0, dz=0):
    return [tuple((p[0] + dx, p[1] + dy, p[2] + dz) for p in t) for t in tris]


def board():
    """Approximate live-edge slab (previews only), extruded with the leg code's triangulator."""
    n = 20
    front = [(i / n * L.BOARD_LEN,
              L.BACK_STOP + 190 + 15 * math.sin(math.pi * i / n) + max(0, i / n * L.BOARD_LEN - 450) * 0.25)
             for i in range(n + 1)]
    outline = [(0.0, L.BACK_STOP), (L.BOARD_LEN, L.BACK_STOP)] + front[::-1]
    outline = L.dedupe(outline)
    t = (L.BOARD_T_LEFT + L.BOARD_T_RIGHT) / 2
    z0, z1 = L.CLEAR_UNDER, L.CLEAR_UNDER + t
    tris = []
    for i, j, k in L.earclip(outline):
        a, b, c = outline[i], outline[j], outline[k]
        tris += [((a[0], a[1], z1), (b[0], b[1], z1), (c[0], c[1], z1)),
                 ((a[0], a[1], z0), (c[0], c[1], z0), (b[0], b[1], z0))]
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        tris += [((p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1)),
                 ((p[0], p[1], z0), (q[0], q[1], z1), (p[0], p[1], z1))]
    return tris


def scene(kind):
    left, right = read_stl("stl/leg_left.stl"), read_stl("stl/leg_right.stl")
    gap = 1.0  # board end sits ~1 mm off the post
    if kind == "leg":
        return [(C_LEG, right)]
    if kind == "print":
        rot = lambda ts: [tuple((p[0], -p[2], p[1]) for p in t) for t in ts]  # profile flat on the bed
        return [(C_LEG, rot(right)), (C_LEG, move(rot(left), dx=2 * L.W + 20))]
    if kind == "detail":
        return [(C_LEG, move(right, dx=-L.POST)), (C_BOARD, box(gap, 140, L.BACK_STOP, L.BACK_STOP + 195, L.CLEAR_UNDER, L.CLEAR_UNDER + L.BOARD_T_RIGHT)),
                (C_DESK, box(-40, 160, -10, 220, -12, 0))]
    mid = L.BOARD_LEN / 2
    return [(C_DESK, box(-150, L.BOARD_LEN + 150, -40, 480, -12, 0)),
            (C_KEYS, box(mid - 260, mid - 60, 250, 410, 0, 60)),
            (C_KEYS, box(mid + 60, mid + 260, 250, 410, 0, 60)),
            (C_BOARD, move(board(), dx=gap)),
            (C_LEG, move(right, dx=-L.POST)),
            (C_LEG, move(left, dx=L.BOARD_LEN + 2 * gap + L.POST))]


# ---- camera + rasterizer (from ../RadiatorShelf/render.py) ---------------------
def norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1
    return tuple(x / n for x in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def render(objs, view_dir, W, H, up=(0, 0, 1)):
    d = norm(view_dir)
    r = norm(cross(d, up))
    u = cross(r, d)
    light = norm(tuple(-d[k] + 0.6 * u[k] - 0.4 * r[k] for k in range(3)))
    tris = []
    for oid, (color, ts) in enumerate(objs):
        for t in ts:
            n = norm(cross(tuple(t[1][k] - t[0][k] for k in range(3)), tuple(t[2][k] - t[0][k] for k in range(3))))
            if dot(n, d) >= 0:
                continue
            shade = 0.45 + 0.55 * max(0.0, dot(n, light))
            col = tuple(min(255, int(c * shade)) for c in color)
            fid = hash((oid, round(n[0], 3), round(n[1], 3), round(n[2], 3), round(dot(n, t[0]), 1)))
            tris.append(([(dot(p, r), dot(p, u), dot(p, d)) for p in t], col, fid))
    xs = [p[0] for t, _, _ in tris for p in t]
    ys = [p[1] for t, _, _ in tris for p in t]
    m = 20
    s = min((W - 2 * m) / (max(xs) - min(xs)), (H - 2 * m) / (max(ys) - min(ys)))
    ox = (W - s * (max(xs) - min(xs))) / 2 - s * min(xs)
    oy = (H - s * (max(ys) - min(ys))) / 2 + s * max(ys)
    zbuf = [math.inf] * (W * H)
    img = [(248, 248, 246)] * (W * H)
    ids = [0] * (W * H)
    for t, col, fid in tris:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = [(ox + s * p[0], oy - s * p[1], p[2]) for p in t]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        for py in range(max(0, int(min(y0, y1, y2))), min(H, int(max(y0, y1, y2)) + 2)):
            for px in range(max(0, int(min(x0, x1, x2))), min(W, int(max(x0, x1, x2)) + 2)):
                cx, cy = px + 0.5, py + 0.5
                w0 = ((x1 - cx) * (y2 - cy) - (x2 - cx) * (y1 - cy)) / area
                w1 = ((x2 - cx) * (y0 - cy) - (x0 - cx) * (y2 - cy)) / area
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                i = py * W + px
                if z < zbuf[i] - 1e-6:
                    zbuf[i], img[i], ids[i] = z, col, fid
    out = list(img)
    for py in range(H - 1):
        for px in range(W - 1):
            i = py * W + px
            if ids[i] != ids[i + 1] or ids[i] != ids[i + W]:
                out[i] = (40, 40, 50)
    return out


def png(pixels, W, H):
    raw = b"".join(b"\x00" + bytes(c for p in pixels[y * W:(y + 1) * W] for c in p) for y in range(H))
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# (file, scene, view direction): +Y points from the wall toward your chair, so
# a view with -Y in it looks from the chair and shows +X on the left
VIEWS = [
    ("1_assembly_from_seat.png", "assembly", (0.45, -1.4, -0.9)),
    ("2_side_end.png", "assembly", (1.0, 0.0, 0.0)),
    ("3_clamp_detail_front.png", "detail", (0.0, -1.0, 0.0)),
    ("4_leg_closeup.png", "leg", (-0.7, -1.0, -0.8)),
    ("5_print_orientation.png", "print", (-0.6, -1.0, -0.9)),
]

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs("previews", exist_ok=True)
    W, H = 1000, 700
    for name, kind, vd in VIEWS:
        with open(f"previews/{name}", "wb") as f:
            f.write(png(render(scene(kind), vd, W, H), W, H))
        print("rendered", name)
