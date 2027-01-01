# Wired interfaces, G1 architecture

Status: proposal, 2026-12-29, for IO-2, IO-3, IO-5, IO-6, IO-7. Nothing measured. Owner summary: [links/README.md](../../docs/design/links/README.md).

Basis for each value: **[src]** read for this work (list at the end), **[calc]** calculated, **[est]** estimate, **[mem]** from memory and UNVERIFIED.

## 1. Selection

| Block | Selection | JLCPCB stock 2026-12-29 | Class |
|---|---|---|---|
| Processor (motor-drive-designer decides) | STM32G431CBU6, UFQFPN48, C529356. Alternative LQFP48 C529355 | 4458 / 5449 | Extended |
| Clock, one per processor | 8 MHz CMOS oscillator SX1M8.000M10F30TNN, 2016 size, 1.62-3.63 V, C2901607 | 12057 | Extended |
| CAN transceiver, one per processor | TCAN3413DRBR, SON-8 3 x 3 mm, C22445415 | 7613 | Extended |
| CAN protection | PESD2CANFD27V-TR, SOT-23, C552488 | 2107 | Extended |
| CAN termination | 2 x 60.4 ohm 1 % 0603 C23090, 4.7 nF C106218 (0603), solder bridge, default open | 291588 / 1969017 | Extended |
| CAN connector | JST SM04B-GHS-TB(LF)(SN), C189895 | 107026 | Extended |
| Flight controller connector | JST SM08B-SRSS-TB(LF)(SN), C160407 | 49787 | Extended |
| DShot, telemetry and current protection | 2 x TPD4E05U06DQAR, C138714 | 81771 | Extended |
| Series resistors | 4 x array 4 x 100 ohm, 4D02WGJ0101TCE, C48442 (1 DShot, 2 SWD, 1 telemetry) | 173954 | Extended |
| Debug connector | JST SM10B-GHS-TB, C2683602 | 31020 | Extended |
| Debug 3.3 V series resistor | 220 ohm 0603, C22962 | see the stock check | Basic |
| Debug plug protectors D17, D18 | TPD4E05U06, C138714 | see the stock check | On the snap-off section; once it is removed, the SWD lines have only their 100 ohm |

Availability at a western distributor was not checked.

## 2. CAN

**One transceiver or four?** FDCAN TX outputs are set push-pull by AM32 [src 1], so joining them directly is a short between outputs. A shared transceiver is electrically possible if a gate combines the four TX lines (low on any one gives low) and RXD feeds all four. Each node then still sees arbitration, acknowledge and errors.

| | Four transceivers | One shared, three 2-input AND gates |
|---|---|---|
| Area [est] | 56 mm2 | 45 mm2 with pull-ups and decoupling |
| One TX stuck low | That transceiver releases the bus after 1.2-4.0 ms [src 5]. Three nodes go on | All four lose CAN |
| Transceiver fails | One node lost, unless it shorts the bus | All four lose CAN |
| Processor in reset | Internal TXD pull-up keeps it recessive [src 5] | Four extra pull-ups needed at the gates |

Four win. A saving of about 12 mm2 does not pay for a common failure.

**Transceiver comparison**

| Part | Bus fault | Receiver common mode | Package | Result |
|---|---|---|---|---|
| **TCAN3413DRBR** | ±58 V | ±30 V | 9 mm2 body | Chosen [src 5] |
| TCAN3403DDFRQ1 | ±58 V | ±30 V | 2.9 x 2.8 mm | Good second source, 1158 at JLCPCB, 0 at LCSC [src 6] |
| TCAN337GDCNR | ±14 V | ±12 V | SOT-23-8 | Lost: battery reaches 25.2 V [src 7] |
| SN65HVD230DR | not read | not read | SOIC-8, about 29 mm2 | Preferred class, 68317 in stock, cheapest. Lost on area |

**Pins of TCAN3413** [src 5]: 1 TXD from PA12, 2 GND, 3 VCC 3.3 V, 4 RXD to PA11, 5 VIO 3.3 V, 6 CANL, 7 CANH, 8 STB to GND. STB has an internal pull-up, so it must not float: the part would sleep. Exposed pad: check at G2.

