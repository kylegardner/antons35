#!/usr/bin/env python3
"""Build Anton's UAV (Antons35) X-Plane 12 .acf from the stock Laminar PA-18 Super Cub.

The Cub supplies a valid, flyable property set (high wing, single tractor prop,
taildragger, conventional tail). Every geometry, mass, engine and prop value that
matters is overwritten with Anton's measured numbers (docs/dimensions.md).

Usage:
    python3 make_acf.py "<X-Plane 12 root>" [output_dir]

Writes <output_dir>/Antons35.acf (default: <X-Plane 12>/Aircraft/Gardner Avionics/Antons35).
Also copies model/xplane/ (the exterior OBJ8, its palette texture and the menu icons)
into the aircraft folder; run tools/export_xplane_obj.py and make_xplane_icon.py first.
Open the result once in Plane Maker and File > Save so it rebuilds its geometry caches.

Coordinates: X-Plane feet. Reference point = firewall face, centreline, pod bottom.
+Z aft, +Y up, +X right. Wing/stab part_z is the root quarter-chord point.
"""
import math, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uav_dims as D  # shared airframe dimensions (station y aft, z up, metres)

FT = 1 / 0.3048          # metres -> feet
LB = 2.20462262          # kg -> lb

def m(v):  return v * FT

# ---------------------------------------------------------------- airframe data (metres / kg)
MTOW, FUEL = 15.0, 2.2
EMPTY = MTOW - FUEL                      # 12.8 kg
CG_Z, CG_Y = 0.300, 0.07                 # CG height ESTIMATE: wing now under the pod
CG_FWD, CG_AFT = 0.270, 0.300

# Pod sits on top of the wing (Anton): the flat-bottom chord line is below the pod bottom.
WING_LE_Z, WING_Y, INCID = D.WING_LE_Y, D.WING_BASE_Z, math.degrees(D.WING_INC)
W1_CHORD, W1_SEMI = D.WING_CHORD + D.SURF_CHORD, D.KINK_X   # wing + 100 mm flap/aileron plates
W2_CHORD, W2_SEMI, W2_DIHED = D.WING_CHORD, D.TIP_LEN, math.degrees(D.TIP_DIHEDRAL)
W1_ELS = 7                               # 0.203 m elements: flaps = 1..3, ailerons = 4..6
FLAP_ELS, AIL_ELS = (1, 2, 3), (4, 5, 6)
SURF_CRAT = D.SURF_CHORD / W1_CHORD

BOOM_Y = D.BOOM_Z
HS_Y = D.STAB_Z                          # stab plate under the boom
HS_LE_Z, HS_ROOT, HS_TIP, HS_SEMI = D.STAB_LE_Y, D.STAB_ROOT_C, D.STAB_TIP_C, D.STAB_SEMI
HS_TIP_LE_OFF = D.STAB_TE_Y - D.STAB_TIP_C - D.STAB_LE_Y   # TE straight
VS_Y = D.FIN_Z0                          # fin on top of the boom
VS_LE_Z, VS_ROOT, VS_TIP, VS_SEMI = D.FIN_LE_Y, D.FIN_ROOT_C, D.FIN_TIP_C, D.FIN_H
VS_TIP_LE_OFF = D.FIN_ROOT_C - D.FIN_TIP_C                 # hinge line vertical
ELEV_CHORD, RUDD_CHORD = D.ELEV_C, D.RUD_C

PROP_Z, PROP_Y, PROP_R = D.PROP_Y, D.THRUST_Z, D.PROP_R
ENG_HP, RPM_MAX, RPM_IDLE = 4.1, 8500.0, 1600.0

MAIN_X, MAIN_Z, POD_CLEAR, WHEEL_R = D.WHEEL_TRACK / 2, D.GEAR_Y, -D.GROUND_Z, D.WHEEL_D / 2
SKID_Z, SKID_TIP_Z = D.SKID_TIP           # lowest point of the skid plate
SKID_ROOT_Y = D.SKID_TOP_Z
AFL_WING = "Clark-Y (good propeller).afl"
AFL_TAIL = "Flat Plate (very thin).afl"
OBJ_FILE = "antons35.obj"                 # in <aircraft>/objects/
OBJ_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "model", "xplane")
# Plane Maker parts are kept for the flight model but not drawn (the OBJ is the look).
# invis + rmod = 1 is what Laminar's PA-18 uses on the parts its OBJs replace.
HIDDEN = ["_wing/0/", "_wing/1/", "_wing/2/", "_wing/3/", "_wing/8/", "_wing/9/", "_wing/10/",
          "_body/0/", "_body/21/", "_blad/0/"]

