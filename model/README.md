# 3D model (Blender)

Built by `tools/build_blender_model.py` from the figures in `docs/dimensions.md`. Rebuild after changing a dimension:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/build_blender_model.py
```

Add `-- --no-render` to skip the preview renders. It takes about 10 s.

| File | What it is |
|---|---|
| `antons35.blend` | Scene, one object per part in collections (Airframe, Control_surfaces, Engine_prop, Landing_gear) |
| `antons35.obj` / `.mtl` | Wavefront export, modifiers applied. Y up, nose to -Z, metres (X-Plane's axes) |
| `renders/overview.jpg` | 2x2 preview: three-quarter, top, side, front |

**Axes.** Origin at the firewall face, centreline, pod bottom (same as the Plane Maker build sheet). In Blender: +X right wing, +Y nose, +Z up.
Model is in level flight attitude.

**Moving parts.** Flaps, ailerons, elevator, rudder and propeller are separate objects with their origins on the hinge line / prop axis;
the X-Plane export animates them from those origins.

## X-Plane exterior (`xplane/`)

The aircraft's look in X-Plane is this model, exported as OBJ8. Plane Maker's own parts stay in the `.acf` for the flight model
but are set invisible. Rebuild and install everything after a change:

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup --python tools/build_blender_model.py -- --no-render
$B -b model/antons35.blend --python tools/export_xplane_obj.py
$B -b --factory-startup --python tools/make_xplane_icon.py
python3 tools/make_acf.py "/Volumes/KylesSSD/X-Plane 12"
```

| File | What it is |
|---|---|
| `xplane/antons35.obj` | OBJ8, metres, origin = `.acf` reference point (firewall, centreline, pod bottom), attached at 0,0,0 |
| `xplane/antons35_palette.png` | 64 px texture, one colour swatch per Blender material (no weave texture yet) |
| `xplane/Antons35_icon11*.png` | menu icon and thumb, rendered from the exported OBJ8 read back in (so they double as an export check) |

`export_xplane_obj.py` writes OBJ8 directly (no XPlane2Blender). Animations: flaps `flap1_deg[0/1]`, ailerons `aileron1_deg[0/1]`,
elevator `elevator1_deg[8]`, rudder `rudder1_deg[10]`, prop `prop_rotation_angle_deg[0]` (CW from behind), swapped for a
translucent disc while `prop_is_disc[0]` is 1. `make_acf.py` copies `xplane/` into the aircraft folder (`objects/` and the icons).

**Geometry status (rev B, 2026-12-11).** Updated to Anton's measurements: the pod sits on top of the wing, boom 25 mm
at 60 mm above the pod bottom, stab under the boom with the fin root LE over the stab LE, single 40 x 8 mm carbon bow with
the axles at the firewall station, 125 mm wheels on a 500 mm track, pod bottom 275 mm above the ground, 250 x 85 mm plastic skid plate (120 mm below the stab) from 1650 mm.
Still assumed: simplified DLE35 geometry (upright cylinder, twin vertical mufflers), Clark Y airfoil scaled to 14 % with a flat
bottom, GPS lid position. Open questions are listed at the end of `docs/dimensions.md`.

## Checking drawing

`docs/antons35-3view.pdf` is a dimensioned 3-view (side 1:7.5, top and front 1:10 on A3, details 1:5) with every dimension numbered
and listed (rev B shows Anton's values in purple). It is drawn from the same numbers as the model (`tools/uav_dims.py`). Regenerate with
`python tools/make_drawings.py` (needs matplotlib).
