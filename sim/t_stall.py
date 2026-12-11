"""Stalls at ~250 m. FBWA full aft stick at idle (clean, then 50 % flap), then a MANUAL
elevator ramp (1 deg/s TE up) with a wings-level aileron loop. Recovery: stick forward,
full throttle, back to the AUTO loiter. X-Plane alpha read alongside."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

f = ft.FT("stall")
xp = ft.XP(["sim/flightmodel/position/alpha", "sim/flightmodel/position/indicated_airspeed"])
la, lo = ft.rwy(600, -300)
f.upload_mission([(22, 12, 0, 0, 0, 0, 0, 50), (17, 0, 0, 300, 0, la, lo, 250)])

def loiter(t):
    f.m.mav.mission_set_current_send(1, 1, 2)
    f.set_mode("AUTO"); f.release(); f.cmd(178, 0, 18, -1); f.rc[5] = 1000
    ok = f.wait(lambda: f.rows[-1]["alt"] > 235 and abs(f.rows[-1]["ias"] - 18) < 1.5, t)
    f.pump(8)
    if not ok:                      # never start a stall below the test height
        f.save(); sys.exit("did not get back to 235 m / 18 m/s; stopping in the AUTO loiter")

def run(label, flap, manual):
    loiter(150)
    f.rc[5] = int(1000 + 10 * flap)
    f.set_mode("MANUAL" if manual else "FBWA")
    # Flaps run for 4 s. In MANUAL hold the nose level by hand meanwhile: 50 % flap
    # pitches the nose down hard (the 2026-12-11 crash came from a neutral stick here).
    e0 = 0.0
    for _ in range(40):
        if manual:
            e0 = max(-5, min(15, e0 + 0.08 * (0 - f.rows[-1]["pitch"])))   # deg TE up
            f.sticks(thr=0.0, elev=e0 / 20, ail=max(-1, min(1, -f.rows[-1]["roll"] * 0.04)))
        else:
            f.sticks(thr=0.0)
        f.rc[5] = int(1000 + 10 * flap); f.send_rc(); f.pump(0.1)
    i = len(f.rows); t0 = time.time(); alpha = []; broke = None; pmax = -99
    e = e0
    while time.time() - t0 < 60:
        r = f.rows[-1]
        a = xp.read(1).get("sim/flightmodel/position/alpha", float("nan"))
        alpha.append((r["t"], a, r["ias"]))
        if manual:
            e = min(20, e0 + (time.time() - t0) * 1.0)                # deg TE up
            ail = max(-1, min(1, -r["roll"] * 0.04))
            f.sticks(thr=0.0, elev=e / 20, ail=ail)
        else:
            f.sticks(thr=0.0, elev=1.0)
        f.rc[5] = int(1000 + 10 * flap); f.send_rc()
        f.pump(0.1)
        pmax = max(pmax, r["pitch"])
        # break: nose falls 8 deg below its max while still pulling, or a wing drops > 30 deg
        if time.time() - t0 > 3 and (r["pitch"] < pmax - 8 or abs(r["roll"]) > 30):
            broke = r; break
        if r["alt"] < 150 or r["pitch"] < -30:                     # floor: recover now
            print(f"{label}: ABORT at alt {r['alt']:.0f} m, pitch {r['pitch']:.0f}", flush=True); break
    seg = f.rows[i:]
    mn = min(seg, key=lambda r: r["ias"])
    amax = max((a for _, a, _ in alpha if a == a), default=float("nan"))
    if broke:
        print(f"{label}: BREAK at ias {broke['ias']:.1f} m/s (min {mn['ias']:.1f}), alpha max {amax:.1f} deg, "
              f"pitch {broke['pitch']:.1f} (max {pmax:.1f}), roll {broke['roll']:.1f}, "
              f"elev {'%.1f deg up' % e if manual else 'full aft (FBWA)'}", flush=True)
    else:
        print(f"{label}: no break in 60 s, min ias {mn['ias']:.1f}, alpha max {amax:.1f}, pitch max {pmax:.1f}, sink {seg[-1]['climb']:.1f}", flush=True)
    # recovery
    a0 = f.rows[-1]["alt"]; i2 = len(f.rows)
    for _ in range(30):
        f.sticks(thr=1.0, elev=-0.2, ail=max(-1, min(1, -f.rows[-1]["roll"] * 0.04))); f.rc[5] = 1000; f.send_rc(); f.pump(0.1)
    f.set_mode("FBWA")
    for _ in range(40):
        f.sticks(thr=0.6, elev=0.3); f.pump(0.1)
    rec = f.rows[i2:]
    print(f"   recovery: height lost {a0 - min(r['alt'] for r in rec):.1f} m, max roll {max(abs(r['roll']) for r in rec):.0f} deg, "
          f"min pitch {min(r['pitch'] for r in rec):.0f} deg, ias after {rec[-1]['ias']:.1f}", flush=True)

run("FBWA clean", 0, False)
run("FBWA flap 50%", 50, False)
run("MANUAL clean, 1 deg/s ramp", 0, True)
run("MANUAL flap 50%, 1 deg/s ramp", 50, True)
loiter(60)
xp.close(); f.save()
