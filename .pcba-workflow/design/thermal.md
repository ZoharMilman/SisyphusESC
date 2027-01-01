# Thermal architecture (G1)

2026-12-29. Owner summary, sources and script: `docs/design/heat-path/`. Nothing measured. Tags: [doc] opened source, [calc] script, [est] estimate.

## Rating conditions
Phase current, four motors loaded, 25.2 V, battery current = 4 x phase current (just below full duty, the worst mix), 48 kHz, 42 x 42 mm, 6 layers, 2 oz in and out, air 30 °C at the board. Limits: junction 125 °C [doc, TI recommended], board 100 °C [est, processor 105 °C junction less self-heating and margin]. The listed 85 °C ambient of the processor is exceeded near the limit.

| Requirement | Result, unfavourable / expected / favourable | Verdict |
|---|---|---|
| PWR-2, 45 A, sink B 18 mm, 10 m/s | 39 / 50 / 65 A | Expected yes, unproven |
| PWR-6, 25 A bare, 10 m/s | 11 / 16 / 27 A | **Fails.** 25 A makes 28 W, about 15 W is allowed |
| PWR-6, 45 A for 10 s bare | from 45 °C: 5 / 7 / 13 s | **Fails.** For 10 s: 33 / 38 / 49 A from 45 °C, 27 / 32 / 43 A from 60 °C |
| PWR-7, 55 A for 10 s from steady 45 A, sink B | junction 143 / 104 / 72, board 136 / 102 / 74 °C | Misses the board limit by 2 °C as expected |

Sink figures use the 0.5 mm, 5 W/mK pad; the chosen 1.0 mm pad gives 39 / 49 / 64 A. Sink A = pad on the packages only. Sink B = also 4 cm2 of GND copper through a second pad. A gives 32 / 41 / 55 A.
**Proposed PWR-6:** 15 A continuous, 30 A for 10 s from a board at 60 °C or less, 10 m/s, 30 °C.

## Loss budget, whole board, 45 A, sink B [calc]
| Source | W | Basis |
|---|---|---|
| Bridges | 43 | Formula of `motor_stage.py`, reproduced: 11.4 W per motor at 125 °C. Here at actual temperature |
| Planes, VBAT and GND | 5.7 | emc.md: I2 R/3, GND half as much again |
| Battery pads | 2.0 | Half-circle spreading 4 to 12 mm, outer pours included [est geometry] |
| Phase copper | 3.8 | 0.5 mohm per motor [est, 0.3-0.9] |
| Shunts | 1.6 | 0.2 mohm |
| Drivers, logic | 2.3 | 0.33 W per driver, 1 W logic [est] |

`motor-drive.md` has 1.0 W copper per motor for the whole path. That is replaced here by phase copper plus planes and pads (2.9 W per motor).

## Network
| Element | Good / expected / bad | In parallel | Source |
|---|---|---|---|
| Junction to top | 2.1 K/W | 12 | [doc] TI 4.4 |
| Pad on package, 0.5 mm at 5 W/mK | 3.7 / 5.1 / 7.5 K/W | 12 | 1.12 K cm2/W scaled from the 1 mm value [doc], contact 30 / 22 / 15 mm2 [est] |
| Pad on package, 1.0 mm at 7.5 W/mK | 5.8 K/W expected | 12 | 0.198 °C in2/W at 10 psi [doc] |
| Junction to board copper | 2.1 / 3.1 / 5.1 K/W | 12 | 1.1 [doc] plus spreading and vias [est] |
| Second pad, 4 cm2 | 0.78 K/W | 1 | 1.4 mm at 5 W/mK [calc] |
| Sink to air, 18 mm, 10 m/s | 0.59 / 0.73 / 0.92 K/W | 1 | 0.98 at 3.05 m/s [doc], square-root scaling, derate 1.0 / 1.25 / 1.6 [est] |
| Board face to air, 10 m/s | 87 / 63 / 49 W/m2K | 1 face with sink, 2 bare | Laminar plate + 5 radiation; TI board brackets 20-54 against 37 calculated at 2.5 m/s |
| Heat capacity | 8.7 J/K board, about 16 J/K sink | | [est] |

With sink B the board settles in about a minute. A 5 Ah battery lasts 100 s at 180 A, so steady state is reached in flight.

Evidence against: TI's 50 x 36 mm board lost 10.36 W at 25.3 A input and 100 % duty, about three times its transistor conduction loss. Copper and connector estimates here may be low.

## Mechanical choice
- **Since the 47 mm placement: 36 x 36 mm, 18 mm overall, on the transistors only** (docs/design/sizing-25A). Motor pads start 19.95 mm from the centre, 1.95 mm clear; relieve the edge where a 1206 capacitor stands beside it (only C47: 0.56 mm outside the edge, up to 1.9 mm high. Base 36.0 +0/-0.2 mm, or a 1 x 1 mm chamfer at x 13, y -18). The figures below were for 45 A continuous: sink 40 x 40 mm, 18 mm overall, aluminium pin fins. 15 mm leaves 4 °C at 10 m/s, 12 mm fails. Custom or modified: no off-the-shelf part with 25.5 mm M3 holes was found. About 20 g [est].
- Transistor pad 1.0 mm, 7.5 W/mK class (Tflex HD90000). **Its breakdown voltage is not listed.** Confirm 500 V or more (N-17), or use Gap Pad HC 5.0, 5000 Vac [doc]: 6 °C hotter at 1.0 mm.
- Stops: 1.80 +/-0.05 mm from board to sink face, for 1.05 mm packages and a pad pressed to 0.75 mm. Second pad 2.5 mm nominal, pressed to 1.8 mm. Compression is [est]: curves were not readable. Shims allow correction.
- Pad force roughly 25 N on the packages at 10 psi and 20-40 N on the second pad [est]. Four M3 screws carry it easily. The stops take the rest.
- Top metal treated as live. A torn pad connects one phase, or more, to the sink. The 10 nF and 1 Mohm link then gives no trip and no sign: ohmmeter test after every fitting (emc.md section 11).
- Aluminium is hot (about 70 °C). It needs open air: 10 m/s at the fins.
- Second pad and sink B, here and in the tables: superseded by the 36 x 36 x 18 mm sink on the transistors only.

