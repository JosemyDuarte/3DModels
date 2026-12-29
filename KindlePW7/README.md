# Kindle Paperwhite 7 mat and Skådis hooks

A mat that holds a Kindle Paperwhite 7 (7th generation, DP75SDI) in a picture frame, and hooks that hang the frame on an IKEA Skådis pegboard.

## Mat

![Mat and test-fit piece](previews/mat.png)

| File | Size (mm) | Use |
| --- | --- | --- |
| `testfit-paperwhite7.stl` | 129.3 × 179.4 × 13.2 | Print first. A light version to check that your Kindle fits. |
| `mat-paperwhite7.stl` | 136 × 186 × 14.1 | The full mat |

The mat fits the 156 × 206 × 20 mm frame from [Kindle Paperwhite Smart Home Dashboard Frame](https://makerworld.com/en/models/3609308-kindle-paperwhite-smart-home-dashboard-frame) by DarkKeeper. The frame is not in this folder; get it from MakerWorld.

## Skådis hooks

Each hook has a stud that locks into one of the frame's keyholes and a hook that drops into a Skådis slot. They work in portrait or landscape.

![Skådis hooks](previews/skadis_hooks.png)

Each `all` file has everything for one orientation: a left hook, a right hook and two feet. The feet go in the bottom keyholes and keep the frame parallel to the board. No supports needed.

| Orientation | All in one | Separate parts |
| --- | --- | --- |
| Portrait | `skadis-portrait-all.stl` | `skadis-portrait-left.stl`, `skadis-portrait-right.stl`, 2 × `skadis-foot.stl` |
| Landscape | `skadis-landscape-all.stl` | `skadis-landscape-left.stl`, `skadis-landscape-right.stl`, 2 × `skadis-foot.stl` |

## Rebuild

```sh
python3 -m venv .venv
.venv/bin/pip install numpy trimesh manifold3d
.venv/bin/python tools/make_skadis_hooks.py
.venv/bin/python tools/make_pw7_mat.py --src mat-paperwhite10.stl --out mat-paperwhite7.stl --test-out testfit-paperwhite7.stl
```

`make_pw7_mat.py` reshapes a Paperwhite 10 mat, so it needs that file as `--src`.

## Credits and license

The mat and test-fit piece are adapted from the Paperwhite 10 mat in [Kindle Paperwhite Smart Home Dashboard Frame](https://makerworld.com/en/models/3609308-kindle-paperwhite-smart-home-dashboard-frame) by DarkKeeper, which is a remix of [Kindle 4 Wall Mount Frame](https://makerworld.com/en/models/3210271) by Moo Ideae. DarkKeeper's design is under the MakerWorld Exclusive License, so the repository's MIT license does not cover these two parts.
