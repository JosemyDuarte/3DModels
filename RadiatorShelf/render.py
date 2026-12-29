#!/usr/bin/env python3
"""Render 3D views of a bracket in place (radiator, wall, shelf) to an HTML page.

  python3 render.py               -> tray bracket, views.html
  python3 render.py bracket_flat  -> flat-shelf bracket, views_flat.html

The bracket geometry is read from its STL, so the views show the real print file.
Pure Python: a small z-buffer rasterizer writing PNGs, embedded in one HTML page.
"""
import base64
import math
import struct
import zlib

import importlib
import sys

B = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "bracket")
FLAT = B.NAME == "bracket_flat"

# ---- scene -------------------------------------------------------------------
N_SECTIONS = 5
PITCH = 80.0               # radiator section pitch (mm)
RAD_LEN = N_SECTIONS * PITCH
RAD_SHOWN_H = 120.0        # how much of the radiator height to draw
BRACKET_X = [PITCH * 0.5 - B.WIDTH / 2, PITCH * 4.5 - B.WIDTH / 2]  # centred on sections 1 and 5

SHELF_BOTTOM = 10.0        # guessed thicknesses, for the drawing only
SHELF_SIDE = 12.0
SHELF_WALL_SIDE_H = 44.0   # taller side -> wall
SHELF_ROOM_SIDE_H = 33.0   # shorter side -> room

C_BRACKET = (59, 130, 246)
C_RADIATOR = (236, 232, 220)
C_WALL = (205, 205, 210)
C_SHELF = (222, 184, 135)
C_SHELF_TALL = (196, 150, 100)


def box(x0, x1, y0, y1, z0, z1):
    """12 triangles of an axis-aligned box, outward winding."""
    v = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
    faces = [
        (v(0, 0, 0), v(0, 0, 1), v(0, 1, 1), v(0, 1, 0)),  # -x
        (v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1)),  # +x
        (v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1)),  # -y
        (v(0, 1, 0), v(0, 1, 1), v(1, 1, 1), v(1, 1, 0)),  # +y
        (v(0, 0, 0), v(0, 1, 0), v(1, 1, 0), v(1, 0, 0)),  # -z
        (v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1)),  # +z
    ]
    out = []
    for a, b, c, d in faces:
        out += [(a, b, c), (a, c, d)]
    return out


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


def scene(with_shelf=True, with_wall=True):
    objs = []  # (color, triangles)
    if with_wall:
        objs.append((C_WALL, box(-20, RAD_LEN + 20, B.y_wall - 8, B.y_wall, -RAD_SHOWN_H, 90)))
    gap = 3.0
    for i in range(N_SECTIONS):
        x0 = i * PITCH + gap / 2
        objs.append((C_RADIATOR, box(x0, x0 + PITCH - gap, 0, B.RAD_DEPTH, -RAD_SHOWN_H, 0)))
    stl = read_stl(f"{B.NAME}.stl")
    for bx in BRACKET_X:
        objs.append((C_BRACKET, [tuple((p[0] + bx, p[1], p[2]) for p in t) for t in stl]))
    if with_shelf and FLAT:
        x0 = (RAD_LEN - B.SHELF_LEN) / 2   # slab centred on the radiator, back edge on the wall
        objs.append((C_SHELF, box(x0, x0 + B.SHELF_LEN, B.y_wall, B.y_wall + B.SHELF_DEPTH,
                                  B.z_plat_top, B.z_plat_top + B.SHELF_T)))
    elif with_shelf:
        y1 = B.y_front_out - B.LIP_T          # shelf's room face touches the holder
        y0 = y1 - B.SHELF_DEPTH
        z0 = B.z_plat_top
        objs.append((C_SHELF, box(0, RAD_LEN, y0, y1, z0, z0 + SHELF_BOTTOM)))
        objs.append((C_SHELF_TALL, box(0, RAD_LEN, y0, y0 + SHELF_SIDE, z0, z0 + SHELF_WALL_SIDE_H)))
        objs.append((C_SHELF, box(0, RAD_LEN, y1 - SHELF_SIDE, y1, z0, z0 + SHELF_ROOM_SIDE_H)))
    return objs


