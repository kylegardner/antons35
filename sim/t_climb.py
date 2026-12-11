"""Maximum climb rate, clean, full throttle.

Sawtooth climbs at fixed pitch angles: FBWA (pitch held by the autopilot, wings held level on
a heading), full throttle, along y = -300 m south of the runway (x -500..1300). Each run starts
wings level at 150 m and 18 m/s, holds the pitch for up to 50 s (or to 650 m), and the next leg
descends in GUIDED. At each pitch angle the speed settles to a steady value; the climb rate is
taken over the last 12 s as the energy rate (specific excess power)

    Ps = dh/dt + (V/g) dV/dt     (V = X-Plane true airspeed)

so a small leftover speed change does not bias it. Floor: 80 m above ground (X-Plane), or IAS
below 9 m/s, ends the run. Usage: t_climb.py [pitch_deg ...]
"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import ft

PITCHES = [float(s) for s in sys.argv[1:]] or [5, 10, 15, 20, 25, 30, 35, 40, 45]
LOW, TOP, FLOOR, RUN_S, WIN = 150, 650, 80, 50, 12
A, B = ft.rwy(-500, -300), ft.rwy(1300, -300)
HDG = 101.9                                      # runway bearing; legs are parallel to it
f = ft.FT("climb")
xp = ft.XP(["sim/flightmodel/position/y_agl", "sim/flightmodel/position/true_airspeed",
            "sim/flightmodel/weight/m_total"])
TEST = {"PTCH_LIM_MAX_DEG": 65, "TECS_SINK_MAX": 6, "THR_MAX": 100}
saved = {k: f.param(k) for k in TEST}
for k, v in TEST.items():
    f.param(k, v)

def goto(p, alt):
    f.m.mav.command_int_send(1, 1, 6, 192, 0, 0, -1, 1, 0, float("nan"),
                             int(p[0] * 1e7), int(p[1] * 1e7), float(alt))   # DO_REPOSITION
    f.pump(0.5)

def dist(p):
    x0, y0 = ft.rwy_xy(f.rows[-1]["lat"], f.rows[-1]["lon"])
    x1, y1 = ft.rwy_xy(*p)
    return math.hypot(x1 - x0, y1 - y0)

def wrap(a):
    return (a + 180) % 360 - 180

results = []; here, there = A, B
f.set_mode("GUIDED"); f.cmd(178, 0, 18, -1)
try:
    for th in PITCHES:
        hdg = HDG if there is B else HDG + 180
        goto(here, LOW)
        f.wait(lambda: dist(here) < 200 and abs(f.rows[-1]["alt"] - LOW) < 8, 300)
        goto(there, LOW)
        f.wait(lambda: abs(wrap(f.rows[-1]["yaw"] - hdg)) < 8 and abs(f.rows[-1]["roll"]) < 4
               and abs(f.rows[-1]["alt"] - LOW) < 8, 90)
        f.set_mode("FBWA")
        t0 = time.time(); s = []; why = "time"
        while time.time() - t0 < RUN_S:
            r = f.rows[-1]
            ail = max(-0.4, min(0.4, -0.05 * wrap(r["yaw"] - hdg)))
            f.sticks(ail=ail, elev=th / 65.0, thr=1.0)
            f.pump(0.1)
            x = xp.read(1)
            agl = x.get("sim/flightmodel/position/y_agl", 999)
            s.append((time.time(), r["alt"], r["ias"], x.get("sim/flightmodel/position/true_airspeed", float("nan")),
                      r["pitch"], r["roll"], r["thr"], x.get("sim/flightmodel/weight/m_total", float("nan"))))
            if agl < FLOOR: why = f"floor (AGL {agl:.0f} m)"; break
            if time.time() - t0 > 4 and r["ias"] < 9: why = f"slow (IAS {r['ias']:.1f})"; break
            if r["alt"] > TOP: why = "top"; break
        f.release(); f.set_mode("GUIDED"); f.cmd(178, 0, 18, -1); goto(there, LOW)
        w = [q for q in s if q[0] > s[-1][0] - WIN]
        span = w[-1][0] - w[0][0]
        if span < 8 or s[-1][0] - s[0][0] < 15:
            print(f"pitch {th:4.0f}: too short ({span:.0f} s window, ended: {why})", flush=True)
        else:
            g = 9.81
            dh = w[-1][1] - w[0][1]
            dE = (w[-1][3] ** 2 - w[0][3] ** 2) / (2 * g)
            res = dict(pitch_cmd=th, climb=(dh + dE) / span, dhdt=dh / span,
                       ias=sum(q[2] for q in w) / len(w), tas=sum(q[3] for q in w) / len(w),
                       ias_drift=(w[-1][2] - w[0][2]) / span, pitch=sum(q[4] for q in w) / len(w),
                       roll_max=max(abs(q[5]) for q in w), thr_min=min(q[6] for q in w),
                       alt0=w[0][1], alt1=w[-1][1], span=span, mass=w[-1][7], ended=why)
            results.append(res)
            print(f"pitch {th:4.0f}: climb {res['climb']:5.2f} m/s (dh/dt {res['dhdt']:5.2f}) at IAS {res['ias']:4.1f} "
                  f"(drift {res['ias_drift']:+.2f} m/s/s), TAS {res['tas']:.1f}, pitch {res['pitch']:.1f}, "
                  f"{res['alt0']:.0f}-{res['alt1']:.0f} m over {span:.0f} s, ended: {why}", flush=True)
        here, there = there, here
finally:
    f.release(); f.set_mode("GUIDED"); f.cmd(178, 0, 18, -1)
    for k, v in saved.items():
        if v is not None:
            f.param(k, v)
    print("restored", {k: f.param(k) for k in saved}, flush=True)
    f.set_mode("RTL")                       # loiter over home at RTL_ALTITUDE
    f.pump(2); f.save(); xp.close()
    out = os.path.join(os.path.dirname(__file__), "logs", "climb_results.json")
    if results:
        json.dump(results, open(out, "w"), indent=1)
    print("RESULTS", json.dumps(results), flush=True)
