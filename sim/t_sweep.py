"""Airspeed sweep: AUTO loiter (radius 300 m, 200 m), DO_CHANGE_SPEED steps, HOLD s each.
Reports throttle, pitch, elevator, flaperon trim and climb over the last half of each step."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

SPEEDS = [float(s) for s in sys.argv[1].split(",")] if len(sys.argv) > 1 else [14, 16, 18, 20, 22, 24, 26]
HOLD = float(sys.argv[2]) if len(sys.argv) > 2 else 40
ALT = float(sys.argv[3]) if len(sys.argv) > 3 else 200
f = ft.FT("sweep")
la, lo = ft.rwy(600, -300)
assert f.upload_mission([(22, 12, 0, 0, 0, 0, 0, 50), (17, 0, 0, 300, 0, la, lo, ALT)])
f.m.mav.mission_set_current_send(1, 1, 2)
f.set_mode("AUTO"); f.release()
print("settling at", ALT, "m")
f.wait(lambda: abs(f.rows[-1]["alt"] - ALT) < 4 and abs(f.rows[-1]["climb"]) < 0.5, 240)
res = []
for v in SPEEDS:
    f.cmd(178, 0, v, -1)                     # DO_CHANGE_SPEED airspeed
    i0 = len(f.rows); f.pump(HOLD)
    seg = f.rows[i0 + len(f.rows[i0:]) // 2:]
    avg = lambda k: sum(r[k] for r in seg) / len(seg)
    ail = (avg("ail") - 1500) / 500 * 20     # left flaperon deg (+ = roll right)
    row = dict(tgt=v, ias=avg("ias"), thr=avg("thr"), pitch=avg("pitch"), roll=avg("roll"),
               elev_deg=-(avg("elev") - 1500) / 500 * 20, ail_deg=ail, rud_deg=(avg("rud") - 1500) / 500 * 25,
               climb=avg("climb"), alt=avg("alt"))
    res.append(row)
    print("tgt {tgt:4.1f} ias {ias:5.2f} thr {thr:5.1f}% pitch {pitch:5.2f} roll {roll:5.1f} "
          "elev {elev_deg:5.2f} deg(TE dn+) ail {ail_deg:5.2f} rud {rud_deg:5.2f} climb {climb:5.2f} alt {alt:5.1f}".format(**row), flush=True)
f.cmd(178, 0, 18, -1)
f.save()
