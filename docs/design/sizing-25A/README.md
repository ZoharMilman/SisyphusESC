# New sizing: 25 A continuous, 45 A in short bursts

Status: proposal, 2026-12-30, after the owner lowered the continuous current from 45 A. Calculated with [sizing.py](sizing.py), nothing is measured. Currents are motor-wire current per motor, all four motors loaded, 30 °C air. "Short burst" is taken as 5 seconds, starting from a board already warm from steady 25 A.

## Result
| | Before (45 A continuous) | Now (25 A, 45 A bursts) |
|---|---|---|
| Board | 46 x 46 mm | **43 x 43 mm** |
| Heatsink | 40 x 40 x 18 mm, plus contact with bare copper | **36 x 36 x 12 mm, transistors only** (18 mm since the 47 mm placement, see below) |
| Air at the fins | 10 m/s | **5 m/s** |
| Capacitors at the battery pads | 6 | **6** |
| Battery current | 180 A, 220 A peak | **100 A, 180 A in bursts** |
| Inner copper | 2 oz needed | 2 oz wanted, 1 oz works with 10 m/s air |

## Can it run without a heatsink?
Not at 25 A. The bare board is expected to hold 16 A (11 to 27 A), and a 45 A burst from there lasts under a second.

| Cooling, 42 mm board, 2 oz inner copper | Continuous: low / **expected** / high | 45 A burst after steady 25 A, expected |
|---|---|---|
| Bare, 10 m/s | 11 / **16** / 27 A | not possible |
| 8 mm heatsink, 5 m/s | 20 / **27** / 39 A | 2 s |
| 8 mm heatsink, 10 m/s | 24 / **32** / 45 A | 8 s |
| **12 mm heatsink, 5 m/s** | 22 / **30** / 43 A | **6 s** |
| 12 mm heatsink, 10 m/s | 26 / **35** / 49 A | 12 s |

If every estimate is unfavourable, 25 A misses at 5 m/s. The 8 mm figures extend a catalogue series that starts at 12 mm.

## Why does the board shrink only a little?
The current was never what filled the board. The four processors, drivers and connectors stay the same. What goes away is the 400 mm2 of bare copper the big heatsink had to touch, and some of the size of the wire pads. At 42 x 42 mm the parts are 34 mm2 short, at 43 x 43 mm there are 82 mm2 to spare (limit 70 % fill, estimate). **Outdated since 2026-12-31:** the finished schematic has about 500 mm2 more parts, see [the fit test](../fit-test/README.md).

**36 x 36 mm works only as two stacked boards.** This was doubtful at 45 A. At 25 A the power board alone is expected to hold 29 A at 5 m/s, and a 45 A burst for 4 s. It costs height, a connector between the boards and a second board.

## Why keep the same transistors?
| Option | Heat at 25 A / 45 A, per motor, 48 kHz | 24 or 12 parts, USD per board | Fits |
|---|---|---|---|
| **CSD88584Q5DC, double (chosen)** | 5.7 / 13.1 W | 52 | Yes |
| BSC007N04LS6, 5 x 6 mm | 4.2 / 9.7 W | 24 | No, twice the area |
| BSZ018N04LS6, 3.3 x 3.3 mm | 5.4 / 14.9 W | 42 | Yes, but cools badly into a heatsink. Only 274 in stock, 120 needed |

The double part still wins because its top passes heat well into the heatsink. Not every maker's part was compared.

## Capacitors
| Cans of 470 uF | Current in each at steady 25 A, 45 A motor | In a 45 A burst | Voltage peak, sudden cut at 180 A |
|---|---|---|---|
| 3 | 7.3 A | 8.2 A | 28.7 to 29.4 V |
| 4 | 5.4 A | 6.2 A | 28.2 to 28.9 V |
| **6** | **3.6 A** | 4.1 A | 27.7 to 28.3 V |

Each is rated for 3.8 A at 105 °C, and the bus limit is 32 V. **Six, not four.** The first version said 3.4 A for four cans, but that holds only for a motor whose full throttle is 25 A. A motor that can reach 45 A runs at about 75 % throttle at 25 A, and there the current chops much harder. The recheck gets 3.9 A with six, so they work right at their rating: measure their temperature. This counts on propellers, where current falls with throttle. A test stand that pulls 25 A at half throttle puts about 4.5 A in each of six and needs a time limit.

## Recalculated with the copper of the 47 mm placement
The table above assumed ideal copper. `routed_copper.py` uses the copper paths calculated on the real placement (`../fit-test/copper_plan.py`), and `options_47mm.py` compares remedies. All at 5 m/s, 30 °C air, 2 oz inner copper, expected case. Battery current 75 A for 25 A in each motor, because a motor that can reach 45 A runs at about 75 % throttle there (estimate). Calculated, not measured.

| Change | Continuous per motor | 45 A lasts |
|---|---|---|
| None: 12 mm heatsink, 48 kHz switching | 25 A | **0 s, PWR-7 asks for 5 s** |
| 32 kHz switching | 27 A | 3 s |
| 18 mm heatsink, 48 kHz | 27 A | 3 s |
| **32 kHz and an 18 mm heatsink (chosen for now)** | **30 A** | **5 s** |
| 24 kHz switching and a 15 mm heatsink | 30 A | 5 s |
| 8 layers | 28 A | 3 s |
| 1 oz inner copper | 20 A | Fails |

So 2 oz inner copper is required, and the heatsink grows from 12 to 18 mm high (still 36 x 36 mm). Slower switching helps because every switching step costs heat. The price is fewer steps per motor phase: about 3 at 32 kHz and 15000 rpm, against 4.6 at 48 kHz. It is a firmware setting, so it is chosen on the bench. There is no margin on the 5 s, and with unfavourable estimates even 25 A is missed at 5 m/s. The prototype test decides.

## Requirement changes
- PWR-2: 25 A continuous on all four motors, heatsink fitted, 5 m/s at the fins, 30 °C air, board at most 100 °C
- PWR-3: 100 A battery current, 180 A for 5 s
- PWR-6: bare board stays at 15 A continuous and 30 A for 10 s, board at most 100 °C
- PWR-7: 45 A for 5 s, starting from steady 25 A
- MECH-2: at most 43 x 43 mm (since 2026-12-31: 47 x 47 mm, see ../fit-test/README.md)

The battery plug gets easier but not solved: AS150U is listed at 70 A continuous and 140 A peak, against 100 A and 180 A with all motors at the limit.

## Are both transistors of a package equally hot? (2027-01-01)
No. Over a turn the lower one conducts (2-D)/3 and the upper one D/3 of the time, where D is the duty cycle. The sum is the same at any duty, so the package heat above stays right. `hot_die.py` puts all switching loss on the upper one as the worst case: the hotter one is 1.3 °C or less above the calculated junction (estimate), at 90 °C against a limit of 125 °C. The board copper reaches its 100 °C limit first, so no rating changes.
