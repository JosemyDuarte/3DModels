# Desk shelf legs

Two C-clamp legs that turn a wooden board into a desk shelf. Each end of the board slides into a slot and stops against a wall at the back. A window in each leg leaves room for cables.

![Shelf in place](previews/1_assembly_from_seat.png)

| Leg | Clamp from the front |
| --- | --- |
| ![Leg close-up](previews/4_leg_closeup.png) | ![Clamp detail](previews/3_clamp_detail_front.png) |

## Dimensions

- Made for a board 27 mm thick, 600 mm long and at least 185 mm deep
- Each leg: 47 × 150 mm footprint, 74.8 mm tall
- Space under the board: 40 mm, so the shelf top sits 67 mm above the desk

## Print

Print `stl/leg_left.stl` and `stl/leg_right.stl`, one of each. Lay them on their side profile as shown. They need no supports.

![Print orientation](previews/5_print_orientation.png)

## Rebuild

Set your board's measurements at the top of `desk_shelf_leg.py`, then run this from this folder. It only needs Python 3.

```sh
python3 desk_shelf_leg.py   # writes stl/
python3 render.py           # writes previews/
```