# ---- camera + rasterizer ---------------------------------------------------
def norm(v):
    L = math.sqrt(sum(x * x for x in v)) or 1
    return tuple(x / L for x in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def render(objs, view_dir, W, H, up=(0, 0, 1)):
    d = norm(view_dir)                      # direction the camera looks along
    r = norm(cross(d, up))
    u = cross(r, d)
    light = norm(tuple(-d[k] + 0.6 * u[k] - 0.4 * r[k] for k in range(3)))  # from camera, upper-left

    tris = []
    for oid, (color, ts) in enumerate(objs):
        for t in ts:
            n = norm(cross(tuple(t[1][k] - t[0][k] for k in range(3)),
                           tuple(t[2][k] - t[0][k] for k in range(3))))
            if dot(n, d) >= 0:
                continue  # back face
            shade = 0.45 + 0.55 * max(0.0, dot(n, light))
            col = tuple(min(255, int(c * shade)) for c in color)
            # face id: object + plane, so coplanar triangles merge and edges show between planes
            fid = hash((oid, round(n[0], 3), round(n[1], 3), round(n[2], 3), round(dot(n, t[0]), 1)))
            tris.append(([(dot(p, r), dot(p, u), dot(p, d)) for p in t], col, fid))

    xs = [p[0] for t, _, _ in tris for p in t]
    ys = [p[1] for t, _, _ in tris for p in t]
    margin = 20
    s = min((W - 2 * margin) / (max(xs) - min(xs)), (H - 2 * margin) / (max(ys) - min(ys)))
    ox = (W - s * (max(xs) - min(xs))) / 2 - s * min(xs)
    oy = (H - s * (max(ys) - min(ys))) / 2 + s * max(ys)

    zbuf = [math.inf] * (W * H)
    img = [(255, 255, 255)] * (W * H)
    ids = [0] * (W * H)
    for t, col, fid in tris:
        P = [(ox + s * p[0], oy - s * p[1], p[2]) for p in t]
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = P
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
    # outlines where the visible face changes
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


VIEWS = [
    ("1. From the room, above-left", "Shelf in place: shorter side faces you, taller side against the wall.",
     dict(with_shelf=True), (1.0, -1.6, -1.1)),
    ("2. Same angle, shelf removed", "Two brackets, each straddling one radiator section.",
     dict(with_shelf=False), (1.0, -1.6, -1.1)),
    ("3. From the wall side, above-right (wall hidden)", "Taller shelf side and the rear legs that drop behind the radiator.",
     dict(with_shelf=True, with_wall=False), (-1.0, 1.6, -1.1)),
    ("4. End view (section)", "Looking along the radiator: wall left, room right.",
     dict(with_shelf=True), (-1.0, 0.0, 0.0)),
    ("5. Straight from the room", "Front holders in front of the shorter shelf side.",
     dict(with_shelf=True, with_wall=False), (0.0, -1.0, 0.0)),
    ("6. Top, shelf removed", "Bracket footprint on the radiator top, wall at the top of the image.",
     dict(with_shelf=False), (0.0, 0.0, -1.0)),
]
if FLAT:
    NOTES = {0: "Oak slab in place, back edge on the wall, overhanging the radiator front.",
             1: "Two brackets; the arms reach out under the slab.",
             2: "Rear legs drop behind the radiator.",
             3: "Looking along the radiator: wall left, room right. The strut braces the arm.",
             4: "Front legs and struts under the slab."}
    VIEWS = [(t, NOTES.get(i, n), kw, vd) for i, (t, n, kw, vd) in enumerate(VIEWS)]

if __name__ == "__main__":
    W, H = 640, 420
    cards = []
    for title, note, kw, vd in VIEWS:
        up = (0, -1, 0) if vd == (0.0, 0.0, -1.0) else (0, 0, 1)
        data = png(render(scene(**kw), vd, W, H, up=up), W, H)
        cards.append(f'<figure><img src="data:image/png;base64,{base64.b64encode(data).decode()}">'
                     f"<figcaption><b>{title}</b><br>{note}</figcaption></figure>")
        print("rendered", title)
    if FLAT:
        title = "Flat oak shelf bracket views"
        legend = ""
        desc = (f"Radiator {B.RAD_DEPTH:.0f} mm deep, {B.WALL_GAP:.0f} mm from the wall. Oak slab "
                f"{B.SHELF_LEN:.0f} x {B.SHELF_DEPTH:.0f} x {B.SHELF_T:.0f} mm, back edge on the wall. "
                f"Slab bottom sits {B.z_plat_top:.0f} mm above the radiator; the arms reach "
                f"{B.ARM_TIP - B.y_wall:.0f} mm from the wall.")
    else:
        title = "Radiator shelf bracket views"
        legend = '<span style="background:#c49664"></span>taller (wall-side) shelf side'
        desc = (f"Radiator {B.RAD_DEPTH:.0f} mm deep, {B.WALL_GAP:.0f} mm from the wall. Shelf "
                f"{B.SHELF_DEPTH:.0f} mm deep, sides {SHELF_WALL_SIDE_H:.0f} mm (wall) and "
                f"{SHELF_ROOM_SIDE_H:.0f} mm (room). Shelf bottom sits {B.z_plat_top:.0f} mm above the "
                f"radiator; front holder rises {B.LIP:.0f} mm.")
    desc += f" Only {N_SECTIONS} radiator sections and the top {RAD_SHOWN_H:.0f} mm of the radiator are drawn."
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;background:#f6f6f4;color:#222}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(480px,1fr));gap:16px}}
figure{{margin:0;background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px}}
img{{width:100%;height:auto;display:block}} figcaption{{font-size:14px;padding:6px 4px}}
.key span{{display:inline-block;width:12px;height:12px;margin:0 4px 0 14px;vertical-align:middle}}</style></head><body>
<h1>{title}</h1>
<p class="key"><span style="background:#3b82f6"></span>bracket <span style="background:#ece8dc"></span>radiator
<span style="background:#deb887"></span>shelf {legend} <span style="background:#cdcdd2"></span>wall</p>
<p>{desc}</p>
<div class="grid">{''.join(cards)}</div></body></html>"""
    open("views_flat.html" if FLAT else "views.html", "w").write(html)
