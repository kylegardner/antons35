"""TECS step tests in the AUTO loiter (radius 300 m): altitude steps at constant speed,
then speed steps at constant altitude. Optional NAME=VALUE params are set first."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

f = ft.FT("tecs")
for a in sys.argv[1:]:
    k, v = a.split("="); print(k, f.param(k, float(v)))
la, lo = ft.rwy(600, -300)

def loiter_alt(alt):
    f.upload_mission([(22, 12, 0, 0, 0, 0, 0, 50), (17, 0, 0, 300, 0, la, lo, alt)])
    f.m.mav.mission_set_current_send(1, 1, 2)

def step(kind, val, hold, base_alt, base_spd):
    i0 = len(f.rows)
    if kind == "alt":
        loiter_alt(val)
    else:
        f.cmd(178, 0, val, -1)
    f.pump(hold)
    seg = f.rows[i0:]
    t0 = seg[0]["t"]
    if kind == "alt":
        a0 = seg[0]["alt"]; d = val - a0
        prog = [(r["alt"] - a0) / d for r in seg]
        t90 = next((r["t"] - t0 for r, p in zip(seg, prog) if p >= 0.9), float("nan"))
        over = max(prog) - 1
        spd = max(abs(r["ias"] - base_spd) for r in seg)
        fin = sum(r["alt"] for r in seg[-40:]) / 40 - val
        thr_sat = sum(1 for r in seg if r["thr"] >= 99 or r["thr"] <= 1) / len(seg)
        print(f"ALT {a0:.0f}->{val:.0f}: t90 {t90:.1f}s overshoot {over*100:.0f}% max |dV| {spd:.1f} m/s "
              f"final err {fin:+.1f} m, rate {max(abs(r['climb']) for r in seg):.1f} m/s, throttle at a limit {thr_sat*100:.0f}% "
              f"(thr {min(r['thr'] for r in seg)}-{max(r['thr'] for r in seg)}%)", flush=True)
    else:
        v0 = seg[0]["ias"]; d = val - v0
        prog = [(r["ias"] - v0) / d for r in seg]
        t90 = next((r["t"] - t0 for r, p in zip(seg, prog) if p >= 0.9), float("nan"))
        over = max(prog) - 1
        alt = max(abs(r["alt"] - base_alt) for r in seg)
        fin = sum(r["ias"] for r in seg[-40:]) / 40 - val
        print(f"SPD {v0:.1f}->{val:.0f}: t90 {t90:.1f}s overshoot {over*100:.0f}% max |dH| {alt:.1f} m final err {fin:+.2f} m/s "
              f"(thr {min(r['thr'] for r in seg)}-{max(r['thr'] for r in seg)}%, pitch {min(r['pitch'] for r in seg):.1f}..{max(r['pitch'] for r in seg):.1f})", flush=True)

f.set_mode("AUTO"); f.release()
f.cmd(178, 0, 18, -1)
loiter_alt(200)
f.wait(lambda: abs(f.rows[-1]["alt"] - 200) < 3 and abs(f.rows[-1]["climb"]) < 0.4, 120)
step("alt", 250, 60, 200, 18)
step("alt", 200, 70, 250, 18)
step("spd", 22, 35, 200, 18)
step("spd", 15, 40, 200, 18)
step("spd", 18, 30, 200, 18)
f.save()
