"""Build the Antons35 flight-test report PDF for Anton.

    python3 tools/make_report.py [OUT.pdf] [--shots DIR]      # needs pypdf and Google Chrome

HTML with the model renders, X-Plane screenshots (docs/xplane/xp_flight.jpg and xp_ground.jpg,
or --shots DIR), dimensions from uav_dims.py and the SITL + X-Plane findings, printed to PDF
by headless Google Chrome. The 3-view drawing (docs/antons35-3view.pdf) is appended with pypdf.
Climb results come from sim/logs/climb_results.json (written from t_climb.py's output).
"""
import json, math, os, subprocess, sys, tempfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from uav_dims import *  # noqa

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
args = [a for a in sys.argv[1:]]
shots = os.path.join(ROOT, "docs", "xplane")
if "--shots" in args:
    i = args.index("--shots"); shots = args[i + 1]; del args[i:i + 2]
OUT = args[0] if args else os.path.join(ROOT, "docs", "Antons35 flight test report.pdf")

# ------------------------------------------------------------------ derived dimensions
semi = KINK_X + TIP_LEN * math.cos(TIP_DIHEDRAL)
span = 2 * semi
wing_bare = 2 * semi * WING_CHORD
surf_area = 2 * SURF_CHORD * ((FLAP_SPAN[1] - FLAP_SPAN[0]) + (AIL_SPAN[1] - AIL_SPAN[0]))
wing_total = wing_bare + surf_area
stab_area = 2 * (STAB_STRAIGHT / 2 * STAB_ROOT_C + (STAB_SEMI - STAB_STRAIGHT / 2) * (STAB_ROOT_C + STAB_TIP_C) / 2)
fin_area = FIN_H * (FIN_ROOT_C + FIN_TIP_C) / 2
length = BOOM_END_Y - PROP_Y
MTOW, TEST_MASS, FUEL = 15.0, 13.9, 1.1

def f1(x): return f"{x:.1f}"
def mm(x): return f"{x * 1000:.0f} mm"

dims = [
    ("Wingspan (tip to tip)", f"{span:.2f} m"),
    ("Overall length (prop disc to boom end)", f"{length:.2f} m"),
    ("Wing chord (constant)", mm(WING_CHORD) + " + 100 mm flaps/ailerons"),
    ("Wing area", f"{wing_bare:.2f} m² bare, {wing_total:.2f} m² with surfaces"),
    ("Aspect ratio", f"{span ** 2 / wing_bare:.1f} bare, {span ** 2 / wing_total:.1f} with surfaces"),
    ("Wing section / thickness", f"Flat-bottomed Clark Y type, t/c {WING_TC * 100:.0f} %"),
    ("Wing incidence", "1.5°"),
    ("Dihedral", "0° main wing; tip panels 13.5° outboard of 1420 mm"),
    ("Flaps (each side)", "200–800 mm from centreline, 100 mm chord"),
    ("Ailerons / flaperons (each side)", "810–1420 mm from centreline, 100 mm chord"),
    ("Pod length × width × height", f"{mm(POD_LEN)} × {mm(POD_W)} × {mm(POD_H)}"),
    ("Tail boom", f"Carbon tube, {BOOM_D * 1000:.0f} mm OD"),
    ("Tailplane span / root / tip chord", f"{STAB_SEMI * 2 * 1000:.0f} / {mm(STAB_ROOT_C)} / {mm(STAB_TIP_C)}"),
    ("Tailplane area / elevator chord", f"{stab_area:.2f} m² / {mm(ELEV_C)}"),
    ("Fin height / root / tip chord", f"{mm(FIN_H)} / {mm(FIN_ROOT_C)} / {mm(FIN_TIP_C)}"),
    ("Fin area", f"{fin_area:.2f} m²"),
    ("Tail arm (wing ¼ chord to stab ¼ chord)", "≈ 1.43 m"),
    ("Tail volumes", "Vh ≈ 0.42, Vv ≈ 0.025"),
    ("Engine / propeller", "DLE35 (35 cc petrol) / 18×10 wood, 2-blade"),
    ("Main gear", f"Carbon bow, {WHEEL_D * 1000:.0f} mm wheels, {WHEEL_TRACK * 1000:.0f} mm track; tail skid"),
]
mass = [
    ("MTOW (model)", "15.0 kg, with 3 L tank full (≈ 2.2 kg fuel)"),
    ("Empty weight (derived)", "≈ 12.8 kg"),
    ("Mass as test flown", f"{TEST_MASS} kg ({FUEL} kg fuel)"),
    ("Wing loading at MTOW", f"{MTOW / wing_bare:.1f} kg/m² bare, {MTOW / wing_total:.1f} kg/m² with surfaces"),
    ("CG as test flown", "300 mm aft of the firewall (≈ 34 % MAC); fuel tank sits on the CG"),
    ("Estimated neutral point", "≈ 315 mm aft of the firewall (≈ 38 % MAC)"),
    ("Static margin at 300 mm", "≈ 3–4 % MAC (light)"),
]