**Topology and termination.** One pair passes all four transceivers. One termination for the whole board, split 2 x 60.4 ohm with 4.7 nF to GND, open by default. AM32 supports a software-controlled termination on a processor pin (`CAN_TERM_PIN` [src 1]); it lost because it needs an extra switch.
- Close the bridge only when the board is at the end of the cable.
- Total between CANH and CANL, power off: about 60 ohm with both ends fitted.
- DroneCAN limit for a branch at 1 Mbit/s: 0.3 m [src 9]. A T-cable uses this up. A second connector for passing the bus on would cost about 67 mm2 and is left out.

**Connector, Pixhawk and DroneCAN Micro order** [src 9, 10]: 1 = 5 V from the bus, 2 = CANH, 3 = CANL, 4 = GND. Our pin 1 is not connected: we neither take nor supply power.

**Protection.** 27 V standoff is above the 25.2 V battery, so a CAN line touching the battery does not make the protector conduct. The 24 V types would then work above their standoff. The transceiver itself is rated ±10 kV contact (IEC 61000-4-2) [src 5]. Clamp voltage and capacitance: check at G2.

**Node numbers.** Four identical images need different `ESC_INDEX` (0-3) and node IDs [src 1].

## 3. Clock

AM32 for this processor: FDCAN clock 80 MHz, prescaler 8, segment 1 = 8, segment 2 = 1, jump width 1. That is 10 quanta, 1 Mbit/s, sample point 90 % [src 1, calc]. DroneCAN recommends 87.5 %, allowed range 75-90 % [src 9].

Tolerance per node is the smaller of `SJW/(20*NBT)` and `min(PS1,PS2)/(2*(13*NBT-PS2))` [calc]:

| Setting | First limit | Second limit | Allowed per node |
|---|---|---|---|
| AM32 today: 10 quanta, 8/1, jump 1 | 0.50 % | 0.388 % | **0.39 %** |
| 10 quanta, 7/2, jump 2 (firmware change) | 1.00 % | 0.78 % | 0.78 % |
| 80 quanta, 59/20, jump 20 (firmware change, sample 75 %) | 1.25 % | 0.98 % | 0.98 % |

**Internal oscillator:** 15.88-16.08 MHz at 30 °C is -0.75/+0.50 %. Drift 0-85 °C is ±1 %, and ST confirms the two add [src 4]. Total **-1.75/+1.50 %**. It fails all three rows. The table values quoted there are from datasheet Rev 2; Rev 6 was not readable for this table. A wider temperature range is not better.

What speaks against this: an existing AM32 4-in-1 target (EPROPELLED, group F) runs CAN on the internal clock [src 1]. Typical parts are better than the limits, and against one accurate node the error of only one side counts. But our four nodes also hear each other. No test data was found.

**External clock:** 8 MHz oscillator, ±10 ppm and ±30 ppm over temperature. That is below 0.01 %. PLL jitter not added.

| Option | Area [est] | For | Against |
|---|---|---|---|
| **Oscillator per processor** | 38 mm2 | Certain start, low-impedance output, PF1 stays free | Up to 10 mA each. Existing G431 CAN targets use crystal mode, so bypass mode is less proven |
| Crystal per processor | 72 mm2 | Same as the existing targets | Start margin, see below. High-impedance pins near gate tracks |
| One shared oscillator | 17 mm2 | Smallest | Single failure stops four motors. 8 MHz track across the power stages |

Crystal start margin: X32258MSB4SI (180 ohm, 20 pF) needs `4*R*(2*pi*f)^2*(C0+CL)^2` = 1.3 mA/V with C0 = 7 pF assumed. The STM32G4 limit is 1.5 mA/V [mem]. If a crystal is used, choose 10-12 pF load.

AM32 waits forever for the external clock [src 1]. A clock that does not start means that motor never runs, which is safe but dead.

### Which package allows what

| Clock | UFQFPN32 / LQFP32 | UFQFPN48 / LQFP48 |
|---|---|---|
| Internal | Groups C, F | All |
| Crystal or oscillator on PF0 | **Not possible.** PF0 is the only TIM1_CH3N pin [src 3] and groups C and F use it as phase A low | Groups D and E, already set for 8 MHz. Group G: PF0 and PF1 free, clock setting to be added |

