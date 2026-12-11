"""Airspeed calibration: back to the mission loiter (100 m), ARSPD_AUTOCAL 1 for DUR s,
then compare the sensor with X-Plane's own IAS and with groundspeed on all headings."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 240
f = ft.FT("aspdcal")
xp = ft.XP(["sim/flightmodel/position/indicated_airspeed", "sim/flightmodel/position/true_airspeed",
            "sim/flightmodel/position/groundspeed", "sim/weather/aircraft/wind_speed_kts"])
f.m.mav.mission_set_current_send(1, 1, 2)
f.set_mode("AUTO"); f.release()
print("ratio before", f.param("ARSPD_RATIO"), "autocal", f.param("ARSPD_AUTOCAL", 1))
t0 = time.time(); last = 0; samples = []
while time.time() - t0 < DUR:
    f.pump(0.5)
    v = xp.read()
    r = f.rows[-1]
    kias = v.get("sim/flightmodel/position/indicated_airspeed", float("nan"))
    samples.append((r["alt"], r["ias"], kias * 0.514444, v.get("sim/flightmodel/position/true_airspeed", float("nan")), r["gs"]))
    if time.time() - last > 15:
        last = time.time()
        print(f"t{time.time()-t0:4.0f} alt {r['alt']:5.1f} sensor {r['ias']:4.1f} xp_ias {kias*0.514444:4.1f} "
              f"xp_tas {samples[-1][3]:4.1f} gs {r['gs']:4.1f} thr {r['thr']} wind {v.get('sim/weather/aircraft/wind_speed_kts', 0):.1f} kt "
              f"ratio {f.param('ARSPD_RATIO'):.3f}", flush=True)
ratio = f.param("ARSPD_RATIO")
f.param("ARSPD_AUTOCAL", 0)
lvl = [s for s in samples if abs(s[0] - 100) < 5]
if lvl:
    n = len(lvl)
    print(f"level samples {n}: sensor {sum(s[1] for s in lvl)/n:.2f} xp_ias {sum(s[2] for s in lvl)/n:.2f} "
          f"xp_tas {sum(s[3] for s in lvl)/n:.2f} gs {sum(s[4] for s in lvl)/n:.2f} m/s")
print("ARSPD_RATIO after", ratio)
xp.close(); f.save()
