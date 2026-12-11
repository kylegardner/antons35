"""Dimensioned 3-view drawing of Anton's UAV, for checking and markup.

Draws side, top and front views (plus tail and nose details) from the same
dimensions the Blender model uses (tools/uav_dims.py), labels every dimension
with an ID, and lists them on the last page with space for corrections.

    python tools/make_drawings.py          # needs matplotlib

Writes docs/antons35-3view.pdf (A3 landscape, views at 1:10 / 1:5 when
printed at 100 %).
"""

import math
import os
import sys
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Circle, Rectangle, Arc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uav_dims import *  # noqa: E402,F401

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PDF = os.path.join(REPO, "docs", "antons35-3view.pdf")
RENDER = os.path.join(REPO, "model", "renders", "three_quarter.jpg")
PNG_DIR = os.environ.get("PNG_DIR")          # optional per-page PNGs for checking

A3 = (420.0, 297.0)                          # mm, landscape
MM = 1 / 25.4
LINE = "#111111"
COL = {"A": "#7a2c9e",   # measured by Anton on the rev A drawings
       "M": "#1f4fb4",   # measured from photos / tape
       "K": "#127a3a",   # given or confirmed by Kyle
       "E": "#d0322a"}   # estimate: still to confirm
STATUS_TXT = {"A": "measured by Anton", "M": "measured (photos/tape)",
              "K": "given / confirmed by Kyle", "E": "ESTIMATE - still to confirm"}
REV = "B"
# rev A value for everything Anton changed, plus open questions (Notes column)
NOTES = {
    "S2": "rev A 770", "S3": "rev A 490", "S13": "rev A 150", "S14": "rev A 20",
    "S15": "rev A 1900 / ~80; plate shape from Anton's skid photo", "S17": "rev A 340; top view still says 340 - check",
    "S22": "rev A 160", "S25": "rev A 260", "S26": "rev A 90", "S27": "rev A 240; front view 265",
    "S28": "rev A 95", "T4": "Anton: 355 on the list, 340 left on the top view",
    "T8": "rev A 175", "T9": "rev A 384", "T11": "rev A 220", "T12": "rev A 200",
    "T14": "rev A 135", "S12": "rev A 135 (Anton T14)", "T15": "rev A ~280", "T16": "not answered", "F5": "rev A 175",
    "F10": "rev A 384", "F11": "rev A 240; 265 written on front view, 275 on list",
    "F12": "rev A 71; 120 is tail-down on the ground (~106 with the pod level)", "F13": "rev A 30 x 6",
    "D3": "rev A 46; 50 on detail sheet, 52 on list", "D4": "Anton put a '?' here",
    "D5": "Anton put a '?' here", "D7": "rev A 20; fin TE now 20 ahead of elevator TE",
    "D11": "confirmed", "D12": "confirmed", "S21": "confirmed",
}

DIMS = []                # (id, view, description, value text, status)


def mm(v):
    return v * 1000.0


# ----------------------------------------------------------------------------
# Page and drawing helpers (all drawing coordinates in aircraft mm)
# ----------------------------------------------------------------------------
def new_page(title, subtitle=""):
    fig = plt.figure(figsize=(A3[0] * MM, A3[1] * MM))
    # border
    fig.add_artist(Rectangle((8 / A3[0], 8 / A3[1]), 1 - 16 / A3[0], 1 - 16 / A3[1],
                             transform=fig.transFigure, fill=False, lw=1.0, color=LINE))
    fig.text(14 / A3[0], 1 - 17 / A3[1], title, fontsize=16, weight="bold", va="top")
    if subtitle:
        fig.text(14 / A3[0], 1 - 25 / A3[1], subtitle, fontsize=9, va="top", color="#444")
    title_block(fig)
    return fig


def title_block(fig):
    x0, y0, w, h = 268, 8, 144, 22
    fig.add_artist(Rectangle((x0 / A3[0], y0 / A3[1]), w / A3[0], h / A3[1],
                             transform=fig.transFigure, fill=False, lw=1.0, color=LINE))
    t = lambda x, y, s, **k: fig.text(x / A3[0], y / A3[1], s, **{"fontsize": 7, "va": "bottom", **k})
    t(x0 + 2, y0 + 15, "ANTON'S UAV (DLE35, 3.84 m span)", weight="bold", fontsize=8)
    t(x0 + 2, y0 + 9, f"Rev {REV} - Anton's measurements applied - {date.today().isoformat()}")
    t(x0 + 2, y0 + 3, "All dimensions in mm. Datum: firewall face / centreline / pod bottom")
    # legend
    lx = 14
    for i, (k, c) in enumerate(COL.items()):
        fig.text((lx + i * 52) / A3[0], 12 / A3[1], "■ " + STATUS_TXT[k], color=c,
                 fontsize=7.5, va="bottom")
    fig.text(lx / A3[0], 17 / A3[1],
             "Purple = Anton's measurement (rev A markup). Red = still an estimate. "
             "Dimension IDs (S1, T1 ...) are listed on the last pages.",
             fontsize=7.5, va="bottom", style="italic")


def view_axes(fig, rect_mm, xlim, ylim):
    """Axes placed at rect_mm (x, y, w, h on the paper). The limits are given
    in aircraft mm; the caller picks them so the scale is exact."""
    x, y, w, h = rect_mm
    ax = fig.add_axes((x / A3[0], y / A3[1], w / A3[0], h / A3[1]))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    return ax


def scaled_axes(fig, rect_mm, scale, centre):
    """Axes at a true print scale (1:scale) centred on aircraft point centre."""
    x, y, w, h = rect_mm
    cx, cy = centre
    return view_axes(fig, rect_mm, (cx - w * scale / 2, cx + w * scale / 2),
                     (cy - h * scale / 2, cy + h * scale / 2))


