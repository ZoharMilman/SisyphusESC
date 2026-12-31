# Noise and grounding design - Sisyphus A0

Gate G1 (architecture), 2026-12-29. Status: proposal for the combined architecture review. No parts are chosen and nothing is measured. The plain-language version is `docs/design/noise/README.md`.

**Why this record exists:** the profile has a motor drive, switching supplies and external cables. No product standard or emission limit applies: the owner asked for a prototype with no formal compliance. The target is that the board does not disturb itself or the flight controller.

**Source tags:** `calc` = calculated here, inputs shown. `est` = engineering estimate, not backed by a document. `[n]` = document in the source list, opened on 2026-12-29.

## 1. Main choices

| # | Choice | Reason in one line |
|---|---|---|
| 1 | One ground net, never split | Every gate, sense and data track would have to cross the split |
| 2 | 6 layers, 1.6 mm, 2 oz outer **and 2 oz inner** | Six are enough for noise. The default 0.5 oz inner copper is not enough for 180 A |
| 3 | Transistors on one side, facing away from the flight controller, control parts on the other | The board's own ground planes then sit between the motor copper and the flight controller |
| 4 | Voltage edge 30 to 60 ns, first build 50 ns, set by gate resistors | Slower costs heat, faster costs voltage margin |
| 5 | Three groups of bus capacitors, bulk one on short legs at the battery pads | They handle different time scales |
| 6 | Heatsink insulated from the transistors, joined to ground through a capacitor and a resistor | Quiet like a grounded one, but a punctured pad does not become a dead short |
| 7 | External compass on a mast, 150 mm or more from the board and battery leads | Distance is the only practical remedy against 180 A |

## 2. Noise map

| Source | Path | Victim and symptom | Remedy (rule) | Owner |
|---|---|---|---|---|
| Current step at each half bridge, 24-48 kHz, ringing expected around 50-150 MHz (`est`: 3 nH with 1.5 nF gives 75 MHz) | Loop inductance, magnetic field | Transistor overvoltage; false zero crossings | N-06, N-07, N-10, N-12 | motor drive |
| Phase voltage edge, 0.3-0.7 V/ns | Stray capacitance | Divided back-EMF, shunt amplifier, crystal, flight controller above | N-03, N-04, N-15, N-16 | layout |
| Phase edge into the heatsink, 1-3 mA per transistor per edge (`calc`) | Stray capacitance, common mode | Heatsink becomes a radiating plate | N-17, N-18 | EMC, mechanical |
| PWM ripple current, tens of amperes, 24-48 kHz | Battery lead, differential | Bus ripple, flight controller supply, radio and video noise | N-08, N-09, N-20 | motor drive |
| Battery current, 0-180 A, DC to about 100 Hz | Magnetic field | Compass heading error | N-21, N-22 | owner (airframe) |
| Same current in the ground copper | Shared resistance | Shunt reading; small shift of data-link ground | N-01, N-13, N-14 | layout |
| Phase leads, 1.75 kHz electrical plus PWM edges | Field and common mode on the leads | Receiver and GPS cables | N-19, N-22 | owner (airframe) |
| Buck converter, frequency UNKNOWN until chosen | Hot loop, switch node | Crystal, CAN, 3.3 V rail, GPS above | N-23 | regulator |
| Incoming: static at connectors, battery plug-in spark, nearby radio transmitter | Harness | Reset, false throttle | N-24 | wired, motor drive |

The four processors have separate clocks, so their PWM edges slide past each other. Any board quiet with one motor must be retested with four.

**A fact that raises the bar:** AM32 on the STM32G431 sets up both back-EMF comparators with no hysteresis and no blanking [1]. The interrupt only reads the comparator again a few times (starting value 5) and gives up on the first wrong reading [2]. The firmware therefore helps little against ringing. The layout and a small filter must do it.

## 3. Ground and layers

### Ground
One net, `GND`, on every layer that carries it. No separate analog or power ground net. Noise is kept apart by **placement**, not by cuts.
- Current above roughly 10-100 kHz returns directly below its track by itself, so a cut gains nothing and creates a detour.
- The low-frequency battery current does spread. Three 2 oz ground layers at 100 °C give about 0.12 mohm per square, so 180 A over half a square makes about 11 mV (`calc`). That is harmless to DShot and CAN, but **larger than a full-scale shunt signal** (45 A x 0.2 mohm = 9 mV). The remedy is two-wire (Kelvin) sensing.

### Layer roles

