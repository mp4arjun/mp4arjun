# H-shaped contemporary house

Ground floor 1500 sq.ft, first floor 1000 sq.ft.

- `h-shape-house.dwg / .dxf / .pdf`: plans and elevations (`build_plan.py`, then `dxf2dwg`)
- `sketchup/H_Shape_House.skp`: full SketchUp model with interior, steel pergolas, tags and scenes (`build_skp.py out.skp dump.pkl`)
- `exterior/scene.py OUTDIR --dump dump.pkl --views 01,02`: Blender renders of the same model
- `sketchup/theme.py`, `sketchup/theme_art.js`: Indian folk-art interior theme (carved teak, oxide red, lotus and botanical art) and its original artwork (`node theme_art.js`)
- `exterior/renders/`, `interior-renders/`: images. `00_kerala_street_*` is an AI re-render of view 16.

## HTML viewer

`viewer/H_Shape_House_Viewer.html` is one self-contained file: open it in any current browser, no install.
3D model (orbit, walk-through with stairs, floor cutaways, height cut, layers, day/evening, tape measure), all renders and the plans.
Built by `viewer/build_viewer.py` from the geometry dump that `sketchup/build_skp.py` writes; the page source is `viewer/viewer.template.html`.
