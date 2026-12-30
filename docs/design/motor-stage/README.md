# Motor stage: which parts, how much heat, and does it fit?

**Replaced in part on 2026-12-30:** this was sized for 45 A continuous. The goal is now 25 A with 45 A bursts, see [the new sizing](../sizing-25A/README.md).

Status: proposal for the architecture gate, 2026-12-29. Loss and area figures are calculated, nothing is measured. Repeat them with `python motor_stage.py`.

## Answer
**It does not fit on 36 x 36 mm.** The heatsink side is fine. The other side would need 126 % of its free area. The later update below puts the smallest sensible size at about 45 x 45 mm with the same hole pattern.

The proposed stage for each motor:

| Job | Part | Why it won |
|---|---|---|
| Transistors | 3 x TI CSD88584Q5DC, 40 V | Two transistors in one 5 x 6 mm package, made to be cooled from the top |
| Gate driver | ST STDRIVE101, 4 x 4 mm | Switches off by itself on a short and stays off |
| Processor | STM32G431CBU6, 7 x 7 mm, 48 pins | The smallest package in stock that has both the clock input and the motor pins free at once |
| Current reading | 0.2 mohm resistor and INA186A3 | Little heat, and AM32 gets a whole-number scale |

## Does it fit?
One 36 x 36 mm face is 1296 mm2. The rim, the four holes and the wire pads take about a third, which leaves about 860 mm2. Holes, wire pads, supply and connectors are estimates.

| Heatsink side | mm2 | Other side | mm2 |
|---|---|---|---|
| 12 double transistors | 444 | 4 processors, 7 x 7 mm | 250 |
| 24 small capacitors beside them | 87 | 4 drivers and current amplifiers | 127 |
| | | 4 current resistors | 120 |
| | | 8 bus capacitors | 88 |
| | | about 160 small resistors and capacitors | 288 |
| | | 3.3 V supply, CAN, clock, connectors, SWD pads | 210 |
| **Total** | **531 (62 %)** | **Total** | **1083 (126 %)** |

Parts should take at most about 70 % of the free area, or there is no room for tracks and vias. That limit is an estimate. The total over both sides:

| Transistors | Processor | 36 x 36 | 40 x 40 | 42 x 42 |
|---|---|---|---|---|
| 24 single, 5 x 6 mm | 48 pins | 123 % | 91 % | 80 % |
| **12 double, 5 x 6 mm** | **48 pins** | **94 %** | **70 %** | **61 %** |
| 24 single, 3.3 x 3.3 mm | 48 pins | 92 % | 69 % | 60 % |
| 12 double | 32 pins, 5 x 5 mm | 88 % | 65 % | 57 % |
| 12 double | chip-size, 3.3 x 3.1 mm | 83 % | 62 % | 54 % |

No combination fits at 36 x 36 mm. At 42 x 42 mm the lower side is still at 82 %, so about 150 mm2 of low parts must move to the heatsink side, outside the area the heatsink touches.

**What would work instead**
1. **One larger board (recommended).** First set at 42 x 42 mm, now 45 x 45 mm, see the update below. The 25.5 mm holes stay. It costs 4.5 mm on each edge.
2. **Two stacked boards of 36 x 36 mm.** Power on one, processors on the other. It keeps the outline but adds height, a board-to-board connector and a second board to order.
3. **Fewer functions at 36 x 36 mm,** for example smaller processors without CAN and drivers without short-circuit shutdown. That breaks IO-2 and SAFE-6.

### Update after the supply and heat designs: 45 x 45 mm
The numbers above were too optimistic in two places:
- Supply, CAN, clock and connectors need about 414 mm2, not 210.
- The heatsink must also touch about 400 mm2 of bare ground copper ([heat path](../heat-path/README.md)). No parts can sit there.

| Board | Room for the parts left after the transistors | Needed | Result |
|---|---|---|---|
| 42 x 42 mm | 1027 mm2 | 1247 to 1287 mm2 | Does not fit |
| 44 x 44 mm | 1263 mm2 | same | Only just |
| **45 x 45 mm** | **1384 mm2** | same | **Fits, about 100 mm2 spare** |

**Counted part by part later the same day**, with filters and places for ringing dampers: 1420 mm2 needed. 45 x 45 mm is 36 mm2 short, 46 x 46 mm has 89 mm2 to spare ([second review](../review-after-corrections.md)).

