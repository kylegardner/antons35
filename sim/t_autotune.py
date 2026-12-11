"""AUTOTUNE: full-stick roll and pitch doublets in AUTOTUNE mode, steering back to the
loiter point between them. Ends in LOITER (leaving the mode saves the gains)."""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__file__))
import ft

DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 300
f = ft.FT("autotune")
gains = ["RLL_RATE_P", "RLL_RATE_I", "RLL_RATE_D", "RLL_RATE_FF", "PTCH_RATE_P", "PTCH_RATE_I",
         "PTCH_RATE_D", "PTCH_RATE_FF", "RLL2SRV_TCONST", "PTCH2SRV_TCONST"]
before = {g: f.param(g) for g in gains}
print("before", before)
print("AUTOTUNE_LEVEL", f.param("AUTOTUNE_LEVEL"))
cx, cy = 600, -300
f.sticks(thr=0.5)
f.set_mode("AUTOTUNE")
t0 = time.time()

def hold(a, e, dt, thr=0.5):
    f.sticks(ail=a, elev=e, thr=thr); f.pump(dt)

def steer_home():
    """Bank toward the centre until pointing at it (max 8 s), climbing if low."""
    for _ in range(40):
        r = f.rows[-1]; x, y = ft.rwy_xy(r["lat"], r["lon"])
        dist = math.hypot(x - cx, y - cy)
        brg = (ft.RWY_BRG + math.degrees(math.atan2(cy - y, cx - x))) % 360
        err = (brg - r["yaw"] % 360 +540) % 360 - 180
        e = 0.3 if r["alt"] < 80 else (-0.2 if r["alt"] > 140 else 0)
        if dist < 250 or abs(err) < 20:
            hold(0, e, 0.5); return dist
        hold(0.6 if err > 0 else -0.6, e, 0.2)
    return dist

n = 0
while time.time() - t0 < DUR:
    n += 1
    hold(1, 0, 1.0); hold(-1, 0, 1.0); hold(0, 0, 1.5)     # roll doublet
    hold(0, 1, 0.8); hold(0, -1, 0.8); hold(0, 0, 1.5)     # pitch doublet
    d = steer_home()
    r = f.rows[-1]
    print(f"cycle {n} t{time.time() - t0:5.0f} alt {r['alt']:5.1f} ias {r['ias']:4.1f} dist {d:4.0f}", flush=True)
f.sticks(thr=0.5); f.pump(2)
f.set_mode("LOITER"); f.release(); f.pump(3)
after = {g: f.param(g) for g in gains}
for g in gains:
    print(f"{g:16s} {before[g]:.4f} -> {after[g]:.4f}")
f.save()
