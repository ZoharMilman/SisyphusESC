# How does the board talk to the flight controller and to a PC?

Status: proposal, 2026-12-29. Nothing is built or measured. The full record with sources, pins and layout rules is in [wired.md](../../../.pcba-workflow/design/wired.md).

## Answer

| Link | Choice |
|---|---|
| Throttle (DShot) | Four direct wires, each with a 100 ohm resistor and static protection, on an 8-pin JST SH connector |
| CAN | One bus. Each processor has its own CAN chip. One 4-pin JST GH connector |
| Clock | A small 8 MHz oscillator beside each processor |
| Processor package | STM32G431 with 48 pins, 7 x 7 mm. The 32-pin version cannot use an accurate clock with AM32 |
| Programming | 10-pin JST GH connector that latches, on the snap-off section. Small pads stay on the main board |

## The choices

### The clock decides the processor size
On CAN every chip measures time by itself, and all must agree closely. With AM32's settings each chip may be wrong by **0.39 %** at most.

| Clock | Error | Result |
|---|---|---|
| Built into the STM32 | up to 1.75 % from 0 to 85 °C | About 4 times too much |
| Built-in, with better CAN settings in the firmware | up to 1.75 %, limit about 0.98 % | Still too much on paper |
| Crystal or oscillator | below 0.01 % | Large margin |

The built-in clock may work on a desk and then fail when the board is hot.

An outside clock needs pin PF0. On the 32-pin chip, PF0 is also the only pin that can drive one of the six transistor signals, so it can't do both. The 48-pin chip has other pins for that signal. It costs about 106 mm2 more for all four, and it is much better stocked.

Where the clock comes from:

| Option | Area for four | Why it won or lost |
|---|---|---|
| **One oscillator per processor** | 38 mm2 | Always starts, and its output is less sensitive to noise. Costs a little more |
| One crystal per processor | 72 mm2 | Used by existing AM32 boards, but larger. The best-stocked one may start poorly with this chip |
| One oscillator for all four | 17 mm2 | Smallest, but one bad part or one disturbed track stops all four motors |

### One CAN chip per processor
The four processors can't simply be wired to one CAN chip, because their outputs would fight each other. Extra logic chips would make it work.

That saves only about 12 mm2. In return, one stuck processor or one broken CAN chip would silence all four motors on CAN. So each gets its own. The chosen part, TCAN3413, runs from 3.3 V and survives contact with battery voltage.

A CAN cable needs a 120 ohm resistor at each end. Ours is fitted but **disconnected**. If the board is the last device on the cable, close the solder bridge.

### DShot: as little as possible in the wire
Speed comes back on the same wire, so nothing in it may work in one direction only. That rules out buffers and level shifters. A 100 ohm resistor and a small static protector are enough. We add no pull-up resistor: AM32 has its own, and an extra one can keep the controller waiting in its bootloader.

### The programming plug

| Connector | Holds by | Height, 10 pins | Result |
|---|---|---|---|
| **JST GH, 1.25 mm** | Latch | 4.25 mm | **Chosen.** 31,020 in stock, and the plugs and cables are common in drones |
| Molex Pico-Lock, 1.5 mm | Latch | not confirmed | The 10-pin part has no stock |
| Molex Micro-Lock Plus, 1.25 mm | Latch | 4.2 mm | The flat-lying part has 1 in stock. Cables are harder to find |
| JST SH, 1.0 mm | Friction only | 2.9 mm | Doesn't lock, so it fails your requirement. ARK uses this one |

The pin order is the one ARK uses: 3.3 V, a data and clock pair for each of the four processors, then ground. An ST-Link reaches one processor at a time, so you need a small adapter cable with four plugs.

After the section is snapped off, the cut edge shows bare copper. Resistors on the main board limit the current if something touches it.

## What happens when only one side has power

| Situation | Result |
|---|---|
| Flight controller on, our board off | Safe with throttle on pin PB4. With PA2 the wire could feed power into the switched-off chip |
| CAN bus on, our board off | The CAN chips let the bus work normally |
| ST-Link on, our board off | Safe with a genuine ST-Link. **Don't connect the 3.3 V output of a cheap copy** |
| Our board on, flight controller off or unplugged | Throttle lines rest high without pulses. AM32 sees no command |

## Two things to test in the firmware
1. **Throttle setting.** AM32's CAN version is set to CAN input by default, and it then ignores DShot. It must be changed for each motor. We also found nothing that chooses between DShot and CAN if both send commands.
2. **Start-up without a flight controller.** Our four processors hear each other on the CAN bus. One that starts late may take this for an outside CAN network and wait in its bootloader. This comes from reading the code and must be tested.

## Open questions for you
1. **Pin order of the flight controller plug.** The common Betaflight order is battery, ground, current, telemetry, M1 to M4. ARK puts ground last. They fit the same plug, and a wrong cable can damage a flight controller. We recommend the Betaflight order, printed on the board. I couldn't confirm the order MicoAir uses.
2. **Battery pin on that plug.** It powers the flight controller, but a short in this thin cable would carry battery current. You decided on no fuse for the board. May we add a small fuse for this one pin only? We recommend it. The other choice is to leave the pin empty and power the flight controller separately.
