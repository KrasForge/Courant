# CAD views

Renders `docs/media/images/cad/` from the case STEP assembly. Matte shading, depth outlines, transparent background.

```sh
pip install cadquery trimesh pyrender pillow   # needs an EGL-capable GPU driver
python load.py ../../../../hardware/panel/cad/RADIAN_P1_desktop_fit_study.step parts.pkl
mkdir -p out && python render.py views.json all   # full size (3000 px) into out/
python load.py ../../../../hardware/panel/cad/RADIAN_actual_parts_panel_board.step board.pkl
PARTS=board.pkl python render.py views_board.json all   # panel board, both sides
python render.py views_hero.json all   # README hero (case_hero.png, saved at 1640 px)
```

The STEP files are not tracked. Build them first with `hardware/panel/source/update_case_direct_stack.py`, then `hardware/stack/render_actual_part_cad.py`.
`views.json` holds the ten cameras: view direction, up vector, image size, and which parts are shown or exploded (`mode`).
