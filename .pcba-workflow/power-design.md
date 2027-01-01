# Power design - Sisyphus A0

**Change 2026-12-30:** sized for 25 A continuous and 45 A bursts per motor. Battery current 100 A, 180 A for 5 s. Capacitor bank 6 x 470 uF: 3.6 to 3.9 A each at steady 25 A with a motor that can reach 45 A, 4.1 A at the worst throttle during a burst, rated 3.8 A at 105 C. Four cans were chosen first; that was wrong, they would carry 5.4 to 5.8 A. The 3.3 V supply is unchanged. Numbers: `docs/design/sizing-25A/README.md`. Text below that says 45 A continuous is the earlier version.

Gate G1 (architecture), 2026-12-29. Proposal, nothing measured. Owner version: `docs/design/power/README.md`.

**Tags:** `[n]` = source read on 2026-12-29 through a page-reading tool (tables, not curves), list at the end. `calc` = calculated here. `est` = estimate. `list` = distributor listing, not a datasheet.

## Input envelope

| Case | Voltage | Basis |
|---|---|---|
| Normal | 12.0 to 25.2 V | PWR-1 |
| Allowed peak at the 40 V transistors | 32 V | SAFE-5 |
| Worst during a fault | about 40 V and above | the 40 V transistors break down first; exact level UNKNOWN |
| Dip while a stage is shorted | taken as 0 V for 7 us | driver reaction 2.75-6.45 us plus 0.2 us, motor-drive.md |
| Reversed battery | prevented by the connector | SAFE-3 |

So every part on the 3.3 V input needs an absolute maximum well above 40 V.

## Power tree
```
Battery 12.0-25.2 V
 |- capacitor bank at the pads, then the four motor stages
 |- 4 gate drivers, each makes its own gate supply
 `- Schottky 60 V -> 2.2 ohm -> 10 uF 50 V -> LMR36506 buck -> 3.3 V, 0.6 A
                                                |- 4 processors, 4 current amplifiers
                                                |- 4 oscillators, 4 CAN transceivers
                                                `- 220 ohm -> debug connector (sense only)
```
One stage, no 5 V. A linear regulator would burn `(25.2 - 3.3) * 0.26 = 5.7 W` (`calc`).

## 1. Loads on 3.3 V

| Load | Average | Peak | Source |
|---|---|---|---|
| 4 x STM32G431 at 160 MHz | 160 mA | 160 mA | motor-drive.md, 40 mA each, `est`. The current table in ST DS12589 was not readable |
| 4 oscillators | 40 mA | 40 mA | wired.md, listing maximum |
| 4 CAN transceivers, no traffic | 33 mA | 33 mA | [4]: 8.2 mA maximum each, recessive |
| CAN busy: extra for the sender | +27 mA | +47 mA | [4]: 55 mA maximum dominant at 60 ohm; average from wired.md (60 mA for four) |
| Amplifiers, pull-ups, thermistors | 3 mA | 3 mA | `est` |
| Debug 3.3 V pin | 0 | 16 mA | wired.md, shorted behind 220 ohm |

| Mode | Average | Peak |
|---|---|---|
| Power-up, reset | below 0.24 A | plus about 60 mA to charge 45-50 uF in 1.95-3.2 ms |
| Flying on DShot | 0.24 A | 0.24 A |
| Flying with busy CAN | 0.26 A | 0.28 A |
| Worst single fault: bus line held at +/-25 V while one node sends, debug pin shorted | - | 0.39 A |
| All four transceivers dominant into that fault (error frame, about 6 us) | - | 0.75 A, the part above 0.6 A comes from the output capacitors, dip about 30 mV (`est`) |

**The 310 mA in wired.md is not realistic.** It assumes each transceiver drives a full bus current when all four acknowledge. They share one bus of about 60 ohm, so the bus current flows once. Without processors the realistic peak is about **120 mA**, or 150 mA with the debug pin shorted (`calc`; the extra internal current of three more active drivers is not in [4], so measure). The average of 100 mA is right. A 0.6 A regulator has a factor of 2.3 over the average and 1.5 over the worst single fault.

## 2. Regulator comparison

