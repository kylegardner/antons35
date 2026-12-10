"""Build a 3D model of Anton's UAV in Blender from docs/dimensions.md.

Run headless from the repo root:
    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
        --python tools/build_blender_model.py

Outputs (in model/):
    antons35.blend   the scene, one object per part, control surfaces with
                     their origins on the hinge lines
    antons35.obj/.mtl  mesh export (modifiers applied)
    renders/*.jpg    preview renders (overview.jpg is the 2x2 sheet)

Axes (Blender units = metres):
    origin = firewall face, on the centreline, at the pod bottom (same origin
    as the Plane Maker build sheet)
    +X right wing, +Y forward (nose), +Z up. Fuselage station (mm aft of the
    firewall, as in the docs) is -Y.
The script works in station coordinates (y = distance aft) and flips Y once,
in mesh_object(). The OBJ is exported Y-up, -Z forward, which is X-Plane's
axis convention (x right, y up, z aft), so the numbers line up with the .acf.
The model sits in level flight attitude (pod bottom horizontal).
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "model")
RENDERS = os.path.join(OUT, "renders")
NO_RENDER = "--no-render" in sys.argv

# ----------------------------------------------------------------------------
# Dimensions (metres). Source: docs/dimensions.md. ESTIMATE = not measured.
# ----------------------------------------------------------------------------
# Wing
WING_LE_Y = 0.155          # LE aft of firewall
WING_CHORD = 0.340
WING_TC = 0.14             # flat-bottom section, ~48 mm thick
WING_INC = math.radians(1.5)
KINK_X = 1.420             # inner panel ends, tip panel starts
TIP_LEN = 0.514            # along the tip panel
TIP_DIHEDRAL = math.radians(13.5)
# Pod sits on top of the wing (photos 1147-1161, 1224): wing upper surface
# meets the pod bottom. Chord line at the LE is set so the wing top ~ Z 0.
WING_BASE_Z = -0.046
SURF_CHORD = 0.100         # flaps / ailerons hung behind the TE
SURF_THK = 0.004
FLAP_SPAN = (0.200, 0.800)
AIL_SPAN = (0.810, 1.420)

# Pod
POD_LEN = 0.770
POD_W = 0.175
POD_H = 0.220
POD_CONE_START = 0.490     # last ~0.28 m tapers to the boom

# Boom and tail
BOOM_D = 0.020
BOOM_Z = 0.150             # boom centreline height (ESTIMATE)
BOOM_END_Y = 1.950
STAB_LE_Y = 1.570
STAB_ROOT_C = 0.365
STAB_TIP_C = 0.200
STAB_SEMI = 0.325
STAB_STRAIGHT = 0.110      # LE straight for the centre 0.11 m each side
ELEV_C = 0.135
TAIL_THK = 0.006           # carbon sandwich plates
FIN_H = 0.410
FIN_ROOT_C = 0.345
FIN_TIP_C = 0.200
RUD_C = 0.135

# Engine and prop (DLE35, SAIL 18x10)
THRUST_Z = 0.060           # thrust line above pod bottom (photo 1307)
PROP_Y = -0.160
PROP_R = 0.2286            # 18 in diameter
PROP_PITCH = 0.254         # 10 in

# Landing gear (ESTIMATES)
GEAR_Y = 0.090             # bow leg station
GEAR_HALF_TRACK = 0.170
WHEEL_D = 0.095
WHEEL_W = 0.030
GROUND_Z = -0.240          # ground below pod bottom at the mains
SKID_Y = 1.900


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def mesh_object(name, verts, faces, col, mat=None, smooth=False, origin=None):
    """Create an object from raw verts/faces. If origin is given, the mesh is
    shifted so the object's origin sits there (used for hinge lines)."""
    # station coords (y aft) -> Blender (y forward)
    verts = [(v[0], -v[1], v[2]) for v in verts]
    if origin is not None:
        origin = (origin[0], -origin[1], origin[2])
        o = Vector(origin)
        verts = [tuple(Vector(v) - o) for v in verts]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    obj = bpy.data.objects.new(name, me)
    if origin is not None:
        obj.location = origin
    col.objects.link(obj)
    if mat:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    # Recalculate normals outward.
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return obj