# ------------------------------------------------------------------ flight-test data
sweep = [(14, 10.6, 3.5, 0.3), (16, 10.8, 1.2, 0.4), (18, 13.4, 0.4, 0.5), (20, 13.2, -1.3, 0.5),
         (22, 16.5, -1.6, 0.7), (24, 18.3, -2.4, 0.8), (26, 22.0, -2.6, 0.9)]
cj = os.path.join(ROOT, "sim", "logs", "climb_results.json")
climb = json.load(open(cj)) if os.path.exists(cj) else []

def svg_chart(pts, xlab, ylab, xr, yr, w=520, h=230, unit=""):
    """Simple line chart with point labels. pts = [(x, y)]."""
    L, R, T, B = 52, 14, 12, 40
    X = lambda x: L + (x - xr[0]) / (xr[1] - xr[0]) * (w - L - R)
    Y = lambda y: h - B - (y - yr[0]) / (yr[1] - yr[0]) * (h - T - B)
    g = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica" font-size="11">']
    step_x = 2 if xr[1] - xr[0] <= 16 else 4
    xv = xr[0]
    while xv <= xr[1] + 1e-9:
        g.append(f'<line x1="{X(xv)}" y1="{T}" x2="{X(xv)}" y2="{h - B}" stroke="#e3e3e3"/>'
                 f'<text x="{X(xv)}" y="{h - B + 15}" text-anchor="middle" fill="#555">{xv:g}</text>')
        xv += step_x
    ys = (yr[1] - yr[0]) / 5
    for k in range(6):
        yv = yr[0] + k * ys
        g.append(f'<line x1="{L}" y1="{Y(yv)}" x2="{w - R}" y2="{Y(yv)}" stroke="#e3e3e3"/>'
                 f'<text x="{L - 6}" y="{Y(yv) + 4}" text-anchor="end" fill="#555">{yv:g}</text>')
    g.append(f'<text x="{(L + w - R) / 2}" y="{h - 6}" text-anchor="middle" fill="#333">{xlab}</text>')
    g.append(f'<text transform="translate(13 {(T + h - B) / 2}) rotate(-90)" text-anchor="middle" fill="#333">{ylab}</text>')
    g.append('<polyline fill="none" stroke="#2a6db0" stroke-width="2" points="' +
             " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts) + '"/>')
    for x, y in pts:
        g.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3.5" fill="#2a6db0"/>'
                 f'<text x="{X(x):.1f}" y="{Y(y) - 8:.1f}" text-anchor="middle" fill="#1d4f80">{y:.1f}{unit}</text>')
    g.append("</svg>")
    return "".join(g)

def table(rows, head=None, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head) if head else ""
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}">' + (f"<thead><tr>{h}</tr></thead>" if h else "") + f"<tbody>{body}</tbody></table>"

def img(path, cap=None, style=""):
    if not path or not os.path.exists(path):
        return ""
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure style="{style}"><img src="file://{path}"/>{c}</figure>'

R = lambda n: os.path.join(ROOT, "model", "renders", n)
S = lambda n: os.path.join(shots, n) if shots else None