Need: 60 V class input, 0.4 A or more. JLCPCB stock from `pcbp stock`. Price: LCSC, USD at 30 pieces. Area: whole block with 0.5 mm spacing (`est`), including 29 mm2 for input diode, resistor and input capacitors that every option needs.

| Part | LCSC | VIN max / abs. max | Current limit (upper switch, minimum) | Frequency | Shortest on-time | Inductor, output C | Area, height | Stock | Price | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| **LMR36506RRPER** [1] | C2870127 | 65 / 70 V | 0.87 A | 1 MHz | 80 ns maximum | 15 uH, 2 x 22 uF | 80 mm2, 2.0 mm | 2506 | 1.15 | **Chosen** |
| LMR51606YFDBVR [2] | C22439294 | 65 / 70 V | 0.8 A | 1.1 MHz | 80 ns typical, no maximum read | 8.2 uH, 10 uF | 82 mm2, 2.0 mm | 2662 | 0.86 | Second choice |
| TPSM365R6V3RDNR module [3] | C18208843 | 65 / 70 V | 0.87 A | 1 MHz | 86 ns maximum | built in, 40 uF real | 73 mm2, 2.1 mm | 2960 | 4.98 | Option if area decides |
| TPS560430X3FDBVR [5] | C2071721 | 36 / 38 V | 0.8 A | 1.1 MHz | 60 ns | 12 uH, 22 uF | about as LMR51606 | 4238 | not read | Out: 38 V is below the fault case |
| AP63203WU-7 [6] | C780769 | 32 / 35 V (40 V for 0.4 s) | 2.5 A | 1.1 MHz | not read | 3.9 uH, 2 x 22 uF | not calculated | 15 | not read | Out: rating and stock |

**Why LMR36506:** full input rating, and the on-time still works at the highest voltage. At 32 V, 3.3 V and 1 MHz the switch is on for 103 ns, above the 80 ns maximum. LMR51606 can need 82-103 ns at its fastest clock against 80 ns *typical*. LMR36506 also states that it lowers its frequency instead of losing regulation. Its heat path is better (84 against 148 K/W).

**Against it:** the pads are under a 2 x 2 mm body, so hand repair needs hot air. LMR51606 has visible legs.

**Availability risk (lesson L-0002):** DigiKey showed 0 pieces of all three 65 V parts on 2026-12-29 (LMR36506RRPER expected July 2027). JLCPCB stock covers the prototypes. Reserve parts early. Other western distributors were not checked.

All parts are JLCPCB Extended. No suitable Basic part was found; the category was not searched completely.

### First values (final at G2)

| Item | Value | Check |
|---|---|---|
| Output divider | 100k / 43.2k, 1 % | 3.315 V [1, table 8-1]. Reference 0.985 to 1.01 V with the divider: 3.22 to 3.40 V. PWR-5 allows 3.135 to 3.465 V |
| Inductor | 15 uH, FNR4020S150MT, C167837, 4 x 4 x 2 mm, stock 8179 | Isat 1.5 A (`list`), chip limit 1.11 A maximum. Ripple 0.19 A at 25.2 V |
| Output capacitors | 2 x 22 uF 10 V 0805, C907991, plus decoupling at the loads | [1]: nominal 2, minimum 1. Check total and stability at G2 |
| Input capacitors | 10 uF 50 V X7R 1206 soft termination C5159393 and 100 nF 0603 C14663 | hold-up in section 3 |
| BOOT / VCC | 100 nF / 1 uF, 0402 | [1, table 8-1] |
| Frequency, enable | RT to VCC = 1 MHz, EN to VIN | [1] allows EN at VIN |
| Loss at 0.26 A | about 0.24 W, chip +20 K (`est`, 78 % efficiency) | At 0.5 A about +36 K. The local board temperature comes on top |
| Output ripple | about 1 mV plus parasitics (`calc`) | measure at the current amplifiers |

The version without fixed frequency saves power below about 0.1 A. We always draw more, so it runs at a steady 1 MHz. The fixed-frequency version (LMR36506RFRPER) has 4 in stock.

**Reading accuracy:** AM32 assumes exactly 3300 mV as the ADC reference (`main.c`). The supply tolerance therefore adds about -2 to +3 % to current and voltage readings (PWR-4). Calibrate or accept.

## 3. Ride-through

