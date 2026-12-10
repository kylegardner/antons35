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

**Moving parts.** Flaps, ailerons, elevator, rudder and propeller are separate objects with their origins on the hinge line / prop axis,
ready for X-Plane animation when this becomes the visual OBJ8 (needs the XPlane2Blender add-on; the Wavefront `.obj` is not X-Plane's format).

**Assumptions to check** (all constants at the top of the script):
- The pod sits **on top of** the wing (wing upper surface at the pod bottom), as in photos 1147–1161 and 1224.
  The build sheet places the wing root at Y = 0.23 (top of the pod); one of them needs correcting.
- Boom centreline 150 mm above the pod bottom, stab under the boom, fin on top. Estimate.
- Main gear bow at 90 mm aft of the firewall, wheel centres ±170 mm + 22 mm, 95 mm wheels, ground 240 mm below the pod bottom. Estimates.
- Engine geometry is a simplified DLE35 (upright cylinder, twin vertical mufflers), thrust line 60 mm above the pod bottom.
- Airfoil is Clark Y scaled to 14 % with a flat bottom.

## Checking drawing

`docs/antons35-3view.pdf` is a dimensioned 3-view (side 1:7.5, top and front 1:10 on A3, details 1:5) with every dimension numbered
and listed for markup. It is drawn from the same numbers as the model (`tools/uav_dims.py`). Regenerate with
`python tools/make_drawings.py` (needs matplotlib).