if climb:
    climb = sorted(climb, key=lambda c: c["ias"])
    best = max(climb, key=lambda c: c["climb"])
    def at(v):                                    # linear interpolation in IAS
        for lo, hi in zip(climb, climb[1:]):
            if lo["ias"] <= v <= hi["ias"]:
                k = (v - lo["ias"]) / (hi["ias"] - lo["ias"])
                return lo["climb"] + k * (hi["climb"] - lo["climb"]), lo["pitch"] + k * (hi["pitch"] - lo["pitch"])
        return None, None
    c18, p18 = at(18.0)
    climb_rows = [(f"{c['pitch']:.0f}°", f"{c['ias']:.1f}", f"{c['tas']:.1f}", f"{c['climb']:.1f}") for c in climb]
    climb_html = (
        "<p>Full throttle, clean, wings level, 13.9 kg, no wind. Each run held one pitch angle (autopilot FBWA) until "
        "the speed settled, and the climb rate was taken over the last 12 s, between about 450 and 650 m above the "
        "airfield, as the energy rate (height rate plus speed change), using true airspeed.</p>"
        + svg_chart([(c["ias"], c["climb"]) for c in climb], "Indicated airspeed (m/s)", "Climb rate at full throttle (m/s)",
                    (16, 52), (0, 20))
        + table(climb_rows, ["Pitch", "IAS (m/s)", "TAS (m/s)", "Climb (m/s)"], "num")
        + f'<p class="key">Best climb: <b>{best["climb"]:.1f} m/s at about {best["ias"]:.0f} m/s IAS</b> '
          f'(pitch {best["pitch"]:.0f}°). At 18 m/s IAS: <b>about {c18:.1f} m/s</b>, at about {p18:.0f}° pitch.</p>'
        + "<p>At full throttle even a shallow 5° climb settles at 49 m/s, nearly twice the 26 m/s speed limit set in the "
          "autopilot. These figures depend on the engine model (≈ 4.1 hp); if the real engine and propeller give less, "
          "the climb rate falls roughly in proportion to the power lost.</p>")
    climb_key = f"{best['climb']:.1f} m/s at ≈ {best['ias']:.0f} m/s IAS (best); ≈ {c18:.1f} m/s at 18 m/s"
else:
    climb_html = "<p>(climb results not available)</p>"
    climb_key = "see section 5.4"