| Layer | Copper | Role | Not allowed |
|---|---|---|---|
| L1, transistor side | 2 oz | Transistors, phase copper, bus and ground pads, edge ceramics | Divided sense signals, data links, crystal |
| L2 | 2 oz | Solid ground, mirror of the switching loops | Any track or other net |
| L3 | 2 oz | Battery plane | Signals, phase copper (strips cut into it raise its loss from 3.6 to 8 W at 100 A) |
| L4 | 2 oz | One supply area (VM) per motor after its shunt, one phase C strip per motor, ground fill in the rest, with gate pairs, full-size phase sense and supplies as short tracks | Divided sense signals, data links, crystal |
| L5 | 2 oz | Solid ground, reference for the control side | Any track or other net |
| L6, control side | 2 oz | Processors, drivers, buck, data links, all sensitive signals | Phase copper, except at the motor pads |

Candidate stackup: JLC061622-1080 with 0.07 / 0.1375 / 0.061 / 0.35 / 0.061 / 0.231 / 0.061 / 0.35 / 0.061 / 0.1375 / 0.07 mm, about 1.6 mm in total [3]. The 0.1375 mm from L1 to L2 is what makes the switching loops small. **Confirm it in the fab's order form:** [3] is a third-party copy from May 2025.

### Are six layers enough?
**For noise, yes.** Two uninterrupted ground planes separate the power side, the battery plane and the control side.

**For current, only with thick inner copper.** Loss in one battery plane, fed from one edge of a square board and loaded evenly, 180 A, copper at 100 °C (`calc`, `I^2 * R_square / 3`; outer copper would lower it, choke points raise it):

| Inner copper | Resistance per square | Battery plane loss |
|---|---|---|
| 0.5 oz (default) | 1.49 mohm | 16 W |
| 1 oz | 0.76 mohm | 8 W |
| 2 oz | 0.37 mohm | 4 W |

The earlier heat estimate for all four motors is 22-32 W, so 16 W extra breaks the budget and 4 W still has to be added to it. Ground copper loses roughly half as much again.

Evidence against: the fab's documents disagree. Its capability page lists 0.5, 1 and 2 oz inner copper for multilayer boards [4], and [3] has 6-layer templates with 2 oz inside. Its order FAQ says 6-layer boards get 0.5 oz inside only, and asks for more than 8 mil (0.2 mm) track and gap at 2 oz [5], where [4] says 0.15 mm. Price is UNKNOWN. **If 2 oz inside cannot be ordered**, the choices are 8 layers, or bus bars or wire soldered along the battery path. Not a cut in ground layers.

Options that lost: 4 layers (one ground plane has to serve both sides, no room for a battery plane). 8 layers from the start (more cost, no noise benefit that is needed; it is the fallback for current).

## 4. Edge rate

Voltage edge = 10-90 % time of the phase voltage. Current edge `t_i` = time in which the transistor current falls. They are different and both must be stated by the motor drive designer.

| Voltage edge | Loss per motor at 24 / 48 kHz (45 A, 25.2 V, both edges) | Spectrum bends at `1/(pi*t)` |
|---|---|---|
| 20 ns | 0.5 / 1.1 W | 15.9 MHz |
| 30 ns | 0.8 / 1.6 W | 10.6 MHz |
| **50 ns** | **1.4 / 2.7 W** | 6.4 MHz |
| 60 ns | 1.6 / 3.3 W | 5.3 MHz |
| 100 ns | 2.7 / 5.4 W | 3.2 MHz |

TI measured lower radiated peaks as drive current fell: 28-30 dBuV/m near 35 MHz at its strongest settings and 5-12 dBuV/m at weaker ones [6, 2.1.4]. It also says that slower edges cost heat [6, 2.1.1]. That was TI's board, so only the direction carries over.

**Voltage margin decides the lower limit.** `t_i >= L_loop * I / (0.8 * V_rating - V_bus - V_ripple)`. With 25.2 V, 1 V ripple, 65 A (55 A plus an assumed 10 A of motor ripple):

| Transistor rating | Spike allowed | `t_i` at 3 nH, 65 A | `t_i` at 3 nH, 200 A fault |
|---|---|---|---|
| 40 V | 5.8 V | 34 ns | 103 ns |
| 60 V | 21.8 V | 9 ns | 28 ns |

So 40 V parts are possible only with a loop near 3 nH, bus ripple under 1 V, **and a slow turn-off after a fault**. Braking lifts the bus further and shrinks this margin. 60 V parts are comfortable for noise. The motor drive designer weighs that against their resistance.