The diode blocks when the bus collapses. The 10 uF capacitor then feeds the regulator alone.

`t = C * (V_start^2 - 4.2^2) / (2 * P)`. 4.2 V is the working limit used here. The chip itself stops between 2.45 and 3.0 V [1].

| Battery | Real capacitance (`est`) | At 0.27 A | At 0.52 A |
|---|---|---|---|
| 12.0 V | 5 uF | 235 us | **117 us** |
| 25.2 V | 3.5 uF | 890 us | 460 us |

The fault lasts at most 6.65 us. Even the worst line has a factor of 17, which leaves room for the bus to recover. One capacitor is enough.

| Part | Choice | Why |
|---|---|---|
| Diode | DS16W, 60 V 1 A Schottky, SOD-123F, C116099 | 60 V because the capacitor stays charged while the bus is at or below 0 V. Surge 30 A (`list`). Hot leakage: check at G2 |
| Series resistor | 2.2 ohm, 1206, ordinary thick film (R127). Pulse rating not listed: check it, or take a surge type, before the first plug-in | Limits charging to 11.5 A at plug-in. With 10 uF it filters spikes shorter than about 20 us. Costs 0.2-0.4 V at 12 V |

A plain diode and capacitor would store the highest spike of the bus. The resistor prevents that for short spikes, and the 70 V rating covers the rest.

**Lost:** no diode (3.3 V falls with the bus); a P-channel transistor (does not block backwards); a large capacitor on 3.3 V (0.26 A for 100 us at 0.1 V drop needs 260 uF).

**Not covered:** two failed transistors in one leg short the bus until the battery gives up. Then everything stops (SAFE-4).

## 4. Sequence and brown-out

| Step | What happens |
|---|---|
| Battery on | Gate drivers get their supply. Processor pins float, the driver inputs have pull-downs, so all outputs stay off (motor-drive.md) |
| about 2-3 ms | 3.3 V is up [1]. All loads share the rail, no order needed |
| Processors start | AM32 waits for the external clock, then for a signal |
| Arming | AM32 needs about 1 s of zero throttle and more than 30 zero frames (`main.c`, tenKhzRoutine) |

| 3.3 V falls to | Effect |
|---|---|
| 2.65-2.5 V | CAN transceivers leave the bus, high impedance [4] |
| 1.71 V | Lowest brown-out reset of the processor [7]. Pins float, driver pull-downs switch the motors off, they coast |
| Back to normal | Processor restarts but arms only after zero throttle. **In flight that motor does not come back.** |

- **Set the brown-out level higher** (option bytes, about 2.8 V, exact level to be read at G2). Between 1.71 and 2.5 V the processor would run with wrong readings. No code that sets it was found in the AM32 files searched; the bootloader was not searched. Do it at first programming.
- **AM32 low-voltage cut-off** needs 10000 low readings in a row and resets its count as soon as the voltage is back. A microsecond dip does not trigger it. A real one stops the motor in flight: leave it off and let the flight controller warn (owner decision with the firmware settings).
- **Programming** needs a battery or a bench supply. The debug plug does not power the board.

## 5. One shared 3.3 V or four?

**Yes, one failure of the shared supply stops all four motors.** This is accepted for A0:
- A quadcopter falls when any one motor stops. Four separate supplies do not save the flight. They put four supplies in the chain where any one failure is enough.
- Four blocks need about 240 mm2 more. The control side has no room.
- Two supplies joined by diodes would cover a dead regulator, for about 80 mm2 more and a lower rail voltage. They do not cover a shorted capacitor on the 3.3 V rail.

What remains: a shorted ceramic on 3.3 V stops all motors. Keep these parts away from board edges, screw holes and the break line. If the regulator fails with its upper switch shorted, battery voltage reaches the 3.3 V parts. That is not protected.

The oscillators stay separate, as in wired.md: sharing them would add a common failure without need.

## 6. Battery input

### Ripple current
Agreed with motor-drive.md: 11.6 A per motor in the propeller estimate at 83 % duty, 23 A for four unsynchronised motors. At 45 A and half duty it is 45 A. If the four PWM clocks happen to line up it is 90 A. Each processor has its own oscillator, so they drift through that point and do not stay there: the cans heat with the 45 A average, and the bus ripple then reaches about 0.7 V peak to peak with six cans at 24 kHz, inside the 1 V limit (`calc`).