today = date.today().strftime("%-d %B %Y")
H = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Antons35 flight test report</title>
<style>
@page {{ size: A4; margin: 16mm 15mm 16mm 15mm; }}
body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10.2pt; color: #1b1b1b; line-height: 1.38; }}
h1 {{ font-size: 25pt; margin: 0 0 4pt; color: #12324f; }}
h2 {{ font-size: 15pt; color: #12324f; border-bottom: 1.5pt solid #2a6db0; padding-bottom: 2pt; margin: 18pt 0 8pt; break-after: avoid; }}
h3 {{ font-size: 11.5pt; color: #12324f; margin: 12pt 0 4pt; break-after: avoid; }}
p {{ margin: 4pt 0 6pt; }}
.sub {{ font-size: 12pt; color: #444; margin-bottom: 14pt; }}
.page {{ break-after: page; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.4pt; break-inside: avoid; }}
th, td {{ border-bottom: 0.6pt solid #cfd6de; padding: 3.5pt 6pt; text-align: left; vertical-align: top; }}
th {{ background: #eef3f8; color: #12324f; }}
table.num td:not(:first-child), table.num th:not(:first-child) {{ text-align: right; }}
table.kv td:first-child {{ width: 42%; color: #333; }}
figure {{ margin: 0 0 8pt; break-inside: avoid; }}
figure img {{ width: 100%; border-radius: 3pt; display: block; }}
figcaption {{ font-size: 8.8pt; color: #555; margin-top: 2pt; }}
.grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8pt; }}
.grid3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6pt; }}
.box {{ background: #f3f7fb; border-left: 3pt solid #2a6db0; padding: 6pt 10pt; margin: 8pt 0; break-inside: avoid; }}
.warn {{ background: #fdf5ec; border-left: 3pt solid #d9822b; padding: 6pt 10pt; margin: 8pt 0; break-inside: avoid; }}
.key {{ font-size: 10.5pt; }}
ul, ol {{ margin: 3pt 0 6pt 16pt; padding: 0; }} li {{ margin: 2pt 0; }}
.small {{ font-size: 8.8pt; color: #555; }}
svg {{ margin: 4pt 0; }}
</style></head><body>

<div class="page">
<h1>Antons35 UAV</h1>
<div class="sub">X-Plane 12 model and simulated flight test (ArduPilot SITL)<br>
Prepared for Anton · Gardner Avionics · {today}</div>
{img(R("overview.jpg"), "The rev B model, built from Anton's measurements.")}
{img(S("xp_flight.jpg") if shots else None, "The same model flying in X-Plane 12 over Sandfly (YSFY), Tasmania.")}
<div class="box"><b>In short.</b> The model takes off, flies circuits and lands automatically under ArduPilot.
At the 300 mm CG it is very sensitive in pitch, it has far more power than it needs, it tends to spiral
slowly to the left, and lowering the flaps pitches the nose down hard. The main recommendation is to move
the CG forward to about 270–280 mm. All results are from a simulator model, so treat them as a guide
for the real aircraft, not a measurement of it.</div>
</div>

<h2>1. Summary of findings</h2>
{table([
 ("Takeoff", "≈ 12 m ground roll, lifts off at ≈ 10 m/s, no flap"),
 ("Cruise", "18 m/s needs only ≈ 13 % throttle"),
 ("Maximum climb", climb_key),
 ("Stall (simulated)", "7–8.5 m/s; probably optimistic, see 5.8"),
 ("Pitch response", "Very sensitive: ≈ 0.32 g per degree of elevator"),
 ("Spiral stability", "Slowly diverges to the left, hands off"),
 ("Flaps", "Large nose-down trim change; keep flap ≤ 50 %"),
 ("Landing", "Automatic landing with 30 % flap: touchdown 130 m in, 181 m roll"),
 ("Ground handling", "Weak steering with the fixed skid"),
], ["Item", "Result"], "kv")}
<h3>Suggested changes</h3>
<ol>
<li><b>Move the CG forward</b> to about 270–280 mm (≈ 10 % static margin), and/or reduce elevator throw to about ±12°.</li>
<li><b>Limit flap to 30–50 %</b> and mix some up-elevator with flap. At 100 % flap the flaperons have no roll authority left.</li>
<li><b>Reduce power</b> (throttle limit) for normal flying: at full throttle it climbs at about 14 m/s and 44° pitch even at 18 m/s.</li>
<li><b>Add a little dihedral or lower the mass</b> to cure the slow left spiral; check prop torque too.</li>
<li><b>Fit a steerable tail wheel or skid</b> for better ground handling.</li>
<li>For the model only: give the X-Plane wing a real wing airfoil (it currently uses a propeller section), so the stall is realistic.</li>
</ol>

<h2>2. The model</h2>
<p>The 3D model was built from photos and Anton's marked-up drawings (rev B), then exported to X-Plane 12 as the
aircraft's exterior. The flight model was made in Plane Maker from the same dimensions. The renders below are
from the Blender model; the dimensioned 3-view drawings are appended at the end.</p>
<div class="grid2">
{img(R("three_quarter.jpg"), "Three-quarter view")}
{img(R("rear_quarter.jpg"), "Rear quarter")}
{img(R("side.jpg"), "Side")}
{img(R("front.jpg"), "Front")}
</div>
{img(R("top.jpg"), "Top")}
{img(S("xp_ground.jpg") if shots else None, "In X-Plane on the runway at Sandfly after the automatic landing.")}

<h2>3. Basic dimensions</h2>
{table(dims, ["Item", "Value"], "kv")}
<h3>Mass and balance</h3>
{table(mass, ["Item", "Value"], "kv")}
<p class="small">Open items from Anton's markup: avionics lid / GPS position, spar tube position, the 340 vs 355 mm chord on the
top view, 265 vs 275 mm pod height, and 50 vs 52 mm wing position below the pod.</p>

<h2>4. How it was tested</h2>
<ul>
<li><b>Simulator:</b> X-Plane 12 flight model (Plane Maker) driven by <b>ArduPilot ArduPlane SITL</b>, the same
autopilot code that flies the real aircraft. The autopilot sees simulated sensors; X-Plane does the aerodynamics.</li>
<li><b>Site:</b> Sandfly (YSFY), runway 09/27, no wind, standard day.</li>
<li><b>Aircraft as flown:</b> 13.9 kg (1.1 kg fuel), CG 300 mm aft of the firewall, engine modelled as ≈ 4.1 hp at 8500 rpm.</li>
<li><b>Controls:</b> the outer surfaces are flaperons (ailerons that also droop with flap), the inner surfaces are flaps.
50 % flap = 15° inner flap and 10° flaperon droop.</li>
<li><b>Sequence:</b> automatic takeoff → AUTOTUNE → airspeed calibration → airspeed sweep → TECS (speed/height) tuning →
hand-flown trim and pitch checks → stalls → circuits → automatic landing → full-throttle climbs.</li>
</ul>

<h2>5. Results</h2>
<h3>5.1 Takeoff</h3>
<p>Automatic takeoff, no flap: lift-off after about <b>12 m</b> at 10 m/s indicated, 4 s from brake release.
At full throttle it reached 50 m in about 6 s while still accelerating, at 17° pitch. The tail is held down for
steering to 8 m/s and then raised.</p>

<h3>5.2 Autopilot tuning (AUTOTUNE)</h3>
{table([("Roll", "0.856", "0.856", "0.054", "0.867", "0.5"), ("Pitch", "0.792", "0.594", "0.0067", "0.446", "0.75")],
       ["Axis", "P", "I", "D", "FF", "Time constant"], "num")}

<h3>5.3 Airspeed calibration and speed sweep</h3>
<p>The airspeed sensor calibrated to ARSPD_RATIO 2.09 and then agreed with X-Plane within 0.2 m/s.
Level flight at 200 m:</p>
{svg_chart([(s[0], s[1]) for s in sweep], "Indicated airspeed (m/s)", "Throttle (%)", (14, 26), (0, 25), unit="%")}
{table([(s[0], f"{s[1]:.0f} %", f"{s[2]:+.1f}°", f"{s[3]:.1f}°") for s in sweep],
       ["IAS (m/s)", "Throttle", "Pitch", "Elevator (TE down)"], "num")}
<p>The elevator needed to trim hardly changes from 14 to 26 m/s, which is the sign of a small static margin.
Gliding at idle the sink rate is 1.4–2.3 m/s at 18–19 m/s, a glide ratio of about 13.</p>

<h3>5.4 Maximum climb rate</h3>
{climb_html}

<h3>5.5 Speed and height control (TECS)</h3>
<p>With the settings below, height holds within 2 m through speed changes. Speed steps overshoot by about
12 % (18→22 m/s) to 35 % (15→18 m/s). Descents are slow because the idle sink rate is low (≈ 2.3 m/s).</p>
{table([("TECS_TIME_CONST", "5"), ("TECS_THR_DAMP", "0.8"), ("TECS_VERT_ACC", "3"), ("THR_SLEWRATE", "25"),
        ("TRIM_THROTTLE", "13"), ("TECS_SINK_MIN / MAX", "1.5 / 4"), ("TECS_CLMB_MAX", "5")], ["Parameter", "Value"], "kv")}

<h3>5.6 Trim and pitch sensitivity (CG 300 mm, 18 m/s, hand-flown)</h3>
<ul>
<li><b>Pitch is very sensitive:</b> about <b>0.32 g and 10°/s pitch rate per degree of elevator</b>. A 1-second 4° pulse
gave 1.76 g; a 2-second 3° step gave 1.43 g and 21°/s.</li>
<li>The long-period (phugoid) oscillation is lightly damped: after a small pulse the speed fell to 10 m/s before recovering.</li>
<li>These numbers fit the estimated 3–4 % static margin. Moving the CG to 270–280 mm should roughly halve the sensitivity.</li>
</ul>

<h3>5.7 Lateral stability</h3>
<p>Hands off at trim it rolls slowly left: −16° bank and 54° of heading change in 12 s. The likely causes are the
high mass (pod and engine above the wing) with dihedral only on the tip panels, plus propeller torque.</p>

<h3>5.8 Stalls</h3>
{table([("Autopilot-assisted (FBWA), clean", "8.5 m/s", "Gentle, no wing drop, 5 m lost"),
        ("Autopilot-assisted, 50 % flap", "7.8 m/s", "Left wing drop to 79° bank, 22 m lost"),
        ("Hand-flown, clean, slow entry", "7.1 m/s", "Nose dropped to −56°, 57 m lost"),
        ("Hand-flown, 50 % flap", "–", "Lost control; see note")], ["Stall", "Speed (IAS)", "Behaviour"])}
<div class="warn"><b>Note.</b> The hand-flown 50 % flap stall ended in a crash in the simulator. The test script held
the elevator at neutral while the flaps ran down; the flap nose-down pitch (−28°/s) took the aircraft inverted.
The script has since been fixed. It does show how strong the flap pitch change is.<br>
The simulated stall speeds are lower than the ≈ 10.5 m/s expected from the wing size, and the stall angle (27–32°)
is unrealistic, because the X-Plane wing uses a propeller airfoil. Expect the real stall to be nearer 10 m/s.</div>

<h3>5.9 Flaps</h3>
<p>At 18.6 m/s, lowering 50 % flap needed about <b>9° more up-elevator</b> to hold attitude. At 100 % flap the
flaperons are fully drooped and no aileron is left, so <b>keep flap at 50 % or less</b>.</p>

<h3>5.10 Circuits and automatic landing</h3>
<p>Three left-hand circuits at 60 m and 18 m/s flew cleanly. The automatic landing approached from the west at
14 m/s with 30 % flap on a 2.9° glide slope, flared at 2.8 m and touched down on the centreline 130 m past the
threshold, rolling 181 m.</p>

<h3>5.11 Ground handling</h3>
<p>With the fixed skid, steering is by rudder in the propwash only: half rudder at 3 m/s turned just 17° in 40 s.</p>

<h2>Appendix A: ArduPilot settings used</h2>
<p class="small">Full list in <i>sim/antons35_sitl.parm</i> in the project. Key values:</p>
{table([("Airspeeds", "STALL 11, MIN 14, CRUISE 18, MAX 26 m/s; ARSPD_RATIO 2.09"),
        ("Outputs", "1 left flaperon, 6 right flaperon, 2 elevator, 3 throttle, 4 rudder, 5 inner flaps"),
        ("Limits", "Pitch ±20°, roll 45°, TECS pitch ±15°"),
        ("Takeoff", "Rotate 13 m/s, tail held down to 8 m/s, level-off 5 m, no flap"),
        ("Landing", "Approach 14 m/s, flap 30 %, flare 3 m / 2 s, pitch 5°")], ["Group", "Values"], "kv")}
<p class="small">Appendix B, the dimensioned 3-view drawings, follows.</p>
</body></html>"""

tmp = tempfile.mkdtemp()
html = os.path.join(tmp, "report.html"); body_pdf = os.path.join(tmp, "body.pdf")
open(html, "w").write(H)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={body_pdf}", "file://" + html], check=True, capture_output=True)
from pypdf import PdfReader, PdfWriter
w = PdfWriter()
for p in PdfReader(body_pdf).pages: w.add_page(p)
for p in PdfReader(os.path.join(ROOT, "docs", "antons35-3view.pdf")).pages: w.add_page(p)
w.add_metadata({"/Title": "Antons35 flight test report", "/Author": "Gardner Avionics"})
with open(OUT, "wb") as fh: w.write(fh)
print(OUT, len(w.pages), "pages")