## 5. Bus capacitors

| Group | Job | Where |
|---|---|---|
| Edge: 0.1-1 uF ceramic, one or more per half bridge | Supplies the switching edge | At the transistors, L1 |
| Local: 1210 or 1206 ceramics per motor | Part of the PWM ripple | Around each motor stage |
| Bulk: 470-1000 uF low-resistance electrolytic or polymer | Lead energy, ripple, damping | At the battery pads, short legs |

**Ceramics alone are a trap here.** Lead inductance and bus capacitance form a resonance (`calc`, `1/(2*pi*sqrt(L*C))`):

| Lead loop | 40 uF ceramic only | with 470 uF | with 1000 uF |
|---|---|---|---|
| 0.7 uH | **30 kHz**, 132 mohm | 8.8 kHz, 39 mohm | 6.0 kHz, 26 mohm |
| 0.2 uH | 56 kHz, 71 mohm | 16 kHz, 21 mohm | 11 kHz, 14 mohm |

30 kHz lies inside the PWM range. The bulk part moves the resonance down and its series resistance damps it. With short leads the resonance stays close to 24 kHz even with the bulk part, so damping matters more than the exact frequency. Ripple rating and final values belong to the motor drive designer.

## 6. Heatsink

Stray capacitance per transistor through a 0.2-0.5 mm pad is about 1-4 pF (`calc`, 20 mm2, relative permittivity 5). Across the twelve transistors whose hot face may sit at phase voltage that is 12-53 pF. A floating plate has only about 10 pF to the rest of the board and the flight controller, so it would follow a good part of every edge.

| Option | For | Against | Result |
|---|---|---|---|
| Metal touching the transistors | Best heat path | Shorts the phases if the case top is live | Out, unless the datasheet shows an insulated top |
| Insulated, floating | Simple; one punctured pad does no immediate harm | Swings with every edge. Altium's guide calls a floating heatsink a dipole antenna [7] | Out |
| Insulated, wired straight to ground | Quietest | One punctured pad shorts a phase to ground. Through the stack screws it can become a second battery return path | Second choice |
| **Insulated, joined to ground by 10 nF and 1 Mohm** | Noise returns: 10 nF is 1.6 ohm at 10 MHz. No static build-up. No DC path | Two extra parts at two places. After a puncture the metal is live without warning, so it must be tested | **Chosen** |

It has its own net, `HEATSINK`. It has to work with the heatsink removed, too: the parts then do nothing. How the metal touches the contact ring is open (mechanical design). Anodising insulates, so the contact spot must be bare.

## 7. Battery and motor leads

- **Battery leads:** a filter choke at 180 A is not realistic, and a common-mode ferrite would not touch the differential ripple. Short, close-together leads and the bulk capacitor do the work. For a parallel pair of 8 AWG at 5 mm spacing the wire adds about 0.55 uH per metre (`calc`); battery and connector come on top.
- **Motor leads:** no filter and no ferrite. Filtering the edge would mean an LC filter at 45 A per phase. Keep the three together so that their fields cancel, and keep them short. ArduPilot rates them less important for the compass than the battery wiring, because their current is AC [8].

## 8. Separation to the flight controller

The compass is the hard case. The field of a wire pair is about `0.2 * I * s / r^2` uT (I in A, spacing s and distance r in m, with s much smaller than r):

| Situation at 180 A | Field | Share of about 50 uT earth field |
|---|---|---|
| Flight controller 8 mm above the board, layers 0.5 mm apart | up to about 280 uT (upper estimate, the wide planes give less) | up to 560 % |
| 100 mm from a pair spaced 5 mm | 18 uT | 36 % |
| 150 mm, spaced 5 mm | 8 uT | 16 % |
| 150 mm, spaced 10 mm | 16 uT | 32 % |

ArduPilot accepts below 30 % in its compass-motor test and suggests moving the compass above 60 % [9]. So a compass on the flight controller cannot be trusted during throttle. ArduPilot recommends a mast [8] and PX4 the largest possible distance [10]. Neither gives a number: 150 mm is this record's own.

The gyro is disturbed mainly by vibration and supply noise, not by this field (`est`). One builder guide gives at least 6 mm standoffs, 2 mm of air over the tallest part and soft mounts [11]; it is a blog, not a standard.

GPS works near 1.6 GHz. PWM harmonics are negligible there. Buck edges, processor clocks and a flight controller's own circuits matter more, and distance solves it together with the compass.

