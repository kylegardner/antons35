"""Export model/antons35.blend as an X-Plane OBJ8 (the aircraft's exterior).

Run headless from the repo root, after build_blender_model.py:
    /Applications/Blender.app/Contents/MacOS/Blender -b model/antons35.blend \
        --python tools/export_xplane_obj.py

Writes model/xplane/antons35.obj and antons35_palette.png. tools/make_acf.py
copies both into the aircraft's objects/ folder and attaches the OBJ.

No XPlane2Blender is needed: the scene is simple, so this writes OBJ8 directly.
- Coordinates: X-Plane (x right, y up, z aft), metres. Blender (x, y fwd, z up)
  maps to (x, z, -y). The origin is the firewall face, centreline, pod bottom,
  which is also the .acf reference point, so the object is attached at 0,0,0.
- Colour: one small palette texture, one swatch per Blender material; every
  vertex of a material samples the middle of its swatch.
- Moving parts (origins on the hinge lines in the .blend) are animated:
  flaps, ailerons, elevator, rudder from sim/flightmodel2/wing/*1_deg, the
  prop from prop_rotation_angle_deg, swapped for a translucent disc when
  X-Plane says the prop is a disc.
"""

import math
import os

import bpy
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "model", "xplane")
OBJ_NAME = "antons35.obj"
TEX_NAME = "antons35_palette.png"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uav_dims import PROP_R  # noqa: E402

# material -> (shininess 0..1); colours come from the material itself
SHINY = {"Aramid_carbon": 0.5, "Carbon": 0.7, "Carbon_surfaces": 0.6, "Aluminium": 0.8,
         "Muffler_white": 0.3, "Prop_wood": 0.4, "Black_plastic": 0.2,
         "Tyre_rubber": 0.0, "Avionics_lid": 0.3}
DISC_MAT = "Prop_disc"            # extra swatch, translucent grey
DISC_RGBA = (0.35, 0.35, 0.35, 0.22)

WR = "sim/flightmodel2/wing/"
# object -> (dataref, axis in X-Plane coords, (r1, r2) degrees)
# Wing indices are the Plane Maker parts: 0/1 = left/right inner wing,
# 8 = left stab, 10 = fin. Positive deflection = TE down / TE right.
ANIMS = {
    "Flap_L": (WR + "flap1_deg[0]", (1, 0, 0), (0, 60)),
    "Flap_R": (WR + "flap1_deg[1]", (1, 0, 0), (0, 60)),
    "Aileron_L": (WR + "aileron1_deg[0]", (1, 0, 0), (-60, 60)),
    "Aileron_R": (WR + "aileron1_deg[1]", (1, 0, 0), (-60, 60)),
    "Elevator": (WR + "elevator1_deg[8]", (1, 0, 0), (-60, 60)),
    "Rudder": (WR + "rudder1_deg[10]", (0, 1, 0), (-60, 60)),
    # SAIL 18x10 turns clockwise seen from behind = about -Z (z points aft)
    "Propeller": ("sim/flightmodel2/engines/prop_rotation_angle_deg[0]", (0, 0, -1), (0, 360)),
}
PROP_DISC_DREF = "sim/flightmodel2/engines/prop_is_disc[0]"


def xp(v):
    """Blender (x, y fwd, z up) -> X-Plane (x right, y up, z aft)."""
    return (v[0], v[2], -v[1])


def lin_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def write_png(path, size, rows):
    """Plain RGBA PNG writer (rows top-down, bytes), so no colour management
    gets between the swatch values and the file."""
    import struct
    import zlib

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + bytes(r) for r in rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        f.write(chunk(b"IEND", b""))


def make_palette(names):
    """4x4 grid of 16 px swatches. Returns {material: (u, v) swatch centre}."""
    size, cell, grid = 64, 16, 4
    rows = [[0] * (size * 4) for _ in range(size)]   # rows[0] = top of the image
    uv = {}
    for i, name in enumerate(names):
        gx, gy = i % grid, i // grid                     # gy counts up from the bottom
        if name == DISC_MAT:
            rgba = DISC_RGBA
        else:
            col = bpy.data.materials[name].diffuse_color   # linear
            rgba = (lin_to_srgb(col[0]), lin_to_srgb(col[1]), lin_to_srgb(col[2]), 1.0)
        b = [round(c * 255) for c in rgba]
        for y in range(gy * cell, (gy + 1) * cell):
            row = rows[size - 1 - y]
            for x in range(gx * cell, (gx + 1) * cell):
                row[x * 4:x * 4 + 4] = b
        # OBJ8 t runs up from the bottom of the image
        uv[name] = ((gx + 0.5) * cell / size, (gy + 0.5) * cell / size)
    write_png(os.path.join(OUT, TEX_NAME), size, rows)
    return uv


class Batch:
    """Vertex pool and per-(group, material) triangle lists."""

    def __init__(self):
        self.verts, self.index = [], {}
        self.tris = {}            # (group, material) -> [vertex indices]

    def vert(self, p, n, uv):
        key = tuple(round(c, 5) for c in (*p, *n, *uv))
        i = self.index.get(key)
        if i is None:
            i = self.index[key] = len(self.verts)
            self.verts.append(key)
        return i

    def add_tri(self, group, mat, corners):
        lst = self.tris.setdefault((group, mat), [])
        # X-Plane's front faces wind the other way to Blender's
        lst.extend(reversed(corners))


