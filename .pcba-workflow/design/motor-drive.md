# Motor drive architecture (G1)

2026-12-29. Owner-readable report, sources and script: `docs/design/motor-stage/`. Nothing here is measured.

## Assumptions to confirm
- **PWR-2 current meaning.** PWR-3 (180 A = 4 x 45 A) reads as battery current. This note uses 45 A **phase** current, which equals battery current only near full duty. At half duty, 45 A from the battery would be 90 A in the motor, and this stage does not support that.
- Motor inductance, lead length, braking setting and battery resistance are UNKNOWN.

## Choice per motor (x4)
| Block | Part | JLCPCB stock | Class |
|---|---|---|---|
| Bridge | 3 x CSD88584Q5DC, C2683056 | 823 (12 per board) | Extended |
| Driver | STDRIVE101, C2969847 | 286 (4 per board) | Extended |
| Shunt | 0.2 mohm 2512, candidate HoLSX2512-6W-0.2mR-1%, C19270873 | 3609 | Extended |
| Amplifier | INA186A3IDCKR (100 V/V), C2058245 | 2850 | Extended |
| Processor | STM32G431CBU6, C529356 | 4458 | Extended |

LCSC price of the bridge: about 4 to 5 USD each, so roughly 50 USD per board. It dominates the cost of this block.

Stock lesson L-0002 (also at a Western distributor) was not checked.

## Drive method
Six-step, sensorless, AM32 at commit c2e7fd7, complementary PWM on. Complementary PWM must stay on: without it the current flows through a diode.

- **PWM:** 15000 rpm with 7 pole pairs is 10500 steps/s, 95 us each. That is 2.3 PWM periods per step at 24 kHz and 4.6 at 48 kHz. `variable_pwm = 2` in `main.c` ties the frequency to speed: about 47 kHz at this step time (calculated). Budget heat at 48 kHz for 25 A. The 45 A for 5 s (PWR-7) needs 32 kHz or slower and an 18 mm heatsink with the 47 mm placement's copper (docs/design/sizing-25A), about 3 periods per step. Start the bench test there: AM32 settings `variable_pwm = 0` and `pwm_frequency = 32` (`main.c` lines 654 and 2129: otherwise the frequency follows the speed, up to about 47 kHz). Confirm on the scope at top speed.
- **Dead time:** `DEAD_TIME 80` = 500 ns at 160 MHz. STDRIVE101 adds none in INH/INL mode, but blocks both outputs high together (sections 5.3, table 7). Verify at both gates. **Changed at G2: start with 120, see below.**

## Pin map: AM32 hardware group G4_E, UFQFPN48
Group from `Inc/targets.h` (`HARDWARE_GROUP_G4_E`, example target `TEST_ST_01_G431_CAN`). Pin numbers from ST's `STM32G431C(6-8-B)Ux.xml`. **The LQFP48 numbers differ** for many pins from 16 onward.

| Function | Port | UFQFPN48 pin | Goes to |
|---|---|---|---|
| Phase A high / low | PA10 / PB15 | 32 / 28 | INH1 / INL1 |
| Phase B high / low | PA9 / PB14 | 31 / 27 | INH2 / INL2 |
| Phase C high / low | PA8 / PB13 | 30 / 26 | INH3 / INL3 |
| Back-EMF A / B / C | PA5 / PA4 / PA0 | 13 / 12 / 8 | Phase dividers |
| Neutral, both pins | PA1 and PA3 | 9 and 11 | Star of the three dividers |
| Bus voltage | PA6 (ADC2 channel 3) | 14 | 100k / 10k, `TARGET_VOLTAGE_DIVIDER 110` |
| Current | PA7 (ADC2 channel 4) | 15 | INA186 output |
| Thermistor | PB1 (ADC1 channel 12) | 18 | One per motor, beside the bridge |
| Throttle | PB4 (TIM3 channel 1) | 42 | DShot |
| CAN RX / TX | PA11 / PA12 | 33 / 34 | Transceiver |
| Clock | PF0 / PF1 | 5 / 6 | 8 MHz crystal, or oscillator into PF0 |
| SWDIO / SWCLK | PA13 / PA14 | 36 / 37 | Debug connector and pads |
| Reset | PG10-NRST | 7 | Debug connector and pads |
| BOOT0 | PB8 | 46 | Pull-down. The group also defines it as LED strip data: leave that unused |
| Serial telemetry | PB6 | 44 | Test pad |
| RPM pulse | PB5 | 43 | Leave open |
| Driver fault | PB3 | 41 | nFAULT with pull-up. Firmware ignores it |