## 9. Rules for the layout

IDs `N-01` to `N-25` ("N" for noise) are stable. "Review" means by eye on the render or by a hand calculation.

| ID | Rule | Limit | Check at | Source |
|---|---|---|---|---|
| N-01 | One ground net. No second ground net, net tie or ferrite in ground | 0 splits | G2 netlist | `calc` section 3 |
| N-02 | L2 and L5: only GND copper, no tracks. No slot from merged via holes under a half bridge, driver, sense or data track | 0 tracks; longest slot 3 mm | G4 board | plane: TI [12] 1.2; slot length `est` |
| N-03 | Phase copper on L1. On L6 only near its motor pad. Phase C also on L4, as one strip past the screw to its motor pad, because the inner transistor has no way out on L1. None on L3 | L6: within 8 mm of the board edge at that pad. L4: strip 3.3 mm or wider, L5 ground unbroken below it | G4 board | L6 distance `est`; strip: docs/design/fit-test/copper_plan.py |
| N-04 | (Exceptions in the placement: the top divider resistors R49 to R60 stand at the phase copper, some on L1, some on L6; some current-filter capacitors, RN1 to RN3 and the SWD pads are on L1. Their tracks leave the phase copper by the shortest way. Check with a scope at G7) Divided back-EMF, shunt amplifier, crystal, ADC, DShot, CAN: L6 only, above L5 ground | 0 mm on L1, L3, L4 (short via stubs excepted) | G4 board | section 3 |
| N-05 | A sensitive track that changes ground plane has a GND via beside the signal via | 1.27 mm centre to centre | G4 board | `est`, common practice |
| N-06 | Edge ceramic per half bridge, on L1, from high-side drain (VM, after the shunt) to low-side **source** (GND) | 1 or more each, 12 in total; 2 mm pad to pad | G3 placement | tight loop: Allegro [13] p. 3; distance `est` |
| N-07 | Loop inductance: capacitor, both transistors and copper | 3 nH total, copper part 1 nH | G3 calculation, G7 ringing | `calc` section 4 |
| N-08 | Local ceramics of each motor stage: distance to its bridges. Exception: the two 10 uF serve the outer bridges; the inner bridge has only 1 uF and 100 nF at its pins, its nearest 10 uF is 9 to 13 mm away. Check its ripple at G7 | 8 mm | G3 placement | `est` |
| N-09 | Bulk capacitor at the battery pads: value; lead legs; series resistance | 2820 uF proposed (power-design.md), 470 uF alone fails the load cut; 10 mm or less; `ESR + battery + lead resistance >= sqrt(L_lead / C)` (39 mohm at 0.7 uH, 470 uF) | G2, G3, G7 | `calc` section 5 |
| N-10 | Phase voltage edge, 10-90 % | 30-60 ns, first build 50 ns, never under 20 ns | G2 calculation, G7 scope | `calc` section 4 |
| N-11 | Current edge, normal and after a fault | `t_i[ns] >= L[nH] * I[A] / (0.8*V_rating - V_bus - V_ripple)` | G2 calculation | `calc`, SAFE-5 |
| N-12 | Gate resistor at each gate; empty R-C snubber place across each low-side transistor, L1 | 24 resistors, 12 snubber places | G2 netlist | snubber: Allegro [13] p. 2 |
| N-13 | Shunt: two sense tracks from the inside of the shunt pads, run as a pair to one amplifier | 0.3 mm gap or less, length difference 2 mm or less, on L4 or L6 | G4 board | pair: TI [12] 7.5; numbers `est` |
| N-14 | The three divider grounds of a motor and its processor's analog ground meet L5 together | within 3 mm | G4 board | `est` |
| N-15 | Gap from the N-04 signals to phase, gate, bootstrap or buck switch copper on the same layer | 3 mm; crystal 5 mm | G3, G4 | `est` |
| N-16 | Back-EMF filter time constant, `t_edge` from N-10 | from `3 * t_edge` to 1.6 us (1 degree at 1750 Hz), aim 0.5 us; same for all phases | G2 calculation | `calc`; [1], [2] |
| N-17 | Heatsink insulated from every transistor and from copper. Side parts lower than the transistors | pad rated 500 V or more, 0.2 mm or thicker; parts 0.2 mm or more below the transistor top | G3 heights, G7 | `est` |
| N-18 | `HEATSINK` net to GND at two opposite places; clearance of that net to all others | each 10 nF, 50 V (32 V is the highest it can see if the insulation fails), in parallel with 1 Mohm; 0.5 mm | G2, G4 | `calc` section 6 |
| N-19 | Motor leads: three wires of one motor together | bundled over the full length; 20 mm or more from antenna, GPS and receiver cables | G7 build | `est` |
| N-20 | Battery leads: length battery to board; spacing | 200 mm or less; touching or twisted | G7 build | `est`, [8] |
| N-21 | Compass used in flight: external, distance to board and battery leads | 150 mm or more | G7 compass test under 30 % | `calc` section 8, [9] |
| N-22 | Stack: transistor side away from the flight controller; gap board to board; air over the tallest part | 6 mm or more; 2 mm or more | G3 3D view, G7 | [11], `est` |
| N-23 | Buck on L6: distance of its switch node and inductor to crystal, CAN and signal connector | 5 mm | G2, G3 | `est` |
| N-24 | Signal connector on the edge opposite the battery pads, GND pins beside the data pins | 20 mm or more from the battery pads; 2 GND pins | G2, G3 | `est` |
| N-25 | Mounting holes: no copper of another net under screw head or washer, on any outer layer | 6.5 mm diameter | G4 board | `est`, M3 washer to be confirmed |