On 48 pins, TIM1_CH3N is also on PB1, PB9 and PB15 [src 3]. WLCSP49 would be the smallest but has 0 stock. The 32-pin UFQFPN has 219 in stock and costs more than the 48-pin one.

A custom AM32 target and a matching bootloader build are needed: `USE_HSE`, `HSE_VALUE 8000000`, `USE_HSE_BYPASS 1`. Both must agree.

## 4. Pin needs for the motor-drive-designer

| Function | Pin | Note |
|---|---|---|
| CAN RX / TX | PA11 / PA12 | Fixed in the AM32 G431 driver |
| Clock in | PF0 | Must be free of gate signals |
| DShot | **PB4** wanted (groups E, F). PA2 (groups C, D, G) only with a change, see section 7 | PA2 is a 3.3 V-only pin type (TT_a) [src 2] |
| SWD | PA13 data, PA14 clock | No other use |
| Telemetry | PB6 | AM32 default |
| Reset | PG10-NRST | Pad and 100 nF each |

**Recommended: group E on 48 pins.** Group G has a gate-driver enable (PB5) and fault input (PB4) but moves DShot to PA2.

**PA9 and PA10 must stay low while the processor starts.** They control 5.1 kohm pull-downs on PB6 and PB4 until the firmware switches this off [src 8]. The AM32 application does that; I found no such call in the bootloader [src 1]. Pull-downs on the gate signals solve it and are wanted for SAFE-1 anyway.

## 5. DShot and flight controller connector

- **Path:** connector, protector, 100 ohm, PB4. Nothing else. The wire is used in both directions.
- **Timing:** 100 ohm x 50 pF [est] = 5 ns. Shortest DShot600 pulse is 420 ns (the low part of a one), so the limit for the time constant is about 42 ns. Corrected 2027-01-01 from 625 ns.
- **Pulls:** none on the board. The AM32 application enables the internal pull-up [src 1]. Its bootloader tests the line with a pull-down first, and an external pull-up can keep it in the bootloader.
- **Levels:** 3.3 V only. ArduPilot's ARK FPV page lists its outputs at 3.3 V and motors 1-4 as bidirectional DShot. MicoAir743v2 has bidirectional DShot on channels 1-8 [src 10].

| Pin | Betaflight order (recommended) | ARK 4IN1 order |
|---|---|---|
| 1 | Battery | Battery |
| 2 | GND | Current |
| 3 | Current | Telemetry |
| 4 | Telemetry | M1 |
| 5 | M1 | M2 |
| 6 | M2 | M3 |
| 7 | M3 | M4 |
| 8 | M4 | GND |

The Betaflight order is the published standard, read on 2026-12-30: JST SH 8-pin, 1 V+ (battery), 2 GND, 3 current, 4 telemetry, 5 to 8 motors 1 to 4, same order on both ends [src 14]. An open 4-in-1 design uses the same order [src 15]. The standard does not say in text where pin 1 sits and warns about mirrored cables: check the footprint's pin 1 against the JST drawing at import, and the cable with a meter. ARK's ESC uses SH 8-pin. The ARK FPV flight controller has the same signals as ARK's order, on GH. The MicoAir order is only in an image: **UNVERIFIED**. Mn goes to processor n.

**Mixing the two orders** puts ground on a signal pin and can damage the flight controller. Print the names, not only pin 1.

**SH does not latch.** It is what flight controllers use.

**Battery pin:** 25.2 V on a 1 A contact, fed by a source without a fuse. Decision for the owner: a small fuse for this pin only (about 1 A, 63 V class, about 5-8 mm2), or pin 1 empty.

**Telemetry:** four PB6 pins on one wire, each through 100 ohm. AM32 uses half-duplex mode and turns the direction back to receive [src 1]. The flight controller must ask one controller at a time.

## 6. Debug

**Connector comparison, 10 contacts**