- **New target block needed:** name, node name, `CURRENT_OFFSET 0`, `MILLIVOLT_PER_AMP 20` (0.2 mohm x 100 V/V), divider 110, NTC table, dead time, clock mode. The pins themselves are an existing group, so this is not a port.
- **Why not 32 pins:** its only CH3N output is PF0 (pin 2), which is also the clock input. Neither a crystal nor an oscillator can be used.
- **WLCSP49** (3.3 x 3.1 mm) offers every pin above, but JLCPCB stock is 0 and the ball pitch is 0.4 mm.
- **LQFP48** is in stock (5449) but larger over its leads.
- **Clock options for the wired designer:** `USE_HSE_BYPASS` in `peripherals.c` accepts an external oscillator, so one 8 MHz oscillator could feed all four PF0 pins. Against it: firmware waits for the clock without a timeout, so one failed oscillator stops all four motors. Four crystals keep the motors independent.

## Driver settings
- **Gate supply:** REG12 is 12 V only for a battery above 15 V (table 2). Dropout at 12.0 V is not stated. The bridge is specified down to 4.5 V gate voltage (1.5 mohm maximum) and the lockout releases at 5.5 V, so the transistors never switch below a gate voltage they are specified for. Measure REG12 at 12.0 V.
- **Gate load:** 13 mA at 48 kHz of 50 mA allowed. Driver heat about 0.33 W plus 0.04 W idle at 25.2 V.
- **Gate resistors:** a position at all six gates. TI recommends 4.7 to 10 ohm at the high gate and a direct connection at the low gate: start there, 0 ohm fitted low.
- **Driver supply capacitor:** 4.7 uF 25 V plus 100 nF at REG12, the values in ST's table 10 (corrected 2026-12-29, the first parts list had 1 uF). With all three 1 uF bootstraps empty at once REG12 dips by about 4.7 V (ST equation 4), so to about 7.5 V, above the 5.5 V lockout. The usual rule of ten times the bootstrap is not met; ST's own pair is used and the dip is measured at first power-up.
- **No soft turn-off:** ST describes none. After a short the driver switches off at normal speed, so expect the largest voltage spike there. Measure it in the SAFE-6 test.
- **Bootstrap:** 1 uF. Droop 0.18 V at 1750 Hz electrical (137 nC, 225 uA, 190 us). That counts one pulse. The internal diode recharges slowly at high duty: calculated 9.2 to 10 V left at 95 % duty and 1750 Hz, but 3.8 to 5.2 V at 95 % duty and 500 Hz, near the 5 V lockout. Decide at G2 whether to fit the Schottkys. The internal diode is 100 to 240 ohm: keep an unfitted position for a Schottky. **Settled at G2: Schottkys fitted, see below.**
- **Off state:** all inputs low for 300 to 1200 us is standby, outputs low. Inputs have 132 to 275 kohm pull-downs. Passive gate pull-down without supply is not described: add gate-source resistors unless ST's documents show one.
- **SCREF:** 0.37 V (12k over 1.5k, 10 nF at the pin: C156 to C159, about 13 us). It was 0.25 V until the simulation, see below. **Above 2.9 V the monitor is off**, so the divider must fail low.
- **OUT limit -2 V** (table 1) is tight against switch-node undershoot. DRV8323H allows -5 V. This is the main weakness of the chosen driver besides its threshold tolerance.
- **Current amplifier:** inputs -0.3 V absolute. Use 1 kohm in each input as its datasheet suggests for negative spikes.
- **What the shunt reading means.** One common shunt per motor carries phase current only during the on-time. Averaged over whole PWM periods the reading is phase current times duty, which is the battery current of that motor. Shunt heat uses RMS current, phase current times the square root of duty; the 0.4 W in this note is the full-duty upper bound.
- **Output filter:** AM32 starts its samples by software, not from the PWM timer. So R133 to R136 (10k) and C110 to C113 (100 nF) filter each amplifier output over about 1 ms, 24 PWM periods at 24 kHz.
- **AM32 current limit works on battery current.** `main.c` lines 1615 and 2343 use the reading without dividing by duty. A limit of 45 A at half duty would allow about 90 A in the motor wires. Open: divide by duty in our AM32 target, or set a lower limit. Test on the bench.
- **Ground (changed 2026-12-30 by the simulation):** the shunt sits between the battery and the bridge supply VM. Bridge, driver and processor share one ground. Before, the shunt was under the bridge and the driver ground (LS) jumped against the processor ground by about 1.5 V at 45 A and 9 V or more at 125 A, enough to switch both transistors of a leg on. VS of the driver is on VM, at the bridge drains.

