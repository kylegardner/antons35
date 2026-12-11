# Antons35 in ArduPilot SITL + X-Plane 12

Test flown 2026-12-11 at YSFY (Sandfly), runway 09/27 (X-Plane calls it 10/28, 101.9° true).
Aircraft: `Aircraft/Gardner Avionics/Antons35/Antons35.acf` (rev B), CG 300 mm, 13.9 kg with 1.1 kg fuel.

## Files

| File | What it is |
|---|---|
| `xplane_plane.json` | SITL DREF map. Copy into the SITL run directory. |
| `antons35_sitl.parm` | ArduPlane boot defaults, including the tuned values below. |
| `ft.py` | Flight-test helper (MAVLink on udp 14571, X-Plane RREF reader, runway frame). `python3 ft.py` prints status; `python3 ft.py param NAME [VALUE]`. |
| `t_*.py` | One script per test: takeoff, autotune, aspdcal, sweep, tecs, handling, stall, circuits, climb. |
| `logs/` | CSV from each run (`*_HHMMSS.csv`), plus the circuits console output. |

## Running

1. Start X-Plane 12 with the Antons35 on YSFY runway 10. Using the X-Plane web API:
   ```bash
   curl -s -X POST http://localhost:8086/api/v3/flight -H 'Content-Type: application/json' -d '{"data":{"aircraft":{"path":"Aircraft/Gardner Avionics/Antons35/Antons35.acf"},"runway_start":{"airport_id":"YSFY","runway":"10"}}}'
   ```
   Restarting the flight this way also clears X-Plane's replay. Save the replay first (File → Save Flight → Replay) if you want it.
2. Run SITL from a directory holding `xplane_plane.json`:
   ```bash
   arduplane --model xplane --defaults Tools/autotest/models/plane.parm,antons35_sitl.parm --home -42.9817557,147.2054928,193,102
   ```
3. Use MAVProxy as a router: `--master tcp:127.0.0.1:5760 --out udp:127.0.0.1:14550 --out udp:127.0.0.1:14571`.
4. Run the scripts with pymavlink. They send RC overrides as system id 255.

## Outputs (flaperons)

| SERVO | Function | X-Plane dataref | Travel |
|---|---|---|---|
| 1 | 24 FlaperonLeft | `aileron1_deg[0]` (outer surface) | ±20° |
| 6 | 25 FlaperonRight | `aileron1_deg[1]` (outer surface) | ±20° |
| 2 | 19 Elevator | `elevator1_deg[8,9]` | ±20° |
| 3 | 70 Throttle | `ENGN_TRQ[0]` | 0–3.4 N·m |
| 4 | 21 Rudder | `rudder1_deg[10]` | ±25° |
| 5 | 3 Flap (inner) | `flap1_deg[0,1]` | 0–30° |

Manual flap is on RC6 (`RC6_OPTION 208`).

| Flap | Inner flaps | Outer flaperon droop | Roll authority |
|---|---|---|---|
| 50 % | 15° | 10° | Roll right still gives L 20 / R −10 |
| 100 % | 30° | 20° | None left |

Keep flap at 50 % or less.

## Results

### Takeoff (AUTO, no flap)

- Liftoff after about 12 m of ground roll at 10 m/s IAS (4 s).
- 50 m reached in 6–13 s.
- Very overpowered: at full throttle it climbs at 17° pitch while still accelerating to 30 m/s.

### Autotune (level 6)

| Axis | P | I | D | FF | TCONST |
|---|---|---|---|---|---|
| Roll | 0.856 | 0.856 | 0.054 | 0.867 | 0.5 |
| Pitch | 0.792 | 0.594 | 0.0067 | 0.446 | 0.75 |

### Airspeed calibration

ARSPD_RATIO 2.09. The sensor matches X-Plane IAS within 0.2 m/s.

### Airspeed sweep (level, 200 m)

| IAS (m/s) | Throttle | Pitch | Elevator (TE down) |
|---|---|---|---|
| 14 | 11 % | +3.5° | 0.3° |
| 18 | 13 % | +0.4° | 0.5° |
| 22 | 17 % | −1.6° | 0.7° |
| 26 | 22 % | −2.6° | 0.9° |

The elevator trim gradient is nearly flat, which means a small static margin.

### Maximum climb (`t_climb.py`)

**Test method:**
- Full throttle, clean, wings level, 13.9 kg, no wind.
- Legs run along y = −300 m, south of the runway.
- Each run holds one pitch angle in FBWA, so the speed settles by itself.
- The climb rate comes from the last 12 s before 650 m (about 450–650 m above home), as the energy rate dh/dt + (V/g)·dV/dt, with V the X-Plane TAS.
- The speed drift was under 0.05 m/s per second in every run, so dh/dt and the energy rate agree within 0.2 m/s.
- Results are in `logs/climb_results.json`, with the console output (`climb_console_5-40.txt`, `climb_console_44.txt`) and CSV logs alongside.

