# Plane Maker build sheet: Anton's UAV

Every value Plane Maker needs, laid out by Plane Maker screen. Source data: `docs/dimensions.md`.
Units are metric. **ESTIMATE** marks values not measured.

## Reference axes
- Origin: **firewall face, on the centreline, at the pod bottom**.
- +Z aft, +Y up, +X right (Plane Maker's convention). The `acf/_cg*` and part positions all use this one origin.

## Standard > Weight & Balance
| Field | Value |
|---|---|
| Empty weight | 11.8 kg |
| Max weight (MTOW) | 14.0 kg |
| Fuel capacity | 2.2 kg (3 L petrol/oil, ~0.74 kg/L) |
| Fuel tank position | Z = 0.300 m, Y = 0.11 m (on the CG) |
| CG (empty and full, since the tank is on the CG) | Z = 0.300 m, Y ≈ 0.11 m **ESTIMATE** |
| CG limits (suggested) | fwd 0.255 m, aft 0.300 m |

## Standard > Viewpoint / speeds
| Field | Value |
|---|---|
| Vso / Vs (est. stall at MTOW, CLmax 1.4) | ~20 kt **ESTIMATE** |
| Vne | 60 kt **ESTIMATE** |
| Pilot viewpoint | Z = 0.10, Y = 0.25 (nose camera) |

## Standard > Engine specs
| Field | Value |
|---|---|
| Engine type | Reciprocating, carburetted |
| Number of engines | 1 |
| Max power | 4.1 hp (3.06 kW) at 8,500 rpm (DLE-35RA manual) |
| Idle rpm | 1,600 |
| Redline rpm | 8,500 |
| Throttle response | ~0.5 s spool **ESTIMATE** |

## Standard > Prop
| Field | Value |
|---|---|
| Prop | Fixed pitch, 2 blades, wood (SAIL 18x10) |
| Diameter | 0.457 m (18 in) |
| Pitch | 10 in, so blade angle ≈ **13.3° at 75 % radius** |
| Direction | Clockwise viewed from behind ("Beech CW" label on the box) |
| Prop location | Z = -0.16 m, Y = 0.06 m (thrust line), X = 0 **ESTIMATE ±2 cm** |
| Prop mass | ~0.15 kg **ESTIMATE** |

## Standard > Wings
Model the wing as **Wing 1** (inner, flat) plus **Wing 2** (upturned tips). The 100 mm flaps and ailerons are plates hinged behind the 340 mm wing, so the panel chord that carries them is 440 mm.

| Field | Wing 1 (inner) | Wing 2 (tips) |
|---|---|---|
| Root position (left panel) | X = 0.00, Y = 0.23, Z = 0.155 | X = 1.42, Y = 0.23, Z = 0.155 |
| Semi-length | 1.42 m | 0.514 m along the panel (0.50 m projected) |
| Root / tip chord | 0.44 / 0.44 m | 0.34 / 0.34 m |
| Sweep | 0° | 0° |
| Dihedral | 0° | 13.5° |
| Incidence | 1.5° | 1.5° |
| Airfoil | Clark Y (flat bottom, ~12 %) or NACA 4415 (closest stock to the measured ~14 % flat-bottom section) | same |
| Flaps | 0.20–0.80 m from the centreline, 23 % chord (100 mm of 440) | none |
| Ailerons | 0.81–1.42 m from the centreline, 23 % chord | none |
| Flap deflection | 0 / 15 / 30° **ESTIMATE** | |
| Aileron throw | ±20° **ESTIMATE** | |

Tip-to-tip projected span check: 2 × (1.42 + 0.514 × cos 13.5°) = 3.84 m ✔

## Standard > Wings: horizontal stabiliser (new carbon tail)
| Field | Value |
|---|---|
| Root LE | X = 0.00, Y = 0.17 (boom height **ESTIMATE**), Z = 1.570 |
| Semi-length | 0.325 m |
| Root / tip chord | 0.365 / 0.200 m |
| LE sweep | ~27° (straight for the centre 0.11 m each side, then swept). TE straight |
| Incidence | 0° **ESTIMATE** |
| Airfoil | Flat plate (carbon sandwich) |
| Elevator | Full span, 135 mm constant chord (≈ 45 % average) |
| Elevator throw | ±20° **ESTIMATE** |

## Standard > Wings: vertical stabiliser
| Field | Value |
|---|---|
| Root LE | X = 0.00, Y = 0.18, Z = 1.585 (rudder TE in line with the elevator TE **ESTIMATE**) |
| Height (semi-length) | 0.410 m |
| Root / tip chord | 0.345 / 0.200 m |
| LE sweep | ~19.5°. Rudder hinge line vertical |
| Airfoil | Flat plate |
| Rudder | Full height, ~135 mm constant chord (≈ 50 % average) |
| Rudder throw | ±25° **ESTIMATE** |

## Standard > Bodies
| Body | Position / size |
|---|---|
| Pod | Box, Z 0.00 → 0.77 m, width 0.175 m, height 0.22 m. Last 0.28 m tapers to the boom |
| Engine / cowl | Z -0.13 → 0.00, ~0.10 × 0.18 m (bare DLE35 with twin mufflers) |
| Tail boom | Carbon tube, Ø 0.020 m, Y ≈ 0.17, Z 0.77 → 1.95 m |

## Standard > Landing gear
| Field | Main gear (L/R) | Tail skid |
|---|---|---|
| Type | Fixed, carbon bow leg | Fixed skid (no wheel) |
| Position | X ±0.165, Z ≈ 0.00 **ESTIMATE** | X 0, Z ≈ 1.90 |
| Tyre diameter | 0.095 m **ESTIMATE** | — |
| Pod-bottom height at the mains | ~0.20 m **ESTIMATE**: the 18 in prop needs ≥ 0.17 m | |
| Steering | none (rudder only) | |

## Systems
- Electrical: 18 V avionics battery (from the switch panel). No alternator modelled.
- Autopilot: Here4 GNSS / ArduPilot-style FC. For SITL, X-Plane's own autopilot can stay off.