## Fault table
| Fault | Who stops it | Trip current | Time to off | Other motors |
|---|---|---|---|---|
| Phase to phase, phase to ground or battery | Driver, drain-source monitor | At 0.37 V: about 160 A hot, 830 A cold (interpolated tolerance) | 2.75 to 6.45 us plus 0.2 us | Meant to run on, own gate supply. Not shown yet, see SAFE-6 |
| One transistor failed short, opposite one switches on | Same | Same threshold, very fast rise | Same, then latched | Run on if the shared 3.3 V rides through the bus dip |
| Driver supply too low | Driver lockout, 5.5 V | - | Not read | Run on |
| Locked rotor | AM32 after repeated 22.5 ms timeouts, only if `stuck_rotor_protection` is set | - | About 0.25 s | Run on |
| Overload | AM32 current limit, 50 ms mean, only if set (SAFE-7) | Set per motor | 50 ms or more | Run on |
| Two transistors of a leg, or a bus capacitor, failed short | **Nobody on the board** (SAFE-4) | Battery limit | - | All stop |

No processor pin is in the shutdown path. The latch opens only when all six inputs are low long enough. AM32 does that in `allOff()`, for example after its timeout count, when throttle goes to zero or when the signal is lost.

**SAFE-6 is only half shown.** Switch-off without firmware: yes, by datasheet. Survival of the other transistors: UNVERIFIED. At 0.2 uH the current rises 126 A/us and can pass the 400 A pulse rating during the delay. No readable safe-operating-area value was found for these pulses.

## Bus
- 80 % of 40 V is 32 V: 6.8 V above 25.2 V. Load cut with the battery still connected: `C >= L * I^2 / (Vpeak - Vbus)^2`. At 220 A that is 733 to 1047 uF for 0.7 to 1 uH, before capacitor resistance. Corrected 2026-12-29: the earlier 87 to 124 uF used the difference of the squared voltages, which ignores the battery feeding in during the swing.
- Per half bridge: 100 nF plus 1 uF, 50 V, 0603, same side. Bus: 8 x 10 uF 50 V 1206. Off-board: polymer bank per power-design.md, 6 x 470 uF. One 470 uF can is not enough for the load cut.
- Ripple: 22.5 A RMS for one motor at 45 A and half duty. Propeller estimate 11.6 A per motor, 23 A for four. Settled for 25 A continuous: six cans, see power-design.md.
- CSD88584Q5DC top metal: TI does not state its potential. Treat it as live and insulate the heatsink.

## Checked at the schematic (G2, 2026-12-30)
Calculated, nothing measured. Full record: review folder G2.

- **Bootstrap Schottky fitted, D5 to D16, BAT46WS (C2991954, 100 V).** The diode inside the driver has 100 to 240 ohm. At 95 % duty and 500 Hz electrical it leaves 5.8 to 7.7 V on the high gate, or 3.2 to 5.6 V if the 1 uF capacitor loses half its value under bias. The driver locks out at 4.9 V. AM32 does not prevent this. With the Schottky it stays at 10.4 V or more. R150 to R153 (4.7 ohm, one per motor) limit the first charging pulse to about 2.4 A and cost about 0.8 V at 95 % duty, so about 9.6 V is left while current flows out of the leg, 7 to 9 V otherwise (`calc`). Lockout is 4.9 V.
- **1k in all six driver inputs, RN5 to RN12.** Kept because they protect the processor if a driver fails. First reason, no longer valid: the driver's ground was LS. At 45 A steady it moves 9 mV, but a fast edge through about 2 nH of shunt can move it 0.35 to 0.9 V for tens of ns (estimate). The inputs allow only -0.3 V. The 1k keeps the current under about 1 mA.
- **330 pF at each phase divider, C118 to C129.** 0.54 to 0.60 us, at most 0.4 degrees at 1750 Hz. AM32 has no blanking, so ringing could trigger a false crossing.
- **100 nF at the battery voltage pin, C143 to C146.** AM32 samples for 62.5 ns from a 9.1k source. Without the capacitor 21 to 25 % of the previous reading stays in the result.
- **Trip level is now 0.37 V:** about 160 A hot at worst (supply and resistor tolerance included), about 830 A cold at worst. 0.47 V was tried: a cold, slow driver then never tripped on wires shorted through 10 mohm (1060 A until the capacitors were empty). At 0.37 V it trips after 41 us, a typical one after 10 us. At 0.25 V (107 A hot at worst) a sudden full throttle could trip it, and the motor stays off until zero throttle. If R97 opens, the protection is off without a sign: measure SCREF to ground on every motor first.
- **AM32 target:** `USE_HSE_BYPASS 1`, `USE_NTC` with `HAVE_CONVERT_TEMPERATURE` (own thermistor table, see thermal.md), no `USE_LED_STRIP`, `MILLIVOLT_PER_AMP 20`, `CURRENT_OFFSET 0`, `TARGET_VOLTAGE_DIVIDER 110`, `DEAD_TIME 120` (750 ns, because high-gate turn-off takes 0.40 to 0.56 us).
- **Thermistor in AM32:** own table for 10k B3380 with a 10k pull-up to 3.3 V, on PB1 (ADC1 channel 12).
- **nFAULT has no test pad.** Probe it at R101 to R104.
- **Braking current reads 0**, because the amplifier reference is ground. Watch braking through the bus voltage.
- [SPEC] VM to ground loop at each half bridge as small as possible, the two 10 uF of the motor beside it. VS of the driver tapped at the bridge drains, OUT at the SH pins. Phase and battery filter capacitors at the processor pins. 1k arrays and SCREF divider at the driver.
- [TBD-MEASURE] Bootstrap voltage at 95 % duty and lowest speed, 6 V or more. Both gates hot: dead time, and lift of the low gate under 0.5 V (calculated 1.6 V for a moment; if so, about 22 ohm at the high gate). REG12 dip at first start, 6 V or more left: if 4.7 uF loses much of its value under bias, three empty bootstraps could pull it to 5.2 V for a moment, and lockout is 5.4 V (`est`). Fix then: 10 uF. OUT pins of the driver not below -2 V.

