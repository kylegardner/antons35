"""AUTO landing on runway 09 (X-Plane 10) from wherever the aircraft is: descend in a loiter
south-west of the field to 60 m, then the circuit approach (downwind, base, final from the west),
touchdown aimed 150 m past the threshold. Disarms after stopping."""
import sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

f = ft.FT("land")
W = lambda x, y, a: (16, 0, 0, 0, 0) + ft.rwy(x, y) + (a,)
items = [(189, 0, 0, 0, 0, 0, 0, 0),                                   # 1 DO_LAND_START
         (31, 0, 150, 0, 0) + ft.rwy(-100, -400) + (60,),             # 2 loiter down to 60 m
         W(-100, -250, 60), W(-550, -250, 45), W(-550, 0, 35),         # 3-5 downwind, base, final
         (21, 0, 0, 0, 0) + ft.rwy(150, 0) + (0,)]                     # 6 land
print("LAND_FLAP_PERCNT", f.param("LAND_FLAP_PERCNT"), "LAND_PITCH_DEG", f.param("LAND_PITCH_DEG"))
assert f.upload_mission(items)
f.m.mav.mission_set_current_send(1, 1, 1); f.pump(1)
f.release(); f.set_mode("AUTO")
t0 = time.time(); last = 0; wp = -1; touch = None
while time.time() - t0 < 900:
    f.pump(0.2); r = f.rows[-1]; x, y = ft.rwy_xy(r["lat"], r["lon"])
    if r["wp"] != wp:
        wp = r["wp"]; print(f"-- wp {wp} alt {r['alt']:.0f} ias {r['ias']:.1f}", flush=True)
    if time.time() - last > 10:
        last = time.time()
        print(f"t{r['t']:4.0f} {r['mode']} alt {r['alt']:5.1f} ias {r['ias']:4.1f} x {x:5.0f} y {y:5.0f}", flush=True)
    if wp == 6 and touch is None and r["alt"] < 0.3 and r["climb"] > -0.3:
        touch = (x, y); print(f"TOUCHDOWN x {x:.0f} y {y:.0f} ias {r['ias']:.1f} pitch {r['pitch']:.1f}", flush=True)
    if touch and r["gs"] < 0.5:
        print(f"STOPPED x {x:.0f} y {y:.0f}, rollout {x - touch[0]:.0f} m"); break
for _ in range(5):
    if not f.armed(): break
    f.cmd(400, 0); f.pump(1)
print("armed", f.armed())
f.pump(1); f.save()
