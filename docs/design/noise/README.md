# How do we keep 180 A of switching from disturbing the board and the flight controller?

Status: proposal, 2026-12-29. No parts are chosen and nothing is measured, so the numbers are calculations or estimates. The full record with sources and all 25 layout rules is in [emc.md](../../../.pcba-workflow/design/emc.md).

## Answer
Six layers are enough, if the inner copper is thick. The transistors go on the side facing away from the flight controller. Ground stays in one piece. The compass has to be a separate one on a mast.

## What makes the noise
Each motor output switches between 0 V and battery voltage 24,000 to 48,000 times a second.
- **Fast current steps** cause voltage spikes in every millimetre of copper they pass. The spikes can destroy transistors.
- **Fast voltage steps** push small currents into nearby metal, also without contact.
- **The large battery current** makes a magnetic field that a compass cannot tell from the earth's.

The AM32 firmware senses the motor position from small voltages and has little filtering of its own on this processor. The board must keep those signals clean.

## The choices

### One ground, no split
A split "power ground" and "signal ground" sounds cleaner. But every gate and sense track would cross the gap, and its return current would take a long detour. Fast return current already stays under its own track. We separate noisy and quiet parts by position.

### Six layers with thick inner copper

| Layer | Use |
|---|---|
| 1 | Transistors and motor copper |
| 2 | Solid ground |
| 3 | Battery |
| 4 | Ground, gate tracks |
| 5 | Solid ground |
| 6 | Processors and all sensitive signals |

Layers 2 and 5 act as shields. The surprise is heat: at 180 A, one battery layer in the default thin copper (0.5 oz) would lose about 16 W. At 2 oz it is about 4 W. All four motor stages together were estimated at 22 to 32 W, so thin copper is not an option.

The board maker's pages disagree on whether 2 oz inside is available with six layers. We must check the order form. The fallback is 8 layers. Four layers lost because there is no room for a battery layer and two ground layers.

### Switching edges of 30 to 60 ns
We start at 50 ns, and resistors at the gates let us change it.
- **Faster:** less heat, bigger spikes, more interference.
- **Slower:** quieter, but 100 ns would cost about 2.7 W per motor at 24 kHz and 5.4 W at 48 kHz.

This also affects the transistor choice. With 40 V transistors only about 6 V is left for spikes at a full 6S battery. With 60 V types it is about 22 V.

### Three kinds of capacitors
1. **Small ceramics within 2 mm of each transistor pair** for the fast edge.
2. **Larger ceramics around each motor stage** for part of the ripple.
3. **The capacitor bank (six 470 uF, one alone is not enough) on legs of at most 10 mm at the battery pads.**

The big one is not optional. Ceramics alone and the battery wires can resonate near 30 kHz, inside the switching range. The big capacitor lowers that frequency and damps it.

### Heatsink: insulated, and joined to ground through a small capacitor

| Option | Why it lost or won |
|---|---|
| Touching the transistors | Can short the motor outputs |
| Floating | Follows the switching and acts like an antenna |
| Wired to ground | Quiet, but one damaged insulating pad becomes a short circuit |
| **10 nF and 1 Mohm to ground, at two places** | Noise gets a path to ground, battery current does not |

One weakness: after a pad is damaged, the heatsink can be live without a sign of it. So measure it with an ohmmeter **before every first power-up after fitting it**. It should read about 0.5 Mohm to ground, and not less than 0.4 Mohm to any motor or battery pad. Also keep it from touching a carbon frame, because carbon conducts.

### No filters in the thick wires
Filters for 45 A or 180 A would be bigger than the board. Short wires that lie close together do most of the job.

## What this means when you build the drone

| Item | Rule |
|---|---|
| Battery wires | At most 200 mm, touching or twisted |
| Motor wires | The three wires of a motor bundled, 20 mm from GPS and receiver cables |
| Flight controller | At least 6 mm between the boards, 2 mm of air over the tallest part, transistor side facing away |
| Compass | External, at least 150 mm from the board and battery wires. The one on the flight controller is not usable under throttle |

At 150 mm, 180 A in wires 5 mm apart still makes about 16 % of the earth's field. At 100 mm it is 36 %. ArduPilot calls anything below 30 % acceptable.

## Open questions for you
1. **Inner copper:** order 2 oz? Recommended. The price is unknown until we ask for a quote.
2. **Orientation:** may the transistors and heatsink face away from the flight controller? Recommended for noise. The heatsink then needs airflow between the board and the frame.
3. **Compass:** will the drone have an external GPS and compass on a mast?

## How it will be settled
On the first boards we measure the edges, spikes and battery ripple with one motor and with four, then the compass and gyro on the drone. The limits marked "estimate" in the record will be replaced by those results.
