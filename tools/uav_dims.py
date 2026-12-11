"""Anton's UAV: airframe dimensions and wing geometry, shared by
build_blender_model.py (3D model) and make_drawings.py (3-view PDF).

Units are metres. Station coordinates: origin at the firewall face, on the
centreline, at the pod bottom; x = right wing, y = distance AFT of the
firewall, z = up. Source: docs/dimensions.md. ESTIMATE = not measured.
"Anton" = measured by Anton on the rev A drawings (2026-12-11).
"""

import math

# ----------------------------------------------------------------------------
# Dimensions (metres). Source: docs/dimensions.md. ESTIMATE = not measured.
# ----------------------------------------------------------------------------
# Wing
WING_LE_Y = 0.155          # LE aft of firewall
WING_CHORD = 0.355         # Anton S17 (was 0.340)
WING_TC = 0.14             # flat-bottom section, ~48 mm thick
WING_INC = math.radians(1.5)
KINK_X = 1.420             # inner panel ends, tip panel starts
TIP_LEN = 0.514            # along the tip panel
TIP_DIHEDRAL = math.radians(13.5)
# Pod sits ON TOP of the wing (Anton S21): wing upper surface meets the pod
# bottom. Chord line at the LE is 52 mm below the pod bottom (Anton D3).
WING_BASE_Z = -0.052
SURF_CHORD = 0.100         # flaps / ailerons hung behind the TE
SURF_THK = 0.004
FLAP_SPAN = (0.200, 0.800)
AIL_SPAN = (0.810, 1.420)

# Pod
POD_LEN = 0.715            # Anton S2 (was 0.770)
POD_W = 0.140              # Anton T8 (was 0.175)
POD_H = 0.220
POD_CONE_START = 0.530     # Anton S3; tail cone ~0.19-0.20 m long (T15)

# Boom and tail
BOOM_D = 0.025             # Anton S14 (was 0.020)
BOOM_Z = 0.060             # boom centreline above pod bottom, Anton S13 (was 0.150)
BOOM_END_Y = 1.950
STAB_LE_Y = 1.570
STAB_ROOT_C = 0.365
STAB_TIP_C = 0.210         # Anton T12 (was 0.200)
STAB_SEMI = 0.325
STAB_STRAIGHT = 0.100      # LE straight for the centre 0.20 m (Anton T11)
ELEV_C = 0.140             # Anton T14 (was 0.135)
TAIL_THK = 0.006           # carbon sandwich plates
FIN_H = 0.410
FIN_ROOT_C = 0.345
FIN_TIP_C = 0.200
RUD_C = 0.135
FIN_LE_OFF = 0.0           # fin root LE aft of the tailplane LE, Anton D7 (was 0.020)

# Engine and prop (DLE35, SAIL 18x10)
THRUST_Z = 0.060           # thrust line above pod bottom (photo 1307)
PROP_Y = -0.185            # prop disc ahead of firewall, Anton S22 (was -0.160)
PROP_R = 0.2286            # 18 in diameter
PROP_PITCH = 0.254         # 10 in
MUFFLER_TOP_Z = 0.230      # Anton S25 (was 0.260)

# Landing gear (Anton)
GEAR_Y = 0.000             # axle station = firewall face, S26 (was 0.090)
WHEEL_D = 0.125            # S28 (was 0.095)
WHEEL_W = 0.030
WHEEL_TRACK = 0.500        # wheel centres, T9/F10 (was 0.384)
GEAR_HALF_TRACK = WHEEL_TRACK / 2 - 0.022   # bow end (axle stub 22 mm)
GEAR_BOW_W, GEAR_BOW_T = 0.040, 0.008       # carbon bow section, F13 (was 30 x 6)
GROUND_Z = -0.275          # pod bottom 275 above ground, S27/F11 (was 0.240)
# Tail skid (Anton's photo, 2026-12-11): a vertical white corrugated-plastic
# plate ~250 x 85 mm with a raked front edge and rounded rear, glued into a
# ~25 mm carbon channel that Velcros to the underside of the tailplane.
SKID_Y = 1.650             # skid front edge station, S15 (was 1.900)
SKID_DEPTH = 0.120         # total drop below the stab, S15 "120" (strip + plate)
SKID_STRIP_H = 0.030       # carbon channel + Velcro
SKID_STRIP = (0.009, 0.253)  # channel fore/aft extent from the skid front
SKID_PLATE_T = 0.004
# plate outline (aft of the front edge, down from the channel), metres
SKID_PROFILE = [(0.000, 0.000), (0.050, 0.068), (0.080, 0.075), (0.112, 0.080),
                (0.160, 0.085), (0.212, 0.085), (0.237, 0.075), (0.248, 0.056),
                (0.248, 0.000)]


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
    return wing_point(1.0, 0.0, s)




def pod_sections():
    """Pod cross-sections (station y, width, bottom z, top z): a box to
    POD_CONE_START, then a cone whose bottom rises and sides close in to the
    boom faster than the top comes down."""
    tip_w = tip_h = BOOM_D + 0.014
    secs = [(0.0, POD_W, 0.0, POD_H), (POD_CONE_START, POD_W, 0.0, POD_H)]
    for k in (0.35, 0.7, 1.0):
        y = POD_CONE_START + k * (POD_LEN - POD_CONE_START)
        w = POD_W + (tip_w - POD_W) * k ** 0.8
        bot = (BOOM_Z - tip_h / 2) * k ** 0.9
        top = POD_H + (BOOM_Z + tip_h / 2 - POD_H) * k
        secs.append((y, w, bot, top))
    return secs


# Derived tail geometry
STAB_TE_Y = STAB_LE_Y + STAB_ROOT_C
ELEV_HINGE_Y = STAB_TE_Y - ELEV_C
STAB_Z = BOOM_Z - BOOM_D / 2 - TAIL_THK / 2      # plate under the boom
FIN_Z0 = BOOM_Z + BOOM_D / 2                     # fin root on top of the boom
FIN_LE_Y = STAB_LE_Y + FIN_LE_OFF
FIN_TE_Y = FIN_LE_Y + FIN_ROOT_C                # 20 mm ahead of the elevator TE
RUD_HINGE_Y = FIN_TE_Y - RUD_C
SKID_TOP_Z = STAB_Z - TAIL_THK / 2
SKID_LEN = max(x for x, z in SKID_PROFILE)
_plate_k = (SKID_DEPTH - SKID_STRIP_H) / max(z for x, z in SKID_PROFILE)


def skid_outline():
    """Skid plate outline as (station y, height z), closed along the channel."""
    z0 = SKID_TOP_Z - SKID_STRIP_H
    return [(SKID_Y + x, z0 - z * _plate_k) for x, z in SKID_PROFILE]


# lowest point of the skid (ground contact in the tail-down attitude)
SKID_TIP = min(((y, z) for y, z in skid_outline()), key=lambda p: (p[1], -p[0]))