## Sensing and firmware
- One 10k NTC per motor on PB1, on L1 GND copper beside the middle package of its motor, outside the sink pad, away from shunt and battery pads.
- The new AM32 target needs `USE_NTC` **and** `HAVE_CONVERT_TEMPERATURE`. With the NTC flag alone, the ST build uses the processor's own sensor (`main.c` line 2304).
- `limits.temperature` works only for 70 to 140, anything else switches it off (line 743). One degree above the limit the duty ceiling falls to about 22 % (line 2412: from half throttle toward zero over -10 to +10 °C). Treat it as a last resort. Start: 100 °C minus measured offset, telemetry warning 15 °C lower.

## Inner copper, 45 A, sink B
| oz | Planes + pads, W | Junction / board max, °C | Rating with sink / bare |
|---|---|---|---|
| 0.5 | 24.4 + 3.1 | 116 / 125 | 39 / 13 A |
| 1 | 11.7 + 2.5 | 99 / 100 | 45 / 15 A |
| **2** | 5.7 + 2.0 | 90 / 89 | 50 / 16 A |

No outer pours at the battery pads: 1 oz gives 129 °C, 2 oz 98 °C. Fallback: 8 layers with six 1 oz inner layers.

## Rules for the layout
| ID | Rule |
|---|---|
| TH-01 | Inner copper 2 oz. Needed for 25 A at 5 m/s with the 47 mm placement: 1 oz gives about 22 A (docs/design/sizing-25A). JLCPCB lists 2 oz inner copper for multilayer boards; price open |
| TH-02 | Battery and ground pads: pours on L1 and L6 at least 10 mm around the pad, stitched to the inner layers, no neck |
| TH-03 | Under the sink outline, nothing on L1 higher than the packages (1.05 mm). Low parts moved to L1 stay outside both pads, 0.85 mm high or less |
| TH-04 | Dropped 2026-12-31: the sink sits on the transistors only (docs/design/sizing-25A) |
| TH-05 | Vias from VIN and PGND copper beside each package to the planes: at least 8 each, 0.3 mm |
| TH-06 | Screw stops at the four holes: 6.5 mm circle free of parts and foreign copper on both sides |
| TH-07 | NTC within 5 mm of the middle package, 5 mm or more from shunt and battery pads |
| TH-08 | Phase copper, hot: A and B 0.2 mohm or less each, C 1.5 mohm or less (inner transistor, L4 strip). Was 0.5 mohm for two phases, which the placement cannot meet |
| TH-09 | Processors, oscillators and electrolytics not opposite the bridge packages where space allows, and not beside the battery pads |

Settled 2026-12-31 by dropping TH-04. It was: TH-04 needs about 400 mm2 on the side to which `motor-drive.md` also moves 150 mm2 of parts. If it fails at G3, sink A applies: 41 A at 48 kHz.

## What changes with two 36 x 36 mm boards
Bare rating about 13 A with free air on both faces, less in a stack. The sink must sit on the outer face. Same package count, so the junction path is unchanged; sink area falls by about 20 %.

## Tests (G7)
| Test | Setup | Pass or stop |
|---|---|---|
| Heat path | One bridge pair, 10 to 40 A direct current, four-wire volts, thermocouples | K/W against the network; stop at 110 °C |
| Air speed | Hot-wire probe at board and fins, on the frame | 10 m/s, or restate the rating |
| Bare rating | Four motors, 10 / 15 / 20 / 25 A, until under 1 K per minute | 15 A at 100 °C board or less |
| Bare peak | 30 and 45 A from 45 and 60 °C | Time to 100 °C board |
| Sink rating | 25 / 35 / 45 A, at least 5 min, then 55 A for 10 s. Bench supply or battery bank | 100 °C board, 125 °C junction (from sensor plus offset) |
| Processor temperature | During the sink rating test, read the processor's own sensor on all four motors | 105 °C junction, the limit of the fitted grade. Its 85 °C ambient rating is exceeded near full load, so users must be told |
| Pad | Print on pad at 12 places, thickness after use, board bow | Full print, stop height reached |
| Copper drop | Battery pads to each bridge at 180 A | Planes and pads 8 W or less |
| NTC offset | Still and moving air, with and without sink | Sets the AM32 limit |

Infrared needs equal emissivity (tape or paint). Under the sink use thin thermocouples.

## Not known
Air speed at the board, exposed top-metal area and potential, real battery connector and its loss (180 A continuous needs its own check; an 8 AWG lead alone makes about 67 W per metre), shunt datasheet, laminate glass transition of the ordered stackup, sink values above 3 m/s, motor-wire heat (ignored; thin wires heat the board, thick ones cool it).