**Disagreement:** motor-drive.md and emc.md let the on-board 10 uF ceramics carry part of the PWM ripple. They cannot. At 24 kHz eight of them are about 0.2 ohm (30 uF real, `est`), one polymer can is about 0.02 ohm. The bank takes practically all of the fundamental. The ceramics carry 7-11 A of the faster content. That is still 1-1.4 A each: check their heating.

Frequency calculation, 30 uF ceramics, lead 0.5 uH and 20 mohm, worst of 24 and 48 kHz (`calc`). Can: PA35V470M10X12, 470 uF 35 V, 16 mohm, 3.8 A at 105 °C, 10 x 12.5 mm, C46550433, stock 37062, about 0.30 USD (`list`):

| Cans | Ripple in the bank | Per can | Heat per can | Verdict |
|---|---|---|---|---|
| 1 | 23 A | 23 A | 8.5 W | Destroyed |
| 2 | 24 A | 12 A | 2.3 W | Too hot |
| 4 | 24.5 A | 6.1 A | 0.6 W | Within rating up to about 57 % duty |
| **6** | 24.7 A | 4.1 A | 0.27 W | 8 % above rating at the single worst point (74-90 % duty) |
| 8 | 24.8 A | 3.1 A | 0.15 W | Fully inside |

**Proposal: 6 cans, 2820 uF,** on a small separate board or bus bars at the battery pads, legs 10 mm or less, all with equal path length. 8 if they should be inside the rating everywhere. The load cut alone needs 733 uF at 0.7 uH or 1047 uF at 1 uH, so one can fails there too: 32.2 to 33.6 V without lead resistance. Four cans give up to 29.7 V. The 1000 uF version carries only 4.1 A, so more microfarads do not help: the number of cans counts. **Not covered:** 45 A at half duty on all four motors, for example on a test stand. That needs 12 cans or a time limit.

Bus ripple with 4 to 6 cans: 0.09 to 0.13 V RMS for four motors, inside the 1 V limit in emc.md.

### Plug-in and inrush
Battery 25.2 V, lead 0.3-0.7 uH, 15-30 mohm (`calc`, `est` inputs):

| Input | Highest voltage | Peak current |
|---|---|---|
| Ceramics only | **41-47 V** | 140-225 A |
| 1 can | 25-32 V | 340-515 A |
| 6 cans | 25-28 V | 575-1000 A |
| 6 cans, 5.6 ohm in the plug | 25.2 V | 4.5 A, about 50 ms to charge |

- **Never power the board without the bank.** Plugging in could destroy the 40 V transistors.
- The bank removes the overshoot but makes a big spark. Use a **connector with a built-in pre-charge resistor** (XT90-S or AS150U type). 5.6 ohm is an assumed value: the pages read do not state it. A start-up switch for 180 A on the board would be large and hot.
- **Connector current:** one shop lists 70 A continuous, 140 A peak for AS150U and 45 A / 90 A for XT90-S [8, 9]. PWR-3 asks for 180 A. No connector read here carries it.

### Resonance
`Z0 = sqrt(L / C)` = 16 mohm at 0.7 uH and 2820 uF, frequency 3.6 kHz. The rule in emc.md (N-09) then needs 16 mohm in total: 3 mohm from the bank and **13 mohm from battery, lead and plug** (`est`, probably met, measure). The bank also moves the resonance far below the PWM range. More polymer lowers its own resistance, so damping comes from the battery and lead.

**Regulator input stability:** at 12 V and 0.52 A the input looks like about -60 ohm. The source behind it is 2.2 ohm plus milliohms, far below 60 / 8 = 7.5 ohm. Stable. This answers the question in emc.md.

### Clamp diode for 40 V transistors

| | SMDJ26A, 3000 W, C406217 | No clamp, bank of 6 |
|---|---|---|
| Starts to conduct | 28.9-31.9 V at 1 mA [10] | - |
| Hot (100 °C), 35 A | about 39 V (`calc`) | - |
| Hot, 71 A | about 45 V (`calc`) | - |
| Load cut, 220 A, 0.7 uH, battery connected | not needed | 27.0-28.3 V (corrected 2026-12-29; 1 uH: up to 29.0 V) |
| Braking, 100 A back into 15-50 mohm | hardly conducts | 26.7-30.2 V |
| Lead opens while braking | overheats: 6.5 W continuous [10] | voltage rises without limit |
| Fails | usually shorts the battery, no fuse on the board | - |
| Area | about 60 mm2 | 0 |

