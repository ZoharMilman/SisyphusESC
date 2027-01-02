# Trial routing of motor 1 (2027-01-02)

**Result: the 47 x 47 mm placement does not hold.** With all of motor 1's nets together, about 40 to 50 of 64 nets still clash. No track is committed to the board file.

**Why.** A via goes through all layers, so it needs free copper on both sides. The supply pads of the transistors cover much of the top side, and the processor's motor-control pins (26 to 36) sit directly under transistor A. About 8 tracks have to leave sideways through 1.2 mm, which has room for 3. Both sides are about 80 % covered by parts.

**What works.** Routed alone, motor 1's 15 gate and sense tracks fit at 0.5 mm wide, once pads J5 and J6 move by 0.8 and 1.4 mm (the vias of the driver's input pins need the space).

## Method

`prep_motor1.py` draws the thick copper of `../fit-test/copper_plan.py` as fixed copper. `route.cpp` is a small grid router (0.05 mm) that lets nets overlap at first and raises the price of every clash until none is left. Sensitive nets use L1 and L6 only; the others may also use L4. Gate tracks 0.5 mm, signals 0.2 mm, vias 0.45/0.3 mm, 0.15 mm apart. Result of a run: nets that still clash, and the length that clashes in 0.05 mm steps.

| Case | Nets clashing | Clash steps | Run |
| --- | --- | --- | --- |
| Approved placement (pads J5, J6 and some vias moved) | 50 of 64 | about 4300 | 84 s |
| + 0.4/0.2 mm vias, 0.15 mm signals | 41 | 2261 | 300 s |
| + one more signal layer | 39 | 1585 | 75 s |
| + two more signal layers | 42 | 1657 | 75 s |
| 6 layers, small vias, gate-source resistors and damper places of motor 1 removed | 41 | 1681 | 80 s |
| Without the 9 nets at the processor's crowded side, small vias | 33 | 1123 | 55 s |
| Processor turned, parts placed again (3 directions) | 56 to 59 | 6400 to 7200 | 60 s |
| 32-pin 5 x 5 mm processor, parts placed again | 52 to 57 | 2700 to 5300 | 60 s |
| The same, no CAN, no optional parts, small vias, parts placed again | 42 to 43 | 2289 to 2333 | 80 s |
| The same with one more signal layer | 39 | 1590 | 80 s |

Freerouting 2.1.0 had 86 of 220 connections open after two passes and was then stopped.

**Limits.** The runs are short, and the new placements got one to two minutes of computing each, far less than the approved one. They show that no easy fix exists, not that 47 mm is impossible. Routed inductances were not measured, because there is no valid routing. The simulation was therefore not repeated.

**If the board grows.** Parts cover about 80 % of each side now. At 55 to 60 %, which is an assumption for a board like this, the same parts need a side of about 55 mm. This is an estimate: route motor 1 at the new size before anything else is redone.

The 32-pin processor would need the driver's EN/IN input mode (STDRIVE101 makes the dead time itself, 480 to 650 ns with 50 kohm), because its pin PF0 is taken by the clock. That is a circuit change and a small change in AM32.

The scripts read scratch files of the placement step, so they are a record and do not run from a fresh clone.
