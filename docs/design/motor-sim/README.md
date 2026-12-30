# AM32 running on the simulated motor stage

2026-12-30, before layout. The real AM32 firmware runs on a computer and drives a circuit model of motor channel 1. Nothing here is measured.

## Result
The first schematic had two faults that would have needed a new board. Both are fixed in the drawing, and all runs were repeated on the corrected version. AM32 also needs three settings or changes before a propeller goes on.

| Found | What happened | Fix | After the fix |
|---|---|---|---|
| Shunt under the bridge | The gate driver's ground jumped against the processor's ground: 1.5 V at 40 A, about 9 V at 50 to 125 A. The driver misread its inputs and switched both transistors of a leg on | Shunt moved to the battery side. Bridge, driver and processor share one ground | Inputs stay at 0.0 and 3.28 V in every run, short circuits included |
| Current reading | Switching edges read as current: 48 A shown for 16 A | 100 nF across the inputs of each current amplifier (C152 to C155) | 14.9 A shown for 14.4 A |
| Trip level 0.25 V | A sudden full throttle could trip the short-circuit shutoff (worst part: 107 A). The motor then stays off: a crash | 0.37 V, trips at 179 A or more | No trip in any run without a fault, also with the driver set to trip at 179 A |

## How it works
1. **AM32 is real.** Commit c2e7fd7, built for a computer with its own simulator target (SITL, software in the loop). `build.py` sets this board's values: dead time 750 ns, 20 mV per ampere, divider 11.
2. **`channel.c` is our circuit.** It replaces AM32's simple motor model: battery and leads, capacitors, gate driver with bootstrap, lockouts and trip, transistors, motor, voltage dividers with 330 pF, comparator, current amplifier. `build.py` reads the part values from the KiCad netlist. Step 100 ns.
3. **`spice.py` is the detailed check.** It takes every part of the motor sheet from the netlist, on the nets where it is drawn, into the ngspice circuit simulator. `detail.py` replays AM32's recorded gate pattern through it, so a wrong connection shows up as wrong behaviour.
4. The transistor model matches the datasheet: gate charge 135 nC (137), switching charge 25 nC (26), 0.63 mohm (0.68).

## AM32 against the corrected board
| Case | Speed, rpm | Motor current, A RMS | Peak, A | Bridge heat, W | Lost sync |
|---|---|---|---|---|---|
| Steady, 6S, 63 % throttle | 9320 | 29 | 46 | 7.5 | 0 |
| Full throttle, 6S | 12633 | 51 | 70 | 18 | 0 |
| Full throttle, 4S at 12.0 V | 7811 | 21 | 36 | 3.1 | 0 once running |
| Fast motor, 6S | 20362 | 46 | 64 | 14 | 0 |
| 10 to 100 % in 1 ms, heavy motor | 12629 | 52 | 129 | 18 | 0 |
| 10 to 100 % in 1 ms, light motor | 26911 | 43 | 97 | 14 | 0 |
| Same, AM32 as delivered | falls out of step | - | 322 | - | 12 |

Four motors stepping together from 62 to 100 % and back: 72 A peak per motor, voltage at the capacitors between 16.4 and 27.3 V, no lost sync.

Faults:
| Fault | Result |
|---|---|
| Throttle signal lost | Outputs off after 0.51 s |
| Motor blocked while running | Off after 0.5 s, 17 J of heat, with the phase current limit. Without it: 120 A and 100 W without end |
| Motor blocked at start | 20 tries, off after 0.44 s |
| Two motor wires shorted | Driver switches off after 7 to 12 us, at 700 to 950 A (1600 A for a short right at the pads) |
| Motor wire to ground | Driver switches off after 12 us, about 940 A |

## What AM32 needs on this board
1. **Demagnetisation protection on** (setting 14 = 3, delivered as 0). When a phase is switched off, its current takes time to die out, and at high current it hides the voltage AM32 uses to find the rotor. Without this it falls out of step in a throttle jump and pulls over 300 A.
2. **Throttle slew 0.9 % per ms or slower** (setting 5 = 9). Peak falls from 185 A to about 100 A.
3. **Limit the motor current, not the battery current.** One line in `main.c`: divide the reading by the duty cycle (`build.py ... phase`). Condition for the first run with a propeller.
4. **Read nFAULT.** The pin is wired (PB3) but AM32 ignores it. With two wires shorted it retried 74 times in one second, 700 A each time.

## Why 0.37 V for the trip level
The driver measures the voltage across a transistor that is on. A hot transistor shows more voltage for the same current, so one level gives a wide range of currents.

| Level | Earliest trip, hot | Shorted wires, typical | Shorted wires, cold and slow driver |
|---|---|---|---|
| 0.25 V | 107 A, inside normal peaks of 129 A | 690 A | not run |
| **0.37 V** | 179 A | 818 A, off after 10 us | 1055 A, off after 41 us |
| 0.47 V | 244 A | 926 A, off after 12 us | 1062 A, **never switched off** |

## Limits
- **The motor is assumed**, none is chosen: 900 KV with a heavy propeller, 1300 KV, and ESCSim's 1750 KV racing model.
- **Wire and pad inductances are estimates** (0.6 nH per bridge, 2 nH shunt): there is no layout yet. Repeat `detail.py` with the layout's values. They decide the driver's OUT pin, whose limit is -2 V: -2.0 V at 37 A, -2.4 V at 60 A, -3.4 V at 140 A, about -9 V when a short is switched off. 10 ohm at the high gate is the first thing to try (-1.6 V instead of -2.0 V).
- **Both transistors on together:** none in normal running. With the lowest transistor threshold and the strongest driver, both gates are just above threshold for 93 ns in total at the 140 A peak of a sudden throttle.
- **A hard short exceeds the transistor's 400 A pulse rating** at any trip level the driver allows. The simulation cannot say that it survives. The other three motors keep their supply.
- Start-up at 12.0 V and 8 % throttle needed up to 32 tries, and failed for some rotor positions. An ideal sensing circuit did no better, so it is not the board. More start power in AM32 is the thing to try.
- Capacitor ripple: 16 A RMS for one motor at 29 A, a little above the 14 A formula in `../sizing-25A/`.
- Heat uses fixed hot resistance. Temperature is in `../sizing-25A/`.
- Channel 1 only. Channels 2 to 4 are drawn by the same script. The supply and CAN are not in it.

## Run it
```
kicad-cli sch export netlist -o board.net sisyphus.kicad_sch      # then convert to JSON: components and nets
python build.py netlist.json AM32_CHECKOUT WORK phase
python cases.py WORK OUT                                          # about 8 minutes, table at the end
python detail.py netlist.json OUT DETAIL                          # about 20 seconds, needs libngspice
CHANGE="R97=2k,R1=10 ohm" python detail.py ...                    # what-if values
```
`channel.c` is GPL-3.0-or-later, because it is linked with AM32. AM32 itself is not copied into this repository.
