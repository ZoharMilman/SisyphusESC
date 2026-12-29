# Second review of the architecture

2026-12-29, after two mistakes were found in the design rules used for the first version. Every motor-drive and heat rule was checked against the design again. Everything is calculated or read from datasheets, nothing is measured.

## The two corrected rules
| Rule | Before | Now | Effect on this board |
|---|---|---|---|
| Voltage jump at a sudden throttle cut | Counted only the energy in the battery wires | The battery keeps feeding in while the current dies down | One 470 uF capacitor is not enough (32 to 34 V, limit 32 V). The six chosen for other reasons hold it at 28 to 29 V |
| What the current reading means | Not stated | Averaged reading is battery current, not motor-wire current | Filter added. The firmware limit must be changed, see below |

## What else did not hold
| Finding | Change |
|---|---|
| The gate driver's supply had 1 uF. ST's own example uses 4.7 uF plus 100 nF. With 1 uF its 12 V could collapse at power-up | Changed to 4.7 uF plus 100 nF |
| Five ceramic values were of a type rated to 85 C. The board may reach 100 C | Changed to types rated to 105 or 125 C, same sizes |
| The noise plan asks for 12 empty places for ringing dampers. They were missing from the parts notes and the space count | Added. The space count is now 36 mm2 short at 45 x 45 mm. 46 x 46 mm leaves 89 mm2 |
| AM32 limits battery current. At half throttle a 45 A limit lets about 90 A into the motor wires, close to where a hot gate driver can trip by itself (about 100 A). A trip stops the motor in flight | Our firmware version must divide by the throttle. No test above 20 A before that |
| AM32 has no temperature table for our sensor and resistor | Goes into our firmware version |

## What held
- Transistor choice, loss figures and the 48 kHz assumption. At 24 kHz there would be too few pulses per step at top speed.
- Heat of the current resistor: 0.4 W per motor is the worst case.
- Heat path and heatsink. The 45 A and 15 A ratings do not change.
- Six capacitors, one 3.3 V supply, no clamp diode.
- Short-circuit shutdown without firmware. Still not proven: that the other transistors survive it. ST describes no gentle switch-off, so the voltage spike must be measured too.

## Known and accepted for the prototype
- Processors, clock chips and the flight controller plug are listed for 85 C surroundings. They go to the coolest places, and the temperature there is measured.
- A rating needs a temperature limit beside it. 45 A and 15 A mean: board at most 100 C.