def qc_sweep(root, tip, semi, tip_le_off):
    """Quarter-chord sweep (deg) for a panel with the given LE offset at the tip."""
    d = (tip_le_off + 0.25 * tip) - 0.25 * root
    return math.degrees(math.atan2(d, semi))

# ---------------------------------------------------------------- acf helpers
class Acf:
    def __init__(self, path):
        self.head, self.props, self.tail = [], {}, []
        self.order = []
        section = "head"
        for line in open(path, encoding="utf-8", errors="surrogateescape"):
            line = line.rstrip("\n")
            if section == "head":
                self.head.append(line)
                if line == "PROPERTIES_BEGIN":
                    section = "props"
            elif section == "props":
                if line == "PROPERTIES_END":
                    section = "tail"; self.tail.append(line); continue
                k, _, v = line[2:].partition(" ")
                self.props[k] = v; self.order.append(k)
            else:
                self.tail.append(line)

    def set(self, k, v):
        if isinstance(v, float):
            v = f"{v:.9f}"
        if k not in self.props:
            self.order.append(k)
        self.props[k] = str(v)

    def drop(self, prefix):
        for k in [k for k in self.order if k.startswith(prefix)]:
            del self.props[k]
        self.order = [k for k in self.order if not k.startswith(prefix)]

    def copy_part(self, src, dst):
        self.drop(dst)
        for k in [k for k in self.order if k.startswith(src)]:
            self.set(dst + k[len(src):], self.props[k])

    def write(self, path):
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
            for l in self.head: f.write(l + "\n")
            for k in self.order: f.write(f"P {k} {self.props[k]}\n")
            for l in self.tail: f.write(l + "\n")