def poly(ax, pts, fill="none", lw=0.9, ls="-", color=LINE, z=2, closed=True):
    ax.add_patch(Polygon(pts, closed=closed, fill=fill != "none",
                         facecolor=fill if fill != "none" else "none",
                         edgecolor=color, lw=lw, ls=ls, zorder=z))


def line(ax, a, b, lw=0.8, ls="-", color=LINE, z=2):
    ax.plot([a[0], b[0]], [a[1], b[1]], lw=lw, ls=ls, color=color, zorder=z,
            solid_capstyle="butt")


def rect(ax, x0, y0, x1, y1, **k):
    poly(ax, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **k)


def centreline(ax, a, b):
    line(ax, a, b, lw=0.4, ls=(0, (12, 3, 2, 3)), color="#777")


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def dim(ax, ident, view, desc, p1, p2, off, status, text=None, value=None,
        fs=7, tpos=0.5):
    """Linear dimension between p1 and p2 (aircraft mm), drawn offset by `off`
    (mm, perpendicular to p1->p2, + = left of the direction p1->p2)."""
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    a = (x1 + nx * off, y1 + ny * off)
    b = (x2 + nx * off, y2 + ny * off)
    c = COL[status]
    ext = math.copysign(min(abs(off) * 0.06 + 8, 40), off)
    for p, q in ((p1, a), (p2, b)):
        gap = math.copysign(4, off)
        line(ax, (p[0] + nx * gap, p[1] + ny * gap),
             (q[0] + nx * ext * 0.4, q[1] + ny * ext * 0.4), lw=0.35, color=c, z=3)
    ax.annotate("", xy=a, xytext=b, zorder=4,
                arrowprops=dict(arrowstyle="<|-|>", color=c, lw=0.6,
                                mutation_scale=6, shrinkA=0, shrinkB=0))
    if value is None:
        value = f"{L:.0f}"
    label = f"{ident}  {text or value}"
    ang = math.degrees(math.atan2(uy, ux))
    if ang > 90.5 or ang < -89.5:
        ang -= 180
    mx = a[0] + (b[0] - a[0]) * tpos
    my = a[1] + (b[1] - a[1]) * tpos
    ax.text(mx, my, label, rotation=ang, rotation_mode="anchor", ha="center",
            va="bottom" if off >= 0 else "top", fontsize=fs, color=c, zorder=5,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    DIMS.append((ident, view, desc, text or value, status))


def note(ax, ident, view, desc, xy, xytext, txt, status, fs=7, ha="left", value=None):
    """Leader note pointing at xy."""
    c = COL[status]
    ax.annotate(f"{ident}  {txt}", xy=xy, xytext=xytext, fontsize=fs, color=c, ha=ha,
                va="center", zorder=5,
                arrowprops=dict(arrowstyle="-|>", color=c, lw=0.5, mutation_scale=6),
                bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.85))
    DIMS.append((ident, view, desc, value or txt, status))