| | Hold | Body | Height | Stock | Mating cable |
|---|---|---|---|---|---|
| **JST GH side entry** C2683602 | Outer latch [src 11] | 15.75 x 4.25 mm class | 4.13-4.25 mm (listing does not say which is height) | 31020 | GHR-10V-S C54219676 15457, contacts C189897 969385. Pre-crimped kits exist |
| Molex Pico-Lock 1.5 | Positive lock, 10 N min [src 11] | not read | not read | 5040501091: 0. 12-pin C563982: 1122 | Housing C392156: 218 |
| Molex Micro-Lock Plus 1.25 | Outer lock [src 11] | 15.75 mm wide | 3.9-4.2 mm | Side entry C17421789: 1. Top entry C17695738: 1386 | No ready cable found |
| JST SH | None stated; housing listed "Non-Latching" | 1.0 mm pitch | 2.9 mm (8-pin) | not checked for 10 pins | Common |

**Pin order** (same as ARK's 10-pin debug plug [src 10], different connector family):

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| 3.3 V sense | SWDIO1 | SWCLK1 | SWDIO2 | SWCLK2 | SWDIO3 | SWCLK3 | SWDIO4 | SWCLK4 | GND |

- **Series parts on the main board, before the break:** 100 ohm in each SWD line, 220 ohm in the 3.3 V line. A short at the broken edge then gives 15.6 mA and 53 mW in a 0.1 W resistor [calc], instead of resetting all four motors.
- **3.3 V sense tells the ST-Link the level.** STLINK-V3MINIE lists it as an input, 1.65-3.6 V; its current is not stated [src 12]. If it loads the 220 ohm resistor too much, lower the value and use a larger resistor.
- **Pads on the main board:** SWDIO, SWCLK and NRST per processor, one 3.3 V, one GND: 14 pads, 1.0 mm. Reset is not on the plug. It is needed only to rescue a chip that no longer answers.
- **Adapter:** GH 10-pin to four plugs, or a small selector board. To STDC14: 3 = 3.3 V, 4 = SWDIO, 6 = SWCLK, 5 = GND, 12 = NRST [src 12].
- Common SWCLK with four data lines would save three contacts. It lost: one short would take all four away.

**Break line.** Mouse bites, not a V-cut: V-cut needs a 70 x 70 mm panel and removes about two thirds of the thickness, which cuts the outer-layer tracks [src 13]. JLCPCB: 0.6 mm holes, 0.35-0.4 mm between holes, 5-8 per set, at least two sets [src 13]. Tracks do not fit between holes that close. So use two outer sets for strength and a middle bridge with wider webs for the ten tracks. Confirm with the fab. Section size about 18 x 10 mm [est]. No battery voltage crosses. Leave room for rough edges inside the 36 mm outline.

## 7. One side powered, the other not

An ST article gives 3.6 V as the most a 5 V-tolerant (FT) pin accepts with the supply off, and VDD + 0.3 V for TT pins [src 8]. The exact G431 table was not readable: check at G2.

| Line | Partner on, our board off | Our board on, partner off |
|---|---|---|
| DShot on PB4 | 3.3 V idle-high on an FT-type pin: inside the 3.6 V limit. Pin type to be confirmed | Internal pull-up feeds under 0.1 mA into the flight controller |
| DShot on PA2 | Exceeds VDD + 0.3 V. About 27 mA per line through 100 ohm could half-power the chip. Would need about 1 kohm (50 ns, near the limit) | Same as above |
| Telemetry, PB6 | Flight controller only listens. 100 ohm in series | Under 0.1 mA |
| Current signal | Flight controller input only | Amplifier drives an unpowered input: series resistor, 1 kohm or more, by the owner of the sensing block |
| Battery pin | Flight controller on USB must not feed back: check its circuit | Normal: it powers the flight controller |
| CANH, CANL | Leakage 5 uA at most per transceiver, unpowered [src 5]. Bus works | Unpowered partner: its own property |
| CAN, nothing plugged in | - | Bus has no termination. The four nodes still see each other. Slow edges can cause error frames: test |
| SWDIO, SWCLK | Genuine ST-Link has no reference voltage and should not drive hard. A clone drives 3.3 V: 100 ohm limits it | Pull currents only |
| 3.3 V sense | **A clone's 3.3 V output would feed the whole board through 220 ohm, up to 16 mA.** Do not connect it | At most 16 mA into the probe |

**PC connection with motors running:** the USB ground joins the battery ground. Use a laptop on battery or a USB isolator.

## 8. Firmware findings to test

1. **CAN builds default to input type 5 (CAN)** and then switch off the interrupt that handles DShot. Set 0 (automatic) or 1 (DShot) for each controller.
2. **DShot and CAN commands together:** no arbitration found. Both write the same throttle variable. Decide in the flight controller that only one commands.
3. **Bootloader:** without a DShot signal at start, it waits 250 ms. If it has seen any CAN frame by then, it stays until a CAN command arrives. Frames from the other three processors count too. Test staggered starts, with and without a flight controller.

## 9. Loads on 3.3 V

| Load | Average | Peak |
|---|---|---|
| 4 transceivers, idle bus | 33 mA max (4 x 8.2) | |
| 4 transceivers, busy bus | 60 mA [est] | 85 mA with one sending, 240 mA upper bound for one bit when all four acknowledge |
| 4 oscillators | 40 mA max (listing) | 40 mA |
| Debug 3.3 V | about 0 | 16 mA into a short |
| **Total for the regulator** | **100 mA** | **310 mA**, short peaks from local capacitors |

Processors are not included. No 5 V supply is needed.

## 10. Area for the space budget

Part plus the space around it [est]. Main board only.

| Item | mm2 each | Count | mm2 |
|---|---|---|---|
| Processor, UFQFPN48 (UFQFPN32: 31) | 58 | 4 | 231 (126) |
| Oscillator and capacitor | 9.6 | 4 | 38 |
| Transceiver and capacitor | 14 | 4 | 56 |
| CAN connector | 67 | 1 | 67 |
| CAN protector and termination | 25 | 1 | 25 |
| Flight controller connector | 71 | 1 | 71 |
| Protectors for the 8-pin plug | 4.8 | 2 | 10 |
| Resistor arrays | 5.7 | 4 | 23 |
| Debug 3.3 V resistor | 4.5 | 1 | 5 |
| Pads | 2.25 | 14 | 32 |
| Reset capacitors | 1.8 | 4 | 7 |
| **Total** | | | **565** |

That is about 44 % of one 36 x 36 mm side. If space runs short, in this order: smaller pads, CAN connector as four solder pads (saves about 55 mm2), then the shared transceiver.

### Checked at the schematic (G2, 2026-12-30)
- Current output on J1 pin 3: 5 mV per ampere of total current, 2.5 kohm source. C151 (100 nF) filters it.
- One 100 nF per CAN chip supply pin: VCC and VIO are on opposite sides, so each motor has three (oscillator and two at the chip).
- Two telemetry outputs talking at once: 16.5 mA through the 100 ohm resistors, harmless. Leave interval telemetry off in AM32.
- Connector pin 1 was compared with KiCad's footprints, not with the JST drawings.

## 11. Layout rules

- [SPEC] W-01 CANH and CANL as a pair past all four transceivers, branch 5 mm or less, over unbroken ground, on the control side.
- [SPEC] W-02 Protector within 5 mm of its connector. The track runs through its pad. Ground via at the pad.
- [SPEC] W-03 CAN, DShot, SWD and clock: 3 mm or more from phase, gate and boost copper on the same layer.
- [SPEC] W-04 Oscillator within 5 mm of PF0. 5 mm from phase and gate copper.
- [SPEC] W-05 DShot resistor array beside the connector, after the protector.
- [SPEC] W-06 SWD and 3.3 V resistors on the main board, before the break line.
- [SPEC] W-07 Copper 0.4 mm or more from mouse-bite holes, no ceramic capacitor within 3 mm of the break line. Estimate, confirm with the fab.
- [SPEC] W-08 Only 3.3 V sense, GND and SWD cross the break line.
- [SPEC] W-09 Connectors at the board edge on the control side, not on the heatsink side. Height up to 4.25 mm.
- No controlled impedance needed: tracks are short against the edges.

## 12. To measure

- CAN error counters of all four nodes, cold and hot, motors at half throttle, 10 minutes, limit zero errors.
- 8 MHz clock error at each processor over temperature, limit 0.01 %.
- DShot600 pulse width and return frame at PB4 with all motors running. Checksum errors in the flight controller.
- Start-up in all orders of power, DShot and CAN, 50 times each.
- Voltage on our 3.3 V with only the flight controller or only the ST-Link powered, limit 0.3 V.
- Board after snapping: resistance between SWD lines, 3.3 V and GND.

## Sources

1. AM32 commit c2e7fd7 and AM32-bootloader commit a9f0672: `sys_can_stm32_CANFD.c` can_init and sys_can_init; `Mcu/g431/Src/peripherals.c` SystemClock_Config, initCorePeripherals; `serial_telemetry.c`; `Inc/targets.h` groups G4_C to G4_G; `main.c` line 2085; `DroneCAN.c` settings table and DroneCAN_Startup; bootloader `main.c` checkForSignal and `DroneCAN.c` DroneCAN_boot_ok.
2. ST DS12589 Rev 6, pin table, read through a text extract. Only part of the document was readable.
3. ST STM32_open_pin_data, files for STM32G431K and C.
4. [ST community](https://community.st.com/stm32-mcus-products-25/stm32g431-hsi16-are-fhsi16-at30-0c-and-dtemp-hsi16-additive-ds12589-rev-2-table-44-168177), quoting DS12589 Rev 2 Table 44, with ST's answer.
5. [TI TCAN3413](https://www.ti.com/lit/ds/symlink/tcan3413.pdf), text extract: pin table 4-1, electrical characteristics.
6. [TI TCAN3403-Q1](https://www.ti.com/lit/ds/symlink/tcan3403-q1.pdf), text extract.
7. [TI TCAN337](https://www.ti.com/lit/ds/symlink/tcan337.pdf), text extract.
8. [Forum quote of RM0440 on PB4 and PA10](https://community.st.com/t5/stm32-mcus-products/translating-incoming-data-from-pa10-usart1-rx-to-pb4-jtrst-with/td-p/179445); [ST on pin voltage limits](https://community.st.com/s/article/what-is-the-maximum-input-voltage-that-can-be-applied-to-my-stm32-gpio).
9. [DroneCAN hardware recommendations](https://dronecan.github.io/Specification/8._Hardware_design_recommendations).
10. [ARK 4IN1](https://ardupilot.org/copter/docs/common-ark-4in1-esc_con.html), [ARK FPV](https://ardupilot.org/copter/docs/common-ark-fpv.html), [ARK CAN](https://docs.arkelectron.com/knowledge-base/knowledge-base/can-bus), [MicoAir743v2](https://ardupilot.org/copter/docs/common-MicoAir743v2.html), [Aerocogito H7](https://aerocogito.github.io/h7-digital-docs/docs/hardware/pinout).
11. [JST GH](https://www.mouser.com/datasheet/2/564/eGH-3476810.pdf), [Pico-Lock](https://www.digikey.com/en/product-highlight/m/molex/pico-lock-150-mm-pitch-wire-to-board-connector-system), [Micro-Lock Plus](https://www.ttiinc.com/content/dam/ttiinc/manufacturers/molex/doc/molex-1-25mm-pitch-micro-lock-plus-datasheet-specification.pdf), [JST SH](https://www.mouser.com/datasheet/2/564/eSH-3480477.pdf).
12. [ST UM2910](https://www.st.com.cn/resource/en/user_manual/um2910-stlinkv3minie-debuggerprogrammer-tiny-probe-for-stm32-microcontrollers-stmicroelectronics.pdf), tables 3 and 4.
13. JLCPCB [mouse bites](https://jlcpcb.com/blog/mouse-bite-panelization-guide), [V-cut](https://jlcpcb.com/blog/v-cut-panelization-standards).
14. [Betaflight connector standard](https://betaflight.com/docs/development/manufacturer/connector-standard), ESC pin configuration.
15. [OpenESC 30x30](https://github.com/OpenDrone-hw/OpenESC-30x30/blob/main/AGENTS.md), connector pinout.

Stock, package sizes and oscillator or crystal data: JLCPCB and LCSC part listings, not datasheets.