This uses the same 70 % limit. The heat figures were calculated for 42 x 42 mm, so they should be slightly better here.
Two stacked 36 x 36 mm boards have no room for the 400 mm2 contact beside the transistors, so 45 A is in doubt there.

## Heat
Heat per motor in watts, with a full 6S battery and hot transistors. It includes driver, current resistor and an estimated 0.5 mohm of copper.

| Transistors | 25 A | 45 A | 55 A | Verdict |
|---|---|---|---|---|
| **CSD88584Q5DC**, 40 V double | 3.9 / 5.7 | 10.1 / 13.1 | 14.2 / 17.9 | Chosen: fits and cools well |
| BSC007N04LS6, 40 V 5 x 6 mm | 3.0 / 4.2 | 7.6 / 9.7 | 10.8 / 13.3 | Least heat, but 24 of them do not fit |
| ISC010N04NM6, 40 V 5 x 6 mm | 3.4 / 4.6 | 9.3 / 11.2 | 13.2 / 15.6 | Does not fit |
| BSZ018N04LS6, 40 V 3.3 x 3.3 mm | 4.5 / 5.4 | 13.4 / 14.9 | 19.7 / 21.4 | Fits, but hotter and poorly cooled through its top |
| BSC012N06NS, 60 V 5 x 6 mm | 4.5 / 6.4 | 11.7 / 14.9 | 16.5 / 20.4 | Does not fit |
| CSD88599Q5DC, 60 V double | 5.2 / 6.2 | 15.4 / 17.1 | 22.6 / 24.6 | Fallback if 40 V proves too little. No stock |

The first number is at 24 kHz switching, the second at 48 kHz.

- **All four at 45 A give 40 to 53 W.** The earlier estimate in [current-rating](../current-rating/README.md) used 22 to 58 W with 32 W as the middle, so we are above the middle. From 30 °C air to 125 °C inside the transistor, 53 W allows only 1.8 K/W in total. That is a demanding heatsink.
- **The bare board at 25 A on all four gives 16 to 23 W,** against 10 W for the middle case scaled to 25 A. The 25 A bare-board rating is therefore doubtful and needs a new thermal estimate.
- **Cooling through the top** is 2.1 K/W for one double package. The single packages list up to 20 K/W each. This is why the double part wins although BSC007N04LS6 makes less heat.
- **These numbers are pessimistic at full throttle,** where the transistors hardly switch. They may be optimistic elsewhere: for TI's own test case the script gives 3.0 W and the datasheet 3.5 W.

## 40 V or 60 V transistors?
**40 V, with a test before we trust it.** SAFE-5 allows 80 % of the rating: 32 V. A full 6S battery is 25.2 V, so 6.8 V are left for spikes and for braking, when the motors push energy back.

- **For 40 V:** the 60 V part in the same package size makes about 50 % more heat at 45 A and 24 kHz, and is out of stock.
- **Against 40 V:** one published test without a capacitor saw 44.5 V while braking on 6S. That would destroy these parts.
- **So these are conditions, not options:** a large 35 V capacitor on short legs at the battery pads, small capacitors right at each transistor package, a short battery lead, and gentle braking settings until the peak has been measured.
- **A clamp diode is not counted on.** Diodes that ignore 25.2 V start to clamp hard only near or above 40 V.

If measurements exceed 32 V, the 60 V part is the way back.

## Short-circuit shutdown
AM32 does not react to a short: it switches the processor's fault input off and never reads the driver's fault pin. The driver has to act alone.

| Driver | On a short | Gate supply at 12.0 V battery | Size | Stock | Verdict |
|---|---|---|---|---|---|
| **STDRIVE101** | Off within 2.75 to 6.45 us and stays off | Own 12 V regulator, slightly lower at 12.0 V | 4 x 4 | 286 | Chosen |
| DRV8323H | Off after 4 us, tries again every 4 ms | 9 V minimum | 6 x 6 | 12443 | Fallback: finer threshold, but larger and it retries into the short |
| DRV8328A | Off, stays off, best on paper | 11.8 V minimum | 4 x 4 | 0 | Not available |
| MP6539 | Off, no latch for overcurrent | Own regulator, full 12 V only above 15 V | 4 x 5 | 492 | Larger, and tries again |
| FD6288 | Nothing | External | small | not checked | Does not meet SAFE-6 |

After a trip, that motor stays off until AM32 drops all six signals for about a millisecond. The other three drivers have their own gate supplies and keep working.