def angle_dim(ax, ident, view, desc, centre, r, a0, a1, status, txt, tdir=None, fs=7,
              text_xy=None, value=None):
    c = COL[status]
    ax.add_patch(Arc(centre, 2 * r, 2 * r, theta1=a0, theta2=a1, color=c, lw=0.6, zorder=4))
    am = math.radians((a0 + a1) / 2 if tdir is None else tdir)
    tx, ty = text_xy or (centre[0] + (r + 12) * math.cos(am), centre[1] + (r + 12) * math.sin(am))
    ax.text(tx, ty,
            f"{ident}  {txt}", color=c, fontsize=fs, ha="left", va="center", zorder=5,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    DIMS.append((ident, view, desc, value or txt, status))


def cg_mark(ax, x, y, r=14):
    ax.add_patch(Circle((x, y), r, fill=False, color=LINE, lw=0.7, zorder=6))
    for a0 in (0, 180):
        ax.add_patch(Polygon([(x, y)] + [(x + r * math.cos(math.radians(a)),
                                          y + r * math.sin(math.radians(a)))
                                         for a in range(a0, a0 + 91, 10)],
                             closed=True, fc=LINE, ec="none", zorder=6))


def scale_bar(ax, x, y, length, label):
    for i in range(int(length // 100)):
        rect(ax, x + i * 100, y, x + (i + 1) * 100, y + 8,
             fill=LINE if i % 2 == 0 else "white", lw=0.5)
    ax.text(x, y + 14, label, fontsize=6.5, color="#444")
    ax.text(x + length, y - 4, f"{length:.0f} mm", fontsize=6, ha="right", va="top", color="#444")


# ----------------------------------------------------------------------------
# Geometry in aircraft mm
# ----------------------------------------------------------------------------
TIP_S = KINK_X + TIP_LEN
RING = airfoil_ring()


def wing_pts(s):
    return [tuple(mm(v) for v in wing_point(c, t, s)) for c, t in RING]


def panel_proj(s0, s1, ix, iy):
    pts = [(p[ix], p[iy]) for p in wing_pts(s0) + wing_pts(s1)]
    return hull(pts)


TE_Y = mm(WING_LE_Y + WING_CHORD * math.cos(WING_INC))
AXLE_Z = mm(GROUND_Z + WHEEL_D / 2)
WHEEL_X = mm(GEAR_HALF_TRACK + 0.022)
TIP_X = mm(KINK_X + TIP_LEN * math.cos(TIP_DIHEDRAL))


# ----------------------------------------------------------------------------
# Views
# ----------------------------------------------------------------------------
def draw_side(ax, detail=None):
    """Left side view: x = station aft (mm), y = height (mm)."""
    # ground and datum
    line(ax, (-300, mm(GROUND_Z)), (2050, mm(GROUND_Z)), lw=0.4, ls="--", color="#999")
    centreline(ax, (-260, mm(THRUST_Z)), (80, mm(THRUST_Z)))
    # wing root section (with tip section dashed behind)
    tip = [(p[1], p[2]) for p in wing_pts(TIP_S)]
    poly(ax, tip, ls=(0, (4, 2)), lw=0.5, color="#666")
    poly(ax, [(p[1], p[2]) for p in wing_pts(0.0)], fill="#f1edd8")
    # flap (100 mm plate behind the TE, on the chord line)
    te = tuple(mm(v) for v in te_point(0.5))
    dy, dz = mm(SURF_CHORD) * math.cos(WING_INC), -mm(SURF_CHORD) * math.sin(WING_INC)
    poly(ax, [(te[1], te[2]), (te[1] + dy, te[2] + dz), (te[1] + dy, te[2] + dz + 4),
              (te[1], te[2] + 4)], fill="#555")
    # pod
    secs = [(mm(y), mm(b), mm(t)) for y, w, b, t in pod_sections()]
    poly(ax, [(y, t) for y, b, t in secs] + [(y, b) for y, b, t in reversed(secs)],
         fill="#e9e3c4", z=3)
    # boom
    rect(ax, mm(POD_LEN) - 20, mm(BOOM_Z - BOOM_D / 2), mm(BOOM_END_Y), mm(BOOM_Z + BOOM_D / 2),
         fill="#333", z=2)
    # stab + elevator (edge-on)
    rect(ax, mm(STAB_LE_Y), mm(STAB_Z - TAIL_THK / 2), mm(ELEV_HINGE_Y), mm(STAB_Z + TAIL_THK / 2),
         fill="#333")
    rect(ax, mm(ELEV_HINGE_Y), mm(STAB_Z - TAIL_THK / 2), mm(STAB_TE_Y), mm(STAB_Z + TAIL_THK / 2),
         fill="#888")
    # fin + rudder
    fz0, fz1 = mm(FIN_Z0), mm(FIN_Z0 + FIN_H)
    poly(ax, [(mm(FIN_LE_Y), fz0), (mm(FIN_TE_Y - FIN_TIP_C), fz1), (mm(RUD_HINGE_Y), fz1),
              (mm(RUD_HINGE_Y), fz0)], fill="#d9d9d9")
    rect(ax, mm(RUD_HINGE_Y), fz0, mm(FIN_TE_Y), fz1, fill="#bdbdbd")
    # skid
    s0, s1 = SKID_STRIP
    rect(ax, mm(SKID_Y + s0), mm(SKID_TOP_Z - SKID_STRIP_H), mm(SKID_Y + s1), mm(SKID_TOP_Z),
         fill="#333")
    poly(ax, [(mm(y), mm(z)) for y, z in skid_outline()], fill="white")
    # engine
    tz = mm(THRUST_Z)
    rect(ax, -110, tz - 32.5, -40, tz + 42.5, fill="#dcdcdc")          # crankcase
    rect(ax, -104, tz + 40, -56, tz + 135, fill="#dcdcdc")             # cylinder
    for k in range(8):
        z = tz + 55 + k * 10
        rect(ax, -120, z, -40, z + 4, fill="#cfcfcf", lw=0.4)
    rect(ax, -117.5, tz + 133, -42.5, tz + 151, fill="#dcdcdc")       # head
    rect(ax, -38.5, tz + 60, -11.5, mm(MUFFLER_TOP_Z), fill="white")            # muffler
    rect(ax, -45.5, tz + 40, -10.5, tz + 100, fill="#dcdcdc", lw=0.6)  # muffler body
    line(ax, (-45, tz - 25), (0, tz - 25), lw=1.2, color="#999")       # standoffs
    line(ax, (-45, tz + 35), (0, tz + 35), lw=1.2, color="#999")
    rect(ax, mm(PROP_Y) + 12, tz - 18, -110, tz + 18, fill="#dcdcdc")  # hub
    poly(ax, [(mm(PROP_Y) - 8, tz - 22), (mm(PROP_Y) - 8, tz + 22), (mm(PROP_Y) - 45, tz + 12),
              (mm(PROP_Y) - 45, tz - 12)], fill="#222")                 # spinner
    pr = mm(PROP_R)
    poly(ax, [(mm(PROP_Y) - 6, tz - pr), (mm(PROP_Y) + 6, tz - pr), (mm(PROP_Y) + 6, tz + pr),
              (mm(PROP_Y) - 6, tz + pr)], fill="#d8b48a", lw=0.6)
    # gear
    rect(ax, mm(GEAR_Y - GEAR_BOW_W / 2), AXLE_Z, mm(GEAR_Y + GEAR_BOW_W / 2), 0, fill="#333")
    ax.add_patch(Circle((mm(GEAR_Y), AXLE_Z), mm(WHEEL_D) / 2, fc="#222", ec=LINE, lw=0.8, zorder=3))
    ax.add_patch(Circle((mm(GEAR_Y), AXLE_Z), 20, fc="#bbb", ec=LINE, lw=0.5, zorder=3))
    # firewall line
    line(ax, (0, -10), (0, mm(POD_H) + 10), lw=1.4)
    cg_mark(ax, mm(0.300), 120)


def side_dims(ax):
    v = "Side"
    tz = mm(THRUST_Z)
    gz = mm(GROUND_Z)
    top = mm(POD_H)
    # along the top
    dim(ax, "S1", v, "Firewall to wing LE", (0, top), (mm(WING_LE_Y), top), 40, "K")
    dim(ax, "S2", v, "Pod length, firewall to tail-cone tip", (0, top), (mm(POD_LEN), top), 95, "A")
    dim(ax, "S3", v, "Firewall to start of tail-cone taper", (0, top), (mm(POD_CONE_START), top),
        67, "A")
    ax.text(330, 170, "CG  S4  300 from firewall (fuel tank on CG)", fontsize=6.5, ha="center",
            color=COL["K"], va="bottom", zorder=7,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    DIMS.append(("S4", v, "Firewall to CG (fuel tank on the CG)", "300", "K"))
    dim(ax, "S5", v, "Firewall to tailplane LE", (0, mm(FIN_Z0 + FIN_H)),
        (mm(STAB_LE_Y), mm(FIN_Z0 + FIN_H)), 60, "K")
    dim(ax, "S6", v, "Firewall to tailplane TE (rudder TE is 20 further forward)", (0, mm(FIN_Z0 + FIN_H)),
        (mm(STAB_TE_Y), mm(FIN_Z0 + FIN_H)), 100, "K")
    dim(ax, "S7", v, "Fin tip chord (incl. rudder)", (mm(FIN_TE_Y - FIN_TIP_C), mm(FIN_Z0 + FIN_H)),
        (mm(FIN_TE_Y), mm(FIN_Z0 + FIN_H)), 25, "M")
    # fin
    dim(ax, "S8", v, "Fin height above boom", (mm(FIN_TE_Y), mm(FIN_Z0)),
        (mm(FIN_TE_Y), mm(FIN_Z0 + FIN_H)), -40, "M")
    dim(ax, "S9", v, "Fin root chord (incl. rudder)", (mm(FIN_LE_Y), mm(FIN_Z0)),
        (mm(FIN_TE_Y), mm(FIN_Z0)), 30, "M", tpos=0.35)
    dim(ax, "S10", v, "Rudder chord", (mm(RUD_HINGE_Y), mm(FIN_Z0 + FIN_H * 0.55)),
        (mm(FIN_TE_Y), mm(FIN_Z0 + FIN_H * 0.55)), 0.001, "M")
    # tailplane underneath
    dim(ax, "S11", v, "Tailplane root chord (incl. elevator)", (mm(STAB_LE_Y), mm(STAB_Z)),
        (mm(STAB_TE_Y), mm(STAB_Z)), -150, "K")
    dim(ax, "S12", v, "Elevator chord", (mm(ELEV_HINGE_Y), mm(STAB_Z)), (mm(STAB_TE_Y), mm(STAB_Z)),
        -110, "A")
    dim(ax, "S13", v, "Boom centreline height above pod bottom", (1300, 0), (1300, mm(BOOM_Z)),
        30, "A")
    line(ax, (mm(POD_LEN), 0), (1310, 0), lw=0.35, ls=":", color=COL["A"])
    note(ax, "S14", v, "Boom outside diameter", (1150, mm(BOOM_Z + BOOM_D / 2)), (1080, 260),
         f"boom OD {mm(BOOM_D):.0f}", "A", value=f"{mm(BOOM_D):.0f}")
    note(ax, "S15", v, "Tail skid: front station / plate length / depth below stab",
         (mm(SKID_TIP[0]), mm(SKID_TIP[1])), (2000, -120),
         f"skid plate from {mm(SKID_Y):.0f}, {mm(SKID_LEN):.0f} long, {mm(SKID_DEPTH):.0f} below the stab", "A",
         value=f"{mm(SKID_Y):.0f} / {mm(SKID_LEN):.0f} long / {mm(SKID_DEPTH):.0f} deep")
    # pod
    dim(ax, "S16", v, "Pod height", (495, 0), (495, top), 0.001, "M",
        tpos=0.3)
    # wing
    dim(ax, "S17", v, "Wing chord (no flap)", (mm(WING_LE_Y), -60), (TE_Y, -60), -60, "A")
    te = tuple(mm(v) for v in te_point(0.5))
    dim(ax, "S18", v, "Flap / aileron chord (behind wing TE)", (te[1], -60),
        (te[1] + mm(SURF_CHORD), -60), -60, "K")
    note(ax, "S19", v, "Wing thickness / airfoil", (300, -10), (620, -270),
         "wing max thickness 48 (14 %), flat bottom", "M", value="48 (14 %)")
    note(ax, "S20", v, "Wing incidence to pod bottom / boom", (460, -50), (700, -190),
         "incidence 1.5° (TE down)", "K", value="1.5°")
    note(ax, "S21", v, "Wing vertical position: pod sits ON TOP of the wing (wing top = pod bottom)",
         (230, -2), (-280, 420),
         "pod sits on top of the wing (confirmed by Anton)",
         "A", value="pod on top")
    # engine / prop
    dim(ax, "S22", v, "Prop disc ahead of firewall", (mm(PROP_Y), mm(GROUND_Z) - 45), (0, mm(GROUND_Z) - 45), 0.001, "A")
    line(ax, (40, 0), (40, tz), lw=0.5, color=COL["M"])
    ax.text(48, tz / 2, "S23  60", fontsize=7, color=COL["M"], va="center")
    DIMS.append(("S23", v, "Thrust line above pod bottom", "60", "M"))
    dim(ax, "S24", v, "Prop diameter (SAIL 18x10)", (mm(PROP_Y), tz - mm(PROP_R)),
        (mm(PROP_Y), tz + mm(PROP_R)), 60, "K")
    note(ax, "S25", v, "Muffler top above pod bottom", (-25, mm(MUFFLER_TOP_Z)), (-260, 330),
         f"muffler top {mm(MUFFLER_TOP_Z):.0f}", "A", value=f"{mm(MUFFLER_TOP_Z):.0f}")
    # gear
    dim(ax, "S26", v, "Main gear (wheel axle) aft of firewall", (0, gz), (mm(GEAR_Y) + 0.001, gz), -18, "A", text="0 (axle at firewall)")
    dim(ax, "S27", v, "Pod bottom height above ground (level attitude)", (mm(GEAR_Y) + 90, gz),
        (mm(GEAR_Y) + 90, 0), -0.001, "A")
    note(ax, "S28", v, "Main wheel diameter", (mm(GEAR_Y) + 30, AXLE_Z - 30), (230, -330),
         f"wheel dia {mm(WHEEL_D):.0f}", "A", value=f"{mm(WHEEL_D):.0f}")


def draw_top(ax):
    """Plan view, nose up: x = span (mm, right wing to the right), y = -station."""
    Y = lambda s: -s
    centreline(ax, (0, 260), (0, -2050))
    # wing panels
    for sgn in (1, -1):
        for s0, s1 in ((0.0, KINK_X), (KINK_X, TIP_S)):
            pts = panel_proj(sgn * s0, sgn * s1, 0, 1)
            poly(ax, [(x, Y(y)) for x, y in pts], fill="#f1edd8")
        for a, b in (FLAP_SPAN, AIL_SPAN):
            rect(ax, sgn * mm(a), Y(TE_Y), sgn * mm(b), Y(TE_Y + mm(SURF_CHORD)), fill="#777")
        line(ax, (sgn * mm(KINK_X), Y(mm(WING_LE_Y))), (sgn * mm(KINK_X), Y(TE_Y)), lw=0.5,
             ls="--")
    # pod
    secs = [(mm(y), mm(w) / 2) for y, w, b, t in pod_sections()]
    poly(ax, [(w, Y(y)) for y, w in secs] + [(-w, Y(y)) for y, w in reversed(secs)],
         fill="#e9e3c4", z=3)
    rect(ax, -55, Y(60), 55, Y(460), fill="#555", z=3)                 # lid
    ax.add_patch(Circle((0, Y(300)), 35, fc="#222", ec=LINE, lw=0.5, zorder=3))
    # boom, tail
    rect(ax, -10, Y(mm(POD_LEN)), 10, Y(mm(BOOM_END_Y)), fill="#333", z=2)
    so = [(-mm(STAB_SEMI), mm(STAB_TE_Y - STAB_TIP_C)), (-mm(STAB_STRAIGHT), mm(STAB_LE_Y)),
          (mm(STAB_STRAIGHT), mm(STAB_LE_Y)), (mm(STAB_SEMI), mm(STAB_TE_Y - STAB_TIP_C)),
          (mm(STAB_SEMI), mm(ELEV_HINGE_Y)), (-mm(STAB_SEMI), mm(ELEV_HINGE_Y))]
    poly(ax, [(x, Y(y)) for x, y in so], fill="#d9d9d9")
    rect(ax, -mm(STAB_SEMI), Y(mm(ELEV_HINGE_Y)), mm(STAB_SEMI), Y(mm(STAB_TE_Y)), fill="#bdbdbd")
    rect(ax, -3, Y(mm(FIN_LE_Y)), 3, Y(mm(FIN_TE_Y)), fill="#333", z=4)
    # engine, prop
    rect(ax, -35, Y(-110), 35, Y(-40), fill="#dcdcdc")
    ax.add_patch(Circle((0, Y(-80)), 40, fc="#cfcfcf", ec=LINE, lw=0.6, zorder=3))
    for x in (-22, 22):
        ax.add_patch(Circle((x, Y(-25)), 13.5, fc="white", ec=LINE, lw=0.6, zorder=4))
    pr = mm(PROP_R)
    poly(ax, [(-pr, Y(mm(PROP_Y)) + 8), (pr, Y(mm(PROP_Y)) + 8), (pr, Y(mm(PROP_Y)) - 8),
              (-pr, Y(mm(PROP_Y)) - 8)], fill="#d8b48a", lw=0.6)
    # gear
    rect(ax, -mm(GEAR_HALF_TRACK), Y(mm(GEAR_Y - GEAR_BOW_W / 2)), mm(GEAR_HALF_TRACK), Y(mm(GEAR_Y + GEAR_BOW_W / 2)),
         fill="#333", z=1)
    for sgn in (1, -1):
        rect(ax, sgn * WHEEL_X - 15, Y(mm(GEAR_Y - WHEEL_D / 2)), sgn * WHEEL_X + 15,
             Y(mm(GEAR_Y + WHEEL_D / 2)), fill="#222")
    cg_mark(ax, 0, Y(300), r=16)


def top_dims(ax):
    v = "Top"
    Y = lambda s: -s
    le, te = Y(mm(WING_LE_Y)), Y(TE_Y)
    dim(ax, "T1", v, "Wingspan, tip to tip (projected)", (-TIP_X, le), (TIP_X, le), 150, "K", tpos=0.22)
    dim(ax, "T2", v, "Kink (end of flat panel / start of tip panel) from centreline",
        (0, le), (mm(KINK_X), le), 75, "K")
    dim(ax, "T3", v, "Tip panel projected length", (mm(KINK_X), le), (TIP_X, le), 75, "K")
    dim(ax, "T4", v, "Wing chord (no flap)", (-TIP_X, le), (-TIP_X, te), 40, "A")
    s_te = Y(TE_Y + mm(SURF_CHORD))
    for ident, name, (a, b), o in (("T5", "Flap", FLAP_SPAN, 40), ("T6", "Aileron", AIL_SPAN, 110)):
        dim(ax, ident + "a", v, f"{name} inboard end from centreline", (0, s_te), (mm(a), s_te),
            -o, "K")
        dim(ax, ident + "b", v, f"{name} outboard end from centreline", (0, s_te), (mm(b), s_te),
            -(o + 35), "K")
    dim(ax, "T7", v, "Flap / aileron chord", (-mm(AIL_SPAN[1]), te), (-mm(AIL_SPAN[1]), s_te),
        -40, "K")
    dim(ax, "T8", v, "Pod width", (-mm(POD_W) / 2, Y(0)), (mm(POD_W) / 2, Y(0)), 270, "A")
    dim(ax, "T9", v, "Main wheel track (wheel centres)", (-WHEEL_X, Y(mm(GEAR_Y))),
        (WHEEL_X, Y(mm(GEAR_Y))), 210, "A", tpos=0.15)
    # tail
    dim(ax, "T10", v, "Tailplane span", (-mm(STAB_SEMI), Y(mm(STAB_TE_Y))),
        (mm(STAB_SEMI), Y(mm(STAB_TE_Y))), -60, "M")
    dim(ax, "T11", v, "Tailplane straight-LE centre section width",
        (-mm(STAB_STRAIGHT), Y(mm(STAB_LE_Y))), (mm(STAB_STRAIGHT), Y(mm(STAB_LE_Y))), 30, "A")
    dim(ax, "T12", v, "Tailplane tip chord (incl. elevator)",
        (mm(STAB_SEMI), Y(mm(STAB_TE_Y - STAB_TIP_C))), (mm(STAB_SEMI), Y(mm(STAB_TE_Y))), 40, "A")
    dim(ax, "T13", v, "Tailplane root chord (incl. elevator)",
        (-mm(STAB_SEMI), Y(mm(STAB_LE_Y))), (-mm(STAB_SEMI), Y(mm(STAB_TE_Y))), -40, "K")
    dim(ax, "T14", v, "Elevator chord (full span)", (mm(STAB_SEMI), Y(mm(ELEV_HINGE_Y))),
        (mm(STAB_SEMI), Y(mm(STAB_TE_Y))), 85, "A")
    note(ax, "T15", v, "Pod tail cone shape (plan): tapers to the boom over the last ~200 mm",
         (-30, Y(640)), (-600, Y(850)), "tail cone tapers over last ~200", "A", value="~200 taper", ha="right")
    note(ax, "T16", v, "Avionics lid / GPS position", (-40, Y(300)), (-600, Y(700)),
         "GPS puck on lid (position approx., not yet measured)", "E", value="approx.", ha="right")


def draw_front(ax):
    """Front view (looking aft at the nose): x = span, with the aircraft's
    right wing on the LEFT of the page; y = height."""
    X = lambda x: -x
    line(ax, (-2100, mm(GROUND_Z)), (2100, mm(GROUND_Z)), lw=0.4, ls="--", color="#999")
    centreline(ax, (0, -280), (0, 650))
    # tail behind
    rect(ax, -mm(STAB_SEMI), mm(STAB_Z - TAIL_THK / 2), mm(STAB_SEMI), mm(STAB_Z + TAIL_THK / 2),
         fill="#999", z=1)
    rect(ax, -3, mm(FIN_Z0), 3, mm(FIN_Z0 + FIN_H), fill="#999", z=1)
    # wing panels
    for sgn in (1, -1):
        for s0, s1 in ((0.0, KINK_X), (KINK_X, TIP_S)):
            pts = panel_proj(sgn * s0, sgn * s1, 0, 2)
            poly(ax, [(X(x), z) for x, z in pts], fill="#f1edd8")
    # pod
    rect(ax, -mm(POD_W) / 2, 0, mm(POD_W) / 2, mm(POD_H), fill="#e9e3c4", z=3)
    # engine
    tz = mm(THRUST_Z)
    rect(ax, -35, tz - 32.5, 35, tz + 42.5, fill="#dcdcdc", z=4)
    rect(ax, -40, tz + 55, 40, tz + 133, fill="#cfcfcf", z=4)
    rect(ax, -37.5, tz + 133, 37.5, tz + 151, fill="#dcdcdc", z=4)
    for x in (-22, 22):
        rect(ax, x - 13.5, tz + 151, x + 13.5, mm(MUFFLER_TOP_Z), fill="white", z=4)
    ax.add_patch(Circle((0, tz), mm(PROP_R), fill=False, ec="#8a6a44", lw=0.6, ls="--", zorder=5))
    ax.add_patch(Circle((0, tz), 22, fc="#222", ec=LINE, lw=0.6, zorder=6))
    # gear bow and wheels
    pts = []
    for i in range(41):
        a = math.pi * i / 40
        pts.append((-mm(GEAR_HALF_TRACK) * math.cos(a), AXLE_Z + (0 - AXLE_Z) * math.sin(a) ** 0.6))
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#222", lw=2.6, zorder=4)
    for sgn in (1, -1):
        rect(ax, sgn * WHEEL_X - 15, AXLE_Z - mm(WHEEL_D) / 2, sgn * WHEEL_X + 15, AXLE_Z + mm(WHEEL_D) / 2,
             fill="#222", z=4)


def front_dims(ax):
    v = "Front"
    X = lambda x: -x
    # dihedral on the right wing (page left)
    kx = X(mm(KINK_X))
    wz = mm(WING_BASE_Z)
    tipz = wz + mm(TIP_LEN * math.sin(TIP_DIHEDRAL))
    line(ax, (kx, wz), (X(TIP_X) - 60, wz), lw=0.35, ls=":", color=COL["K"])
    angle_dim(ax, "F1", v, "Tip panel dihedral (inner panel 0°)", (kx, wz), 330, 180 - 13.5,
              180, "K", "13.5° tip dihedral, 0° inner panel",
              text_xy=(kx - 520, wz - 110), value="13.5° tips, 0° inner")
    dim(ax, "F2", v, "Wingtip rise above inner panel", (X(TIP_X), wz), (X(TIP_X), tipz), -40, "K")
    dim(ax, "F3", v, "Tip panel length along the panel", (kx, wz + 50),
        (X(TIP_X), tipz + 50), -60, "K", text=f"{mm(TIP_LEN):.0f} along panel")
    dim(ax, "F4", v, "Wingspan (projected)", (X(TIP_X), tipz), (X(-TIP_X), tipz), 260, "K", tpos=0.25)
    # pod and engine
    dim(ax, "F5", v, "Pod width", (-mm(POD_W) / 2, mm(POD_H)), (mm(POD_W) / 2, mm(POD_H)), 140, "A")
    dim(ax, "F6", v, "Pod height", (mm(POD_W) / 2, 0), (mm(POD_W) / 2, mm(POD_H)), -60, "M")
    dim(ax, "F7", v, "Prop diameter", (-mm(PROP_R), mm(THRUST_Z)), (mm(PROP_R), mm(THRUST_Z)),
        -260, "K")
    # tail
    dim(ax, "F8", v, "Fin height above boom", (-3, mm(FIN_Z0)), (-3, mm(FIN_Z0 + FIN_H)), 150, "M")
    dim(ax, "F9", v, "Tailplane span", (-mm(STAB_SEMI), mm(STAB_Z)), (mm(STAB_SEMI), mm(STAB_Z)),
        -20, "M", tpos=0.2)
    # gear
    dim(ax, "F10", v, "Main wheel track (centres)", (-WHEEL_X, mm(GROUND_Z)), (WHEEL_X, mm(GROUND_Z)),
        -40, "A")
    dim(ax, "F11", v, "Pod bottom above ground", (WHEEL_X + 150, mm(GROUND_Z)),
        (WHEEL_X + 150, 0), -60, "A")
    dim(ax, "F12", v, "Prop tip clearance to ground", (-mm(PROP_R) - 60, mm(GROUND_Z)),
        (-mm(PROP_R) - 60, mm(THRUST_Z - PROP_R)), 0.001, "A",
        text="120 (on ground)", tpos=0.5)
    note(ax, "F13", v, "Gear: single carbon bow, attached to the pod bottom ahead of the wing",
         (-120, -100), (-900, -250), f"carbon bow leg, {mm(GEAR_BOW_W):.0f} wide x {mm(GEAR_BOW_T):.0f} thick", "A",
         value=f"{mm(GEAR_BOW_W):.0f} x {mm(GEAR_BOW_T):.0f}", ha="right")
    ax.text(X(TIP_X), -300, "aircraft's RIGHT wing", fontsize=7, ha="left", color="#444")
    ax.text(TIP_X, -300, "LEFT wing", fontsize=7, ha="right", color="#444")


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def page_cover(pdf):
    fig = new_page(f"Anton's UAV - airframe drawings, rev {REV}",
                   "Generated from the same numbers as the Blender / X-Plane model "
                   "(tools/uav_dims.py), updated to Anton's measurements.")
    if os.path.exists(RENDER):
        img = plt.imread(RENDER)
        ax = fig.add_axes((14 / A3[0], 70 / A3[1], 250 / A3[0], 190 / A3[1]))
        ax.imshow(img)
        ax.axis("off")
    txt = (
        f"Rev {REV}: Anton's measurements applied\n\n"
        "Pages 2-4: side (1:7.5), top and front (1:10) views on A3\n"
        "(print at 100 %, check the scale bar).\n"
        "Page 5: tail and nose details at 1:5.\n"
        "Pages 6-7: every dimension in a list.\n\n"
        "Colour code\n"
        "  purple = measured by Anton (rev A markup)\n"
        "  blue   = measured from photos or tape\n"
        "  green  = given or confirmed by Kyle\n"
        "  red    = estimate, still to confirm\n\n"
        "Still open\n"
        "  T16  GPS puck / avionics lid position\n"
        "  D5   spar tube position (Anton queried)\n"
        "  F11  pod height: 275 in the list, 265 on the\n"
        "       front view (275 used)\n"
        "  S17/T4  wing chord 355 (list) vs 340 (top view)\n\n"
        "Datum for all stations: the firewall face.\n"
        "Heights: from the pod bottom.\n"
        "Span positions: from the aircraft centreline.\n"
        "Drawn in level-flight attitude (pod bottom level)."
    )
    fig.text(275 / A3[0], 262 / A3[1], txt, fontsize=9, va="top", family="DejaVu Sans")
    pdf.savefig(fig)
    return fig


def page_side(pdf):
    fig = new_page("Side view (left side)  -  scale 1:7.5 on A3",
                   "Stations measured aft from the firewall face; heights from the pod bottom.")
    ax = scaled_axes(fig, (12, 32, 396, 232), 7.5, (850, 110))
    draw_side(ax)
    side_dims(ax)
    scale_bar(ax, 1500, -420, 500, "scale check: 500 mm = 66.7 mm on paper at 1:7.5")
    pdf.savefig(fig)
    return fig


def page_top(pdf):
    fig = new_page("Top view  -  scale 1:10 on A3", "Nose up. Span positions measured from the centreline.")
    ax = scaled_axes(fig, (12, 30, 396, 236), 10, (0, -900))
    draw_top(ax)
    top_dims(ax)
    scale_bar(ax, 1300, -1900, 500, "scale check: 500 mm = 50 mm at 1:10")
    pdf.savefig(fig)
    return fig


def page_front(pdf):
    fig = new_page("Front view (looking at the nose)  -  scale 1:10 on A3",
                   "Heights from the pod bottom. The aircraft's right wing is on the left of the page.")
    ax = scaled_axes(fig, (12, 30, 396, 236), 10, (0, 150))
    draw_front(ax)
    front_dims(ax)
    scale_bar(ax, 1300, -700, 500, "scale check: 500 mm = 50 mm at 1:10")
    pdf.savefig(fig)
    return fig


def page_details(pdf):
    fig = new_page("Details  -  scale 1:5 on A3",
                   "Left: nose, engine, gear and wing root section (side). Right: tail (side).")
    ax = scaled_axes(fig, (12, 32, 200, 232), 5, (90, 30))
    draw_side(ax)
    v = "Detail"
    tz = mm(THRUST_Z)
    dim(ax, "D1", v, "Crankcase front face ahead of firewall", (-110, tz - 40), (0, tz - 40), -40, "A")
    dim(ax, "D2", v, "Cylinder centre ahead of firewall", (-80, tz + 160), (0, tz + 160), 50, "A")
    dim(ax, "D3", v, "Wing LE height (chord line at LE) below pod bottom", (mm(WING_LE_Y) - 20, 0),
        (mm(WING_LE_Y) - 20, mm(WING_BASE_Z)), 0.001, "A", text=f"{-mm(WING_BASE_Z):.0f}")
    dim(ax, "D4", v, "Firewall to wing LE", (0, 0), (mm(WING_LE_Y), 0), 260, "K")
    dim(ax, "D5", v, "Wing spar tube from LE (approx.; Anton queried)", (mm(WING_LE_Y), -70),
        (mm(WING_LE_Y) + 120, -70), -30, "E")
    scale_bar(ax, -180, -540, 200, "scale check: 200 mm = 40 mm at 1:5")
    ax2 = scaled_axes(fig, (216, 32, 192, 232), 5, (1700, 310))
    draw_side(ax2)
    dim(ax2, "D6", v, "Fin tip LE aft of fin root LE (sweep)", (mm(FIN_LE_Y), mm(FIN_Z0 + FIN_H) + 30),
        (mm(FIN_TE_Y - FIN_TIP_C), mm(FIN_Z0 + FIN_H) + 30), 20, "M")
    dim(ax2, "D7", v, "Fin root LE aft of tailplane LE", (mm(STAB_LE_Y), mm(STAB_Z) - 30),
        (mm(FIN_LE_Y) + 0.001, mm(STAB_Z) - 30), -30, "A", text="0 (fin LE over stab LE)")
    dim(ax2, "D8", v, "Fin root chord", (mm(FIN_LE_Y), mm(FIN_Z0)), (mm(FIN_TE_Y), mm(FIN_Z0)), 18, "M")
    dim(ax2, "D9", v, "Rudder chord", (mm(RUD_HINGE_Y), mm(FIN_Z0 + FIN_H) - 40),
        (mm(FIN_TE_Y), mm(FIN_Z0 + FIN_H) - 40), 0.001, "M")
    dim(ax2, "D10", v, "Fin height", (mm(FIN_TE_Y) + 40, mm(FIN_Z0)),
        (mm(FIN_TE_Y) + 40, mm(FIN_Z0 + FIN_H)), -20, "M")
    note(ax2, "D11", v, "Tail mounting: tailplane under the boom, fin on top",
         (mm(STAB_TE_Y), mm(STAB_Z)), (1500, -120), "stab under boom, fin on top", "A", value="stab under boom, fin on top", ha="right")
    note(ax2, "D12", v, "Tail surface thickness", (1650, mm(STAB_Z)), (1450, -70),
         "tail plates 6 thick", "A", value="6", ha="right")
    pdf.savefig(fig)
    return fig


def page_table(pdf):
    figs = []
    rows = DIMS
    per_page = 44
    for start in range(0, len(rows), per_page):
        fig = new_page(f"Dimension list  -  rev {REV}",
                       "Colour = how sure we are. Values in mm unless marked.")
        y = 262
        hdr = [("ID", 14), ("View", 28), ("What", 48), ("Model value", 230), ("Status", 270),
               ("Notes", 330)]
        for h, x in hdr:
            fig.text(x / A3[0], y / A3[1], h, fontsize=8, weight="bold")
        y -= 2
        fig.add_artist(plt.Line2D([12 / A3[0], 408 / A3[0]], [y / A3[1]] * 2, color=LINE, lw=0.6))
        for ident, view, desc, val, st in rows[start:start + per_page]:
            y -= 5
            c = COL[st]
            for txt, x in ((ident, 14), (view, 28), (desc[:95], 48), (val, 230),
                           (STATUS_TXT[st].split(" (")[0], 270)):
                fig.text(x / A3[0], y / A3[1], txt, fontsize=7, color=c if x in (14, 230, 270) else LINE)
            if ident in NOTES:
                fig.text(330 / A3[0], y / A3[1], NOTES[ident], fontsize=6.5, color="#444")
            fig.add_artist(plt.Line2D([328 / A3[0], 408 / A3[0]], [(y - 1.2) / A3[1]] * 2,
                                      color="#bbb", lw=0.4))
        pdf.savefig(fig)
        figs.append(fig)
    return figs


def main():
    os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)
    with PdfPages(OUT_PDF) as pdf:
        figs = [page_cover(pdf), page_side(pdf), page_top(pdf), page_front(pdf), page_details(pdf)]
        figs += page_table(pdf)
        d = pdf.infodict()
        d["Title"] = f"Anton's UAV - 3-view rev {REV}"
    if PNG_DIR:
        os.makedirs(PNG_DIR, exist_ok=True)
        for i, f in enumerate(figs):
            f.savefig(os.path.join(PNG_DIR, f"page{i + 1}.png"), dpi=110)
    print("Wrote", OUT_PDF, "with", len(DIMS), "dimensions")


main()
