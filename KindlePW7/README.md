# Kindle Paperwhite 7 frame: Skådis hooks

Hooks that hang a Kindle Paperwhite picture frame on an IKEA Skådis pegboard, in portrait or landscape. Each hook has a stud that locks into one of the frame's keyholes and a hook that drops into a Skådis slot.

![Skådis hooks](previews/skadis_hooks.png)

## Print

Each `all` file has everything for one orientation: a left hook, a right hook and two feet. The feet go in the bottom keyholes and keep the frame parallel to the board. No supports needed.

| Orientation | All in one | Separate parts |
| --- | --- | --- |
| Portrait | `skadis-portrait-all.stl` | `skadis-portrait-left.stl`, `skadis-portrait-right.stl`, 2 × `skadis-foot.stl` |
| Landscape | `skadis-landscape-all.stl` | `skadis-landscape-left.stl`, `skadis-landscape-right.stl`, 2 × `skadis-foot.stl` |

## Frame and mat

![Frame, mat and test-fit piece](previews/frame_and_mat.png)

The frame and mat are based on a MakerWorld design for the Paperwhite 10 (the STL header carries ID 3609308). Its license is not confirmed, so those files are not included here.

`tools/make_pw7_mat.py` adapts the original Paperwhite 10 mat to the Paperwhite 7 (7th generation, DP75SDI). Run it on your own copy of the mat.

## Rebuild

```sh
python3 -m venv .venv
.venv/bin/pip install numpy trimesh manifold3d
.venv/bin/python tools/make_skadis_hooks.py
.venv/bin/python tools/make_pw7_mat.py --src mat-paperwhite10.stl --out mat-paperwhite7.stl --test-out testfit-paperwhite7.stl
```
