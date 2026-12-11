"""Trim and pitch-sensitivity tests in MANUAL at 18 m/s, from wings-level FBWA.
Elevator in degrees: + = TE down (nose down). Stick = -deg/20."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

THR = 0.134            # level-flight throttle at 18 m/s (sweep)
TRIM_E = 0.5           # elevator trim at 18 m/s, deg TE down (sweep)
f = ft.FT("handling")
la, lo = ft.rwy(600, -300)

def back_to_loiter(t=25):
    f.set_mode("AUTO"); f.release(); f.cmd(178, 0, 18, -1); f.pump(t)

def level_setup():
    """Fly to the loiter, then wings level in FBWA at 18 m/s for 6 s."""
    f.set_mode("FBWA")
    for _ in range(40):
        f.sticks(thr=THR, elev=0.0); f.pump(0.2)
    return len(f.rows)

def seg_from(i):
    return f.rows[i:]

def stats(seg, label):
    p0 = seg[0]
    print(f"  {label}: pitch {p0['pitch']:.1f}->{seg[-1]['pitch']:.1f} roll {p0['roll']:.1f}->{seg[-1]['roll']:.1f} "
          f"hdg {p0['yaw']%360:.0f}->{seg[-1]['yaw']%360:.0f} ias {p0['ias']:.1f}->{seg[-1]['ias']:.1f} "
          f"alt {p0['alt']:.1f}->{seg[-1]['alt']:.1f}", flush=True)

def manual(elev_deg, ail=0.0, dt=10.0):
    f.set_mode("MANUAL")
    i = len(f.rows); end = time.time() + dt
    while time.time() < end:
        f.sticks(thr=THR, elev=-elev_deg / 20.0, ail=ail); f.pump(0.1)
    return f.rows[i:]

print("== hands-off, elevator at the sweep trim (0.5 deg TE down), 12 s")
back_to_loiter(20); level_setup(); stats(manual(TRIM_E, dt=12), "trimmed")
print("== hands-off, elevator neutral (0 deg), 12 s")
back_to_loiter(25); level_setup(); stats(manual(0.0, dt=12), "neutral")

print("== elevator pulses (1 s) from trim, then 6 s hands-off at trim")
for de in (-2.0, 2.0, -4.0):
    back_to_loiter(25); level_setup()
    f.set_mode("MANUAL")
    i = len(f.rows)
    for k in range(10): f.sticks(thr=THR, elev=-(TRIM_E + de) / 20); f.pump(0.1)
    for k in range(60): f.sticks(thr=THR, elev=-TRIM_E / 20); f.pump(0.1)
    seg = f.rows[i:]
    qpk = max(seg[:20], key=lambda r: abs(r["q"]))["q"]
    nz = [r["az"] for r in seg[:20]]
    dp1 = seg[min(10, len(seg)-1)]["pitch"] - seg[0]["pitch"]
    # oscillation after release: count pitch-rate sign changes and decay
    tail = seg[10:]
    qs = [r["q"] for r in tail]
    sc = sum(1 for a, b in zip(qs, qs[1:]) if a * b < 0)
    print(f"  pulse {de:+.0f} deg (TE {'down' if de>0 else 'up'}): peak q {qpk:+.1f} deg/s, nz {min(nz):.2f}..{max(nz):.2f} g, "
          f"pitch change after 1 s {dp1:+.1f} deg, ias {seg[0]['ias']:.1f}->{min(r['ias'] for r in seg):.1f}..{max(r['ias'] for r in seg):.1f}, "
          f"q sign changes after release {sc}, final pitch {seg[-1]['pitch']:.1f} (start {seg[0]['pitch']:.1f})", flush=True)

print("== 2 s elevator steps: steady nz per degree")
for de in (-1.5, -3.0):
    back_to_loiter(25); level_setup()
    f.set_mode("MANUAL")
    i = len(f.rows)
    for k in range(20): f.sticks(thr=THR, elev=-(TRIM_E + de) / 20); f.pump(0.1)
    seg = f.rows[i:]
    late = seg[len(seg)//2:]
    nzs = sum(r["az"] for r in late) / len(late)
    qs = sum(r["q"] for r in late) / len(late)
    print(f"  step {de:+.1f} deg: nz after 1-2 s {nzs:.2f} g ({(nzs-1)/abs(de):.2f} g/deg), q {qs:.1f} deg/s "
          f"({qs/abs(de):.1f} deg/s per deg), pitch +{seg[-1]['pitch']-seg[0]['pitch']:.1f} deg in 2 s", flush=True)
    for k in range(30): f.sticks(thr=THR, elev=-TRIM_E / 20); f.pump(0.1)

back_to_loiter(5)
f.save()