## 10. Needed from the other designers

- **Motor drive:** `t_edge`, `t_i` for normal turn-off and for the fault turn-off, loop inductance including package, transistor rating, whether the case top is live, capacitor heights, ripple share per capacitor group, back-EMF filter values. Also the clamp for braking.
- **Regulator:** buck frequency and edge, and proof that its input stays stable with the bus resonance in section 5.
- **Wired:** connector position and pins (N-24), protection of CAN, DShot and debug pins against static, crystal position.
- **Mechanical and thermal:** heatsink clamp, bare contact spot, pad material. Heat of the battery and ground planes from section 3.

## 11. Bring-up measurements (G7)

Deferred until hardware exists. Always with a fused supply first, as in SAFE-4.

| Test | How | Pass |
|---|---|---|
| Heatsink insulation, before power, after each fitting | Ohmmeter: heatsink to every phase, battery and GND | above 0.4 Mohm (two 1 Mohm in parallel read 0.5) |
| Edge, spike, ringing | Scope with ground spring at a low-side transistor, 5, 25, 45, 55 A | N-10; peak below 80 % of rating; ringing gone within 300 ns (`est`) |
| Bus ripple and resonance | Scope at the bus, real leads, throttle sweep, one and four motors, 24 and 48 kHz | 1 V or less with 40 V parts, no peak at one throttle |
| Braking peak | Full speed to zero, highest battery voltage | below 80 % of rating |
| Zero crossings | Divided phase and neutral, start-up to top speed | no lost sync, one motor and four |
| Links | DShot and CAN error counters, all motors loaded | error limit from the wired designer |
| Compass | Autopilot compass-motor test | under 30 % |
| Gyro and supply | Flight log spectrum, motors off and on | no line at the PWM frequency |

## 12. Not known

Everything marked `est` above. Also: price and order limits of 2 oz inner copper, real lead inductance and battery resistance, buck frequency, package inductance, the flight controller used and its sensors, frame material (carbon conducts: insulate the board and heatsink from it), and performance near a strong radio transmitter.

## Sources

1. AM32 `Mcu/g431/Src/peripherals.c`, main branch, lines 147-149 and 178-180.
2. AM32 `Src/main.c`, `filter_level` and `interruptRoutine()`.
3. Fab stackup data, copied by a third party on 2025-05-09: github.com/gsuberland/jlcpcb_autogenerated_stackups, 6L, 1.6 mm, outer 2 oz.
4. jlcpcb.com/capabilities/Capabilities, inner copper and 2 oz track limits.
5. jlcpcb.com/quote/pcbOrderFaq/Copper Weight.
6. TI SLVA714, sections 2.1.1 and 2.1.4.
7. Altium, "EMI from Heatsinks and What You Can Do About It". It also warns that current sent to ground can disturb nearby circuits.
8. ArduPilot, "Magnetic Interference".
9. ArduPilot, "Advanced Compass Setup", compass-motor bands.
10. PX4 v1.16, "Magnetometer".
11. uavmodel.com blog, "FPV FC+ESC Stack Assembly".
12. TI SLVA959, sections 1.2, 7.5.
13. Allegro AN296215, pp. 2-3.

Web documents 4 to 13 were read through a page-reading tool, not page by page by eye. Re-open them before a decision hangs on one number.