# ---------------------------------------------------------------- build
def build(xp_root, out_dir):
    src_dir = os.path.join(xp_root, "Aircraft", "Laminar Research", "Piper PA-18 Super Cub")
    a = Acf(os.path.join(src_dir, "PA-18-150.acf"))

    # identity
    for k, v in {"acf/_name": "Antons35", "acf/_descrip": "Anton's mag-survey UAV, DLE-35RA tractor, 15 kg MTOW (flight-test model)",
                 "acf/_author": "Kyle Gardner", "acf/_studio": "Gardner Avionics", "acf/_manufacturer": "Anton",
                 "acf/_ICAO": "UAV", "acf/_callsign": "Antons35", "acf/_tailnum": "ANT35",
                 "acf/_is_general_aviation": 0, "acf/_is_experimental": 1, "acf/_is_ultralight": 1}.items():
        a.set(k, v)

    # exterior = the Blender model (objects/antons35.obj, made by export_xplane_obj.py).
    # Its origin is the .acf reference point, so it is attached at 0,0,0. The Cub's
    # own objects are dropped.
    a.drop("_obja/"); a.set("_obja/count", 1)
    for k, v in {"_obj_flags": 24, "_v10_att_body": -1, "_v10_att_gear": -1, "_v10_att_wing": -1,
                 "_v10_att_file_stl": OBJ_FILE, "_v10_is_internal": 0, "_v10_steers_with_gear": 0,
                 "_v10_att_x_acf_prt_ref": 0.0, "_v10_att_y_acf_prt_ref": 0.0, "_v10_att_z_acf_prt_ref": 0.0,
                 "_v10_att_phi_ref": 0.0, "_v10_att_psi_ref": 0.0, "_v10_att_the_ref": 0.0}.items():
        a.set("_obja/0/" + k, v)

    # weights, CG, fuel (lb / ft)
    a.set("acf/_m_empty", EMPTY * LB); a.set("acf/_m_max", MTOW * LB)
    a.set("acf/_m_fuel_max_tot", FUEL * LB)
    a.set("acf/_m_fuel_xfer_start", 0.0)
    a.set("acf/_cgZ", m(CG_Z)); a.set("acf/_cgY", m(CG_Y))
    a.set("acf/_cgZ_fwd", m(CG_FWD)); a.set("acf/_cgZ_aft", m(CG_AFT))
    a.set("acf/_cgX_lft", -0.01); a.set("acf/_cgX_rgt", 0.01)
    for t, x in ((0, -0.03), (1, 0.03)):            # 3 L tank on the CG, split L/R
        a.set(f"acf/_tank_xyz/{t},0", m(x)); a.set(f"acf/_tank_xyz/{t},1", m(CG_Y)); a.set(f"acf/_tank_xyz/{t},2", m(CG_Z))
        a.set(f"acf/_tank_rat/{t}", 0.5); a.set(f"acf/_tank_rat_def/{t}", 0.5)

    # speeds (kt) – estimates
    for k, v in {"Vso": 20.0, "Vs": 22.0, "Vfe1": 40.0, "Vfem": 40.0, "Vno": 50.0, "Vne": 60.0}.items():
        a.set(f"acf/_{k}_kts", v)

    # engine: DLE-35RA
    a.set("acf/_power_max_limit", ENG_HP); a.set("_engn/0/_power_max_limit", ENG_HP)
    a.set("_engn/0/_type", "RCP_CRB")
    a.set("_engn/0/_RSC_max_pwr_ENGN", RPM_MAX); a.set("_engn/0/_RSC_redline_ENGN", RPM_MAX)
    for k, v in {"redline": RPM_MAX, "maxgreen": RPM_MAX, "mingreen": RPM_IDLE, "idlespeed": RPM_IDLE, "mingov_FLT": RPM_IDLE}.items():
        a.set(f"acf/_RSC_{k}_ENGN", v)
    a.set("_engn/0/_part_x", 0.0); a.set("_engn/0/_part_y", m(PROP_Y)); a.set("_engn/0/_part_z", m(PROP_Z))

    # prop: 18x10 fixed pitch, 2 blades
    a.set("_blad/0/_part_x", 0.0); a.set("_blad/0/_part_y", m(PROP_Y)); a.set("_blad/0/_part_z", m(PROP_Z))
    a.set("_blad/0/_semilen_SEG", m(PROP_R)); a.set("_blad/0/_Croot", m(0.040)); a.set("_blad/0/_Ctip", m(0.022))
    a.set("_prop/0/_num_blades", 2.0); a.set("_prop/0/_prop_type", 0)
    a.set("_prop/0/_des_rpm_prp", 8000.0); a.set("_prop/0/_des_kts_acf", 45.0)
    a.set("_prop/0/_prop_dir", 1.0)

    # ---- wing 1 (0 = left, 1 = right): flat inner wing with flaps + ailerons
    for w, side in ((0, -1), (1, 1)):
        p = f"_wing/{w}/"
        a.set(p + "_Croot", m(W1_CHORD)); a.set(p + "_Ctip", m(W1_CHORD))
        a.set(p + "_semilen_SEG", m(W1_SEMI)); a.set(p + "_els", W1_ELS)
        a.set(p + "_dihed_design", 0.0); a.set(p + "_sweep_design", 0.0)
        a.set(p + "_part_x", 0.0); a.set(p + "_part_y", m(WING_Y)); a.set(p + "_part_z", m(WING_LE_Z + 0.25 * W1_CHORD))
        for n in (1, 2, 3): a.set(p + f"_afl_file_{n}", AFL_WING)
        for i in range(10):
            a.set(p + f"_flap1/{i}", 1 if i in FLAP_ELS else 0)
            a.set(p + f"_ailn1/{i}", 1 if i in AIL_ELS else 0)
            a.set(p + f"_incidence/{i}", INCID)

    # ---- wing 2 (2 = left, 3 = right): 13.5 deg upturned tips, no surfaces
    for w, src, side in ((2, 0, -1), (3, 1, 1)):
        a.copy_part(f"_wing/{src}/", f"_wing/{w}/")
        p = f"_wing/{w}/"
        a.set(p + "_Croot", m(W2_CHORD)); a.set(p + "_Ctip", m(W2_CHORD))
        a.set(p + "_semilen_SEG", m(W2_SEMI)); a.set(p + "_els", 4)
        a.set(p + "_dihed_design", W2_DIHED)
        a.set(p + "_part_x", side * m(W1_SEMI)); a.set(p + "_part_z", m(WING_LE_Z + 0.25 * W2_CHORD))
        for i in range(10):
            a.set(p + f"_flap1/{i}", 0); a.set(p + f"_ailn1/{i}", 0)
        a.drop(p + "_geo_xyz/"); a.drop(p + "_locked/")

    a.set("acf/_flap1_cratR", SURF_CRAT); a.set("acf/_flap1_cratT", SURF_CRAT)
    a.set("acf/_flap1_dn/1", 15.0); a.set("acf/_flap1_dn/2", 30.0)
    a.set("acf/_ailn1_cratR", SURF_CRAT); a.set("acf/_ailn1_cratT", SURF_CRAT)
    a.set("acf/_ailn1_up", 20.0); a.set("acf/_ailn1_dn", 20.0)

    # ---- horizontal stab (8 = left, 9 = right), new carbon tail
    hs_sweep = qc_sweep(HS_ROOT, HS_TIP, HS_SEMI, HS_TIP_LE_OFF)
    for w, side in ((8, -1), (9, 1)):
        p = f"_wing/{w}/"
        a.set(p + "_Croot", m(HS_ROOT)); a.set(p + "_Ctip", m(HS_TIP)); a.set(p + "_semilen_SEG", m(HS_SEMI))
        a.set(p + "_sweep_design", hs_sweep); a.set(p + "_dihed_design", 0.0)
        a.set(p + "_part_x", 0.0); a.set(p + "_part_y", m(HS_Y)); a.set(p + "_part_z", m(HS_LE_Z + 0.25 * HS_ROOT))
        for n in (1, 2, 3): a.set(p + f"_afl_file_{n}", AFL_TAIL)
    a.set("acf/_elev1_cratR", ELEV_CHORD / HS_ROOT); a.set("acf/_elev1_cratT", ELEV_CHORD / HS_TIP)
    a.set("acf/_elev1_up", 20.0); a.set("acf/_elev1_dn", 20.0)

    # ---- vertical stab (10)
    p = "_wing/10/"
    a.set(p + "_Croot", m(VS_ROOT)); a.set(p + "_Ctip", m(VS_TIP)); a.set(p + "_semilen_SEG", m(VS_SEMI))
    a.set(p + "_sweep_design", qc_sweep(VS_ROOT, VS_TIP, VS_SEMI, VS_TIP_LE_OFF)); a.set(p + "_dihed_design", 90.0)
    a.set(p + "_part_x", 0.0); a.set(p + "_part_y", m(VS_Y)); a.set(p + "_part_z", m(VS_LE_Z + 0.25 * VS_ROOT))
    for n in (1, 2, 3): a.set(p + f"_afl_file_{n}", AFL_TAIL)
    a.set("acf/_rudd1_cratR", RUDD_CHORD / VS_ROOT); a.set("acf/_rudd1_cratT", RUDD_CHORD / VS_TIP)
    a.set("acf/_rudd1_lf", 25.0); a.set("acf/_rudd1_rt", 25.0)

    # ---- bodies: 0 = pod + engine, 21 = tail boom
    def box(halfw, yb, yt):
        mid = (yb + yt) / 2
        return [(0, yt), (halfw, yt), (halfw, mid), (halfw, yb), (0, yb), (-0.0, yb), (-halfw, yb), (-halfw, mid), (-halfw, yt), (-0.0, yt)]
    def ring(r, yc):
        return [(r * math.sin(t), yc + r * math.cos(t)) for t in [2 * math.pi * i / 9 for i in range(10)]]
    secs = D.pod_sections()                           # (station, width, bottom, top)
    pod = [(-0.15, box(0.04, 0.01, 0.13)), (-0.02, box(0.05, 0.0, 0.15))]
    pod += [(y, box(w / 2, b, t)) for y, w, b, t in secs]
    pod.insert(3, (0.25, box(D.POD_W / 2, 0.0, D.POD_H)))
    pod.append((D.POD_LEN + 0.005, pod[-1][1]))
    br, by = D.BOOM_D / 2, BOOM_Y
    boom = [(D.POD_LEN, ring(br, by)), (D.POD_LEN + 0.01, ring(br, by)),
            (D.BOOM_END_Y - 0.01, ring(br, by)), (D.BOOM_END_Y, ring(br, by))]
    for b, stations, cd, rad in ((0, pod, 0.25, 0.15), (21, boom, 0.10, 0.02)):
        p = f"_body/{b}/"
        a.drop(p + "_geo_xyz/")
        for s in range(20):
            for r in range(18):
                if s < len(stations) and r < 10:
                    z, pts = stations[s]; x, y = pts[r]
                else:
                    x = y = z = 0.0
                a.set(p + f"_geo_xyz/{s},{r},0", m(x)); a.set(p + f"_geo_xyz/{s},{r},1", m(y)); a.set(p + f"_geo_xyz/{s},{r},2", m(z))
        a.set(p + "_s_dim", len(stations)); a.set(p + "_r_dim", 10)
        a.set(p + "_part_x", 0.0); a.set(p + "_part_y", 0.0); a.set(p + "_part_z", 0.0)
        a.set(p + "_part_cd", cd); a.set(p + "_part_rad", m(rad))
    a.set("_body/0/_descrip", "pod"); a.set("_body/21/_descrip", "boom"); a.set("_body/21/_engn_for_body", -1)

    # ---- gear: bow-leg mains + tail skid (modelled as a tiny unbraked wheel)
    leg = POD_CLEAR - WHEEL_R
    w = MTOW * LB
    for g, x in ((0, -MAIN_X), (1, MAIN_X)):
        p = f"_gear/{g}/"
        a.set(p + "_gear_type", 2); a.set(p + "_gear_x", m(x)); a.set(p + "_gear_y", 0.0); a.set(p + "_gear_z", m(MAIN_Z))
        a.set(p + "_leg_len", m(leg)); a.set(p + "_latE", 0.0); a.set(p + "_tire_radius", m(WHEEL_R))
        a.set(p + "_tire_swidth", m(0.03)); a.set(p + "_tire_psi", 30.0); a.set(p + "_gear_brakes", 0)
        a.set(p + "_strut_preload_frc", 0.25 * w); a.set(p + "_strut_max_wgt_frc", 0.9 * w)
        a.set(p + "_strut_preload_def", m(0.005)); a.set(p + "_strut_max_wgt_def", m(0.02)); a.set(p + "_damp", 0.15 * w)
    p = "_gear/2/"
    tail_leg = SKID_ROOT_Y - SKID_TIP_Z - 0.01   # to the bottom of the skid plate (tiny 10 mm "wheel")
    a.set(p + "_gear_type", 2); a.set(p + "_gear_x", 0.0); a.set(p + "_gear_y", m(SKID_ROOT_Y)); a.set(p + "_gear_z", m(SKID_Z))
    a.set(p + "_leg_len", m(tail_leg)); a.set(p + "_tire_radius", m(0.01)); a.set(p + "_tire_swidth", m(0.01))
    a.set(p + "_gear_brakes", 0); a.set(p + "_steerdeg_lospeed", 0.0); a.set(p + "_steerdeg_hispeed", 0.0)
    a.set(p + "_strut_preload_frc", 0.03 * w); a.set(p + "_strut_max_wgt_frc", 0.2 * w)
    a.set(p + "_strut_preload_def", m(0.003)); a.set(p + "_strut_max_wgt_def", m(0.01)); a.set(p + "_damp", 0.05 * w)

    for p in HIDDEN:
        a.set(p + "_part_specs_invis", 1); a.set(p + "_part_specs_rmod", 1)

    os.makedirs(out_dir, exist_ok=True)
    obj_dir = os.path.join(out_dir, "objects")
    os.makedirs(obj_dir, exist_ok=True)
    for f in (OBJ_FILE, "antons35_palette.png"):
        shutil.copyfile(os.path.join(OBJ_SRC, f), os.path.join(obj_dir, f))
    for f in ("Antons35_icon11.png", "Antons35_icon11_thumb.png"):
        src = os.path.join(OBJ_SRC, f)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(out_dir, f))
    out = os.path.join(out_dir, "Antons35.acf")
    a.write(out)
    print("wrote", out)
    print(f"  wing area {2*(W1_CHORD*W1_SEMI + W2_CHORD*W2_SEMI):.3f} m2, hstab qc sweep {hs_sweep:.1f} deg")
    return out

if __name__ == "__main__":
    xp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(xp, "Aircraft", "Gardner Avionics", "Antons35")
    build(xp, out)