def add_object(batch, obj, dg, uv):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nm = mw.to_3x3().inverted().transposed()
    cn = me.corner_normals
    group = obj.name if obj.name in ANIMS else "static"
    for tri in me.loop_triangles:
        mat = obj.material_slots[tri.material_index].material.name
        corners = []
        for loop in tri.loops:
            co = mw @ me.vertices[me.loops[loop].vertex_index].co
            n = (nm @ cn[loop].vector).normalized()
            corners.append(batch.vert(xp(co), xp(n), uv[mat]))
        batch.add_tri(group, mat, corners)
    ev.to_mesh_clear()
    return group


def add_prop_disc(batch, centre, radius, uv, segs=48):
    """Flat two-sided disc in the prop plane (X-Plane x-y plane)."""
    cx, cy, cz = centre
    for side, nz in ((0, -1.0), (1, 1.0)):
        c = batch.vert((cx, cy, cz), (0, 0, nz), uv)
        ring = [batch.vert((cx + radius * math.cos(a), cy + radius * math.sin(a), cz),
                           (0, 0, nz), uv)
                for a in (2 * math.pi * i / segs for i in range(segs))]
        for i in range(segs):
            a, b = ring[i], ring[(i + 1) % segs]
            tri = [c, a, b] if side else [c, b, a]
            batch.add_tri("prop_disc", DISC_MAT, tri)


def main():
    os.makedirs(OUT, exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in bpy.data.objects
            if o.type == "MESH" and o.users_collection
            and o.users_collection[0].name != "Scene Collection"]
    mats = sorted({s.material.name for o in objs for s in o.material_slots})
    uv = make_palette(mats + [DISC_MAT])

    batch = Batch()
    pivots = {}
    for o in sorted(objs, key=lambda o: o.name):
        g = add_object(batch, o, dg, uv)
        if g != "static":
            pivots[g] = xp(o.matrix_world.translation)
    prop_c = pivots["Propeller"]
    add_prop_disc(batch, (prop_c[0], prop_c[1], prop_c[2] - 0.004),
                  PROP_R, uv[DISC_MAT])

    # index buffer: static first, then each animated group, disc last
    order = ["static"] + sorted(ANIMS) + ["prop_disc"]
    idx, cmds = [], []
    for g in order:
        ranges = [(m, batch.tris[(g, m)]) for m in mats + [DISC_MAT] if (g, m) in batch.tris]
        if not ranges:
            continue
        lines = []
        for m, tri in ranges:
            if m == DISC_MAT:
                lines += ["ATTR_blend", "ATTR_no_shadow", "ATTR_shiny_rat 0"]
            else:
                lines.append(f"ATTR_shiny_rat {SHINY.get(m, 0.3):.2f}")
            lines.append(f"TRIS {len(idx)} {len(tri)}")
            idx.extend(tri)
        if g in ANIMS:
            dref, axis, (r1, r2) = ANIMS[g]
            p = pivots[g]
            head = ["ANIM_begin",
                    f"ANIM_trans {p[0]:.5f} {p[1]:.5f} {p[2]:.5f} {p[0]:.5f} {p[1]:.5f} {p[2]:.5f} 0 0 none"]
            if g == "Propeller":
                head.append(f"ANIM_hide 1 1 {PROP_DISC_DREF}")
            head += [f"ANIM_rotate {axis[0]} {axis[1]} {axis[2]} {r1} {r2} {r1} {r2} {dref}",
                     f"ANIM_trans {-p[0]:.5f} {-p[1]:.5f} {-p[2]:.5f} {-p[0]:.5f} {-p[1]:.5f} {-p[2]:.5f} 0 0 none"]
            lines = head + lines + ["ANIM_end"]
        elif g == "prop_disc":
            lines = ["ANIM_begin", f"ANIM_show 1 1 {PROP_DISC_DREF}"] + lines + ["ANIM_end"]
        cmds += lines

    path = os.path.join(OUT, OBJ_NAME)
    with open(path, "w", newline="\n") as f:
        f.write("A\n800\nOBJ\n\n")
        f.write("# Antons35 exterior, generated by tools/export_xplane_obj.py from model/antons35.blend\n")
        f.write("# origin = .acf reference point (firewall face, centreline, pod bottom); metres\n\n")
        f.write(f"TEXTURE {TEX_NAME}\n")
        f.write(f"POINT_COUNTS {len(batch.verts)} 0 0 {len(idx)}\n\n")
        for v in batch.verts:
            f.write("VT " + " ".join(f"{c:.5f}" for c in v) + "\n")
        f.write("\n")
        full = len(idx) - len(idx) % 10
        for i in range(0, full, 10):
            f.write("IDX10 " + " ".join(str(k) for k in idx[i:i + 10]) + "\n")
        for k in idx[full:]:
            f.write(f"IDX {k}\n")
        f.write("\nATTR_no_cull\n")
        for c in cmds:
            f.write(c + "\n")
    print(f"wrote {path}: {len(batch.verts)} vertices, {len(idx) // 3} triangles, "
          f"animated: {', '.join(sorted(pivots))}")


main()