**No clamp diode.** It would let the voltage pass 32 V before it does useful work. This agrees with motor-drive.md. Protection is the bank, gentle braking and a connector that cannot come off in flight. If the test shows more than 32 V: first reduce braking, then 60 V transistors. A 28 V type or an active brake resistor (comparator, transistor, resistor) is the last option.

## EMI
| Item | Choice |
|---|---|
| Input filter | Diode, 2.2 ohm, 10 uF. No extra inductor |
| Inductor | Shielded, side with the dot to the switch pin |
| Snubber | Unfitted 0603 resistor and capacitor at the switch pin if space allows |
| Spread spectrum | Not offered [1] |
| Frequency | 1 MHz. DShot600 and CAN are digital with margin. GPS band: distance, see emc.md |

## Ground
One solid ground, no split (emc.md). Feedback and VCC returns go to the regulator's ground pin area.

## Layout constraints
- [SPEC] P-01 100 nF at the VIN and GND pins, same layer, at most 1.6 mm from the VIN pad; loop at most 8 mm. 10 uF directly behind it. The loop is measured as the path through the four pad centres. The chip's VIN and GND pads are 1.66 mm apart, so 3.3 mm is the floor before the capacitor has any size, and 7.6 mm is what an 0603 capacitor reaches with normal part spacing. The first limit, 3 mm, was an estimate that no placement can meet. `tools/placement.json` holds the converter's core (U17, C53 to C56, L1) as one fixed group.
- [SPEC] P-02 Switch copper on L6 only, as small as the inductor pad allows. 5 mm from oscillators, CAN and the signal connector (emc.md N-23).
- [SPEC] P-03 Diode and 2.2 ohm next to the 10 uF. Battery tap at the bank, not at a motor stage.
- [SPEC] P-04 Feedback divider at the FB pin, sense at the output capacitor, away from the switch copper.
- [SPEC] P-05 3.3 V as a pour or 1 mm track, drop below 30 mV at 0.4 A.
- [SPEC] P-06 Regulator on the control side, in the coolest corner, not above a transistor. Exception in the 47 mm placement: U17 and L1 sit under Q5. Estimate 120 °C in U17 with the board at 100 °C, limit 150 °C: measure at G7.
- [SPEC] P-07 3.3 V ceramics 3 mm or more from board edge, screw holes and break line. Exception in the 47 mm placement: C53 is 0.7 mm from the edge, parallel to it. A shorted C53 is not protected: up to 11 A flows through D1 and R127 until one of them burns, and 3.3 V is lost. So C53 is a soft-termination type (TDK CGA5L1X7R1H106KT0Y0S, C5159393, changed 2026-12-31): its ends give when the board bends, instead of cracking the ceramic. No panel tab on the top edge beside it. The 10 uF motor capacitors near an edge (C45, C46, C47, C50, C51) are the same type, because a crack there shorts the battery without any fuse.
- [SPEC] P-08 Bank: same path length for every can, legs 10 mm or less.

## Agreement with the other notes

| Point | Status |
|---|---|
| 8 x 10 uF 1206, 100 nF + 1 uF per bridge, 35 V polymer on short legs, no clamp diode | Agree |
| "At least 470 uF" polymer | **Disagree on the count.** One can would run at six times its rated ripple. Six are proposed |
| Ceramics carry the PWM ripple | **Disagree**, see section 6 |
| CAN peak 310 mA | **Disagree**, see section 1 |
| 210 mm2 for supply, CAN, clock, connectors and pads (motor-stage report) | **Too small.** wired.md lists 334 mm2 without processors, plus 80 mm2 here, 414 in total. About 200 mm2 more, minus up to about 40 already counted as small parts. At 42 x 42 mm the control side goes from 82 % to roughly 95 % |
| STDRIVE101 supply pin | **New for motor drive:** table 1 allows +/-10 V/us, and VS must not be below the bridge voltage [11]. A fault of 400 A into 30 uF of ceramics gives 13 V/us (`calc`). Behaviour of the gate supply when VS drops below it is not described [11]. A dip may trip its 5.4 V lockout in the healthy stages too; that lockout releases by itself |

