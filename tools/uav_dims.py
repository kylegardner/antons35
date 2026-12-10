"""Anton's UAV: airframe dimensions and wing geometry, shared by
build_blender_model.py (3D model) and make_drawings.py (3-view PDF).

Units are metres. Station coordinates: origin at the firewall face, on the
centreline, at the pod bottom; x = right wing, y = distance AFT of the
firewall, z = up. Source: docs/dimensions.md. ESTIMATE = not measured.
"""

import math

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
    tip_w, tip_h = 0.034, 0.034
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
FIN_LE_Y = STAB_TE_Y - FIN_ROOT_C
RUD_HINGE_Y = STAB_TE_Y - RUD_C