## Simulated with AM32 (G2, 2026-12-30)
Real AM32 code against this schematic: `docs/design/motor-sim/README.md`. Not a measurement.
- **Settings the board needs:** demagnetisation protection on (`demag_comp` 3, AM32 ships with 0), `max_ramp` 9 (0.9 % per ms) or lower, phase current limit, and since 2027-01-02 a fixed 32 kHz (`variable_pwm` 0, `pwm_frequency` 32, D-0028; simulated in `docs/design/pwm-32khz`).
- **Phase current limit:** AM32 limits battery current. With a blocked motor at 62 % throttle that let 120 A RMS flow and 100 W heat for as long as the run lasted. Dividing the reading by the duty cycle stops the motor in about 0.5 s. This change is a condition for the first run with a propeller.
- **Current reading:** 100 nF across the amplifier inputs, C152 to C155. Without it edges read as current: 48 A shown for 16 A.
- [TBD-LAYOUT] Repeat `detail.py` with the inductances of the finished layout. OUT pins reach -1.8 V at 37 A, -2.0 V at 60 A and -3.3 V at 140 A against a limit of -2 V, with estimated inductances: if the layout is no better, use 10 ohm at the high gate.
- [TBD-MEASURE] Slew at the driver's VS pin (limit 10 V/us; the model gives about 17 in a sudden throttle and 35 to 45 when a short is switched off) at the first sudden throttle and in the short test, and VM and +BATT in the SAFE-6 short test with the other motors powered: the model gives 50 to 57 V on VM and 42 to 46 V on +BATT.
- [SPEC] VS tap and C41 at the bridge drains, short.

## Hand-offs
- **Thermal:** heat per motor at 24 / 48 kHz: 25 A 3.9 / 5.7 W, 45 A 10.1 / 13.1 W, 55 A 14.2 / 17.9 W. Of the 13.1 W: bridge 11.4, driver 0.3, shunt 0.4, copper 1.0 (estimate). Package 2.1 K/W to the top, 1.1 K/W to the VIN pad, 1.05 mm high, junction limit 150 °C. Bare-board 25 A needs a new check at 16 to 23 W.
- **Regulator:** four processors with amplifier and pull-ups on 3.3 V, about 40 mA each (estimate). The drivers need no board supply. The 3.3 V input must ride through a bus dip when one stage shorts.
- **Wired:** 48-pin package, clock on PF0/PF1, throttle PB4, CAN PA11/PA12, SWD PA13/PA14 plus reset. BOOT0 is not needed on the connector.
- **EMC:** switching 24 to 48 kHz (up to about 90 kHz with automatic frequency), voltage edges about 80 ns (estimate).
- **Main:** outline decision. Stackup: 2 oz outer and at least 1 oz inner copper for 180 A. Standard 0.5 oz inner layers are too thin to plan with.