## 36 x 36 mm, two stacked boards
The whole 3.3 V block goes on the control board. Diode, resistor and 10 uF sit beside the regulator, so the board-to-board connector is outside the hold-up path. The battery pin there carries about 0.2 A but full battery voltage without a fuse. Bank and values do not change.

## [TBD-MEASURE]
- 3.3 V current: idle, flying, busy CAN. Limit 0.4 A.
- 3.3 V during a provoked short in one stage at 12.0 V battery. Limit 3.135 V, no reset.
- 3.3 V ripple with four motors. Limit 30 mV peak to peak (`est`).
- Regulator and inductor temperature beside the hot transistors.
- Bus at plug-in, lead 200 mm, bank fitted. Limit 32 V.
- Bus at a full-speed stop, 25.2 V. Limit 32 V.
- Temperature of each can at 83 % duty, four motors. Limit 105 °C.
- Restart after a slow supply ramp and after a 1 s interruption.

## Open decisions
1. Approve the tree: one LMR36506 for the whole board.
2. Capacitor bank: 6 cans.
3. Battery connector with pre-charge resistor, and the current limit that follows from it.
4. No clamp diode.

## Protection
Hazard list and protection for every case: [design/hazards.md](design/hazards.md).

## Not known
Processor current table, real capacitance of the ceramics at voltage, braking current, battery and lead resistance, breakdown voltage of the transistors, ripple rating of the cans from a datasheet (listing only), pre-charge resistor values, pulse rating of the 2.2 ohm resistor.

## Sources
1. [TI LMR36506](https://www.ti.com/lit/ds/symlink/lmr36506.pdf), sections 4, 6.1, 6.3-6.8, tables 8-1 and 8-3.
2. [TI LMR51606](https://www.ti.com/lit/ds/symlink/lmr51606.pdf), tables 6.1, 6.3-6.6, 8-1.
3. [TI TPSM365R6](https://www.ti.com/lit/ds/symlink/tpsm365r6.pdf), sections 4, 6.1, 6.3-6.6, table 7-1.
4. [TI TCAN3413](https://www.ti.com/lit/ds/symlink/tcan3413.pdf), supply current and undervoltage tables. Bus fault: 130 mA listed without saying typical or maximum.
5. [TI TPS560430](https://www.ti.com/lit/ds/symlink/tps560430.pdf), sections 7.1, 7.3, 7.5, table 1.
6. [Diodes AP63203](https://cdn.sparkfun.com/assets/e/3/d/9/d/AP63200-AP63201-AP63203-AP63205.pdf), absolute maximum and operating tables.
7. [ST STM32G431](https://www.st.com/resource/en/datasheet/stm32g431cb.pdf), supply supervisor text. Electrical tables not readable.
8. [AS150U shop page](https://www.rotorama.com/product/amass-as150u-1-par).
9. [XT90-S shop page](https://www.rotorama.com/product/xt90s-antispark-konektor-par).
10. [Littelfuse SMDJ](https://www.farnell.com/datasheets/2915774.pdf), SMDJ26A row, 0.093 %/K. C406217 may be another maker.
11. [ST STDRIVE101](https://datasheet.lcsc.com/datasheet/pdf/b2102683845104a82151bba3a9c01c0a.pdf?productCode=C2969847), tables 1 and 2, REG12 section.
12. AM32 `Src/main.c`, `Mcu/g431/Src/peripherals.c`, copies used by the motor drive work.

**Fuse F1, changed 2026-12-30.** The first choice (C182308) can interrupt only 50 A. A hard short at the flight controller plug could draw 250 to 400 A (estimate), so it could burst. C3099 (Littelfuse 451 series, 1 A) is rated to interrupt 300 A at 32 V and 50 A at 125 V, and its 0.15 ohm holds a hard short to about 120 A. It is 2410 size, about 14 mm2 more board. Source: [Littelfuse 451/453 data](https://www.farnell.com/datasheets/1788341.pdf), read as extracted text: check the 1 A row in the original.
