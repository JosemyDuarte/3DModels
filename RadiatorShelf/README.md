# Radiator shelf brackets

Brackets that rest on top of a radiator and carry a shelf, with no drilling into the wall. They are made for a radiator 80 mm deep that sits 23 mm from the wall.

![Both brackets](previews/brackets.png)

## Versions

| | `bracket.stl` | `bracket_flat.stl` |
| --- | --- | --- |
| Shelf | Tray, 100 mm deep | Flat slab, about 200 mm deep and 27 mm thick |
| How it holds | A 20 mm front lip keeps the tray in place | A strut supports the overhang, and one 3.5–4 mm wood screw fixes the slab |
| Size (mm) | 106 × 54 × 20 | 160 × 64 × 20 |
| In place | ![Tray bracket in place](previews/tray_in_place.png) | ![Flat bracket in place](previews/flat_in_place.png) |

`views.html` and `views_flat.html` show more angles. Download them and open them in a browser.

## Print

Print two of the version you need, lying on the side profile. They need no supports. The strength figures the scripts print are rough estimates, not load tests.

## Rebuild

Set your measurements at the top of the scripts, then run this from this folder. It only needs Python 3.

```sh
python3 bracket.py               # bracket.stl, preview.svg
python3 bracket_flat.py          # bracket_flat.stl, preview_flat.svg
python3 render.py                # views.html
python3 render.py bracket_flat   # views_flat.html
```