def loft(sections, closed=True, cap=True):
    """Loft a list of equal-length point rings into verts/faces."""
    n = len(sections[0])
    verts = [v for sec in sections for v in sec]
    faces = []
    for s in range(len(sections) - 1):
        a, b = s * n, (s + 1) * n
        rng = n if closed else n - 1
        for i in range(rng):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    if cap:
        faces.append(tuple(range(n - 1, -1, -1)))
        last = (len(sections) - 1) * n
        faces.append(tuple(range(last, last + n)))
    return verts, faces


def plate(outline, z_or_axis_fn, thickness):
    """Extrude a 2D outline (list of (u, v)) into a thin plate. The mapping
    function turns (u, v, w) into a 3D point, w across the thickness."""
    top = [z_or_axis_fn(u, v, thickness / 2) for u, v in outline]
    bot = [z_or_axis_fn(u, v, -thickness / 2) for u, v in outline]
    return loft([bot, top], closed=True, cap=True)


def box(name, cx, cy, cz, sx, sy, sz, col, mat, bevel=0.0):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(cx + x * hx, cy + y * hy, cz + z * hz)
         for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
         (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    obj = mesh_object(name, v, f, col, mat)
    if bevel:
        add_bevel(obj, bevel)
    return obj


def add_bevel(obj, width, segments=3):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    return m


def cylinder(name, p0, p1, r, col, mat, segs=32, r1=None, smooth=True):
    """Cylinder (or cone if r1 given) between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    axis = (p1 - p0).normalized()
    helper = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(helper).normalized()
    w = axis.cross(u).normalized()
    r1 = r if r1 is None else r1
    rings = []
    for p, rad in ((p0, r), (p1, r1)):
        rings.append([p + (u * math.cos(t) + w * math.sin(t)) * rad
                      for t in (2 * math.pi * i / segs for i in range(segs))])
    verts, faces = loft(rings)
    obj = mesh_object(name, verts, faces, col, mat)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = len(poly.vertices) == 4
    return obj


def material(name, color, rough=0.5, metal=0.0, weave=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    mat.diffuse_color = (*color, 1)  # this is what the OBJ/MTL export keeps
    if weave:
        # Procedural woven-fabric look for the renders only.
        coord = nt.nodes.new("ShaderNodeTexCoord")
        chk = nt.nodes.new("ShaderNodeTexChecker")
        chk.inputs["Scale"].default_value = weave[2]
        chk.inputs["Color1"].default_value = (*weave[0], 1)
        chk.inputs["Color2"].default_value = (*weave[1], 1)
        nt.links.new(coord.outputs["Object"], chk.inputs["Vector"])
        nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ----------------------------------------------------------------------------
# Airfoil: Clark Y-like flat bottom, scaled to 14 % t/c.
# ----------------------------------------------------------------------------
CLARK_X = [0, .0125, .025, .05, .075, .1, .15, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1]
CLARK_U = [.035, .0545, .065, .079, .088, .095, .104, .1095, .1150, .1135, .1055,
           .0950, .0805, .0615, .0395, .0270, .0012]
CLARK_L = [.035, .0165, .011, .005, .0025, .001, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]


def airfoil_ring():
    """Closed ring of (chord fraction, thickness fraction) points, TE->upper->
    LE->lower->TE, flat bottom at 0."""
    k = WING_TC / max(CLARK_U)
    upper = [(x, y * k) for x, y in zip(CLARK_X, CLARK_U)]
    lower = [(x, y * k) for x, y in zip(CLARK_X, CLARK_L)]
    ring = list(reversed(upper)) + lower[1:-1]
    return ring


def wing_point(c, t, s):
    """Wing surface point. c = chord fraction, t = height above flat bottom
    (fraction of chord), s = signed span station: |s| <= KINK_X on the flat
    inner panel, beyond that distance along the 13.5 deg tip panel."""
    cc = c * WING_CHORD
    tz = t * WING_CHORD
    # 1.5 deg nose-up incidence about the LE
    y = WING_LE_Y + cc * math.cos(WING_INC) + tz * math.sin(WING_INC)
    z = WING_BASE_Z - cc * math.sin(WING_INC) + tz * math.cos(WING_INC)
    sign = 1 if s >= 0 else -1
    a = abs(s)
    if a <= KINK_X:
        return (sign * a, y, z)
    d = a - KINK_X
    zoff = z - WING_BASE_Z
    x = KINK_X + d * math.cos(TIP_DIHEDRAL) - zoff * math.sin(TIP_DIHEDRAL)
    zz = WING_BASE_Z + d * math.sin(TIP_DIHEDRAL) + zoff * math.cos(TIP_DIHEDRAL)
    return (sign * x, y, zz)


def te_point(s):
    """Trailing-edge point (bottom of the TE) at span station s."""
    return Vector(wing_point(1.0, 0.0, s))


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def build():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"

    M = {
        "aramid": material("Aramid_carbon", (0.42, 0.38, 0.18), 0.45,
                           weave=((0.55, 0.48, 0.18), (0.10, 0.10, 0.09), 120)),
        "carbon": material("Carbon", (0.03, 0.03, 0.035), 0.25,
                           weave=((0.05, 0.05, 0.055), (0.015, 0.015, 0.018), 150)),
        "surface": material("Carbon_surfaces", (0.05, 0.05, 0.055), 0.3),
        "alu": material("Aluminium", (0.75, 0.75, 0.77), 0.3, metal=1.0),
        "muffler": material("Muffler_white", (0.85, 0.85, 0.83), 0.5),
        "wood": material("Prop_wood", (0.72, 0.47, 0.25), 0.45),
        "black": material("Black_plastic", (0.02, 0.02, 0.02), 0.6),
        "rubber": material("Tyre_rubber", (0.015, 0.015, 0.015), 0.9),
        "lid": material("Avionics_lid", (0.05, 0.05, 0.06), 0.5),
    }

    c_air = collection("Airframe")
    c_ctl = collection("Control_surfaces")
    c_eng = collection("Engine_prop")
    c_gear = collection("Landing_gear")

    # --- Wing ---------------------------------------------------------------
    ring = airfoil_ring()
    tip = KINK_X + TIP_LEN
    stations = sorted({-tip, -KINK_X - 0.06, -KINK_X, -1.0, -0.5, 0.0,
                       0.5, 1.0, KINK_X, KINK_X + 0.06, tip})
    sections = [[wing_point(c, t, s) for c, t in ring] for s in stations]
    v, f = loft(sections)
    wing = mesh_object("Wing", v, f, c_air, M["aramid"])
    for p in wing.data.polygons:
        p.use_smooth = True

    # --- Flaps and ailerons: 4 mm plates behind the TE, origin on hinge -----
    def surface(name, s0, s1):
        def pt(sx, frac, w):
            base = te_point(sx)
            # continue the wing's chord line aft by frac * SURF_CHORD
            dy = frac * SURF_CHORD * math.cos(WING_INC)
            dz = -frac * SURF_CHORD * math.sin(WING_INC)
            return (base.x, base.y + dy, base.z + dz + SURF_THK / 2 + w)
        outline = [(s0, 0), (s1, 0), (s1, 1), (s0, 1)]
        v, f = plate(outline, lambda u, vv, w: pt(u, vv, w), SURF_THK)
        hinge = tuple(te_point((s0 + s1) / 2) + Vector((0, 0, SURF_THK / 2)))
        obj = mesh_object(name, v, f, c_ctl, M["surface"], origin=hinge)
        return obj

    surface("Flap_R", FLAP_SPAN[0], FLAP_SPAN[1])
    surface("Flap_L", -FLAP_SPAN[1], -FLAP_SPAN[0])
    surface("Aileron_R", AIL_SPAN[0], AIL_SPAN[1])
    surface("Aileron_L", -AIL_SPAN[1], -AIL_SPAN[0])

    # --- Pod ----------------------------------------------------------------
    def rect(y, w, h, zc):
        return [(-w / 2, y, zc - h / 2), (w / 2, y, zc - h / 2),
                (w / 2, y, zc + h / 2), (-w / 2, y, zc + h / 2)]

    pod_secs = [rect(0.0, POD_W, POD_H, POD_H / 2),
                rect(POD_CONE_START, POD_W, POD_H, POD_H / 2)]
    # taper to the boom: bottom rises and sides close in faster than the top
    tip_w, tip_h = 0.034, 0.034
    for k in (0.35, 0.7, 1.0):
        y = POD_CONE_START + k * (POD_LEN - POD_CONE_START)
        w = POD_W + (tip_w - POD_W) * k ** 0.8
        bot = 0.0 + (BOOM_Z - tip_h / 2) * k ** 0.9
        top = POD_H + (BOOM_Z + tip_h / 2 - POD_H) * k
        pod_secs.append(rect(y, w, top - bot, (top + bot) / 2))
    v, f = loft(pod_secs)
    pod = mesh_object("Pod", v, f, c_air, M["aramid"])
    add_bevel(pod, 0.012, 3)

    # dark avionics lid on top of the pod (GPS puck mount, photos 1147/1305)
    box("Pod_lid", 0, 0.26, POD_H + 0.002, 0.11, 0.40, 0.004, c_air, M["lid"], 0.001)
    cylinder("GPS_puck", (0, 0.30, POD_H + 0.004), (0, 0.30, POD_H + 0.018),
             0.035, c_air, M["black"])

    # --- Boom ---------------------------------------------------------------
    cylinder("Tail_boom", (0, POD_LEN - 0.10, BOOM_Z), (0, BOOM_END_Y, BOOM_Z),
             BOOM_D / 2, c_air, M["carbon"], segs=24)

    # --- Horizontal stab + elevator ----------------------------------------
    stab_te = STAB_LE_Y + STAB_ROOT_C
    hinge_y = stab_te - ELEV_C
    stab_z = BOOM_Z - BOOM_D / 2 - TAIL_THK / 2   # plate under the boom
    tip_le = stab_te - STAB_TIP_C
    stab_outline = [(-STAB_SEMI, tip_le), (-STAB_STRAIGHT, STAB_LE_Y),
                    (STAB_STRAIGHT, STAB_LE_Y), (STAB_SEMI, tip_le),
                    (STAB_SEMI, hinge_y), (-STAB_SEMI, hinge_y)]
    v, f = plate(stab_outline, lambda u, vv, w: (u, vv, stab_z + w), TAIL_THK)
    mesh_object("H_stab", v, f, c_air, M["carbon"])
    elev_outline = [(-STAB_SEMI, hinge_y), (STAB_SEMI, hinge_y),
                    (STAB_SEMI, stab_te), (-STAB_SEMI, stab_te)]
    v, f = plate(elev_outline, lambda u, vv, w: (u, vv, stab_z + w), TAIL_THK)
    mesh_object("Elevator", v, f, c_ctl, M["surface"], origin=(0, hinge_y, stab_z))

    # --- Fin + rudder (hinge line vertical, TE in line with the elevator) ---
    fin_z0 = BOOM_Z + BOOM_D / 2
    fin_le = stab_te - FIN_ROOT_C
    rud_hinge = stab_te - RUD_C
    fin_tip_le = stab_te - FIN_TIP_C
    fin_outline = [(fin_le, 0), (fin_tip_le, FIN_H), (rud_hinge, FIN_H), (rud_hinge, 0)]
    v, f = plate(fin_outline, lambda u, vv, w: (w, u, fin_z0 + vv), TAIL_THK)
    mesh_object("V_fin", v, f, c_air, M["carbon"])
    rud_outline = [(rud_hinge, 0), (rud_hinge, FIN_H), (stab_te, FIN_H), (stab_te, 0)]
    v, f = plate(rud_outline, lambda u, vv, w: (w, u, fin_z0 + vv), TAIL_THK)
    mesh_object("Rudder", v, f, c_ctl, M["surface"], origin=(0, rud_hinge, fin_z0))

    # tail mount block on the boom
    box("Tail_mount", 0, STAB_LE_Y + 0.14, BOOM_Z, 0.03, 0.10, 0.03, c_air, M["black"], 0.003)

    # --- Tail skid: short carbon strip under the stab ----------------------
    skid_top = stab_z - TAIL_THK / 2
    skid_v = []
    for w in (-0.006, 0.006):
        skid_v += [(w, SKID_Y - 0.06, skid_top), (w, SKID_Y - 0.02, skid_top),
                   (w, SKID_Y + 0.02, skid_top - 0.075), (w, SKID_Y - 0.005, skid_top - 0.08)]
    skid_f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh_object("Tail_skid", skid_v, skid_f, c_gear, M["carbon"])

    # --- Engine (DLE35, upright cylinder, twin canister mufflers) ----------
    box("Engine_crankcase", 0, -0.075, THRUST_Z + 0.005, 0.07, 0.07, 0.075,
        c_eng, M["alu"], 0.008)
    for i, x in enumerate((-0.03, 0.03)):  # standoffs to the firewall
        for z in (THRUST_Z - 0.025, THRUST_Z + 0.035):
            cylinder(f"Engine_standoff_{i}_{z:.2f}", (x, -0.045, z), (x, 0.0, z),
                     0.004, c_eng, M["alu"], segs=12)
    cyl_y = -0.080
    cylinder("Engine_cylinder", (0, cyl_y, THRUST_Z + 0.04), (0, cyl_y, THRUST_Z + 0.135),
             0.024, c_eng, M["alu"])
    for k in range(8):
        z = THRUST_Z + 0.055 + k * 0.01
        cylinder(f"Engine_fin_{k}", (0, cyl_y, z), (0, cyl_y, z + 0.004),
                 0.040, c_eng, M["alu"], segs=24)
    box("Engine_head", 0, cyl_y, THRUST_Z + 0.142, 0.075, 0.07, 0.018, c_eng, M["alu"], 0.006)
    for side, x in (("L", -0.022), ("R", 0.022)):
        cylinder(f"Muffler_{side}", (x, -0.025, THRUST_Z + 0.06), (x, -0.025, THRUST_Z + 0.20),
                 0.0135, c_eng, M["muffler"], segs=20)
    box("Muffler_body", 0, -0.028, THRUST_Z + 0.07, 0.07, 0.035, 0.06, c_eng, M["alu"], 0.006)
    cylinder("Prop_shaft_hub", (0, -0.11, THRUST_Z), (0, PROP_Y + 0.012, THRUST_Z),
             0.018, c_eng, M["alu"])

    # --- Prop: spinner/nut + two twisted blades (separate object) ----------
    cylinder("Spinner", (0, PROP_Y - 0.008, THRUST_Z), (0, PROP_Y - 0.045, THRUST_Z),
             0.022, c_eng, M["black"], r1=0.012)
    blade_secs = []
    radii = [0.025 + (PROP_R - 0.025) * i / 12 for i in range(13)]
    for r in radii:
        frac = (r - 0.025) / (PROP_R - 0.025)
        chord = 0.042 - 0.018 * frac
        if frac > 0.92:
            chord *= 1 - (frac - 0.92) * 4
        thick = max(0.010 * (1 - frac) + 0.0025, 0.002)
        beta = math.atan(PROP_PITCH / (2 * math.pi * r))
        sec = []
        for c, t in ((0.5, 0), (0.15, 0.5), (-0.25, 0.5), (-0.5, 0),
                     (-0.25, -0.5), (0.15, -0.5)):
            # local: c along chord (+ = leading edge), t across thickness
            lc, lt = c * chord, t * thick
            # blade at angle beta to the rotation plane (X-Z plane at PROP_Y)
            xx = lc * math.cos(beta) + lt * math.sin(beta)
            yy = -lc * math.sin(beta) + lt * math.cos(beta)
            sec.append((xx, yy, r))
        blade_secs.append(sec)
    v1, f1 = loft(blade_secs)
    # second blade: rotate 180 deg about the prop axis (Y)
    v2 = [(-x, y, -z) for x, y, z in v1]
    n = len(v1)
    verts = [(x, PROP_Y + y, THRUST_Z + z) for x, y, z in v1 + v2]
    faces = f1 + [tuple(i + n for i in face) for face in f1]
    prop = mesh_object("Propeller", verts, faces, c_eng, M["wood"],
                       origin=(0, PROP_Y, THRUST_Z))
    for p in prop.data.polygons:
        p.use_smooth = True
    # turn the blades so they're not hidden behind the cylinder in renders
    prop.rotation_euler = (0, math.radians(20), 0)
    # SAIL 18x10 turns clockwise seen from behind (build sheet)
    prop["rotation"] = "CW from behind"

    # --- Main gear: carbon bow leg + wheels ---------------------------------
    axle_z = GROUND_Z + WHEEL_D / 2
    bow_pts = []
    for i in range(41):
        # semi-elliptical arch from one axle, up over the pod, down to the other
        a = math.pi * i / 40
        x = -GEAR_HALF_TRACK * math.cos(a)
        z = axle_z + (0.0 - axle_z) * math.sin(a) ** 0.6
        bow_pts.append(Vector((x, GEAR_Y, z)))
    # cross-section: flat carbon strip 30 mm wide x 6 mm
    sec_w, sec_t = 0.030, 0.006
    rings = []
    for i, p in enumerate(bow_pts):
        t = (bow_pts[min(i + 1, 40)] - bow_pts[max(i - 1, 0)]).normalized()
        nrm = Vector((0, 1, 0)).cross(t).normalized()
        rings.append([p + Vector((0, dy, 0)) + nrm * dn
                      for dy, dn in ((-sec_w / 2, -sec_t / 2), (sec_w / 2, -sec_t / 2),
                                     (sec_w / 2, sec_t / 2), (-sec_w / 2, sec_t / 2))])
    v, f = loft(rings)
    mesh_object("Main_gear_bow", v, f, c_gear, M["carbon"])
    for side, sx in (("L", -1), ("R", 1)):
        x = sx * (GEAR_HALF_TRACK + 0.022)
        cylinder(f"Wheel_{side}", (x - WHEEL_W / 2, GEAR_Y, axle_z),
                 (x + WHEEL_W / 2, GEAR_Y, axle_z), WHEEL_D / 2, c_gear, M["rubber"], segs=32)
        cylinder(f"Wheel_hub_{side}", (x - WHEEL_W / 2 - 0.002, GEAR_Y, axle_z),
                 (x + WHEEL_W / 2 + 0.002, GEAR_Y, axle_z), 0.02, c_gear, M["alu"], segs=16)
        cylinder(f"Axle_{side}", (sx * GEAR_HALF_TRACK, GEAR_Y, axle_z), (x, GEAR_Y, axle_z),
                 0.003, c_gear, M["alu"], segs=8)
    for o in c_gear.objects:
        if o.name.startswith("Wheel_") and not o.name.startswith("Wheel_hub"):
            add_bevel(o, 0.008, 3)

    return M


# ----------------------------------------------------------------------------
# Render and export
# ----------------------------------------------------------------------------
def setup_render():
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.50, 0.64, 0.82, 1)
    bg.inputs["Strength"].default_value = 0.9

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.5
    sun.angle = math.radians(5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(40), math.radians(15), math.radians(-30))
    scene.collection.objects.link(so)



def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


VIEWS = {
    # name: (location, ortho scale or None for perspective, fixed rotation)
    "three_quarter": ((-3.3, 2.4, 1.6), None, None),
    "side": ((-6.0, -0.85, 0.05), 2.7, (90, 0, -90)),
    "top": ((0.0, -0.85, 6.0), 4.2, (0, 0, 0)),
    "front": ((0.0, 6.0, 0.08), 4.2, (90, 0, 180)),
    "rear_quarter": ((3.0, -4.8, 1.3), None, None),
}


def render_views():
    os.makedirs(RENDERS, exist_ok=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    paths = []
    for name, (loc, ortho, rot) in VIEWS.items():
        cam.location = loc
        if ortho:
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = ortho
            cam.rotation_euler = [math.radians(a) for a in rot]
        else:
            cam_data.type = "PERSP"
            cam_data.lens = 50
            look_at(cam, (0, -0.75, 0.0))
        p = os.path.join(RENDERS, f"{name}.jpg")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    return paths


def contact_sheet(paths, out):
    """2x2 sheet: [three-quarter | top] over [side | front]."""
    import numpy as np
    imgs = []
    for p in paths[:4]:
        im = bpy.data.images.load(p)
        w, h = im.size
        imgs.append(np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4))
    h, w = imgs[0].shape[:2]
    upper = np.concatenate([imgs[0], imgs[2]], axis=1)
    lower = np.concatenate([imgs[1], imgs[3]], axis=1)
    sheet = np.concatenate([lower, upper], axis=0)   # Blender rows run bottom-up
    img = bpy.data.images.new("sheet", 2 * w, 2 * h, alpha=True)
    img.pixels[:] = sheet.ravel()
    img.filepath_raw = out
    img.file_format = "JPEG"
    img.save()


def main():
    os.makedirs(OUT, exist_ok=True)
    build()
    setup_render()

    # Export the aircraft only (camera and lights excluded).
    bpy.ops.object.select_all(action="DESELECT")
    for col in bpy.data.collections:
        for o in col.objects:
            o.select_set(True)
    bpy.ops.wm.obj_export(filepath=os.path.join(OUT, "antons35.obj"),
                          export_selected_objects=True, apply_modifiers=True,
                          export_materials=True, forward_axis="NEGATIVE_Z", up_axis="Y")

    if not NO_RENDER:
        paths = render_views()
        contact_sheet(paths, os.path.join(RENDERS, "overview.jpg"))

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "antons35.blend"), compress=True)
    print("Built model in", OUT)


main()