| Pitch | IAS (m/s) | TAS (m/s) | Climb (m/s) |
|---|---|---|---|
| 44° | 17.5 | 18.4 | 13.6 |
| 40° | 19.9 | 20.9 | 14.3 |
| 35° | 22.9 | 24.0 | 15.3 |
| 30° | 27.3 | 28.6 | 16.3 |
| 25° | 32.4 | 34.0 | **16.7** |
| 20° | 36.6 | 38.4 | 16.0 |
| 15° | 40.7 | 42.7 | 14.6 |
| 10° | 45.0 | 47.3 | 12.2 |
| 5° | 49.1 | 51.2 | 9.0 |

**Results:**
- **Best climb: about 16.7 m/s at about 32 m/s IAS,** at 25° pitch.
- **At 18 m/s IAS: about 13.8 m/s,** at about 44° pitch (interpolated between 17.5 and 19.9 m/s).
- At full throttle, even a 5° climb settles at 49 m/s, nearly twice AIRSPEED_MAX (26 m/s). Full throttle should be limited in normal flight.

**How believable this is:**
- These figures depend on the engine model: 3.4 N·m at about 8500 rpm, or 4.1 hp.
- If the real engine and prop give less power, the climb rate falls roughly in proportion to the power lost.

**Why TECS couldn't be used:**
- TECS was tried first, with SPDWEIGHT 2 so pitch holds the speed.
- At 12–14 m/s it pitched past 60°, and the speed swung between 4.5 and 20 m/s, so it couldn't hold a steady low speed at full power.

### TECS

| Setting | Value |
|---|---|
| TECS_TIME_CONST | 5 |
| TECS_THR_DAMP | 0.8 |
| TECS_VERT_ACC | 3 |
| THR_SLEWRATE | 25 |
| TRIM_THROTTLE | 13 |
| TECS_SINK_MIN | 1.5 |
| TECS_CLMB_MAX | 5 |

- Speed steps 18→22 m/s overshoot about 12 %.
- Speed steps 15→18 m/s overshoot about 35 %.
- Altitude holds within 2 m through the speed steps.
- Descents are limited by idle sink, about 2.3 m/s (L/D about 13).

### Handling (MANUAL, 18 m/s)

**Pitch sensitivity:**
- About 0.32 g and 10°/s of pitch rate per degree of elevator.
- A 1 s pulse of 4° gives 1.76 g.
- The phugoid is lightly damped.

**Spiral stability:** spirally unstable to the left. Hands off at trim for 12 s it reaches −16° roll and turns 54° of heading.

### Stalls

| Configuration | Break IAS | Notes |
|---|---|---|
| FBWA clean | 8.5 m/s | Benign, lost 5 m |
| FBWA 50 % flap | 7.8 m/s | Left wing drop, roll to 79°, lost 22 m |
| MANUAL clean | 7.1 m/s | Nose to −56°, lost 57 m |
| MANUAL 50 % flap | — | Crashed: see below |

**MANUAL 50 % flap crash:**
- Lowering 50 % flap with the elevator at neutral pitched the nose down at 28°/s.
- The aircraft went inverted and crashed.
- The old script held a neutral stick while the flaps ran. `t_stall.py` now holds pitch during flap travel, aborts below 150 m or at −30° pitch, and stops if it can't regain the test height.

**Why the stall speeds are low:** they are below the 10.5 m/s estimate, which would need CLmax about 2.0. X-Plane's alpha at the break, 27–32°, is not realistic either. The wing uses the X-Plane airfoil "Clark-Y (good propeller).afl", which is a propeller section.

### Flap trim change

In FBWA at 18.6 m/s, 50 % flap needed about 9° more TE-up elevator.

### Circuits and landing (`t_circuits.py`)

- Three left-hand circuits at 60 m and 18 m/s.
- DO_LAND_START approach from the west with 30 % flap and a 2.9° glide slope at 14 m/s.
- Flare at 2.8 m, touchdown on the centreline 130 m past the threshold.
- Rollout 181 m.

### Ground handling

Ground steering with the fixed skid is weak: half rudder at 3 m/s turned only 17° in 40 s.

## Suggested changes

1. **Move the CG forward** to about 270–280 mm and/or cut elevator throw to about ±12°. Pitch is very sensitive and the static margin looks to be around 4 %.
2. **Use a real wing airfoil** in Plane Maker, e.g. "NACA 2412 (popular).afl". Stall speed and stall behaviour are not credible with the propeller airfoil.
3. **Limit flap to 30–50 %,** and add flap→elevator mixing or check the flap downwash in the .acf. Flaps cause a large nose-down trim change, and 100 % flap leaves the flaperons no roll authority.
4. **Reduce power or THR_MAX.** Cruise needs only 13 % throttle. At full throttle it climbs at about 14 m/s and 44° pitch even at 18 m/s, and settles near 49 m/s in a shallow climb.
5. **Increase dihedral or move mass down** to fix the left spiral. Check prop torque too.
6. **Use a steerable tailwheel or skid** for better ground handling.