**The honest limits**
- The trip point is loose. With the 0.2 V setting it lies between 73 A (hot) and about 440 A (cold).
- A short in the motor wires can rise by 50 to 126 A every microsecond. The peak can then pass the 400 A pulse rating of the transistors before the driver reacts. **Every driver compared here has this problem.**
- So the driver ends the fault. That the other transistors survive it is **not proven**. It needs a bench test, starting with a small, fused supply.
- Two failed transistors in one leg, or a failed bus capacitor, are not switched off at all. Only the fuse used in bench tests helps.
- A false trip in flight stops one motor, and a quadcopter falls. The threshold must stay well above the real current peaks.

## Capacitors
- **At each double transistor:** two small 50 V ceramics on the same side, as close as possible.
- **On the bus:** eight 10 uF 50 V ceramics.
- **At the battery pads:** six 470 uF, 35 V, low-resistance polymer capacitors ([power report](../power/README.md)), soldered outside the board outline. It is not in the area budget.

**Sudden throttle cut (corrected 2026-12-29).** The current in the battery wires cannot stop at once and pushes the voltage up while the battery still feeds in. Staying below 32 V at 220 A takes 733 uF for 0.7 uH of wire and 1047 uF for 1 uH. An earlier version said 87 to 124 uF, which was wrong. Six capacitors give at most about 29 V, one alone 32 to 34 V.

The second question was ripple current. One motor at 45 A and half throttle needs 22.5 A of ripple, four need about 45 A. With real propellers current falls with throttle, and the estimate is about 23 A for four. A single capacitor cannot carry that. The power report settles it with six.

## What the current reading means
The resistor sits in the common return of one motor stage. Current flows there only while the transistors are switched on. The average reading is therefore **battery current**, not motor-wire current. At half throttle the wires carry about twice the reading.

AM32 uses this average for its current limit without correcting it. A limit of 45 A at half throttle would allow about 90 A in the wires. We must change that in our firmware version or set the limit lower, and test it.

AM32 also does not sample in step with the switching, so each amplifier output gets a filter of about 1 ms.

## Words used here
- **Gate driver:** the chip that switches the transistors quickly and safely.
- **Shunt:** a very small resistor. The voltage across it tells the current.
- **Latch:** stays off after a fault instead of trying again.
- **Hot:** transistor at about 125 °C, where its resistance is taken as 1.45 times the cold value (estimate).

## Sources
Read on 2026-12-29. Stock and prices change daily.
- [CSD88584Q5DC](https://ti.com/lit/gpn/CSD88584Q5DC), sections 4.1 to 4.5 and 9
- [CSD88599Q5DC](https://www.ti.com/lit/gpn/csd88599q5dc), same sections
- [STDRIVE101](https://datasheet.lcsc.com/datasheet/pdf/b2102683845104a82151bba3a9c01c0a.pdf?productCode=C2969847), tables 1, 2 and 5, sections 5.2, 5.6 and 5.7
- [DRV8323](https://datasheet.lcsc.com/datasheet/pdf/215a8590a8a5888ed8cd1983acb51ffb.pdf?productCode=C701783), sections 7.1 to 7.5
- [DRV8328](https://www.ti.com/lit/gpn/drv8328), tables 5-1 and 7.5, section 8.3
- [MP6539](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/307/mp6539_r1.01.pdf), rev. 1.01
- [BSC007N04LS6](https://datasheet.lcsc.com/datasheet/pdf/855899bf6e1d09b5e8e766b073464e2c.pdf?productCode=C534274), [ISC010N04NM6](https://datasheet.lcsc.com/datasheet/pdf/47a7bd9f4fe5a6c6dcba982d6635d8c4.pdf?productCode=C3278638), [BSZ018N04LS6](https://datasheet.lcsc.com/datasheet/pdf/f1309d0448f4037b61df43267ab42b08.pdf?productCode=C534643), [BSC012N06NS](https://datasheet.lcsc.com/datasheet/pdf/9494a92a04911cef7d8adebe93a30899.pdf?productCode=C6471337), tables 1 to 7
- [INA186](https://datasheet.lcsc.com/datasheet/pdf/d34df9d32e268ed2c579ffb88f621f01.pdf?productCode=C2058245)
- [AM32 source](https://github.com/am32-firmware/AM32), commit c2e7fd7: `Inc/targets.h`, `Src/main.c`, `Mcu/g431/Src/peripherals.c`
- [STM32 pin data from ST](https://github.com/STMicroelectronics/STM32_open_pin_data), files for STM32G431C and STM32G431K
- The braking and FD6288 statements come from the project's design knowledge base, not from a source opened for this note
