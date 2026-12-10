# Anton's UAV: airframe dimensions from photos

Measured from the photos in `Real Photos/` plus Kyle's tape-measure photos (IMG_6357–6367) with the steel rule in shot. Figures are ±1–2 cm unless noted;
anything marked **ESTIMATE** or **UNKNOWN** needs a tape measure before it goes into Plane Maker.

## Given
| Item | Value |
|---|---|
| Engine | DLE35 (35 cc single-cylinder petrol, twin canister mufflers) |
| Propeller | SAIL 18x10 wood, 2-blade (label in IMG_1308) |
| MTOW | 14 kg |
| Fuel | 3 L tank, the only payload. Petrol/oil mix at ~0.74 kg/L is ~2.2 kg |
| Empty weight (derived) | **~11.8 kg** (MTOW minus full fuel) |
| Fuel tank position | On the CG (confirmed by Kyle), so CG does not shift as fuel burns |
| CG (Kyle, corrected) | **~300 mm aft of the firewall**, so ~155 mm aft of the wing LE (≈ 38 % of the 410 mm MAC with flaps/ailerons, ≈ 46 % of the bare 340 mm chord). See stability check |
| Wingspan | 3.80 m |

## Wing (high wing on top of the pod, constant chord)
| Item | Value | Source photos |
|---|---|---|
| Chord | **34 cm** (constant, rectangular planform; ~333 mm on the tape in IMG_6357) | 1267 foam core on rule (34 cm); 1245/1248 on aircraft (32–35 cm) |
| Max thickness | ~4.8 cm (t/c ≈ 14 %) | 1254, 1268 |
| Airfoil | Flat-bottomed (Clark Y-like), rounded LE | 1254, 1267, 1268 |
| Spar tube | ~11–13 cm aft of LE (~35 % chord) | 1267 |
| Wing area (derived) | ≈ 1.29 m² bare wing; ≈ 1.54 m² including the 100 mm flaps/ailerons | 3.8 × 0.34 + surfaces |
| Aspect ratio (derived) | ≈ 11.2 bare; ≈ 9.4 with surfaces | |
| Wing loading at MTOW | ≈ 10.8 kg/m² bare; ≈ 9.1 kg/m² with surfaces | |
| Panels | Centre section plus outer panels with taped joints | 1147–1161, 1245, 1248 |
| Dihedral | **0°** across the main wing (confirmed by Kyle). Only the wingtip panels are angled up (see below) | Kyle; 1200–1202, 1231–1233 |
| LE position | ~14.5 cm aft of the pod front face (firewall) | 1305 |
| Incidence | **1.5°** to the pod/boom (Kyle) | Kyle |
| Flaps (each side) | 200–800 mm from centreline, 100 mm chord | Kyle |
| Ailerons (each side) | 810–1420 mm from centreline, 100 mm chord | Kyle |
| Flap/aileron build | 4 mm flat carbon sandwich (3 mm foam core), hinged to the rear of the wing TE | Kyle |
| Wingtip panels | Kink at **~1390 mm** from centreline (panel joint in IMG_6359), so the tip panel is ~510 mm long. Dihedral **13.5°** (Kyle). The ailerons run to 1420 mm, just past the kink | Kyle, 6357, 6359 |

## Fuselage pod (box section, aramid/carbon)
| Item | Value | Source photos |
|---|---|---|
| Length, firewall to tail-cone tip | ~77 cm | 1257, 1259, 1261 |
| Width (outer, incl. side rails) | ~17.5 cm | 1301 |
| Height (front) | ~22 cm | 1307 |
| Tail cone | Tapers over the last ~25–30 cm to the boom | 1303, 1257 |
| Engine + prop hub ahead of firewall | ~15–18 cm (**ESTIMATE**) | 1307 |
| Thrust line | ~6 cm above the pod bottom | 1307 |

## Tail boom
| Item | Value |
|---|---|
| Material | Carbon tube, OD ≈ 2 cm (1257) |
| Tail moment arm | Wing LE to stab LE ≈ 1425 mm. Wing ¼-chord to stab ¼-chord ≈ 1430 mm |

## Tail (conventional: fin and rudder on a horizontal stab with elevator)
**Use the new carbon tail** (1264–1300). The orange tail in the field photos is retired (Kyle).

Tailplane position: **1570–1930 mm aft of the firewall** (Kyle). That 360 mm root chord agrees with the photo measurement.

| Item | Value | Source photos |
|---|---|---|
| H-stab span | **~650 mm** (IMG_6365; ~310 mm each side of the boom in IMG_6362) | 6365, 6362, 1264 |
| H-stab root chord (incl. elevator) | **~365 mm** (Kyle: 1570–1930 mm from firewall = 360 mm) | 6365, Kyle |
| H-stab tip chord | ~200 mm. LE straight for the centre ~220 mm, then swept back to the tips | 6365 |
| Elevator chord | **~135 mm**, constant, full span | 6365 |
| H-stab area (derived) | ≈ 0.19 m² | |
| Fin height (above boom) | **~410 mm** | 6366 |
| Fin root chord (incl. rudder) | **~340–350 mm** | 6367, 1271 |
| Fin tip chord | ~200 mm (swept LE, rudder hinge line vertical) | 6366, 1266 |
| Rudder chord | ~130–145 mm, constant, full height | 6367, 1266 |
| Fin area (derived) | ≈ 0.11 m² | |

## Landing gear
| Item | Value |
|---|---|
| Main gear | Carbon bow leg near the firewall, two wheels (1223–1226, 1305) |
| Wheel diameter | ~9–10 cm (**ESTIMATE**) |
| Track | ~30–35 cm (**ESTIMATE**) |
| Configuration | **Taildragger with a tail skid** (no tail wheel, confirmed by Kyle). Skid position assumed at the tail, under the stab |

## Stability check (rough)
Treating the 100 mm flaps/ailerons as extending the chord to 440 mm from 200 to 1420 mm:
- Wing area ≈ 1.54 m², MAC ≈ 410 mm (LE straight, so the MAC LE is the wing LE), AR ≈ 9.4.
- Horizontal tail volume Vh = 0.19 × 1.43 / (1.54 × 0.41) ≈ **0.43**. Vertical tail volume Vv ≈ 0.025.
- Estimated neutral point ≈ 0.36–0.40 MAC ≈ **150–165 mm aft of the wing LE ≈ 295–310 mm from the firewall** (pod effect included roughly).
- **The CG at 300 mm is at or very near the neutral point, so the static margin is about 0 ± 5 %.** That is marginal.
- The biggest uncertainty is the wing LE position (photo estimate 145 mm ± ~30 mm from the firewall). A tape measurement would firm this up.
- For a ~10 % static margin, the CG would be ~255–270 mm from the firewall. If the aircraft has already flown well at 300 mm, trust that over this estimate.

## Still needed from Anton
1. Wing LE distance from the firewall (tape), to pin down the static margin.
2. Does the aileron stop at the wingtip kink (~1390 mm) or run to 1420 mm?
3. Main wheel diameter (using ~95 mm from photos until measured).
