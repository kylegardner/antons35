"""Takeoff, three left-hand circuits at 60 m, AUTO landing on runway 09 (X-Plane 10),
touchdown aimed 150 m past the threshold. Prints a line every 3 s and key events."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

f = ft.FT("circuits")
for k, v in [("LAND_FLAP_PERCNT", 30), ("LAND_PITCH_DEG", 5), ("TKOFF_FLAP_PCNT", 0)]:
    print(k, f.param(k, v))
W = lambda x, y, a: (16, 0, 0, 0, 0) + ft.rwy(x, y) + (a,)
items = [(22, 12, 0, 0, 0, 0, 0, 50),                                    # 1 takeoff
         W(650, 0, 60), W(800, -250, 60), W(-150, -250, 60), W(-400, 0, 60),   # 2-5 circuit
         (177, 2, 2, 0, 0, 0, 0, 0),                                       # 6 jump to 2, x2
         (189, 0, 0, 0, 0, 0, 0, 0),                                       # 7 DO_LAND_START
         W(-100, -250, 60), W(-550, -250, 45), W(-550, 0, 35),             # 8-10 downwind, base, final
         (21, 0, 0, 0, 0) + ft.rwy(150, 0) + (0,)]                         # 11 land
assert f.upload_mission(items)
f.release(); f.set_mode("AUTO")
assert f.arm()
t0 = time.time(); last = 0; wp = -1; laps = 0; touch = None; flare = None
while time.time() - t0 < 900:
    f.pump(0.2)
    r = f.rows[-1]
    x, y = ft.rwy_xy(r["lat"], r["lon"])
    if r["wp"] != wp:
        wp = r["wp"]; print(f"-- wp {wp} at t{r['t']:.0f} alt {r['alt']:.1f} ias {r['ias']:.1f}", flush=True)
    if time.time() - last > 3:
        last = time.time()
        print(f"t{r['t']:5.0f} {r['mode']} wp{r['wp']:2.0f} alt {r['alt']:5.1f} ias {r['ias']:4.1f} thr {r['thr']:3} pitch {r['pitch']:5.1f} "
              f"roll {r['roll']:5.1f} x {x:5.0f} y {y:5.0f} flap {r['flap']} climb {r['climb']:4.1f}", flush=True)
    if any("Flare" in s for s in f.texts) and flare is None:
        flare = r; print(f"FLARE at alt {r['alt']:.1f} ias {r['ias']:.1f} x {x:.0f}", flush=True)
    if wp == 11 and touch is None and r["alt"] < 0.3 and r["climb"] > -0.3:
        touch = (r, x, y); print(f"TOUCHDOWN ~ x {x:.0f} y {y:.0f} ias {r['ias']:.1f} pitch {r['pitch']:.1f} sink before {min(q['climb'] for q in f.rows[-15:]):.2f} m/s", flush=True)
    if touch and r["gs"] < 0.5:
        print(f"STOPPED at x {x:.0f} y {y:.0f}, rollout {x - touch[1]:.0f} m, hdg {r['yaw']%360:.0f}"); break
    if not f.armed() and time.time() - t0 > 20:
        print("disarmed"); break
f.pump(2); f.save()
