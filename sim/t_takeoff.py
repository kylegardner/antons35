"""AUTO takeoff to a loiter over the field (100 m). Mission: takeoff 50 m, loiter unlimited."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

f = ft.FT("takeoff")
la, lo = ft.rwy(700, -350)
items = [(22, 12, 0, 0, 0, 0, 0, 50),            # NAV_TAKEOFF, 12 deg pitch, 50 m
         (17, 0, 0, 120, 0, la, lo, 100)]         # LOITER_UNLIM, 120 m radius
assert f.upload_mission(items)
f.release()
f.set_mode("AUTO")
assert f.arm(), "arm failed"
t0 = time.time(); last = 0; lift = None
while time.time() - t0 < 150:
    f.pump(0.2)
    r = f.rows[-1] if f.rows else None
    if r and r["alt"] > 1.0 and lift is None:
        lift = r; x, y = ft.rwy_xy(r["lat"], r["lon"])
        print(f"LIFTOFF t={r['t']:.1f}s ias {r['ias']:.1f} at x {x:.0f} y {y:.0f}")
    if r and time.time() - last > 2:
        last = time.time(); x, y = ft.rwy_xy(r["lat"], r["lon"])
        print(f"t{r['t']:5.1f} {r['mode']} alt {r['alt']:5.1f} ias {r['ias']:4.1f} thr {r['thr']:3} pitch {r['pitch']:5.1f} "
              f"roll {r['roll']:5.1f} hdg {r['yaw'] % 360:5.1f} x {x:4.0f} y {y:4.0f} elev {r['elev']} rud {r['rud']} wp {r['wp']}", flush=True)
    if r and r["wp"] == 2 and r["alt"] > 90:
        print("in loiter"); break
    if r and lift and r["alt"] < 0.5 and time.time() - t0 > 40:
        print("!! back on the ground"); break
f.save()
